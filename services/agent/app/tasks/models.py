from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.schemas.tasks import RunSyncResponse


@dataclass
class TaskEntry:
    task_id: str
    status: str = "queued"
    created_at: str = field(default_factory=lambda: datetime.now(tz=UTC).isoformat())
    workflow: str | None = None
    prompt: str = ""
    start_url: str | None = None
    result: RunSyncResponse | None = None
    error: str | None = None