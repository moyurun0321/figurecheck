import numpy as np
import pandas as pd
import pytest

from figurecheck.core.classification_study import (
    benjamini_hochberg,
    compare_series_distributions,
    run_classification_study,
)

from figurecheck.core.statistics import (
    compare_ks,
    compare_mann_whitney,
    compare_paired_t_test,
    compare_residual_shift,
    compare_t_test,
    describe_values,
    describe_xy,
    detect_outliers,
    detect_xy_outliers,
    trend_band,
    gradient_uncertainty,
)


def test_describe_values_reports_standard_deviation_and_sem():
    stats = describe_values([1, 2, 3, 4, 5])

    assert stats.count == 5
    assert stats.mean == 3
    assert stats.standard_deviation is not None
    assert abs(stats.standard_deviation - np.std([1, 2, 3, 4, 5], ddof=1)) < 1e-12
    assert stats.standard_error is not None
    assert abs(stats.standard_error - stats.standard_deviation / np.sqrt(5)) < 1e-12


def test_iqr_outlier_detection_flags_extreme_value():
    detection = detect_outliers([10, 11, 12, 13, 14, 100], "1.5 IQR")

    assert detection.indices == (5,)
    assert detection.upper_bound is not None
    assert detection.upper_bound < 100


def test_modified_z_score_handles_flat_data_safely():
    detection = detect_outliers([3, 3, 3, 3], "Modified z-score")

    assert detection.indices == ()


def test_describe_xy_reports_relationship_statistics():
    stats = describe_xy([0, 1, 2, 3], [1, 3, 5, 7])

    assert stats.count == 4
    assert stats.slope is not None
    assert abs(stats.slope - 2) < 1e-12
    assert stats.r_squared is not None
    assert abs(stats.r_squared - 1) < 1e-12
    assert stats.pearson_r is not None
    assert abs(stats.pearson_r - 1) < 1e-12


def test_gradient_uncertainty_uses_endpoint_error_bar_extremes():
    result = gradient_uncertainty(
        [0, 1, 2, 3],
        [1, 3, 5, 7],
        [0.2, 0.2, 0.2, 0.2],
    )

    assert result.count == 4
    assert result.best_gradient is not None
    assert abs(result.best_gradient - 2.0) < 1e-12
    assert result.minimum_gradient is not None
    assert abs(result.minimum_gradient - (5.6 / 3.0)) < 1e-12
    assert result.maximum_gradient is not None
    assert abs(result.maximum_gradient - (6.4 / 3.0)) < 1e-12
    assert result.absolute_uncertainty is not None
    assert abs(result.absolute_uncertainty - (0.4 / 3.0)) < 1e-12
    assert result.percentage_uncertainty is not None
    assert abs(result.percentage_uncertainty - (20.0 / 3.0)) < 1e-12
    assert result.minimum_y_at_x_min == pytest.approx(1.2)
    assert result.minimum_y_at_x_max == pytest.approx(6.8)
    assert result.maximum_y_at_x_min == pytest.approx(0.8)
    assert result.maximum_y_at_x_max == pytest.approx(7.2)
    assert result.acceptable


def test_gradient_uncertainty_uses_intersection_for_repeated_endpoints():
    result = gradient_uncertainty(
        [0, 0, 2, 2],
        [1.0, 1.2, 5.0, 4.8],
        [0.1, 0.2, 0.3, 0.1],
    )

    assert result.maximum_gradient == pytest.approx(1.95)
    assert result.minimum_gradient == pytest.approx(1.8)
    assert result.minimum_y_at_x_min == pytest.approx(1.1)
    assert result.minimum_y_at_x_max == pytest.approx(4.7)
    assert result.maximum_y_at_x_min == pytest.approx(1.0)
    assert result.maximum_y_at_x_max == pytest.approx(4.9)


@pytest.mark.parametrize("sign", [1, -1])
def test_gradient_bounds_obey_interior_bars_and_negative_slopes(sign):
    x = np.array([0, 1, 2])
    y = sign * np.array([0, 2, 2])
    error = np.array([1, .05, 1])
    result = gradient_uncertainty(x, y, error)
    assert result.acceptable
    assert result.minimum_gradient == pytest.approx(.95 if sign == 1 else -1.05)
    assert result.maximum_gradient == pytest.approx(1.05 if sign == 1 else -.95)
    for m, c in [(result.minimum_gradient, result.minimum_intercept),
                 (result.maximum_gradient, result.maximum_intercept)]:
        assert np.all(np.abs(m * x + c - y) <= error + 1e-9)


def test_gradient_infeasible_bars_are_not_silently_ignored():
    result = gradient_uncertainty([0, 1, 2], [0, 3, 2], [.1, .1, .1])
    assert not result.acceptable
    assert result.count == 3
    assert result.minimum_gradient is None
    assert result.absolute_uncertainty is None
    assert "No straight line" in result.message


