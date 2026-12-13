from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal

import numpy as np

OutlierMethod = Literal[
    "Residual 1.5 IQR",
    "Residual 3 z-score",
    "Mahalanobis 97.5%",
    "Cook's distance",
]


@dataclass(frozen=True)
class SeriesStatistics:
    count: int
    mean: float | None
    median: float | None
    standard_deviation: float | None
    standard_error: float | None
    q1: float | None
    q3: float | None
    iqr: float | None
    iqr_lower_fence: float | None
    iqr_upper_fence: float | None


@dataclass(frozen=True)
class BivariateStatistics:
    count: int
    x_mean: float | None
    y_mean: float | None
    x_standard_deviation: float | None
    y_standard_deviation: float | None
    slope: float | None
    intercept: float | None
    slope_standard_error: float | None
    slope_p_value: float | None
    r_squared: float | None
    pearson_r: float | None
    pearson_p_value: float | None
    spearman_r: float | None
    spearman_p_value: float | None
    residual_rmse: float | None
    residual_standard_deviation: float | None
    residual_standard_error: float | None
    residual_shapiro_p_value: float | None


@dataclass(frozen=True)
class GradientUncertainty:
    count: int
    x_min: float | None
    x_max: float | None
    best_gradient: float | None
    minimum_gradient: float | None
    maximum_gradient: float | None
    absolute_uncertainty: float | None
    percentage_uncertainty: float | None
    minimum_y_at_x_min: float | None
    minimum_y_at_x_max: float | None
    maximum_y_at_x_min: float | None
    maximum_y_at_x_max: float | None
    minimum_intercept: float | None = None
    maximum_intercept: float | None = None
    best_intercept: float | None = None
    acceptable: bool = False
    message: str = "At least two uncertain points with different X values are required."
    minimum_missed_indices: tuple[int, ...] = ()
    maximum_missed_indices: tuple[int, ...] = ()


@dataclass(frozen=True)
class ChiSquareComparison:
    count: int
    chi_square: float | None
    degrees_of_freedom: int | None
    reduced_chi_square: float | None
    p_value: float | None
    sigma_source: str


@dataclass(frozen=True)
class TTestComparison:
    count_a: int
    count_b: int
    mean_a: float | None
    mean_b: float | None
    mean_difference: float | None
    t_statistic: float | None
    p_value: float | None
    method: str


@dataclass(frozen=True)
class RankComparison:
    count_a: int
    count_b: int
    statistic: float | None
    p_value: float | None
    method: str


@dataclass(frozen=True)
class ResidualComparison:
    count_a: int
    count_b: int
    mean_residual_a: float | None
    mean_residual_b: float | None
    mean_residual_difference: float | None
    residual_welch_p_value: float | None
    residual_mann_whitney_p_value: float | None
    baseline: str


@dataclass(frozen=True)
class PairedTTestComparison:
    count: int
    mean_difference: float | None
    mean_absolute_difference: float | None
    difference_standard_deviation: float | None
    t_statistic: float | None
    p_value: float | None
    sign_p_value: float | None
    method: str


@dataclass(frozen=True)
class OutlierDetection:
    method: OutlierMethod
    mask: np.ndarray
    lower_bound: float | None
    upper_bound: float | None
    scores: np.ndarray

    @property
    def indices(self) -> tuple[int, ...]:
        return tuple(int(index) for index in np.flatnonzero(self.mask))


def _finite_values(values: np.ndarray | list[float]) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    return arr[np.isfinite(arr)]


