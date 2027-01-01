from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Literal

import numpy as np
from figurecheck.core.fitting import _fourier_design_matrix as fourier_design_matrix

try:
    from numpy.exceptions import RankWarning
except ImportError:  # pragma: no cover - older NumPy compatibility
    from numpy import RankWarning


OverfitModel = Literal["Polynomial", "Fourier"]
RISKY_OVERFIT_MODELS: frozenset[str] = frozenset({"Polynomial", "Fourier"})
MODEL_CODES: dict[OverfitModel, int] = {"Polynomial": 0, "Fourier": 1}

FEATURE_NAMES = [
    "model_code",
    "n_points",
    "n_train_median",
    "complexity",
    "n_parameters",
    "parameters_per_point",
    "train_rmse_median",
    "validation_rmse_median",
    "validation_ratio_median",
    "validation_ratio_iqr",
    "edge_holdout_rmse_ratio",
    "baseline_rmse_ratio",
    "more_complex_rmse_ratio",
    "chosen_rmse_ratio",
    "fit_rmse_ratio",
    "wiggliness",
    "turning_points",
    "max_slope_change",
    "poorly_conditioned",
    "duplicate_x_fraction",
    "spacing_cv",
    "noise_ratio",
    "simpler_win_fraction",
    "richer_win_fraction",
    "residual_lag",
]


@dataclass(frozen=True)
class ModelFit:
    params: np.ndarray
    n_parameters: int
    poorly_conditioned: bool
    x_center: float = 0.0
    x_half_range: float = 1.0


@dataclass(frozen=True)
class ValidationSummary:
    train_rmse_median: float
    validation_rmse_median: float
    validation_ratio_median: float
    validation_ratio_iqr: float
    edge_holdout_rmse_ratio: float | None
    n_train_median: float
    unstable: bool
    folds: int
    simpler: Alternative | None
    richer: Alternative | None


@dataclass(frozen=True)
class FeatureExtractionResult:
    model: OverfitModel
    complexity: int
    feature_vector: np.ndarray
    fit: ModelFit
    validation: ValidationSummary
    baseline_rmse_ratio: float
    more_complex_rmse_ratio: float
    chosen_rmse_ratio: float
    fit_rmse_ratio: float
    parameters_per_point: float
    wiggliness: float
    turning_points: int
    max_slope_change: float
    poorly_conditioned: bool
    duplicate_x_fraction: float
    spacing_cv: float
    noise_ratio: float
    reasons: tuple[str, ...]
    residual_lag: float
    endpoint_gap: float


