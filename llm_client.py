"""
llm_client.py — Shared OpenAI-compatible LLM client
Primary provider is resolved from the generic/SiliconFlow settings, with
optional fallback to explicit OpenAI settings.
"""

import json
from dataclasses import dataclass

from openai import OpenAI
from config import (
    DEFAULT_MODEL,
    LLM_BASE_URL,
    OPENAI_BASE_URL,
    OPENAI_DEFAULT_MODEL,
    get_fallback_models,
    get_openai_api_key,
    get_primary_provider_api_key,
)


@dataclass(frozen=True)
class ProviderConfig:
    """Resolved provider settings for one LLM attempt path."""

    name: str
    api_key: str
    base_url: str
    default_model: str
    fallback_models: list[str]


def get_client(api_key: str, *, base_url: str = LLM_BASE_URL) -> OpenAI:
    """Return a configured OpenAI client for the current provider."""
    token = (api_key or "").strip()
    if not token:
        raise ValueError(
            "No API key loaded. Add a .env file or set "
            "LLM_API_KEY / SILICONFLOW_API_KEY / DEEPSEEK_API_KEY / OPENAI_API_KEY."
        )

    return OpenAI(
        api_key=token,
        base_url=base_url,
        timeout=90.0,
        max_retries=1,
    )


def _model_candidates(requested_model: str, fallback_models: list[str]) -> list[str]:
    """Build the ordered list of models to try for a request."""
    ordered = [requested_model, *fallback_models]
    seen = set()
    candidates = []
    for model in ordered:
        if not model or model in seen:
            continue
        seen.add(model)
        candidates.append(model)
    return candidates


def _error_text(exc: Exception) -> str:
    """Flatten provider error details into a searchable string."""
    parts = [str(exc)]
    status_code = getattr(exc, "status_code", None)
    if status_code is not None:
        parts.append(str(status_code))
    body = getattr(exc, "body", None)
    if body:
        parts.append(str(body))
    response = getattr(exc, "response", None)
    if response is not None:
        response_text = getattr(response, "text", None)
        if response_text:
            parts.append(str(response_text))
    return " ".join(parts).lower()


def _is_disabled_model_error(exc: Exception) -> bool:
    """Return True when the provider indicates the selected model is unavailable."""
    text = _error_text(exc)
    return (
        "model disabled" in text
        or '"code": 30003' in text
        or "'code': 30003" in text
        or "code 30003" in text
    )


def _is_insufficient_balance_error(exc: Exception) -> bool:
    """Return True when the provider indicates the account has no remaining credit."""
    text = _error_text(exc)
    return (
        "insufficient" in text and "balance" in text
        or '"code": 30001' in text
        or "'code': 30001" in text
        or "code 30001" in text
    )


def _requires_max_completion_tokens(exc: Exception) -> bool:
    """Return True when the provider requires max_completion_tokens instead of max_tokens."""
    text = _error_text(exc)
    return (
        "unsupported parameter" in text
        and "max_tokens" in text
        and "max_completion_tokens" in text
    )


def _provider_candidates(api_key: str, requested_model: str) -> list[ProviderConfig]:
    """Build the ordered list of providers to try for the request."""
    providers: list[ProviderConfig] = []
    primary_api_key = get_primary_provider_api_key()
    openai_key = get_openai_api_key()

    if primary_api_key:
        providers.append(
            ProviderConfig(
                name="primary",
                api_key=primary_api_key,
                base_url=LLM_BASE_URL,
                default_model=requested_model,
                fallback_models=get_fallback_models(),
            )
        )

    if openai_key:
        openai_provider = ProviderConfig(
            name="openai",
            api_key=openai_key,
            base_url=OPENAI_BASE_URL,
            default_model=OPENAI_DEFAULT_MODEL,
            fallback_models=[],
        )
        if not primary_api_key:
            providers.append(openai_provider)
        elif openai_key != primary_api_key or OPENAI_BASE_URL != LLM_BASE_URL:
            providers.append(openai_provider)

    if not providers and api_key:
        providers.append(
            ProviderConfig(
                name="primary",
                api_key=api_key,
                base_url=LLM_BASE_URL,
                default_model=requested_model,
                fallback_models=get_fallback_models(),
            )
        )

    return providers


def _chat_once(
    *,
    provider_name: str,
    client: OpenAI,
    model: str,
    system: str,
    user: str,
    temperature: float,
    max_tokens: int,
) -> str:
    """Run one chat completion call for a single model."""
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    if provider_name == "openai":
        response = client.chat.completions.create(
            model=model,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            messages=messages,
        )
        return response.choices[0].message.content.strip()

    try:
        response = client.chat.completions.create(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            messages=messages,
        )
    except Exception as exc:
        if not _requires_max_completion_tokens(exc):
            raise
        response = client.chat.completions.create(
            model=model,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            messages=messages,
        )
    return response.choices[0].message.content.strip()


def chat(
    api_key: str,
    system: str,
    user: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.1,
    max_tokens: int = 1500,
) -> str:
    """
    Simple chat completion — returns the response text.
    temperature=0.1 keeps outputs deterministic and consistent.
    """
    errors: list[str] = []
    attempted_models: list[str] = []

    for provider in _provider_candidates(api_key, model):
        client = get_client(provider.api_key, base_url=provider.base_url)
        for candidate in _model_candidates(provider.default_model, provider.fallback_models):
            attempted_models.append(f"{provider.name}:{candidate}")
            try:
                return _chat_once(
                    provider_name=provider.name,
                    client=client,
                    model=candidate,
                    system=system,
                    user=user,
                    temperature=temperature,
                    max_tokens=max_tokens,
                )
            except Exception as exc:
                if _is_disabled_model_error(exc):
                    errors.append(f"{provider.name}:{candidate}: {exc}")
                    continue
                if provider.name == "primary" and _is_insufficient_balance_error(exc):
                    errors.append(f"{provider.name}:{candidate}: {exc}")
                    break
                raise

    attempted = ", ".join(attempted_models)
    raise RuntimeError(
        "All configured LLM models were rejected by the provider. "
        f"Attempted: {attempted}. Last errors: {' | '.join(errors)}"
    )


def chat_json(
    api_key: str,
    system: str,
    user: str,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.1,
    max_tokens: int = 1500,
) -> dict | list:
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
