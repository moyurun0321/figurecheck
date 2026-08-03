from __future__ import annotations

import math
from dataclasses import dataclass

from figurecheck.ml.overfitting_features import FeatureExtractionResult


@dataclass(frozen=True)
class DiagnosticAssessment:
    risk: str
    score: float
    reasons: tuple[str, ...]
    recommendation: str
    diagnosis: str = "good"


def recommendation_for(result: FeatureExtractionResult) -> str:
    if result.more_complex_rmse_ratio > 1.12 and result.fit_rmse_ratio > 0.10:
        if result.model == "Fourier":
            return "Try a few more Fourier terms, then stop when validation error no longer improves."
        return "Try a slightly higher polynomial degree, then check residuals and validation error."

    if result.model == "Polynomial":
        if result.baseline_rmse_ratio > 0.85:
            return "Try a lower polynomial degree; simpler degrees validate about as well."
        if result.validation.edge_holdout_rmse_ratio > 2.5:
            return "Check endpoint behavior or reduce the polynomial degree."
        return "Use the lowest polynomial degree supported by residuals and scientific context."

    if result.baseline_rmse_ratio > 0.85:
        return "Try fewer Fourier terms; simpler term counts validate about as well."
    if result.turning_points > max(3, result.complexity * 2):
        return "Use fewer Fourier terms or confirm that the data are genuinely periodic."
    return "Use Fourier terms only when periodic behavior is scientifically justified."


