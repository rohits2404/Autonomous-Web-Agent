from enum import StrEnum

from pydantic import BaseModel, Field


class ActionType(StrEnum):
    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    SCROLL = "scroll"
    WAIT = "wait"
    EXTRACT = "extract"
    DONE = "done"
    NEED_HUMAN = "need_human"


class AgentAction(BaseModel):
    """Single step the browser agent should take (LLM structured output)."""

    thought: str = Field(
        default="",
        description="Brief reasoning about the current page and goal (always provide at least one sentence).",
    )
    action_type: ActionType = Field(description="Next action to perform.")
    ref: int | None = Field(
        default=None,
        description="Element ref from snapshot when action targets a ref (click/type).",
    )
    text: str | None = Field(default=None, description="Text to type when action_type is type.")
    url: str | None = Field(default=None, description="URL when action_type is navigate.")
    reason: str | None = Field(default=None, description="Optional extra context for logging.")