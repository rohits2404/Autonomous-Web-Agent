from pydantic import BaseModel


class WorkflowToolResponse(BaseModel):
    id: str
    label: str
    description: str
    example_prompt: str
    start_url: str
    sources: list[str]


class WorkflowListResponse(BaseModel):
    tools: list[WorkflowToolResponse]


class ResolvedWorkflowResponse(BaseModel):
    workflow_id: str
    label: str
    start_url: str
    sources: list[str]