def score_diagnostics(
    result: FeatureExtractionResult,
    ml_signal: float | None,
    ml_underfit_signal: float | None = None,
    thresholds: dict[str, float] | None = None,
) -> DiagnosticAssessment:
    thresholds = thresholds or {}
    high_threshold = float(thresholds.get("high_risk", 0.74))
    moderate_threshold = float(thresholds.get("moderate_risk", 0.42))
    reasons = list(result.reasons)
    overfit_evidence = 0.0
    underfit_evidence = 0.0
    overfit_lines = 0
    underfit_lines = 0

    if ml_signal is not None:
        overfit_evidence += 0.35 * ml_signal
        if ml_signal >= 0.70:
            reasons.append("ML-assisted overfitting signal is high")
            overfit_lines += 1
        elif ml_signal >= 0.50:
            reasons.append("ML-assisted overfitting signal is elevated")

    if ml_underfit_signal is not None:
        underfit_evidence += 0.35 * ml_underfit_signal
        if ml_underfit_signal >= 0.70:
            reasons.append("ML-assisted underfitting signal is high")
            underfit_lines += 1
        elif ml_underfit_signal >= 0.50:
            reasons.append("ML-assisted underfitting signal is elevated")

    validation_ratio = result.validation.validation_ratio_median
    if validation_ratio > 3.0:
        overfit_evidence += 0.28
        reasons.append("validation error is much larger than training error")
        overfit_lines += 1
    elif validation_ratio > 2.0:
        overfit_evidence += 0.18
        reasons.append("validation error is larger than training error")
        overfit_lines += 1

    if result.validation.edge_holdout_rmse_ratio > max(2.5, validation_ratio * 1.35):
        overfit_evidence += 0.18
        reasons.append("edge holdout error is unusually high")
        overfit_lines += 1

    if result.parameters_per_point > 0.45:
        overfit_evidence += 0.22
        reasons.append("the fit has many parameters relative to the data")
        overfit_lines += 1
    elif result.parameters_per_point > 0.30:
        overfit_evidence += 0.13
        reasons.append("the fit is parameter-heavy for this dataset")

    if result.baseline_rmse_ratio > 1.12 and result.complexity >= 5:
        overfit_evidence += 0.26
        reasons.append("a simpler fit validates better than the selected complexity")
        overfit_lines += 1
    elif result.baseline_rmse_ratio > 0.90 and result.complexity >= 5:
        overfit_evidence += 0.20
        reasons.append("a simpler fit validates about as well")
        overfit_lines += 1
    elif result.chosen_rmse_ratio > 0.85 and result.complexity >= 5:
        overfit_evidence += 0.10
        reasons.append("the added fit complexity gives limited benefit")

    if result.wiggliness > 18 or result.max_slope_change > 80:
        overfit_evidence += 0.18
        reasons.append("the fitted curve is highly wiggly")
        overfit_lines += 1
    elif result.wiggliness > 10 or result.max_slope_change > 45:
        overfit_evidence += 0.10
        reasons.append("the fitted curve has noticeable extra curvature")

    expected_turns = max(1, math.ceil(result.complexity / (2 if result.model == "Fourier" else 3)))
    if result.turning_points > expected_turns:
        overfit_evidence += 0.10
        reasons.append("the curve changes direction more often than expected")

    if result.model == "Fourier" and result.baseline_rmse_ratio > 1.05 and result.complexity >= 5:
        overfit_evidence += 0.10
        reasons.append("fewer Fourier terms validate better")
        overfit_lines += 1

    if result.model == "Fourier" and result.validation.edge_holdout_rmse_ratio > 2.0:
        overfit_evidence += 0.10
        reasons.append("Fourier terms may be fitting non-periodic edge behavior")

    if result.fit_rmse_ratio > 0.18 and validation_ratio < 1.8:
        underfit_evidence += 0.28
        reasons.append("training and validation errors are both high")
        underfit_lines += 1
    elif result.fit_rmse_ratio > 0.12 and validation_ratio < 1.8:
        underfit_evidence += 0.18
        reasons.append("the fitted curve misses substantial structure in the data")
        underfit_lines += 1

    if result.more_complex_rmse_ratio > 1.20:
        underfit_evidence += 0.26
        reasons.append("a more complex fit validates better")
        underfit_lines += 1
    elif result.more_complex_rmse_ratio > 1.08:
        underfit_evidence += 0.16
        reasons.append("a more complex fit may improve validation error")
        underfit_lines += 1

    if result.parameters_per_point < 0.18 and result.complexity <= (1 if result.model == "Fourier" else 2):
        underfit_evidence += 0.12
        reasons.append("the selected fit is very simple for this dataset")

    if result.poorly_conditioned:
        overfit_evidence += 0.10
        reasons.append("the assessment is affected by numerical conditioning")

    overfit_score = min(overfit_evidence, 1.0)
    underfit_score = min(underfit_evidence, 1.0)
    score = max(overfit_score, underfit_score)
    noisy_or_unstable = (
        result.noise_ratio > 0.45
        or result.validation.validation_ratio_iqr > max(4.0, validation_ratio * 1.5)
    )
    conflict = ml_signal is not None and (
        (ml_signal >= 0.75 and overfit_score < moderate_threshold)
        or (ml_signal <= 0.25 and overfit_score >= moderate_threshold)
    )

    if result.validation.n_train_median < 6 or noisy_or_unstable or conflict:
        risk = "inconclusive"
        diagnosis = "inconclusive"
    elif underfit_score >= max(moderate_threshold, overfit_score + 0.08) and underfit_lines >= 1:
        risk = "underfit"
        diagnosis = "underfit"
    elif overfit_score >= high_threshold and overfit_lines >= 2:
        risk = "high"
        diagnosis = "overfit"
    elif overfit_score >= moderate_threshold or round(overfit_score, 2) >= moderate_threshold:
        risk = "moderate"
        diagnosis = "overfit"
    else:
        risk = "low"
        diagnosis = "good"

    if not reasons:
        reasons.append("diagnostic evidence does not show clear underfitting or overfitting")

    return DiagnosticAssessment(
        risk=risk,
        score=score,
        reasons=tuple(dict.fromkeys(reasons)),
        recommendation=recommendation_for(result),
        diagnosis=diagnosis,
    )
