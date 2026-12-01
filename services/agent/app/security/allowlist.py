from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

import yaml
from fastapi import HTTPException

from app.paths import DEFAULT_ALLOWLIST_PATH


class AllowlistViolationError(ValueError):
    """Raised when a URL host is not on the allowlist (executor / graph)."""


@lru_cache
def load_allowed_hosts(allowlist_path: str | None = None) -> frozenset[str]:
    """Load normalized hostnames from YAML allowlist."""
    path = Path(allowlist_path) if allowlist_path else DEFAULT_ALLOWLIST_PATH
    if not path.is_file():
        msg = f"Allowlist file not found: {path}"
        raise FileNotFoundError(msg)

    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)

    hosts = data.get("hosts") if isinstance(data, dict) else None
    if not hosts:
        msg = f"No hosts defined in allowlist: {path}"
        raise ValueError(msg)

    return frozenset(str(h).lower().strip() for h in hosts)


def hostname_allowed(hostname: str, allowlist_path: str | None = None) -> bool:
    """True if hostname matches an allowlist entry or is its subdomain."""
    host = hostname.lower().strip()
    if not host:
        return False

    allowed = load_allowed_hosts(allowlist_path)
    for entry in allowed:
        if host == entry or host.endswith(f".{entry}"):
            return True
    return False


def validate_url_allowed(url: str, allowlist_path: str | None = None) -> str:
    """
    Validate URL scheme and host. Returns normalized hostname if allowed.
    Raises AllowlistViolationError or ValueError.
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        msg = "URL must use http or https"
        raise ValueError(msg)

    hostname = (parsed.hostname or "").lower()
    if not hostname:
        msg = "URL must include a host"
        raise ValueError(msg)

    if not hostname_allowed(hostname, allowlist_path):
        msg = f"Host is not allowlisted: {hostname}"
        raise AllowlistViolationError(msg)

    return hostname


def assert_url_allowed(url: str, allowlist_path: str | None = None) -> None:
    """Raise HTTP 403 if the URL host is not on the allowlist (API routes)."""
    try:
        validate_url_allowed(url, allowlist_path)
    except AllowlistViolationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


def assert_page_allowed(page_url: str, allowlist_path: str | None = None) -> None:
    """Raise AllowlistViolationError after navigation if landing URL is blocked."""
    validate_url_allowed(page_url, allowlist_path)