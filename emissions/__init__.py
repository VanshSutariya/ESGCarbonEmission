"""Official EPA factor loader and deterministic spend-based emissions calculator."""

from .emissions_calculator import compute_invoice_emissions, compute_line_item_emissions
from .factor_loader import FACTOR_WITH_MARGINS_FIELD, get_factor, load_epa_factors

__all__ = [
    "FACTOR_WITH_MARGINS_FIELD",
    "compute_invoice_emissions",
    "compute_line_item_emissions",
    "get_factor",
    "load_epa_factors",
]
