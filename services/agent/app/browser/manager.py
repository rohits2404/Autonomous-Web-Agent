import base64
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

from playwright.async_api import Browser, Page, Playwright, async_playwright

from app.config import settings
from app.runtime_settings import runtime_settings
from app.observe.page_snapshot import build_page_snapshot


class BrowserManager:
    """Owns Playwright and a shared Chromium instance for the API process."""

    def __init__(self) -> None:
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None

    @property
    def is_running(self) -> bool:
        return self._browser is not None

    async def start(self) -> None:
        if self._browser is not None:
            return
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=runtime_settings.headless)

    async def restart(self) -> None:
        """Relaunch Chromium when headless mode changes at runtime."""
        await self.stop()
        await self.start()

    async def stop(self) -> None:
        if self._browser is not None:
            await self._browser.close()
            self._browser = None
        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None

    @asynccontextmanager
    async def open_page(self, url: str) -> AsyncIterator[Page]:
        """Navigate to allowlisted URL in a disposable tab."""
        if self._browser is None:
            msg = "Browser is not started"
            raise RuntimeError(msg)

        page = await self._browser.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=settings.navigation_timeout_ms)
            yield page
        finally:
            await page.close()

    async def navigate_and_extract(self, url: str, snippet_length: int = 500) -> dict[str, str]:
        """Open URL in a fresh tab and return title, final URL, and body text snippet."""
        async with self.open_page(url) as page:
            title = await page.title()
            final_url = page.url
            body_text = await page.inner_text("body")
            collapsed = " ".join(body_text.split())
            snippet = collapsed[:snippet_length]
            return {
                "title": title,
                "final_url": final_url,
                "text_snippet": snippet,
            }

    async def capture_page_snapshot(self, url: str, *, persist: bool = False) -> dict:
        """Observe page: interactable refs, text snapshot, PNG as base64."""
        async with self.open_page(url) as page:
            payload = await build_page_snapshot(page, settings.max_snapshot_refs)

        if persist:
            path = self._persist_screenshot(payload["screenshot_base64"])
            payload["screenshot_path"] = path
        else:
            payload["screenshot_path"] = None

        return payload

    def _persist_screenshot(self, screenshot_base64: str) -> str:
        """Write PNG to snapshot_output_dir; return path relative to services/agent."""
        agent_root = Path(__file__).resolve().parents[2]
        out_dir = agent_root / settings.snapshot_output_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(tz=UTC).strftime("%Y%m%dT%H%M%SZ")
        filename = f"snapshot-{stamp}.png"
        target = out_dir / filename
        target.write_bytes(base64.standard_b64decode(screenshot_base64))
        return str(Path(settings.snapshot_output_dir) / filename)