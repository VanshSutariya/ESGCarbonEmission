"""Deterministic spend-based emissions calculations."""

from __future__ import annotations

from typing import Any

from config import FACTOR_VERSION
from emissions.factor_loader import get_factor


def compute_line_item_emissions(
    *,
    description: str,
    amount_usd: float,
    quantity: float,
    predicted_naics_2022_code: str,
    predicted_naics_2022_title: str,
    mapped_naics_2017_code: str | None,
    mapped_naics_2017_title: str | None,
    category_group: str,
    confidence: float,
    review_required: bool,
) -> dict[str, Any]:
    """Compute emissions for one classified line item."""
    factor = get_factor(mapped_naics_2017_code or "")
    if not factor:
        return {
            "description": description,
            "amount_usd": round(amount_usd, 2),
            "quantity": quantity,
            "predicted_naics_2022_code": predicted_naics_2022_code,
            "predicted_naics_2022_title": predicted_naics_2022_title,
            "mapped_naics_2017_code": mapped_naics_2017_code,
            "mapped_naics_2017_title": mapped_naics_2017_title,
            "category_group": category_group,
            "confidence": round(confidence, 4),
            "requires_review": True,
            "factor_kg_co2e_per_2022_usd": None,
            "factor_unit": None,
            "emissions_kg_co2e": None,
            "formula": None,
            "error": f"No EPA factor found for 2017 NAICS {mapped_naics_2017_code or 'N/A'}",
            "factor_version": FACTOR_VERSION,
        }

    factor_value = factor["factor_with_margins"]
    emissions_kg = round(amount_usd * factor_value, 4)
    return {
        "description": description,
        "amount_usd": round(amount_usd, 2),
        "quantity": quantity,
        "predicted_naics_2022_code": predicted_naics_2022_code,
        "predicted_naics_2022_title": predicted_naics_2022_title,
        "mapped_naics_2017_code": mapped_naics_2017_code,
        "mapped_naics_2017_title": mapped_naics_2017_title or factor["naics_2017_title"],
        "category_group": category_group,
        "confidence": round(confidence, 4),
        "requires_review": review_required,
        "factor_kg_co2e_per_2022_usd": factor_value,
        "factor_unit": factor["unit"],
        "emissions_kg_co2e": emissions_kg,
        "formula": f"${amount_usd:,.2f} × {factor_value} = {emissions_kg:,.4f} kg CO2e",
        "factor_version": FACTOR_VERSION,
    }


def compute_invoice_emissions(
    *,
    vendor: str,
    invoice_date: str,
    invoice_number: str,
    classifications: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute invoice-level emissions from classified line items."""
    total_spend = 0.0
    total_emissions = 0.0
    line_results: list[dict[str, Any]] = []

    for cls in classifications:
        amount = float(cls.get("amount") or 0.0)
        total_spend += amount
        result = compute_line_item_emissions(
            description=cls.get("description", ""),
            amount_usd=amount,
            quantity=float(cls.get("quantity") or 1.0),
            predicted_naics_2022_code=cls.get("final_naics_2022_code", ""),
            predicted_naics_2022_title=cls.get("final_naics_2022_title", ""),
            mapped_naics_2017_code=cls.get("final_naics_2017_code"),
            mapped_naics_2017_title=cls.get("final_naics_2017_title"),
            category_group=cls.get("category_group", "Unknown"),
            confidence=float(cls.get("final_confidence") or 0.0),
            review_required=bool(cls.get("requires_review")),
        )
        if result.get("emissions_kg_co2e") is not None:
            total_emissions += float(result["emissions_kg_co2e"])
        line_results.append(result)

    return {
        "vendor": vendor,
        "invoice_date": invoice_date,
        "invoice_number": invoice_number,
        "line_results": line_results,
        "total_spend_usd": round(total_spend, 2),
        "total_co2e_kg": round(total_emissions, 4),
        "factor_version": FACTOR_VERSION,
    }
