"""Persist user-reviewed corrections for future retraining."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from config import REVIEWED_LABELS_PATH
from training.dataset_schema import REVIEWED_LABEL_COLUMNS, build_reviewed_label_row


def ensure_reviewed_labels_file(path: Path = REVIEWED_LABELS_PATH) -> None:
    """Create the reviewed-label store with the expected header if missing."""
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEWED_LABEL_COLUMNS)
        writer.writeheader()


def append_reviewed_corrections(
    classifications: list[dict[str, Any]],
    *,
    vendor_name: str = "",
    reviewer_source: str = "web_app",
    path: Path = REVIEWED_LABELS_PATH,
) -> int:
    """Append corrected labels only when the user changed the top prediction."""
    ensure_reviewed_labels_file(path)

    rows: list[dict[str, str]] = []
    for classification in classifications:
        corrected = classification.get("confirmed_naics_2022")
        original = classification.get("predicted_naics_2022_code")
        if not corrected or corrected == original:
            continue
        rows.append(
            build_reviewed_label_row(
                description=classification.get("description", ""),
                vendor_name=classification.get("vendor_name", vendor_name),
                corrected_naics_2022_code=corrected,
                corrected_naics_2017_code=classification.get("final_naics_2017_code", ""),
                original_naics_2022_code=original or "",
                original_naics_2017_code=classification.get("mapped_naics_2017_code", ""),
                original_confidence=float(classification.get("final_confidence") or 0.0),
                reviewer_source=reviewer_source,
            )
        )

    if not rows:
        return 0

    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEWED_LABEL_COLUMNS)
        writer.writerows(rows)
    return len(rows)
