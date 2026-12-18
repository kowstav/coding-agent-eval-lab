import pathlib, sys
GOLD = '''import heapq
from collections import defaultdict
from typing import Dict, List, Sequence, Tuple


class CycleError(ValueError):
    pass


def schedule_tasks(tasks: Sequence[str], deps: Sequence[Tuple[str, str]]) -> List[str]:
    known = set(tasks)
    if len(known) != len(tasks):
        raise ValueError("Duplicate task ids")
    adj: Dict[str, List[str]] = defaultdict(list)
    indeg: Dict[str, int] = {t: 0 for t in tasks}
    seen_edges: set[Tuple[str, str]] = set()
    for u, v in deps:
        if u not in known or v not in known:
            raise CycleError(f"Unknown task edge: {(u, v)}")
        if (u, v) in seen_edges:
            continue
        seen_edges.add((u, v))
        adj[u].append(v)
        indeg[v] += 1

    heap: List[str] = [t for t in tasks if indeg[t] == 0]
    heapq.heapify(heap)
    order: List[str] = []
    while heap:
        cur = heapq.heappop(heap)
        order.append(cur)
        for nxt in adj[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                heapq.heappush(heap, nxt)
    if len(order) != len(tasks):
        raise CycleError("Cycle detected in dependency graph")
    return order
'''
pathlib.Path(sys.argv[1], "scheduler.py").write_text(GOLD, encoding="utf-8")
