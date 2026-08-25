"""Lightweight stand-ins for the OpenAI SDK's response shapes.

`agent.run_agent` only touches `response.choices[0].message.{content,tool_calls}`
and calls `message.model_dump(exclude_none=True)` to re-append the assistant
turn to the conversation. Plain objects reproducing that surface are enough -
no need to depend on the real SDK's response classes.
"""

import json
from types import SimpleNamespace


def make_tool_call(call_id: str, name: str, arguments: dict) -> SimpleNamespace:
    return SimpleNamespace(
        id=call_id,
        type="function",
        function=SimpleNamespace(name=name, arguments=json.dumps(arguments)),
    )


class FakeMessage:
    def __init__(self, content: str | None = None, tool_calls: list[SimpleNamespace] | None = None):
        self.content = content
        self.tool_calls = tool_calls

    def model_dump(self, exclude_none: bool = False) -> dict:
        data = {
            "role": "assistant",
            "content": self.content,
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in (self.tool_calls or [])
            ]
            or None,
        }
        if exclude_none:
            data = {k: v for k, v in data.items() if v is not None}
        return data


def make_response(content: str | None = None, tool_calls: list[SimpleNamespace] | None = None) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(message=FakeMessage(content=content, tool_calls=tool_calls))])
