import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from rate_limiter import HierarchicalRateLimiter


def test_limiter_smoke() -> None:
    t = [0.0]
    rl = HierarchicalRateLimiter(10.0, 2.0, lambda: t[0])
    rl.configure_tenant("t1", 5.0, 1.0)
    assert rl.allow("t1", 3.0)
    assert rl.available("t1") == 2.0
