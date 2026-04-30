"""Map canonical 2022 NAICS predictions to the 2017 NAICS codes used by EPA."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from typing import Any

from taxonomy.loader import get_concordance_candidates, get_naics_2022_record, normalize_naics_code


@dataclass
class MappingResult:
    """Resolved 2022->2017 NAICS mapping."""

    naics_2022_code: str
    naics_2022_title: str
    naics_2017_code: str | None
    naics_2017_title: str | None
    mapping_confidence: float
    requires_review: bool
    resolution: str
    candidates: list[dict[str, str]]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def map_naics_2022_to_2017(naics_2022_code: str) -> MappingResult:
    """Resolve a 2022 NAICS code to the best 2017 concordance row."""
    code = normalize_naics_code(naics_2022_code)
    record = get_naics_2022_record(code) or {
        "naics_2022_code": code,
        "naics_2022_title": "",
        "category_group": "Unknown",
    }
    candidates = get_concordance_candidates(code)
    if not candidates:
        return MappingResult(
            naics_2022_code=code,
            naics_2022_title=record["naics_2022_title"],
            naics_2017_code=None,
            naics_2017_title=None,
            mapping_confidence=0.0,
            requires_review=True,
            resolution="no-match",
            candidates=[],
        )

    unique_codes = {candidate["naics_2017_code"] for candidate in candidates}
    if len(unique_codes) == 1:
        selected = candidates[0]
        return MappingResult(
            naics_2022_code=code,
            naics_2022_title=record["naics_2022_title"],
            naics_2017_code=selected["naics_2017_code"],
            naics_2017_title=selected["naics_2017_title"],
            mapping_confidence=1.0,
            requires_review=False,
            resolution="direct",
            candidates=candidates,
        )

    exact_code_candidate = next(
        (candidate for candidate in candidates if candidate["naics_2017_code"] == code),
        None,
    )
    if exact_code_candidate:
        return MappingResult(
            naics_2022_code=code,
            naics_2022_title=record["naics_2022_title"],
            naics_2017_code=exact_code_candidate["naics_2017_code"],
            naics_2017_title=exact_code_candidate["naics_2017_title"],
            mapping_confidence=0.60,
            requires_review=True,
            resolution="same-code-ambiguous",
            candidates=candidates,
        )

    best = max(
        candidates,
        key=lambda candidate: SequenceMatcher(
            None,
            record["naics_2022_title"].lower(),
            candidate["naics_2017_title"].lower(),
        ).ratio(),
    )
    score = SequenceMatcher(
        None,
        record["naics_2022_title"].lower(),
        best["naics_2017_title"].lower(),
    ).ratio()
    return MappingResult(
        naics_2022_code=code,
        naics_2022_title=record["naics_2022_title"],
        naics_2017_code=best["naics_2017_code"],
        naics_2017_title=best["naics_2017_title"],
        mapping_confidence=round(score, 4),
        requires_review=True,
        resolution="title-similarity",
        candidates=candidates,
    )
