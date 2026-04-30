"""Prepare canonical train/val/test datasets from the canonical source CSV."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    REVIEWED_LABELS_PATH,
    RANDOM_SEED,
    TRAINING_SOURCE_CSV_PATH,
    SYNTHETIC_LABELS_PATH,
    TEST_CSV_PATH,
    TRAIN_CSV_PATH,
    VAL_CSV_PATH,
    WEAK_LABELS_PATH,
)
from inference.candidate_mapper import map_naics_2022_to_2017
from inference.preprocess import build_inference_row
from training.dataset_schema import CANONICAL_COLUMNS, empty_dataset, normalize_training_frame


def _load_source(path: Path, *, source: str, label_quality: str) -> pd.DataFrame:
    if not path.exists() or path.stat().st_size == 0:
        return empty_dataset()
    frame = pd.read_csv(path, dtype=str).fillna("")
    frame = normalize_training_frame(frame)
    frame.loc[frame["source"] == "", "source"] = source
    frame.loc[frame["label_quality"] == "", "label_quality"] = label_quality
    return frame


def _load_primary_training_source() -> pd.DataFrame:
    """Load the canonical provided training dataset when present."""
    if not TRAINING_SOURCE_CSV_PATH.exists() or TRAINING_SOURCE_CSV_PATH.stat().st_size == 0:
        return empty_dataset()

    frame = pd.read_csv(TRAINING_SOURCE_CSV_PATH, dtype=str).fillna("")
    frame = normalize_training_frame(frame)
    frame.loc[:, "source"] = "provided"
    frame.loc[:, "label_quality"] = "gold"
    return frame


def _fill_mapping_columns(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in frame.to_dict(orient="records"):
        mapping = map_naics_2022_to_2017(row["naics_2022_code"])
        if not row.get("naics_2017_code"):
            row["naics_2017_code"] = mapping.naics_2017_code or ""
        rows.append(row)
    return normalize_training_frame(pd.DataFrame(rows))


def _limit_synthetic_share(frame: pd.DataFrame, max_share: float = 0.35) -> pd.DataFrame:
    synthetic = frame[frame["source"] == "synthetic"]
    non_synthetic = frame[frame["source"] != "synthetic"]
    if synthetic.empty or non_synthetic.empty:
        return frame
    max_rows = int(len(non_synthetic) * max_share / (1 - max_share))
    if len(synthetic) <= max_rows:
        return frame
    sampled = synthetic.sample(n=max_rows, random_state=RANDOM_SEED)
    return pd.concat([non_synthetic, sampled], ignore_index=True)


def _assign_split_per_class(group: pd.DataFrame) -> pd.DataFrame:
    shuffled = group.sample(frac=1.0, random_state=RANDOM_SEED).copy()
    count = len(shuffled)
    if count >= 20:
        test_size = max(1, int(round(count * 0.15)))
        val_size = max(1, int(round(count * 0.15)))
    else:
        test_size = 1 if count >= 5 else 0
        val_size = 1 if count >= 4 else 0
    train_end = max(count - test_size - val_size, 1)
    val_end = min(train_end + val_size, count)
    shuffled.loc[:, "split"] = "train"
    if val_size:
        shuffled.iloc[train_end:val_end, shuffled.columns.get_loc("split")] = "val"
    if test_size:
        shuffled.iloc[val_end:, shuffled.columns.get_loc("split")] = "test"
    return shuffled


def _build_feature_columns(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row in frame.to_dict(orient="records"):
        features = build_inference_row(row["description"], row.get("vendor_name", ""))
        row.update(features)
        rows.append(row)
    return pd.DataFrame(rows)


def prepare_training_data() -> dict[str, pd.DataFrame]:
    """Load, normalize, split, and persist the training datasets."""
    primary = _load_primary_training_source()
    reviewed = _load_source(REVIEWED_LABELS_PATH, source="manual", label_quality="gold")

    if not primary.empty:
        combined = pd.concat([primary, reviewed], ignore_index=True)
    else:
        weak = _load_source(WEAK_LABELS_PATH, source="usaspending", label_quality="weak")
        synthetic = _load_source(SYNTHETIC_LABELS_PATH, source="synthetic", label_quality="synthetic")
        combined = pd.concat([reviewed, weak, synthetic], ignore_index=True)

    if combined.empty:
        raise ValueError(
            "No training data found. Populate data/final_invoice.csv or the legacy data/*.csv inputs first."
        )

    combined = _fill_mapping_columns(combined)
    combined = combined[combined["description"].astype(str).str.strip() != ""].copy()
    combined = combined[combined["naics_2022_code"].astype(str).str.strip() != ""].copy()
    combined = combined.drop_duplicates(subset=["description", "vendor_name", "naics_2022_code"])
    if "synthetic" in combined["source"].values:
        combined = _limit_synthetic_share(combined)

    split_frames = [
        _assign_split_per_class(group)
        for _, group in combined.groupby("naics_2022_code", sort=True)
    ]
    split_frame = pd.concat(split_frames, ignore_index=True)
    split_frame["id"] = [str(index + 1) for index in range(len(split_frame))]
    split_frame = _build_feature_columns(split_frame)

    train = split_frame[split_frame["split"] == "train"].copy()
    val = split_frame[split_frame["split"] == "val"].copy()
    test = split_frame[split_frame["split"] == "test"].copy()

    train.to_csv(TRAIN_CSV_PATH, index=False)
    val.to_csv(VAL_CSV_PATH, index=False)
    test.to_csv(TEST_CSV_PATH, index=False)
    return {"all": split_frame, "train": train, "val": val, "test": test}


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare train/val/test data for the local NAICS model.")
    parser.parse_args()
    datasets = prepare_training_data()
    for name, frame in datasets.items():
        if name == "all":
            continue
        print(f"{name}: {len(frame)} rows")
    source_name = TRAINING_SOURCE_CSV_PATH.name if TRAINING_SOURCE_CSV_PATH.exists() else "legacy data/*.csv"
    print(f"Primary source: {source_name}")
    print(f"Columns: {', '.join(CANONICAL_COLUMNS)}")


if __name__ == "__main__":
    main()
