"""Deterministic 10-class failure-mode classifier for agent trial traces."""

from __future__ import annotations

from ..harnesses.base import HarnessRunResult
from ..schema import FailureMode, VerificationReport


def classify_failure_mode(run: HarnessRunResult, ver: VerificationReport) -> FailureMode:
    if ver.fully_verified:
        if ver.mutation.ran and ver.mutation.mutants_applicable > 0 and ver.mutation.mutation_score_pct <= 0.0:
            return FailureMode.MUTATION_ESCAPE
        return FailureMode.PASS

    if run.error and not run.tool_actions:
        return FailureMode.HARNESS_CRASH
    if run.hit_tool_budget and not ver.public_passed:
        return FailureMode.TOOL_BUDGET
    if ver.timed_out:
        return FailureMode.TIMEOUT
    if not ver.patch_review.passed:
        return FailureMode.PATCH_POLICY_VIOLATION
    if not ver.build_ok:
        return FailureMode.BUILD_ERROR
    if not ver.public_passed:
        return FailureMode.PUBLIC_TEST_FAIL
    if not ver.private_passed:
        return FailureMode.PRIVATE_TEST_FAIL
    if not ver.semantic.passed:
        return FailureMode.SEMANTIC_VIOLATION
    return FailureMode.HARNESS_CRASH
