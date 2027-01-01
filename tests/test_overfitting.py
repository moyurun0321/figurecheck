import numpy as np
import pandas as pd
from types import SimpleNamespace
from dataclasses import replace

from figurecheck.desktop.app import _fit_check_signal_text
from figurecheck.core.models import FigureSpec
from figurecheck.core.overfitting import (
    FEATURE_NAMES,
    RISKY_OVERFIT_MODELS,
    assess_fit_overfitting,
    assess_polynomial_overfitting,
    extract_overfitting_features,
    n_parameters_for_model,
    normalize_x_for_polynomial,
)
from figurecheck.core.reviewer import review_figure
from figurecheck.ml.overfitting_detector import LoadedDetector, assessment_from_features, load_detector
from figurecheck.ml.overfitting_diagnostics import score_diagnostics
from figurecheck.ml.overfitting_features import fit_model, predict_model, validation_splits
from figurecheck.ml.synthetic_overfitting_data import FIT_CLASS_LABELS, make_training_table


def test_risky_model_restriction_is_explicit():
    assert RISKY_OVERFIT_MODELS == frozenset({"Polynomial", "Fourier"})
    assessment = assess_fit_overfitting([1, 2, 3, 4], [1, 2, 3, 4], "Linear", complexity=1)
    assert assessment is None


def test_grouped_cross_validation_covers_every_x_twice_without_leaks():
    x = np.repeat(np.linspace(2, 19, 31), [2, 1, 1] * 10 + [4])
    folds, edge = validation_splits(x)
    assert len(folds) == 10
    assert np.all(np.bincount(np.concatenate([held for _, held in folds])) == 2)
    for train, held in [*folds, edge]:
        assert not set(x[train]).intersection(x[held])
    assert {x.min(), x.max()} <= set(x[edge[1]])


def test_fourier_predictions_use_the_fitted_period_even_for_one_held_out_point():
    x = np.linspace(30, 45, 50)
    y = np.sin(2 * np.pi * (x - 30) / 15)
    fit = fit_model("Fourier", x, y, 1)
    assert np.allclose(predict_model("Fourier", fit, np.array([33.75])), [1.])


def test_validation_errors_follow_y_units_and_orders_follow_true_curvature():
    x = np.linspace(-1, 1, 55)
    y = x ** 3 + .12 * x
    current = assess_polynomial_overfitting(x, y, degree=2)
    scaled = assess_polynomial_overfitting(x[::-1], 1000 * y[::-1], degree=2)
    assert current.diagnosis == scaled.diagnosis == "underfit"
    assert current.alternative == scaled.alternative == 3
    assert current.alternative_wins == current.folds == 10
    assert np.isclose(current.validation_rmse * 1000, scaled.validation_rmse)
    assert "Try degree 3" in current.summary()
    assert assess_polynomial_overfitting(x, y, degree=3).diagnosis == "good"


def test_screenshot_degree_fifteen_checks_prediction_and_suggests_simpler_fit():
    x = np.arange(30) / 2
    y = 4 + 2.5*x + np.sin(4*x)
    result = assess_polynomial_overfitting(x, y, 15)
    assert result.diagnosis == "overfit"
    assert result.alternative < 15 and result.alternative_rmse < result.validation_rmse
    assert "of 10 checks" in result.summary() and "ends" in result.summary()
    assert result.complexity == 15 and result.alternative_wins >= 7


def test_real_high_harmonic_is_not_overfit_by_shape_alone():
    x = np.linspace(0, 1, 90)
    y = np.sin(16*np.pi*x)
    result = assess_fit_overfitting(x, y, "Fourier", 8)
    assert result.diagnosis == "good" and not result.is_concerning
    assert result.validation_rmse < 1e-10


def test_small_improvement_on_a_simpler_curve_is_not_enough_for_an_overfit_warning():
    x = np.linspace(-1, 1, 80)
    f = extract_overfitting_features(x, x**2 + .08 * np.random.default_rng(519).normal(size=len(x)), "Polynomial", 4)
    measurement = f.validation
    simpler = replace(measurement.simpler, wins=8, error=measurement.validation_rmse_median/1.18)
    v = replace(measurement, simpler=simpler, validation_ratio_median=1.32)
    choice = score_diagnostics(replace(f, validation=v, baseline_rmse_ratio=1.18), .1, .02)
    assert choice.diagnosis != "overfit" and choice.alternative is None


