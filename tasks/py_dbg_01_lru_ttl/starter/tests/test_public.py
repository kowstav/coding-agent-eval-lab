import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from cache import TTLLRUCache


def test_basic_put_get() -> None:
    t = [0.0]
    c = TTLLRUCache(2, lambda: t[0])
    c.put("a", 1, 10.0)
    assert c.get("a") == 1
    assert c.size() == 1
