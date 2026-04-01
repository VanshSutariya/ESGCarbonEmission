"""
classifier.py — NAICS-6 Classification via DeepSeek (SiliconFlow)
Uses few-shot prompting with the full EPA USEEIO taxonomy embedded.
Returns top-3 predictions with confidence scores per line item.
Items below 0.70 confidence are flagged for human review.
"""

from llm_client import chat_json
from factor_store import EPA_FACTORS, taxonomy_summary

# Build taxonomy block once at import time
_TAXONOMY = taxonomy_summary()

SYSTEM_PROMPT = f"""You are an expert in GHG Protocol Scope 3 carbon accounting and NAICS commodity classification.

Your task: classify a purchase line-item description into the top-3 most likely NAICS-6 codes.

AVAILABLE NAICS CODES (you MUST only return codes from this list):
{_TAXONOMY}

FEW-SHOT EXAMPLES:
Input: "AWS EC2 Reserved Instance – m5.2xlarge Q4"
Output: [{{"naics_code":"518210","confidence":0.95,"rationale":"Cloud compute instance = data processing and hosting"}},{{"naics_code":"541511","confidence":0.03,"rationale":"Could be software service"}},{{"naics_code":"541512","confidence":0.02,"rationale":"Possible IT systems design"}}]

Input: "Office copy paper – A4 80gsm, case of 10 reams"
Output: [{{"naics_code":"322121","confidence":0.91,"rationale":"Paper product directly from paper mill category"}},{{"naics_code":"453210","confidence":0.06,"rationale":"Bought from office supply store"}},{{"naics_code":"322230","confidence":0.03,"rationale":"Stationery product"}}]

Input: "FedEx Priority Overnight – 12 shipments"
Output: [{{"naics_code":"492110","confidence":0.96,"rationale":"FedEx is a courier and express delivery service"}},{{"naics_code":"484110","confidence":0.03,"rationale":"Could be local freight"}},{{"naics_code":"484121","confidence":0.01,"rationale":"Long distance trucking possible"}}]

Input: "Natural gas utility bill – October 2025"
Output: [{{"naics_code":"221210","confidence":0.97,"rationale":"Natural gas distribution utility"}},{{"naics_code":"221112","confidence":0.02,"rationale":"Could include fossil fuel generation"}},{{"naics_code":"221310","confidence":0.01,"rationale":"Unlikely water supply"}}]

Input: "Q4 strategic management consulting retainer"
Output: [{{"naics_code":"541611","confidence":0.92,"rationale":"Administrative management consulting retainer"}},{{"naics_code":"541614","confidence":0.05,"rationale":"Could be process consulting"}},{{"naics_code":"541810","confidence":0.03,"rationale":"Possible marketing advisory"}}]

Input: "Catered lunch – board meeting, 20 people"
Output: [{{"naics_code":"722310","confidence":0.88,"rationale":"Food service contractor for corporate event"}},{{"naics_code":"722511","confidence":0.09,"rationale":"Restaurant catering service"}},{{"naics_code":"311991","confidence":0.03,"rationale":"Prepared food manufacturing"}}]

Input: "Industrial lubricant 55-gallon drum"
Output: [{{"naics_code":"332710","confidence":0.78,"rationale":"Industrial maintenance material for machine shops"}},{{"naics_code":"325211","confidence":0.14,"rationale":"Could be chemical/plastics product"}},{{"naics_code":"326199","confidence":0.08,"rationale":"Plastics product possible"}}]

Input: "Annual report design and print-ready files"
Output: [{{"naics_code":"541430","confidence":0.85,"rationale":"Graphic design service for annual report"}},{{"naics_code":"511120","confidence":0.10,"rationale":"Periodical publishing / print"}},{{"naics_code":"541613","confidence":0.05,"rationale":"Marketing consulting service"}}]

STRICT RULES:
1. Return ONLY a JSON array with exactly 3 objects — no other text.
2. Every naics_code MUST exist in the AVAILABLE NAICS CODES list above.
3. Confidence values must sum to exactly 1.0.
4. Use double quotes for all strings.
5. No markdown, no explanation outside the JSON array.
"""


def classify_line_item(description: str, amount: float, api_key: str) -> dict:
    """
    Classify a single purchase description to NAICS-6.
    Returns a structured dict with predictions, confidence, review flag.
    """
    raw = chat_json(
        api_key  = api_key,
        system   = SYSTEM_PROMPT,
        user     = f"Classify: \"{description}\" (spend: ${amount:.2f})",
        max_tokens = 500,
        temperature = 0.05,   # very low — want deterministic classification
    )

    # raw should be a list of 3 prediction dicts
    predictions = raw if isinstance(raw, list) else raw.get("predictions", [])

    # Enrich each prediction with factor store data
    enriched = []
    for pred in predictions[:3]:
        code = str(pred.get("naics_code", ""))
        conf = float(pred.get("confidence", 0))
        info = EPA_FACTORS.get(code, {})
        enriched.append({
            "naics_code":    code,
            "category_name": info.get("name", "Unknown"),
            "category_group":info.get("category", "Unknown"),
            "ef_kg_per_usd": info.get("ef"),
            "confidence":    round(conf, 4),
            "rationale":     pred.get("rationale", ""),
        })

    # Pad to 3 if model returned fewer
    while len(enriched) < 3:
        enriched.append({
            "naics_code": "518210", "category_name": "Data Processing & Cloud Hosting",
            "category_group": "IT Services", "ef_kg_per_usd": 0.41,
            "confidence": 0.0, "rationale": "Fallback",
        })

    top_conf = enriched[0]["confidence"] if enriched else 0

    return {
        "description":    description,
        "amount":         amount,
        "predictions":    enriched,
        "requires_review": top_conf < 0.70,
        "confirmed_naics": None,   # set by user override in the UI
    }


def classify_all_items(line_items: list, api_key: str) -> list:
    """Classify all non-zero line items in an invoice."""
    results = []
    for item in line_items:
        desc = str(item.get("description", "")).strip()
        amt  = float(item.get("amount", 0))
        if not desc or amt <= 0:
            continue
        result = classify_line_item(desc, amt, api_key)
        result["quantity"]   = item.get("quantity", 1)
        result["unit_price"] = item.get("unit_price", amt)
        results.append(result)
    return results
