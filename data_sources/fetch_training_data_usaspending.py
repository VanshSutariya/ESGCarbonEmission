"""Collect weakly labeled procurement text from USAspending into training format."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import USASPENDING_API_BASE, WEAK_LABELS_PATH
from training.dataset_schema import normalize_training_frame
from inference.candidate_mapper import map_naics_2022_to_2017

DEFAULT_ENDPOINT = f"{USASPENDING_API_BASE}/search/spending_by_award/"
DEFAULT_PAYLOAD = {
    "filters": {
        "award_type_codes": ["02", "03", "04", "05"],
    },
    "fields": [
        "Recipient Name",
        "Award Description",
        "Description",
        "NAICS Code",
        "NAICS Description",
        "PSC Code",
        "PSC Description",
    ],
    "limit": 100,
    "page": 1,
    "subawards": False,
}


def _first_value(payload: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = payload.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return ""


def _parse_results(results: list[dict[str, Any]]) -> pd.DataFrame:
    rows = []
    for item in results:
        description = _first_value(item, "Award Description", "Description", "award_description", "description")
        naics_code = _first_value(item, "NAICS Code", "naics_code")
        if not description or not naics_code:
            continue
        mapping = map_naics_2022_to_2017(naics_code)
        rows.append(
            {
                "description": description,
                "vendor_name": _first_value(item, "Recipient Name", "recipient_name"),
                "naics_2022_code": naics_code,
                "naics_2017_code": mapping.naics_2017_code or "",
                "category_group": "",
                "source": "usaspending",
                "label_quality": "weak",
                "split": "unassigned",
            }
        )
    return normalize_training_frame(pd.DataFrame(rows))


def fetch_training_data_usaspending(payload_file: Path | None = None) -> pd.DataFrame:
    """Fetch weak labels from USAspending or parse a local API export."""
    payload = DEFAULT_PAYLOAD
    if payload_file:
        payload = json.loads(payload_file.read_text())

    response = requests.post(DEFAULT_ENDPOINT, json=payload, timeout=90)
    response.raise_for_status()
    data = response.json()
    results = data.get("results", [])
    if not isinstance(results, list):
        raise ValueError("USAspending response did not contain a result list.")
    frame = _parse_results(results)
    frame.to_csv(WEAK_LABELS_PATH, index=False)
    print(f"Saved {len(frame)} weak-label rows to {WEAK_LABELS_PATH}")
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch weak labels from USAspending.")
    parser.add_argument(
        "--payload-file",
        type=Path,
        default=None,
        help="Optional JSON file with a custom USAspending request payload.",
    )
    args = parser.parse_args()
    fetch_training_data_usaspending(payload_file=args.payload_file)


if __name__ == "__main__":
    main()
