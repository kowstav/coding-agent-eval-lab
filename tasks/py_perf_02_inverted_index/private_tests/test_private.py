import math, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from search_index import InvertedSearchIndex


def test_parity_and_ties() -> None:
    docs = [(10, "alpha beta"), (5, "alpha beta"), (2, "gamma delta")]
    idx = InvertedSearchIndex(docs)
    res = idx.query("alpha", top_k=5)
    assert [d for d, _ in res] == [5, 10]
    assert res[0][1] > 0.1
    assert math.isclose(res[0][1], res[1][1], rel_tol=1e-9)
    assert idx.query("nonexistent") == []


def test_bm25_scale_latency() -> None:
    docs = [(i, f"common term doc{i} mod{i % 97} topic{i % 41}") for i in range(4000)]
    idx = InvertedSearchIndex(docs)
    t0 = time.perf_counter()
    for q in range(400):
        res = idx.query(f"topic{q % 41} mod{q % 97}", top_k=5)
        assert len(res) > 0
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 500.0, f"Too slow: {elapsed_ms:.1f}ms"
