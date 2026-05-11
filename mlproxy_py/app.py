from __future__ import annotations

import asyncio
import time
from typing import Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .router import ModelRouter
from .proxy import forward_json
from .batching import BatchQueue
from .metrics import REQ_COUNT, REQ_LATENCY, BACKEND_LATENCY, metrics_response


def create_app(router: ModelRouter, model_cfg: dict, metrics_enabled: bool, metrics_path: str) -> FastAPI:
    app = FastAPI(title="mlproxy-py")

    batch_queues: Dict[str, BatchQueue] = {}

    for model, cfg in model_cfg.items():
        batching = cfg.batching
        if batching.enabled:
            batch_queues[model] = BatchQueue(
                max_batch_size=batching.max_batch_size,
                max_wait_ms=batching.max_wait_ms,
            )

    async def batch_worker(model: str):
        q = batch_queues[model]
        while True:
            batch = await q.collect_batch()
            if not batch:
                continue

            backend = router.choose_backend(model)
            if not backend:
                for item in batch:
                    item.future.set_exception(RuntimeError("No healthy backend"))
                continue

            payloads = [item.payload for item in batch]

            try:
                result = await forward_json(backend, model, {"batch": payloads})
                results = result.get("results") or []
                for i, item in enumerate(batch):
                    item.future.set_result(results[i] if i < len(results) else result)
            except Exception as e:
                for item in batch:
                    item.future.set_exception(e)

    @app.on_event("startup")
    async def startup():
        for model in batch_queues.keys():
            asyncio.create_task(batch_worker(model))

    @app.post("/infer/{model}")
    async def infer(model: str, request: Request):
        if model not in router.pools:
            raise HTTPException(status_code=404, detail="Model not found")

        payload = await request.json()

        backend = router.choose_backend(model)
        if not backend:
            raise HTTPException(status_code=503, detail="No healthy backend")

        start = time.perf_counter()
        try:
            if model in batch_queues and "batch" not in payload:
                data = await batch_queues[model].add(payload)
            else:
                data = await forward_json(backend, model, payload)
        except Exception as e:
            raise HTTPException(status_code=502, detail=str(e))

        latency = time.perf_counter() - start

        REQ_COUNT.labels(model=model, backend=backend.url, status="200").inc()
        REQ_LATENCY.labels(model=model, backend=backend.url).observe(latency)
        BACKEND_LATENCY.labels(model=model, backend=backend.url).set(backend.last_latency_ms)

        return JSONResponse(content=data)

    if metrics_enabled:
        @app.get(metrics_path)
        async def metrics():
            return metrics_response()

    return app
