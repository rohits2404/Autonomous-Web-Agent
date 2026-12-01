from pydantic import BaseModel, Field, HttpUrl, field_validator

from app.security.allowlist import validate_url_allowed
from app.config import settings


class RecommendationItem(BaseModel):
    """One recommendation with an allowlisted outbound link."""

    title: str = Field(min_length=1)
    url: HttpUrl
    summary: str | None = None
    price: str | None = None
    image_url: str | None = None
    source_site: str | None = None

    @field_validator("url", mode="before")
    @classmethod
    def must_be_allowlisted(cls, value: str) -> str:
        validate_url_allowed(str(value), settings.allowlist_path)
        return str(value)


class RecommendationExtraction(BaseModel):
    """Structured LLM output for final recommendations."""

    items: list[RecommendationItem] = Field(min_length=1, max_length=10)
    sources_used: list[str] = Field(default_factory=list)


class TaskResult(BaseModel):
    """Terminal payload: recommendations plus run metadata."""

    items: list[RecommendationItem]
    sources_used: list[str] = Field(default_factory=list)
    steps_count: int = 0