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


def _first_float(*names: str, default: float) -> float:
    """Return the first parseable float env var from the supplied names."""
    for name in names:
        value = os.getenv(name, "").strip()
        if not value:
            continue
        try:
            return float(value)
        except ValueError:
            continue
    return default


# ── OpenAI-compatible API settings ────────────────────────────────────────────
# Default target is SiliconFlow, with optional automatic fallback to OpenAI.
# Keep primary-provider settings separate from OpenAI fallback settings so
# `OPENAI_BASE_URL` / `OPENAI_MODEL` cannot accidentally override SiliconFlow.
# These can be overridden via env:
#   LLM_BASE_URL / SILICONFLOW_BASE_URL / DEEPSEEK_BASE_URL
#   LLM_MODEL / SILICONFLOW_MODEL / DEEPSEEK_MODEL
LLM_BASE_URL = _first_env(
    "LLM_BASE_URL",
    "SILICONFLOW_BASE_URL",
    "DEEPSEEK_BASE_URL",
    default="https://api.siliconflow.cn/v1",
)
OPENAI_BASE_URL = _first_env(
    "OPENAI_BASE_URL",
    default="https://api.openai.com/v1",
)

# Common model options:
# "deepseek-ai/DeepSeek-V3"                  ← SiliconFlow default
# "Qwen/Qwen2.5-72B-Instruct"                ← strong instruct fallback
# "Qwen/Qwen2.5-32B-Instruct"                ← cheaper instruct fallback
# "deepseek-ai/DeepSeek-R1"                  ← reasoning fallback
DEFAULT_MODEL = _first_env(
    "LLM_MODEL",
    "SILICONFLOW_MODEL",
    "DEEPSEEK_MODEL",
    default="deepseek-ai/DeepSeek-V3",
)

DEFAULT_FALLBACK_MODELS = [
    "Qwen/Qwen2.5-72B-Instruct",
    "Qwen/Qwen2.5-32B-Instruct",
    "deepseek-ai/DeepSeek-R1",
]
OPENAI_DEFAULT_MODEL = _first_env("OPENAI_MODEL", default="gpt-5.4-mini")


def get_fallback_models() -> list[str]:
    """Return fallback LLM models to try if the primary model is unavailable."""
    raw = _first_env("LLM_FALLBACK_MODELS", "SILICONFLOW_FALLBACK_MODELS")
    if not raw:
        return DEFAULT_FALLBACK_MODELS.copy()
    return [model.strip() for model in raw.split(",") if model.strip()]

# ── App settings ──────────────────────────────────────────────────────────────
APP_TITLE = "ESG Carbon Copilot"
FACTOR_VERSION = "EPA Supply Chain GHG Emission Factors v1.3.0"

BASE_DIR = Path(__file__).resolve().parent
DATA_SOURCES_DIR = BASE_DIR / "data_sources"
TAXONOMY_DIR = BASE_DIR / "taxonomy"
EMISSIONS_DIR = BASE_DIR / "emissions"
TRAINING_DIR = BASE_DIR / "training"
INFERENCE_DIR = BASE_DIR / "inference"
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
TESTS_DIR = BASE_DIR / "tests"

for directory in (TAXONOMY_DIR, EMISSIONS_DIR, DATA_DIR, MODELS_DIR):
    directory.mkdir(parents=True, exist_ok=True)

NAICS_2022_SOURCE_URL = "https://www.census.gov/naics/2022NAICS/2022_NAICS_Structure.xlsx"
NAICS_CONCORDANCE_SOURCE_URL = "https://www.census.gov/naics/concordances/2022_to_2017_NAICS.xlsx"
EPA_FACTORS_SOURCE_URL = (
    "https://pasteur.epa.gov/uploads/10.23719/1531143/"
    "SupplyChainGHGEmissionFactors_v1.3.0_NAICS_CO2e_USD2022.csv"
)
EPA_METHOD_DOC_URL = (
    "https://pasteur.epa.gov/uploads/10.23719/1531143/"
    "documents/Aboutv1.3SupplyChainGHGEmissionFactors.docx"
)
NAPCS_2022_SOURCE_URL = (
    "https://www2.census.gov/programs-surveys/economic-census/"
    "technical-documentation/product-codes-descriptions/"
    "NAPCS_Codes_Descriptions.xlsx"
)
PSC_2025_SOURCE_URL = "https://www.acquisition.gov/sites/default/files/manual/PSC%20April%202025.xlsx"
PSC_2025_MANUAL_URL = "https://www.acquisition.gov/content/psc-manual-april-2025.pdf"
USASPENDING_API_BASE = "https://api.usaspending.gov/api/v2"

NAICS_2022_CSV_PATH = TAXONOMY_DIR / "naics_2022.csv"
NAICS_2022_TO_2017_CSV_PATH = TAXONOMY_DIR / "naics_2022_to_2017.csv"
NAPCS_2022_CSV_PATH = TAXONOMY_DIR / "napcs_2022.csv"
PSC_2025_CSV_PATH = TAXONOMY_DIR / "psc_2025.csv"
EPA_FACTORS_CSV_PATH = EMISSIONS_DIR / "epa_factors_v1_3.csv"

REVIEWED_LABELS_PATH = DATA_DIR / "reviewed_labels.csv"
WEAK_LABELS_PATH = DATA_DIR / "weak_labels.csv"
SYNTHETIC_LABELS_PATH = DATA_DIR / "synthetic_labels.csv"
TRAINING_SOURCE_CSV_PATH = DATA_DIR / "final_invoice.csv"
TRAIN_CSV_PATH = DATA_DIR / "train.csv"
VAL_CSV_PATH = DATA_DIR / "val.csv"
TEST_CSV_PATH = DATA_DIR / "test.csv"

MODEL_PATH = MODELS_DIR / "naics_classifier.joblib"
LABEL_ENCODER_PATH = MODELS_DIR / "label_encoder.joblib"
CALIBRATED_MODEL_PATH = MODELS_DIR / "naics_classifier_calibrated.joblib"
MODEL_METADATA_PATH = MODELS_DIR / "metadata.json"
CALIBRATION_METADATA_PATH = MODELS_DIR / "calibration_artifacts.json"
EVALUATION_JSON_PATH = MODELS_DIR / "evaluation_metrics.json"
EVALUATION_CSV_PATH = MODELS_DIR / "evaluation_report.csv"

AUTO_ACCEPT_THRESHOLD = _first_float("AUTO_ACCEPT_THRESHOLD", default=0.80)
REVIEW_THRESHOLD = _first_float("REVIEW_THRESHOLD", default=0.55)
RANDOM_SEED = int(_first_env("MODEL_RANDOM_SEED", default="42"))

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


def get_primary_provider_api_key() -> str:
    """Return the configured non-OpenAI primary provider key, if any."""
    key = _first_env(
        "LLM_API_KEY",
        "SILICONFLOW_API_KEY",
        "DEEPSEEK_API_KEY",
    )
    return "" if key in _PLACEHOLDER_API_KEYS else key


def get_openai_api_key() -> str:
    """Return the OpenAI API key when configured explicitly."""
    key = _first_env("OPENAI_API_KEY")
    return "" if key in _PLACEHOLDER_API_KEYS else key
