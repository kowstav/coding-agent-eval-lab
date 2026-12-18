import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from event_bus import EventBus


def test_pub_sub_basic() -> None:
    bus = EventBus()
    seen = []
    bus.subscribe("tick", seen.append)
    assert bus.publish("tick", 42) == 1
    assert seen == [42]
