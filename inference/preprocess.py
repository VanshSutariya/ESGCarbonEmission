"""Deterministic text preprocessing for invoice descriptions."""

from __future__ import annotations

import re
from typing import Any

VENDOR_ALIAS_MAP = {
    "aws": "amazon web services",
    "amazon aws": "amazon web services",
    "gcp": "google cloud",
    "google cloud platform": "google cloud",
    "msft": "microsoft",
    "fedex": "federal express",
    "ups": "united parcel service",
}

SYNONYM_MAP = {
    "svc": "service",
    "svcs": "services",
    "subscr": "subscription",
    "sub ": "subscription ",
    "retainer": "services retainer",
}


def _clean_text(value: Any) -> str:
    text = str(value or "").strip().lower()
    text = text.replace("–", "-").replace("—", "-").replace("/", " / ")
    text = re.sub(r"[^\w\s\-\./+#]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    for source, target in SYNONYM_MAP.items():
        text = text.replace(source, target)
    return re.sub(r"\s+", " ", text).strip()


def normalize_vendor_name(vendor_name: Any) -> str:
    """Normalize vendor aliases without discarding the original vendor signal."""
    text = _clean_text(vendor_name)
    return VENDOR_ALIAS_MAP.get(text, text)


def preprocess_description(description: Any) -> str:
    """Normalize the line-item description while preserving model numbers and tiers."""
    return _clean_text(description)


def build_inference_row(description: Any, vendor_name: Any = "") -> dict[str, str]:
    """Build the normalized text features used by training and inference."""
    vendor_normalized = normalize_vendor_name(vendor_name)
    description_clean = preprocess_description(description)
    return {
        "description": str(description or "").strip(),
        "vendor_name": str(vendor_name or "").strip(),
        "description_preprocessed": description_clean,
        "vendor_name_normalized": vendor_normalized,
        "combined_text": " ".join(part for part in [vendor_normalized, description_clean] if part),
    }
