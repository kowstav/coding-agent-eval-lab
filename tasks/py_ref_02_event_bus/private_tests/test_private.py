import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from event_bus import EventBus


def test_instance_isolation_and_unsubscribe() -> None:
    b1 = EventBus()
    b2 = EventBus()
    out1, out2 = [], []
    unsub = b1.subscribe("evt", out1.append)
    b2.subscribe("evt", out2.append)
    b1.publish("evt", "m1")
    assert out1 == ["m1"] and out2 == []
    unsub()
    unsub()  # idempotent
    assert b1.publish("evt", "m2") == 0
    assert out1 == ["m1"]


def test_error_isolation_and_replay_capacity() -> None:
    bus = EventBus(replay_capacity=2)
    bus.publish("log", "a")
    bus.publish("log", "b")
    bus.publish("log", "c")
    assert bus.history("log") == ["b", "c"]

    replayed = []
    bus.subscribe("log", replayed.append, replay_last=True)
    assert replayed == ["b", "c"]

    def bad(_x):
        raise RuntimeError("boom")

    ok_items = []
    bus.subscribe("x", bad)
    bus.subscribe("x", ok_items.append)
    delivered = bus.publish("x", 99)
    assert delivered == 1
    assert ok_items == [99]
    assert len(bus.errors) == 1 and bus.errors[0][0] == "x"
