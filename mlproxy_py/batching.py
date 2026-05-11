from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class BatchRequest:
    payload: Dict[str, Any]
    future: asyncio.Future


class BatchQueue:
    def __init__(self, max_batch_size: int, max_wait_ms: int):
        self.max_batch_size = max_batch_size
        self.max_wait_ms = max_wait_ms
        self._queue: asyncio.Queue[BatchRequest] = asyncio.Queue()

    async def add(self, payload: Dict[str, Any]) -> Any:
        loop = asyncio.get_event_loop()
        fut = loop.create_future()
        await self._queue.put(BatchRequest(payload=payload, future=fut))
        return await fut

    async def collect_batch(self) -> List[BatchRequest]:
        batch: List[BatchRequest] = []
        try:
            first = await asyncio.wait_for(self._queue.get(), timeout=self.max_wait_ms / 1000.0)
            batch.append(first)
        except asyncio.TimeoutError:
            return batch

        start = asyncio.get_event_loop().time()
        while len(batch) < self.max_batch_size:
            remaining = (self.max_wait_ms / 1000.0) - (asyncio.get_event_loop().time() - start)
            if remaining <= 0:
                break
            try:
                item = await asyncio.wait_for(self._queue.get(), timeout=remaining)
                batch.append(item)
            except asyncio.TimeoutError:
                break

        return batch
