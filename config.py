"""
config.py — Central configuration for the ESG Carbon Copilot
Loads env settings from real local environment files only.
"""

import os
from pathlib import Path
from dotenv import load_dotenv


for env_file in (".env", ".env.local"):
    path = Path(env_file)
    if path.exists():
        load_dotenv(path, override=False)


def _first_env(*names: str, default: str = "") -> str:
    """Return the first non-empty env var from the supplied names."""
    for name in names:
        value = os.getenv(name, "").strip()
        if value:
            return value
    return default


# ── OpenAI-compatible API settings ────────────────────────────────────────────
# Default target is SiliconFlow, but these can be overridden via env:
#   LLM_BASE_URL / OPENAI_BASE_URL / SILICONFLOW_BASE_URL
#   LLM_MODEL / OPENAI_MODEL / SILICONFLOW_MODEL / DEEPSEEK_MODEL
LLM_BASE_URL = _first_env(
    "LLM_BASE_URL",
    "OPENAI_BASE_URL",
    "SILICONFLOW_BASE_URL",
    default="https://api.siliconflow.cn/v1",
)

# Common model options:
# "deepseek-ai/DeepSeek-V2.5"                ← SiliconFlow model id
# "deepseek-chat"                            ← DeepSeek direct model id
# "Qwen/Qwen2.5-72B-Instruct"                ← SiliconFlow alternative
# "deepseek-ai/DeepSeek-R1-Distill-Llama-8B" ← fast & lightweight
DEFAULT_MODEL = _first_env(
    "LLM_MODEL",
    "OPENAI_MODEL",
    "SILICONFLOW_MODEL",
    "DEEPSEEK_MODEL",
    default="deepseek-ai/DeepSeek-V2.5",
)

# ── App settings ──────────────────────────────────────────────────────────────
APP_TITLE = "ESG Carbon Copilot"
FACTOR_VERSION = "EPA USEEIO v1.3 (2022 USD)"

_PLACEHOLDER_API_KEYS = {
    "sk-your-key-here",
    "your-api-key-here",
    "replace-me",
}

def get_api_key() -> str:
    """Return the first configured API key from supported env names."""
    key = _first_env(
        "LLM_API_KEY",
        "SILICONFLOW_API_KEY",
        "DEEPSEEK_API_KEY",
        "OPENAI_API_KEY",
    )
    return "" if key in _PLACEHOLDER_API_KEYS else key
