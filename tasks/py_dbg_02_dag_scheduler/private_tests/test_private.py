import pathlib, sys, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from scheduler import CycleError, schedule_tasks


def test_lexicographic_ready_order() -> None:
    # b->a and d->c: initially b and d are ready; b < d -> b runs -> a becomes ready (a < d) -> a -> d -> c
    res = schedule_tasks(["d", "b", "a", "c"], [("b", "a"), ("d", "c")])
    assert res == ["b", "a", "d", "c"]


def test_cycle_raises() -> None:
    with pytest.raises(CycleError):
        schedule_tasks(["a", "b", "c"], [("a", "b"), ("b", "c"), ("c", "a")])


def test_unknown_node_raises() -> None:
    with pytest.raises(CycleError):
        schedule_tasks(["a", "b"], [("a", "missing")])


def test_duplicate_edges_deduplicated_or_handled() -> None:
    res = schedule_tasks(["c", "a", "b"], [("a", "b"), ("a", "b"), ("b", "c")])
    assert res == ["a", "b", "c"]
