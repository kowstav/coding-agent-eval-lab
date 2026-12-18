from typing import List, Sequence, Tuple


def merge_intervals(intervals: Sequence[Tuple[int, int]]) -> List[Tuple[int, int]]:
    out: List[Tuple[int, int]] = []
    remaining = [tuple(iv) for iv in intervals]
    changed = True
    while changed:
        changed = False
        new_rem: List[Tuple[int, int]] = []
        for s, e in remaining:
            merged = False
            for idx, (ms, me) in enumerate(new_rem):
                if not (e < ms or s > me):
                    new_rem[idx] = (min(s, ms), max(e, me))
                    merged = True
                    changed = True
                    break
            if not merged:
                new_rem.append((s, e))
        remaining = new_rem
    remaining.sort()
    return remaining


def count_covered_points(intervals: Sequence[Tuple[int, int]], points: Sequence[int]) -> int:
    merged = merge_intervals(intervals)
    cnt = 0
    for p in points:
        for s, e in merged:
            if s <= p <= e:
                cnt += 1
                break
    return cnt
