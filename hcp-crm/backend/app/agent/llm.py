"""
Thin wrapper around the Groq SDK.

Two models are used deliberately:
- FAST_MODEL (gemma2-9b-it): entity extraction, field diffs, intent
  classification, compliance keyword escalation. Low latency matters
  here because the rep is waiting on a chat reply.
- REASONING_MODEL (llama-3.3-70b-versatile): next-best-action synthesis
  and anything that needs to reason over HCP history + business context.
"""
import json
from typing import Any, Dict, Optional

from groq import Groq

from app.config import settings

_client: Optional[Groq] = None


def get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=settings.groq_api_key)
    return _client


def call_json(
    system_prompt: str,
    user_prompt: str,
    model: str,
    temperature: float = 0.2,
    max_retries: int = 2,
) -> Dict[str, Any]:
    """Call Groq chat completions and force/parse a JSON object response.

    Retries on JSON decode failure by re-prompting the model with the
    parse error, up to `max_retries` times, before raising.
    """
    client = get_client()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    last_error = None
    for attempt in range(max_retries + 1):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            response_format={"type": "json_object"},
        )
        raw = response.choices[0].message.content
        try:
            return json.loads(raw)
        except json.JSONDecodeError as e:
            last_error = e
            messages.append({"role": "assistant", "content": raw})
            messages.append(
                {
                    "role": "user",
                    "content": f"That was not valid JSON ({e}). "
                    "Return ONLY a valid JSON object, no prose, no markdown fences.",
                }
            )
    raise ValueError(f"Groq did not return valid JSON after retries: {last_error}")


def call_text(system_prompt: str, user_prompt: str, model: str, temperature: float = 0.4) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content
