from __future__ import annotations

import time
import httpx
from typing import Any, Dict

from .backends import Backend


async def forward_json(backend: Backend, model: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = backend.url.rstrip("/") + f"/infer/{model}"

    backend.active_requests += 1
    start = time.perf_counter()
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, json=payload)
            r.raise_for_status()
            data = r.json()
    finally:
        backend.active_requests -= 1

    backend.last_latency_ms = (time.perf_counter() - start) * 1000.0
    return data
