"""Shared values returned by platform trackers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProductDetails:
    name: str
    current_price_paise: int | None
    original_price_paise: int | None
    availability: str | None
    url: str
    platform: str


class ProductFetchError(RuntimeError):
    """A product page could not be fetched or safely interpreted."""


class AntiBotError(ProductFetchError):
    """The retailer returned a CAPTCHA, robot check, or similar challenge."""

