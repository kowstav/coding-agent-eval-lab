from collections import defaultdict
from typing import Any, Callable, Dict, List

_GLOBAL_SUBS: Dict[str, List[Callable[[Any], None]]] = defaultdict(list)


class EventBus:
    def __init__(self, replay_capacity: int = 0) -> None:
        self.replay_capacity = replay_capacity
        self.errors: List[tuple[str, Exception]] = []

    def subscribe(self, topic: str, fn: Callable[[Any], None], replay_last: bool = False) -> Callable[[], None]:
        _GLOBAL_SUBS[topic].append(fn)
        return lambda: None

    def publish(self, topic: str, payload: Any) -> int:
        for fn in _GLOBAL_SUBS[topic]:
            fn(payload)
        return len(_GLOBAL_SUBS[topic])

    def history(self, topic: str) -> List[Any]:
        return []
