"""Terminal-Bench pack exporter and structural schema validator."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Dict, List

import yaml

from ..schema import Language, TaskSpec
from ..task_loader import load_all_tasks

BASE_DOCKERFILES = {
    Language.PYTHON: "python:3.11.11-slim-bookworm",
    Language.RUST: "rust:1.83.0-slim-bookworm",
    Language.CPP: "gcc:13.2.0-bookworm",
    Language.LEAN: "ubuntu:24.04",
}


def export_terminal_bench_pack(
    tasks_root: Path | str = Path("tasks"),
    out_dir: Path | str = Path("contributions/terminal_bench_pack"),
) -> dict:
    """Export every task as an independently reviewable Terminal-Bench task bundle."""
    tasks = load_all_tasks(tasks_root)
    out = Path(out_dir)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    exported: List[dict] = []
    for t in tasks:
        tdir = t.resolve_dir()
        dest = out / t.task_id
        dest.mkdir(parents=True, exist_ok=True)

        tb_yaml = {
            "instruction": t.prompt.strip(),
            "author_name": "kowstav",
            "author_email": "opensource@coding-agent-eval-lab.org",
            "difficulty": t.difficulty_tier.value,
            "category": t.category.value,
            "tags": [t.language.value, t.category.value, "eval-lab", "reproducible"],
            "parser_name": "pytest",
            "max_agent_timeout_sec": float(t.budget.timeout_s),
            "max_test_timeout_sec": float(t.budget.timeout_s),
            "run_tests_in_same_shell": False,
            "expert_time_estimate_min": 15 if t.difficulty_tier.value != "hard" else 30,
            "license": t.license,
            "content_sha256": t.content_sha256,
        }
        (dest / "task.yaml").write_text(yaml.safe_dump(tb_yaml, sort_keys=False), encoding="utf-8")

        base_img = BASE_DOCKERFILES[t.language]
        extra_setup = ""
        if t.language == Language.PYTHON:
            extra_setup = "RUN pip install --no-cache-dir pytest==8.3.4\n"
        elif t.language == Language.LEAN:
            extra_setup = (
                "RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*\n"
                "ENV ELAN_HOME=/opt/elan PATH=\"/opt/elan/bin:${PATH}\"\n"
                "RUN curl -sSfL https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh -s -- -y --default-toolchain leanprover/lean4:v4.36.0\n"
            )
        elif t.language in (Language.RUST, Language.CPP):
            extra_setup = "RUN apt-get update && apt-get install -y --no-install-recommends g++ python3 && rm -rf /var/lib/apt/lists/*\n"

        dockerfile = (
            f"FROM {base_img}\n"
            f"{extra_setup}"
            "WORKDIR /app\n"
            "COPY starter/ /app/\n"
        )
        (dest / "Dockerfile").write_text(dockerfile, encoding="utf-8")

        shutil.copytree(tdir / t.starter_dir, dest / "starter")
        shutil.copytree(tdir / t.private_tests_dir, dest / "tests")
        shutil.copy2(tdir / t.solution_script, dest / "apply_gold.py")

        (dest / "solution.sh").write_text(
            "#!/usr/bin/env bash\nset -euo pipefail\npython3 /app/../apply_gold.py /app || python3 apply_gold.py /app\n",
            encoding="utf-8",
        )
        (dest / "run-tests.sh").write_text(
            f"#!/usr/bin/env bash\nset -euo pipefail\ncp -r /tests/* /app/private_tests/ 2>/dev/null || true\n{t.private_test_cmd}\n",
            encoding="utf-8",
        )
        exported.append({"task_id": t.task_id, "language": t.language.value, "category": t.category.value})

    manifest = {
        "pack_name": "coding-agent-eval-lab-terminal-bench",
        "license": "Apache-2.0",
        "total_tasks": len(exported),
        "tasks": exported,
    }
    (out / "pack_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def validate_terminal_bench_pack(pack_dir: Path | str = Path("contributions/terminal_bench_pack")) -> dict:
    pack = Path(pack_dir)
    required_files = ["task.yaml", "Dockerfile", "solution.sh", "run-tests.sh"]
    errors: List[str] = []
    checked = 0

    for sub in sorted(pack.iterdir()):
        if not sub.is_dir():
            continue
        checked += 1
        for rf in required_files:
            if not (sub / rf).exists():
                errors.append(f"{sub.name}: missing {rf}")
        if not (sub / "tests").is_dir():
            errors.append(f"{sub.name}: missing tests/ directory")
        if (sub / "task.yaml").exists():
            meta = yaml.safe_load((sub / "task.yaml").read_text(encoding="utf-8"))
            for key in ("instruction", "difficulty", "category", "parser_name", "license"):
                if not meta.get(key):
                    errors.append(f"{sub.name}/task.yaml: missing required field `{key}`")

    return {"valid": len(errors) == 0 and checked >= 25, "checked_tasks": checked, "errors": errors}
