import asyncio
from typing import Any
from urllib.parse import quote_plus, urljoin, urlparse

from playwright.async_api import Page, TimeoutError as PlaywrightTimeoutError

from app.browser.page_utils import is_navigation_context_error, wait_for_page_stable
from app.browser.snapshot_refs import RESOLVE_REF_ELEMENT_JS
from app.config import settings
from app.schemas.action import ActionType, AgentAction
from app.security.allowlist import AllowlistViolationError, assert_page_allowed, validate_url_allowed


async def _resolve_element(page: Page, ref: int) -> Any:
    """Return the DOM node handle for snapshot ref (1-based)."""
    if ref < 1:
        msg = f"Invalid ref: {ref}"
        raise ValueError(msg)

    handle = await page.evaluate_handle(
        RESOLVE_REF_ELEMENT_JS,
        [ref, settings.max_snapshot_refs],
    )
    element = handle.as_element()
    if element is None:
        msg = f"Ref {ref} not found on page"
        raise ValueError(msg)
    return element


async def _href_if_link(element) -> str | None:
    href = await element.get_attribute("href")
    if not href or href.lower().startswith("javascript:"):
        return None
    return href


async def _scroll_to_fragment(page: Page, fragment: str) -> None:
    """In-page #section links (Wikipedia Further reading, etc.)."""
    frag = fragment.lstrip("#")
    if not frag:
        return
    await page.evaluate(
        """
        ([id]) => {
          const el =
            document.getElementById(id) ||
            document.querySelector(`[id="${id}"]`) ||
            document.querySelector(`a[name="${id}"]`);
          if (el) {
            el.scrollIntoView({ block: "start", inline: "nearest", behavior: "instant" });
          }
        }
        """,
        [frag],
    )
    await asyncio.sleep(0.3)


async def _scroll_element_into_view(element) -> None:
    """Center element in viewport — fixes Playwright 'outside of the viewport' on long pages."""
    try:
        await element.evaluate(
            """(el) => {
              el.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
            }""",
        )
        await asyncio.sleep(0.2)
    except Exception as exc:  # noqa: BLE001
        if not is_navigation_context_error(exc):
            raise


async def _navigate_allowlisted(page: Page, url: str) -> None:
    validate_url_allowed(url, settings.allowlist_path)
    await page.goto(
        url,
        wait_until="domcontentloaded",
        timeout=settings.navigation_timeout_ms,
    )
    await wait_for_page_stable(page)
    _enforce_post_navigation(page)


async def _perform_click(page: Page, element, *, pending_href: str | None) -> str:
    """
    Click ref target; for allowlisted links prefer direct navigation when click is flaky.
    Returns detail string for the action log.
    """
    click_timeout = min(settings.navigation_timeout_ms, 15_000)
    await _scroll_element_into_view(element)

    if pending_href and pending_href.startswith("#"):
        await _scroll_to_fragment(page, pending_href)
        return "scrolled_to_fragment"

    if pending_href:
        absolute = urljoin(page.url, pending_href)
        if absolute.startswith("http"):
            try:
                validate_url_allowed(absolute, settings.allowlist_path)
            except AllowlistViolationError as exc:
                host = urlparse(absolute).hostname or absolute
                msg = f"Click would open non-allowlisted host: {host}"
                raise AllowlistViolationError(msg) from exc
            await _navigate_allowlisted(page, absolute)
            return "navigated_via_link"

    nav_timeout = min(click_timeout, 12_000)

    async def _click_once(*, force: bool = False) -> None:
        kwargs = {"timeout": click_timeout, "force": force}
        try:
            async with page.expect_navigation(
                timeout=nav_timeout,
                wait_until="domcontentloaded",
            ):
                await element.click(**kwargs)
        except PlaywrightTimeoutError:
            # Click ran but no full navigation (e.g. in-page UI).
            pass
        except Exception as nav_exc:  # noqa: BLE001
            if is_navigation_context_error(nav_exc):
                await wait_for_page_stable(page)
                return
            raise
        await wait_for_page_stable(page)

    try:
        await _click_once(force=False)
        return "clicked"
    except Exception as first_exc:  # noqa: BLE001
        if is_navigation_context_error(first_exc):
            await wait_for_page_stable(page)
            return "clicked_after_navigation"
        try:
            await _click_once(force=True)
            return "clicked_forced"
        except Exception:  # noqa: BLE001
            if pending_href:
                absolute = urljoin(page.url, pending_href)
                if absolute.startswith("http"):
                    await _navigate_allowlisted(page, absolute)
                    return "navigated_via_link_fallback"
            raise


def _enforce_post_navigation(page: Page) -> None:
    assert_page_allowed(page.url, settings.allowlist_path)


