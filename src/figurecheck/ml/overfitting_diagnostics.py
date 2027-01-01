from __future__ import annotations

from dataclasses import dataclass

from figurecheck.ml.overfitting_features import Alternative, FeatureExtractionResult


@dataclass(frozen=True)
class DiagnosticAssessment:
    risk: str
    score: float
    reasons: tuple[str, ...]
    recommendation: str
    diagnosis: str = "good"
    alternative: Alternative | None = None


def _name(model, order):
    if model == "Polynomial":
        return "a straight line" if order == 1 else f"degree {order}"
    return f"{order} Fourier term{'s' if order != 1 else ''}"


def score_diagnostics(
    result: FeatureExtractionResult,
    ml_signal: float | None,
    ml_underfit_signal: float | None = None,
) -> DiagnosticAssessment:
    """Compare alternatives on matched folds. A classifier vote alone never decides."""
    v = result.validation
    simpler, richer = v.simpler, v.richer
    smaller_gain, larger_gain = result.baseline_rmse_ratio, result.more_complex_rmse_ratio
    gap = v.validation_ratio_median
    edge = v.edge_holdout_rmse_ratio
    high_edge = edge is not None and edge > max(3., 1.5 * gap)
    patterned = result.residual_lag > .35
    reasons = list(result.reasons)

    if result.fit_rmse_ratio < 1e-9 and gap < .1 and not result.fit.poorly_conditioned:
        return DiagnosticAssessment("low", 0., ("held-out points match the curve",),
                                    "Use the simplest model consistent with your measurements.")
    if high_edge:
        reasons.append("predictions are less stable at the ends of the range")
    if gap > 2:
        reasons.append("validation error is much larger than training error")
    if patterned:
        reasons.append("neighboring points have a pattern in their residuals")

    # Wins measure consistency, not a probability: repeated folds overlap.
    def consistent(other):
        return other is not None and other.wins >= .7 * v.folds

    simpler_wins = consistent(simpler) and smaller_gain >= 1.12
    richer_wins = consistent(richer) and larger_gain >= 1.15
    conflict = False
    if simpler_wins and richer_wins:
        # Do not pick a direction if both alternatives are similarly good.
        simpler_wins = smaller_gain > 1.15 * larger_gain
        richer_wins = larger_gain > 1.15 * smaller_gain
        if not (simpler_wins or richer_wins):
            conflict = True
            reasons.append("both simpler and more flexible curves do better")

    underfit = richer_wins and (patterned or larger_gain >= 1.35 or (ml_underfit_signal or 0) >= .55)
    # A small increase in test error is common even for a suitable model.
    # Require independent support, or a large prediction penalty, to warn.
    strong_gap = gap >= 2 and smaller_gain >= 1.6
    supported = (ml_signal or 0) >= .5 and (gap >= 1.2 or high_edge or smaller_gain >= 1.35)
    overfit = simpler_wins and (strong_gap or supported) and (ml_underfit_signal or 0) < .5
    if result.fit.poorly_conditioned or (v.unstable and max(smaller_gain, larger_gain) < 1.5):
        return DiagnosticAssessment("inconclusive", .35, tuple(reasons),
                                    "Try a simpler fit and check for gaps in X.", "inconclusive")

    # This Fourier basis forces the two endpoints to agree. Extra terms can
    # improve the middle without ever fixing a large endpoint mismatch.
    if (result.model == "Fourier" and result.endpoint_gap > max(.35, 2.5 * result.fit_rmse_ratio)
            and not overfit and (patterned or high_edge or (ml_underfit_signal or 0) >= .75)):
        return DiagnosticAssessment(
            "underfit", .6, ("the endpoints differ but this Fourier model makes them equal",),
            "The start and end differ, but this curve makes them equal. Check the period or compare a nonperiodic fit.",
            "underfit",
        )

    if underfit or overfit:
        other = richer if underfit else simpler
        name = _name(result.model, other.complexity)
        evidence = ("a more complex fit validates better" if underfit else
                    "fewer Fourier terms validate better" if result.model == "Fourier" else
                    "a simpler fit validates better than the selected complexity")
        reasons.insert(0, evidence)
        vote = ml_underfit_signal if underfit else ml_signal
        gain = larger_gain if underfit else smaller_gain
        score = min(1., .35 + .2 * other.wins / v.folds + .25 * min(1., gain - 1.) +
                    .15 * (vote or 0.) + .05 * (patterned if underfit else high_edge))
        risk = "underfit" if underfit else ("high" if score >= .74 else "moderate")
        suggestion = (f"Try {name}. Its median prediction error was {other.error:.3g} "
                      f"versus {v.validation_rmse_median:.3g} (RMSE), lower in {other.wins} of {v.folds} checks.")
        return DiagnosticAssessment(risk, score, tuple(reasons), suggestion, "underfit" if underfit else "overfit", other)

    if (gap > 2 or result.noise_ratio > .45 or result.fit_rmse_ratio > .18 or patterned
            or (ml_underfit_signal or 0) >= .65 or (ml_signal or 0) >= .65 or richer_wins or conflict):
        if not reasons:
            reasons.append("the data do not clearly favor a different complexity")
        return DiagnosticAssessment("inconclusive", .3, tuple(reasons),
                                    "Inspect the residuals and check whether this model fits the experiment.",
                                    "inconclusive")

    suggestion = "Check that the shape makes sense for your experiment."
    if simpler and smaller_gain >= .95 and simpler.wins >= v.folds / 2:
        reasons.append("a simpler fit validates about as well" if smaller_gain < 1.12 else
                       "a simpler fit had lower median error")
        suggestion = (f"Compare {_name(result.model, simpler.complexity)}: "
                      f"its median error was {simpler.error:.3g} on the same checks.")
    if not reasons:
        reasons.append("no consistent advantage for the alternatives tested")
    return DiagnosticAssessment("low", min(.24, .1 * gap + .08 * (ml_signal or 0)), tuple(reasons), suggestion)
