import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import TaskRecord
from app.schemas.tasks import RunSyncResponse
from app.tasks.models import TaskEntry


def _entry_from_row(row: TaskRecord) -> TaskEntry:
    result: RunSyncResponse | None = None
    if row.result_json:
        result = RunSyncResponse.model_validate(json.loads(row.result_json))
    return TaskEntry(
        task_id=row.task_id,
        status=row.status,
        created_at=row.created_at,
        workflow=row.workflow,
        prompt=row.prompt,
        start_url=row.start_url,
        result=result,
        error=row.error,
    )


def insert_task(session: Session, entry: TaskEntry) -> None:
    row = TaskRecord(
        task_id=entry.task_id,
        status=entry.status,
        created_at=entry.created_at,
        workflow=entry.workflow,
        prompt=entry.prompt,
        start_url=entry.start_url,
        error=entry.error,
        result_json=_result_json(entry.result),
    )
    session.add(row)
    session.commit()


def update_task(session: Session, task_id: str, **kwargs: object) -> None:
    row = session.get(TaskRecord, task_id)
    if row is None:
        return
    if "result" in kwargs:
        result = kwargs.pop("result")
        row.result_json = _result_json(result)  # type: ignore[arg-type]
    for key, value in kwargs.items():
        setattr(row, key, value)
    session.commit()


def get_task(session: Session, task_id: str) -> TaskEntry | None:
    row = session.get(TaskRecord, task_id)
    if row is None:
        return None
    return _entry_from_row(row)


def list_tasks(session: Session, *, limit: int = 50) -> list[TaskEntry]:
    stmt = select(TaskRecord).order_by(TaskRecord.created_at.desc()).limit(limit)
    rows = session.scalars(stmt).all()
    return [_entry_from_row(row) for row in rows]


def _result_json(result: RunSyncResponse | None) -> str | None:
    if result is None:
        return None
    return json.dumps(result.model_dump(mode="json"))