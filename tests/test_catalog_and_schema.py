from pathlib import Path
from eval_lab.task_loader import build_catalog, load_all_tasks


def test_task_count_and_language_coverage() -> None:
    tasks = load_all_tasks("tasks")
    assert len(tasks) >= 25
    assert len(tasks) == 28
    langs = {t.language.value for t in tasks}
    cats = {t.category.value for t in tasks}
    assert langs == {"python", "rust", "cpp", "lean"}
    assert cats == {"debugging", "performance", "refactoring", "spec_impl"}
    for t in tasks:
        assert t.license == "Apache-2.0"
        assert t.content_sha256 and len(t.content_sha256) == 64


def test_catalog_matches_manifest(tmp_path: Path) -> None:
    cat = build_catalog("tasks", out_path=tmp_path / "catalog.json")
    assert cat["total_tasks"] == 28
    assert cat["by_language"] == {"python": 8, "rust": 8, "cpp": 6, "lean": 6}