async def _element_is_fillable(element) -> bool:
    return bool(
        await element.evaluate(
            """(el) => {
              const tag = el.tagName.toLowerCase();
              if (tag === 'input' || tag === 'textarea' || tag === 'select') return true;
              if (el.isContentEditable) return true;
              const role = el.getAttribute('role');
              return role === 'textbox' || role === 'searchbox' || role === 'combobox';
            }""",
        ),
    )


async def _resolve_fill_target(element):
    if await _element_is_fillable(element):
        return element
    inner = await element.query_selector("input, textarea, [contenteditable='true']")
    if inner is not None:
        return inner
    return None


async def _search_via_url(page: Page, query: str) -> bool:
    host = (urlparse(page.url).hostname or "").lower()
    q = quote_plus(query.strip())
    if not q:
        return False
    if "amazon." in host:
        await _navigate_allowlisted(page, f"https://{host}/s?k={q}")
        return True
    if "ebay." in host:
        await _navigate_allowlisted(page, f"https://{host}/sch/i.html?_nkw={q}")
        return True
    if "bestbuy." in host:
        await _navigate_allowlisted(page, f"https://{host}/site/searchpage.jsp?st={q}")
        return True
    if "newegg." in host:
        await _navigate_allowlisted(page, f"https://{host}/p/pl?d={q}")
        return True
    return False


async def _perform_type(page: Page, element, text: str) -> str:
    await _scroll_element_into_view(element)
    target = await _resolve_fill_target(element)
    if target is None:
        if await _search_via_url(page, text):
            return "search_via_url"
        try:
            await element.click(timeout=5_000)
        except Exception as exc:  # noqa: BLE001
            if not is_navigation_context_error(exc):
                raise
        await page.keyboard.type(text, delay=20)
        try:
            async with page.expect_navigation(
                timeout=12_000,
                wait_until="domcontentloaded",
            ):
                await page.keyboard.press("Enter")
        except Exception:  # noqa: BLE001
            await page.keyboard.press("Enter")
        await wait_for_page_stable(page)
        return "typed_keyboard"

    is_input = await target.evaluate(
        "el => el.tagName.toLowerCase() === 'input' || el.tagName.toLowerCase() === 'textarea'",
    )
    await target.fill(text)
    try:
        async with page.expect_navigation(timeout=12_000, wait_until="domcontentloaded"):
            await page.keyboard.press("Enter")
    except Exception:  # noqa: BLE001
        if is_input:
            await page.keyboard.press("Enter")
    await wait_for_page_stable(page)
    return "typed"


async def execute_action(page: Page, action: AgentAction) -> dict[str, Any]:
    """Apply one AgentAction on the current Playwright page."""
    action_type = action.action_type

    if action_type == ActionType.NAVIGATE:
        if not action.url:
            msg = "navigate requires url"
            raise ValueError(msg)
        await _navigate_allowlisted(page, action.url)
        return {"status": "ok", "detail": "navigated", "final_url": page.url}

    if action_type == ActionType.CLICK:
        if action.ref is None:
            msg = "click requires ref"
            raise ValueError(msg)
        element = await _resolve_element(page, action.ref)
        pending_href = await _href_if_link(element)
        detail = await _perform_click(page, element, pending_href=pending_href)
        await wait_for_page_stable(page)
        try:
            _enforce_post_navigation(page)
        except AllowlistViolationError as exc:
            msg = f"Click navigated to blocked URL: {page.url}"
            raise AllowlistViolationError(msg) from exc
        return {"status": "ok", "detail": detail, "ref": action.ref, "final_url": page.url}

    if action_type == ActionType.TYPE:
        if action.ref is None or not action.text:
            msg = "type requires ref and text"
            raise ValueError(msg)
        element = await _resolve_element(page, action.ref)
        detail = await _perform_type(page, element, action.text)
        await wait_for_page_stable(page)
        _enforce_post_navigation(page)
        return {
            "status": "ok",
            "detail": detail,
            "ref": action.ref,
            "text": action.text,
            "final_url": page.url,
        }

    if action_type == ActionType.SCROLL:
        await page.evaluate("window.scrollBy(0, Math.min(window.innerHeight * 0.85, 480))")
        return {"status": "ok", "detail": "scrolled", "final_url": page.url}

    if action_type == ActionType.WAIT:
        await asyncio.sleep(1.0)
        return {"status": "ok", "detail": "waited", "final_url": page.url}

    if action_type in (ActionType.EXTRACT, ActionType.DONE, ActionType.NEED_HUMAN):
        return {"status": "ok", "detail": action_type.value, "final_url": page.url}

    msg = f"Unsupported action: {action_type}"
    raise ValueError(msg)