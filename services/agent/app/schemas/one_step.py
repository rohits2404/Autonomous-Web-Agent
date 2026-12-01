from pydantic import BaseModel, Field, HttpUrl

from app.schemas.action import AgentAction


class OneStepRequest(BaseModel):
    prompt: str = Field(min_length=1, description="User goal for this single LLM step.")
    url: HttpUrl = Field(description="Allowlisted page URL to observe.")
    execute: bool = Field(
        default=False,
        description="When true, run the proposed action on the browser before returning.",
    )


class OneStepResponse(BaseModel):
    title: str
    final_url: str
    element_count: int
    snapshot_text: str
    proposed_action: AgentAction
    execution: dict | None = Field(
        default=None,
        description="Present when execute=true and the action ran successfully.",
    )
    execution_error: str | None = Field(
        default=None,
        description="Present when execute=true but the action failed.",
    )