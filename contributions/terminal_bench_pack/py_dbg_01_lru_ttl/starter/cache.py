from collections import OrderedDict
from typing import Any, Callable, Optional, Tuple


class TTLLRUCache:
    def __init__(self, capacity: int, clock: Callable[[], float]) -> None:
        self.capacity = capacity
        self.clock = clock
        self._store: OrderedDict[str, Tuple[Any, float]] = OrderedDict()

    def get(self, key: str) -> Optional[Any]:
        if key not in self._store:
            return None
        val, exp = self._store[key]
        if self.clock() > exp:
            return None
        return val

    def put(self, key: str, value: Any, ttl_s: float) -> None:
        if len(self._store) >= self.capacity:
            self._store.popitem(last=False)
        self._store[key] = (value, self.clock() + ttl_s)

    def size(self) -> int:
        return len(self._store)
