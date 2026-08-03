from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Literal

import numpy as np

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
    edge_holdout_rmse_ratio: float
    n_train_median: float
    unstable: bool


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
    return fourier_design_matrix(np.asarray(x, dtype=float), terms) @ fit.params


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
    condition_number = float(np.linalg.cond(design))
    params, *_ = np.linalg.lstsq(design, y, rcond=None)
    return ModelFit(params, len(params), condition_number > 1e8)


def fourier_design_matrix(x: np.ndarray, terms: int) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    span = float(np.max(x) - np.min(x)) or 1.0
    phase = 2 * np.pi * (x - float(np.min(x))) / span
    columns = [np.ones_like(x)]

    for term in range(1, terms + 1):
        columns.append(np.sin(term * phase))
        columns.append(np.cos(term * phase))

    return np.column_stack(columns)


def validation_splits(n_points: int, random_state: int = 0) -> list[tuple[np.ndarray, np.ndarray]]:
    indices = np.arange(n_points)
    splits: list[tuple[np.ndarray, np.ndarray]] = []

    if n_points < 8:
        for idx in indices:
            train = indices[indices != idx]
            validation = np.array([idx])
            if len(train) >= 3:
                splits.append((train, validation))
        return splits

    rng = np.random.default_rng(random_state)
    repeats = 5 if n_points < 40 else 4
    validation_size = max(2, int(round(n_points * 0.25)))

    for _ in range(repeats):
        shuffled = rng.permutation(indices)
        validation = np.sort(shuffled[:validation_size])
        train = np.sort(shuffled[validation_size:])
        if len(train) >= 3 and len(validation) >= 2:
            splits.append((train, validation))

    if n_points >= 16:
        k = 5 if n_points >= 25 else 4
        for fold in range(k):
            validation = indices[indices % k == fold]
            train = indices[indices % k != fold]
            if len(train) >= 3 and len(validation) >= 2:
                splits.append((train, validation))

    edge_count = max(1, min(4, n_points // 6))
    edge_validation = np.r_[indices[:edge_count], indices[-edge_count:]]
    edge_train = np.setdiff1d(indices, edge_validation, assume_unique=True)
    if len(edge_train) >= 3 and len(edge_validation) >= 2:
        splits.append((edge_train, edge_validation))

    return splits


def _iqr(values: list[float]) -> float:
    if not values:
        return float("inf")
    return float(np.percentile(values, 75) - np.percentile(values, 25))


def validation_summary(
    model: OverfitModel,
    x: np.ndarray,
    y: np.ndarray,
    complexity: int,
    random_state: int = 0,
) -> ValidationSummary:
    train_rmses: list[float] = []
    validation_rmses: list[float] = []
    validation_ratios: list[float] = []
    n_train_values: list[int] = []
    poorly_conditioned_count = 0
    splits = validation_splits(len(x), random_state=random_state)

    if not splits:
        return ValidationSummary(
            train_rmse_median=float("inf"),
            validation_rmse_median=float("inf"),
            validation_ratio_median=float("inf"),
            validation_ratio_iqr=float("inf"),
            edge_holdout_rmse_ratio=float("inf"),
            n_train_median=0.0,
            unstable=True,
        )

    edge_holdout_rmse_ratio = float("inf")

    for split_index, (train_indices, validation_indices) in enumerate(splits):
        split_complexity = clamp_complexity(model, complexity, len(train_indices))
        try:
            fit = fit_model(model, x[train_indices], y[train_indices], split_complexity)
        except (np.linalg.LinAlgError, ValueError):
            poorly_conditioned_count += 1
            continue

        y_train_pred = predict_model(model, fit, x[train_indices])
        y_validation_pred = predict_model(model, fit, x[validation_indices])
        train_rmse = rmse(y[train_indices], y_train_pred)
        validation_rmse = rmse(y[validation_indices], y_validation_pred)
        ratio = validation_rmse / (train_rmse + 1e-9)

        train_rmses.append(train_rmse)
        validation_rmses.append(validation_rmse)
        validation_ratios.append(ratio)
        n_train_values.append(len(train_indices))
        poorly_conditioned_count += int(fit.poorly_conditioned)

        if split_index == len(splits) - 1:
            edge_holdout_rmse_ratio = ratio

    if not validation_ratios:
        return ValidationSummary(
            train_rmse_median=float("inf"),
            validation_rmse_median=float("inf"),
            validation_ratio_median=float("inf"),
            validation_ratio_iqr=float("inf"),
            edge_holdout_rmse_ratio=float("inf"),
            n_train_median=0.0,
            unstable=True,
        )

    ratio_iqr = _iqr(validation_ratios)
    unstable = (
        ratio_iqr > max(2.5, float(np.median(validation_ratios)) * 1.25)
        or poorly_conditioned_count > len(splits) / 2
    )
    return ValidationSummary(
        train_rmse_median=float(np.median(train_rmses)),
        validation_rmse_median=float(np.median(validation_rmses)),
        validation_ratio_median=float(np.median(validation_ratios)),
        validation_ratio_iqr=ratio_iqr,
        edge_holdout_rmse_ratio=edge_holdout_rmse_ratio,
        n_train_median=float(np.median(n_train_values)),
        unstable=unstable,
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


def best_simpler_validation_rmse(
    model: OverfitModel,
    x: np.ndarray,
    y: np.ndarray,
    complexity: int,
    random_state: int = 0,
) -> float:
    if complexity - 1 < minimum_complexity(model):
        return float("inf")

    best_rmse = float("inf")
    if model == "Polynomial":
        candidates = range(minimum_complexity(model), min(3, complexity - 1) + 1)
    else:
        candidate_values = {
            1,
            2,
            3,
            4,
            max(1, complexity // 2),
            max(1, complexity - 2),
            max(1, complexity - 1),
        }
        candidates = sorted(
            candidate
            for candidate in candidate_values
            if minimum_complexity(model) <= candidate < complexity
        )

    for baseline_complexity in candidates:
        baseline_complexity = clamp_complexity(model, baseline_complexity, len(x))
        summary = validation_summary(model, x, y, baseline_complexity, random_state=random_state)
        best_rmse = min(best_rmse, summary.validation_rmse_median)

    return best_rmse


def best_more_complex_validation_rmse(
    model: OverfitModel,
    x: np.ndarray,
    y: np.ndarray,
    complexity: int,
    random_state: int = 0,
) -> float:
    max_complexity = clamp_complexity(model, complexity + 4, len(x))
    if complexity + 1 > max_complexity:
        return float("inf")

    if model == "Polynomial":
        candidates = range(complexity + 1, max_complexity + 1)
    else:
        candidate_values = {
            complexity + 1,
            complexity + 2,
            min(max_complexity, max(complexity + 1, complexity * 2)),
        }
        candidates = sorted(
            candidate
            for candidate in candidate_values
            if complexity < candidate <= max_complexity
        )

    best_rmse = float("inf")
    for candidate_complexity in candidates:
        candidate_complexity = clamp_complexity(model, candidate_complexity, len(x))
        summary = validation_summary(model, x, y, candidate_complexity, random_state=random_state)
        best_rmse = min(best_rmse, summary.validation_rmse_median)

    return best_rmse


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

    if len(x) < 3:
        return None

    requested_complexity = clamp_complexity(overfit_model, complexity, len(x))
    reasons: list[str] = []

    try:
        full_fit = fit_model(overfit_model, x, y, requested_complexity)
    except (np.linalg.LinAlgError, ValueError):
        return None

    validation = validation_summary(
        overfit_model,
        x,
        y,
        requested_complexity,
        random_state=random_state,
    )
    y_fit = predict_model(overfit_model, full_fit, x)
    chosen_rmse = rmse(y, y_fit)
    baseline_rmse = best_simpler_validation_rmse(
        overfit_model,
        x,
        y,
        requested_complexity,
        random_state=random_state,
    )
    more_complex_rmse = best_more_complex_validation_rmse(
        overfit_model,
        x,
        y,
        requested_complexity,
        random_state=random_state,
    )
    baseline_rmse_ratio = validation.validation_rmse_median / (baseline_rmse + 1e-9)
    more_complex_rmse_ratio = validation.validation_rmse_median / (more_complex_rmse + 1e-9)
    chosen_rmse_ratio = chosen_rmse / (baseline_rmse + 1e-9)
    fit_rmse_ratio = chosen_rmse / max(float(np.ptp(y)), 1e-9)
    n_train = max(validation.n_train_median, 1.0)
    parameters_per_point = full_fit.n_parameters / n_train
    wiggliness, turning_points, max_slope_change = curve_shape_features(overfit_model, x, full_fit)
    unique_count = len(np.unique(x))
    duplicate_x_fraction = 1.0 - unique_count / len(x)
    spacing_cv = _spacing_cv(x)
    noise_ratio = _noise_ratio(y)
    poorly_conditioned = full_fit.poorly_conditioned or validation.unstable

    if len(x) < 8:
        reasons.append("dataset is very small, so validation evidence is weak")
    if duplicate_x_fraction > 0.1:
        reasons.append("repeated x-values reduce validation reliability")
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
        train_rmse_median=validation.train_rmse_median,
        validation_rmse_median=validation.validation_rmse_median,
        validation_ratio_median=validation.validation_ratio_median,
        validation_ratio_iqr=validation.validation_ratio_iqr,
        edge_holdout_rmse_ratio=validation.edge_holdout_rmse_ratio,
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
    )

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
    )


def feature_order_matches(vector: np.ndarray) -> bool:
    return vector.shape == (len(FEATURE_NAMES),) and np.all(np.isfinite(vector))
