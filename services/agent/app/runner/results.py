from app.schemas.recommendation import RecommendationItem
from app.schemas.tasks import RunSyncResponse


def build_run_response(
    *,
    status: str,
    prompt: str,
    start_url: str,
    final_url: str,
    final_title: str,
    steps: list,
    message: str | None,
    items_raw: list[dict] | None,
    sources_used: list[str] | None,
) -> RunSyncResponse:
    items = [RecommendationItem.model_validate(item) for item in (items_raw or [])]
    return RunSyncResponse(
        status=status,
        prompt=prompt,
        start_url=start_url,
        final_url=final_url,
        final_title=final_title,
        steps=steps,
        message=message,
        items=items,
        sources_used=sources_used or [],
        steps_count=len(steps),
    )