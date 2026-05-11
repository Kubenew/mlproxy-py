from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict

import httpx

from .backends import Backend

logger = logging.getLogger(__name__)

_client: httpx.AsyncClient | None = None


def _get_client() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(timeout=60)
    return _client


async def close_client():
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


async def forward_json(backend: Backend, model: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    url = backend.url.rstrip("/") + f"/infer/{model}"
    client = _get_client()

    backend.active_requests += 1
    start = time.perf_counter()
    try:
        r = await client.post(url, json=payload)
        r.raise_for_status()
        data = r.json()
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("Failed to forward request to %s for model %s", backend.url, model)
        raise
    finally:
        backend.active_requests -= 1

    backend.last_latency_ms = (time.perf_counter() - start) * 1000.0
    return data
