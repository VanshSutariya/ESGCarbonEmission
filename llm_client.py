"""
llm_client.py — Shared OpenAI-compatible LLM client
All modules import get_client() instead of creating their own.
"""

import json
from openai import OpenAI
from config import LLM_BASE_URL, DEFAULT_MODEL


def get_client(api_key: str) -> OpenAI:
    """Return a configured OpenAI client for the current provider."""
    token = (api_key or "").strip()
    if not token:
        raise ValueError(
            "No API key loaded. Add a .env file or set "
            "LLM_API_KEY / SILICONFLOW_API_KEY / DEEPSEEK_API_KEY."
        )

    return OpenAI(
        api_key=token,
        base_url=LLM_BASE_URL,
        timeout=90.0,
        max_retries=1,
    )


def chat(api_key: str, system: str, user: str,
         model: str = DEFAULT_MODEL,
         temperature: float = 0.1,
         max_tokens: int = 1500) -> str:
    """
    Simple chat completion — returns the response text.
    temperature=0.1 keeps outputs deterministic and consistent.
    """
    client = get_client(api_key)
    response = client.chat.completions.create(
        model=model,
        temperature=temperature,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
    )
    return response.choices[0].message.content.strip()


def chat_json(api_key: str, system: str, user: str,
              model: str = DEFAULT_MODEL,
              temperature: float = 0.1,
              max_tokens: int = 1500) -> dict | list:
    """
    Chat completion that parses and returns JSON.
    Strips markdown fences if the model wraps output in ```json blocks.
    """
    raw = chat(api_key, system, user, model, temperature, max_tokens)

    # Strip markdown fences if present
    clean = raw.strip()
    if clean.startswith("```"):
        lines = clean.split("\n")
        # Remove first and last fence lines
        lines = [l for l in lines if not l.strip().startswith("```")]
        clean = "\n".join(lines).strip()

    return json.loads(clean)
