import pathlib, sys
GOLD = '''from collections import defaultdict, deque
from typing import Any, Callable, Deque, Dict, List, Tuple


class EventBus:
    def __init__(self, replay_capacity: int = 0) -> None:
        if replay_capacity < 0:
            raise ValueError("replay_capacity must be >= 0")
        self.replay_capacity = replay_capacity
        self._subs: Dict[str, List[Tuple[int, Callable[[Any], None]]]] = defaultdict(list)
        self._history: Dict[str, Deque[Any]] = {}
        self._next_id = 0
        self.errors: List[Tuple[str, Exception]] = []

    def subscribe(self, topic: str, fn: Callable[[Any], None], replay_last: bool = False) -> Callable[[], None]:
        sub_id = self._next_id
        self._next_id += 1
        self._subs[topic].append((sub_id, fn))

        if replay_last and topic in self._history:
            for item in list(self._history[topic]):
                try:
                    fn(item)
                except Exception as exc:
                    self.errors.append((topic, exc))

        def _unsub() -> None:
            self._subs[topic] = [(sid, cb) for sid, cb in self._subs[topic] if sid != sub_id]

        return _unsub

    def publish(self, topic: str, payload: Any) -> int:
        if self.replay_capacity > 0:
            if topic not in self._history:
                self._history[topic] = deque(maxlen=self.replay_capacity)
            self._history[topic].append(payload)

        ok = 0
        for _, fn in list(self._subs.get(topic, [])):
            try:
                fn(payload)
                ok += 1
            except Exception as exc:
                self.errors.append((topic, exc))
        return ok

    def history(self, topic: str) -> List[Any]:
        if topic not in self._history:
            return []
        return list(self._history[topic])
'''
pathlib.Path(sys.argv[1], "event_bus.py").write_text(GOLD, encoding="utf-8")
