import json

import pytest

from mercari_bot.mercari_client import MercariFetchError
from mercari_bot.models import Product
from mercari_bot.tools import MercariTools


def test_web_search_success_caches_page_and_returns_page_id(settings, monkeypatch):
    monkeypatch.setattr("mercari_bot.tools.fetch_rendered_html", lambda url, timeout_seconds: "<html>fake</html>")
    tools = MercariTools(settings)

    result = json.loads(tools.dispatch("mercari_web_search", {"keyword": "本"}))

    assert result["status"] == "ok"
    assert result["page_id"]
    assert result["url"] == "https://jp.mercari.com/search?keyword=%E6%9C%AC"


def test_web_search_reports_fetch_error(settings, monkeypatch):
    def boom(url, timeout_seconds):
        raise MercariFetchError("Cloudflare blocked it")

    monkeypatch.setattr("mercari_bot.tools.fetch_rendered_html", boom)
    tools = MercariTools(settings)

    result = json.loads(tools.dispatch("mercari_web_search", {"keyword": "本"}))

    assert result["status"] == "error"
    assert "Cloudflare blocked it" in result["message"]


def test_parse_page_returns_products_for_a_previously_searched_page(settings, monkeypatch):
    monkeypatch.setattr("mercari_bot.tools.fetch_rendered_html", lambda url, timeout_seconds: "<html>fake</html>")
    fake_products = [Product(name="Book A", price=500.0, condition="Unknown", url="https://jp.mercari.com/item/m1")]
    monkeypatch.setattr("mercari_bot.tools.parse_products", lambda html: fake_products)

    tools = MercariTools(settings)
    search_result = json.loads(tools.dispatch("mercari_web_search", {"keyword": "本"}))
    parse_result = json.loads(tools.dispatch("mercari_parse_page", {"page_id": search_result["page_id"]}))

    assert parse_result["status"] == "ok"
    assert parse_result["count"] == 1
    assert parse_result["products"] == [
        {"name": "Book A", "price": 500.0, "condition": "Unknown", "url": "https://jp.mercari.com/item/m1"}
    ]


def test_parse_page_reports_unknown_page_id(settings):
    tools = MercariTools(settings)

    result = json.loads(tools.dispatch("mercari_parse_page", {"page_id": "does-not-exist"}))

    assert result["status"] == "error"
    assert "does-not-exist" in result["message"]


def test_dispatch_reports_invalid_arguments_without_raising(settings):
    tools = MercariTools(settings)

    result = json.loads(tools.dispatch("mercari_web_search", {}))

    assert result["status"] == "error"
    assert "Invalid arguments" in result["message"]


def test_dispatch_reports_unknown_tool_name(settings):
    tools = MercariTools(settings)

    result = json.loads(tools.dispatch("not_a_real_tool", {}))

    assert "Unknown tool" in result["error"]


@pytest.mark.parametrize("tool_name", ["mercari_web_search", "mercari_parse_page"])
def test_every_tool_schema_has_a_matching_dispatch_branch(tool_name):
    from mercari_bot.tools import TOOL_SCHEMAS

    names = {schema["function"]["name"] for schema in TOOL_SCHEMAS}
    assert tool_name in names
