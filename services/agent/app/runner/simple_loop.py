from app.browser.executor import execute_action
from app.browser.manager import BrowserManager
from app.config import settings
from app.runtime_settings import runtime_settings
from app.llm.client import propose_next_action
from app.observe.page_snapshot import build_page_snapshot
from app.schemas.action import ActionType, AgentAction
from app.llm.extract import extract_recommendations
from app.runner.results import build_run_response
from app.schemas.tasks import RunSyncResponse, StepRecord


async def run_simple_loop(
    browser_manager: BrowserManager,
    prompt: str,
    start_url: str,
    max_steps: int | None = None,
) -> RunSyncResponse:
    """Blocking thought → action → observation loop without LangGraph (single browser tab)."""
    limit = max_steps if max_steps is not None else runtime_settings.agent_max_steps
    steps: list[StepRecord] = []
    status = "max_steps_reached"
    message: str | None = None
    final_title = ""
    final_url = start_url
    last_snapshot_text = ""

    async with browser_manager.open_page(start_url) as page:
        for step_index in range(1, limit + 1):
            snapshot = await build_page_snapshot(page, settings.max_snapshot_refs)
            last_snapshot_text = snapshot["snapshot_text"]
            proposed = await propose_next_action(prompt, snapshot["snapshot_text"])

            if proposed.action_type == ActionType.DONE:
                steps.append(_step_record(step_index, proposed, snapshot, None, None))
                status = "done"
                message = proposed.thought
                break

            if proposed.action_type == ActionType.NEED_HUMAN:
                steps.append(_step_record(step_index, proposed, snapshot, None, None))
                status = "need_human"
                message = proposed.reason or proposed.thought
                break

            execution: dict | None = None
            execution_error: str | None = None
            try:
                execution = await execute_action(page, proposed)
                snapshot = await build_page_snapshot(page, settings.max_snapshot_refs)
            except (ValueError, Exception) as exc:  # noqa: BLE001
                execution_error = str(exc)

            steps.append(
                _step_record(step_index, proposed, snapshot, execution, execution_error),
            )

            if execution_error:
                status = "error"
                message = execution_error
                break
        else:
            message = f"Stopped after {limit} steps without done or need_human."

        final_title = await page.title()
        final_url = page.url

    items_raw: list[dict] = []
    sources_used: list[str] = []
    if status == "done":
        try:
            ext = await extract_recommendations(
                prompt,
                last_snapshot_text,
                page_url=final_url,
            )
            items_raw = [i.model_dump(mode="json") for i in ext.items]
            sources_used = ext.sources_used
        except Exception:  # noqa: BLE001
            pass

    return build_run_response(
        status=status,
        prompt=prompt,
        start_url=start_url,
        final_url=final_url,
        final_title=final_title,
        steps=steps,
        message=message,
        items_raw=items_raw,
        sources_used=sources_used,
    )


def _step_record(
    step_index: int,
    proposed: AgentAction,
    snapshot: dict,
    execution: dict | None,
    execution_error: str | None,
) -> StepRecord:
    return StepRecord(
        step=step_index,
        proposed_action=proposed,
        execution=execution,
        execution_error=execution_error,
        page_title=snapshot["title"],
        page_url=snapshot["final_url"],
    )