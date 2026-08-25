"""Fetch + parse helpers for Mercari Japan (jp.mercari.com) search results.

jp.mercari.com isn't behind an interactive bot challenge (a plain request
gets a normal 200), but its search results are rendered client-side after
the page loads rather than being present in the initial HTML. So instead
of a plain `requests.get`, `fetch_rendered_html` drives a real headless
browser (Playwright/Chromium) to load the page and let its own JS run —
the same thing any browser visiting the page would do — then returns the
resulting DOM as HTML for parsing.
"""

from urllib.parse import urlencode, urljoin

from bs4 import BeautifulSoup
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from .constants import ITEM_HREF_RE, ITEM_LINK_SELECTOR, MERCARI_ORIGIN, PRICE_RE, CONDITION_RE, USER_AGENT
from .models import Product


class MercariFetchError(Exception):
    """Raised when Mercari's search page can't be retrieved as expected."""


def build_search_url(keyword: str, base_url: str) -> str:
    return f"{base_url}?{urlencode({'keyword': keyword})}"


def fetch_rendered_html(url: str, timeout_seconds: int) -> str:
    timeout_ms = timeout_seconds * 1000
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(user_agent=USER_AGENT, locale="ja-JP")
                page.goto(url, timeout=timeout_ms, wait_until="domcontentloaded")
                try:
                    page.wait_for_selector(ITEM_LINK_SELECTOR, timeout=timeout_ms)
                except PlaywrightError:
                    pass  # no results (or an unexpected page) - let the parser report 0 items
                return page.content()
            finally:
                browser.close()
    except PlaywrightError as exc:
        raise MercariFetchError(
            f"Failed to render {url} with a headless browser: {exc}. "
            "If Playwright's Chromium isn't installed yet, run: playwright install chromium"
        ) from exc


def parse_products(html: str, base_url: str = MERCARI_ORIGIN) -> list[Product]:
    """Extract product listings from a rendered Mercari Japan search results page."""
    soup = BeautifulSoup(html, "lxml")
    products: dict[str, Product] = {}

    for anchor in soup.select(ITEM_LINK_SELECTOR):
        href = anchor.get("href", "")
        match = ITEM_HREF_RE.search(href)
        if not match:
            continue
        item_id = match.group(1)
        if item_id in products:
            continue

        text = anchor.get_text(" ", strip=True)
        price_match = PRICE_RE.search(text)
        if not price_match:
            continue

        # The link's own text is the item name plus price; strip the price
        # out rather than using the <img alt>, which Mercari sometimes suffixes
        # with badge text that isn't part of the title.
        name = PRICE_RE.sub("", text).strip(" -")
        if not name:
            img = anchor.find("img")
            name = (img.get("alt").strip() if img and img.get("alt") else "")
        if not name:
            continue

        price = float(price_match.group(1).replace(",", ""))
        condition_match = CONDITION_RE.search(text)
        condition = condition_match.group(1) if condition_match else "Unknown"

        products[item_id] = Product(
            name=name,
            price=price,
            condition=condition,
            url=urljoin(base_url, href),
        )

    return list(products.values())
