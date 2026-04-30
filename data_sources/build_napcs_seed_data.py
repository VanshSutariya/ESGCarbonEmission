"""Build the official NAPCS seed phrase table from the Census workbook."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import NAPCS_2022_CSV_PATH, NAPCS_2022_SOURCE_URL
from data_sources.common import download_file, read_excel
from taxonomy.loader import normalize_naics_code


def build_napcs_seed_data() -> None:
    workbook = download_file(NAPCS_2022_SOURCE_URL, expected_suffix=".xlsx")
    frame = read_excel(workbook, header=0)
    frame = frame.rename(columns={"Code": "napcs_code", "Description": "description"})
    frame = frame[["napcs_code", "description"]].copy()
    frame["napcs_code"] = frame["napcs_code"].map(normalize_naics_code)
    frame["description"] = frame["description"].astype(str).str.strip()
    frame = frame[(frame["napcs_code"] != "") & (frame["description"] != "")].copy()
    frame.to_csv(NAPCS_2022_CSV_PATH, index=False)
    print(f"Saved {len(frame)} NAPCS rows to {NAPCS_2022_CSV_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the NAPCS seed phrase table.")
    parser.parse_args()
    build_napcs_seed_data()


if __name__ == "__main__":
    main()
