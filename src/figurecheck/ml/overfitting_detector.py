from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from figurecheck.ml.overfitting_diagnostics import score_diagnostics
from figurecheck.ml.overfitting_features import (
    FEATURE_NAMES,
    RISKY_OVERFIT_MODELS,
    FeatureExtractionResult,
    OverfitModel,
    extract_overfitting_features,
)

MODEL_DIR = Path(__file__).with_name("models")
DEFAULT_MODEL_PATH = MODEL_DIR / "overfitting_detector.joblib"
DEFAULT_METADATA_PATH = MODEL_DIR / "overfitting_detector_metadata.json"


@dataclass(frozen=True)
class OverfittingAssessment:
    model: OverfitModel
    risk: str
    score: float
    train_rmse: float
    validation_rmse: float
    validation_ratio: float
    baseline_rmse_ratio: float
    ml_signal: float | None
    ml_probability: float | None
    parameters_per_point: float
    wiggliness: float
    turning_points: int
    poorly_conditioned: bool
    reasons: tuple[str, ...]
    recommendation: str = ""
    diagnostics_only: bool = False
    validation_ratio_iqr: float = 0.0
    edge_holdout_rmse_ratio: float = 0.0
    underfit_signal: float | None = None
    diagnosis: str = "good"

    @property
    def is_concerning(self) -> bool:
        return self.risk in {"underfit", "moderate", "high"} or (
            self.risk == "inconclusive" and self.score >= 0.60
        )


@dataclass(frozen=True)
class LoadedDetector:
    model: object | None
    metadata: dict


@lru_cache(maxsize=1)
def load_detector(
    model_path: str | Path = DEFAULT_MODEL_PATH,
    metadata_path: str | Path = DEFAULT_METADATA_PATH,
) -> LoadedDetector:
    try:
        import joblib
    except Exception:
        return LoadedDetector(None, {})

    model_file = Path(model_path)
    metadata_file = Path(metadata_path)
    if not model_file.exists():
        return LoadedDetector(None, _load_metadata(metadata_file))

    try:
        model = joblib.load(model_file)
    except Exception:
        return LoadedDetector(None, _load_metadata(metadata_file))

    return LoadedDetector(model, _load_metadata(metadata_file))


def _load_metadata(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def predict_ml_signal(
    features: np.ndarray,
    detector: LoadedDetector | None = None,
) -> float | None:
    return predict_ml_signals(features, detector).get("overfit")


def predict_ml_signals(
    features: np.ndarray,
    detector: LoadedDetector | None = None,
) -> dict[str, float | None]:
    detector = detector or load_detector()
    if detector.model is None:
        return {"underfit": None, "overfit": None}

    feature_names = detector.metadata.get("feature_names")
    if feature_names and list(feature_names) != FEATURE_NAMES:
        return {"underfit": None, "overfit": None}

    try:
        if hasattr(detector.model, "predict_proba"):
            probabilities = detector.model.predict_proba(features.reshape(1, -1))[0]
            class_names = detector.metadata.get("class_names")
            if isinstance(class_names, dict):
                by_class = {str(class_names.get(str(index), class_names.get(index, index))): float(value) for index, value in enumerate(probabilities)}
                return {
                    "underfit": by_class.get("underfit"),
                    "overfit": by_class.get("overfit"),
                }

            classes = getattr(detector.model, "classes_", list(range(len(probabilities))))
            by_class = {int(label): float(value) for label, value in zip(classes, probabilities)}
            if len(by_class) >= 3:
                return {"underfit": by_class.get(1), "overfit": by_class.get(2)}
            return {"underfit": None, "overfit": by_class.get(1)}

        if hasattr(detector.model, "decision_function"):
            raw = float(detector.model.decision_function(features.reshape(1, -1))[0])
            return {"underfit": None, "overfit": 1.0 / (1.0 + np.exp(-raw))}
    except Exception:
        return {"underfit": None, "overfit": None}

    return {"underfit": None, "overfit": None}


def _thresholds_from_metadata(detector: LoadedDetector) -> dict[str, float]:
    thresholds = detector.metadata.get("thresholds", {})
    if isinstance(thresholds, dict):
        return {
            "moderate_risk": float(thresholds.get("moderate_risk", 0.42)),
            "high_risk": float(thresholds.get("high_risk", 0.74)),
        }
    return {"moderate_risk": 0.42, "high_risk": 0.74}


def assessment_from_features(
    result: FeatureExtractionResult,
    detector: LoadedDetector | None = None,
) -> OverfittingAssessment:
    detector = detector or load_detector()
    ml_signals = predict_ml_signals(result.feature_vector, detector)
    ml_signal = ml_signals.get("overfit")
    underfit_signal = ml_signals.get("underfit")
    diagnostics = score_diagnostics(
        result,
        ml_signal=ml_signal,
        ml_underfit_signal=underfit_signal,
        thresholds=_thresholds_from_metadata(detector),
    )

    return OverfittingAssessment(
        model=result.model,
        risk=diagnostics.risk,
        score=diagnostics.score,
        train_rmse=result.validation.train_rmse_median,
        validation_rmse=result.validation.validation_rmse_median,
        validation_ratio=result.validation.validation_ratio_median,
        baseline_rmse_ratio=result.baseline_rmse_ratio,
        ml_signal=ml_signal,
        ml_probability=ml_signal,
        underfit_signal=underfit_signal,
        diagnosis=diagnostics.diagnosis,
        parameters_per_point=result.parameters_per_point,
        wiggliness=result.wiggliness,
        turning_points=result.turning_points,
        poorly_conditioned=result.poorly_conditioned,
        reasons=diagnostics.reasons,
        recommendation=diagnostics.recommendation,
        diagnostics_only=ml_signal is None,
        validation_ratio_iqr=result.validation.validation_ratio_iqr,
        edge_holdout_rmse_ratio=result.validation.edge_holdout_rmse_ratio,
    )


def assess_fit_overfitting(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    model: str,
    complexity: int,
) -> OverfittingAssessment | None:
    if model not in RISKY_OVERFIT_MODELS:
        return None

    result = extract_overfitting_features(x_values, y_values, model, complexity)
    if result is None:
        return None

    return assessment_from_features(result)


def assess_polynomial_overfitting(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    degree: int,
) -> OverfittingAssessment | None:
    return assess_fit_overfitting(x_values, y_values, "Polynomial", degree)
