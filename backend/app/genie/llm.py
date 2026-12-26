"""Talk to an LLM. Gemini first, then a second Gemini model, then OpenRouter.

All offer the same "OpenAI-style" chat address, so one function serves both.
"""

import logging
import os
import time

import httpx

PROVIDERS = [
    # name, address, key variable, model variable, default model
    (
        "gemini",
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "GEMINI_API_KEY", "GEMINI_MODEL", "gemini-3.5-flash-lite",
    ),
    (
        "gemini-backup",  # the free limit is counted per model, so this one has its own
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "GEMINI_API_KEY", "GEMINI_BACKUP_MODEL", "gemini-3.1-flash-lite",
    ),
    (
        "openrouter",
        "https://openrouter.ai/api/v1/chat/completions",
        "OPENROUTER_API_KEY", "OPENROUTER_MODEL", "openrouter/free",
    ),
]


TIMEOUT_SECONDS = 25
COOLDOWN_SECONDS = 60  # after a failure, try the other provider first
failed_at: dict[str, float] = {}
usage_listeners: list = []  # the eval script counts tokens through this


def recently_failed(name: str) -> bool:
    return time.monotonic() - failed_at.get(name, float("-inf")) < COOLDOWN_SECONDS


class LLMUnavailable(Exception):
    pass


def without_provider_extras(message: dict) -> dict:
    """Gemini adds private fields to tool calls that other providers may reject."""
    if "tool_calls" not in message:
        return message
    calls = [{k: v for k, v in call.items() if k != "extra_content"} for call in message["tool_calls"]]
    return {**message, "tool_calls": calls}


async def complete(messages: list[dict], tools: list[dict], prefer: str | None = None) -> tuple[dict, str]:
    """The model's next message, and which provider answered."""
    # Stay with the provider that began this turn, if there is one.
    # Otherwise one that failed a moment ago goes last (a simple circuit breaker).
    ordered = sorted(PROVIDERS, key=lambda p: (p[0] != prefer, recently_failed(p[0])))
    problems = []
    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        for name, url, key_variable, model_variable, default_model in ordered:
            key = os.getenv(key_variable)
            if not key:
                continue
            body = {
                "model": os.getenv(model_variable) or default_model,
                "messages": messages if name.startswith("gemini") else [without_provider_extras(m) for m in messages],
                "tools": tools,
                "temperature": 0.2,  # ordering needs consistency, not creativity
            }
            try:
                response = await client.post(url, json=body, headers={"Authorization": f"Bearer {key}"})
                response.raise_for_status()
                reply = response.json()
                message = reply["choices"][0]["message"]
                logging.info("LLM answered: %s %s", name, reply.get("model", ""))
                for listener in usage_listeners:
                    listener(name, reply.get("model") or body["model"], reply.get("usage") or {})
                failed_at.pop(name, None)
                return message, name
            except httpx.HTTPStatusError as error:
                problems.append(f"{name}: HTTP {error.response.status_code}")
                failed_at[name] = time.monotonic()
                logging.warning("%s failed: %s %s", name, error.response.status_code, error.response.text[:500])
            except (httpx.HTTPError, KeyError, IndexError, ValueError) as error:
                problems.append(f"{name}: {type(error).__name__}")
                failed_at[name] = time.monotonic()
                logging.warning("%s failed: %r", name, error)
    if not problems:
        raise LLMUnavailable("No API key set. Add GEMINI_API_KEY or OPENROUTER_API_KEY to .env.")
    raise LLMUnavailable(f"The AI service did not answer ({'; '.join(problems)}).")
