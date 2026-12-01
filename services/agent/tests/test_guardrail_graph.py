import asyncio

from app.agent.graph import build_agent_graph


def test_prep_graph_rejects_chitchat() -> None:
    graph = build_agent_graph()
    enriched = (
        "Workflow: Articles & books\nCurated sources: Wikipedia.\n"
        "User question:\nسلام چطوری"
    )
    out = asyncio.run(
        graph.ainvoke(
            {
                "prompt": enriched,
                "user_prompt": "سلام چطوری",
                "start_url": "https://en.wikipedia.org/wiki/Main_Page",
                "max_steps": 5,
            },
        ),
    )
    assert out.get("status") == "error"
    assert out.get("message")


def test_prep_graph_allows_research_prompt() -> None:
    graph = build_agent_graph()
    user = "Find round-trip flights NYC to London next month with links only"
    out = asyncio.run(
        graph.ainvoke(
            {
                "prompt": f"Workflow: Travel\nUser question:\n{user}",
                "user_prompt": user,
                "start_url": "https://www.google.com/travel/flights",
                "max_steps": 5,
            },
        ),
    )
    assert out.get("status") == "running"