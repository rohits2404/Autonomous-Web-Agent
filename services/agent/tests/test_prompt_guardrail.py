import pytest

from app.guardrails.prompt import PromptGuardrailError, assert_actionable_prompt


@pytest.mark.parametrize(
    "prompt",
    [
        "سلام",
        "سلام چطوری",
        "hello",
        "how are you",
        "ok thanks",
        "test",
    ],
)
def test_rejects_chitchat(prompt: str) -> None:
    with pytest.raises(PromptGuardrailError):
        assert_actionable_prompt(prompt)


@pytest.mark.parametrize(
    "prompt",
    [
        "Find wireless headphones under $50 with links",
        "List three facts about Python with Wikipedia links",
        "پیدا کن کتاب‌های جاوااسکریپت با لینک",
        "What is Tesla?",
    ],
)
def test_allows_research_prompts(prompt: str) -> None:
    assert_actionable_prompt(prompt)