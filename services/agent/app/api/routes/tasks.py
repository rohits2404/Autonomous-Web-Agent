from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request
from fastapi.responses import Response, StreamingResponse

from app.artifacts.export import export_csv, export_json, export_markdown
from app.config import settings
from app.runner.langgraph_runner import run_langgraph_task
from app.workflows.registry import resolve_workflow_run
from app.runner.simple_loop import run_simple_loop
from app.schemas.async_task import (
    CreateTaskRequest,
    CreateTaskResponse,
    ResumeTaskResponse,
    TaskListResponse,
    TaskStatusResponse,
    TaskSummary,
)
from app.tasks.models import TaskEntry
from app.schemas.tasks import RunSyncRequest, RunSyncResponse
from app.security.allowlist import assert_url_allowed
from app.streaming.sse import sse_stream
from app.tasks.event_bus import TaskEventBus
from app.tasks.run_control import run_control
from app.tasks.store import task_store

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def _run_agent_job(
    *,
    entry: TaskEntry,
    manager,
    agent_prompt: str,
    start_url: str,
    workflow_id: str | None,
    bus: TaskEventBus | None,
) -> None:
    if run_control.is_cancelled(entry.task_id):
        task_store.update(entry.task_id, status="cancelled", error="Search stopped.")
        if bus is not None:
            await bus.publish("status", {"status": "cancelled", "task_id": entry.task_id})
        return
    task_store.update(entry.task_id, status="running")
    if bus is not None:
        await bus.publish("status", {"status": "running", "task_id": entry.task_id})
    try:
        result = await run_langgraph_task(
            manager,
            agent_prompt,
            start_url,
            workflow_id=workflow_id,
            task_id=entry.task_id,
            event_bus=bus,
            user_prompt=entry.prompt,
        )
        if result.status == "cancelled":
            task_store.update(entry.task_id, status="cancelled", result=result, error=None)
            if bus is not None:
                await bus.publish("result", {"result": result.model_dump(mode="json")})
                await bus.publish("status", {"status": "cancelled", "task_id": entry.task_id})
        elif result.status == "need_human":
            task_store.update(entry.task_id, status="paused", result=result, error=None)
            if bus is not None:
                await bus.publish("result", {"result": result.model_dump(mode="json")})
                await bus.publish("status", {"status": "paused", "task_id": entry.task_id})
        elif result.status == "error":
            task_store.update(entry.task_id, status="failed", result=result, error=result.message)
            if bus is not None:
                await bus.publish("result", {"result": result.model_dump(mode="json")})
                await bus.publish("status", {"status": "failed", "task_id": entry.task_id})
        else:
            task_store.update(entry.task_id, status="completed", result=result)
            if bus is not None:
                await bus.publish("result", {"result": result.model_dump(mode="json")})
                await bus.publish("status", {"status": "completed", "task_id": entry.task_id})
    except Exception as exc:  # noqa: BLE001
        task_store.update(entry.task_id, status="failed", error=str(exc))
        if bus is not None:
            await bus.publish("error", {"message": str(exc)})
            await bus.publish("status", {"status": "failed", "task_id": entry.task_id})
    finally:
        run_control.clear(entry.task_id)
        if bus is not None:
            await bus.close()


@router.post("", response_model=CreateTaskResponse, status_code=202)
async def create_task(
    body: CreateTaskRequest,
    request: Request,
    background_tasks: BackgroundTasks,
) -> CreateTaskResponse:
    """Queue an async LangGraph run. Poll GET /tasks/{task_id} or use the SSE stream."""
    workflow_id = body.workflow
    if workflow_id:
        try:
            start_url, agent_prompt = resolve_workflow_run(workflow_id, body.prompt)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    else:
        start_url = str(body.start_url)
        agent_prompt = body.prompt

    assert_url_allowed(start_url, settings.allowlist_path)
    entry = task_store.create(
        prompt=body.prompt,
        workflow=workflow_id,
        start_url=start_url,
    )
    bus = task_store.event_bus(entry.task_id)
    manager = request.app.state.browser_manager
    if bus is not None:
        await bus.publish("status", {"status": "queued", "task_id": entry.task_id})

    async def _locked_work() -> None:
        async def _work() -> None:
            await _run_agent_job(
                entry=entry,
                manager=manager,
                agent_prompt=agent_prompt,
                start_url=start_url,
                workflow_id=workflow_id,
                bus=bus,
            )

        await task_store.run_locked(_work)

    background_tasks.add_task(_locked_work)
    return CreateTaskResponse(
        task_id=entry.task_id,
        workflow=workflow_id,
        start_url=start_url,
    )


@router.get("", response_model=TaskListResponse)
async def list_tasks(limit: int = 50) -> TaskListResponse:
    """List recent tasks (newest first) from persistent storage."""
    capped = min(max(limit, 1), 100)
    entries = task_store.list_recent(limit=capped)
    summaries: list[TaskSummary] = []
    for entry in entries:
        link_count = 0
        if entry.result and entry.result.items:
            link_count = len(entry.result.items)
        summaries.append(
            TaskSummary(
                task_id=entry.task_id,
                status=entry.status,
                created_at=entry.created_at,
                workflow=entry.workflow,
                prompt=entry.prompt,
                start_url=entry.start_url,
                link_count=link_count,
                error=entry.error,
            ),
        )
    return TaskListResponse(tasks=summaries)


