from collections import defaultdict, deque
from typing import Dict, List, Sequence, Tuple


class CycleError(ValueError):
    pass


def schedule_tasks(tasks: Sequence[str], deps: Sequence[Tuple[str, str]]) -> List[str]:
    adj: Dict[str, List[str]] = defaultdict(list)
    indeg: Dict[str, int] = {t: 0 for t in tasks}
    for u, v in deps:
        adj[u].append(v)
        indeg[v] = indeg.get(v, 0) + 1

    q = deque([t for t in tasks if indeg[t] == 0])
    order: List[str] = []
    while q:
        cur = q.popleft()
        order.append(cur)
        for nxt in adj[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    return order
