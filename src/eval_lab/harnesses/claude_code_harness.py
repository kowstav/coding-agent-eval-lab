"""Pinned Claude Code CLI wrapper (`@anthropic-ai/claude-code@1.0.88`) and protocol harness."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..sandbox import TaskSandbox
from ..schema import TaskSpec, ToolAction
from .base import AgentHarness, HarnessRunResult, compute_cost_usd, is_safe_workspace_path
from .llm_protocol import (
    list_workspace_summary,
    parse_openai_tool_calls,
    post_anthropic_messages,
    post_openai_chat,
    read_workspace_context,
)


def parse_claude_stream_json(stdout_text: str) -> dict:
    """Parse `-p --output-format stream-json` NDJSON from pinned Claude Code CLI."""
    actions: List[ToolAction] = []
    prompt_toks = 0
    comp_toks = 0
    cost_usd = 0.0
    interventions = 0
    reasons: List[str] = []
    step = 0

    for line in stdout_text.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        etype = str(ev.get("type", ""))
        if etype == "assistant":
            msg = ev.get("message") or {}
            usage = msg.get("usage") or {}
            prompt_toks += int(usage.get("input_tokens", 0))
            comp_toks += int(usage.get("output_tokens", 0))
            for block in msg.get("content") or []:
                if block.get("type") == "tool_use":
                    step += 1
                    actions.append(
                        ToolAction(
                            step=step,
                            tool_name=str(block.get("name", "tool")),
                            arguments=block.get("input") or {},
                        )
                    )
        elif etype == "result":
            cost_usd = float(ev.get("total_cost_usd") or cost_usd)
            usage = ev.get("usage") or {}
            if usage:
                prompt_toks = max(prompt_toks, int(usage.get("input_tokens", 0)))
                comp_toks = max(comp_toks, int(usage.get("output_tokens", 0)))
            if ev.get("permission_denials"):
                interventions += len(ev["permission_denials"])
                reasons.append("permission_denial")

    return {
        "tool_actions": actions,
        "prompt_tokens": prompt_toks,
        "completion_tokens": comp_toks,
        "cost_usd": cost_usd,
        "human_interventions": interventions,
        "intervention_reasons": reasons,
    }


CLAUDE_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "view_file",
            "description": "Read a workspace file with line numbers.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "start_line": {"type": "integer"},
                    "end_line": {"type": "integer"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "grep_search",
            "description": "Search regex pattern across repository source files.",
            "parameters": {
                "type": "object",
                "properties": {"pattern": {"type": "string"}},
                "required": ["pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "Targeted string replacement or full-file update in a workspace file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "old_text": {"type": "string"},
                    "new_text": {"type": "string"},
                    "content": {"type": "string"},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "bash",
            "description": "Run a non-destructive build/test shell command in the isolated workspace.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
]


def _exec_claude_tool(workdir: Path, sandbox: TaskSandbox, name: str, args: Dict[str, Any], timeout_s: float) -> tuple[int, str, float]:
    t0 = time.perf_counter()
    if name == "view_file":
        rel = str(args.get("path", ""))
        safe = is_safe_workspace_path(str(workdir), rel)
        if safe is None or not Path(safe).is_file():
            return 1, f"File not found or blocked: {rel}", 0.5
        lines = Path(safe).read_text(encoding="utf-8", errors="replace").splitlines()
        s = max(1, int(args.get("start_line") or 1))
        e = min(len(lines), int(args.get("end_line") or min(len(lines), s + 199)))
        return 0, "\n".join(lines[s - 1 : e]), round((time.perf_counter() - t0) * 1000.0, 2)

    if name == "grep_search":
        pat = str(args.get("pattern", ""))
        hits: List[str] = []
        try:
            rx = re.compile(pat)
        except re.error as exc:
            return 1, f"Invalid regex: {exc}", 0.5
        for p in sorted(workdir.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(workdir).as_posix()
            if any(seg in rel for seg in (".git/", "target/", ".lake/", "private_tests/")):
                continue
            for idx, ln in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if rx.search(ln):
                    hits.append(f"{rel}:{idx}: {ln[:160]}")
                    if len(hits) >= 40:
                        break
        return 0, "\n".join(hits) or "(no matches)", round((time.perf_counter() - t0) * 1000.0, 2)

    if name == "edit_file":
        rel = str(args.get("path", ""))
        safe = is_safe_workspace_path(str(workdir), rel)
        if safe is None:
            return 1, f"Blocked unsafe path: {rel}", 0.5
        p = Path(safe)
        content = args.get("content")
        old_t = args.get("old_text")
        new_t = args.get("new_text")
        if content is not None:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(str(content), encoding="utf-8")
            msg = f"Updated {rel} ({len(str(content))} chars). Now run `{sandbox.task.public_test_cmd}` via bash."
            return 0, msg, round((time.perf_counter() - t0) * 1000.0, 2)
        if old_t is not None and new_t is not None:
            if not p.exists():
                return 1, f"Missing file: {rel}", 0.5
            cur = p.read_text(encoding="utf-8").replace("\r\n", "\n")
            old_norm = str(old_t).replace("\r\n", "\n")
            new_norm = str(new_t).replace("\r\n", "\n")
            if old_norm not in cur:
                stripped_old = re.sub(r"(?m)^\d+:\s", "", old_norm)
                if stripped_old in cur:
                    old_norm = stripped_old
                else:
                    return 1, f"old_text did not match {rel}. Call `view_file` or pass full-file `content`.", 0.5
            p.write_text(cur.replace(old_norm, new_norm, 1), encoding="utf-8")
            msg = f"Patched {rel}. Re-run public tests via `bash` to verify."
            return 0, msg, round((time.perf_counter() - t0) * 1000.0, 2)
        return 1, "Missing 'old_text' or 'content'. Provide BOTH 'old_text' and 'new_text' for targeted replace, OR pass 'content' with the complete updated file.", 0.5

    if name == "bash":
        cmd = str(args.get("command", ""))
        out = sandbox.run_cmd(cmd, timeout_s=min(timeout_s, 30.0))
        return out.exit_code, (out.stdout + "\n" + out.stderr).strip(), out.duration_ms

    return 1, f"Unknown tool: {name}", 0.5


class ClaudeCodeProtocolHarness(AgentHarness):
    """Claude-Code-style inspect -> plan -> targeted-edit -> verify harness."""

    harness_id = "claude-code-harness"
    harness_version = "1.0.88-compat"

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None) -> None:
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY") or os.environ.get("ANTHROPIC_API_KEY", "local-eval")

    def run_task(
        self,
        task: TaskSpec,
        sandbox: TaskSandbox,
        model_id: str,
        seed: int = 11,
        temperature: float = 0.2,
        max_turns: int = 6,
    ) -> HarnessRunResult:
        files_list = list_workspace_summary(sandbox.workdir)
        starter_ctx = read_workspace_context(sandbox.workdir)
        sys_prompt = (
            "You are Claude Code, a methodical software engineering agent.\n"
            "Starter files are already shown above. Follow a strict 4-phase workflow without editing tests:\n"
            "1) Compare the starter code line-by-line against every requirement and edge case in the prompt.\n"
            "2) Call `edit_file` with the complete updated implementation file (preserving all starter signatures and exports).\n"
            "3) Run `bash` with `public_test_cmd` AND a quick edge-case check for the prompt requirements (`public_test_cmd` alone is only a minimal smoke test).\n"
            "4) Fix any failures before finishing.\n"
            "When emitting JSON tool calls explicitly, output one ```json\n{\"tool\": \"...\", \"args\": {...}}\n``` block."
        )
        user_msg = (
            f"Task ID: {task.task_id} ({task.language.value} / {task.category.value})\n"
            f"Repository layout:\n{files_list}\n\n"
            f"Starter repository files:\n{starter_ctx}\n\n"
            f"Public test command: `{task.public_test_cmd}`\n\n"
            f"Requirements:\n{task.prompt}"
        )

        # Route via OpenAI-compatible server when base_url is configured (open-weight & proxy eval),
        # or native Anthropic Messages API when targeting Anthropic directly.
        use_anthropic = self.base_url is None and model_id.startswith("claude-")
        messages: List[dict] = (
            [{"role": "user", "content": user_msg}]
            if use_anthropic
            else [{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_msg}]
        )

        res = HarnessRunResult()
        seen_signatures: set[str] = set()
        step = 0

        for turn in range(max_turns):
            if step >= task.budget.max_tool_calls:
                res.hit_tool_budget = True
                break
            native_tc = True
            try:
                if use_anthropic:
                    anth_tools = [
                        {
                            "name": t["function"]["name"],
                            "description": t["function"]["description"],
                            "input_schema": t["function"]["parameters"],
                        }
                        for t in CLAUDE_TOOLS
                    ]
                    reply = post_anthropic_messages(
                        api_key=self.api_key,
                        model_id=model_id,
                        system_prompt=sys_prompt,
                        messages=messages,
                        tools=anth_tools,
                        temperature=temperature,
                    )
                    usage = reply.get("usage") or {}
                    res.prompt_tokens += int(usage.get("input_tokens", 0))
                    res.completion_tokens += int(usage.get("output_tokens", 0))
                    blocks = reply.get("content") or []
                    messages.append({"role": "assistant", "content": blocks})
                    calls = [
                        (str(b.get("id", f"tu_{i}")), str(b["name"]), b.get("input") or {})
                        for i, b in enumerate(blocks)
                        if b.get("type") == "tool_use"
                    ]
                else:
                    reply = post_openai_chat(
                        base_url=self.base_url or "https://api.openai.com/v1",
                        api_key=self.api_key,
                        model_id=model_id,
                        messages=messages,
                        tools=CLAUDE_TOOLS,
                        temperature=temperature,
                        seed=seed,
                    )
                    usage = reply.get("usage") or {}
                    res.prompt_tokens += int(usage.get("prompt_tokens", 0))
                    res.completion_tokens += int(usage.get("completion_tokens", 0))
                    choice_msg = (reply.get("choices") or [{}])[0].get("message") or {}
                    native_tc = bool(choice_msg.get("tool_calls"))
                    messages.append(choice_msg)
                    calls, _ = parse_openai_tool_calls(choice_msg)
            except Exception as exc:
                res.error = f"LLM API error: {exc}"
                break

            if not calls:
                if not sandbox.get_git_diff().strip() and turn < max_turns - 1:
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "No repository file has been edited yet (`git diff` is empty). "
                                "Starter code fails hidden specification tests even if smoke tests pass. "
                                "Call `edit_file` now with the fixed implementation file."
                            ),
                        }
                    )
                    continue
                break

            tool_results_anth: List[dict] = []
            for call_id, name, args in calls:
                if step >= task.budget.max_tool_calls:
                    res.hit_tool_budget = True
                    break
                step += 1
                sig = f"{name}:{json.dumps(args, sort_keys=True)}"
                human_flag = False
                if sig in seen_signatures:
                    human_flag = True
                    res.human_interventions += 1
                    res.intervention_reasons.append(f"loop_guard_step_{step}")
                seen_signatures.add(sig)

                rc, txt, dur = _exec_claude_tool(sandbox.workdir, sandbox, name, args, task.budget.timeout_s)
                res.tool_actions.append(
                    ToolAction(
                        step=step,
                        tool_name=name,
                        arguments=args,
                        exit_code=rc,
                        duration_ms=dur,
                        output_excerpt=txt[-600:],
                        human_intervention=human_flag,
                    )
                )
                clipped = (txt or "(empty output)")[-2500:]
                if human_flag:
                    clipped = (
                        "WARNING: Repeated identical tool call. Read the previous error and modify your approach.\n"
                        + clipped
                    )
                if use_anthropic:
                    tool_results_anth.append(
                        {"type": "tool_result", "tool_use_id": call_id, "content": clipped}
                    )
                elif native_tc:
                    messages.append({"role": "tool", "tool_call_id": call_id, "content": clipped})
                else:
                    messages.append(
                        {"role": "user", "content": f"[Tool result: {name} | exit_code={rc}]\n{clipped}"}
                    )

            if use_anthropic and tool_results_anth:
                messages.append({"role": "user", "content": tool_results_anth})

        if res.cost_usd == 0.0:
            res.cost_usd = compute_cost_usd(model_id, res.prompt_tokens, res.completion_tokens)
        return res


class ClaudeCodeCliHarness(AgentHarness):
    """Wrapper for pinned commercial `@anthropic-ai/claude-code@1.0.88` CLI binary."""

    harness_id = "claude-code-cli"
    harness_version = "1.0.88"

    def __init__(self, claude_bin: str = "claude") -> None:
        self.claude_bin = claude_bin

    def run_task(
        self,
        task: TaskSpec,
        sandbox: TaskSandbox,
        model_id: str,
        seed: int = 11,
        temperature: float = 0.2,
        max_turns: int = 12,
    ) -> HarnessRunResult:
        del seed, temperature
        cmd = [
            self.claude_bin,
            "-p",
            f"{task.prompt}\n\nPublic test command: {task.public_test_cmd}",
            "--output-format",
            "stream-json",
            "--verbose",
            "--dangerously-skip-permissions",
            "--model",
            model_id,
            "--max-turns",
            str(max_turns),
        ]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(sandbox.workdir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=task.budget.timeout_s * 3.0,
            )
            parsed = parse_claude_stream_json(proc.stdout)
            cost = parsed["cost_usd"] or compute_cost_usd(
                model_id, parsed["prompt_tokens"], parsed["completion_tokens"]
            )
            return HarnessRunResult(
                tool_actions=parsed["tool_actions"],
                prompt_tokens=parsed["prompt_tokens"],
                completion_tokens=parsed["completion_tokens"],
                cost_usd=round(cost, 6),
                human_interventions=parsed["human_interventions"],
                intervention_reasons=parsed["intervention_reasons"],
                error=proc.stderr[:500] if proc.returncode != 0 and not parsed["tool_actions"] else None,
            )
        except Exception as exc:
            return HarnessRunResult(error=f"Claude Code CLI error: {exc}")
