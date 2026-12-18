"""Mutation testing engine: evaluates private test-suite strength against semantic mutants."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import List

from ..schema import MutationReport, TaskSpec


def run_mutation_testing(workdir: Path, task: TaskSpec) -> MutationReport:
    task_dir = task.resolve_dir()
    mut_path = task_dir / task.mutations_file
    if not mut_path.exists():
        return MutationReport(ran=False)

    mutants = json.loads(mut_path.read_text(encoding="utf-8"))
    if not mutants:
        return MutationReport(ran=False)

    total = len(mutants)
    applicable = 0
    killed = 0
    survived: List[str] = []

    for mut in mutants:
        mut_id = mut["id"]
        rel_file = mut["file"]
        target = mut["target"]
        replacement = mut["replacement"]
        src_file = workdir / rel_file
        if not src_file.exists():
            continue
        content = src_file.read_text(encoding="utf-8", errors="replace")
        if target not in content:
            continue

        applicable += 1
        tmp_dir = Path(tempfile.mkdtemp(prefix=f"mut_{task.task_id}_{mut_id}_"))
        try:
            mut_work = tmp_dir / "repo"
            shutil.copytree(
                workdir,
                mut_work,
                ignore=lambda _d, names: {n for n in names if n in ("target", ".lake", "__pycache__", ".git")},
            )
            mf = mut_work / rel_file
            mf.write_text(content.replace(target, replacement, 1), encoding="utf-8")

            env = os.environ.copy()
            env["PYTHONDONTWRITEBYTECODE"] = "1"
            env["CARGO_NET_OFFLINE"] = "true"
            shell_cmd = ["bash", "-lc", task.private_test_cmd] if os.name != "nt" else task.private_test_cmd
            proc = subprocess.run(
                shell_cmd,
                cwd=str(mut_work),
                env=env,
                shell=(os.name == "nt"),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=max(20.0, task.budget.timeout_s),
            )
            if proc.returncode != 0:
                killed += 1
            else:
                survived.append(mut_id)
        except subprocess.TimeoutExpired:
            killed += 1  # Infinite loop / timeout mutant is killed
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    score = round((killed * 100.0) / max(applicable, 1), 2) if applicable > 0 else 100.0
    return MutationReport(
        ran=True,
        mutants_total=total,
        mutants_applicable=applicable,
        mutants_killed=killed,
        mutation_score_pct=score,
        survived_mutants=survived,
    )
