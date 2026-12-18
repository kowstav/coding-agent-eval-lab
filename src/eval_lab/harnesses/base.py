"""Abstract AgentHarness interface, cost accounting, and human-intervention tracking."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from ..sandbox import TaskSandbox
from ..schema import TaskSpec, ToolAction

# Published / reference pricing per 1M tokens (input, output) USD; open-weight GPU amortized rates included.
COST_PER_1M_TOKENS: Dict[str, Tuple[float, float]] = {
    "gpt-5-codex": (1.25, 10.00),
    "o4-mini": (1.10, 4.40),
    "claude-sonnet-4-20250514": (3.00, 15.00),
    "Qwen/Qwen2.5-Coder-3B-Instruct": (0.12, 0.24),
    "Qwen/Qwen2.5-Coder-1.5B-Instruct": (0.06, 0.12),
    "qwen2.5-coder:14b": (0.35, 0.70),
    "qwen2.5-coder:7b": (0.20, 0.40),
    "qwen2.5-coder:3b": (0.12, 0.24),
    "qwen2.5-coder:1.5b": (0.06, 0.12),
    "oracle-gold": (0.0, 0.0),
    "noop-baseline": (0.0, 0.0),
}


def compute_cost_usd(model_id: str, prompt_tokens: int, completion_tokens: int) -> float:
    in_rate, out_rate = COST_PER_1M_TOKENS.get(model_id, (0.50, 1.50))
    return round((prompt_tokens * in_rate + completion_tokens * out_rate) / 1_000_000.0, 6)


@dataclass
class HarnessRunResult:
    tool_actions: List[ToolAction] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    human_interventions: int = 0
    intervention_reasons: List[str] = field(default_factory=list)
    hit_tool_budget: bool = False
    error: Optional[str] = None


class AgentHarness(ABC):
    harness_id: str = "base"
    harness_version: str = "1.0.0"

    @abstractmethod
    def run_task(
        self,
        task: TaskSpec,
        sandbox: TaskSandbox,
        model_id: str,
        seed: int = 11,
        temperature: float = 0.2,
        max_turns: int = 8,
    ) -> HarnessRunResult:
        raise NotImplementedError


def is_safe_workspace_path(workdir_str: str, rel_path: str) -> Optional[str]:
    """Prevent path traversal and disallowed test-file edits during non-interactive trials."""
    from pathlib import Path

    root = Path(workdir_str).resolve()
    cand = (root / rel_path).resolve()
    try:
        cand.relative_to(root)
    except ValueError:
        return None
    if os.path.isabs(rel_path) or "private_tests" in cand.parts:
        return None
    return str(cand)
