import base64
from typing import Any

from playwright.async_api import Page

from app.browser.page_utils import retry_page_evaluate, wait_for_page_stable
from app.browser.snapshot_refs import EXTRACT_INTERACTABLES_JS


def format_snapshot_text(title: str, url: str, elements: list[dict[str, Any]]) -> str:
    """Human/LLM-readable listing of interactable refs."""
    lines = [f"Page title: {title}", f"URL: {url}", "", "Interactable elements:"]
    if not elements:
        lines.append("(none captured)")
        return "\n".join(lines)

    for item in elements:
        ref = item["ref"]
        role = item.get("role") or item.get("tag")
        name = item.get("name") or "(no label)"
        line = f'[{ref}] {role} "{name}"'
        href = item.get("href")
        if href:
            line += f" href={href}"
        input_type = item.get("input_type")
        if input_type:
            line += f" type={input_type}"
        lines.append(line)

    return "\n".join(lines)


async def capture_interactables(page: Page, max_refs: int) -> list[dict[str, Any]]:
    """Return up to max_refs visible interactable elements with numeric refs."""
    raw = await retry_page_evaluate(page, EXTRACT_INTERACTABLES_JS, max_refs)
    if not isinstance(raw, list):
        return []
    return raw


async def capture_screenshot_base64(page: Page) -> tuple[str, str]:
    """PNG screenshot as base64 string; returns (mime_type, base64_data)."""
    png_bytes = await page.screenshot(type="png", full_page=False)
    encoded = base64.standard_b64encode(png_bytes).decode("ascii")
    return "image/png", encoded


async def build_page_observation(page: Page, max_refs: int) -> dict[str, Any]:
    """Text observation for the agent loop (no screenshot — saves time and UI flicker)."""
    await wait_for_page_stable(page)
    title = await page.title()
    url = page.url
    elements = await capture_interactables(page, max_refs)
    snapshot_text = format_snapshot_text(title, url, elements)
    return {
        "title": title,
        "final_url": url,
        "elements": elements,
        "element_count": len(elements),
        "snapshot_text": snapshot_text,
    }


async def build_page_snapshot(
    page: Page,
    max_refs: int,
    *,
    include_screenshot: bool = True,
) -> dict[str, Any]:
    """Full observation payload; screenshot optional for SSE."""
    payload = await build_page_observation(page, max_refs)
    if include_screenshot:
        mime, screenshot_base64 = await capture_screenshot_base64(page)
        payload["screenshot_mime"] = mime
        payload["screenshot_base64"] = screenshot_base64
    return payload