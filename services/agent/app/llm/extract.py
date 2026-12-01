from langchain_core.messages import HumanMessage, SystemMessage
from urllib.parse import urlparse

from app.llm.client import _chat_model, _trim_snapshot
from app.llm.structured import invoke_structured
from app.schemas.recommendation import RecommendationExtraction, RecommendationItem

EXTRACT_SYSTEM = """You extract structured recommendations from a web page snapshot.
Return 1-5 items that best answer the user's goal.
Every item MUST include a real https URL visible in the snapshot or implied by the current page.
Do not invent URLs. Do not include cart/checkout links.
If the page is a single article, return one item for that article.
Optional: summary (one line), price (if shown), source_site (hostname).
"""


async def extract_recommendations(
    user_prompt: str,
    snapshot_text: str,
    *,
    page_url: str,
) -> RecommendationExtraction:
    """LLM structured extraction validated against allowlist via RecommendationItem."""
    llm = _chat_model(json_object=True)
    snapshot_text = _trim_snapshot(snapshot_text)
    context = (
        f"User goal:\n{user_prompt[:800]}\n\nCurrent page URL:\n{page_url}\n\n"
        f"Page snapshot:\n{snapshot_text}"
    )

    messages = [SystemMessage(content=EXTRACT_SYSTEM), HumanMessage(content=context)]
    extraction = await invoke_structured(llm, RecommendationExtraction, messages)

    items: list[RecommendationItem] = []
    hosts: set[str] = set(extraction.sources_used)
    for item in extraction.items:
        host = urlparse(str(item.url)).hostname
        source = item.source_site or host
        if host:
            hosts.add(host)
        items.append(
            item.model_copy(update={"source_site": source}),
        )

    return RecommendationExtraction(
        items=items,
        sources_used=sorted(hosts),
    )