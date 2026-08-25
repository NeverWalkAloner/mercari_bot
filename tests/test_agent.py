from types import SimpleNamespace
from unittest.mock import MagicMock

import mercari_bot.agent as agent_module
from mercari_bot.agent import run_agent
from mercari_bot.models import Product
from tests.openai_fakes import make_response, make_tool_call


def _mock_client(*responses) -> MagicMock:
    client = MagicMock()
    client.chat.completions.create = MagicMock(side_effect=list(responses))
    return client


def test_run_agent_returns_direct_answer_when_no_tool_calls_are_made(settings):
    client = _mock_client(make_response(content="Here are the top 3 products..."))

    result = run_agent(client, settings, "I want a used copy of a novel")

    assert result == "Here are the top 3 products..."
    assert client.chat.completions.create.call_count == 1
    _, kwargs = client.chat.completions.create.call_args
    assert kwargs["tools"] == agent_module.TOOL_SCHEMAS
    assert kwargs["tool_choice"] == "auto"


def test_run_agent_executes_search_then_parse_then_answers(settings, monkeypatch):
    monkeypatch.setattr("mercari_bot.tools.uuid.uuid4", lambda: SimpleNamespace(hex="fixed-page-id"))
    monkeypatch.setattr("mercari_bot.tools.fetch_rendered_html", lambda url, timeout_seconds: "<html>fake</html>")
    monkeypatch.setattr(
        "mercari_bot.tools.parse_products",
        lambda html: [Product(name="Book A", price=500.0, condition="Unknown", url="https://jp.mercari.com/item/m1")],
    )

    search_call = make_response(tool_calls=[make_tool_call("call_1", "mercari_web_search", {"keyword": "本"})])
    parse_call = make_response(
        tool_calls=[make_tool_call("call_2", "mercari_parse_page", {"page_id": "fixed-page-id"})]
    )
    final_answer = make_response(content="1. Book A - ¥500 - Unknown - https://jp.mercari.com/item/m1")
    client = _mock_client(search_call, parse_call, final_answer)

    result = run_agent(client, settings, "find me a book")

    assert result == "1. Book A - ¥500 - Unknown - https://jp.mercari.com/item/m1"
    assert client.chat.completions.create.call_count == 3

    # the tool results actually made it into the conversation sent for the final answer
    _, last_kwargs = client.chat.completions.create.call_args_list[2]
    tool_messages = [m for m in last_kwargs["messages"] if m.get("role") == "tool"]
    assert len(tool_messages) == 2
    assert '"page_id": "fixed-page-id"' in tool_messages[0]["content"]
    assert '"name": "Book A"' in tool_messages[1]["content"]


def test_run_agent_reports_tool_errors_without_crashing(settings, monkeypatch):
    from mercari_bot.mercari_client import MercariFetchError

    def boom(url, timeout_seconds):
        raise MercariFetchError("Cloudflare blocked it")

    monkeypatch.setattr("mercari_bot.tools.fetch_rendered_html", boom)

    search_call = make_response(tool_calls=[make_tool_call("call_1", "mercari_web_search", {"keyword": "本"})])
    final_answer = make_response(content="Sorry, Mercari blocked the request.")
    client = _mock_client(search_call, final_answer)

    result = run_agent(client, settings, "find me a book")

    assert result == "Sorry, Mercari blocked the request."


def test_run_agent_makes_one_final_tools_free_call_after_hitting_the_iteration_limit(settings, monkeypatch):
    monkeypatch.setattr(agent_module, "MAX_TOOL_ITERATIONS", 2)
    monkeypatch.setattr("mercari_bot.tools.fetch_rendered_html", lambda url, timeout_seconds: "<html>fake</html>")
    monkeypatch.setattr("mercari_bot.tools.parse_products", lambda html: [])

    # the model keeps calling tools and never stops on its own
    stuck_call = make_response(tool_calls=[make_tool_call("call_1", "mercari_web_search", {"keyword": "本"})])
    final_answer = make_response(content="Best effort answer from what was gathered.")
    client = _mock_client(stuck_call, stuck_call, final_answer)

    result = run_agent(client, settings, "find me a book")

    assert result == "Best effort answer from what was gathered."
    assert client.chat.completions.create.call_count == 3

    # the escape-hatch call must not offer tools, or the model could just keep looping
    _, last_kwargs = client.chat.completions.create.call_args_list[-1]
    assert "tools" not in last_kwargs
    assert "tool_choice" not in last_kwargs

    # and it must be nudged to answer from whatever was already gathered
    last_message = last_kwargs["messages"][-1]
    assert last_message["role"] == "user"
    assert "tool-call limit" in last_message["content"]


def test_run_agent_falls_back_to_a_canned_message_if_the_final_call_also_returns_nothing(settings, monkeypatch):
    monkeypatch.setattr(agent_module, "MAX_TOOL_ITERATIONS", 1)
    monkeypatch.setattr("mercari_bot.tools.fetch_rendered_html", lambda url, timeout_seconds: "<html>fake</html>")
    monkeypatch.setattr("mercari_bot.tools.parse_products", lambda html: [])

    stuck_call = make_response(tool_calls=[make_tool_call("call_1", "mercari_web_search", {"keyword": "本"})])
    empty_final_answer = make_response(content=None)
    client = _mock_client(stuck_call, empty_final_answer)

    result = run_agent(client, settings, "find me a book")

    assert result == "Sorry, I couldn't find an answer in time — please try rephrasing your request."
