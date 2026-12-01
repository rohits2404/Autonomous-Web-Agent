from fastapi import APIRouter, HTTPException, Request

from app.runtime_settings import runtime_settings
from app.schemas.runtime_settings import RuntimeSettingsResponse, UpdateRuntimeSettingsRequest
from app.tasks.store import task_store

router = APIRouter(prefix="/settings", tags=["settings"])


def _active_run_in_flight() -> bool:
    for entry in task_store.list_recent(limit=30):
        if entry.status in ("queued", "running"):
            return True
    return False


def _to_response() -> RuntimeSettingsResponse:
    snap = runtime_settings.snapshot()
    return RuntimeSettingsResponse(
        agent_max_steps=snap.agent_max_steps,
        headless=snap.headless,
        env_defaults=snap.env_defaults,
    )


@router.get("", response_model=RuntimeSettingsResponse)
async def get_runtime_settings() -> RuntimeSettingsResponse:
    """Current max-steps and headless flags (UI settings; keys stay in env)."""
    return _to_response()


@router.patch("", response_model=RuntimeSettingsResponse)
async def update_runtime_settings(
    body: UpdateRuntimeSettingsRequest,
    request: Request,
) -> RuntimeSettingsResponse:
    headless_changed = body.headless is not None and body.headless != runtime_settings.headless
    if headless_changed and _active_run_in_flight():
        raise HTTPException(
            status_code=409,
            detail="Wait for the current search to finish before changing headless mode.",
        )

    if body.agent_max_steps is not None:
        runtime_settings.set_agent_max_steps(body.agent_max_steps)
    if body.headless is not None:
        runtime_settings.set_headless(body.headless)

    if headless_changed:
        manager = request.app.state.browser_manager
        await manager.restart()

    return _to_response()