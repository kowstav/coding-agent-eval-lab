"""Task discovery, validation, and catalog manifest builder."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence

import yaml

from .schema import Category, DifficultyTier, Language, TaskSpec


def compute_task_sha256(task_dir: Path) -> str:
    """Deterministic SHA-256 over all source/test/config files inside a task directory."""
    h = hashlib.sha256()
    for path in sorted(task_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(task_dir).as_posix()
        if "/target/" in rel or "/.lake/" in rel or "__pycache__" in rel:
            continue
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(path.read_bytes())
        h.update(b"\x00")
    return h.hexdigest()


def load_task(task_yaml: Path) -> TaskSpec:
    raw = yaml.safe_load(task_yaml.read_text(encoding="utf-8"))
    task_dir = task_yaml.parent.resolve()
    raw["task_dir"] = str(task_dir)
    raw["content_sha256"] = compute_task_sha256(task_dir)
    return TaskSpec.model_validate(raw)


def load_all_tasks(
    tasks_root: Path | str = Path("tasks"),
    languages: Optional[Sequence[str]] = None,
    categories: Optional[Sequence[str]] = None,
    task_ids: Optional[Sequence[str]] = None,
) -> List[TaskSpec]:
    root = Path(tasks_root).resolve()
    specs: List[TaskSpec] = []
    for yml in sorted(root.glob("*/task.yaml")):
        spec = load_task(yml)
        if languages and spec.language.value not in languages:
            continue
        if categories and spec.category.value not in categories:
            continue
        if task_ids and spec.task_id not in task_ids:
            continue
        specs.append(spec)
    return specs


def build_catalog(tasks_root: Path | str = Path("tasks"), out_path: Optional[Path] = None) -> dict:
    tasks = load_all_tasks(tasks_root)
    by_lang: Dict[str, int] = {l.value: 0 for l in Language}
    by_cat: Dict[str, int] = {c.value: 0 for c in Category}
    by_tier: Dict[str, int] = {t.value: 0 for t in DifficultyTier}

    entries = []
    for t in tasks:
        by_lang[t.language.value] += 1
        by_cat[t.category.value] += 1
        by_tier[t.difficulty_tier.value] += 1
        entries.append(
            {
                "task_id": t.task_id,
                "title": t.title,
                "language": t.language.value,
                "category": t.category.value,
                "difficulty_tier": t.difficulty_tier.value,
                "license": t.license,
                "timeout_s": t.budget.timeout_s,
                "max_tool_calls": t.budget.max_tool_calls,
                "content_sha256": t.content_sha256,
            }
        )

    catalog = {
        "schema_version": "1.0",
        "license": "Apache-2.0",
        "total_tasks": len(entries),
        "by_language": by_lang,
        "by_category": by_cat,
        "by_difficulty_tier": by_tier,
        "tasks": entries,
    }
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    return catalog
