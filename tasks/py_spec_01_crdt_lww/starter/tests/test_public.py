import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from crdt import LWWSet


def test_crdt_smoke() -> None:
    s = LWWSet()
    s.add("k1", 10, "r1")
    assert s.contains("k1")
    s.remove("k1", 11, "r1")
    assert not s.contains("k1")
