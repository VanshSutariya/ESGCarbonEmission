"""
web_app.py — Multi-page Flask UI for the ESG Carbon Copilot
Separates upload, extraction review, classification review, and results.
"""

import json
import os
import secrets
from datetime import datetime
from pathlib import Path

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from classifier import classify_all_items
from config import APP_TITLE, FACTOR_VERSION, get_api_key
from emissions import (
    compute_invoice_emissions,
    generate_audit_note,
)
from extractor import extract_invoice
from factor_store import EPA_FACTORS


BASE_DIR = Path(__file__).resolve().parent
STATE_DIR = BASE_DIR / "data" / "web_state"
STATE_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_STATE = {
    "extraction": None,
    "classifications": None,
    "summary": None,
    "audit_note": "",
    "file_name": "",
}


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 15 * 1024 * 1024
app.secret_key = os.getenv("FLASK_SECRET_KEY", "carbon-copilot-dev-secret")


def _state_id() -> str:
    if "flow_id" not in session:
        session["flow_id"] = secrets.token_urlsafe(16)
    return session["flow_id"]


def _state_path() -> Path:
    return STATE_DIR / f"{_state_id()}.json"


def _load_state() -> dict:
    path = _state_path()
    if not path.exists():
        return DEFAULT_STATE.copy()

    try:
        raw = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return DEFAULT_STATE.copy()

    state = DEFAULT_STATE.copy()
    state.update(raw)
    return state


def _save_state(state: dict) -> None:
    merged = DEFAULT_STATE.copy()
    merged.update(state)
    _state_path().write_text(json.dumps(merged))


def _reset_state() -> None:
    path = _state_path()
    if path.exists():
        path.unlink()


def _require_api_key() -> str | None:
    api_key = get_api_key()
    if not api_key:
        flash(
            "No API key loaded. Add `.env` with `LLM_API_KEY`, "
            "`SILICONFLOW_API_KEY`, or `DEEPSEEK_API_KEY`.",
            "error",
        )
        return None
    return api_key


def _naics_options() -> list[dict]:
    return [
        {
            "code": code,
            "label": f"{code} — {info['name']}",
            "ef": info["ef"],
        }
        for code, info in EPA_FACTORS.items()
    ]


def _safe_invoice_number(extraction: dict) -> str:
    value = (extraction.get("invoice_number") or "").strip()
    if value:
        return value
    return f"UNKNOWN-{datetime.now().strftime('%Y%m%d%H%M%S')}"


def _apply_overrides(classifications: list[dict], form_data) -> list[dict]:
    for idx, cls in enumerate(classifications):
        predictions = cls.get("predictions", [])
        if not predictions:
            cls["confirmed_naics"] = None
            continue

        top_code = predictions[0]["naics_code"]
        selected = form_data.get(f"override_{idx}", top_code)
        cls["confirmed_naics"] = selected if selected != top_code else None
    return classifications


def _results_view_model(summary: dict | None, classifications: list | None) -> dict:
    if not summary:
        return {
            "metric_items": [],
            "category_chart": [],
            "top_items_chart": [],
        }

    line_results = summary.get("line_results", [])
    total_co2e = float(summary.get("total_co2e_kg", 0) or 0)
    total_spend = float(summary.get("total_spend_usd", 0) or 0)
    line_count = len(line_results)
    flagged = sum(1 for cls in (classifications or []) if cls.get("requires_review"))
    intensity = total_co2e / total_spend if total_spend else 0

    metric_items = [
        {"label": "Total CO2e", "value": f"{total_co2e:,.2f} kg"},
        {"label": "Total Spend", "value": f"${total_spend:,.2f}"},
        {"label": "Line Items", "value": str(line_count)},
        {"label": "Avg Intensity", "value": f"{intensity:.4f} kg/$"},
        {"label": "Needs Review", "value": str(flagged)},
        {"label": "Factor Set", "value": summary.get("factor_version", FACTOR_VERSION)},
    ]

    by_category = {}
    for row in line_results:
        key = row.get("category_group") or "Other"
        by_category[key] = by_category.get(key, 0.0) + float(row.get("co2e_kg") or 0)

    max_category = max(by_category.values(), default=1.0)
    category_chart = []
    for label, value in sorted(by_category.items(), key=lambda item: item[1], reverse=True):
        category_chart.append({
            "label": label,
            "value": value,
            "percent": (value / total_co2e * 100) if total_co2e else 0,
            "width": 12 + (value / max_category * 88 if max_category else 0),
        })

    top_rows = sorted(
        line_results,
        key=lambda row: float(row.get("co2e_kg") or 0),
        reverse=True,
    )[:6]
    max_item = max((float(row.get("co2e_kg") or 0) for row in top_rows), default=1.0)
    top_items_chart = []
    for row in top_rows:
        value = float(row.get("co2e_kg") or 0)
        top_items_chart.append({
            "label": row.get("description", "Unknown item"),
            "value": value,
            "width": 12 + (value / max_item * 88 if max_item else 0),
            "category": row.get("category_name", "Unknown"),
        })

    return {
        "metric_items": metric_items,
        "category_chart": category_chart,
        "top_items_chart": top_items_chart,
    }


