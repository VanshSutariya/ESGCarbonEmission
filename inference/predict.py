"""Predict 2022 NAICS codes with the trained local classifier."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import AUTO_ACCEPT_THRESHOLD, REVIEW_THRESHOLD
from emissions.factor_loader import get_factor
from inference.candidate_mapper import map_naics_2022_to_2017
from inference.model_store import ModelBundle, load_model_bundle
from inference.preprocess import build_inference_row
from taxonomy.loader import get_naics_2022_record


def _top_indices(probabilities: np.ndarray, limit: int = 3) -> list[int]:
    return list(np.argsort(probabilities)[::-1][:limit])


def _model_label_from_probability_index(bundle: ModelBundle, index: int) -> int:
    classes = getattr(bundle.model, "classes_", None)
    if classes is None:
        return index
    return int(classes[index])


def _build_candidates(
    probabilities: np.ndarray,
    bundle: ModelBundle,
    limit: int = 3,
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    top_indices = _top_indices(probabilities, limit=limit)
    for index in top_indices:
        model_label = _model_label_from_probability_index(bundle, index)
        naics_2022_code = bundle.label_encoder.inverse_transform([model_label])[0]
        naics_record = get_naics_2022_record(naics_2022_code) or {
            "naics_2022_title": "",
            "category_group": "Unknown",
        }
        mapping = map_naics_2022_to_2017(naics_2022_code)
        factor = get_factor(mapping.naics_2017_code or "")
        candidates.append(
            {
                "naics_2022_code": naics_2022_code,
                "naics_2022_title": naics_record["naics_2022_title"],
                "naics_2017_code": mapping.naics_2017_code,
                "naics_2017_title": mapping.naics_2017_title,
                "confidence": round(float(probabilities[index]), 4),
                "mapping_confidence": mapping.mapping_confidence,
                "mapping_requires_review": mapping.requires_review,
                "category_group": naics_record["category_group"],
                "factor_kg_co2e_per_2022_usd": (
                    factor["factor_with_margins"] if factor else None
                ),
                "factor_unit": factor["unit"] if factor else None,
                "resolution": mapping.resolution,
            }
        )
    return candidates


def predict_batch(
    rows: list[dict[str, Any]],
    *,
    bundle: ModelBundle | None = None,
) -> list[dict[str, Any]]:
    """Predict top candidates for a batch of invoice line items."""
    active_bundle = bundle or load_model_bundle()
    feature_frame = pd.DataFrame(
        [build_inference_row(row.get("description", ""), row.get("vendor_name", "")) for row in rows]
    )
    probabilities = active_bundle.model.predict_proba(feature_frame)

    predictions: list[dict[str, Any]] = []
    for row, row_probabilities in zip(rows, probabilities):
        candidates = _build_candidates(row_probabilities, active_bundle)
        top_candidate = candidates[0]
        confidence = float(top_candidate["confidence"])
        requires_review = (
            confidence < REVIEW_THRESHOLD
            or top_candidate["mapping_requires_review"]
        )
        status = (
            "auto_accept"
            if confidence >= AUTO_ACCEPT_THRESHOLD and not top_candidate["mapping_requires_review"]
            else "suggest"
            if confidence >= REVIEW_THRESHOLD
            else "review"
        )
        predictions.append(
            {
                "description": row.get("description", ""),
                "vendor_name": row.get("vendor_name", ""),
                "amount": float(row.get("amount") or 0.0),
                "quantity": float(row.get("quantity") or 1.0),
                "unit_price": float(row.get("unit_price") or row.get("amount") or 0.0),
                "predictions": candidates,
                "predicted_naics_2022_code": top_candidate["naics_2022_code"],
                "predicted_naics_2022_title": top_candidate["naics_2022_title"],
                "mapped_naics_2017_code": top_candidate["naics_2017_code"],
                "mapped_naics_2017_title": top_candidate["naics_2017_title"],
                "category_group": top_candidate["category_group"],
                "final_naics_2022_code": top_candidate["naics_2022_code"],
                "final_naics_2022_title": top_candidate["naics_2022_title"],
                "final_naics_2017_code": top_candidate["naics_2017_code"],
                "final_naics_2017_title": top_candidate["naics_2017_title"],
                "final_confidence": confidence,
                "status": status,
                "requires_review": requires_review,
                "confirmed_naics_2022": None,
                "confirmed_naics_2017": None,
            }
        )
    return predictions


def predict_single(
    *,
    text: str,
    vendor: str = "",
    amount: float | None = None,
    bundle: ModelBundle | None = None,
) -> dict[str, Any]:
    """Convenience wrapper for single-text prediction."""
    return predict_batch(
        [{"description": text, "vendor_name": vendor, "amount": amount or 0.0}],
        bundle=bundle,
    )[0]


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict 2022 NAICS from a spend line item.")
    parser.add_argument("--text", required=True, help="Line-item description.")
    parser.add_argument("--vendor", default="", help="Optional vendor name.")
    parser.add_argument("--amount", type=float, default=0.0, help="Optional spend amount.")
    args = parser.parse_args()

    prediction = predict_single(text=args.text, vendor=args.vendor, amount=args.amount)
    top = prediction["predictions"][0]
    output = {
        "description": prediction["description"],
        "vendor_name": prediction["vendor_name"],
        "amount": prediction["amount"],
        "predicted_naics_2022": f"{top['naics_2022_code']} — {top['naics_2022_title']}",
        "mapped_naics_2017": (
            f"{top['naics_2017_code']} — {top['naics_2017_title']}"
            if top["naics_2017_code"]
            else None
        ),
        "confidence": top["confidence"],
        "factor_kg_co2e_per_2022_usd": top["factor_kg_co2e_per_2022_usd"],
        "factor_unit": top["factor_unit"],
        "requires_review": prediction["requires_review"],
        "top_3": prediction["predictions"],
    }
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
