from dataclasses import dataclass

import numpy as np
from sklearn.preprocessing import LabelEncoder

from inference import predict


class FakeModel:
    def predict_proba(self, frame):
        return np.array([[0.82, 0.12, 0.06]])


@dataclass
class FakeBundle:
    model: object
    label_encoder: object
    metadata: dict
    calibration: dict
    model_path: str


def test_predict_batch_returns_top3(monkeypatch):
    label_encoder = LabelEncoder()
    label_encoder.fit(["518210", "541511", "541512"])

    monkeypatch.setattr(
        predict,
        "get_naics_2022_record",
        lambda code: {
            "naics_2022_code": code,
            "naics_2022_title": f"title-{code}",
            "category_group": "Information",
        },
    )
    monkeypatch.setattr(
        predict,
        "map_naics_2022_to_2017",
        lambda code: type(
            "MappingResult",
            (),
            {
                "naics_2017_code": code,
                "naics_2017_title": f"mapped-{code}",
                "mapping_confidence": 1.0,
                "requires_review": False,
                "resolution": "direct",
            },
        )(),
    )
    monkeypatch.setattr(
        predict,
        "get_factor",
        lambda code: {
            "factor_with_margins": 0.41,
            "unit": "kg CO2e/2022 USD, purchaser price",
        },
    )

    bundle = FakeBundle(
        model=FakeModel(),
        label_encoder=label_encoder,
        metadata={},
        calibration={},
        model_path="fake.joblib",
    )
    rows = [{"description": "AWS EC2 Reserved Instance monthly", "vendor_name": "AWS", "amount": 1240}]
    results = predict.predict_batch(rows, bundle=bundle)
    assert len(results) == 1
    assert results[0]["predicted_naics_2022_code"] == "518210"
    assert len(results[0]["predictions"]) == 3
    assert results[0]["predictions"][0]["factor_kg_co2e_per_2022_usd"] == 0.41