def _render(template: str, **context):
    state = _load_state()
    extraction = state.get("extraction")
    classifications = state.get("classifications")
    summary = state.get("summary")
    audit_note = state.get("audit_note", "")

    base_context = {
        "page_title": APP_TITLE,
        "has_api_key": bool(get_api_key()),
        "file_name": state.get("file_name", ""),
        "extraction": extraction,
        "classifications": classifications,
        "summary": summary,
        "audit_note": audit_note,
        "naics_options": _naics_options(),
        "has_extraction": bool(extraction),
        "has_classifications": bool(classifications),
        "has_results": bool(summary),
        "results_vm": _results_view_model(summary, classifications),
    }
    base_context.update(context)
    return render_template(template, **base_context)


@app.get("/")
def index():
    return redirect(url_for("upload_page"))


@app.get("/upload")
def upload_page():
    return _render("upload.html", current_step="upload")


@app.post("/upload")
def upload_submit():
    api_key = _require_api_key()
    if not api_key:
        return redirect(url_for("upload_page"))

    uploaded = request.files.get("invoice_pdf")
    if not uploaded or not uploaded.filename:
        flash("Choose a PDF invoice before submitting.", "error")
        return redirect(url_for("upload_page"))

    try:
        extraction = extract_invoice(uploaded.read(), api_key)
        _save_state({
            "extraction": extraction,
            "classifications": None,
            "summary": None,
            "audit_note": "",
            "file_name": uploaded.filename,
        })
        return redirect(url_for("extract_page"))
    except Exception as exc:
        flash(f"Extraction failed: {exc}", "error")
        return redirect(url_for("upload_page"))


@app.get("/extract")
def extract_page():
    state = _load_state()
    if not state.get("extraction"):
        flash("Upload an invoice first.", "error")
        return redirect(url_for("upload_page"))
    return _render("extract.html", current_step="extract")


@app.post("/classify")
def classify_submit():
    state = _load_state()
    extraction = state.get("extraction")
    if not extraction:
        flash("Upload and extract an invoice first.", "error")
        return redirect(url_for("upload_page"))

    api_key = _require_api_key()
    if not api_key:
        return redirect(url_for("extract_page"))

    try:
        classifications = classify_all_items(extraction.get("line_items", []), api_key)
        state["classifications"] = classifications
        state["summary"] = None
        state["audit_note"] = ""
        _save_state(state)
        return redirect(url_for("classify_page"))
    except Exception as exc:
        flash(f"Classification failed: {exc}", "error")
        return redirect(url_for("extract_page"))


@app.get("/classify")
def classify_page():
    state = _load_state()
    if not state.get("extraction"):
        flash("Upload and extract an invoice first.", "error")
        return redirect(url_for("upload_page"))
    return _render("classify.html", current_step="classify")


@app.post("/results")
def results_submit():
    state = _load_state()
    extraction = state.get("extraction")
    classifications = state.get("classifications")
    if not extraction:
        flash("Upload and extract an invoice first.", "error")
        return redirect(url_for("upload_page"))
    if not classifications:
        flash("Run classification before calculating emissions.", "error")
        return redirect(url_for("classify_page"))

    api_key = _require_api_key()
    if not api_key:
        return redirect(url_for("classify_page"))

    try:
        classifications = _apply_overrides(classifications, request.form)
        summary = compute_invoice_emissions(
            vendor=extraction.get("vendor_name", "Unknown Vendor"),
            invoice_date=extraction.get("invoice_date", "Unknown Date"),
            invoice_number=_safe_invoice_number(extraction),
            classifications=classifications,
        )
        audit_note = generate_audit_note(
            vendor=summary["vendor"],
            invoice_date=summary["invoice_date"],
            invoice_number=summary["invoice_number"],
            classifications=classifications,
            emission_summary=summary,
            api_key=api_key,
        )
        state["classifications"] = classifications
        state["summary"] = summary
        state["audit_note"] = audit_note
        _save_state(state)
        return redirect(url_for("results_page"))
    except Exception as exc:
        state["classifications"] = classifications
        _save_state(state)
        flash(f"Calculation failed: {exc}", "error")
        return redirect(url_for("classify_page"))


@app.get("/results")
def results_page():
    state = _load_state()
    if not state.get("summary"):
        if state.get("classifications"):
            flash("Calculate emissions to view the results dashboard.", "error")
            return redirect(url_for("classify_page"))
        flash("Complete the earlier steps before opening results.", "error")
        return redirect(url_for("upload_page"))
    return _render("results.html", current_step="results")


@app.post("/reset")
def reset_flow():
    _reset_state()
    session.pop("flow_id", None)
    flash("Started a new workflow.", "info")
    return redirect(url_for("upload_page"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
