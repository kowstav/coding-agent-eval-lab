import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scheduler import schedule_tasks


def test_linear_chain() -> None:
    assert schedule_tasks(["a", "b", "c"], [("a", "b"), ("b", "c")]) == ["a", "b", "c"]
