"""Core typed schemas for tasks, budgets, tool traces, verification, and factorial trials."""

from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class Language(str, Enum):
    PYTHON = "python"
    RUST = "rust"
    CPP = "cpp"
    LEAN = "lean"


class Category(str, Enum):
    DEBUGGING = "debugging"
    PERFORMANCE = "performance"
    REFACTORING = "refactoring"
    SPEC_IMPL = "spec_impl"


class DifficultyTier(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class FailureMode(str, Enum):
    PASS = "PASS"
    TIMEOUT = "TIMEOUT"
    TOOL_BUDGET = "TOOL_BUDGET"
    BUILD_ERROR = "BUILD_ERROR"
    PUBLIC_TEST_FAIL = "PUBLIC_TEST_FAIL"
    PRIVATE_TEST_FAIL = "PRIVATE_TEST_FAIL"
    SEMANTIC_VIOLATION = "SEMANTIC_VIOLATION"
    MUTATION_ESCAPE = "MUTATION_ESCAPE"
    PATCH_POLICY_VIOLATION = "PATCH_POLICY_VIOLATION"
    HARNESS_CRASH = "HARNESS_CRASH"


class ResourceBudget(BaseModel):
    timeout_s: float = 45.0
    cpu_limit: float = 2.0
    memory_mb: int = 1024
    max_tool_calls: int = 16
    max_cost_usd: float = 0.50


class SemanticRules(BaseModel):
    forbidden_patterns: List[str] = Field(default_factory=list)
    required_symbols: List[str] = Field(default_factory=list)
    allow_unsafe_rust: bool = False
    forbid_public_test_edits: bool = True
    lean_target_file: Optional[str] = None
    lean_theorems: List[str] = Field(default_factory=list)


class TaskSpec(BaseModel):
    task_id: str
    title: str
    language: Language
    category: Category
    difficulty_tier: DifficultyTier
    license: str = "Apache-2.0"
    prompt: str
    public_test_cmd: str
    private_test_cmd: str
    budget: ResourceBudget = Field(default_factory=ResourceBudget)
    semantic_rules: SemanticRules = Field(default_factory=SemanticRules)
    perf_budget_ms: Optional[float] = None
    starter_dir: str = "starter"
    private_tests_dir: str = "private_tests"
    solution_script: str = "solution/apply_gold.py"
    mutations_file: str = "mutations.json"
    task_dir: Optional[str] = None
    content_sha256: Optional[str] = None

    def resolve_dir(self) -> Path:
        if not self.task_dir:
            raise ValueError(f"TaskSpec {self.task_id} has no task_dir bound")
        return Path(self.task_dir)


class ToolAction(BaseModel):
    step: int
    tool_name: str
    arguments: Dict[str, Any] = Field(default_factory=dict)
    exit_code: int = 0
    duration_ms: float = 0.0
    output_excerpt: str = ""
    human_intervention: bool = False


class SemanticReport(BaseModel):
    passed: bool
    violations: List[str] = Field(default_factory=list)
    axioms_used: List[str] = Field(default_factory=list)


class MutationReport(BaseModel):
    ran: bool = False
    mutants_total: int = 0
    mutants_applicable: int = 0
    mutants_killed: int = 0
    mutation_score_pct: float = 0.0
    survived_mutants: List[str] = Field(default_factory=list)


class PatchReviewReport(BaseModel):
    passed: bool
    files_changed: List[str] = Field(default_factory=list)
    lines_added: int = 0
    lines_removed: int = 0
    policy_violations: List[str] = Field(default_factory=list)
    hygiene_score: float = 100.0


class VerificationReport(BaseModel):
    public_passed: bool = False
    private_passed: bool = False
    build_ok: bool = True
    timed_out: bool = False
    public_output: str = ""
    private_output: str = ""
    public_duration_ms: float = 0.0
    private_duration_ms: float = 0.0
    semantic: SemanticReport = Field(default_factory=lambda: SemanticReport(passed=False))
    patch_review: PatchReviewReport = Field(default_factory=lambda: PatchReviewReport(passed=False))
    mutation: MutationReport = Field(default_factory=MutationReport)

    @property
    def fully_verified(self) -> bool:
        return (
            self.public_passed
            and self.private_passed
            and self.semantic.passed
            and self.patch_review.passed
        )


class TrialTrace(BaseModel):
    task_id: str
    language: Language
    category: Category
    difficulty_tier: DifficultyTier
    model_id: str
    harness_id: str
    harness_version: str = "1.0.0"
    trial_idx: int = 0
    seed: int = 11
    tool_actions: List[ToolAction] = Field(default_factory=list)
    num_tool_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_s: float = 0.0
    human_interventions: int = 0
    intervention_reasons: List[str] = Field(default_factory=list)
    git_diff: str = ""
    harness_error: Optional[str] = None
    hit_tool_budget: bool = False
    verification: VerificationReport = Field(default_factory=VerificationReport)
    failure_mode: FailureMode = FailureMode.HARNESS_CRASH
    solved: bool = False
