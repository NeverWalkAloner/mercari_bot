import json

from openai import OpenAI

from .config import Settings
from .constants import MAX_TOOL_ITERATIONS, NO_ANSWER_FALLBACK_MESSAGE, SYSTEM_PROMPT, TOOL_LIMIT_REACHED_NUDGE
from .tools import TOOL_SCHEMAS, MercariTools


def run_agent(client: OpenAI, settings: Settings, user_request: str) -> str:
    tools = MercariTools(settings)
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_request},
    ]

    for _ in range(MAX_TOOL_ITERATIONS):
        response = client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,
            tools=TOOL_SCHEMAS,
            tool_choice="auto",
        )
        message = response.choices[0].message

        if not message.tool_calls:
            return message.content or ""

        messages.append(message.model_dump(exclude_none=True))
        for tool_call in message.tool_calls:
            arguments = json.loads(tool_call.function.arguments or "{}")
            result = tools.dispatch(tool_call.function.name, arguments)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                }
            )

    messages.append({"role": "user", "content": TOOL_LIMIT_REACHED_NUDGE})
    response = client.chat.completions.create(model=settings.openai_model, messages=messages)
    return response.choices[0].message.content or NO_ANSWER_FALLBACK_MESSAGE
