from fastapi import APIRouter, HTTPException

from app.schemas.workflow import ResolvedWorkflowResponse, WorkflowListResponse, WorkflowToolResponse
from app.security.allowlist import assert_url_allowed
from app.config import settings
from app.workflows.registry import get_workflow_tool, list_workflow_tools, resolve_workflow_run

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("", response_model=WorkflowListResponse)
async def list_workflows() -> WorkflowListResponse:
    """List selectable workflow tools for the dashboard (user picks intent, not raw URL)."""
    tools = [
        WorkflowToolResponse(
            id=t.id,
            label=t.label,
            description=t.description,
            example_prompt=t.example_prompt,
            start_url=t.start_url,
            sources=list(t.sources),
        )
        for t in list_workflow_tools()
    ]
    return WorkflowListResponse(tools=tools)


@router.get("/{workflow_id}/resolve", response_model=ResolvedWorkflowResponse)
async def preview_workflow(
    workflow_id: str,
    prompt: str = "",
) -> ResolvedWorkflowResponse:
    """Preview which start URL and sources apply (optional, for UI hints)."""
    tool = get_workflow_tool(workflow_id)
    if tool is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    start_url, _ = resolve_workflow_run(workflow_id, prompt or tool.example_prompt)
    assert_url_allowed(start_url, settings.allowlist_path)
    return ResolvedWorkflowResponse(
        workflow_id=tool.id,
        label=tool.label,
        start_url=start_url,
        sources=list(tool.sources),
    )