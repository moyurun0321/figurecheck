from __future__ import annotations

from figurecheck.ml.overfitting_detector import (
    OverfittingAssessment,
    assess_fit_overfitting,
    assess_polynomial_overfitting,
)
from figurecheck.ml.overfitting_features import (
    FEATURE_NAMES,
    MODEL_CODES,
    RISKY_OVERFIT_MODELS,
    OverfitModel,
    clamp_complexity,
    extract_overfitting_features,
    feature_vector,
    fourier_design_matrix,
    normalize_x_for_polynomial,
    n_parameters_for_model,
)

__all__ = [
    "FEATURE_NAMES",
    "MODEL_CODES",
    "RISKY_OVERFIT_MODELS",
    "OverfitModel",
    "OverfittingAssessment",
    "assess_fit_overfitting",
    "assess_polynomial_overfitting",
    "clamp_complexity",
    "extract_overfitting_features",
    "feature_vector",
    "fourier_design_matrix",
    "normalize_x_for_polynomial",
    "n_parameters_for_model",
]
