"""Amazon India product-page fetching and extraction.

All Amazon HTML selectors are deliberately contained here, so a future Amazon
markup change is isolated to this module.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import requests
from bs4 import BeautifulSoup

from .models import AntiBotError, ProductDetails, ProductFetchError

HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "en-IN,en;q=0.9",
    "Cache-Control": "no-cache",
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36"
    ),
}
TIMEOUT_SECONDS = 25


def parse_indian_price(text: str | None) -> int | None:
    """Convert strings such as ``₹1,09,999.00`` to integer paise."""
    if not text:
        return None
    match = re.search(r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{1,2})?)", text, re.I)
    if not match:
        return None
    try:
        rupees = Decimal(match.group(1).replace(",", ""))
    except InvalidOperation:
        return None
    return int((rupees * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _first_text(soup: BeautifulSoup, selectors: tuple[str, ...]) -> str | None:
    for selector in selectors:
        element = soup.select_one(selector)
        if element:
            text = element.get_text(" ", strip=True)
            if text:
                return text
    return None


def _first_attribute(soup: BeautifulSoup, selectors: tuple[str, ...], attribute: str) -> str | None:
    for selector in selectors:
        element = soup.select_one(selector)
        if element and element.get(attribute):
            return str(element[attribute]).strip()
    return None


def _looks_like_antibot(html: str) -> bool:
    lowered = html.lower()
    markers = ("enter the characters you see below", "robot check", "captcha", "automated access")
    return any(marker in lowered for marker in markers)


def extract_product_details(html: str, url: str) -> ProductDetails:
    """Extract one Amazon product from already-fetched HTML."""
    if _looks_like_antibot(html):
        raise AntiBotError("Amazon returned a CAPTCHA or robot-check page.")

    soup = BeautifulSoup(html, "html.parser")
    name = _first_text(soup, ("#productTitle", "#title span", "h1.a-size-large"))
    if not name:
        name = _first_attribute(soup, ('meta[property="og:title"]', 'meta[name="title"]'), "content")
    if not name:
        raise ProductFetchError("Could not find a product name; Amazon page layout may have changed.")

    current_price_text = _first_text(
        soup,
        (
            "#corePriceDisplay_desktop_feature_div .a-price .a-offscreen",
            "#corePrice_feature_div .a-price .a-offscreen",
            "#apex_desktop .a-price .a-offscreen",
            "#priceblock_dealprice",
            "#priceblock_ourprice",
            ".reinventPricePriceToPayMargin .a-offscreen",
        ),
    )
    original_price_text = _first_text(
        soup,
        (
            "#corePriceDisplay_desktop_feature_div .a-text-price .a-offscreen",
            "#corePrice_feature_div .a-text-price .a-offscreen",
            "#apex_desktop .a-text-price .a-offscreen",
            "#priceblock_listprice",
            "#listPrice",
        ),
    )
    availability = _first_text(soup, ("#availability span", "#outOfStock", "#availability"))
    current_price_paise = parse_indian_price(current_price_text)
    original_price_paise = parse_indian_price(original_price_text)

    if current_price_paise is None:
        raise ProductFetchError("Could not extract a current price; it may be unavailable or Amazon's layout changed.")

    return ProductDetails(
        name=name,
        current_price_paise=current_price_paise,
        original_price_paise=original_price_paise,
        availability=availability,
        url=url,
        platform="Amazon India",
    )


def fetch_product(url: str, *, use_playwright_fallback: bool = True) -> ProductDetails:
    """Fetch and extract an Amazon India product using requests, then Playwright if needed."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=TIMEOUT_SECONDS)
        response.raise_for_status()
        return extract_product_details(response.text, response.url)
    except (requests.RequestException, ProductFetchError) as request_error:
        if not use_playwright_fallback:
            if isinstance(request_error, ProductFetchError):
                raise
            raise ProductFetchError(f"Amazon request failed: {request_error}") from request_error
        try:
            return _fetch_with_playwright(url)
        except ProductFetchError as browser_error:
            raise ProductFetchError(
                f"Amazon extraction failed with requests ({request_error}) and Playwright ({browser_error})."
            ) from browser_error


def _fetch_with_playwright(url: str) -> ProductDetails:
    """Browser fallback for JavaScript-rendered pages or request-based blocking."""
    try:
        from playwright.sync_api import Error as PlaywrightError
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        raise ProductFetchError("Playwright is not installed. Run: python -m pip install -r requirements.txt") from error

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page(user_agent=HEADERS["User-Agent"], locale="en-IN")
            page.goto(url, wait_until="domcontentloaded", timeout=TIMEOUT_SECONDS * 1000)
            page.wait_for_timeout(1_500)
            html = page.content()
            final_url = page.url
            browser.close()
    except PlaywrightError as error:
        raise ProductFetchError(
            "Playwright could not load Amazon. Install its browser with: python -m playwright install chromium"
        ) from error
    return extract_product_details(html, final_url)
