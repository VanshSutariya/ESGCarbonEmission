"""Load local model artifacts for prediction."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib

from config import (
    CALIBRATED_MODEL_PATH,
    CALIBRATION_METADATA_PATH,
    LABEL_ENCODER_PATH,
    MODEL_METADATA_PATH,
    MODEL_PATH,
)


@dataclass
class ModelBundle:
    """Loaded local model artifacts."""

    model: Any
    label_encoder: Any
    metadata: dict[str, Any]
    calibration: dict[str, Any]
    model_path: Path


def load_model_bundle() -> ModelBundle:
    """Load the calibrated model when present, else the baseline model."""
    model_path = CALIBRATED_MODEL_PATH if CALIBRATED_MODEL_PATH.exists() else MODEL_PATH
    if not model_path.exists():
        raise FileNotFoundError(
            "No trained model artifact found. Run python training/train_baseline.py first."
        )
    if not LABEL_ENCODER_PATH.exists():
        raise FileNotFoundError(
            "Missing label encoder artifact. Run python training/train_baseline.py first."
        )

    metadata = {}
    if MODEL_METADATA_PATH.exists():
        metadata = json.loads(MODEL_METADATA_PATH.read_text())

    calibration = {}
    if CALIBRATION_METADATA_PATH.exists():
        calibration = json.loads(CALIBRATION_METADATA_PATH.read_text())

    return ModelBundle(
        model=joblib.load(model_path),
        label_encoder=joblib.load(LABEL_ENCODER_PATH),
        metadata=metadata,
        calibration=calibration,
        model_path=model_path,
    )
