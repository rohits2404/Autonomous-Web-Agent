"""Reject chitchat and non-research prompts without calling the LLM."""

from __future__ import annotations

import re

# Whole prompt is only greetings / filler (EN + FA samples).
_CHITCHAT_ONLY = re.compile(
    r"^[\s!.?،؛:]*("
    r"hi|hello|hey|yo|sup|thanks|thank you|ok|okay|test|greetings|how are you|what'?s up"
    r"|سلام|درود|چطوری|چطوري|خوبی|خوبي|خوبید|حالت|چه خبر|دمت گرم|مرسی|ممنون|سلام علیکم"
    r")[\s!.?،؛:]*$",
    re.IGNORECASE | re.UNICODE,
)

# Any sign the user wants a research / browse task (EN + FA).
_RESEARCH_HINT = re.compile(
    r"(find|search|list|compare|best|top|under|price|link|links|book|books|laptop|phone|"
    r"headline|news|hotel|flight|review|recommend|suggest|summarize|explain|facts|"
    r"what is|who is|tell me about|give me|show me|options|products|"
    r"پیدا|جستجو|لیست|مقایسه|لینک|کتاب|اخبار|هتل|پرواز|پیشنهاد|معرفی|توضیح|بگو|پیدا کن)",
    re.IGNORECASE | re.UNICODE,
)

_MIN_CHARS = 12
_MIN_WORDS_WITHOUT_HINT = 4

USER_MESSAGE = (
    "This looks like chat, not a search request. "
    "Ask what to find on trusted sites — for example: "
    "'wireless headphones under $50 with links'."
)


class PromptGuardrailError(ValueError):
    """Prompt failed pre-flight checks."""

    code = "prompt_not_actionable"


def assert_actionable_prompt(prompt: str) -> None:
    """
    Raise PromptGuardrailError when the prompt is too short or clearly not a task.

    No LLM call — heuristic only.
    """
    text = " ".join(prompt.strip().split())
    if not text:
        raise PromptGuardrailError(USER_MESSAGE)

    if _CHITCHAT_ONLY.match(text):
        raise PromptGuardrailError(USER_MESSAGE)

    words = text.split()
    has_hint = _RESEARCH_HINT.search(text) is not None

    if len(text) < _MIN_CHARS and not has_hint:
        raise PromptGuardrailError(USER_MESSAGE)

    if len(words) < _MIN_WORDS_WITHOUT_HINT and not has_hint:
        raise PromptGuardrailError(USER_MESSAGE)