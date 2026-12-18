import pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from intervals import count_covered_points, merge_intervals


def test_edge_cases() -> None:
    assert merge_intervals([]) == []
    assert count_covered_points([], [1, 2]) == 0
    assert merge_intervals([(4, 4), (4, 4), (1, 2)]) == [(1, 2), (4, 4)]


def test_large_scale_performance() -> None:
    ivs = [(i * 3, i * 3 + 1) for i in range(7000)]
    pts = list(range(0, 21005, 2))
    t0 = time.perf_counter()
    merged = merge_intervals(ivs)
    cnt = count_covered_points(ivs, pts)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert len(merged) == 7000
    assert cnt == 7000
    assert elapsed_ms < 400.0, f"Too slow: {elapsed_ms:.1f}ms"