def test_manual_gradient_reports_missed_original_indices_and_no_uncertainty():
    result = gradient_uncertainty([0, np.nan, 1, 2], [0, 5, 3, 2], [.1] * 4,
                                 manual=True, minimum_slope=1, minimum_intercept=0,
                                 maximum_slope=1.1, maximum_intercept=0)
    assert result.minimum_missed_indices == (2,)
    assert result.maximum_missed_indices == (2, 3)
    assert not result.acceptable
    assert result.absolute_uncertainty is None
    reversed_lines = gradient_uncertainty([0, 1], [0, 1], [2, 2], manual=True,
                                         minimum_slope=2, maximum_slope=0,
                                         minimum_intercept=0, maximum_intercept=0)
    assert "must not exceed" in reversed_lines.message
    assert reversed_lines.absolute_uncertainty is None


def test_manual_gradient_defaults_to_automatic_limits_and_handles_tiny_x_span():
    result = gradient_uncertainty([0, 1e-14, 2e-14], [1, 3, 5], [.2] * 3, manual=True)
    assert result.acceptable
    assert result.minimum_gradient == pytest.approx(1.8e14)
    assert result.absolute_uncertainty == pytest.approx(.2e14)


def test_gradient_zero_width_bars_and_zero_best_slope():
    exact = gradient_uncertainty([0, 1, 2], [1, 3, 5], [0, 0, 0])
    assert exact.acceptable
    assert exact.absolute_uncertainty == pytest.approx(0)
    flat = gradient_uncertainty([0, 1, 2], [3, 3, 3], [.1] * 3)
    assert flat.acceptable
    assert flat.percentage_uncertainty is None


def test_gradient_uncertainty_is_unavailable_without_x_span():
    result = gradient_uncertainty([1, 1, 1], [2, 3, 4], [0.1, 0.1, 0.1])

    assert result.count == 3
    assert result.best_gradient is None
    assert result.absolute_uncertainty is None
    assert result.minimum_y_at_x_min is None
    assert result.maximum_y_at_x_max is None


def test_t_test_comparison_reports_significant_mean_difference():
    comparison = compare_t_test([1, 1.2, 0.8, 1.1], [5, 5.2, 4.9, 5.1])

    assert comparison.method == "Welch two-sample t-test"
    assert comparison.count_a == 4
    assert comparison.count_b == 4
    assert comparison.mean_difference is not None
    assert comparison.mean_difference < 0
    assert comparison.p_value is not None
    assert comparison.p_value < 0.001


def test_mann_whitney_detects_rank_shift_between_groups():
    comparison = compare_mann_whitney([1, 2, 2, 3, 3, 4], [8, 9, 9, 10, 11, 12])

    assert comparison.method == "Mann-Whitney U test"
    assert comparison.count_a == 6
    assert comparison.count_b == 6
    assert comparison.p_value is not None
    assert comparison.p_value < 0.01


def test_ks_detects_distribution_difference_between_groups():
    comparison = compare_ks([1, 1, 1, 2, 2, 2, 3, 3], [1, 3, 5, 7, 9, 11, 13, 15])

    assert comparison.method == "Kolmogorov-Smirnov distribution test"
    assert comparison.count_a == 8
    assert comparison.count_b == 8
    assert comparison.p_value is not None
    assert comparison.p_value < 0.05


def test_residual_shift_compares_groups_after_shared_trend():
    x = np.arange(12)
    comparison = compare_residual_shift(x, 2 * x, x, 2 * x + 5)

    assert comparison.baseline == "shared linear trend"
    assert comparison.count_a == 12
    assert comparison.count_b == 12
    assert comparison.mean_residual_difference is not None
    assert comparison.mean_residual_difference < 0
    assert comparison.residual_welch_p_value is not None
    assert comparison.residual_welch_p_value < 0.001


def test_residual_shift_can_use_supplied_curved_baseline():
    x = np.linspace(-2, 2, 20)
    baseline = x**2
    comparison = compare_residual_shift(
        x,
        baseline,
        x,
        baseline + 0.5,
        baseline_a_values=baseline,
        baseline_b_values=baseline,
        baseline="shared supplied curve",
    )

    assert comparison.baseline == "shared supplied curve"
    assert comparison.mean_residual_difference is not None
    assert comparison.mean_residual_difference < 0
    assert comparison.residual_welch_p_value == 0.0


def test_paired_t_test_compares_matched_points():
    comparison = compare_paired_t_test([1, 2, 3, 4, 5], [1.4, 2.4, 3.4, 4.4, 5.4])

    assert comparison.method == "paired t-test on matched points"
    assert comparison.count == 5
    assert comparison.mean_difference is not None
    assert comparison.mean_difference < 0
    assert comparison.mean_absolute_difference is not None
    assert abs(comparison.mean_absolute_difference - 0.4) < 1e-12
    assert comparison.p_value is not None
    assert comparison.p_value < 0.001


