from eval_lab.harnesses.claude_code_harness import ClaudeCodeCliHarness, parse_claude_stream_json
from eval_lab.harnesses.codex_harness import CodexCliHarness, parse_codex_jsonl_events
from eval_lab.harnesses.llm_protocol import parse_openai_tool_calls


def test_parse_codex_jsonl_events() -> None:
    raw = "\n".join(
        [
            '{"type":"item.completed","item":{"type":"command_execution","command":"pytest","exit_code":0,"aggregated_output":"1 passed"}}',
            '{"type":"turn.completed","usage":{"input_tokens":420,"output_tokens":65}}',
        ]
    )
    parsed = parse_codex_jsonl_events(raw)
    assert len(parsed["tool_actions"]) == 1
    assert parsed["tool_actions"][0].tool_name == "command_execution"
    assert parsed["prompt_tokens"] == 420
    assert parsed["completion_tokens"] == 65


def test_parse_claude_stream_json() -> None:
    raw = "\n".join(
        [
            '{"type":"assistant","message":{"usage":{"input_tokens":310,"output_tokens":45},"content":[{"type":"tool_use","name":"view_file","input":{"path":"cache.py"}}]}}',
            '{"type":"result","total_cost_usd":0.0021,"usage":{"input_tokens":310,"output_tokens":45}}',
        ]
    )
    parsed = parse_claude_stream_json(raw)
    assert len(parsed["tool_actions"]) == 1
    assert parsed["tool_actions"][0].tool_name == "view_file"
    assert parsed["cost_usd"] == 0.0021


def test_parse_openai_fenced_json_fallback() -> None:
    msg = {"content": 'Let us inspect first.\n```json\n{"tool": "shell", "args": {"command": "ls"}}\n```'}
    calls, _ = parse_openai_tool_calls(msg)
    assert calls[0][1] == "shell"
    assert calls[0][2] == {"command": "ls"}
    assert CodexCliHarness().harness_version == "0.42.0"
    assert ClaudeCodeCliHarness().harness_version == "1.0.88"
