from pydantic import BaseModel, Field, HttpUrl

from app.schemas.action import AgentAction
from app.schemas.recommendation import RecommendationItem


class RunSyncRequest(BaseModel):
    prompt: str = Field(min_length=1)
    start_url: HttpUrl
    max_steps: int | None = Field(
        default=None,
        ge=1,
        le=50,
        description="Override AGENT_MAX_STEPS from settings when set.",
    )


class StepRecord(BaseModel):
    step: int
    proposed_action: AgentAction
    execution: dict | None = None
    execution_error: str | None = None
    page_title: str
    page_url: str


class RunSyncResponse(BaseModel):
    status: str = Field(
        description="done | need_human | max_steps_reached | error",
    )
    prompt: str
    start_url: str
    final_url: str
    final_title: str
    steps: list[StepRecord]
    message: str | None = None
    items: list[RecommendationItem] = Field(default_factory=list)
    sources_used: list[str] = Field(default_factory=list)
    steps_count: int = 0