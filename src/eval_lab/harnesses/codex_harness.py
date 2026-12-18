"""Pinned Codex CLI wrapper (`@openai/codex@0.42.0`) and OpenAI-protocol Codex harness."""

from __future__ import annotations

import json
import os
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
    post_openai_chat,
    read_workspace_context,
)


def parse_codex_jsonl_events(stdout_text: str) -> dict:
    """Parse `--json` JSONL events emitted by pinned `@openai/codex` CLI."""
    actions: List[ToolAction] = []
    prompt_toks = 0
    comp_toks = 0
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
        ev_type = str(ev.get("type", ""))
        if ev_type == "turn.completed":
            usage = ev.get("usage") or {}
            prompt_toks += int(usage.get("input_tokens", 0))
            comp_toks += int(usage.get("output_tokens", 0))
        elif ev_type == "item.completed":
            item = ev.get("item") or {}
            itype = str(item.get("type", ""))
            if itype in ("command_execution", "file_change", "mcp_tool_call"):
                step += 1
                actions.append(
                    ToolAction(
                        step=step,
                        tool_name=itype,
                        arguments={"command": item.get("command"), "changes": item.get("changes")},
                        exit_code=int(item.get("exit_code") or 0),
                        output_excerpt=str(item.get("aggregated_output") or "")[:300],
                    )
                )
        elif "approval" in ev_type or ev.get("requires_approval"):
            interventions += 1
            reasons.append(ev_type or "approval_prompt")

    return {
        "tool_actions": actions,
        "prompt_tokens": prompt_toks,
        "completion_tokens": comp_toks,
        "human_interventions": interventions,
        "intervention_reasons": reasons,
    }


def _apply_codex_patch(workdir: Path, args: Dict[str, Any]) -> tuple[int, str]:
    rel = str(args.get("path", "")).strip()
    content = args.get("content")
    old_txt = args.get("old_text")
    new_txt = args.get("new_text")
    if not rel:
        return 1, "Missing `path` argument"
    safe = is_safe_workspace_path(str(workdir), rel)
    if safe is None:
        return 1, f"Blocked unsafe path: {rel}"
    p = Path(safe)
    if content is not None:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(content), encoding="utf-8")
        return 0, f"Wrote {len(str(content))} chars to {rel}"
    if old_txt is not None and new_txt is not None:
        if not p.exists():
            return 1, f"File does not exist: {rel}"
        cur = p.read_text(encoding="utf-8").replace("\r\n", "\n")
        old_norm = str(old_txt).replace("\r\n", "\n")
        new_norm = str(new_txt).replace("\r\n", "\n")
        if old_norm not in cur:
            return 1, f"old_text not found in {rel}"
        p.write_text(cur.replace(old_norm, new_norm, 1), encoding="utf-8")
        return 0, f"Patched {rel}"
    return 1, "Missing 'old_text' or 'content'. Provide BOTH 'old_text' and 'new_text' for targeted replace, OR pass 'content' with the complete updated file."


CODEX_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "shell",
            "description": "Execute a shell command in the isolated repository root.",
            "parameters": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "apply_patch",
            "description": "Write updated file content or apply exact old_text->new_text replacement.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string"},
                    "content": {"type": "string"},
                    "old_text": {"type": "string"},
                    "new_text": {"type": "string"},
                },
                "required": ["path"],
            },
        },
    },
]


