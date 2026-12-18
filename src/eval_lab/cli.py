"""Command-line interface (`eval-lab`) for listing, validating, running, exporting, and analyzing tasks."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .adapters.terminal_bench import export_terminal_bench_pack, validate_terminal_bench_pack
from .analysis.dashboard import check_regression, render_dashboard_html
from .analysis.stats import analyze_traces
from .harnesses.claude_code_harness import ClaudeCodeCliHarness, ClaudeCodeProtocolHarness
from .harnesses.codex_harness import CodexCliHarness, CodexProtocolHarness
from .harnesses.oracle_harnesses import NoopBaselineHarness, OracleGoldHarness
from .runner import load_traces_jsonl, run_benchmark_matrix
from .task_loader import build_catalog, load_all_tasks


def _cmd_list(args: argparse.Namespace) -> int:
    out = Path(args.out) if args.write_catalog else None
    cat = build_catalog(args.tasks_dir, out_path=out)
    print(json.dumps({k: v for k, v in cat.items() if k != "tasks"}, indent=2))
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    langs = [x.strip() for x in args.languages.split(",")] if args.languages else None
    tasks = load_all_tasks(args.tasks_dir, languages=langs)
    if not tasks:
        print("No tasks matched.", file=sys.stderr)
        return 1

    noop_traces = run_benchmark_matrix(
        tasks, NoopBaselineHarness(), "noop-baseline", seeds=(0,), run_mutations=False, max_workers=args.workers
    )
    gold_traces = run_benchmark_matrix(
        tasks, OracleGoldHarness(), "oracle-gold", seeds=(0,), run_mutations=not args.skip_mutations, max_workers=args.workers
    )

    noop_solved = [t.task_id for t in noop_traces if t.solved]
    gold_failed = [
        {"task_id": t.task_id, "mode": t.failure_mode.value, "private_out": t.verification.private_output[-400:], "sem": t.verification.semantic.violations}
        for t in gold_traces
        if not t.solved
    ]
    mut_scores = [
        t.verification.mutation.mutation_score_pct
        for t in gold_traces
        if t.verification.mutation.ran and t.verification.mutation.mutants_applicable > 0
    ]
    low_mut = [
        {"task_id": t.task_id, "score": t.verification.mutation.mutation_score_pct, "survived": t.verification.mutation.survived_mutants}
        for t in gold_traces
        if t.verification.mutation.ran and t.verification.mutation.mutation_score_pct < 60.0
    ]

    report = {
        "tasks_checked": len(tasks),
        "noop_solved_count": len(noop_solved),
        "noop_solved_ids": noop_solved,
        "gold_solved_count": len(tasks) - len(gold_failed),
        "gold_failed": gold_failed,
        "mean_mutation_kill_pct": round(sum(mut_scores) / max(len(mut_scores), 1), 2) if mut_scores else None,
        "low_mutation_tasks": low_mut,
        "passed": (len(noop_solved) == 0 and len(gold_failed) == 0 and len(low_mut) == 0),
    }
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


def _cmd_run(args: argparse.Namespace) -> int:
    langs = [x.strip() for x in args.languages.split(",")] if args.languages else None
    tids = [x.strip() for x in args.tasks.split(",")] if args.tasks else None
    tasks = load_all_tasks(args.tasks_dir, languages=langs, task_ids=tids)
    seeds = [int(x.strip()) for x in args.seeds.split(",")]

    hmap = {
        "noop": NoopBaselineHarness(),
        "oracle": OracleGoldHarness(),
        "codex-harness": CodexProtocolHarness(base_url=args.base_url, api_key=args.api_key),
        "claude-code-harness": ClaudeCodeProtocolHarness(base_url=args.base_url, api_key=args.api_key),
        "codex-cli": CodexCliHarness(),
        "claude-code-cli": ClaudeCodeCliHarness(),
    }
    harness = hmap[args.harness]
    run_benchmark_matrix(
        tasks=tasks,
        harness=harness,
        model_id=args.model,
        seeds=seeds,
        temperature=args.temperature,
        max_turns=args.max_turns,
        use_docker=args.docker,
        run_mutations=args.mutations,
        max_workers=args.workers,
        traces_out=Path(args.out),
        append=args.append,
    )
    return 0


def _cmd_export_tb(args: argparse.Namespace) -> int:
    manifest = export_terminal_bench_pack(args.tasks_dir, args.out)
    val = validate_terminal_bench_pack(args.out)
    print(json.dumps({"manifest_total": manifest["total_tasks"], "validation": val}, indent=2))
    return 0 if val["valid"] else 1


def _cmd_analyze(args: argparse.Namespace) -> int:
    traces = load_traces_jsonl(Path(args.traces))
    summary = analyze_traces(traces)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total_traces": summary["total_traces"], "cells": summary["cells"], "factorial_2x2": summary["factorial_2x2"]}, indent=2))
    return 0


def _cmd_dashboard(args: argparse.Namespace) -> int:
    summary = json.loads(Path(args.summary).read_text(encoding="utf-8"))
    out = render_dashboard_html(summary, Path(args.out))
    print(f"Wrote dashboard -> {out}")
    return 0


def _cmd_regression_check(args: argparse.Namespace) -> int:
    base = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    cand = json.loads(Path(args.candidate).read_text(encoding="utf-8"))
    res = check_regression(base, cand, max_drop_pct=args.max_drop_pct)
    print(json.dumps(res, indent=2))
    return 0 if res["passed"] else 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="eval-lab", description="Reproducible Long-Horizon Coding-Agent Evaluation Lab")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list")
    p_list.add_argument("--tasks-dir", default="tasks")
    p_list.add_argument("--write-catalog", action="store_true")
    p_list.add_argument("--out", default="tasks/catalog.json")
    p_list.set_defaults(func=_cmd_list)

    p_val = sub.add_parser("validate")
    p_val.add_argument("--tasks-dir", default="tasks")
    p_val.add_argument("--languages", default="")
    p_val.add_argument("--workers", type=int, default=2)
    p_val.add_argument("--skip-mutations", action="store_true")
    p_val.add_argument("--out", default="")
    p_val.set_defaults(func=_cmd_validate)

    p_run = sub.add_parser("run")
    p_run.add_argument("--tasks-dir", default="tasks")
    p_run.add_argument("--languages", default="")
    p_run.add_argument("--tasks", default="")
    p_run.add_argument("--harness", required=True, choices=["noop", "oracle", "codex-harness", "claude-code-harness", "codex-cli", "claude-code-cli"])
    p_run.add_argument("--model", default="Qwen/Qwen2.5-Coder-3B-Instruct")
    p_run.add_argument("--seeds", default="11,23,37")
    p_run.add_argument("--temperature", type=float, default=0.2)
    p_run.add_argument("--max-turns", type=int, default=6)
    p_run.add_argument("--base-url", default=None)
    p_run.add_argument("--api-key", default=None)
    p_run.add_argument("--docker", action="store_true")
    p_run.add_argument("--mutations", action="store_true")
    p_run.add_argument("--workers", type=int, default=1)
    p_run.add_argument("--out", default="results/trial_traces.jsonl")
    p_run.add_argument("--append", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_tb = sub.add_parser("export-tb")
    p_tb.add_argument("--tasks-dir", default="tasks")
    p_tb.add_argument("--out", default="contributions/terminal_bench_pack")
    p_tb.set_defaults(func=_cmd_export_tb)

    p_an = sub.add_parser("analyze")
    p_an.add_argument("--traces", default="results/trial_traces.jsonl")
    p_an.add_argument("--out", default="results/factorial_summary.json")
    p_an.set_defaults(func=_cmd_analyze)

    p_db = sub.add_parser("dashboard")
    p_db.add_argument("--summary", default="results/factorial_summary.json")
    p_db.add_argument("--out", default="dashboard/index.html")
    p_db.set_defaults(func=_cmd_dashboard)

    p_rc = sub.add_parser("regression-check")
    p_rc.add_argument("--baseline", required=True)
    p_rc.add_argument("--candidate", required=True)
    p_rc.add_argument("--max-drop-pct", type=float, default=5.0)
    p_rc.set_defaults(func=_cmd_regression_check)

    args = p.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
