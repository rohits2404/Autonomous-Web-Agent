import asyncio
import uuid

from app.db.repository import get_task as db_get_task
from app.db.repository import insert_task as db_insert_task
from app.db.repository import list_tasks as db_list_tasks
from app.db.repository import update_task as db_update_task
from app.db.session import session_factory
from app.tasks.event_bus import TaskEventBus
from app.tasks.models import TaskEntry


class TaskStore:
    """In-memory task registry with SQLite persistence."""

    def __init__(self) -> None:
        self._tasks: dict[str, TaskEntry] = {}
        self._event_buses: dict[str, TaskEventBus] = {}
        self._lock = asyncio.Lock()

    def create(
        self,
        *,
        prompt: str,
        workflow: str | None = None,
        start_url: str | None = None,
    ) -> TaskEntry:
        task_id = str(uuid.uuid4())
        entry = TaskEntry(
            task_id=task_id,
            prompt=prompt,
            workflow=workflow,
            start_url=start_url,
        )
        self._tasks[task_id] = entry
        self._event_buses[task_id] = TaskEventBus()
        with session_factory()() as session:
            db_insert_task(session, entry)
        return entry

    def event_bus(self, task_id: str) -> TaskEventBus | None:
        return self._event_buses.get(task_id)

    def ensure_event_bus(self, task_id: str) -> TaskEventBus:
        """Fresh SSE bus for resume after a paused/completed run closed the prior bus."""
        existing = self._event_buses.get(task_id)
        if existing is None or existing.closed:
            self._event_buses[task_id] = TaskEventBus()
        return self._event_buses[task_id]

    def get(self, task_id: str) -> TaskEntry | None:
        entry = self._tasks.get(task_id)
        if entry is not None:
            return entry
        with session_factory()() as session:
            loaded = db_get_task(session, task_id)
        if loaded is not None:
            self._tasks[task_id] = loaded
        return loaded

    def list_recent(self, limit: int = 50) -> list[TaskEntry]:
        with session_factory()() as session:
            return db_list_tasks(session, limit=limit)

    async def run_locked(self, work) -> None:
        async with self._lock:
            await work()

    def update(self, task_id: str, **kwargs) -> None:
        entry = self._tasks.get(task_id)
        if entry is None:
            entry = self.get(task_id)
        if entry is None:
            return
        for key, value in kwargs.items():
            setattr(entry, key, value)
        self._tasks[task_id] = entry
        with session_factory()() as session:
            db_update_task(session, task_id, **kwargs)


task_store = TaskStore()