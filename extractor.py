"""
extractor.py — Invoice PDF Extraction
Step 1: pdfplumber extracts raw text from the PDF.
Step 2: the configured OpenAI-compatible LLM parses raw text into structured JSON.
Returns a validated invoice dict — works on any clean digital PDF.
"""

import pdfplumber
from io import BytesIO
from llm_client import chat_json

SYSTEM_PROMPT = """You are an expert invoice parser. 
Extract ALL data from the invoice text and return it as valid JSON only.
No explanation. No markdown. Just raw JSON.

Return this exact structure:
{
  "vendor_name": "company name that issued the invoice",
  "invoice_number": "invoice reference number or null",
  "invoice_date": "date in YYYY-MM-DD format or original format if unclear",
  "currency": "3-letter ISO code, default USD",
  "line_items": [
    {
      "description": "full item or service description",
      "quantity": 1.0,
      "unit_price": 0.0,
      "amount": 0.0
    }
  ],
  "subtotal": 0.0,
  "tax": 0.0,
  "total": 0.0
}

Rules:
- Include every line item found, even if quantity or unit_price is missing (estimate from amount)
- Do not skip any line item
- All amounts must be numbers (float), not strings
- If a field is truly missing, use null
"""


def extract_text(pdf_bytes: bytes) -> str:
    """Extract raw text from a PDF using pdfplumber."""
    pages = []
    with pdfplumber.open(BytesIO(pdf_bytes)) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text()
            if text:
                pages.append(f"[Page {i}]\n{text}")
    full = "\n\n".join(pages)
    if not full.strip():
        raise ValueError(
            "No text found in this PDF. "
            "Make sure it is a digital PDF, not a scanned image."
        )
    return full


def extract_invoice(pdf_bytes: bytes, api_key: str) -> dict:
    """
    Full pipeline: PDF bytes → structured invoice dict.
    Uses pdfplumber for text extraction + the configured LLM for structured parsing.
    """
    # Step 1 — extract raw text
    raw_text = extract_text(pdf_bytes)

    # Step 2 — parse with the configured OpenAI-compatible provider
    result = chat_json(
        api_key  = api_key,
        system   = SYSTEM_PROMPT,
        user     = f"Parse this invoice:\n\n{raw_text}",
        max_tokens = 2000,
    )

    # Step 3 — normalise line items
    for item in result.get("line_items", []):
        item.setdefault("quantity",   1.0)
        item.setdefault("unit_price", item.get("amount", 0.0))
        item.setdefault("amount",     0.0)
        # Ensure all numeric fields are floats
        for key in ("quantity", "unit_price", "amount"):
            try:
                item[key] = float(item[key] or 0)
            except (TypeError, ValueError):
                item[key] = 0.0

    result["raw_text_preview"] = raw_text[:600]
    return result
