"""Server-Sent Events helpers."""

import json
from collections.abc import AsyncIterator
from typing import Any


def format_sse(event_type: str, data: dict[str, Any]) -> str:
    """Format one SSE message (event + JSON data payload)."""
    return f"event: {event_type}\ndata: {json.dumps(data, default=str)}\n\n"


async def sse_stream(events: AsyncIterator[dict[str, Any]]) -> AsyncIterator[str]:
    async for payload in events:
        event_type = payload.get("type") or "message"
        data = payload.get("data") or {}
        yield format_sse(str(event_type), data)