"""Evaluate the trained model on the held-out test split."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    EVALUATION_CSV_PATH,
    EVALUATION_JSON_PATH,
    REVIEW_THRESHOLD,
    TEST_CSV_PATH,
)
from inference.model_store import load_model_bundle
from inference.preprocess import build_inference_row


def evaluate_model() -> dict[str, object]:
    """Run the held-out evaluation and persist metrics."""
    if not TEST_CSV_PATH.exists():
        raise FileNotFoundError("Missing test data. Run python training/prepare_training_data.py first.")

    test = pd.read_csv(TEST_CSV_PATH, dtype=str).fillna("")
    if test.empty:
        raise ValueError("Test set is empty; evaluation requires held-out rows.")

    if "description_preprocessed" not in test or "vendor_name_normalized" not in test:
        rows = []
        for row in test.to_dict(orient="records"):
            row.update(build_inference_row(row.get("description", ""), row.get("vendor_name", "")))
            rows.append(row)
        test = pd.DataFrame(rows)

    bundle = load_model_bundle()
    X_test = test[["description_preprocessed", "vendor_name_normalized"]].copy()
    y_true_codes = test["naics_2022_code"].tolist()
    y_true = bundle.label_encoder.transform(y_true_codes)
    probabilities = bundle.model.predict_proba(X_test)
    y_pred = bundle.model.predict(X_test)
    y_pred_codes = bundle.label_encoder.inverse_transform(y_pred)

    top3_indices = np.argsort(probabilities, axis=1)[:, ::-1][:, :3]
    model_classes = np.asarray(getattr(bundle.model, "classes_", np.arange(probabilities.shape[1])), dtype=int)
    top3_labels = model_classes[top3_indices]
    top3_codes = bundle.label_encoder.inverse_transform(top3_labels.reshape(-1)).reshape(top3_labels.shape)
    top3_hits = [
        actual in candidates.tolist()
        for actual, candidates in zip(y_true_codes, top3_codes)
    ]

    max_prob = probabilities.max(axis=1)
    coverage = float((max_prob >= REVIEW_THRESHOLD).mean())
    review_rate = float((max_prob < REVIEW_THRESHOLD).mean())

    report = classification_report(
        y_true,
        y_pred,
        target_names=bundle.label_encoder.classes_.tolist(),
        output_dict=True,
        zero_division=0,
    )
    report_frame = pd.DataFrame(report).transpose()
    report_frame.to_csv(EVALUATION_CSV_PATH, index=True)

    metrics = {
        "top1_accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "top3_accuracy": round(float(np.mean(top3_hits)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro")), 4),
        "coverage_at_review_threshold": round(coverage, 4),
        "abstain_review_rate": round(review_rate, 4),
        "per_class": report,
        "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
        "labels": bundle.label_encoder.classes_.tolist(),
    }
    EVALUATION_JSON_PATH.write_text(json.dumps(metrics, indent=2))
    return metrics


def main() -> None:
    metrics = evaluate_model()
    print(json.dumps({k: v for k, v in metrics.items() if k not in {"per_class", "confusion_matrix"}}, indent=2))


if __name__ == "__main__":
    main()
