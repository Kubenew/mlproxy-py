import asyncio

import pytest

from mlproxy_py.batching import BatchQueue, BatchRequest


@pytest.mark.asyncio
async def test_add_and_collect():
    q = BatchQueue(max_batch_size=8, max_wait_ms=5000)

    async def producer():
        return await q.add({"text": "hello"})

    async def consumer():
        batch = await q.collect_batch()
        assert len(batch) == 1
        batch[0].future.set_result({"reply": "ok"})
        return batch

    result, _ = await asyncio.gather(producer(), consumer())
    assert result == {"reply": "ok"}


@pytest.mark.asyncio
async def test_collect_multiple():
    q = BatchQueue(max_batch_size=3, max_wait_ms=5000)
    loop = asyncio.get_running_loop()

    for i in range(3):
        fut = loop.create_future()
        q._queue.put_nowait(BatchRequest(payload={"n": i}, future=fut))

    batch = await q.collect_batch()
    assert len(batch) == 3
    for item in batch:
        item.future.set_result({"n": item.payload["n"]})
        assert await item.future == {"n": item.payload["n"]}


@pytest.mark.asyncio
async def test_collect_timeout():
    q = BatchQueue(max_batch_size=8, max_wait_ms=50)
    batch = await q.collect_batch()
    assert len(batch) == 0
