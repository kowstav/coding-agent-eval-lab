import pathlib, sys
GOLD = '''from bisect import bisect_right
from typing import List, Sequence, Tuple


def merge_intervals(intervals: Sequence[Tuple[int, int]]) -> List[Tuple[int, int]]:
    if not intervals:
        return []
    ordered = sorted(intervals)
    out: List[Tuple[int, int]] = [ordered[0]]
    for s, e in ordered[1:]:
        ls, le = out[-1]
        if s <= le:
            if e > le:
                out[-1] = (ls, e)
        else:
            out.append((s, e))
    return out


def count_covered_points(intervals: Sequence[Tuple[int, int]], points: Sequence[int]) -> int:
    merged = merge_intervals(intervals)
    if not merged or not points:
        return 0
    starts = [iv[0] for iv in merged]
    cnt = 0
    for p in points:
        idx = bisect_right(starts, p) - 1
        if idx >= 0 and merged[idx][0] <= p <= merged[idx][1]:
            cnt += 1
    return cnt
'''
pathlib.Path(sys.argv[1], "intervals.py").write_text(GOLD, encoding="utf-8")
