"""OpenAI tool (function-calling) definitions exposed to the agent.

Two tools, matching the two-step pipeline the assistant is expected to
follow: `mercari_web_search` performs the HTTP request, `mercari_parse_page`
extracts structured products from the fetched page. Keeping them separate
(rather than one fetch+parse call) also lets the fetched HTML stay out of
the model's context window — only a small `page_id` handle is passed back
and forth.

Each tool's arguments are a Pydantic model: the JSON schema handed to
OpenAI is generated from the model (one source of truth instead of a
hand-written schema that can drift from what the dispatcher accepts), and
incoming tool-call arguments are validated against it before use.
"""

import json
import uuid

from pydantic import BaseModel, Field, ValidationError

from .config import Settings
from .constants import (
    MERCARI_PARSE_PAGE_ARGS_DESCRIPTION,
    MERCARI_PARSE_PAGE_DESCRIPTION,
    MERCARI_WEB_SEARCH_ARGS_DESCRIPTION,
    MERCARI_WEB_SEARCH_DESCRIPTION,
)
from .mercari_client import MercariFetchError, build_search_url, fetch_rendered_html, parse_products


class MercariWebSearchArgs(BaseModel):
    keyword: str = Field(description=MERCARI_WEB_SEARCH_ARGS_DESCRIPTION)


class MercariParsePageArgs(BaseModel):
    page_id: str = Field(description=MERCARI_PARSE_PAGE_ARGS_DESCRIPTION)


def _tool_schema(name: str, description: str, args_model: type[BaseModel]) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": args_model.model_json_schema(),
        },
    }


TOOL_SCHEMAS = [
    _tool_schema("mercari_web_search", MERCARI_WEB_SEARCH_DESCRIPTION, MercariWebSearchArgs),
    _tool_schema("mercari_parse_page", MERCARI_PARSE_PAGE_DESCRIPTION, MercariParsePageArgs),
]


class MercariTools:
    """Holds the fetched-page cache and dispatches tool calls by name."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._page_cache: dict[str, str] = {}

    def dispatch(self, name: str, arguments: dict) -> str:
        try:
            if name == "mercari_web_search":
                return self._mercari_web_search(MercariWebSearchArgs.model_validate(arguments))
            if name == "mercari_parse_page":
                return self._mercari_parse_page(MercariParsePageArgs.model_validate(arguments))
        except ValidationError as exc:
            return json.dumps({"status": "error", "message": f"Invalid arguments for {name}: {exc}"})
        return json.dumps({"error": f"Unknown tool '{name}'"})

    def _mercari_web_search(self, args: MercariWebSearchArgs) -> str:
        url = build_search_url(args.keyword, self._settings.mercari_base_url)
        try:
            html = fetch_rendered_html(url, timeout_seconds=self._settings.request_timeout_seconds)
        except MercariFetchError as exc:
            return json.dumps({"status": "error", "url": url, "message": str(exc)})

        page_id = uuid.uuid4().hex
        self._page_cache[page_id] = html
        return json.dumps({"status": "ok", "page_id": page_id, "url": url})

    def _mercari_parse_page(self, args: MercariParsePageArgs) -> str:
        html = self._page_cache.get(args.page_id)
        if html is None:
            return json.dumps({"status": "error", "message": f"Unknown page_id '{args.page_id}'"})

        products = parse_products(html)
        return json.dumps(
            {
                "status": "ok",
                "count": len(products),
                "products": [p.model_dump() for p in products],
            }
        )