def test_nonperiodic_data_can_prompt_a_family_check_without_recommending_more_terms():
    x = np.linspace(0, 10, 100)
    f = extract_overfitting_features(x, x, "Fourier", 5)
    choice = score_diagnostics(f, .01, .95)
    assert choice.diagnosis == "underfit" and choice.alternative is None
    assert "nonperiodic" in choice.recommendation


def test_inconclusive_does_not_silently_lower_order_or_assume_ordinary_fit():
    for x, degree, flags in [(np.arange(10), 8, {}), (np.repeat(np.arange(6), 8), 2, {}),
                             (np.arange(18), 3, {"constrained": True}), (np.arange(18), 3, {"weighted": True})]:
        result = assess_fit_overfitting(x, x*x, "Polynomial", degree, **flags)
        assert result.diagnosis == "inconclusive" and result.folds == 0
        assert result.validation_rmse is None and result.ml_signal is None
        assert "inconclusive" in result.summary().lower()


def test_packaged_classifier_matches_the_new_features():
    model = load_detector()
    assert model.metadata["feature_names"] == FEATURE_NAMES
    assert model.model is not None
    x = np.linspace(-2, 2, 40)
    result = assess_polynomial_overfitting(x, x**2 + np.cos(x), 3)
    assert not result.diagnostics_only
    assert 0 <= result.ml_signal <= 1 and 0 <= result.underfit_signal <= 1


def test_overfitting_detector_flags_parameter_heavy_wiggly_fit():
    rng = np.random.default_rng(123)
    x = np.linspace(0, 9, 10)
    y = 2 * x + 1 + rng.normal(0, 1.5, size=len(x))

    assessment = assess_polynomial_overfitting(x, y, degree=8)

    assert assessment is not None
    assert assessment.is_concerning
    assert assessment.score >= 0.46
    assert assessment.reasons
    assert assessment.diagnosis in {"overfit", "inconclusive"}


def test_overfitting_detector_leaves_simple_quadratic_alone():
    x = np.linspace(-4, 4, 30)
    y = 0.5 * x**2 - x + 3

    assessment = assess_polynomial_overfitting(x, y, degree=2)

    assert assessment is not None
    assert not assessment.is_concerning
    assert assessment.risk in {"low", "inconclusive"}


def test_reviewer_includes_possible_overfitting_for_risky_polynomial():
    rng = np.random.default_rng(123)
    x = np.linspace(0, 9, 10)
    y = 2 * x + 1 + rng.normal(0, 1.5, size=len(x))
    df = pd.DataFrame({"x": x, "y": y})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Polynomial",
        polynomial_degree=8,
    )

    titles = {finding.title for finding in review_figure(df, spec)}

    assert "Possible overfitting" in titles


def test_overfitting_detector_runs_for_fourier_fits():
    rng = np.random.default_rng(321)
    x = np.linspace(0, 10, 18)
    y = np.sin(x) + rng.normal(0, 0.4, size=len(x))

    assessment = assess_fit_overfitting(x, y, "Fourier", complexity=7)

    assert assessment is not None
    assert assessment.model == "Fourier"
    assert assessment.risk in {"moderate", "high", "inconclusive"}


def test_fourier_high_terms_are_not_low_when_simpler_terms_validate_better():
    rng = np.random.default_rng(321)
    x = np.linspace(0, 1, 80)
    y = 13.2 + 0.1 * np.sin(2 * np.pi * (x - 0.25)) + rng.normal(0, 0.025, len(x))

    good_terms = assess_fit_overfitting(x, y, "Fourier", complexity=4)
    too_many_terms = assess_fit_overfitting(x, y, "Fourier", complexity=10)

    assert good_terms is not None
    assert too_many_terms is not None
    assert too_many_terms.score > good_terms.score
    assert too_many_terms.risk in {"moderate", "high", "inconclusive"}
    assert too_many_terms.risk != "low"
    assert (
        "fewer Fourier terms validate better" in too_many_terms.reasons
        or "a simpler fit validates about as well" in too_many_terms.reasons
    )


def test_fourier_underfitting_is_distinct_from_overfitting():
    x = np.linspace(0, 1, 80)
    y = np.sin(2 * np.pi * x) + 0.5 * np.sin(8 * np.pi * x)

    assessment = assess_fit_overfitting(x, y, "Fourier", complexity=2)

    assert assessment is not None
    assert assessment.risk == "underfit"
    assert assessment.diagnosis == "underfit"
    assert "a more complex fit validates better" in assessment.reasons


