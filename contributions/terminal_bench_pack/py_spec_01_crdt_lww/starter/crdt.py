from typing import Dict, List, Set, Tuple


class LWWSet:
    def __init__(self) -> None:
        self.add_set: Dict[str, Tuple[int, str]] = {}
        self.remove_set: Dict[str, Tuple[int, str]] = {}

    def add(self, elem: str, ts: int, replica_id: str) -> None:
        raise NotImplementedError

    def remove(self, elem: str, ts: int, replica_id: str) -> None:
        raise NotImplementedError

    def contains(self, elem: str) -> bool:
        raise NotImplementedError

    def elements(self) -> Set[str]:
        raise NotImplementedError

    def merge(self, other: "LWWSet") -> "LWWSet":
        raise NotImplementedError

    def compact(self, before_ts: int) -> int:
        raise NotImplementedError
