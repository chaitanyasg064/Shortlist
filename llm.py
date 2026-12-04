"""Thin wrapper around the Groq API using the OpenAI-compatible SDK.

The client is optional: with no key configured, `chat()` returns None and
callers fall back to deterministic mock behaviour, so the app never crashes.
"""
import logging

from config import settings

log = logging.getLogger(__name__)

client = None
if settings.groq_api_key:
    try:
        from openai import OpenAI

        client = OpenAI(
            api_key=settings.groq_api_key,
            base_url=settings.groq_base_url,
            timeout=settings.llm_timeout_s,
            max_retries=settings.llm_max_retries,
        )
    except Exception as exc:  # pragma: no cover - defensive
        log.warning("Groq client unavailable, using mock mode: %s", exc)


def chat(system: str, user: str, temperature: float = 0.4) -> str | None:
    """Return the model's text reply, or None if unavailable/failed."""
    if client is None:
        return None
    try:
        resp = client.chat.completions.create(
            model=settings.groq_model,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return (resp.choices[0].message.content or "").strip() or None
    except Exception as exc:
        log.warning("Groq call failed, falling back to mock: %s", exc)
        return None