@router.post("/{task_id}/cancel", status_code=202)
async def cancel_task(task_id: str) -> dict[str, str]:
    """Request cooperative stop for a queued or running task."""
    entry = task_store.get(task_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if entry.status in ("completed", "failed", "cancelled"):
        raise HTTPException(status_code=409, detail=f"Task already {entry.status}")
    run_control.request_cancel(task_id)
    bus = task_store.event_bus(task_id)
    if entry.status == "queued":
        task_store.update(task_id, status="cancelled", error="Search stopped.")
        if bus is not None:
            await bus.publish("status", {"status": "cancelled", "task_id": task_id})
            await bus.close()
    elif bus is not None:
        await bus.publish("status", {"status": "cancelling", "task_id": task_id})
    return {"task_id": task_id, "status": "cancelling"}


@router.post("/{task_id}/resume", response_model=ResumeTaskResponse, status_code=202)
async def resume_task(
    task_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
) -> ResumeTaskResponse:
    """Continue a paused (`need_human`) task from the last page URL."""
    entry = task_store.get(task_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if entry.status != "paused":
        raise HTTPException(status_code=409, detail=f"Task is not paused (status={entry.status})")
    if entry.result is None:
        raise HTTPException(status_code=400, detail="Paused task has no result payload")

    resume_url = entry.result.final_url or entry.start_url
    if not resume_url:
        raise HTTPException(status_code=400, detail="No URL to resume from")
    assert_url_allowed(resume_url, settings.allowlist_path)

    workflow_id = entry.workflow
    agent_prompt = entry.prompt
    if workflow_id:
        try:
            _, agent_prompt = resolve_workflow_run(workflow_id, entry.prompt)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    agent_prompt = (
        f"{agent_prompt}\n\n"
        "System: The user handled the manual step (sign-in, CAPTCHA, etc.). "
        "Continue from the current page toward the original goal."
    )

    bus = task_store.ensure_event_bus(task_id)
    manager = request.app.state.browser_manager
    await bus.publish("status", {"status": "running", "task_id": task_id})

    async def _locked_work() -> None:
        async def _work() -> None:
            await _run_agent_job(
                entry=entry,
                manager=manager,
                agent_prompt=agent_prompt,
                start_url=resume_url,
                workflow_id=workflow_id,
                bus=bus,
            )

        await task_store.run_locked(_work)

    background_tasks.add_task(_locked_work)
    return ResumeTaskResponse(task_id=task_id)


@router.get("/{task_id}/export")
async def export_task(
    task_id: str,
    format: Literal["json", "csv", "markdown"] = Query(default="json"),
) -> Response:
    """Download task recommendations as JSON, CSV, or Markdown."""
    entry = task_store.get(task_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if entry.result is None:
        raise HTTPException(status_code=404, detail="Task has no result to export")

    result = entry.result
    if format == "json":
        body = export_json(result)
        media_type = "application/json"
        filename = f"task-{task_id[:8]}.json"
    elif format == "csv":
        body = export_csv(result)
        media_type = "text/csv"
        filename = f"task-{task_id[:8]}.csv"
    else:
        body = export_markdown(result)
        media_type = "text/markdown"
        filename = f"task-{task_id[:8]}.md"

    return Response(
        content=body,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{task_id}/stream")
async def stream_task(task_id: str, request: Request) -> StreamingResponse:
    """Server-Sent Events for a task (status, thought, action, screenshot, result, error)."""
    entry = task_store.get(task_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Task not found")
    bus = task_store.event_bus(task_id)
    if bus is None:
        raise HTTPException(status_code=404, detail="Task event stream not found")

    async def event_generator():
        async for block in sse_stream(bus.iter_events()):
            if await request.is_disconnected():
                break
            yield block

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{task_id}", response_model=TaskStatusResponse)
async def get_task(task_id: str) -> TaskStatusResponse:
    entry = task_store.get(task_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(
        task_id=entry.task_id,
        status=entry.status,
        created_at=entry.created_at,
        workflow=entry.workflow,
        prompt=entry.prompt,
        start_url=entry.start_url,
        result=entry.result,
        error=entry.error,
    )


@router.post("/run-sync", response_model=RunSyncResponse)
async def tasks_run_sync(body: RunSyncRequest, request: Request) -> RunSyncResponse:
    """Blocking simple loop runner (debug). Waits until the run finishes."""
    start_url = str(body.start_url)
    assert_url_allowed(start_url, settings.allowlist_path)
    manager = request.app.state.browser_manager

    try:
        return await run_simple_loop(
            manager,
            body.prompt,
            start_url,
            max_steps=body.max_steps,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=str(exc)) from exc