import pathlib, sys, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from rate_limiter import HierarchicalRateLimiter


def test_atomic_global_tenant_deduction_and_refill() -> None:
    t = [0.0]
    rl = HierarchicalRateLimiter(4.0, 1.0, lambda: t[0])
    rl.configure_tenant("a", 10.0, 10.0)
    rl.configure_tenant("b", 10.0, 10.0)

    assert rl.allow("a", 3.0) is True
    # Tenant b has 10.0 tokens, but global only has 1.0 left -> deny WITHOUT debiting b
    assert rl.allow("b", 2.0) is False
    assert rl.available("b") == 10.0

    t[0] = 2.0  # global refills +2 -> 3.0
    assert rl.allow("b", 2.0) is True
    assert rl.available("b") == 8.0


def test_validation() -> None:
    rl = HierarchicalRateLimiter(5.0, 1.0, lambda: 0.0)
    with pytest.raises(KeyError):
        rl.allow("missing")
    rl.configure_tenant("x", 5.0, 1.0)
    with pytest.raises(ValueError):
        rl.allow("x", 0.0)
