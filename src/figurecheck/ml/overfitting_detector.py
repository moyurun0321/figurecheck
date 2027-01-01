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
    n_parameters_for_model,
    order_limit,
    sanitize_xy,
)

MODEL_DIR = Path(__file__).with_name("models")
DEFAULT_MODEL_PATH = MODEL_DIR / "overfitting_detector.joblib"
DEFAULT_METADATA_PATH = MODEL_DIR / "overfitting_detector_metadata.json"


@dataclass(frozen=True)
class OverfittingAssessment:
    model: OverfitModel
    risk: str
    score: float
    train_rmse: float | None
    validation_rmse: float | None
    validation_ratio: float | None
    baseline_rmse_ratio: float | None
    ml_signal: float | None
    ml_probability: float | None
    parameters_per_point: float | None
    wiggliness: float | None
    turning_points: int | None
    poorly_conditioned: bool
    reasons: tuple[str, ...]
    recommendation: str = ""
    diagnostics_only: bool = False
    validation_ratio_iqr: float = 0.0
    edge_holdout_rmse_ratio: float = 0.0
    underfit_signal: float | None = None
    diagnosis: str = "good"
    folds: int = 0
    complexity: int = 0
    alternative: int | None = None
    alternative_rmse: float | None = None
    alternative_wins: int = 0

    def summary(self) -> str:
        heading = {"underfit": "Possible underfitting: the curve may miss a real pattern.",
                   "overfit": "Possible overfitting: the curve may be following noise.",
                   "inconclusive": "Fit check inconclusive.",
                   "good": "No clear sign of overfitting or underfitting."}[self.diagnosis]
        if self.diagnosis == "inconclusive":
            reason = self.reasons[0]
            return f"{heading} {reason[0].upper() + reason[1:]}. {self.recommendation}"
        if self.diagnosis == "good":
            return (f"{heading} Median prediction error on held-out points: {self.validation_rmse:.3g} "
                    f"(RMSE, {self.folds} checks). {self.recommendation}")
        edge = " Check the ends of the curve." if any("ends of" in reason for reason in self.reasons) else ""
        return f"{heading} {self.recommendation}{edge}"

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
    )
    other = {"overfit": result.validation.simpler, "underfit": result.validation.richer}.get(diagnostics.diagnosis)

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
        edge_holdout_rmse_ratio=result.validation.edge_holdout_rmse_ratio or 0.,
        folds=result.validation.folds,
        complexity=result.complexity,
        alternative=other.complexity if other else None,
        alternative_rmse=other.error if other else None,
        alternative_wins=other.wins if other else 0,
    )


def assess_fit_overfitting(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    model: str,
    complexity: int,
    *,
    constrained: bool = False,
    weighted: bool = False,
) -> OverfittingAssessment | None:
    if model not in RISKY_OVERFIT_MODELS:
        return None

    def unavailable(reason, suggestion, score=0.):
        return OverfittingAssessment(
            model=model, risk="inconclusive", diagnosis="inconclusive", score=score, reasons=(reason,),
            recommendation=suggestion, complexity=complexity, diagnostics_only=True,
            train_rmse=None, validation_rmse=None, validation_ratio=None, baseline_rmse_ratio=None,
            parameters_per_point=None, wiggliness=None, turning_points=None, poorly_conditioned=False,
            ml_signal=None, ml_probability=None,
        )

    if constrained or weighted:
        return unavailable("this check assumes an ordinary fit with no fixed points",
                           "Inspect the residuals for your selected fit.")
    x, y = sanitize_xy(x_values, y_values)
    count = len(np.unique(x))
    if count < 8 or not np.ptp(y):
        return unavailable("at least eight distinct X values and variation in Y are needed",
                           "Add more independent measurements.")
    size = n_parameters_for_model(model, max(2 if model == "Polynomial" else 1, complexity))
    available = count - (count + 4) // 5 - int(model == "Fourier")
    if size > available:
        return unavailable(f"{size} coefficients leave too few distinct X values for held-out checks",
                           "Try a simpler fit or collect more distinct X values.", .65)
    if complexity > order_limit(model, len(x)):
        return unavailable("this combination of table size and complexity is outside the diagnostic range",
                           "Inspect the residuals or compare a simpler fit.")
    result = extract_overfitting_features(x, y, model, complexity)
    if result is None:
        return unavailable("the selected fit was numerically unstable", "Check the X spacing and try a lower order.")
    return assessment_from_features(result)


def assess_polynomial_overfitting(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    degree: int,
) -> OverfittingAssessment | None:
    return assess_fit_overfitting(x_values, y_values, "Polynomial", degree)
