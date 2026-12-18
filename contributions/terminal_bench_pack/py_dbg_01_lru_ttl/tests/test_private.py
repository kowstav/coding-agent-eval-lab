import pathlib, sys, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from cache import TTLLRUCache


def test_validation() -> None:
    with pytest.raises(ValueError):
        TTLLRUCache(0, lambda: 0.0)
    c = TTLLRUCache(2, lambda: 0.0)
    with pytest.raises(ValueError):
        c.put("x", 1, 0.0)


def test_recency_update_and_expiry_boundary() -> None:
    t = [0.0]
    c = TTLLRUCache(2, lambda: t[0])
    c.put("a", 1, 5.0)
    c.put("b", 2, 10.0)
    t[0] = 2.0
    assert c.get("a") == 1  # refreshes "a", so "b" is now LRU
    c.put("c", 3, 10.0)     # must evict "b", keep "a" and "c"
    assert c.get("b") is None
    assert c.get("a") == 1
    t[0] = 5.0              # exact boundary: now >= expires_at -> expired
    assert c.get("a") is None
    assert c.size() == 1


def test_expired_purge_before_live_eviction() -> None:
    t = [0.0]
    c = TTLLRUCache(2, lambda: t[0])
    c.put("b", 2, 10.0)     # "b" is LRU yet longer-lived
    c.put("a", 1, 2.0)      # "a" is MRU yet expires sooner
    t[0] = 3.0              # "a" expired, "b" still live
    c.put("c", 3, 10.0)     # must purge expired "a" and NOT evict live "b"
    assert c.get("b") == 2
    assert c.get("c") == 3
    assert c.size() == 2


def test_overwrite_existing_moves_to_end() -> None:
    t = [0.0]
    c = TTLLRUCache(2, lambda: t[0])
    c.put("a", 1, 10.0)
    c.put("b", 2, 10.0)
    c.put("a", 99, 10.0)
    c.put("c", 3, 10.0)
    assert c.get("a") == 99
    assert c.get("b") is None
