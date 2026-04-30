"""Official EPA factor-table loader."""

from __future__ import annotations

import csv
import re
from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any

from config import EPA_FACTORS_CSV_PATH, FACTOR_VERSION

FACTOR_WITH_MARGINS_FIELD = "Supply Chain Emission Factors with Margins"


@dataclass(frozen=True)
class FactorRecord:
    """Single EPA factor row."""

    naics_2017_code: str
    naics_2017_title: str
    unit: str
    factor_without_margins: float | None
    margins_component: float | None
    factor_with_margins: float
    reference_useeio_code: str


def _normalize_header(value: str) -> str:
    lowered = value.strip().lower()
    lowered = re.sub(r"[^a-z0-9]+", "_", lowered)
    return lowered.strip("_")


def _as_float(value: Any) -> float | None:
    text = str(value or "").strip()
    if not text:
        return None
    return float(text)


def _validate_unit(unit: str) -> None:
    normalized = unit.lower()
    if "kg co2e/2022 usd" not in normalized or "purchaser price" not in normalized:
        raise ValueError(
            "EPA factor file unit is not the expected purchaser-price spend factor: "
            f"{unit}"
        )


@lru_cache(maxsize=1)
def load_epa_factors(csv_path=EPA_FACTORS_CSV_PATH) -> dict[str, FactorRecord]:
    """Load the official EPA CSV and expose a lookup by 2017 NAICS code."""
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Missing EPA factor file: {csv_path}. Run python data_sources/fetch_epa_factors.py."
        )

    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("EPA factor CSV does not contain a header row.")

        header_map = {_normalize_header(name): name for name in reader.fieldnames}
        required = {
            "2017_naics_code",
            "2017_naics_title",
            "unit",
            "supply_chain_emission_factors_with_margins",
        }
        missing = sorted(required - set(header_map))
        if missing:
            raise ValueError(
                "EPA factor CSV is missing required columns: " + ", ".join(missing)
            )

        lookup: dict[str, FactorRecord] = {}
        for row in reader:
            code = "".join(ch for ch in str(row[header_map["2017_naics_code"]]) if ch.isdigit())
            if not code:
                continue
            unit = str(row[header_map["unit"]]).strip()
            _validate_unit(unit)
            lookup[code] = FactorRecord(
                naics_2017_code=code,
                naics_2017_title=str(row[header_map["2017_naics_title"]]).strip(),
                unit=unit,
                factor_without_margins=_as_float(
                    row.get(header_map.get("supply_chain_emission_factors_without_margins", ""))
                ),
                margins_component=_as_float(
                    row.get(header_map.get("margins_of_supply_chain_emission_factors", ""))
                ),
                factor_with_margins=float(
                    row[header_map["supply_chain_emission_factors_with_margins"]]
                ),
                reference_useeio_code=str(
                    row.get(header_map.get("reference_useeio_code", ""), "")
                ).strip(),
            )
    return lookup


def get_factor(naics_2017_code: str) -> dict[str, Any] | None:
    """Return a factor lookup row as a dict."""
    code = "".join(ch for ch in str(naics_2017_code or "") if ch.isdigit())
    record = load_epa_factors().get(code)
    if not record:
        return None
    payload = asdict(record)
    payload["factor_version"] = FACTOR_VERSION
    return payload
