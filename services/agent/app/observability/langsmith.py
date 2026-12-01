"""Apply LangSmith tracing environment variables at process startup."""

import os

from app.config import settings


def apply_langsmith_env() -> None:
    """
    Push LangSmith settings into os.environ before LangGraph / LLM runs.

    LangChain reads LANGSMITH_* at runtime; no custom metrics server in v1.
    """
    if not settings.langsmith_tracing:
        os.environ.pop("LANGSMITH_TRACING", None)
        return

    os.environ["LANGSMITH_TRACING"] = "true"
    if settings.langsmith_api_key:
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key
    if settings.langsmith_project:
        os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
        os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project


def tracing_status() -> dict[str, str | bool]:
    """Safe summary for /health and debug (never exposes API keys)."""
    enabled = settings.langsmith_tracing and bool(settings.langsmith_api_key)
    return {
        "configured": settings.langsmith_tracing,
        "active": enabled,
        "project": settings.langsmith_project if enabled else "",
    }