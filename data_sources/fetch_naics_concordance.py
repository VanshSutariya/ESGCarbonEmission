"""Fetch the official Census 2022->2017 NAICS concordance and save it as CSV."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import NAICS_2022_TO_2017_CSV_PATH, NAICS_CONCORDANCE_SOURCE_URL
from data_sources.common import download_file, normalize_title, read_excel
from taxonomy.loader import normalize_naics_code


def fetch_naics_concordance() -> None:
    workbook = download_file(
        NAICS_CONCORDANCE_SOURCE_URL,
        expected_suffix=".xlsx",
    )
    frame = read_excel(workbook, header=2)
    frame = frame.rename(
        columns={
            "2022 NAICS Code": "naics_2022_code",
            "2022 NAICS Title": "naics_2022_title",
            "2017 NAICS Code": "naics_2017_code",
            "2017 NAICS Title\n(and specific piece of the 2017 industry that is contained in the 2022 industry) ": "naics_2017_title",
            "2017 NAICS Title (and specific piece of the 2017 industry that is contained in the 2022 industry)": "naics_2017_title",
        }
    )
    frame = frame[["naics_2022_code", "naics_2022_title", "naics_2017_code", "naics_2017_title"]].copy()
    frame["naics_2022_code"] = frame["naics_2022_code"].map(normalize_naics_code)
    frame["naics_2017_code"] = frame["naics_2017_code"].map(normalize_naics_code)
    frame["naics_2022_title"] = frame["naics_2022_title"].map(normalize_title)
    frame["naics_2017_title"] = frame["naics_2017_title"].map(normalize_title)
    frame = frame[(frame["naics_2022_code"] != "") & (frame["naics_2017_code"] != "")].copy()
    counts = frame.groupby("naics_2022_code")["naics_2017_code"].nunique()
    frame["is_ambiguous"] = frame["naics_2022_code"].map(lambda code: counts.get(code, 0) > 1)
    frame.to_csv(NAICS_2022_TO_2017_CSV_PATH, index=False)
    print(f"Saved {len(frame)} rows to {NAICS_2022_TO_2017_CSV_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch the official 2022->2017 Census concordance.")
    parser.parse_args()
    fetch_naics_concordance()


if __name__ == "__main__":
    main()
