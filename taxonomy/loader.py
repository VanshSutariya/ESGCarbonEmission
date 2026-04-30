"""Load official taxonomy tables from CSVs produced by the data-source scripts."""

from __future__ import annotations

from functools import lru_cache
from typing import Any

import pandas as pd

from config import (
    NAPCS_2022_CSV_PATH,
    NAICS_2022_CSV_PATH,
    NAICS_2022_TO_2017_CSV_PATH,
    PSC_2025_CSV_PATH,
)


def normalize_naics_code(value: Any) -> str:
    """Normalize a NAICS code to digits only."""
    return "".join(ch for ch in str(value or "") if ch.isdigit())


def _require_file(path) -> None:
    if not path.exists():
        raise FileNotFoundError(
            f"Missing required file: {path}. Run the matching fetch script first."
        )


def _normalize_text(value: Any) -> str:
    return " ".join(str(value or "").split()).strip()


@lru_cache(maxsize=1)
def load_naics_2022() -> pd.DataFrame:
    """Load the canonical 2022 NAICS table."""
    _require_file(NAICS_2022_CSV_PATH)
    df = pd.read_csv(NAICS_2022_CSV_PATH, dtype=str).fillna("")
    df["naics_2022_code"] = df["naics_2022_code"].map(normalize_naics_code)
    df["naics_2022_title"] = df["naics_2022_title"].map(_normalize_text)
    df["change_indicator"] = df.get("change_indicator", "").map(_normalize_text)
    df["level"] = df["naics_2022_code"].map(len)

    sector_map = {
        row.naics_2022_code[:2]: row.naics_2022_title
        for row in df.itertuples(index=False)
        if len(row.naics_2022_code) == 2
    }
    df["category_group"] = df["naics_2022_code"].map(
        lambda code: sector_map.get(code[:2], "Unknown")
    )
    return df[df["naics_2022_code"] != ""].copy()


@lru_cache(maxsize=1)
def load_concordance() -> pd.DataFrame:
    """Load the official 2022->2017 NAICS concordance."""
    _require_file(NAICS_2022_TO_2017_CSV_PATH)
    df = pd.read_csv(NAICS_2022_TO_2017_CSV_PATH, dtype=str).fillna("")
    df["naics_2022_code"] = df["naics_2022_code"].map(normalize_naics_code)
    df["naics_2017_code"] = df["naics_2017_code"].map(normalize_naics_code)
    df["naics_2022_title"] = df["naics_2022_title"].map(_normalize_text)
    df["naics_2017_title"] = df["naics_2017_title"].map(_normalize_text)
    df["is_ambiguous"] = (
        df.get("is_ambiguous", "False")
        .astype(str)
        .str.lower()
        .isin({"1", "true", "yes"})
    )
    return df[
        (df["naics_2022_code"] != "") & (df["naics_2017_code"] != "")
    ].copy()


@lru_cache(maxsize=1)
def load_napcs_2022() -> pd.DataFrame:
    """Load the official NAPCS seed table if present."""
    if not NAPCS_2022_CSV_PATH.exists():
        return pd.DataFrame(columns=["napcs_code", "description"])
    df = pd.read_csv(NAPCS_2022_CSV_PATH, dtype=str).fillna("")
    df["napcs_code"] = df["napcs_code"].map(normalize_naics_code)
    df["description"] = df["description"].map(_normalize_text)
    return df[df["napcs_code"] != ""].copy()


@lru_cache(maxsize=1)
def load_psc_2025() -> pd.DataFrame:
    """Load the official PSC seed table if present."""
    if not PSC_2025_CSV_PATH.exists():
        return pd.DataFrame(columns=["psc_code", "psc_name", "psc_description"])
    df = pd.read_csv(PSC_2025_CSV_PATH, dtype=str).fillna("")
    for column in ("psc_code", "psc_name", "psc_description"):
        if column not in df:
            df[column] = ""
    df["psc_code"] = df["psc_code"].map(lambda value: str(value or "").strip().upper())
    df["psc_name"] = df["psc_name"].map(_normalize_text)
    df["psc_description"] = df["psc_description"].map(_normalize_text)
    return df[df["psc_code"] != ""].copy()


@lru_cache(maxsize=1)
def _naics_lookup() -> dict[str, dict[str, str]]:
    records = {}
    for row in load_naics_2022().itertuples(index=False):
        records[row.naics_2022_code] = {
            "naics_2022_code": row.naics_2022_code,
            "naics_2022_title": row.naics_2022_title,
            "change_indicator": row.change_indicator,
            "category_group": row.category_group,
            "level": str(row.level),
        }
    return records


def get_naics_2022_record(code: str) -> dict[str, str] | None:
    """Return a single 2022 NAICS record."""
    return _naics_lookup().get(normalize_naics_code(code))


def get_category_group(code: str) -> str:
    """Return the high-level sector title for a NAICS code."""
    record = get_naics_2022_record(code)
    return record["category_group"] if record else "Unknown"


def get_concordance_candidates(naics_2022_code: str) -> list[dict[str, str]]:
    """Return all concordance candidates for a 2022 NAICS code."""
    code = normalize_naics_code(naics_2022_code)
    df = load_concordance()
    subset = df[df["naics_2022_code"] == code].drop_duplicates(
        subset=["naics_2022_code", "naics_2017_code", "naics_2017_title"]
    )
    return [
        {
            "naics_2022_code": row.naics_2022_code,
            "naics_2022_title": row.naics_2022_title,
            "naics_2017_code": row.naics_2017_code,
            "naics_2017_title": row.naics_2017_title,
            "is_ambiguous": str(bool(row.is_ambiguous)),
        }
        for row in subset.itertuples(index=False)
    ]


def get_naics_2022_options() -> list[dict[str, str]]:
    """Return 6-digit 2022 NAICS options for UI overrides."""
    df = load_naics_2022()
    subset = df[df["level"] == 6].sort_values("naics_2022_code")
    return [
        {
            "code": row.naics_2022_code,
            "title": row.naics_2022_title,
            "label": f"{row.naics_2022_code} — {row.naics_2022_title}",
            "category_group": row.category_group,
        }
        for row in subset.itertuples(index=False)
    ]
