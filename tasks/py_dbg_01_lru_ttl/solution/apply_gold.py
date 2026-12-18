import pathlib, sys
GOLD = '''from collections import OrderedDict
from typing import Any, Callable, Optional, Tuple


class TTLLRUCache:
    def __init__(self, capacity: int, clock: Callable[[], float]) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.clock = clock
        self._store: OrderedDict[str, Tuple[Any, float]] = OrderedDict()

    def _purge_expired(self, now: float) -> None:
        expired = [k for k, (_, exp) in self._store.items() if now >= exp]
        for k in expired:
            del self._store[k]

    def get(self, key: str) -> Optional[Any]:
        if key not in self._store:
            return None
        now = self.clock()
        val, exp = self._store[key]
        if now >= exp:
            del self._store[key]
            return None
        self._store.move_to_end(key)
        return val

    def put(self, key: str, value: Any, ttl_s: float) -> None:
        if ttl_s <= 0:
            raise ValueError("ttl_s must be positive")
        now = self.clock()
        self._purge_expired(now)
        if key in self._store:
            self._store.move_to_end(key)
        elif len(self._store) >= self.capacity:
            self._store.popitem(last=False)
        self._store[key] = (value, now + ttl_s)

    def size(self) -> int:
        self._purge_expired(self.clock())
        return len(self._store)
'''
target = pathlib.Path(sys.argv[1]) / "cache.py"
target.write_text(GOLD, encoding="utf-8")
