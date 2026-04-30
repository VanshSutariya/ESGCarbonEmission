"""Reusable scikit-learn components saved inside model artifacts."""

from __future__ import annotations

import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class TextColumnSelector(BaseEstimator, TransformerMixin):
    """Select a single text column from a DataFrame for vectorization."""

    def __init__(self, column: str):
        self.column = column

    def fit(self, X: pd.DataFrame, y=None):
        return self

    def transform(self, X: pd.DataFrame):
        if self.column not in X:
            return pd.Series([""] * len(X))
        return X[self.column].fillna("").astype(str)
