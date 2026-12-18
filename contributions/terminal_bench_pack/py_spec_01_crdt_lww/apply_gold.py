import pathlib, sys
GOLD = '''from typing import Dict, Set, Tuple


class LWWSet:
    def __init__(self) -> None:
        self.add_set: Dict[str, Tuple[int, str]] = {}
        self.remove_set: Dict[str, Tuple[int, str]] = {}

    def add(self, elem: str, ts: int, replica_id: str) -> None:
        ver = (ts, replica_id)
        if elem not in self.add_set or ver > self.add_set[elem]:
            self.add_set[elem] = ver

    def remove(self, elem: str, ts: int, replica_id: str) -> None:
        ver = (ts, replica_id)
        if elem not in self.remove_set or ver > self.remove_set[elem]:
            self.remove_set[elem] = ver

    def contains(self, elem: str) -> bool:
        if elem not in self.add_set:
            return False
        if elem not in self.remove_set:
            return True
        return self.add_set[elem] >= self.remove_set[elem]

    def elements(self) -> Set[str]:
        return {k for k in self.add_set if self.contains(k)}

    def merge(self, other: "LWWSet") -> "LWWSet":
        out = LWWSet()
        for k, v in self.add_set.items():
            out.add(k, v[0], v[1])
        for k, v in other.add_set.items():
            out.add(k, v[0], v[1])
        for k, v in self.remove_set.items():
            out.remove(k, v[0], v[1])
        for k, v in other.remove_set.items():
            out.remove(k, v[0], v[1])
        return out

    def compact(self, before_ts: int) -> int:
        dead = [
            k
            for k, rver in self.remove_set.items()
            if rver[0] < before_ts and (k not in self.add_set or rver > self.add_set[k])
        ]
        for k in dead:
            self.remove_set.pop(k, None)
            self.add_set.pop(k, None)
        return len(dead)
'''
pathlib.Path(sys.argv[1], "crdt.py").write_text(GOLD, encoding="utf-8")
