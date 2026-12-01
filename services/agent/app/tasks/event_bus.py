"""In-memory pub/sub for one task's SSE stream."""

import asyncio
from typing import Any


class TaskEventBus:
    """
    In-memory pub/sub for one task run.

    Late subscribers receive buffered events, then live updates until close().
    """

    def __init__(self) -> None:
        self._events: list[dict[str, Any]] = []
        self._subscribers: set[asyncio.Queue[dict[str, Any] | None]] = set()
        self._closed = False

    @property
    def closed(self) -> bool:
        return self._closed

    async def publish(self, event_type: str, data: dict[str, Any]) -> None:
        if self._closed:
            return
        payload: dict[str, Any] = {"type": event_type, "data": data}
        self._events.append(payload)
        for queue in list(self._subscribers):
            await queue.put(payload)

    async def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for queue in list(self._subscribers):
            await queue.put(None)

    def register_subscriber(self) -> asyncio.Queue[dict[str, Any] | None]:
        queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        for past in self._events:
            queue.put_nowait(past)
        self._subscribers.add(queue)
        return queue

    def unregister_subscriber(self, queue: asyncio.Queue[dict[str, Any] | None]) -> None:
        self._subscribers.discard(queue)

    async def iter_events(self):
        queue = self.register_subscriber()
        try:
            while True:
                item = await queue.get()
                if item is None:
                    break
                yield item
        finally:
            self.unregister_subscriber(queue)