def sanitize_xy(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    finite = np.isfinite(x) & np.isfinite(y)
    x = x[finite]
    y = y[finite]

    if len(x) == 0:
        return x, y

    order = np.argsort(x, kind="mergesort")
    return x[order], y[order]


def minimum_complexity(model: OverfitModel) -> int:
    return 2 if model == "Polynomial" else 1


def clamp_complexity(model: OverfitModel, complexity: int, n_points: int) -> int:
    complexity = int(max(minimum_complexity(model), complexity))

    if model == "Polynomial":
        return min(complexity, max(1, n_points - 1))

    max_terms = max(1, (n_points - 2) // 2)
    return min(complexity, max_terms)


def n_parameters_for_model(model: OverfitModel, complexity: int) -> int:
    if model == "Polynomial":
        return complexity + 1
    return 2 * complexity + 1


def order_limit(model: OverfitModel, points: int) -> int:
    # Bound the design and QR work arrays even for a 500,000-row sheet.
    columns = 2_000_000 // max(points, 1)
    return min(40, columns - 1) if model == "Polynomial" else min(25, (columns - 1) // 2)


def rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def normalize_x_for_polynomial(x: np.ndarray) -> tuple[np.ndarray, float, float]:
    center = float(np.median(x))
    half_range = float(max(np.max(np.abs(x - center)), 1e-9))
    return (x - center) / half_range, center, half_range


def _scaled_x(x: np.ndarray, fit: ModelFit) -> np.ndarray:
    return (x - fit.x_center) / fit.x_half_range


def fit_model(model: OverfitModel, x: np.ndarray, y: np.ndarray, complexity: int) -> ModelFit:
    if model == "Polynomial":
        return fit_polynomial(x, y, complexity)
    return fit_fourier(x, y, complexity)


def predict_model(model: OverfitModel, fit: ModelFit, x: np.ndarray) -> np.ndarray:
    if model == "Polynomial":
        return np.polyval(fit.params, _scaled_x(np.asarray(x, dtype=float), fit))

    terms = int((len(fit.params) - 1) / 2)
    return fourier_design_matrix(x, terms, fit.x_center, fit.x_half_range) @ fit.params


def fit_polynomial(x: np.ndarray, y: np.ndarray, degree: int) -> ModelFit:
    degree = clamp_complexity("Polynomial", degree, len(x))
    x_scaled, center, half_range = normalize_x_for_polynomial(x)
    poorly_conditioned = False

    with warnings.catch_warnings(record=True) as caught_warnings:
        warnings.simplefilter("always", RankWarning)
        coeffs = np.polyfit(x_scaled, y, deg=degree)

        for warning in caught_warnings:
            if issubclass(warning.category, RankWarning):
                poorly_conditioned = True

    return ModelFit(coeffs, degree + 1, poorly_conditioned, center, half_range)


def fit_fourier(x: np.ndarray, y: np.ndarray, terms: int) -> ModelFit:
    terms = clamp_complexity("Fourier", terms, len(x))
    design = fourier_design_matrix(x, terms)
    params, _, rank, s = np.linalg.lstsq(design, y, rcond=None)
    unstable = rank != len(params) or s[-1] <= s[0] * 1e-8
    return ModelFit(params, len(params), bool(unstable), float(x.min()), float(np.ptp(x)) or 1.)


def validation_splits(x: np.ndarray, random_state: int = 0):
    """Hold out whole X groups. Test endpoints separately from ordinary prediction."""
    _, groups = np.unique(x, return_inverse=True)
    count = int(groups.max()) + 1
    if count < 8:
        return [], None

    def split(test):
        mask = np.isin(groups, test)
        return np.flatnonzero(~mask), np.flatnonzero(mask)

    rng = np.random.default_rng(random_state)
    folds = [split(test) for _ in range(2) for test in np.array_split(rng.permutation(count), 5)]
    edge = min(4, max(1, count // 8))
    return folds, split(np.r_[:edge, count - edge:count])


@dataclass(frozen=True)
class Alternative:
    complexity: int
    error: float
    wins: int


def _fold_errors(design, y, split, columns):
    """One QR decomposition evaluates every nested model on the same held-out rows."""
    train, test = split
    q, r = np.linalg.qr(design[train], mode="reduced")
    if r.shape[0] < r.shape[1]:
        raise ValueError("Not enough training points")
    # The leading columns of Q are the bases of the lower-order models.
    # Skip numerically singular orders without discarding stable smaller ones.
    pivots = np.abs(np.diag(r))
    bad = np.flatnonzero(pivots < 1e-10 * pivots[0])
    rank = int(bad[0]) if bad.size else len(pivots)
    projection = q[:, :rank].T @ y[train]
    increments = np.linalg.solve(r[:rank, :rank], np.diag(projection))
    held = np.cumsum(design[test, :rank] @ increments, axis=1)
    fitted = np.cumsum(q[:, :rank] * projection, axis=1)

    def errors(actual, predictions):
        scores = np.full(len(columns), np.nan)
        valid = columns <= rank
        residuals = actual[:, None] - predictions[:, columns[valid] - 1]
        scores[valid] = np.sqrt(np.mean(residuals ** 2, axis=0))
        return scores

    return errors(y[train], fitted), errors(y[test], held)


def _validation_curve(model, x, y, complexity, random_state):
    folds, edges = validation_splits(x, random_state)
    if not folds:
        return None
    # A Fourier cycle shares its first and last phase. Keep the plotted period
    # fixed, including when a test fold contains either endpoint.
    count = len(np.unique(x))
    available = count - (count + 4) // 5 - int(model == "Fourier")
    max_order = (available - 1) // (1 if model == "Polynomial" else 2)
    limit = min(max_order, max(6, complexity + 4), order_limit(model, len(x)))
    if complexity > limit:
        return None
    orders = np.arange(1, limit + 1)
    if model == "Polynomial":
        scaled = 2 * (x - x.min()) / np.ptp(x) - 1
        design = np.polynomial.chebyshev.chebvander(scaled, limit)
        columns = orders + 1
    else:
        design = fourier_design_matrix(x, limit)
        columns = 2 * orders + 1

    # Normalize for unit-invariant comparisons, then return errors in Y units.
    scale = float(np.ptp(y))
    target = (y - y.mean()) / scale
    i = complexity - 1
    scores = np.asarray([_fold_errors(design, target, fold, columns) for fold in folds])
    train, test = scores[:, 0, i], scores[:, 1, :]
    chosen = test[:, i]
    if not np.isfinite(chosen).all():
        return None
    floor = 1e-10
    ratios = chosen / np.maximum(floor, train)
    median_ratio = float(np.median(ratios))
    spread = float(np.ptp(np.percentile(ratios, [25, 75])))
    edge_ratio = None
    if len(edges[0]) >= columns[i]:
        a, b = _fold_errors(design[:, :columns[i]], target, edges, columns[:i+1])
        if np.isfinite(b[i]):
            edge_ratio = float(b[i] / max(floor, a[i]))

    def best(mask):
        eligible = np.flatnonzero(mask & np.isfinite(test).all(axis=0))
        if not eligible.size:
            return None
        medians = np.median(test[:, eligible], axis=0)
        # Prefer the least complex candidate within 5% of the minimum.
        j = eligible[np.flatnonzero(medians <= 1.05 * medians.min() + floor)[0]]
        wins = np.count_nonzero(test[:, j] + floor < chosen)
        return Alternative(int(orders[j]), float(np.median(test[:, j]) * scale), int(wins))

    return ValidationSummary(
        train_rmse_median=float(np.median(train) * scale),
        validation_rmse_median=float(np.median(chosen) * scale),
        validation_ratio_median=median_ratio,
        validation_ratio_iqr=spread,
        edge_holdout_rmse_ratio=edge_ratio,
        n_train_median=float(np.median([len(a) for a, _ in folds])),
        unstable=spread > max(2.5, median_ratio * 1.25),
        folds=len(folds),
        simpler=best(orders < complexity),
        richer=best(orders > complexity),
    )


def count_turning_points(x_grid: np.ndarray, y_grid: np.ndarray) -> int:
    slope = np.gradient(y_grid, x_grid)
    slope[np.abs(slope) < 1e-8] = 0
    signs = np.sign(slope)
    nonzero_signs = signs[signs != 0]

    if len(nonzero_signs) < 2:
        return 0

    return int(np.sum(nonzero_signs[1:] != nonzero_signs[:-1]))


def curve_shape_features(
    model: OverfitModel,
    x: np.ndarray,
    fit: ModelFit,
) -> tuple[float, int, float]:
    x_grid = np.linspace(float(np.min(x)), float(np.max(x)), 300)
    y_grid = predict_model(model, fit, x_grid)
    y_scale = max(float(np.ptp(y_grid)), 1e-9)
    x_scale = max(float(np.ptp(x_grid)), 1e-9)
    slope = np.gradient(y_grid, x_grid)
    second_derivative = np.gradient(slope, x_grid)

    wiggliness = float(np.mean(np.abs(second_derivative)) * x_scale**2 / y_scale)
    max_slope_change = float(np.max(np.abs(second_derivative)) * x_scale**2 / y_scale)
    turning_points = count_turning_points(x_grid, y_grid)
    return wiggliness, turning_points, max_slope_change




def _spacing_cv(x: np.ndarray) -> float:
    unique_x = np.unique(x)
    if len(unique_x) < 3:
        return float("inf")
    spacing = np.diff(unique_x)
    return float(np.std(spacing) / (np.mean(spacing) + 1e-9))


def _noise_ratio(y: np.ndarray) -> float:
    if len(y) < 4:
        return float("inf")
    y_range = max(float(np.ptp(y)), 1e-9)
    local_noise = float(np.median(np.abs(np.diff(y)))) / 0.6745
    return local_noise / y_range


def feature_vector(
    *,
    model: OverfitModel,
    n_points: int,
    n_train_median: float,
    complexity: int,
    n_parameters: int,
    parameters_per_point: float,
    train_rmse_median: float,
    validation_rmse_median: float,
    validation_ratio_median: float,
    validation_ratio_iqr: float,
    edge_holdout_rmse_ratio: float,
    baseline_rmse_ratio: float,
    more_complex_rmse_ratio: float,
    chosen_rmse_ratio: float,
    fit_rmse_ratio: float,
    wiggliness: float,
    turning_points: int,
    max_slope_change: float,
    poorly_conditioned: bool,
    duplicate_x_fraction: float,
    spacing_cv: float,
    noise_ratio: float,
    simpler_win_fraction: float,
    richer_win_fraction: float,
    residual_lag: float,
) -> np.ndarray:
    return np.array(
        [
            MODEL_CODES[model],
            n_points,
            n_train_median,
            complexity,
            n_parameters,
            parameters_per_point,
            train_rmse_median,
            validation_rmse_median,
            validation_ratio_median,
            validation_ratio_iqr,
            edge_holdout_rmse_ratio,
            baseline_rmse_ratio,
            more_complex_rmse_ratio,
            chosen_rmse_ratio,
            fit_rmse_ratio,
            wiggliness,
            turning_points,
            max_slope_change,
            int(poorly_conditioned),
            duplicate_x_fraction,
            spacing_cv,
            noise_ratio,
            simpler_win_fraction,
            richer_win_fraction,
            residual_lag,
        ],
        dtype=float,
    )


def extract_overfitting_features(
    x_values: np.ndarray | list[float],
    y_values: np.ndarray | list[float],
    model: str,
    complexity: int,
    random_state: int = 0,
) -> FeatureExtractionResult | None:
    if model not in RISKY_OVERFIT_MODELS:
        return None

    overfit_model: OverfitModel = "Fourier" if model == "Fourier" else "Polynomial"
    x, y = sanitize_xy(x_values, y_values)

    if len(x) < 8 or len(np.unique(x)) < 8 or np.ptp(y) == 0:
        return None

    requested_complexity = max(minimum_complexity(overfit_model), int(complexity))
    reasons: list[str] = []

    try:
        validation = _validation_curve(overfit_model, x, y, requested_complexity, random_state)
        if validation is None:
            return None
        full_fit = fit_model(overfit_model, x, y, requested_complexity)
    except (np.linalg.LinAlgError, ValueError):
        return None

    y_fit = predict_model(overfit_model, full_fit, x)
    residuals = y - y_fit
    chosen_rmse = rmse(y, y_fit)
    scale = float(np.ptp(y))
    floor = scale * 1e-10
    residual_lag = 0.0
    if chosen_rmse > floor:
        _, groups = np.unique(x, return_inverse=True)
        errors = np.bincount(groups, weights=residuals / scale) / np.bincount(groups)
        residual_lag = float(errors[:-1] @ errors[1:] / max(errors @ errors, 1.e-20))
    simpler, richer = validation.simpler, validation.richer
    baseline_rmse = max(simpler.error, floor) if simpler else float("inf")
    more_complex_rmse = max(richer.error, floor) if richer else float("inf")
    baseline_rmse_ratio = validation.validation_rmse_median / baseline_rmse
    more_complex_rmse_ratio = validation.validation_rmse_median / more_complex_rmse
    chosen_rmse_ratio = chosen_rmse / baseline_rmse
    fit_rmse_ratio = chosen_rmse / scale
    n_train = max(validation.n_train_median, 1.0)
    parameters_per_point = full_fit.n_parameters / n_train
    wiggliness, turning_points, max_slope_change = curve_shape_features(overfit_model, x, full_fit)
    unique_count = len(np.unique(x))
    duplicate_x_fraction = 1.0 - unique_count / len(x)
    spacing_cv = _spacing_cv(x)
    noise_ratio = _noise_ratio(y)
    poorly_conditioned = full_fit.poorly_conditioned or validation.unstable

    if duplicate_x_fraction > 0.1:
        reasons.append("repeated X values were held out together")
    if validation.unstable:
        reasons.append("validation splits disagree strongly")
    if full_fit.poorly_conditioned:
        reasons.append("the fit is numerically poorly conditioned")

    vector = feature_vector(
        model=overfit_model,
        n_points=len(x),
        n_train_median=n_train,
        complexity=requested_complexity,
        n_parameters=full_fit.n_parameters,
        parameters_per_point=parameters_per_point,
        train_rmse_median=validation.train_rmse_median / scale,
        validation_rmse_median=validation.validation_rmse_median / scale,
        validation_ratio_median=validation.validation_ratio_median,
        validation_ratio_iqr=validation.validation_ratio_iqr,
        edge_holdout_rmse_ratio=validation.edge_holdout_rmse_ratio or 0.0,
        baseline_rmse_ratio=baseline_rmse_ratio,
        more_complex_rmse_ratio=more_complex_rmse_ratio,
        chosen_rmse_ratio=chosen_rmse_ratio,
        fit_rmse_ratio=fit_rmse_ratio,
        wiggliness=wiggliness,
        turning_points=turning_points,
        max_slope_change=max_slope_change,
        poorly_conditioned=poorly_conditioned,
        duplicate_x_fraction=duplicate_x_fraction,
        spacing_cv=spacing_cv,
        noise_ratio=noise_ratio,
        simpler_win_fraction=simpler.wins / validation.folds if simpler else 0.,
        richer_win_fraction=richer.wins / validation.folds if richer else 0.,
        residual_lag=residual_lag,
    )
    if not np.isfinite(vector).all():
        return None

    return FeatureExtractionResult(
        model=overfit_model,
        complexity=requested_complexity,
        feature_vector=vector,
        fit=full_fit,
        validation=validation,
        baseline_rmse_ratio=baseline_rmse_ratio,
        more_complex_rmse_ratio=more_complex_rmse_ratio,
        chosen_rmse_ratio=chosen_rmse_ratio,
        fit_rmse_ratio=fit_rmse_ratio,
        parameters_per_point=parameters_per_point,
        wiggliness=wiggliness,
        turning_points=turning_points,
        max_slope_change=max_slope_change,
        poorly_conditioned=poorly_conditioned,
        duplicate_x_fraction=duplicate_x_fraction,
        spacing_cv=spacing_cv,
        noise_ratio=noise_ratio,
        reasons=tuple(reasons),
        residual_lag=residual_lag,
        endpoint_gap=float(abs(np.median(y[x == x[0]]) - np.median(y[x == x[-1]])) / scale),
    )


def feature_order_matches(vector: np.ndarray) -> bool:
    return vector.shape == (len(FEATURE_NAMES),) and np.all(np.isfinite(vector))
