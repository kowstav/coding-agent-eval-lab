import pathlib, sys
GOLD = '''from dataclasses import dataclass
from typing import Callable, Dict


@dataclass
class _Bucket:
    cap: float
    rate: float
    tokens: float
    last_ts: float

    def refill(self, now: float) -> None:
        dt = max(0.0, now - self.last_ts)
        self.tokens = min(self.cap, self.tokens + dt * self.rate)
        self.last_ts = now


class HierarchicalRateLimiter:
    def __init__(self, global_cap: float, global_refill_per_s: float, clock: Callable[[], float]) -> None:
        if global_cap <= 0 or global_refill_per_s < 0:
            raise ValueError("Invalid global bucket config")
        self.clock = clock
        now = clock()
        self._global = _Bucket(global_cap, global_refill_per_s, global_cap, now)
        self._tenants: Dict[str, _Bucket] = {}

    def configure_tenant(self, tenant_id: str, capacity: float, refill_per_s: float) -> None:
        if capacity <= 0 or refill_per_s < 0:
            raise ValueError("Invalid tenant bucket config")
        now = self.clock()
        self._tenants[tenant_id] = _Bucket(capacity, refill_per_s, capacity, now)

    def allow(self, tenant_id: str, cost: float = 1.0) -> bool:
        if tenant_id not in self._tenants:
            raise KeyError(tenant_id)
        if cost <= 0:
            raise ValueError("cost must be positive")
        now = self.clock()
        self._global.refill(now)
        tb = self._tenants[tenant_id]
        tb.refill(now)
        if self._global.tokens + 1e-12 < cost or tb.tokens + 1e-12 < cost:
            return False
        self._global.tokens -= cost
        tb.tokens -= cost
        return True

    def available(self, tenant_id: str) -> float:
        if tenant_id not in self._tenants:
            raise KeyError(tenant_id)
        now = self.clock()
        tb = self._tenants[tenant_id]
        tb.refill(now)
        return tb.tokens
'''
pathlib.Path(sys.argv[1], "rate_limiter.py").write_text(GOLD, encoding="utf-8")
