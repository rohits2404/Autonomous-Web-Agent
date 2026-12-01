from typing import TypedDict

from app.schemas.tasks import StepRecord


class AgentState(TypedDict, total=False):
    """LangGraph state. The Playwright page is injected via RunnableConfig, not stored here."""

    prompt: str
    user_prompt: str
    start_url: str
    max_steps: int
    plan: str
    snapshot_text: str
    current_title: str
    current_url: str
    proposed_action: dict | None
    step_count: int
    steps: list[StepRecord]
    status: str
    message: str | None
    last_error: str | None
    items: list[dict]
    sources_used: list[str]