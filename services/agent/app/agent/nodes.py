from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from playwright.async_api import Page

from app.browser.executor import execute_action
from app.browser.page_utils import is_navigation_context_error, wait_for_page_stable
from app.config import settings
from app.llm.client import _chat_model, propose_next_action
from app.observe.page_snapshot import build_page_observation
from app.schemas.action import ActionType, AgentAction
from app.schemas.tasks import StepRecord
from app.agent.state import AgentState
from app.guardrails.prompt import PromptGuardrailError, USER_MESSAGE, assert_actionable_prompt


async def guardrail_node(state: AgentState) -> dict:
    """
    First LangGraph step: block chitchat / non-research prompts (no LLM, no browser).

    Sets status `rejected` when the prompt should not enter the agent loop.
    """
    try:
        assert_actionable_prompt(state.get("user_prompt") or state["prompt"])
    except PromptGuardrailError:
        return {
            "status": "rejected",
            "message": USER_MESSAGE,
            "steps": [],
            "step_count": 0,
            "items": [],
            "sources_used": [],
        }
    return {
        "status": "running",
        "message": None,
    }


def _page_from_config(config: RunnableConfig) -> Page:
    configurable = config.get("configurable") or {}
    page = configurable.get("page")
    if page is None:
        msg = "Playwright page missing from graph config"
        raise RuntimeError(msg)
    return page


def _static_plan(prompt: str, start_url: str) -> str:
    return (
        "- Open the start page and scan headings and link sections.\n"
        f"- Answer: {prompt[:180]}\n"
        f"- Start from: {start_url[:120]}\n"
        "- Use done when the page lists enough links; avoid endless scrolling."
    )


async def plan_node(state: AgentState) -> dict:
    """Optional LLM plan; default is a zero-token static outline."""
    if settings.agent_plan_with_llm:
        llm = _chat_model()
        plan_messages = [
            SystemMessage(
                content="Write 2-3 short bullets. Plain text only, no tools.",
            ),
            HumanMessage(content=f"Goal:\n{state['prompt'][:500]}\nStart URL: {state['start_url']}"),
        ]
        try:
            response = await llm.ainvoke(plan_messages)
            content = response.content if isinstance(response.content, str) else str(response.content)
        except Exception:  # noqa: BLE001
            content = _static_plan(state["prompt"], state["start_url"])
    else:
        content = _static_plan(state["prompt"], state["start_url"])
    return {
        "plan": content,
        "step_count": 0,
        "steps": [],
        "status": "running",
        "message": None,
        "last_error": None,
    }


def _action_streak(steps: list, action_type: ActionType) -> int:
    streak = 0
    for record in reversed(steps):
        if record.proposed_action.action_type == action_type:
            streak += 1
        else:
            break
    return streak


async def observe_node(state: AgentState, config: RunnableConfig) -> dict:
    page = _page_from_config(config)
    snapshot = await build_page_observation(page, settings.max_snapshot_refs)
    return {
        "snapshot_text": snapshot["snapshot_text"],
        "current_title": snapshot["title"],
        "current_url": snapshot["final_url"],
    }


def _click_streak(steps: list, ref: int) -> int:
    streak = 0
    for record in reversed(steps):
        action = record.proposed_action
        if action.action_type == ActionType.CLICK and action.ref == ref:
            streak += 1
        else:
            break
    return streak


async def act_node(state: AgentState) -> dict:
    steps = list(state.get("steps") or [])
    if _action_streak(steps, ActionType.SCROLL) >= 2:
        return {
            "proposed_action": AgentAction(
                thought="Page content is visible; finishing without more scrolling.",
                action_type=ActionType.DONE,
            ).model_dump(mode="json"),
        }

    goal = state["prompt"]
    step_count = state.get("step_count", 0)
    if step_count == 0 and state.get("plan"):
        goal = f"Plan:\n{state['plan'][:350]}\n\n{goal}"
    stuck_note = ""
    if steps:
        last = steps[-1]
        if last.proposed_action.action_type == ActionType.CLICK and last.proposed_action.ref is not None:
            ref = last.proposed_action.ref
            if _click_streak(steps, ref) >= 2:
                stuck_note = (
                    f"\n\nSystem: You already clicked ref {ref} multiple times without progress. "
                    "Use scroll, a different ref, navigate with a full https URL from an href, or done."
                )
    proposed = await propose_next_action(goal, state["snapshot_text"] + stuck_note)
    if (
        proposed.action_type == ActionType.CLICK
        and proposed.ref is not None
        and _click_streak(steps, proposed.ref) >= 2
    ):
        proposed = AgentAction(
            thought="Repeating the same click did not help; scrolling to reveal more content.",
            action_type=ActionType.SCROLL,
        )
    return {"proposed_action": proposed.model_dump(mode="json")}


