from pydantic import BaseModel, Field, HttpUrl


class NavigateRequest(BaseModel):
    url: HttpUrl


class NavigateResponse(BaseModel):
    title: str
    final_url: str
    text_snippet: str = Field(max_length=500)