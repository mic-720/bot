"""URL validation and Amazon India / Flipkart platform detection."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import ParseResult, urlparse, urlunparse


class ProductUrlError(ValueError):
    """Raised when a URL cannot be tracked by this application."""


@dataclass(frozen=True)
class ProductUrl:
    """A validated product URL ready to be saved in the database."""

    platform: str
    url: str


def _host_is(host: str, domain: str) -> bool:
    return host == domain or host.endswith(f".{domain}")


def _normalise(parsed: ParseResult) -> str:
    """Remove fragments and normalise host/scheme without dropping product queries."""
    return urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/") or "/",
            parsed.params,
            parsed.query,
            "",
        )
    )


def detect_product_url(raw_url: str) -> ProductUrl:
    """Validate a URL and identify its supported Indian shopping platform.

    The function deliberately accepts only HTTP(S) links from Amazon India or
    Flipkart. It does not fetch the page; that belongs to platform extractors.
    """
    candidate = raw_url.strip()
    if not candidate:
        raise ProductUrlError("Please provide a product URL.")

    parsed = urlparse(candidate)
    if parsed.scheme.lower() not in {"http", "https"}:
        raise ProductUrlError("URL must start with http:// or https://.")
    if not parsed.netloc or parsed.username or parsed.password:
        raise ProductUrlError("Please provide a normal Amazon India or Flipkart URL.")

    host = (parsed.hostname or "").lower().rstrip(".")
    if _host_is(host, "amazon.in") or host == "amzn.in":
        platform = "Amazon India"
    elif _host_is(host, "flipkart.com"):
        platform = "Flipkart"
    else:
        raise ProductUrlError(
            "Unsupported website. Only Amazon India (amazon.in) and Flipkart (flipkart.com) are supported."
        )

    return ProductUrl(platform=platform, url=_normalise(parsed))

