"""Wait for navigations and retry Playwright evaluate after context teardown."""

from __future__ import annotations

import asyncio

from playwright.async_api import Page

from app.config import settings

_NAV_RECOVERY_MARKERS = (
    "execution context was destroyed",
    "context was destroyed",
    "frame was detached",
    "target closed",
    "navigation",
)


def is_navigation_context_error(exc: BaseException) -> bool:
    text = str(exc).lower()
    return any(marker in text for marker in _NAV_RECOVERY_MARKERS)


async def wait_for_page_stable(page: Page) -> None:
    """Best-effort wait after goto/click/submit before DOM scripts run."""
    try:
        await page.wait_for_load_state("domcontentloaded", timeout=settings.navigation_timeout_ms)
    except Exception:  # noqa: BLE001
        pass
    try:
        await page.wait_for_load_state("load", timeout=5_000)
    except Exception:  # noqa: BLE001
        pass
    await asyncio.sleep(0.12)


async def retry_page_evaluate(page: Page, script: str, arg: object, *, attempts: int = 4):
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            await wait_for_page_stable(page)
            return await page.evaluate(script, arg)
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if is_navigation_context_error(exc) and attempt + 1 < attempts:
                await asyncio.sleep(0.25 * (attempt + 1))
                continue
            raise
    msg = f"page.evaluate failed after navigation: {last_error}"
    raise RuntimeError(msg) from last_error