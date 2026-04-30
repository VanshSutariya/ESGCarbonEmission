"""Fetch the official 2022 Census NAICS structure and save it as CSV."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import NAICS_2022_CSV_PATH, NAICS_2022_SOURCE_URL
from data_sources.common import download_file, normalize_title, read_excel
from taxonomy.loader import normalize_naics_code


def fetch_naics_2022() -> None:
    workbook = download_file(
        NAICS_2022_SOURCE_URL,
        expected_suffix=".xlsx",
    )
    frame = read_excel(workbook, header=2)
    frame = frame.rename(
        columns={
            "Change Indicator": "change_indicator",
            "2022 NAICS Code": "naics_2022_code",
            "2022 NAICS Title": "naics_2022_title",
        }
    )
    frame = frame[["change_indicator", "naics_2022_code", "naics_2022_title"]].copy()
    frame["naics_2022_code"] = frame["naics_2022_code"].map(normalize_naics_code)
    frame["naics_2022_title"] = frame["naics_2022_title"].map(normalize_title)
    frame["level"] = frame["naics_2022_code"].map(len)
    frame = frame[frame["naics_2022_code"] != ""].copy()
    frame.to_csv(NAICS_2022_CSV_PATH, index=False)
    print(f"Saved {len(frame)} rows to {NAICS_2022_CSV_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch the official 2022 Census NAICS structure.")
    parser.parse_args()
    fetch_naics_2022()


if __name__ == "__main__":
    main()
