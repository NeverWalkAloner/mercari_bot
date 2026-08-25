"""Module-level constants shared across the package."""

import re

# --- Mercari Japan endpoints -------------------------------------------------

MERCARI_ORIGIN = "https://jp.mercari.com"
DEFAULT_MERCARI_BASE_URL = f"{MERCARI_ORIGIN}/search"
DEFAULT_REQUEST_TIMEOUT_SECONDS = 20

# --- Rendering + parsing -----------------------------------------------------

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
)
ITEM_LINK_SELECTOR = 'a[href*="/item/m"]'

ITEM_HREF_RE = re.compile(r"/item/(m\d{8,})")
# Prices normally render as "¥1,000"; a foreign IP can make Mercari show a
# converted "US$12.34" badge instead - swallow the optional currency-code
# prefix too so it doesn't leak into the extracted name.
PRICE_RE = re.compile(r"(?:[A-Z]{1,3}\s?)?[¥$]\s?([\d,]+(?:\.\d{2})?)")
CONDITION_LABELS = [
    "新品、未使用",
    "未使用に近い",
    "目立った傷や汚れなし",
    "やや傷や汚れあり",
    "傷や汚れあり",
    "全体的に状態が悪い",
]
CONDITION_RE = re.compile("(" + "|".join(re.escape(c) for c in CONDITION_LABELS) + ")")

# --- OpenAI / agent behavior --------------------------------------------------

DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
MAX_TOOL_ITERATIONS = 6

SYSTEM_PROMPT = """\
You are a shopping assistant that helps users find products on Mercari Japan (jp.mercari.com). \
Listings there are in Japanese and priced in Japanese yen (¥).

Given the user's request:
1. Translate what they want to buy into a concise, natural Japanese search keyword phrase.
2. Call mercari_web_search with that Japanese keyword.
3. Call mercari_parse_page with the returned page_id to get structured product listings.
4. From those listings, select the 3 products that best match the request. Weigh name \
relevance to the request first, then any constraints the user mentioned (budget, condition, etc).
5. Reply to the user with ONLY the final answer: a numbered list of up to 3 products, each \
showing Name (as listed, in Japanese; add a short English translation in parentheses if the \
user wrote in English), Price in ¥, Condition, and direct URL. If fewer than 3 relevant \
products were found, list what you found and say so plainly. Never fabricate products, prices, \
or URLs — only report items actually returned by the tools.

If a tool reports an error, explain the error to the user plainly instead of inventing results.
"""

TOOL_LIMIT_REACHED_NUDGE = (
    "You've reached the tool-call limit. Give your best final answer now, based "
    "only on the product data already gathered above."
)
NO_ANSWER_FALLBACK_MESSAGE = "Sorry, I couldn't find an answer in time — please try rephrasing your request."

# --- Tool schema descriptions --------------------------------------------------

MERCARI_WEB_SEARCH_ARGS_DESCRIPTION = (
    "Japanese-language search keyword(s) describing the product the user wants to "
    "buy (jp.mercari.com listings are in Japanese, so translate the user's request "
    "into natural Japanese search terms)."
)
MERCARI_WEB_SEARCH_DESCRIPTION = (
    "Fetch Mercari Japan's (jp.mercari.com) search results page for a given keyword. "
    "Returns a page_id referencing the fetched page. Call mercari_parse_page next with "
    "that page_id to get structured product data."
)

MERCARI_PARSE_PAGE_ARGS_DESCRIPTION = "The page_id returned by a prior mercari_web_search call."
MERCARI_PARSE_PAGE_DESCRIPTION = (
    "Parse a previously fetched Mercari search results page (by page_id) into a list of "
    "products, each with name, price, condition, and a direct url."
)
