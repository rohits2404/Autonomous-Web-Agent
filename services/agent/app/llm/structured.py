"""Groq-safe structured LLM output — plain JSON text only (no tool binding)."""

from __future__ import annotations

import json
import re
from typing import TypeVar

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, ValidationError

from app.config import settings

T = TypeVar("T", bound=BaseModel)

JSON_ONLY_SYSTEM = """You are a JSON API. Reply with exactly one JSON object and nothing else.
Do NOT call tools, functions, or browser actions. No markdown fences, no prose."""


def _parse_json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    # Some models wrap extra text; grab first {...} block.
    if not cleaned.startswith("{"):
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if match:
            cleaned = match.group(0)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        msg = "Expected JSON object"
        raise TypeError(msg)
    return data


def _message_text(content: object) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            else:
                parts.append(str(block))
        return "".join(parts)
    return str(content)


def _is_groq_tool_spurious(exc: Exception) -> bool:
    text = str(exc).lower()
    return "tool_use_failed" in text or "tool choice is none" in text


def _schema_hint(model_cls: type[BaseModel]) -> str:
    schema = model_cls.model_json_schema()
    props = schema.get("properties") or {}
    required = schema.get("required") or []
    lines = [f"- {name} ({props.get(name, {}).get('type', 'any')})" for name in props]
    req = ", ".join(required) if required else "see schema"
    return "Required JSON fields:\n" + "\n".join(lines) + f"\nRequired keys: {req}"


async def invoke_structured(
    llm: BaseChatModel,
    model_cls: type[T],
    messages: list,
    *,
    retries: int | None = None,
) -> T:
    """
    Parse structured output for Groq openai/gpt-oss-* models.

    LangChain ``with_structured_output`` can trigger tool_use_failed on Groq when the
    model emits spurious tool calls (e.g. browser.open). We use raw chat + JSON parse.
    """
    attempt_limit = retries if retries is not None else settings.llm_structured_retries
    schema_msg = SystemMessage(content=f"{JSON_ONLY_SYSTEM}\n\n{_schema_hint(model_cls)}")
    last_error: Exception | None = None

    for attempt in range(attempt_limit):
        try:
            hint = HumanMessage(
                content=(
                    "Output ONLY valid JSON for the next action. "
                    "No tools. Attempt "
                    f"{attempt + 1}."
                ),
            )
            response = await llm.ainvoke([schema_msg, *messages, hint])
            if isinstance(response, AIMessage) and response.tool_calls:
                raise ValueError("Model returned tool_calls instead of JSON")

            text = _message_text(response.content)
            return model_cls.model_validate(_parse_json_object(text))
        except ValidationError as exc:
            last_error = exc
            if attempt + 1 >= attempt_limit:
                break
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if _is_groq_tool_spurious(exc) and attempt + 1 < attempt_limit:
                continue
            if attempt + 1 >= attempt_limit:
                break

    msg = f"LLM structured output failed: {last_error}"
    raise RuntimeError(msg) from last_error