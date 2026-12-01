"""Map prompt keywords to allowlisted start URLs."""

from dataclasses import dataclass


@dataclass(frozen=True)
class DomainHint:
    keywords: tuple[str, ...]
    start_url: str
    label: str


# Order matters: first match wins.
DOMAIN_HINTS: tuple[DomainHint, ...] = (
    DomainHint(("wikipedia", "wiki"), "https://en.wikipedia.org/wiki/Main_Page", "Knowledge"),
    DomainHint(("bbc", "news"), "https://www.bbc.com/news", "News"),
    DomainHint(("reuters",), "https://www.reuters.com/", "News"),
    DomainHint(("amazon",), "https://www.amazon.com/", "Marketplace"),
    DomainHint(("ebay",), "https://www.ebay.com/", "Marketplace"),
    DomainHint(("best buy", "bestbuy"), "https://www.bestbuy.com/", "Electronics"),
    DomainHint(("newegg",), "https://www.newegg.com/", "Electronics"),
    DomainHint(("nike",), "https://www.nike.com/", "Fashion"),
    DomainHint(("asos",), "https://www.asos.com/", "Fashion"),
    DomainHint(("google flights", "flight"), "https://www.google.com/travel/flights", "Travel"),
    DomainHint(("booking.com", "hotel"), "https://www.booking.com/", "Travel"),
    DomainHint(("imdb",), "https://www.imdb.com/", "Entertainment"),
    DomainHint(("rotten tomatoes", "rottentomatoes"), "https://www.rottentomatoes.com/", "Entertainment"),
    DomainHint(("wirecutter",), "https://www.nytimes.com/wirecutter/", "Reviews"),
    DomainHint(("rtings",), "https://www.rtings.com/", "Reviews"),
    DomainHint(("britannica",), "https://www.britannica.com/", "Knowledge"),
)


def suggest_start_url(prompt: str) -> DomainHint | None:
    """Return a suggested allowlisted start URL based on prompt text."""
    text = prompt.lower()
    for hint in DOMAIN_HINTS:
        if any(keyword in text for keyword in hint.keywords):
            return hint
    return None