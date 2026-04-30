"""Calibrate the baseline classifier probabilities on validation data."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    AUTO_ACCEPT_THRESHOLD,
    CALIBRATED_MODEL_PATH,
    CALIBRATION_METADATA_PATH,
    LABEL_ENCODER_PATH,
    MODEL_METADATA_PATH,
    MODEL_PATH,
    REVIEW_THRESHOLD,
    TRAIN_CSV_PATH,
    VAL_CSV_PATH,
)
from inference.preprocess import build_inference_row


def calibrate_model() -> dict[str, object]:
    """Fit a sigmoid calibrator on the validation set."""
    if not MODEL_PATH.exists():
        raise FileNotFoundError("Missing baseline model. Run python training/train_baseline.py first.")
    if not VAL_CSV_PATH.exists():
        raise FileNotFoundError("Missing validation data. Run python training/prepare_training_data.py first.")

    def _ensure_features(frame: pd.DataFrame) -> pd.DataFrame:
        if "description_preprocessed" in frame and "vendor_name_normalized" in frame:
            return frame
        rows = []
        for row in frame.to_dict(orient="records"):
            row.update(build_inference_row(row.get("description", ""), row.get("vendor_name", "")))
            rows.append(row)
        return pd.DataFrame(rows)

    val = pd.read_csv(VAL_CSV_PATH, dtype=str).fillna("")
    if val.empty:
        raise ValueError("Validation set is empty; calibration requires labeled validation rows.")
    val = _ensure_features(val)

    model = joblib.load(MODEL_PATH)
    label_encoder = joblib.load(LABEL_ENCODER_PATH)
    calibration_frame = val
    strategy = "validation_only"
    min_class_count = int(calibration_frame["naics_2022_code"].value_counts().min())
    if min_class_count < 2 and TRAIN_CSV_PATH.exists():
        train = _ensure_features(pd.read_csv(TRAIN_CSV_PATH, dtype=str).fillna(""))
        calibration_frame = pd.concat([train, val], ignore_index=True)
        strategy = "train_plus_validation_fallback"
        min_class_count = int(calibration_frame["naics_2022_code"].value_counts().min())
    if min_class_count < 2:
        raise ValueError("Not enough labeled examples per class to calibrate probabilities.")

    X_calibration = calibration_frame[["description_preprocessed", "vendor_name_normalized"]].copy()
    y_calibration = label_encoder.transform(calibration_frame["naics_2022_code"])
    cv_folds = max(2, min(3, min_class_count))

    calibrated = CalibratedClassifierCV(model, method="sigmoid", cv=cv_folds)
    calibrated.fit(X_calibration, y_calibration)
    joblib.dump(calibrated, CALIBRATED_MODEL_PATH)

    metadata = {
        "calibrated_at": datetime.now(timezone.utc).isoformat(),
        "method": "sigmoid",
        "calibration_strategy": strategy,
        "calibration_rows": int(len(calibration_frame)),
        "validation_rows": int(len(val)),
        "cv_folds": cv_folds,
        "auto_accept_threshold": AUTO_ACCEPT_THRESHOLD,
        "review_threshold": REVIEW_THRESHOLD,
    }
    CALIBRATION_METADATA_PATH.write_text(json.dumps(metadata, indent=2))

    if MODEL_METADATA_PATH.exists():
        model_metadata = json.loads(MODEL_METADATA_PATH.read_text())
        model_metadata["calibrated_model"] = CALIBRATED_MODEL_PATH.name
        MODEL_METADATA_PATH.write_text(json.dumps(model_metadata, indent=2))
    return metadata


def main() -> None:
    print(json.dumps(calibrate_model(), indent=2))


if __name__ == "__main__":
    main()
