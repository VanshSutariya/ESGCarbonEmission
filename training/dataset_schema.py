"""Canonical schema helpers for training datasets."""

from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd

from taxonomy.loader import get_category_group, normalize_naics_code

CANONICAL_COLUMNS = [
    "id",
    "description",
    "vendor_name",
    "naics_2022_code",
    "naics_2017_code",
    "category_group",
    "source",
    "label_quality",
    "split",
]

REVIEWED_LABEL_COLUMNS = CANONICAL_COLUMNS + [
    "reviewed_at",
    "original_naics_2022_code",
    "original_naics_2017_code",
    "original_confidence",
    "reviewer_source",
]

REQUIRED_COLUMNS = ["description", "naics_2022_code"]


def empty_dataset(columns: list[str] | None = None) -> pd.DataFrame:
    """Create an empty frame with the canonical schema."""
    return pd.DataFrame(columns=columns or CANONICAL_COLUMNS)


def normalize_training_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize a training frame to the canonical schema."""
    if df.empty:
        return empty_dataset()

    frame = df.copy()
    for column in CANONICAL_COLUMNS:
        if column not in frame:
            frame[column] = ""

    frame["description"] = frame["description"].astype(str).str.strip()
    frame["vendor_name"] = frame["vendor_name"].astype(str).str.strip()
    frame["naics_2022_code"] = frame["naics_2022_code"].map(normalize_naics_code)
    frame["naics_2017_code"] = frame["naics_2017_code"].map(normalize_naics_code)
    frame["source"] = frame["source"].replace("", "manual").astype(str).str.lower()
    frame["label_quality"] = (
        frame["label_quality"].replace("", "gold").astype(str).str.lower()
    )
    frame["split"] = frame["split"].replace("", "unassigned").astype(str).str.lower()
    frame["category_group"] = frame["category_group"].astype(str).str.strip()
    missing_group = frame["category_group"].eq("")
    frame.loc[missing_group, "category_group"] = frame.loc[missing_group, "naics_2022_code"].map(
        get_category_group
    )
    if "id" not in frame or frame["id"].eq("").all():
        frame["id"] = [str(index + 1) for index in range(len(frame))]
    else:
        frame["id"] = frame["id"].astype(str).str.strip()
    return frame[CANONICAL_COLUMNS].copy()


def build_reviewed_label_row(
    *,
    description: str,
    vendor_name: str,
    corrected_naics_2022_code: str,
    corrected_naics_2017_code: str,
    original_naics_2022_code: str,
    original_naics_2017_code: str,
    original_confidence: float,
    reviewer_source: str,
) -> dict[str, str]:
    """Create a reviewed-label record for manual corrections."""
    code_2022 = normalize_naics_code(corrected_naics_2022_code)
    return {
        "id": "",
        "description": description.strip(),
        "vendor_name": vendor_name.strip(),
        "naics_2022_code": code_2022,
        "naics_2017_code": normalize_naics_code(corrected_naics_2017_code),
        "category_group": get_category_group(code_2022),
        "source": "manual",
        "label_quality": "gold",
        "split": "unassigned",
        "reviewed_at": datetime.now(timezone.utc).isoformat(),
        "original_naics_2022_code": normalize_naics_code(original_naics_2022_code),
        "original_naics_2017_code": normalize_naics_code(original_naics_2017_code),
        "original_confidence": f"{float(original_confidence):.4f}",
        "reviewer_source": reviewer_source.strip() or "web_app",
    }
