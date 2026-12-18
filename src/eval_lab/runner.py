"""Concurrent and deterministic benchmark runner across tasks, models, harnesses, and repeated trials."""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Optional, Sequence

from .analysis.failure_modes import classify_failure_mode
from .harnesses.base import AgentHarness
from .sandbox import TaskSandbox
from .schema import TaskSpec, TrialTrace
from .verification.runner import verify_sandbox


def execute_single_trial(
    task: TaskSpec,
    harness: AgentHarness,
    model_id: str,
    trial_idx: int,
    seed: int,
    temperature: float = 0.2,
    max_turns: int = 6,
    use_docker: bool = False,
    run_mutations: bool = False,
) -> TrialTrace:
    t0 = time.perf_counter()
    with TaskSandbox(task, use_docker=use_docker) as sb:
        run_res = harness.run_task(
            task=task,
            sandbox=sb,
            model_id=model_id,
            seed=seed,
            temperature=temperature,
            max_turns=max_turns,
        )
        diff = sb.get_git_diff()
        ver = verify_sandbox(sb, task, run_mutations=run_mutations)
    wall = round(time.perf_counter() - t0, 3)
    fmode = classify_failure_mode(run_res, ver)
    solved = ver.fully_verified and (fmode.value == "PASS")

    return TrialTrace(
        task_id=task.task_id,
        language=task.language,
        category=task.category,
        difficulty_tier=task.difficulty_tier,
        model_id=model_id,
        harness_id=harness.harness_id,
        harness_version=harness.harness_version,
        trial_idx=trial_idx,
        seed=seed,
        tool_actions=run_res.tool_actions,
        num_tool_calls=len(run_res.tool_actions),
        prompt_tokens=run_res.prompt_tokens,
        completion_tokens=run_res.completion_tokens,
        total_tokens=run_res.prompt_tokens + run_res.completion_tokens,
        cost_usd=run_res.cost_usd,
        latency_s=wall,
        human_interventions=run_res.human_interventions,
        intervention_reasons=run_res.intervention_reasons,
        git_diff=diff[:12000],
        harness_error=run_res.error,
        hit_tool_budget=run_res.hit_tool_budget,
        verification=ver,
        failure_mode=fmode,
        solved=solved,
    )


def run_benchmark_matrix(
    tasks: Sequence[TaskSpec],
    harness: AgentHarness,
    model_id: str,
    seeds: Sequence[int] = (11,),
    temperature: float = 0.2,
    max_turns: int = 6,
    use_docker: bool = False,
    run_mutations: bool = False,
    max_workers: int = 1,
    traces_out: Optional[Path] = None,
    append: bool = False,
) -> List[TrialTrace]:
    jobs = [
        (t, idx, s)
        for idx, s in enumerate(seeds)
        for t in tasks
    ]
    traces: List[TrialTrace] = []

    if max_workers <= 1:
        for idx, (task, t_idx, seed) in enumerate(jobs, 1):
            tr = execute_single_trial(
                task=task,
                harness=harness,
                model_id=model_id,
                trial_idx=t_idx,
                seed=seed,
                temperature=temperature,
                max_turns=max_turns,
                use_docker=use_docker,
                run_mutations=run_mutations,
            )
            traces.append(tr)
            print(
                f"[{harness.harness_id} | {model_id.split('/')[-1]}] [{idx}/{len(jobs)}] "
                f"{task.task_id} (seed={seed}): solved={tr.solved} mode={tr.failure_mode.value} "
                f"calls={tr.num_tool_calls} tok={tr.total_tokens} t={tr.latency_s}s",
                flush=True,
            )
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = {
                pool.submit(
                    execute_single_trial,
                    task,
                    harness,
                    model_id,
                    t_idx,
                    seed,
                    temperature,
                    max_turns,
                    use_docker,
                    run_mutations,
                ): (task, t_idx, seed)
                for task, t_idx, seed in jobs
            }
            done_cnt = 0
            for fut in as_completed(futs):
                tr = fut.result()
                traces.append(tr)
                done_cnt += 1
                print(
                    f"[{harness.harness_id} | {model_id.split('/')[-1]}] [{done_cnt}/{len(jobs)}] "
                    f"{tr.task_id} (seed={tr.seed}): solved={tr.solved} mode={tr.failure_mode.value} "
                    f"calls={tr.num_tool_calls} tok={tr.total_tokens} t={tr.latency_s}s",
                    flush=True,
                )

    traces.sort(key=lambda r: (r.trial_idx, r.task_id))
    if traces_out is not None:
        traces_out.parent.mkdir(parents=True, exist_ok=True)
        mode = "a" if append and traces_out.exists() else "w"
        with traces_out.open(mode, encoding="utf-8") as fh:
            for tr in traces:
                fh.write(tr.model_dump_json() + "\n")
    return traces


def load_traces_jsonl(path: Path) -> List[TrialTrace]:
    return [
        TrialTrace.model_validate_json(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
