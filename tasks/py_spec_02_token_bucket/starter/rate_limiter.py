from typing import Callable


class HierarchicalRateLimiter:
    def __init__(self, global_cap: float, global_refill_per_s: float, clock: Callable[[], float]) -> None:
        self.global_cap = global_cap
        self.global_refill_per_s = global_refill_per_s
        self.clock = clock

    def configure_tenant(self, tenant_id: str, capacity: float, refill_per_s: float) -> None:
        raise NotImplementedError

    def allow(self, tenant_id: str, cost: float = 1.0) -> bool:
        raise NotImplementedError

    def available(self, tenant_id: str) -> float:
        raise NotImplementedError
