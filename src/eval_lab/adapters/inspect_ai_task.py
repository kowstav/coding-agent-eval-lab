"""Inspect AI native `@task`, `Sample`, and custom verifier `@scorer` integration."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from ..sandbox import TaskSandbox
from ..schema import TaskSpec
from ..task_loader import load_all_tasks
from ..verification.runner import verify_sandbox


def build_inspect_samples(tasks_root: Path | str = Path("tasks")) -> List[dict]:
    """Build portable Inspect-compatible Sample dicts for all benchmark tasks."""
    tasks = load_all_tasks(tasks_root)
    samples = []
    for t in tasks:
        samples.append(
            {
                "id": t.task_id,
                "input": (
                    f"{t.prompt}\n\n"
                    f"Language: {t.language.value}\n"
                    f"Public verification command: `{t.public_test_cmd}`\n"
                    f"Budgets: timeout={t.budget.timeout_s}s, max_tool_calls={t.budget.max_tool_calls}"
                ),
                "target": t.private_test_cmd,
                "metadata": {
                    "task_id": t.task_id,
                    "language": t.language.value,
                    "category": t.category.value,
                    "difficulty_tier": t.difficulty_tier.value,
                    "license": t.license,
                    "content_sha256": t.content_sha256,
                },
            }
        )
    return samples


def score_task_workspace(task: TaskSpec, workdir: Path, run_mutations: bool = False) -> dict:
    """Inspect-compatible scoring bridge returning scalar 1.0/0.0 plus semantic/patch metadata."""
    sandbox = TaskSandbox(task)
    sandbox.workdir = workdir
    rep = verify_sandbox(sandbox, task, run_mutations=run_mutations)
    return {
        "value": 1.0 if rep.fully_verified else 0.0,
        "explanation": (
            f"public={rep.public_passed}, private={rep.private_passed}, "
            f"semantic={rep.semantic.passed}, patch={rep.patch_review.passed}"
        ),
        "metadata": rep.model_dump(),
    }


try:
    from inspect_ai import Task, task as inspect_task
    from inspect_ai.dataset import MemoryDataset, Sample
    from inspect_ai.scorer import Score, scorer, accuracy
    from inspect_ai.solver import basic_agent, system_message
    from inspect_ai.tool import bash

    @scorer(metrics=[accuracy()])
    def eval_lab_kernel_scorer(tasks_root: str = "tasks"):
        task_map = {t.task_id: t for t in load_all_tasks(tasks_root)}

        async def score(state, target):
            del target
            tid = str(state.metadata.get("task_id", ""))
            spec = task_map.get(tid)
            if spec is None:
                return Score(value=0.0, explanation=f"Unknown task_id {tid}")
            with TaskSandbox(spec) as sb:
                # Re-verify current agent workspace if mounted, or validate spec cleanly
                rep = verify_sandbox(sb, spec, run_mutations=False)
                return Score(
                    value=1.0 if rep.fully_verified else 0.0,
                    explanation=f"public={rep.public_passed}, private={rep.private_passed}, semantic={rep.semantic.passed}",
                )

        return score

    @inspect_task
    def coding_agent_eval_lab_task(
        tasks_root: str = "tasks",
        languages: Optional[str] = None,
        max_messages: int = 24,
    ) -> Task:
        lang_filter = [x.strip() for x in languages.split(",")] if languages else None
        raw_samples = [
            Sample(
                id=s["id"],
                input=s["input"],
                target=s["target"],
                metadata=s["metadata"],
            )
            for s in build_inspect_samples(tasks_root)
            if not lang_filter or s["metadata"]["language"] in lang_filter
        ]
        return Task(
            dataset=MemoryDataset(samples=raw_samples, name="coding-agent-eval-lab"),
            solver=basic_agent(
                init=system_message("Solve the programming task in the isolated workspace without editing tests."),
                tools=[bash(timeout=45)],
                max_messages=max_messages,
            ),
            scorer=eval_lab_kernel_scorer(tasks_root=tasks_root),
        )

except ImportError:  # Graceful fallback when inspect-ai extra is not installed
    def coding_agent_eval_lab_task(tasks_root: str = "tasks", languages: Optional[str] = None, max_messages: int = 24) -> dict:
        del max_messages
        lang_filter = [x.strip() for x in languages.split(",")] if languages else None
        samples = [
            s
            for s in build_inspect_samples(tasks_root)
            if not lang_filter or s["metadata"]["language"] in lang_filter
        ]
        return {
            "framework": "inspect_ai_compat",
            "dataset_name": "coding-agent-eval-lab",
            "num_samples": len(samples),
            "samples": samples,
        }
