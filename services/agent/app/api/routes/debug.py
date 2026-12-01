from fastapi import APIRouter, HTTPException, Query, Request

from app.browser.executor import execute_action
from app.config import settings
from app.llm.client import propose_next_action
from app.observe.page_snapshot import build_page_snapshot
from app.schemas.debug import NavigateRequest, NavigateResponse
from app.schemas.one_step import OneStepRequest, OneStepResponse
from app.schemas.snapshot import PageSnapshotResponse
from app.security.allowlist import assert_url_allowed, load_allowed_hosts
from app.observability.langsmith import tracing_status
from app.security.domain_router import suggest_start_url

router = APIRouter(prefix="/debug", tags=["debug"])


@router.post("/navigate", response_model=NavigateResponse)
async def debug_navigate(body: NavigateRequest, request: Request) -> NavigateResponse:
    """Allowlisted navigation smoke test returning page metadata."""
    url = str(body.url)
    assert_url_allowed(url, settings.allowlist_path)
    manager = request.app.state.browser_manager
    result = await manager.navigate_and_extract(url)
    return NavigateResponse(**result)


@router.get("/snapshot", response_model=PageSnapshotResponse)
async def debug_snapshot(
    request: Request,
    url: str = Query(..., description="Allowlisted URL to observe"),
    persist: bool = Query(
        False,
        description="When true, also write PNG under services/agent/data/snapshots/",
    ),
) -> PageSnapshotResponse:
    """Page observation: interactable refs, snapshot text, and optional screenshot file."""
    assert_url_allowed(url, settings.allowlist_path)
    manager = request.app.state.browser_manager
    result = await manager.capture_page_snapshot(url, persist=persist)
    return PageSnapshotResponse(**result)


@router.post("/one-step", response_model=OneStepResponse)
async def debug_one_step(body: OneStepRequest, request: Request) -> OneStepResponse:
    """Single planner step: snapshot, proposed action, optional one execution."""
    url = str(body.url)
    assert_url_allowed(url, settings.allowlist_path)
    manager = request.app.state.browser_manager

    try:
        async with manager.open_page(url) as page:
            snapshot = await build_page_snapshot(page, settings.max_snapshot_refs)
            try:
                proposed = await propose_next_action(body.prompt, snapshot["snapshot_text"])
            except RuntimeError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            except Exception as exc:  # noqa: BLE001 — Groq / LangChain errors
                detail = str(exc)
                if "model" in detail.lower() and "not" in detail.lower():
                    detail = (
                        f"{detail} — set GROQ_MODEL in .env (try openai/gpt-oss-20b) "
                        "and restart the server."
                    )
                raise HTTPException(status_code=502, detail=detail) from exc

            execution: dict | None = None
            execution_error: str | None = None
            if body.execute:
                try:
                    execution = await execute_action(page, proposed)
                    snapshot = await build_page_snapshot(page, settings.max_snapshot_refs)
                except (ValueError, Exception) as exc:  # noqa: BLE001
                    execution_error = str(exc)

            return OneStepResponse(
                title=snapshot["title"],
                final_url=snapshot["final_url"],
                element_count=snapshot["element_count"],
                snapshot_text=snapshot["snapshot_text"],
                proposed_action=proposed,
                execution=execution,
                execution_error=execution_error,
            )
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/check-url")
async def debug_check_url(
    url: str = Query(..., description="URL to validate against allowlist"),
) -> dict:
    """Validate a URL against the allowlist (403 when blocked)."""
    assert_url_allowed(url, settings.allowlist_path)
    return {"allowed": True, "url": url}


@router.get("/allowlist")
async def debug_allowlist() -> dict:
    """List loaded allowlist host entries (for UI/docs)."""
    hosts = sorted(load_allowed_hosts(settings.allowlist_path))
    return {"count": len(hosts), "hosts": hosts}


@router.get("/suggest-start-url")
async def debug_suggest_start_url(
    prompt: str = Query(..., min_length=1),
) -> dict:
    """Suggest an allowlisted start URL from prompt keywords."""
    hint = suggest_start_url(prompt)
    if hint is None:
        return {"suggestion": None}
    assert_url_allowed(hint.start_url, settings.allowlist_path)
    return {
        "label": hint.label,
        "start_url": hint.start_url,
        "matched_keywords": list(hint.keywords),
    }


@router.get("/tracing")
async def debug_tracing() -> dict:
    """LangSmith tracing status (no secrets returned)."""
    return tracing_status()