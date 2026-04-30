"""Application-facing wrapper around the local NAICS classifier."""

from __future__ import annotations

from typing import Any

from emissions.factor_loader import get_factor
from inference.candidate_mapper import map_naics_2022_to_2017
from inference.predict import predict_batch
from taxonomy.loader import get_naics_2022_record, normalize_naics_code


def _candidate_from_code(naics_2022_code: str, *, confidence: float) -> dict[str, Any]:
    code = normalize_naics_code(naics_2022_code)
    record = get_naics_2022_record(code) or {
        "naics_2022_title": "",
        "category_group": "Unknown",
    }
    mapping = map_naics_2022_to_2017(code)
    factor = get_factor(mapping.naics_2017_code or "")
    return {
        "naics_2022_code": code,
        "naics_2022_title": record["naics_2022_title"],
        "naics_2017_code": mapping.naics_2017_code,
        "naics_2017_title": mapping.naics_2017_title,
        "confidence": round(confidence, 4),
        "mapping_confidence": mapping.mapping_confidence,
        "mapping_requires_review": mapping.requires_review,
        "category_group": record["category_group"],
        "factor_kg_co2e_per_2022_usd": (
            factor["factor_with_margins"] if factor else None
        ),
        "factor_unit": factor["unit"] if factor else None,
        "resolution": mapping.resolution,
    }


def apply_manual_override(classification: dict[str, Any], selected_code: str) -> dict[str, Any]:
    """Apply a human-reviewed 2022 NAICS override."""
    selected_code = normalize_naics_code(selected_code)
    updated = dict(classification)
    top_code = classification.get("predicted_naics_2022_code", "")

    if not selected_code or selected_code == top_code:
        updated["confirmed_naics_2022"] = None
        updated["confirmed_naics_2017"] = None
        updated["final_naics_2022_code"] = classification.get("predicted_naics_2022_code", "")
        updated["final_naics_2022_title"] = classification.get("predicted_naics_2022_title", "")
        updated["final_naics_2017_code"] = classification.get("mapped_naics_2017_code")
        updated["final_naics_2017_title"] = classification.get("mapped_naics_2017_title")
        updated["final_confidence"] = float(classification.get("predictions", [{}])[0].get("confidence", 0.0))
        return updated

    candidate = next(
        (
            prediction
            for prediction in classification.get("predictions", [])
            if prediction.get("naics_2022_code") == selected_code
        ),
        None,
    )
    if candidate is None:
        candidate = _candidate_from_code(selected_code, confidence=1.0)

    updated["confirmed_naics_2022"] = selected_code
    updated["confirmed_naics_2017"] = candidate.get("naics_2017_code")
    updated["final_naics_2022_code"] = candidate.get("naics_2022_code")
    updated["final_naics_2022_title"] = candidate.get("naics_2022_title")
    updated["final_naics_2017_code"] = candidate.get("naics_2017_code")
    updated["final_naics_2017_title"] = candidate.get("naics_2017_title")
    updated["final_confidence"] = 1.0
    updated["requires_review"] = False
    updated["status"] = "human_override"
    updated["category_group"] = candidate.get("category_group", updated.get("category_group", "Unknown"))
    return updated


def classify_all_items(line_items: list[dict[str, Any]], *, vendor_name: str = "") -> list[dict[str, Any]]:
    """Classify all non-zero line items with the local baseline model."""
    rows = []
    for item in line_items:
        description = str(item.get("description", "")).strip()
        amount = float(item.get("amount", 0) or 0.0)
        if not description or amount <= 0:
            continue
        rows.append(
            {
                "description": description,
                "vendor_name": vendor_name,
                "amount": amount,
                "quantity": float(item.get("quantity", 1) or 1.0),
                "unit_price": float(item.get("unit_price", amount) or amount),
            }
        )
    return predict_batch(rows)