def test_paired_t_test_reports_no_clear_difference_for_mixed_points():
    comparison = compare_paired_t_test([1, 3, 2, 4, 3], [2, 2, 3, 3, 4])

    assert comparison.count == 5
    assert comparison.p_value is not None
    assert comparison.p_value > 0.05


def test_residual_iqr_flags_two_variable_outlier():
    detection = detect_xy_outliers(
        [0, 1, 2, 3, 4, 5, 6],
        [0, 1, 2, 30, 4, 5, 6],
        "Residual 1.5 IQR",
    )

    assert 3 in detection.indices


def test_residual_iqr_multiplier_controls_detection_distance():
    x = np.arange(8, dtype=float)
    y = np.array([0, 1, 2, 3, 4, 5, 6, 10], dtype=float)
    baseline = np.zeros_like(y)

    narrow = detect_xy_outliers(x, y, "Residual 1.5 IQR", baseline, 0.5)
    wide = detect_xy_outliers(x, y, "Residual 1.5 IQR", baseline, 2.0)

    assert 7 in narrow.indices
    assert 7 not in wide.indices


def test_trend_band_returns_sorted_residual_band():
    band = trend_band([2, 0, 1, 3], [2, 0, 1.2, 2.8], "residual_sd")

    assert band is not None
    x_sorted, lower, upper = band
    assert list(x_sorted) == [0, 1, 2, 3]
    assert np.all(upper >= lower)


def test_benjamini_hochberg_preserves_order_and_missing_values():
    adjusted = benjamini_hochberg([0.01, 0.02, None, 0.20])

    assert adjusted[0] == 0.03
    assert adjusted[1] == 0.03
    assert adjusted[2] is None
    assert adjusted[3] is not None
    assert np.isclose(adjusted[3], 0.20)


def test_explicit_series_distribution_comparison_makes_no_classification_assumption():
    result = compare_series_distributions(
        [1, 2, 2, 3, 4, 4],
        [8, 9, 9, 10, 11, 12],
        "Experiment",
        "Control",
    )

    assert result.series_a == "Experiment"
    assert result.series_b == "Control"
    assert result.rank_biserial is not None
    assert result.rank_biserial < 0
    assert result.mann_whitney_p is not None
    assert result.mann_whitney_p < 0.01
    assert result.ks_p is not None


def test_explicit_xy_series_comparison_runs_all_general_tests():
    x = np.arange(12)
    result = compare_series_distributions(
        2 * x,
        2 * x + 5,
        "Series A",
        "Series B",
        x_a_values=x,
        x_b_values=x,
        paired_a_values=2 * x,
        paired_b_values=2 * x + 5,
    )

    assert result.welch_p is not None
    assert result.mean_difference_ci_low is not None
    assert result.mean_difference_ci_high is not None
    assert result.mean_difference is not None
    assert result.mean_difference_ci_low < result.mean_difference < result.mean_difference_ci_high
    assert result.hedges_g is not None
    assert result.hedges_g < 0
    assert result.residual_welch_p is not None
    assert result.residual_mean_difference is not None
    assert result.residual_mean_difference < 0
    assert result.paired_count == 12
    assert result.paired_p is not None


def test_classification_study_reports_corrected_effects_and_adjusted_regression():
    rng = np.random.default_rng(42)
    count = 240
    group = np.array(["FP"] * (count // 2) + ["CP"] * (count // 2))
    period = np.exp(rng.normal(2.0, 0.6, count))
    is_cp = (group == "CP").astype(float)
    diagnostic = 1.8 * np.log10(period) + 0.9 * is_cp + rng.normal(0, 0.35, count)
    df = pd.DataFrame(
        {
            "classification": group,
            "period": period,
            "stellar_radius": rng.normal(1.0, 0.15, count),
            "duration": diagnostic,
            "depth": is_cp + rng.normal(0, 1.1, count),
            "variability": is_cp + rng.normal(0, 0.45, count),
        }
    )

    result = run_classification_study(
        df,
        classification_col="classification",
        group_a="CP",
        group_b="FP",
        diagnostics=("duration", "depth"),
        period_col="period",
        control_cols=("stellar_radius",),
        family_a=("duration", "depth"),
        family_b=("stellar_radius",),
        family_c=("variability",),
    )

    duration_distribution = result.distributions[0]
    duration_adjusted = result.adjusted[0]
    assert duration_distribution.rank_biserial is not None
    assert duration_distribution.mann_whitney_q is not None
    assert duration_distribution.ks_q is not None
    assert duration_adjusted.standardized_group_coefficient is not None
    assert duration_adjusted.standardized_group_coefficient > 0
    assert duration_adjusted.q_value is not None
    assert duration_adjusted.q_value < 0.05
    assert len(result.models) == 3
    assert all(model.log_loss is not None for model in result.models)
    assert all(model.brier_score is not None for model in result.models)
    assert all(model.pr_auc is not None for model in result.models)
    assert all(model.roc_auc is not None for model in result.models)