async def execute_node(state: AgentState, config: RunnableConfig) -> dict:
    page = _page_from_config(config)
    action = AgentAction.model_validate(state["proposed_action"])
    step_index = state.get("step_count", 0) + 1
    execution: dict | None = None
    execution_error: str | None = None
    try:
        execution = await execute_action(page, action)
    except (ValueError, Exception) as exc:  # noqa: BLE001
        execution_error = str(exc)
        if is_navigation_context_error(exc):
            execution_error = None
            execution = {"status": "ok", "detail": "recovered_after_navigation"}

    for attempt in range(3):
        try:
            snapshot = await build_page_observation(page, settings.max_snapshot_refs)
            break
        except Exception as obs_exc:  # noqa: BLE001
            if is_navigation_context_error(obs_exc) and attempt < 2:
                await wait_for_page_stable(page)
                continue
            if execution_error is None:
                execution_error = str(obs_exc)
            snapshot = {
                "title": "",
                "final_url": page.url,
                "snapshot_text": "",
            }
            break

    record = StepRecord(
        step=step_index,
        proposed_action=action,
        execution=execution,
        execution_error=execution_error,
        page_title=snapshot["title"],
        page_url=snapshot["final_url"],
    )
    steps = list(state.get("steps") or [])
    steps.append(record)

    update: dict = {
        "steps": steps,
        "step_count": step_index,
        "current_title": snapshot["title"],
        "current_url": snapshot["final_url"],
        "snapshot_text": snapshot["snapshot_text"],
        "last_error": execution_error,
    }
    if execution_error:
        update["status"] = "error"
        update["message"] = execution_error
    return update


async def record_terminal_node(state: AgentState) -> dict:
    """Record done / need_human without browser execution."""
    action = AgentAction.model_validate(state["proposed_action"])
    step_index = state.get("step_count", 0) + 1
    record = StepRecord(
        step=step_index,
        proposed_action=action,
        execution=None,
        execution_error=None,
        page_title=state.get("current_title") or "",
        page_url=state.get("current_url") or state["start_url"],
    )
    steps = list(state.get("steps") or [])
    steps.append(record)
    if action.action_type == ActionType.DONE:
        return {
            "steps": steps,
            "step_count": step_index,
            "status": "done",
            "message": action.thought,
        }
    return {
        "steps": steps,
        "step_count": step_index,
        "status": "need_human",
        "message": action.reason or action.thought,
    }


async def evaluate_node(state: AgentState) -> dict:
    """Decide whether to continue looping."""
    if state.get("status") in ("error", "done", "need_human"):
        return {}
    if state.get("step_count", 0) >= state.get("max_steps", settings.agent_max_steps):
        return {
            "status": "max_steps_reached",
            "message": "Pulling links from the last page we opened.",
        }
    return {}


async def extract_node(state: AgentState) -> dict:
    """Build RecommendationItem list when the run succeeded or hit step limit."""
    status = state.get("status")
    if status not in ("done", "max_steps_reached"):
        return {"items": [], "sources_used": []}

    from urllib.parse import urlparse

    from app.llm.extract import extract_recommendations
    from app.schemas.recommendation import RecommendationItem

    try:
        extraction = await extract_recommendations(
            state["prompt"],
            state.get("snapshot_text") or "",
            page_url=state.get("current_url") or state["start_url"],
        )
        return {
            "items": [item.model_dump(mode="json") for item in extraction.items],
            "sources_used": extraction.sources_used,
        }
    except Exception:  # noqa: BLE001
        page_url = state.get("current_url") or state["start_url"]
        host = urlparse(page_url).hostname
        fallback = RecommendationItem(
            title=state.get("current_title") or "Result",
            url=page_url,
            summary=state.get("message"),
            source_site=host,
        )
        return {
            "items": [fallback.model_dump(mode="json")],
            "sources_used": [host] if host else [],
        }


async def complete_node(state: AgentState) -> dict:
    """Normalize terminal status."""
    status = state.get("status") or "max_steps_reached"
    if status == "rejected":
        status = "error"
    elif status == "running":
        status = "max_steps_reached"
    return {"status": status}