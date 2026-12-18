"""Shared OpenAI-compatible & Anthropic HTTP client and unified tool-call parser."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _extract_json_objects(text: str) -> List[dict]:
    """Parse tool-call JSON payloads from `<tool_call>` blocks, ```json fences, or raw JSON objects."""
    objs: List[dict] = []
    tc_blocks = re.findall(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", text, flags=re.DOTALL)
    fenced = re.findall(r"```(?:json)?\s*\n(.*?)\n```", text, flags=re.DOTALL)
    candidates = tc_blocks + fenced if (tc_blocks or fenced) else [text.strip()]
    for cand in candidates:
        cand = cand.strip()
        if not cand.startswith("{"):
            m = re.search(r"\{.*\}", cand, flags=re.DOTALL)
            if not m:
                continue
            cand = m.group(0)
        try:
            parsed = json.loads(cand)
            if isinstance(parsed, dict):
                objs.append(parsed)
        except json.JSONDecodeError:
            continue
    return objs


def post_openai_chat(
    base_url: str,
    api_key: str,
    model_id: str,
    messages: List[dict],
    tools: Optional[List[dict]] = None,
    temperature: float = 0.2,
    seed: int = 11,
    max_tokens: int = 2048,
    timeout_s: float = 180.0,
) -> dict:
    url = base_url.rstrip("/") + "/chat/completions"
    payload: Dict[str, Any] = {
        "model": model_id,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "seed": seed,
    }
    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = "auto"

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def post_anthropic_messages(
    api_key: str,
    model_id: str,
    system_prompt: str,
    messages: List[dict],
    tools: Optional[List[dict]] = None,
    temperature: float = 0.2,
    max_tokens: int = 2048,
    timeout_s: float = 180.0,
) -> dict:
    url = "https://api.anthropic.com/v1/messages"
    payload: Dict[str, Any] = {
        "model": model_id,
        "system": system_prompt,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if tools:
        payload["tools"] = tools
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_workspace_summary(workdir: Path, max_files: int = 24) -> str:
    files = []
    for p in sorted(workdir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(workdir).as_posix()
        if any(seg in rel for seg in (".git/", "target/", ".lake/", "__pycache__/", "private_tests/")):
            continue
        files.append(rel)
    return "\n".join(files[:max_files])


def read_workspace_context(workdir: Path, max_total_chars: int = 6000) -> str:
    """Return initial source and public test file contents up to max_total_chars."""
    skip_dirs = (".git/", "target/", ".lake/", "__pycache__/", "private_tests/")
    skip_names = {".gitignore", "Cargo.lock", "build_pub", "build_priv"}
    chunks: List[str] = []
    used = 0
    for p in sorted(workdir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(workdir).as_posix()
        if rel.startswith(".") or any(seg in rel for seg in skip_dirs) or p.name in skip_names:
            continue
        raw = p.read_bytes()
        if b"\x00" in raw[:4096]:
            continue
        txt = raw.decode("utf-8", errors="replace")
        block = f"--- FILE: {rel} ---\n{txt.rstrip()}\n"
        if used + len(block) > max_total_chars:
            rem = max_total_chars - used
            if rem > 120:
                chunks.append(block[:rem] + "\n...(truncated)\n")
            break
        chunks.append(block)
        used += len(block)
    return "\n".join(chunks)


def parse_openai_tool_calls(choice_msg: dict) -> Tuple[List[Tuple[str, str, Dict[str, Any]]], str]:
    """Return `(call_id, tool_name, args_dict)` list and plain assistant text."""
    content = str(choice_msg.get("content") or "")
    raw_calls = choice_msg.get("tool_calls") or []
    parsed: List[Tuple[str, str, Dict[str, Any]]] = []
    for i, tc in enumerate(raw_calls):
        fn = tc.get("function") or {}
        name = str(fn.get("name", ""))
        raw_args = fn.get("arguments", "{}")
        if isinstance(raw_args, str):
            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                args = {}
        elif isinstance(raw_args, dict):
            args = raw_args
        else:
            args = {}
        parsed.append((str(tc.get("id") or f"call_{i}"), name, args))

    if not parsed and content:
        for i, obj in enumerate(_extract_json_objects(content)):
            if "tool" in obj and isinstance(obj.get("args"), dict):
                parsed.append((f"json_call_{i}", str(obj["tool"]), obj["args"]))
            elif "name" in obj and isinstance(obj.get("arguments"), dict):
                parsed.append((f"json_call_{i}", str(obj["name"]), obj["arguments"]))
    return parsed, content
