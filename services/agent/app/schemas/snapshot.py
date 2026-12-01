from pydantic import BaseModel, Field


class SnapshotElement(BaseModel):
    ref: int
    tag: str
    role: str
    name: str = ""
    href: str | None = None
    input_type: str | None = None


class PageSnapshotResponse(BaseModel):
    title: str
    final_url: str
    element_count: int
    elements: list[SnapshotElement]
    snapshot_text: str
    screenshot_mime: str = "image/png"
    screenshot_base64: str
    screenshot_path: str | None = Field(
        default=None,
        description="Relative path under services/agent when persist=true",
    )