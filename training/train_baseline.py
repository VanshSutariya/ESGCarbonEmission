"""Train the baseline local 2022-NAICS classifier."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import LabelEncoder

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    LABEL_ENCODER_PATH,
    MODEL_METADATA_PATH,
    MODEL_PATH,
    NAICS_2022_CSV_PATH,
    NAICS_2022_TO_2017_CSV_PATH,
    RANDOM_SEED,
    TRAIN_CSV_PATH,
    VAL_CSV_PATH,
    EPA_FACTORS_CSV_PATH,
)
from inference.preprocess import build_inference_row
from training.model_components import TextColumnSelector


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_frame(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(
            f"Missing dataset file: {path}. Run python training/prepare_training_data.py first."
        )
    frame = pd.read_csv(path, dtype=str).fillna("")
    if "description_preprocessed" not in frame or "vendor_name_normalized" not in frame:
        rows = []
        for row in frame.to_dict(orient="records"):
            row.update(build_inference_row(row.get("description", ""), row.get("vendor_name", "")))
            rows.append(row)
        frame = pd.DataFrame(rows)
    return frame


def _build_pipeline(*, include_vendor_feature: bool) -> Pipeline:
    feature_steps = [
        (
            "description_word",
            Pipeline(
                [
                    ("select", TextColumnSelector("description_preprocessed")),
                    (
                        "tfidf",
                        TfidfVectorizer(
                            ngram_range=(1, 2),
                            min_df=2,
                            max_features=20000,
                            sublinear_tf=True,
                        ),
                    ),
                ]
            ),
        ),
    ]
    if include_vendor_feature:
        feature_steps.append(
            (
                "vendor_word",
                Pipeline(
                    [
                        ("select", TextColumnSelector("vendor_name_normalized")),
                        (
                            "tfidf",
                            TfidfVectorizer(
                                ngram_range=(1, 2),
                                min_df=1,
                                max_features=3000,
                                sublinear_tf=True,
                            ),
                        ),
                    ]
                ),
            )
        )
    features = FeatureUnion(transformer_list=feature_steps)
    classifier = LogisticRegression(
        max_iter=1000,
        random_state=RANDOM_SEED,
        class_weight="balanced",
        solver="lbfgs",
    )
    return Pipeline([("features", features), ("classifier", classifier)])


def train_baseline() -> dict[str, float]:
    """Train the baseline model and persist its artifacts."""
    train = _load_frame(TRAIN_CSV_PATH)
    val = _load_frame(VAL_CSV_PATH)

    label_encoder = LabelEncoder()
    y_train = label_encoder.fit_transform(train["naics_2022_code"])
    X_train = train[["description_preprocessed", "vendor_name_normalized"]].copy()

    include_vendor_feature = train["vendor_name_normalized"].astype(str).str.strip().any()
    pipeline = _build_pipeline(include_vendor_feature=bool(include_vendor_feature))
    pipeline.fit(X_train, y_train)

    val_metrics = {"validation_top1_accuracy": None}
    if not val.empty:
        X_val = val[["description_preprocessed", "vendor_name_normalized"]].copy()
        y_val = label_encoder.transform(val["naics_2022_code"])
        y_pred = pipeline.predict(X_val)
        val_metrics["validation_top1_accuracy"] = round(float(accuracy_score(y_val, y_pred)), 4)

    joblib.dump(pipeline, MODEL_PATH)
    joblib.dump(label_encoder, LABEL_ENCODER_PATH)

    metadata = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "label_count": int(len(train)),
        "class_count": int(len(label_encoder.classes_)),
        "classes": label_encoder.classes_.tolist(),
        "source_file_hashes": {
            str(path.name): _sha256(path)
            for path in (
                TRAIN_CSV_PATH,
                VAL_CSV_PATH,
                NAICS_2022_CSV_PATH,
                NAICS_2022_TO_2017_CSV_PATH,
                EPA_FACTORS_CSV_PATH,
            )
            if path.exists()
        },
        "vendor_feature_enabled": bool(include_vendor_feature),
        **val_metrics,
    }
    MODEL_METADATA_PATH.write_text(json.dumps(metadata, indent=2))
    return val_metrics


def main() -> None:
    metrics = train_baseline()
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