class CodexProtocolHarness(AgentHarness):
    """Codex-style concise patch-first harness talking to an OpenAI-compatible endpoint."""

    harness_id = "codex-harness"
    harness_version = "0.42.0-compat"

    def __init__(self, base_url: Optional[str] = None, api_key: Optional[str] = None) -> None:
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "local-eval")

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
            "You are Codex, a concise terminal coding agent. You have two tools: `shell` and `apply_patch`.\n"
            "Starter files are already provided above. Starter code is buggy/incomplete even if the minimal smoke test passes — do NOT just run tests and stop.\n"
            "First call `apply_patch` with the complete updated implementation file (preserving all existing starter signatures and exports, never editing tests), then verify with `shell` using `public_test_cmd`, and never run `git clone`, `git commit`, or `git push`.\n"
            "When calling a tool without native tool syntax, emit one ```json\n{\"tool\": \"...\", \"args\": {...}}\n``` block."
        )
        user_msg = (
            f"Task ID: {task.task_id} ({task.language.value} / {task.category.value})\n"
            f"Workspace files:\n{files_list}\n\n"
            f"Starter repository files:\n{starter_ctx}\n\n"
            f"Public test command: `{task.public_test_cmd}`\n\n"
            f"Specification:\n{task.prompt}"
        )
        messages: List[dict] = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_msg},
        ]

        res = HarnessRunResult()
        seen_signatures: set[str] = set()
        step = 0

        for turn in range(max_turns):
            if step >= task.budget.max_tool_calls:
                res.hit_tool_budget = True
                break
            try:
                reply = post_openai_chat(
                    base_url=self.base_url,
                    api_key=self.api_key,
                    model_id=model_id,
                    messages=messages,
                    tools=CODEX_TOOLS,
                    temperature=temperature,
                    seed=seed,
                )
            except Exception as exc:
                res.error = f"LLM API error: {exc}"
                break

            usage = reply.get("usage") or {}
            res.prompt_tokens += int(usage.get("prompt_tokens", 0))
            res.completion_tokens += int(usage.get("completion_tokens", 0))
            choice_msg = (reply.get("choices") or [{}])[0].get("message") or {}
            native_tc = bool(choice_msg.get("tool_calls"))
            messages.append(choice_msg)

            calls, content = parse_openai_tool_calls(choice_msg)
            if not calls:
                if not sandbox.get_git_diff().strip() and turn < max_turns - 1:
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "No repository file has been edited yet (`git diff` is empty). "
                                "Starter code fails hidden specification tests even if smoke tests pass. "
                                "Call `apply_patch` now with the fixed implementation file."
                            ),
                        }
                    )
                    continue
                break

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

                t0 = time.perf_counter()
                if name == "shell":
                    cmd = str(args.get("command", ""))
                    out = sandbox.run_cmd(cmd, timeout_s=min(task.budget.timeout_s, 30.0))
                    rc = out.exit_code
                    txt = (out.stdout + "\n" + out.stderr).strip()
                    dur = out.duration_ms
                elif name == "apply_patch":
                    rc, txt = _apply_codex_patch(sandbox.workdir, args)
                    dur = round((time.perf_counter() - t0) * 1000.0, 2)
                else:
                    rc, txt = 1, f"Unknown tool: {name}"
                    dur = 0.5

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
                        "WARNING: Repeated identical tool call. Read the previous output/error and modify your approach.\n"
                        + clipped
                    )
                if native_tc:
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": call_id,
                            "content": clipped,
                        }
                    )
                else:
                    messages.append(
                        {
                            "role": "user",
                            "content": f"[Tool result: {name} | exit_code={rc}]\n{clipped}",
                        }
                    )

        res.cost_usd = compute_cost_usd(model_id, res.prompt_tokens, res.completion_tokens)
        return res


class CodexCliHarness(AgentHarness):
    """Wrapper for pinned commercial `@openai/codex@0.42.0` CLI binary."""

    harness_id = "codex-cli"
    harness_version = "0.42.0"

    def __init__(self, codex_bin: str = "codex") -> None:
        self.codex_bin = codex_bin

    def run_task(
        self,
        task: TaskSpec,
        sandbox: TaskSandbox,
        model_id: str,
        seed: int = 11,
        temperature: float = 0.2,
        max_turns: int = 12,
    ) -> HarnessRunResult:
        del seed, temperature, max_turns
        cmd = [
            self.codex_bin,
            "exec",
            "--json",
            "--full-auto",
            "--skip-git-repo-check",
            "-m",
            model_id,
            "-C",
            str(sandbox.workdir),
            f"{task.prompt}\n\nPublic test command: {task.public_test_cmd}",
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
            parsed = parse_codex_jsonl_events(proc.stdout)
            return HarnessRunResult(
                tool_actions=parsed["tool_actions"],
                prompt_tokens=parsed["prompt_tokens"],
                completion_tokens=parsed["completion_tokens"],
                cost_usd=compute_cost_usd(model_id, parsed["prompt_tokens"], parsed["completion_tokens"]),
                human_interventions=parsed["human_interventions"],
                intervention_reasons=parsed["intervention_reasons"],
                error=proc.stderr[:500] if proc.returncode != 0 and not parsed["tool_actions"] else None,
            )
        except Exception as exc:
            return HarnessRunResult(error=f"Codex CLI error: {exc}")
