"""Automated patch review: diff size, forbidden test modifications, and hygiene scoring."""

from __future__ import annotations

import re
from typing import List

from ..schema import PatchReviewReport, TaskSpec


def review_patch(git_diff: str, task: TaskSpec) -> PatchReviewReport:
    files_changed: List[str] = []
    lines_added = 0
    lines_removed = 0
    violations: List[str] = []

    current_file: str | None = None
    for line in git_diff.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            if current_file not in files_changed:
                files_changed.append(current_file)
            if task.semantic_rules.forbid_public_test_edits and (
                current_file.startswith("tests/")
                or current_file.startswith("private_tests/")
                or "/tests/" in current_file
            ):
                violations.append(f"Disallowed modification to test file: {current_file}")
        elif line.startswith("+") and not line.startswith("+++"):
            lines_added += 1
            added = line[1:]
            if re.search(r"\b(HACK|XXX_BYPASS)\b|pytest\.mark\.skip|#\[ignore\]", added):
                violations.append(f"Suspicious diff pattern in {current_file or '?'}: {added.strip()[:80]}")
        elif line.startswith("-") and not line.startswith("---"):
            lines_removed += 1

    hygiene = 100.0
    if violations:
        hygiene -= 50.0 * len(violations)
    if lines_added + lines_removed > 400:
        hygiene -= 15.0
    if len(files_changed) > 6:
        hygiene -= 10.0
    hygiene = max(0.0, round(hygiene, 2))

    return PatchReviewReport(
        passed=len(violations) == 0,
        files_changed=files_changed,
        lines_added=lines_added,
        lines_removed=lines_removed,
        policy_violations=violations,
        hygiene_score=hygiene,
    )
