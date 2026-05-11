from __future__ import annotations

from typing import Dict, List, Optional
from .backends import Backend


class ModelRouter:
    def __init__(self):
        self.pools: Dict[str, List[Backend]] = {}

    def register_model(self, model: str, backend_urls: List[str]):
        self.pools[model] = [Backend(url=u) for u in backend_urls]

    def choose_backend(self, model: str) -> Optional[Backend]:
        pool = self.pools.get(model) or []
        healthy = [b for b in pool if b.healthy]
        if not healthy:
            return None
        return min(healthy, key=lambda b: b.score())

    def all_backends(self) -> List[Backend]:
        out = []
        for pool in self.pools.values():
            out.extend(pool)
        return out
