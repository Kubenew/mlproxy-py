from __future__ import annotations

import asyncio
import logging
import time
from contextlib import asynccontextmanager
from typing import Dict, List

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from .batching import BatchQueue
from .metrics import BACKEND_LATENCY, REQ_COUNT, REQ_LATENCY, metrics_response
from .proxy import forward_json, close_client
from .router import ModelRouter

logger = logging.getLogger(__name__)


def create_app(router: ModelRouter, model_cfg: dict, metrics_enabled: bool, metrics_path: str) -> FastAPI:
    batch_queues: Dict[str, BatchQueue] = {}
    worker_tasks: List[asyncio.Task] = []

    for model, cfg in model_cfg.items():
        batching_cfg = cfg.batching
        if batching_cfg.enabled:
            batch_queues[model] = BatchQueue(
                max_batch_size=batching_cfg.max_batch_size,
                max_wait_ms=batching_cfg.max_wait_ms,
            )

    async def batch_worker(model: str):
        q = batch_queues[model]
        while True:
            try:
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
                except asyncio.CancelledError:
                    for item in batch:
                        item.future.set_exception(asyncio.CancelledError())
                    raise
                except Exception as e:
                    for item in batch:
                        item.future.set_exception(e)
            except asyncio.CancelledError:
                logger.info("Batch worker for %s stopped", model)
                break
            except Exception:
                logger.exception("Batch worker for %s crashed", model)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        for model in batch_queues:
            task = asyncio.create_task(batch_worker(model))
            worker_tasks.append(task)
        yield
        for task in worker_tasks:
            task.cancel()
        await asyncio.gather(*worker_tasks, return_exceptions=True)
        worker_tasks.clear()
        await close_client()

    app = FastAPI(title="mlproxy-py", lifespan=lifespan)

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
        except asyncio.CancelledError:
            raise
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
