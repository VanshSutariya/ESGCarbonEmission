"""Fetch the official EPA factor CSV and validate it."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import EPA_FACTORS_CSV_PATH, EPA_FACTORS_SOURCE_URL
from data_sources.common import download_file
from emissions.factor_loader import load_epa_factors


def fetch_epa_factors() -> None:
    download_file(EPA_FACTORS_SOURCE_URL, EPA_FACTORS_CSV_PATH, expected_suffix=".csv")
    lookup = load_epa_factors(EPA_FACTORS_CSV_PATH)
    print(f"Saved {len(lookup)} EPA factor rows to {EPA_FACTORS_CSV_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch the official EPA factor CSV.")
    parser.parse_args()
    fetch_epa_factors()


if __name__ == "__main__":
    main()
