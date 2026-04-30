"""Build the PSC seed phrase table from the structured Acquisition.gov workbook."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import PSC_2025_CSV_PATH, PSC_2025_SOURCE_URL
from data_sources.common import download_file, read_excel


def _normalize_psc_code(value: str) -> str:
    text = str(value or "").strip()
    if text.endswith(".0"):
        text = text[:-2]
    return text.upper()


def build_psc_seed_data() -> None:
    workbook = download_file(PSC_2025_SOURCE_URL, expected_suffix=".xlsx")
    frame = read_excel(workbook, header=0)
    frame = frame.rename(
        columns={
            "PSC CODE": "psc_code",
            "PRODUCT AND SERVICE CODE NAME": "psc_name",
            "PRODUCT AND SERVICE CODE FULL NAME (DESCRIPTION)": "psc_description",
            "Parent PSC Code": "parent_psc_code",
            "PSC Category: Service (S)/Product (P)": "psc_category",
        }
    )
    keep = ["psc_code", "psc_name", "psc_description", "parent_psc_code", "psc_category"]
    frame = frame[keep].copy()
    frame["psc_code"] = frame["psc_code"].map(_normalize_psc_code)
    frame["psc_name"] = frame["psc_name"].astype(str).str.strip()
    frame["psc_description"] = frame["psc_description"].astype(str).str.strip()
    frame["parent_psc_code"] = frame["parent_psc_code"].astype(str).str.strip()
    frame["psc_category"] = frame["psc_category"].astype(str).str.strip()
    frame = frame[frame["psc_code"] != ""].copy()
    frame.to_csv(PSC_2025_CSV_PATH, index=False)
    print(f"Saved {len(frame)} PSC rows to {PSC_2025_CSV_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the PSC seed phrase table.")
    parser.parse_args()
    build_psc_seed_data()


if __name__ == "__main__":
    main()
