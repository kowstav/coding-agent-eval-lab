# Independently Reviewable Benchmark Contribution Guide

All 28 tasks in this repository are exported in standard **Terminal-Bench** format under [`contributions/terminal_bench_pack/`](../contributions/terminal_bench_pack/) and exposed natively to **Inspect AI** via [`src/eval_lab/adapters/inspect_ai_task.py`](../src/eval_lab/adapters/inspect_ai_task.py).

## Reproducing the Terminal-Bench Export & Validation
```bash
PYTHONPATH=src eval-lab export-tb --out contributions/terminal_bench_pack
```

## Reproducing the Inspect AI Task Loader
```python
from eval_lab.adapters.inspect_ai_task import coding_agent_eval_lab_task
task = coding_agent_eval_lab_task(tasks_root="tasks")
```

## Running the Pinned Commercial Codex vs. Claude Code Matrix
Set `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`, install the pinned CLIs matching [`configs/harnesses.lock.yaml`](../configs/harnesses.lock.yaml):
```bash
npm install -g @openai/codex@0.42.0 @anthropic-ai/claude-code@1.0.88
PYTHONPATH=src eval-lab run --harness codex-cli --model gpt-5-codex --seeds 11,23,37 --out results/commercial.jsonl
PYTHONPATH=src eval-lab run --harness claude-code-cli --model claude-sonnet-4-20250514 --seeds 11,23,37 --append --out results/commercial.jsonl
PYTHONPATH=src eval-lab analyze --traces results/commercial.jsonl --out results/commercial_summary.json
```
