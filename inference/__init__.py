"""Local inference pipeline for NAICS classification."""

from .predict import predict_batch, predict_single

__all__ = ["predict_batch", "predict_single"]