def test_synthetic_training_labels_include_good_underfit_and_overfit():
    _, labels, _ = make_training_table(120, random_state=12)

    assert FIT_CLASS_LABELS["good"] in labels
    assert FIT_CLASS_LABELS["underfit"] in labels
    assert FIT_CLASS_LABELS["overfit"] in labels


def test_feature_vector_shape_and_order_for_polynomial_and_fourier():
    x = np.linspace(0, 10, 30)
    y = np.sin(x)

    polynomial = extract_overfitting_features(x, y, "Polynomial", 5)
    fourier = extract_overfitting_features(x, y, "Fourier", 3)

    assert polynomial is not None
    assert fourier is not None
    assert polynomial.feature_vector.shape == (len(FEATURE_NAMES),)
    assert fourier.feature_vector.shape == (len(FEATURE_NAMES),)
    assert FEATURE_NAMES[:5] == [
        "model_code",
        "n_points",
        "n_train_median",
        "complexity",
        "n_parameters",
    ]


def test_x_normalization_scales_polynomial_domain_to_unit_range():
    x = np.array([1000.0, 2000.0, 3000.0])
    x_scaled, center, half_range = normalize_x_for_polynomial(x)

    assert center == 2000.0
    assert half_range == 1000.0
    assert np.allclose(x_scaled, [-1.0, 0.0, 1.0])


def test_missing_saved_model_falls_back_to_diagnostics_only():
    x = np.linspace(0, 10, 24)
    y = x + np.random.default_rng(9).normal(0, 0.2, size=len(x))
    result = extract_overfitting_features(x, y, "Polynomial", 3)

    assert result is not None
    assessment = assessment_from_features(result, detector=LoadedDetector(None, {}))

    assert assessment.diagnostics_only
    assert assessment.ml_signal is None
    assert assessment.risk in {"low", "moderate", "high", "inconclusive"}


def test_tiny_dataset_returns_inconclusive_safely():
    assessment = assess_polynomial_overfitting([0, 1, 2, 3, 4], [1, 2, 1.5, 2.5, 2], degree=4)

    assert assessment is not None
    assert assessment.risk == "inconclusive"


def test_nan_and_infinite_values_are_handled():
    x = np.array([0, 1, 2, np.nan, 3, 4, np.inf, 5, 6, 7], dtype=float)
    y = np.array([0, 1, 4, 9, 9, 16, 25, 25, 36, 49], dtype=float)

    assessment = assess_polynomial_overfitting(x, y, degree=2)

    assert assessment is not None
    assert assessment.risk in {"low", "moderate", "high", "inconclusive"}


def test_repeated_validation_does_not_crash():
    x = np.r_[np.linspace(0, 5, 10), np.linspace(0, 5, 10)]
    y = np.sin(x)

    result = extract_overfitting_features(x, y, "Fourier", 3)

    assert result is not None
    assert np.isfinite(result.feature_vector).all()


def test_fourier_parameter_count_is_two_per_term_plus_intercept():
    assert n_parameters_for_model("Fourier", 4) == 9
    assert n_parameters_for_model("Polynomial", 4) == 5


def test_high_complexity_cases_score_higher_than_simple_cases():
    rng = np.random.default_rng(44)
    x = np.linspace(0, 10, 24)
    y = 1.5 * x + 2 + rng.normal(0, 1.0, size=len(x))

    simple = assess_polynomial_overfitting(x, y, degree=2)
    complex_fit = assess_polynomial_overfitting(x, y, degree=14)

    assert simple is not None
    assert complex_fit is not None
    assert complex_fit.score >= simple.score


def test_fit_check_display_does_not_let_low_ml_signal_hide_validation_overfit():
    assessment = SimpleNamespace(
        score=0.76,
        risk="inconclusive",
        diagnosis="inconclusive",
        ml_signal=0.02,
        underfit_signal=0.0,
        reasons=(
            "validation splits disagree strongly",
            "validation error is much larger than training error",
        ),
    )

    message, state, history_label = _fit_check_signal_text(assessment)

    assert "validation overfitting evidence 76%" in message
    assert "ML overfitting signal 2% disagrees" in message
    assert state == "high"
    assert history_label.startswith("validation overfitting evidence")


def test_playground_only_runs_when_requested(capsys, monkeypatch):
    def unexpected_fit(*args, **kwargs):
        raise AssertionError("Importing the example should not fit a model")

    with monkeypatch.context() as patch:
        patch.setattr(np, "polyfit", unexpected_fit)
        from figurecheck.ml import overfit_playground

    assert capsys.readouterr().out == ""
    assert overfit_playground.overfitting_risk(1, 4, 8, 8)[0] == "HIGH"
