"""Multi-page Flask UI for the ESG Carbon Copilot."""

from __future__ import annotations

import json
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import Flask, flash, redirect, render_template, request, session, url_for

from classifier import apply_manual_override, classify_all_items
from config import APP_TITLE, FACTOR_VERSION, get_api_key
from emissions import compute_invoice_emissions
from extractor import extract_invoice
from taxonomy import get_naics_2022_options
from training.review_store import append_reviewed_corrections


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
app.secret_key = "carbon-copilot-local-classifier"


def _state_id() -> str:
    if "flow_id" not in session:
        session["flow_id"] = secrets.token_urlsafe(16)
    return session["flow_id"]


def _state_path() -> Path:
    return STATE_DIR / f"{_state_id()}.json"


def _load_state() -> dict[str, Any]:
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


def _save_state(state: dict[str, Any]) -> None:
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
            "No API key loaded. Extraction still uses the configured LLM parser. "
            "Add `.env` with `LLM_API_KEY`, `SILICONFLOW_API_KEY`, `DEEPSEEK_API_KEY`, or `OPENAI_API_KEY`.",
            "error",
        )
        return None
    return api_key


def _naics_options() -> list[dict[str, str]]:
    try:
        return get_naics_2022_options()
    except FileNotFoundError:
        return []


def _safe_invoice_number(extraction: dict[str, Any]) -> str:
    value = str(extraction.get("invoice_number") or "").strip()
    if value:
        return value
    return f"UNKNOWN-{datetime.now().strftime('%Y%m%d%H%M%S')}"


def _apply_overrides(classifications: list[dict[str, Any]], form_data) -> list[dict[str, Any]]:
    return [
        apply_manual_override(
            classification,
            form_data.get(f"override_{index}", classification.get("predicted_naics_2022_code", "")),
        )
        for index, classification in enumerate(classifications)
    ]


def _build_audit_note(summary: dict[str, Any], classifications: list[dict[str, Any]]) -> str:
    corrected = sum(1 for row in classifications if row.get("confirmed_naics_2022"))
    flagged = sum(1 for row in classifications if row.get("requires_review"))
    return (
        f"Invoice {summary['invoice_number']} from {summary['vendor']} on {summary['invoice_date']} "
        f"contains {len(summary['line_results'])} classified line items. The classifier predicted 2022 NAICS "
        f"codes first, then mapped them to 2017 NAICS for EPA factor lookup. {corrected} line items were "
        f"manually corrected by the reviewer and {flagged} remained flagged for review at calculation time. "
        f"Emissions were computed deterministically with the EPA purchaser-price factor set "
        f"({summary['factor_version']}) using CO2e = spend × factor."
    )


def _results_view_model(summary: dict[str, Any] | None, classifications: list[dict[str, Any]] | None) -> dict[str, Any]:
    if not summary:
        return {"metric_items": [], "category_chart": [], "top_items_chart": []}

    line_results = summary.get("line_results", [])
    total_co2e = float(summary.get("total_co2e_kg", 0) or 0.0)
    total_spend = float(summary.get("total_spend_usd", 0) or 0.0)
    intensity = total_co2e / total_spend if total_spend else 0.0
    flagged = sum(1 for row in (classifications or []) if row.get("requires_review"))

    metric_items = [
        {"label": "Total CO2e", "value": f"{total_co2e:,.2f} kg"},
        {"label": "Total Spend", "value": f"${total_spend:,.2f}"},
        {"label": "Line Items", "value": str(len(line_results))},
        {"label": "Avg Intensity", "value": f"{intensity:.4f} kg/$"},
        {"label": "Needs Review", "value": str(flagged)},
        {"label": "Factor Set", "value": summary.get("factor_version", FACTOR_VERSION)},
    ]

    by_category: dict[str, float] = {}
    for row in line_results:
        category = row.get("category_group") or "Unknown"
        by_category[category] = by_category.get(category, 0.0) + float(row.get("emissions_kg_co2e") or 0.0)

    max_category = max(by_category.values(), default=1.0)
    category_chart = [
        {
            "label": label,
            "value": value,
            "percent": (value / total_co2e * 100.0) if total_co2e else 0.0,
            "width": 12 + (value / max_category * 88 if max_category else 0.0),
        }
        for label, value in sorted(by_category.items(), key=lambda item: item[1], reverse=True)
    ]

    top_rows = sorted(
        line_results,
        key=lambda row: float(row.get("emissions_kg_co2e") or 0.0),
        reverse=True,
    )[:6]
    max_item = max((float(row.get("emissions_kg_co2e") or 0.0) for row in top_rows), default=1.0)
    top_items_chart = [
        {
            "label": row.get("description", "Unknown item"),
            "value": float(row.get("emissions_kg_co2e") or 0.0),
            "width": 12 + (
                float(row.get("emissions_kg_co2e") or 0.0) / max_item * 88 if max_item else 0.0
            ),
            "category": row.get("predicted_naics_2022_title", "Unknown"),
        }
        for row in top_rows
    ]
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
    base_context = {
        "page_title": APP_TITLE,
        "has_api_key": bool(get_api_key()),
        "file_name": state.get("file_name", ""),
        "extraction": extraction,
        "classifications": classifications,
        "summary": summary,
        "audit_note": state.get("audit_note", ""),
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
        _save_state(
            {
                "extraction": extraction,
                "classifications": None,
                "summary": None,
                "audit_note": "",
                "file_name": uploaded.filename,
            }
        )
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

    try:
        classifications = classify_all_items(
            extraction.get("line_items", []),
            vendor_name=extraction.get("vendor_name", ""),
        )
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

    try:
        classifications = _apply_overrides(classifications, request.form)
        summary = compute_invoice_emissions(
            vendor=extraction.get("vendor_name", "Unknown Vendor"),
            invoice_date=extraction.get("invoice_date", "Unknown Date"),
            invoice_number=_safe_invoice_number(extraction),
            classifications=classifications,
        )
        correction_count = append_reviewed_corrections(
            classifications,
            vendor_name=extraction.get("vendor_name", ""),
            reviewer_source="web_app",
        )
        if correction_count:
            flash(f"Saved {correction_count} reviewed corrections for future retraining.", "info")
        state["classifications"] = classifications
        state["summary"] = summary
        state["audit_note"] = _build_audit_note(summary, classifications)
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
