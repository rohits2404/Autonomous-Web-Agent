import time

from langchain_core.runnables import RunnableConfig

from app.agent.graph import build_agent_graph, build_agent_work_graph
from app.agent.state import AgentState
from app.browser.manager import BrowserManager
from app.browser.wikipedia_helpers import bootstrap_wikipedia, reveal_reading_sections
from app.config import settings
from app.runtime_settings import runtime_settings
from app.observe.page_snapshot import build_page_snapshot
from app.runner.results import build_run_response
from app.schemas.action import ActionType, AgentAction
from app.schemas.tasks import RunSyncResponse
from app.tasks.event_bus import TaskEventBus
from app.tasks.run_control import run_control


def _step_limit(_workflow_id: str | None, max_steps: int | None) -> int:
    if max_steps is not None:
        return max_steps
    return runtime_settings.agent_max_steps


async def run_langgraph_task(
    browser_manager: BrowserManager,
    prompt: str,
    start_url: str,
    max_steps: int | None = None,
    workflow_id: str | None = None,
    task_id: str | None = None,
    event_bus: TaskEventBus | None = None,
    user_prompt: str | None = None,
) -> RunSyncResponse:
    """Run compiled LangGraph inside one Playwright tab."""
    limit = _step_limit(workflow_id, max_steps)
    prep_graph = build_agent_graph()
    work_graph = build_agent_work_graph()
    user_text = (user_prompt or prompt).strip()

    initial: AgentState = {
        "prompt": prompt,
        "user_prompt": user_text,
        "start_url": start_url,
        "max_steps": limit,
        "step_count": 0,
        "steps": [],
        "status": "running",
        "plan": "",
        "snapshot_text": "",
        "current_url": start_url,
        "current_title": "",
        "message": None,
        "last_error": None,
        "proposed_action": None,
        "items": [],
        "sources_used": [],
    }

    metadata: dict[str, str] = {}
    if task_id:
        metadata["task_id"] = task_id

    prep_state = await prep_graph.ainvoke(
        initial,
        RunnableConfig(run_name="agent-guardrail", metadata=metadata),
    )
    if prep_state.get("status") in ("rejected", "error"):
        message = prep_state.get("message") or "Prompt blocked by guardrail."
        if event_bus is not None:
            await event_bus.publish("thought", {"text": message})
            await event_bus.publish("error", {"message": message})
        return build_run_response(
            status="error",
            prompt=user_text,
            start_url=start_url,
            final_url=start_url,
            final_title="",
            steps=[],
            message=message,
            items_raw=[],
            sources_used=[],
        )

    loop_state: AgentState = {**initial, **prep_state}
    final_state: AgentState = loop_state
    last_screenshot_at = 0.0

    async def _publish_screenshot(page, *, force: bool = False) -> None:
        nonlocal last_screenshot_at
        if event_bus is None:
            return
        now = time.monotonic()
        if (
            not force
            and now - last_screenshot_at < settings.sse_screenshot_min_interval_s
        ):
            return
        last_screenshot_at = now
        snapshot = await build_page_snapshot(page, settings.max_snapshot_refs)
        await event_bus.publish(
            "screenshot",
            {
                "mime": snapshot["screenshot_mime"],
                "base64": snapshot["screenshot_base64"],
                "url": snapshot["final_url"],
                "title": snapshot["title"],
            },
        )

    async def _handle_node_update(node_name: str, update: dict, page) -> None:
        if event_bus is None or not update:
            return
        if node_name == "act" and update.get("proposed_action"):
            action = AgentAction.model_validate(update["proposed_action"])
            await event_bus.publish("thought", {"text": action.thought})
            await event_bus.publish(
                "action",
                {"action": action.model_dump(mode="json")},
            )
        if node_name == "execute":
            steps = update.get("steps") or final_state.get("steps") or []
            last_action = None
            if steps:
                last_action = steps[-1].proposed_action.action_type
            if last_action != ActionType.SCROLL:
                await _publish_screenshot(page)
        if node_name == "terminal":
            await _publish_screenshot(page, force=True)
        if node_name == "execute" and update.get("last_error"):
            await event_bus.publish("error", {"message": update["last_error"]})

    async with browser_manager.open_page(start_url) as page:
        bootstrapped = await bootstrap_wikipedia(page)
        if workflow_id == "knowledge":
            await reveal_reading_sections(page)
        await _publish_screenshot(page, force=True)

        run_prompt = prompt
        if bootstrapped:
            run_prompt = (
                f"{prompt}\n\n"
                "System: Wikipedia search was already resolved — you are on an article page. "
                "Do not navigate back to Special:Search. Use done when Further reading / "
                "Bibliography links answer the question."
            )
        loop_state["prompt"] = run_prompt

        config = RunnableConfig(
            configurable={"page": page},
            run_name="autonomous-web-agent",
            metadata=metadata,
        )
        cancelled = False
        async for chunk in work_graph.astream(loop_state, config, stream_mode="updates"):
            if run_control.is_cancelled(task_id):
                cancelled = True
                break
            if not isinstance(chunk, dict):
                continue
            for node_name, update in chunk.items():
                # LangGraph may emit `None` when a node returns no state patch (e.g. evaluate).
                if not isinstance(update, dict):
                    continue
                final_state = {**final_state, **update}
                await _handle_node_update(node_name, update, page)

    if cancelled:
        return build_run_response(
            status="cancelled",
            prompt=prompt,
            start_url=start_url,
            final_url=final_state.get("current_url") or start_url,
            final_title=final_state.get("current_title") or "",
            steps=final_state.get("steps") or [],
            message="Search stopped.",
            items_raw=final_state.get("items"),
            sources_used=final_state.get("sources_used"),
        )

    return build_run_response(
        status=final_state.get("status") or "max_steps_reached",
        prompt=prompt,
        start_url=start_url,
        final_url=final_state.get("current_url") or start_url,
        final_title=final_state.get("current_title") or "",
        steps=final_state.get("steps") or [],
        message=final_state.get("message"),
        items_raw=final_state.get("items"),
        sources_used=final_state.get("sources_used"),
    )