def _finite_xy(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    finite_mask = np.isfinite(x) & np.isfinite(y)
    return x[finite_mask], y[finite_mask], finite_mask


def _finite_xy_baseline(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    baseline_y_values: np.ndarray | list[float] | None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None, np.ndarray]:
    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    finite_mask = np.isfinite(x) & np.isfinite(y)
    baseline = None
    if baseline_y_values is not None:
        baseline = np.asarray(baseline_y_values, dtype=float)
        finite_mask &= np.isfinite(baseline)
        baseline = baseline[finite_mask]
    return x[finite_mask], y[finite_mask], baseline, finite_mask


def describe_values(values: np.ndarray | list[float]) -> SeriesStatistics:
    finite = _finite_values(values)
    if len(finite) == 0:
        return SeriesStatistics(0, None, None, None, None, None, None, None, None, None)

    mean = float(np.mean(finite))
    median = float(np.median(finite))
    q1 = float(np.percentile(finite, 25))
    q3 = float(np.percentile(finite, 75))
    iqr = q3 - q1

    if len(finite) >= 2:
        standard_deviation = float(np.std(finite, ddof=1))
        standard_error = standard_deviation / float(np.sqrt(len(finite)))
    else:
        standard_deviation = 0.0
        standard_error = 0.0

    return SeriesStatistics(
        count=int(len(finite)),
        mean=mean,
        median=median,
        standard_deviation=standard_deviation,
        standard_error=standard_error,
        q1=q1,
        q3=q3,
        iqr=iqr,
        iqr_lower_fence=q1 - 1.5 * iqr,
        iqr_upper_fence=q3 + 1.5 * iqr,
    )


def _linear_fit(x: np.ndarray, y: np.ndarray) -> tuple[float, float, np.ndarray]:
    design = np.column_stack([x, np.ones_like(x)])
    slope, intercept = np.linalg.lstsq(design, y, rcond=None)[0]
    y_fit = slope * x + intercept
    return float(slope), float(intercept), y_fit


def gradient_uncertainty(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    y_uncertainties: np.ndarray | list[float],
    *,
    x_uncertainties=None,
    manual: bool = False,
    minimum_slope: float | None = None,
    minimum_intercept: float | None = None,
    maximum_slope: float | None = None,
    maximum_intercept: float | None = None,
) -> GradientUncertainty:
    """Find extreme straight lines intersecting all included measurement boxes.

    Manual limits are checked against the same bars, but are not certified as
    extreme. Missed indices refer to the original input, before finite filtering.
    Each uncertainty may be symmetric (n) or lower/upper (2, n). This is not a confidence interval.
    """
    from scipy.optimize import linprog

    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    def sides(values):
        errors = np.asarray(values, dtype=float)
        if errors.shape == x.shape:
            errors = np.vstack((errors, errors))
        if errors.shape != (2, len(x)):
            raise ValueError("Supply one uncertainty or a lower and upper error per observation.")
        return errors

    if x.ndim != 1 or x.shape != y.shape:
        raise ValueError("X and Y must contain the same number of values.")
    uy = sides(y_uncertainties)
    ux = sides(x_uncertainties) if x_uncertainties is not None else np.zeros_like(uy)
    finite = np.isfinite(x) & np.isfinite(y)
    finite &= np.all(np.isfinite(uy) & (uy >= 0) & np.isfinite(ux) & (ux >= 0), axis=0)
    x, y, ux, uy = x[finite], y[finite], ux[:, finite], uy[:, finite]
    x_boxes = bool(np.any(ux))
    target = "X–Y uncertainty rectangle" if x_boxes else "Y error bar"
    unavailable = GradientUncertainty(
        count=len(x),
        x_min=None,
        x_max=None,
        best_gradient=None,
        minimum_gradient=None,
        maximum_gradient=None,
        absolute_uncertainty=None,
        percentage_uncertainty=None,
        minimum_y_at_x_min=None,
        minimum_y_at_x_max=None,
        maximum_y_at_x_min=None,
        maximum_y_at_x_max=None,
    )
    if len(x) < 2:
        return unavailable

    x_min = float(np.min(x))
    x_max = float(np.max(x))
    x_span = x_max - x_min
    if x_span <= 0:
        return unavailable

    # Solve in normalized coordinates so tiny X ranges and large offsets work.
    xn = (x - x_min) / x_span
    y_center = float(np.mean(y))
    y_scale = max(float(np.ptp(y)), float(np.max(uy)), np.finfo(float).tiny)
    yn = (y - y_center) / y_scale
    un = uy / y_scale
    slope_n, intercept_n, _ = _linear_fit(xn, yn)
    best_gradient = slope_n * y_scale / x_span
    best_intercept = y_center + intercept_n * y_scale - best_gradient * x_min
    base = replace(
        unavailable, x_min=x_min, x_max=x_max,
        best_gradient=best_gradient, best_intercept=best_intercept,
    )
    if manual:
        automatic = (gradient_uncertainty(x, y, uy, x_uncertainties=ux)
                     if any(value is None for value in (
                         minimum_slope, maximum_slope, minimum_intercept, maximum_intercept,
                     )) else base)
        slopes = [minimum_slope, maximum_slope]
        intercepts = [minimum_intercept, maximum_intercept]
        slopes = [value if value is not None else (seed if seed is not None else best_gradient)
                  for value, seed in zip(slopes, [automatic.minimum_gradient, automatic.maximum_gradient])]
        intercepts = [value if value is not None else (seed if seed is not None else best_intercept)
                      for value, seed in zip(intercepts, [automatic.minimum_intercept, automatic.maximum_intercept])]
        if not np.all(np.isfinite(slopes + intercepts)):
            return replace(base, message="Manual slopes and intercepts must be finite numbers.")
        predictions = [slope * x + intercept for slope, intercept in zip(slopes, intercepts)]
    else:
        design = np.column_stack([xn, np.ones_like(xn)])
        # For a fixed sign of m, the extrema of m*x+c on a box occur at known edges.
        # Both sign branches must be considered, even when the fitted slope is positive.
        solutions = []
        for direction in (1, -1):
            candidates = []
            for positive in ((True, False) if x_boxes else (True,)):
                left = xn - ux[0]/x_span
                right = xn + ux[1]/x_span
                low_x, high_x = (left, right) if positive else (right, left)
                constraints = np.vstack((np.column_stack((low_x, np.ones_like(x))),
                                         -np.column_stack((high_x, np.ones_like(x)))))
                limits = np.concatenate((yn + un[1], -yn + un[0]))
                slope_bounds = ((0, None) if positive else (None, 0)) if x_boxes else (None, None)
                result = linprog([direction, 0], A_ub=constraints, b_ub=limits,
                                 bounds=[slope_bounds, (None, None)], method="highs",
                                 options={"primal_feasibility_tolerance": 1e-9})
                if result.success:
                    candidates.append(result)
                elif result.status == 3:
                    return replace(base, message="Slope limits are unbounded. The X uncertainty ranges overlap.")
                elif result.status != 2:
                    return replace(base, message="Automatic gradient limits could not be resolved numerically.")
            if not candidates:
                return replace(base, message=f"No straight line intersects every included {target}. "
                               "Check uncertainties, the linear model, or explicitly excluded points; "
                               "no automatic limits are available.")
            solutions.append(min(candidates, key=lambda item: item.fun))
        slopes = [float(result.x[0]) * y_scale / x_span for result in solutions]
        intercepts = [
            y_center + float(result.x[1]) * y_scale - slope * x_min
            for result, slope in zip(solutions, slopes)
        ]
        predictions = [y_center + (design @ result.x) * y_scale for result in solutions]

    tolerance = max(y_scale * 2e-9, np.max(np.abs(y)) * np.finfo(float).eps * 32)
    original_indices = np.flatnonzero(finite)
    missed = []
    for slope, values in zip(slopes, predictions):
        low_edge = values + np.minimum(-slope*ux[0], slope*ux[1])
        high_edge = values + np.maximum(-slope*ux[0], slope*ux[1])
        outside = (low_edge > y + uy[1] + tolerance) | (high_edge < y - uy[0] - tolerance)
        missed.append(tuple(int(i) for i in original_indices[outside]))
    ordered = slopes[0] <= slopes[1]
    acceptable = ordered and not any(missed)
    delta = (slopes[1] - slopes[0]) / 2 if acceptable else None
    if not ordered:
        message = "Minimum gradient must not exceed maximum gradient; uncertainty is unavailable."
    elif any(missed):
        message = (f"Manual limits miss included error bars: minimum {len(missed[0])}, "
                   f"maximum {len(missed[1])}. Uncertainty is unavailable until both lines are acceptable."
                   if manual else "Numerical limits miss error bars; uncertainty is unavailable.")
    else:
        message = (f"Manual lines intersect every included {target}; check by eye that these are "
                   "the limiting acceptable lines." if manual else
                   f"Automatic limiting straight lines intersect every included {target}.")
    return replace(
        base, minimum_gradient=slopes[0], maximum_gradient=slopes[1],
        minimum_intercept=intercepts[0], maximum_intercept=intercepts[1],
        minimum_y_at_x_min=slopes[0] * x_min + intercepts[0],
        minimum_y_at_x_max=slopes[0] * x_max + intercepts[0],
        maximum_y_at_x_min=slopes[1] * x_min + intercepts[1],
        maximum_y_at_x_max=slopes[1] * x_max + intercepts[1],
        absolute_uncertainty=delta,
        percentage_uncertainty=(delta / abs(best_gradient) * 100
                                if delta is not None and abs(slope_n) > np.finfo(float).eps * 64 else None),
        acceptable=acceptable, message=message,
        minimum_missed_indices=missed[0], maximum_missed_indices=missed[1],
    )


def describe_xy(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    baseline_y_values: np.ndarray | list[float] | None = None,
) -> BivariateStatistics:
    x, y, baseline, _ = _finite_xy_baseline(x_values, y_values, baseline_y_values)
    if len(x) == 0:
        return BivariateStatistics(
            count=0,
            x_mean=None,
            y_mean=None,
            x_standard_deviation=None,
            y_standard_deviation=None,
            slope=None,
            intercept=None,
            slope_standard_error=None,
            slope_p_value=None,
            r_squared=None,
            pearson_r=None,
            pearson_p_value=None,
            spearman_r=None,
            spearman_p_value=None,
            residual_rmse=None,
            residual_standard_deviation=None,
            residual_standard_error=None,
            residual_shapiro_p_value=None,
        )

    x_sd = float(np.std(x, ddof=1)) if len(x) >= 2 else 0.0
    y_sd = float(np.std(y, ddof=1)) if len(y) >= 2 else 0.0

    if len(x) < 3 or x_sd == 0:
        return BivariateStatistics(
            count=int(len(x)),
            x_mean=float(np.mean(x)),
            y_mean=float(np.mean(y)),
            x_standard_deviation=x_sd,
            y_standard_deviation=y_sd,
            slope=None,
            intercept=None,
            slope_standard_error=None,
            slope_p_value=None,
            r_squared=None,
            pearson_r=None,
            pearson_p_value=None,
            spearman_r=None,
            spearman_p_value=None,
            residual_rmse=None,
            residual_standard_deviation=None,
            residual_standard_error=None,
            residual_shapiro_p_value=None,
        )

    slope, intercept, linear_y_fit = _linear_fit(x, y)
    y_fit = baseline if baseline is not None else linear_y_fit
    residuals = y - y_fit
    residual_rmse = float(np.sqrt(np.mean(residuals**2)))
    residual_sd = float(np.std(residuals, ddof=1)) if len(residuals) >= 2 else 0.0
    residual_sem = residual_sd / float(np.sqrt(len(residuals)))
    ss_res = float(np.sum(residuals**2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = None if ss_tot <= 0 else 1.0 - ss_res / ss_tot

    pearson_r = None
    pearson_p = None
    spearman_r = None
    spearman_p = None
    slope_standard_error = None
    slope_p = None
    shapiro_p = None
    try:
        from scipy import stats

        linregress = stats.linregress(x, y)
        slope_standard_error = float(linregress.stderr) if linregress.stderr is not None else None
        slope_p = float(linregress.pvalue)
        pearson = stats.pearsonr(x, y)
        pearson_r = float(pearson.statistic)
        pearson_p = float(pearson.pvalue)
        spearman = stats.spearmanr(x, y)
        spearman_r = float(spearman.statistic)
        spearman_p = float(spearman.pvalue)
        if 3 <= len(residuals) <= 5000:
            shapiro_p = float(stats.shapiro(residuals).pvalue)
    except Exception:
        if x_sd > 0 and y_sd > 0:
            pearson_r = float(np.corrcoef(x, y)[0, 1])

    return BivariateStatistics(
        count=int(len(x)),
        x_mean=float(np.mean(x)),
        y_mean=float(np.mean(y)),
        x_standard_deviation=x_sd,
        y_standard_deviation=y_sd,
        slope=slope,
        intercept=intercept,
        slope_standard_error=slope_standard_error,
        slope_p_value=slope_p,
        r_squared=None if r_squared is None else float(r_squared),
        pearson_r=pearson_r,
        pearson_p_value=pearson_p,
        spearman_r=spearman_r,
        spearman_p_value=spearman_p,
        residual_rmse=residual_rmse,
        residual_standard_deviation=residual_sd,
        residual_standard_error=residual_sem,
        residual_shapiro_p_value=shapiro_p,
    )


def compare_chi_square(
    observed_values: np.ndarray | list[float],
    expected_values: np.ndarray | list[float],
    sigma_values: np.ndarray | list[float] | None = None,
) -> ChiSquareComparison:
    observed = np.asarray(observed_values, dtype=float)
    expected = np.asarray(expected_values, dtype=float)
    finite_mask = np.isfinite(observed) & np.isfinite(expected)

    sigma_source = "estimated from paired differences"
    if sigma_values is not None:
        sigma = np.asarray(sigma_values, dtype=float)
        finite_mask &= np.isfinite(sigma) & (sigma > 0)
        sigma_source = "selected uncertainty column"
    else:
        preliminary = observed[finite_mask] - expected[finite_mask]
        if len(preliminary) >= 2:
            estimated_sigma = float(np.std(preliminary, ddof=1))
        elif len(preliminary) == 1:
            estimated_sigma = abs(float(preliminary[0]))
        else:
            estimated_sigma = np.nan
        if not np.isfinite(estimated_sigma) or estimated_sigma <= 0:
            estimated_sigma = 1.0
        sigma = np.full(observed.shape, estimated_sigma, dtype=float)

    observed = observed[finite_mask]
    expected = expected[finite_mask]
    sigma = sigma[finite_mask]
    count = int(len(observed))
    if count == 0:
        return ChiSquareComparison(0, None, None, None, None, sigma_source)

    chi_square = float(np.sum(((observed - expected) / sigma) ** 2))
    dof = max(count - 1, 1)
    reduced = chi_square / dof
    p_value = None
    try:
        from scipy import stats

        p_value = float(stats.chi2.sf(chi_square, dof))
    except Exception:
        p_value = None

    return ChiSquareComparison(
        count=count,
        chi_square=chi_square,
        degrees_of_freedom=dof,
        reduced_chi_square=float(reduced),
        p_value=p_value,
        sigma_source=sigma_source,
    )


def compare_t_test(
    series_a: np.ndarray | list[float],
    series_b: np.ndarray | list[float],
) -> TTestComparison:
    a = _finite_values(series_a)
    b = _finite_values(series_b)
    method = "Welch two-sample t-test"
    if len(a) == 0 or len(b) == 0:
        return TTestComparison(len(a), len(b), None, None, None, None, None, method)

    mean_a = float(np.mean(a))
    mean_b = float(np.mean(b))
    mean_difference = mean_a - mean_b
    if len(a) < 2 or len(b) < 2:
        return TTestComparison(
            int(len(a)),
            int(len(b)),
            mean_a,
            mean_b,
            float(mean_difference),
            None,
            None,
            method,
        )

    t_statistic = None
    p_value = None
    variance_a = float(np.var(a, ddof=1))
    variance_b = float(np.var(b, ddof=1))
    denominator = float(np.sqrt(variance_a / len(a) + variance_b / len(b)))
    if np.isclose(denominator, 0.0, atol=1e-12):
        if np.isclose(mean_difference, 0.0, atol=1e-12):
            t_statistic = 0.0
            p_value = 1.0
        else:
            t_statistic = float("inf") if mean_difference > 0 else float("-inf")
            p_value = 0.0
        return TTestComparison(
            count_a=int(len(a)),
            count_b=int(len(b)),
            mean_a=mean_a,
            mean_b=mean_b,
            mean_difference=float(mean_difference),
            t_statistic=t_statistic,
            p_value=p_value,
            method=method,
        )

    try:
        from scipy import stats

        result = stats.ttest_ind(a, b, equal_var=False, nan_policy="omit")
        if np.isfinite(result.statistic):
            t_statistic = float(result.statistic)
        if np.isfinite(result.pvalue):
            p_value = float(result.pvalue)
    except Exception:
        if denominator > 0:
            t_statistic = float(mean_difference / denominator)

    return TTestComparison(
        count_a=int(len(a)),
        count_b=int(len(b)),
        mean_a=mean_a,
        mean_b=mean_b,
        mean_difference=float(mean_difference),
        t_statistic=t_statistic,
        p_value=p_value,
        method=method,
    )


def compare_mann_whitney(
    series_a: np.ndarray | list[float],
    series_b: np.ndarray | list[float],
) -> RankComparison:
    a = _finite_values(series_a)
    b = _finite_values(series_b)
    method = "Mann-Whitney U test"
    if len(a) == 0 or len(b) == 0:
        return RankComparison(int(len(a)), int(len(b)), None, None, method)

    statistic = None
    p_value = None
    try:
        from scipy import stats

        result = stats.mannwhitneyu(a, b, alternative="two-sided")
        statistic = float(result.statistic)
        p_value = float(result.pvalue)
    except Exception:
        statistic = None
        p_value = None

    return RankComparison(int(len(a)), int(len(b)), statistic, p_value, method)


def compare_ks(
    series_a: np.ndarray | list[float],
    series_b: np.ndarray | list[float],
) -> RankComparison:
    a = _finite_values(series_a)
    b = _finite_values(series_b)
    method = "Kolmogorov-Smirnov distribution test"
    if len(a) == 0 or len(b) == 0:
        return RankComparison(int(len(a)), int(len(b)), None, None, method)

    statistic = None
    p_value = None
    try:
        from scipy import stats

        result = stats.ks_2samp(a, b, alternative="two-sided", method="auto")
        statistic = float(result.statistic)
        p_value = float(result.pvalue)
    except Exception:
        statistic = None
        p_value = None

    return RankComparison(int(len(a)), int(len(b)), statistic, p_value, method)


def compare_residual_shift(
    x_a_values: np.ndarray | list[float],
    y_a_values: np.ndarray | list[float],
    x_b_values: np.ndarray | list[float],
    y_b_values: np.ndarray | list[float],
    baseline_a_values: np.ndarray | list[float] | None = None,
    baseline_b_values: np.ndarray | list[float] | None = None,
    baseline: str = "shared linear trend",
) -> ResidualComparison:
    x_a, y_a, baseline_a, _ = _finite_xy_baseline(x_a_values, y_a_values, baseline_a_values)
    x_b, y_b, baseline_b, _ = _finite_xy_baseline(x_b_values, y_b_values, baseline_b_values)
    if len(x_a) == 0 or len(x_b) == 0:
        return ResidualComparison(len(x_a), len(x_b), None, None, None, None, None, baseline)

    if baseline_a is not None and baseline_b is not None:
        residual_a = y_a - baseline_a
        residual_b = y_b - baseline_b
        residual_t = compare_t_test(residual_a, residual_b)
        residual_rank = compare_mann_whitney(residual_a, residual_b)
        mean_a = float(np.mean(residual_a))
        mean_b = float(np.mean(residual_b))
        return ResidualComparison(
            count_a=int(len(residual_a)),
            count_b=int(len(residual_b)),
            mean_residual_a=mean_a,
            mean_residual_b=mean_b,
            mean_residual_difference=float(mean_a - mean_b),
            residual_welch_p_value=residual_t.p_value,
            residual_mann_whitney_p_value=residual_rank.p_value,
            baseline=baseline,
        )

    pooled_x = np.concatenate([x_a, x_b])
    pooled_y = np.concatenate([y_a, y_b])
    if len(pooled_x) < 3 or float(np.std(pooled_x, ddof=1)) == 0:
        return ResidualComparison(len(x_a), len(x_b), None, None, None, None, None, baseline)

    slope, intercept, _ = _linear_fit(pooled_x, pooled_y)
    residual_a = y_a - (slope * x_a + intercept)
    residual_b = y_b - (slope * x_b + intercept)
    residual_t = compare_t_test(residual_a, residual_b)
    residual_rank = compare_mann_whitney(residual_a, residual_b)
    mean_a = float(np.mean(residual_a))
    mean_b = float(np.mean(residual_b))

    return ResidualComparison(
        count_a=int(len(residual_a)),
        count_b=int(len(residual_b)),
        mean_residual_a=mean_a,
        mean_residual_b=mean_b,
        mean_residual_difference=float(mean_a - mean_b),
        residual_welch_p_value=residual_t.p_value,
        residual_mann_whitney_p_value=residual_rank.p_value,
        baseline=baseline,
    )


def compare_paired_t_test(
    series_a: np.ndarray | list[float],
    series_b: np.ndarray | list[float],
) -> PairedTTestComparison:
    a = np.asarray(series_a, dtype=float)
    b = np.asarray(series_b, dtype=float)
    finite_mask = np.isfinite(a) & np.isfinite(b)
    a = a[finite_mask]
    b = b[finite_mask]
    differences = a - b
    method = "paired t-test on matched points"
    count = int(len(differences))
    if count == 0:
        return PairedTTestComparison(0, None, None, None, None, None, None, method)

    mean_difference = float(np.mean(differences))
    mean_absolute_difference = float(np.mean(np.abs(differences)))
    difference_standard_deviation = float(np.std(differences, ddof=1)) if count >= 2 else 0.0
    if count < 2:
        return PairedTTestComparison(
            count,
            mean_difference,
            mean_absolute_difference,
            difference_standard_deviation,
            None,
            None,
            None,
            method,
        )

    t_statistic = None
    p_value = None
    sign_p_value = None
    nonzero = differences[differences != 0]
    # An absolute tolerance would change the result after a change of units.
    if difference_standard_deviation <= 8 * np.finfo(float).eps * abs(mean_difference) or np.ptp(differences) == 0.0:
        if mean_difference == 0.0:
            t_statistic = 0.0
            p_value = 1.0
        else:
            t_statistic = float("inf") if mean_difference > 0 else float("-inf")
            p_value = 0.0
        try:
            from scipy import stats

            positive_count = int(np.sum(nonzero > 0))
            if len(nonzero) > 0:
                sign_result = stats.binomtest(positive_count, n=int(len(nonzero)), p=0.5, alternative="two-sided")
                sign_p_value = float(sign_result.pvalue)
        except Exception:
            sign_p_value = None
        return PairedTTestComparison(
            count=count,
            mean_difference=mean_difference,
            mean_absolute_difference=mean_absolute_difference,
            difference_standard_deviation=difference_standard_deviation,
            t_statistic=t_statistic,
            p_value=p_value,
            sign_p_value=sign_p_value,
            method=method,
        )

    try:
        from scipy import stats

        t_result = stats.ttest_rel(a, b, nan_policy="omit")
        if np.isfinite(t_result.statistic):
            t_statistic = float(t_result.statistic)
        if np.isfinite(t_result.pvalue):
            p_value = float(t_result.pvalue)

        positive_count = int(np.sum(nonzero > 0))
        if len(nonzero) > 0:
            sign_result = stats.binomtest(positive_count, n=int(len(nonzero)), p=0.5, alternative="two-sided")
            sign_p_value = float(sign_result.pvalue)
    except Exception:
        denominator = difference_standard_deviation / float(np.sqrt(count))
        if denominator > 0:
            t_statistic = float(mean_difference / denominator)

    return PairedTTestComparison(
        count=count,
        mean_difference=mean_difference,
        mean_absolute_difference=mean_absolute_difference,
        difference_standard_deviation=difference_standard_deviation,
        t_statistic=t_statistic,
        p_value=p_value,
        sign_p_value=sign_p_value,
        method=method,
    )


def detect_outliers(
    values: np.ndarray | list[float],
    method: str = "Residual 1.5 IQR",
) -> OutlierDetection:
    y_original = np.asarray(values, dtype=float)
    y = _finite_values(y_original)
    outlier_mask = np.zeros(y_original.shape, dtype=bool)
    scores = np.full(y_original.shape, np.nan, dtype=float)
    finite_mask = np.isfinite(y_original)
    coerced_method = _coerce_method(method)

    if len(y) < 3:
        return OutlierDetection(coerced_method, outlier_mask, None, None, scores)

    if method == "1.5 IQR":
        q1, q3 = np.percentile(y, [25, 75])
        iqr = float(q3 - q1)
        if iqr <= 0:
            return OutlierDetection(coerced_method, outlier_mask, None, None, scores)
        lower = float(q1 - 1.5 * iqr)
        upper = float(q3 + 1.5 * iqr)
        outlier_mask[finite_mask] = (y < lower) | (y > upper)
        scores[finite_mask] = (y - float(np.median(y))) / iqr
        return OutlierDetection(coerced_method, outlier_mask, lower, upper, scores)

    if method == "3 z-score":
        mean = float(np.mean(y))
        standard_deviation = float(np.std(y, ddof=1))
        if standard_deviation <= 0:
            return OutlierDetection(coerced_method, outlier_mask, None, None, scores)
        z_scores = (y - mean) / standard_deviation
        outlier_mask[finite_mask] = np.abs(z_scores) > 3.0
        scores[finite_mask] = z_scores
        return OutlierDetection(coerced_method, outlier_mask, -3.0, 3.0, scores)

    if method == "Modified z-score":
        median = float(np.median(y))
        mad = float(np.median(np.abs(y - median)))
        if mad <= 0:
            return OutlierDetection(coerced_method, outlier_mask, None, None, scores)
        modified_z_scores = 0.6745 * (y - median) / mad
        outlier_mask[finite_mask] = np.abs(modified_z_scores) > 3.5
        scores[finite_mask] = modified_z_scores
        return OutlierDetection(coerced_method, outlier_mask, -3.5, 3.5, scores)

    x = np.arange(len(y_original), dtype=float)
    return detect_xy_outliers(x, y_original, coerced_method)


def detect_xy_outliers(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    method: OutlierMethod = "Residual 1.5 IQR",
    baseline_y_values: np.ndarray | list[float] | None = None,
    iqr_multiplier: float = 1.5,
) -> OutlierDetection:
    x_original = np.asarray(x_values, dtype=float)
    y_original = np.asarray(y_values, dtype=float)
    x, y, baseline, finite_mask = _finite_xy_baseline(x_original, y_original, baseline_y_values)
    outlier_mask = np.zeros(y_original.shape, dtype=bool)
    scores = np.full(y_original.shape, np.nan, dtype=float)

    if len(x) < 4:
        return OutlierDetection(method, outlier_mask, None, None, scores)

    if method == "Mahalanobis 97.5%":
        xy = np.column_stack([x, y])
        covariance = np.cov(xy, rowvar=False)
        try:
            inverse_covariance = np.linalg.pinv(covariance)
        except np.linalg.LinAlgError:
            return OutlierDetection(method, outlier_mask, None, None, scores)
        centered = xy - np.mean(xy, axis=0)
        distances_squared = np.einsum("ij,jk,ik->i", centered, inverse_covariance, centered)
        threshold = 7.377758908227871
        try:
            from scipy.stats import chi2

            threshold = float(chi2.ppf(0.975, df=2))
        except Exception:
            pass
        scores[finite_mask] = distances_squared
        outlier_mask[finite_mask] = distances_squared > threshold
        return OutlierDetection(method, outlier_mask, None, threshold, scores)

    if baseline is None:
        _, _, y_fit = _linear_fit(x, y)
    else:
        y_fit = baseline
    residuals = y - y_fit

    if method == "Cook's distance":
        n = len(x)
        p = 2
        x_centered = x - np.mean(x)
        leverage = (1.0 / n) + (x_centered**2 / (np.sum(x_centered**2) + 1e-12))
        mse = float(np.sum(residuals**2) / max(n - p, 1))
        cooks = (residuals**2 / (p * max(mse, 1e-12))) * (leverage / np.maximum((1 - leverage) ** 2, 1e-12))
        threshold = 4.0 / n
        scores[finite_mask] = cooks
        outlier_mask[finite_mask] = cooks > threshold
        return OutlierDetection(method, outlier_mask, None, threshold, scores)

    if method == "Residual 3 z-score":
        residual_sd = float(np.std(residuals, ddof=1))
        if residual_sd <= 0:
            return OutlierDetection(method, outlier_mask, None, None, scores)
        residual_z = residuals / residual_sd
        scores[finite_mask] = residual_z
        outlier_mask[finite_mask] = np.abs(residual_z) > 3.0
        return OutlierDetection(method, outlier_mask, -3.0, 3.0, scores)

    q1, q3 = np.percentile(residuals, [25, 75])
    iqr = float(q3 - q1)
    if iqr <= 0:
        return OutlierDetection(method, outlier_mask, None, None, scores)
    multiplier = max(0.1, float(iqr_multiplier))
    lower = float(q1 - multiplier * iqr)
    upper = float(q3 + multiplier * iqr)
    outlier_mask[finite_mask] = (residuals < lower) | (residuals > upper)
    scores[finite_mask] = (residuals - float(np.median(residuals))) / iqr
    return OutlierDetection(method, outlier_mask, lower, upper, scores)


def trend_band(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    spread: Literal["residual_sd", "residual_sem", "residual_95"],
    baseline_y_values: np.ndarray | list[float] | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    x, y, baseline, _ = _finite_xy_baseline(x_values, y_values, baseline_y_values)
    if len(x) < 3:
        return None
    if baseline is None:
        slope, intercept, y_fit = _linear_fit(x, y)
    else:
        y_fit = baseline
    residuals = y - y_fit
    if spread == "residual_sem":
        band = float(np.std(residuals, ddof=1)) / float(np.sqrt(len(residuals)))
    elif spread == "residual_95":
        band = 1.96 * float(np.std(residuals, ddof=1))
    else:
        band = float(np.std(residuals, ddof=1))
    order = np.argsort(x)
    x_sorted = x[order]
    y_trend = (slope * x_sorted + intercept) if baseline is None else baseline[order]
    return x_sorted, y_trend - band, y_trend + band


def _coerce_method(method: str) -> OutlierMethod:
    aliases = {
        "1.5 IQR": "Residual 1.5 IQR",
        "3 z-score": "Residual 3 z-score",
        "Modified z-score": "Residual 3 z-score",
    }
    coerced = aliases.get(method, method)
    if coerced in {"Residual 1.5 IQR", "Residual 3 z-score", "Mahalanobis 97.5%", "Cook's distance"}:
        return coerced  # type: ignore[return-value]
    return "Residual 1.5 IQR"
