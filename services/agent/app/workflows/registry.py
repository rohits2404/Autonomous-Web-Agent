"""Workflow tools: map user intent to allowlisted start URLs and enriched prompts."""

from dataclasses import dataclass
from urllib.parse import quote_plus


@dataclass(frozen=True)
class WorkflowTool:
    id: str
    label: str
    description: str
    example_prompt: str
    start_url: str
    sources: tuple[str, ...]
    instructions: str


WORKFLOW_TOOLS: tuple[WorkflowTool, ...] = (
    WorkflowTool(
        id="knowledge",
        label="Articles & books",
        description="Reference pages, programming topics, history, definitions.",
        example_prompt="List well-known books and articles about the JavaScript programming language.",
        start_url="https://en.wikipedia.org/wiki/Main_Page",
        sources=("Wikipedia", "Britannica"),
        instructions=(
            "Use Wikipedia/Britannica. Open the best article, skim Further reading / Bibliography, "
            "then done — do not scroll repeatedly."
        ),
    ),
    WorkflowTool(
        id="news",
        label="News & headlines",
        description="Current events, tech or world news with article links.",
        example_prompt="Summarize today's top technology headlines with links.",
        start_url="https://www.bbc.com/news",
        sources=("BBC News", "Reuters"),
        instructions=(
            "Browse news sources. Prefer BBC News and Reuters. Return headline plus one-line summary and article links."
        ),
    ),
    WorkflowTool(
        id="marketplace",
        label="Products & marketplace",
        description="Compare items, prices when visible, product links only.",
        example_prompt="Find wireless headphones under $150 with good reviews — links only.",
        start_url="https://www.amazon.com/",
        sources=("Amazon", "eBay"),
        instructions=(
            "Compare products on marketplace sites. Links only — never cart or checkout."
        ),
    ),
    WorkflowTool(
        id="electronics",
        label="Consumer electronics",
        description="Laptops, phones, components, specs + product links.",
        example_prompt="Find 16-inch laptops with 32GB RAM under $2000.",
        start_url="https://www.bestbuy.com/",
        sources=("Best Buy", "Newegg"),
        instructions="Search electronics retailers. Return short specs when shown and product links.",
    ),
    WorkflowTool(
        id="fashion",
        label="Fashion & apparel",
        description="Clothing, shoes, style search with store links.",
        example_prompt="Find men's running shoes in size 10 under $120.",
        start_url="https://www.nike.com/",
        sources=("Nike", "ASOS"),
        instructions="Browse fashion retailers. Return title/price when visible and product links.",
    ),
    WorkflowTool(
        id="travel",
        label="Travel (info only)",
        description="Flight and hotel ideas — information and links, no booking.",
        example_prompt="Find round-trip flight options from NYC to London next month.",
        start_url="https://www.google.com/travel/flights",
        sources=("Google Flights", "Booking.com"),
        instructions="Travel research only. No bookings. Return options with links on source sites.",
    ),
    WorkflowTool(
        id="entertainment",
        label="Movies & shows",
        description="Ratings, cast notes, links to IMDb or review pages.",
        example_prompt="Find highly rated sci-fi series from the last five years.",
        start_url="https://www.imdb.com/",
        sources=("IMDb", "Rotten Tomatoes"),
        instructions="Entertainment lookup. Return title, short note, and review or info links.",
    ),
    WorkflowTool(
        id="reviews",
        label="Expert reviews",
        description="Buying guides and professional review roundups.",
        example_prompt="Best noise-cancelling headphones according to expert reviews.",
        start_url="https://www.nytimes.com/wirecutter/",
        sources=("Wirecutter", "RTINGS"),
        instructions="Synthesize expert review sites. Return recommendation summary with review links.",
    ),
)

_BY_ID: dict[str, WorkflowTool] = {tool.id: tool for tool in WORKFLOW_TOOLS}


def list_workflow_tools() -> list[WorkflowTool]:
    return list(WORKFLOW_TOOLS)


def get_workflow_tool(workflow_id: str) -> WorkflowTool | None:
    return _BY_ID.get(workflow_id)


def _search_query(user_prompt: str, *, default: str) -> str:
    return user_prompt.strip()[:240] or default


def _knowledge_start_url(user_prompt: str) -> str:
    """Wikipedia full-text search seeded from the user's question."""
    query = _search_query(user_prompt, default="JavaScript programming language")
    return (
        "https://en.wikipedia.org/w/index.php?"
        f"search={quote_plus(query)}&title=Special%3ASearch&fulltext=1"
    )


def _amazon_search_url(user_prompt: str) -> str:
    query = _search_query(user_prompt, default="products")
    return f"https://www.amazon.com/s?k={quote_plus(query)}"


def _bestbuy_search_url(user_prompt: str) -> str:
    query = _search_query(user_prompt, default="laptops")
    return f"https://www.bestbuy.com/site/searchpage.jsp?st={quote_plus(query)}"


def _hotel_prompt(user_prompt: str) -> bool:
    lower = user_prompt.lower()
    hints = (
        "hotel",
        "hotels",
        "hostel",
        "accommodation",
        "lodging",
        "stay in",
        "where to stay",
        "booking.com",
    )
    return any(h in lower for h in hints)


def _booking_search_url(user_prompt: str) -> str:
    query = _search_query(user_prompt, default="hotels")
    return f"https://www.booking.com/searchresults.html?ss={quote_plus(query)}"


def _travel_start_url(user_prompt: str, default_flights_url: str) -> str:
    if _hotel_prompt(user_prompt):
        return _booking_search_url(user_prompt)
    return default_flights_url


def resolve_workflow_run(workflow_id: str, user_prompt: str) -> tuple[str, str]:
    """
    Return (allowlisted start_url, agent prompt with workflow context).

    Raises ValueError if workflow_id is unknown.
    """
    tool = get_workflow_tool(workflow_id)
    if tool is None:
        msg = f"Unknown workflow: {workflow_id}"
        raise ValueError(msg)

    start_url = tool.start_url
    if tool.id == "knowledge":
        start_url = _knowledge_start_url(user_prompt)
    elif tool.id == "marketplace":
        start_url = _amazon_search_url(user_prompt)
    elif tool.id == "electronics":
        start_url = _bestbuy_search_url(user_prompt)
    elif tool.id == "travel":
        start_url = _travel_start_url(user_prompt, tool.start_url)

    enriched = (
        f"Workflow: {tool.label}\n"
        f"Curated sources for this run: {', '.join(tool.sources)}.\n"
        f"{tool.instructions}\n\n"
        f"User question:\n{user_prompt.strip()}"
    )
    return start_url, enriched