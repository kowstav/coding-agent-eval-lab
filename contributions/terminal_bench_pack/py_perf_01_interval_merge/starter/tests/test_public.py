import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from intervals import count_covered_points, merge_intervals


def test_small_merge() -> None:
    assert merge_intervals([(5, 8), (1, 3), (3, 5), (10, 12)]) == [(1, 8), (10, 12)]
    assert count_covered_points([(1, 3), (5, 7)], [0, 1, 3, 4, 6, 8]) == 3
