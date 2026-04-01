"""
factor_store.py — EPA USEEIO v1.3 emission factors
Source: US EPA Supply Chain GHG Emission Factors v1.3 (data.gov)
Units : kg CO2e per 2022 USD (purchaser prices, inclusive of margins)
"""

from config import FACTOR_VERSION

# 45 NAICS-6 codes with emission factors
EPA_FACTORS = {
    # ── IT & Cloud ────────────────────────────────────────────────────────────
    "518210": {
        "name": "Data Processing & Cloud Hosting",
        "ef": 0.41, "category": "IT Services",
    },
    "541511": {
        "name": "Custom Computer Programming",
        "ef": 0.17, "category": "IT Services",
    },
    "541512": {
        "name": "Computer Systems Design",
        "ef": 0.18, "category": "IT Services",
    },
    "541519": {
        "name": "Other Computer Related Services",
        "ef": 0.19, "category": "IT Services",
    },
    "334111": {
        "name": "Electronic Computer Manufacturing",
        "ef": 0.89, "category": "IT Hardware",
    },
    "334220": {
        "name": "Communication Equipment Manufacturing",
        "ef": 0.76, "category": "IT Hardware",
    },
    "423430": {
        "name": "Computer & Peripheral Equipment Wholesale",
        "ef": 0.52, "category": "IT Hardware",
    },

    # ── Professional Services ─────────────────────────────────────────────────
    "541611": {
        "name": "Administrative Management Consulting",
        "ef": 0.19, "category": "Professional Services",
    },
    "541614": {
        "name": "Process & Logistics Consulting",
        "ef": 0.18, "category": "Professional Services",
    },
    "541810": {
        "name": "Advertising Agencies",
        "ef": 0.21, "category": "Professional Services",
    },
    "541110": {
        "name": "Offices of Lawyers",
        "ef": 0.16, "category": "Professional Services",
    },
    "541213": {
        "name": "Tax & Accounting Services",
        "ef": 0.15, "category": "Professional Services",
    },
    "541330": {
        "name": "Engineering Services",
        "ef": 0.22, "category": "Professional Services",
    },
    "541380": {
        "name": "Testing Laboratories & Services",
        "ef": 0.35, "category": "Professional Services",
    },
    "541430": {
        "name": "Graphic Design Services",
        "ef": 0.21, "category": "Marketing & Media",
    },
    "541613": {
        "name": "Marketing Consulting Services",
        "ef": 0.18, "category": "Marketing & Media",
    },

    # ── Office Supplies ───────────────────────────────────────────────────────
    "322121": {
        "name": "Paper Mills",
        "ef": 1.85, "category": "Office Supplies",
    },
    "322230": {
        "name": "Stationery & Related Products",
        "ef": 1.42, "category": "Office Supplies",
    },
    "423420": {
        "name": "Office Equipment Wholesale",
        "ef": 0.52, "category": "Office Supplies",
    },
    "453210": {
        "name": "Office Supplies Stores",
        "ef": 0.48, "category": "Office Supplies",
    },

    # ── Logistics & Transport ─────────────────────────────────────────────────
    "484110": {
        "name": "General Freight Trucking, Local",
        "ef": 1.12, "category": "Logistics",
    },
    "484121": {
        "name": "General Freight Trucking, Long-Distance",
        "ef": 0.98, "category": "Logistics",
    },
    "492110": {
        "name": "Couriers & Express Delivery",
        "ef": 0.87, "category": "Logistics",
    },
    "493110": {
        "name": "General Warehousing & Storage",
        "ef": 0.65, "category": "Logistics",
    },
    "481111": {
        "name": "Scheduled Air Transportation",
        "ef": 1.54, "category": "Logistics",
    },

    # ── Utilities & Energy ────────────────────────────────────────────────────
    "221112": {
        "name": "Fossil Fuel Electric Power Generation",
        "ef": 4.85, "category": "Utilities",
    },
    "221111": {
        "name": "Hydroelectric & Renewable Power",
        "ef": 0.02, "category": "Utilities",
    },
    "221210": {
        "name": "Natural Gas Distribution",
        "ef": 2.15, "category": "Utilities",
    },
    "221310": {
        "name": "Water Supply & Irrigation",
        "ef": 0.89, "category": "Utilities",
    },
    "562111": {
        "name": "Solid Waste Collection",
        "ef": 0.73, "category": "Utilities",
    },

    # ── Facilities & Real Estate ──────────────────────────────────────────────
    "531120": {
        "name": "Lessors of Nonresidential Buildings",
        "ef": 0.28, "category": "Facilities",
    },
    "561720": {
        "name": "Janitorial Services",
        "ef": 0.42, "category": "Facilities",
    },
    "561730": {
        "name": "Landscaping Services",
        "ef": 0.67, "category": "Facilities",
    },
    "238220": {
        "name": "Plumbing, Heating & AC Contractors",
        "ef": 0.58, "category": "Facilities",
    },
    "236220": {
        "name": "Commercial Building Construction",
        "ef": 0.95, "category": "Facilities",
    },

    # ── Manufacturing & Materials ─────────────────────────────────────────────
    "331110": {
        "name": "Iron & Steel Mills",
        "ef": 2.45, "category": "Manufacturing",
    },
    "325211": {
        "name": "Plastics Material & Resin Manufacturing",
        "ef": 2.12, "category": "Manufacturing",
    },
    "326199": {
        "name": "All Other Plastics Product Manufacturing",
        "ef": 1.87, "category": "Manufacturing",
    },
    "332710": {
        "name": "Machine Shops & Industrial Parts",
        "ef": 1.23, "category": "Manufacturing",
    },

    # ── Food & Hospitality ────────────────────────────────────────────────────
    "311991": {
        "name": "Perishable Prepared Food Manufacturing",
        "ef": 1.23, "category": "Food & Hospitality",
    },
    "722310": {
        "name": "Food Service Contractors",
        "ef": 0.89, "category": "Food & Hospitality",
    },
    "722511": {
        "name": "Full-Service Restaurants",
        "ef": 0.95, "category": "Food & Hospitality",
    },

    # ── Media & Publishing ────────────────────────────────────────────────────
    "511120": {
        "name": "Periodical Publishers",
        "ef": 0.45, "category": "Marketing & Media",
    },
    "519130": {
        "name": "Internet Publishing & Broadcasting",
        "ef": 0.31, "category": "Marketing & Media",
    },
    "512110": {
        "name": "Motion Picture & Video Production",
        "ef": 0.38, "category": "Marketing & Media",
    },

    # ── Travel & Events ───────────────────────────────────────────────────────
    "721110": {
        "name": "Hotels & Motels",
        "ef": 0.68, "category": "Travel & Events",
    },
    "561510": {
        "name": "Travel Agencies",
        "ef": 0.22, "category": "Travel & Events",
    },
    "561920": {
        "name": "Convention & Trade Show Organizers",
        "ef": 0.55, "category": "Travel & Events",
    },
}


def get_factor(naics_code: str) -> dict | None:
    """Look up a single NAICS emission factor in the in-memory factor table."""
    info = EPA_FACTORS.get(str(naics_code))
    if not info:
        return None
    return {
        "naics_code": naics_code,
        "name": info["name"],
        "ef_kg_per_usd": info["ef"],
        "category": info["category"],
        "dataset_version": FACTOR_VERSION,
    }


def taxonomy_summary() -> str:
    """Return a compact taxonomy string for use in LLM prompts."""
    lines = []
    for code, info in EPA_FACTORS.items():
        lines.append(f"{code}: {info['name']} [{info['category']}]")
    return "\n".join(lines)
