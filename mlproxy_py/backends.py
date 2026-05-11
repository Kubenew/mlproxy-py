from __future__ import annotations

from dataclasses import dataclass, field
import time


@dataclass
class Backend:
    url: str
    healthy: bool = True
    last_latency_ms: float = 9999.0
    active_requests: int = 0
    last_seen: float = field(default_factory=lambda: time.time())

    def score(self) -> float:
        # Lower score is better
        return self.last_latency_ms + (self.active_requests * 5.0)
