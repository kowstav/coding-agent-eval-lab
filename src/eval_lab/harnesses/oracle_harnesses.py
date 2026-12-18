"""Oracle-gold and noop baselines for deterministic fail-to-pass verification in CI."""

from __future__ import annotations

import time

from ..sandbox import TaskSandbox
from ..schema import TaskSpec, ToolAction
from .base import AgentHarness, HarnessRunResult


class NoopBaselineHarness(AgentHarness):
    harness_id = "noop-baseline"
    harness_version = "1.0.0"

    def run_task(
        self,
        task: TaskSpec,
        sandbox: TaskSandbox,
        model_id: str,
        seed: int = 11,
        temperature: float = 0.0,
        max_turns: int = 1,
    ) -> HarnessRunResult:
        del task, sandbox, model_id, seed, temperature, max_turns
        return HarnessRunResult(tool_actions=[], cost_usd=0.0)


class OracleGoldHarness(AgentHarness):
    harness_id = "oracle-gold"
    harness_version = "1.0.0"

    def run_task(
        self,
        task: TaskSpec,
        sandbox: TaskSandbox,
        model_id: str,
        seed: int = 11,
        temperature: float = 0.0,
        max_turns: int = 1,
    ) -> HarnessRunResult:
        del model_id, seed, temperature, max_turns
        t0 = time.perf_counter()
        sandbox.apply_gold_solution()
        dur = round((time.perf_counter() - t0) * 1000.0, 2)
        return HarnessRunResult(
            tool_actions=[
                ToolAction(
                    step=1,
                    tool_name="apply_gold_patch",
                    arguments={"script": task.solution_script},
                    exit_code=0,
                    duration_ms=dur,
                    output_excerpt="Applied reference gold solution",
                )
            ],
            cost_usd=0.0,
        )
