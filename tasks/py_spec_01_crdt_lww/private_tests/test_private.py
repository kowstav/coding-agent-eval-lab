import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from crdt import LWWSet


def test_add_wins_equal_ver_and_tie_break() -> None:
    s = LWWSet()
    s.add("x", 5, "r1")
    s.remove("x", 5, "r1")
    assert s.contains("x")  # equal tuple -> add bias
    s.remove("x", 5, "r2")  # "r2" > "r1" -> removed
    assert not s.contains("x")


def test_semilattice_laws() -> None:
    a, b, c = LWWSet(), LWWSet(), LWWSet()
    a.add("x", 1, "r1")
    a.add("y", 4, "r1")
    b.remove("x", 2, "r2")
    b.add("z", 3, "r1")
    c.add("x", 5, "r0")
    c.remove("y", 6, "r2")

    assert a.merge(b).elements() == b.merge(a).elements()
    assert a.merge(b).merge(c).elements() == a.merge(b.merge(c)).elements()
    assert a.merge(a).elements() == a.elements()
    assert a.contains("x")  # merge does not mutate operands


def test_tombstone_compaction() -> None:
    s = LWWSet()
    s.add("old", 1, "r1")
    s.remove("old", 5, "r1")
    s.add("tie", 5, "r1")
    s.remove("tie", 5, "r1")
    s.add("live", 10, "r1")
    s.add("recent", 2, "r1")
    s.remove("recent", 12, "r1")
    removed = s.compact(before_ts=10)
    assert removed == 1
    assert "old" not in s.add_set and "old" not in s.remove_set
    assert s.contains("tie")
    assert s.elements() == {"live", "tie"}
    assert "recent" in s.remove_set
