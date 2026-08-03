from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from figurecheck.ml.overfitting_features import (
    OverfitModel,
    RISKY_OVERFIT_MODELS,
    clamp_complexity,
    extract_overfitting_features,
    fit_model,
    minimum_complexity,
    predict_model,
    rmse,
)

FIT_CLASS_LABELS = {"good": 0, "underfit": 1, "overfit": 2}
FIT_CLASS_NAMES = {value: key for key, value in FIT_CLASS_LABELS.items()}


@dataclass(frozen=True)
class SyntheticDataset:
    x: np.ndarray
    y_noisy: np.ndarray
    y_clean: np.ndarray
    noise_std: float
    function_type: str
    noise_level: str


def make_synthetic_dataset(rng: np.random.Generator) -> SyntheticDataset:
    size_bucket = str(rng.choice(["small", "medium", "large"], p=[0.28, 0.48, 0.24]))
    if size_bucket == "small":
        n_points = int(rng.integers(8, 18))
    elif size_bucket == "medium":
        n_points = int(rng.integers(18, 60))
    else:
        n_points = int(rng.integers(60, 140))

    spacing_type = str(rng.choice(["even", "uneven", "clustered", "repeated"], p=[0.35, 0.30, 0.25, 0.10]))
    if spacing_type == "even":
        x = np.linspace(0, 10, n_points)
    elif spacing_type == "uneven":
        x = np.sort(rng.uniform(0, 10, n_points))
    elif spacing_type == "clustered":
        centers = rng.choice(np.linspace(1, 9, 7), size=3, replace=False)
        x = np.concatenate(
            [rng.normal(center, rng.uniform(0.15, 0.55), size=max(2, n_points // 3)) for center in centers]
        )[:n_points]
        x = np.sort(np.clip(x, 0, 10))
    else:
        base = np.linspace(0, 10, max(3, int(n_points * 0.72)))
        repeated = rng.choice(base, size=n_points - len(base), replace=True)
        x = np.sort(np.r_[base, repeated])

    function_type = str(
        rng.choice(
            [
                "linear",
                "quadratic",
                "cubic",
                "logistic",
                "decay",
                "sine",
                "two_sine",
                "localized_peak",
                "edge_curve",
                "non_periodic_trend",
            ]
        )
    )
    y_clean = _clean_function(x, rng, function_type)
    y_range = max(float(np.ptp(y_clean)), 1.0)

    noise_level = str(rng.choice(["low", "medium", "high"], p=[0.35, 0.45, 0.20]))
    noise_scale = {
        "low": rng.uniform(0.01, 0.05),
        "medium": rng.uniform(0.05, 0.15),
        "high": rng.uniform(0.15, 0.35),
    }[noise_level]
    noise_std = float(noise_scale * y_range)

    if rng.random() < 0.35:
        hetero = 0.45 + 1.1 * (x - float(np.min(x))) / (float(np.ptp(x)) or 1.0)
        noise = rng.normal(0, noise_std * hetero, size=len(x))
    else:
        noise = rng.normal(0, noise_std, size=len(x))

    y_noisy = y_clean + noise

    if rng.random() < 0.18 and len(x) >= 10:
        outlier_count = max(1, len(x) // int(rng.integers(18, 45)))
        outlier_indices = rng.choice(np.arange(len(x)), size=outlier_count, replace=False)
        y_noisy[outlier_indices] += rng.normal(0, rng.uniform(2.5, 5.0) * noise_std, size=outlier_count)

    return SyntheticDataset(x, y_noisy, y_clean, noise_std, function_type, noise_level)


def _clean_function(x: np.ndarray, rng: np.random.Generator, function_type: str) -> np.ndarray:
    centered = x - np.mean(x)

    if function_type == "linear":
        return rng.uniform(-3, 3) * x + rng.uniform(-5, 5)
    if function_type == "quadratic":
        return rng.uniform(-0.5, 0.5) * x**2 + rng.uniform(-3, 3) * x + rng.uniform(-5, 5)
    if function_type == "cubic":
        return (
            rng.uniform(-0.08, 0.08) * centered**3
            + rng.uniform(-0.45, 0.45) * centered**2
            + rng.uniform(-3, 3) * centered
            + rng.uniform(-5, 5)
        )
    if function_type == "logistic":
        y = rng.uniform(8, 25) / (1 + np.exp(-rng.uniform(0.5, 1.4) * (x - rng.uniform(3, 7))))
        return y + rng.uniform(-5, 5)
    if function_type == "decay":
        return rng.uniform(4, 15) * np.exp(-rng.uniform(0.15, 0.65) * x) + rng.uniform(-4, 4)
    if function_type == "sine":
        return (
            rng.uniform(1, 5) * np.sin(rng.uniform(0.4, 1.8) * x + rng.uniform(0, 2 * np.pi))
            + rng.uniform(-3, 3)
        )
    if function_type == "two_sine":
        return (
            rng.uniform(1, 4) * np.sin(rng.uniform(0.4, 1.4) * x + rng.uniform(0, 2 * np.pi))
            + rng.uniform(0.3, 2.0) * np.sin(rng.uniform(1.3, 3.0) * x + rng.uniform(0, 2 * np.pi))
            + rng.uniform(-3, 3)
        )
    if function_type == "localized_peak":
        width = rng.uniform(0.5, 1.7)
        return rng.uniform(2, 10) * np.exp(-0.5 * ((x - rng.uniform(3, 7)) / width) ** 2) + rng.uniform(-2, 2)
    if function_type == "edge_curve":
        return rng.uniform(-0.04, 0.04) * centered**4 + rng.uniform(-0.4, 0.4) * centered**2 + rng.uniform(-2, 2)

    return rng.uniform(-2, 2) * x + rng.uniform(2, 7) * np.tanh((x - rng.uniform(3, 7)) / rng.uniform(0.5, 2.0))


def synthetic_row(
    dataset: SyntheticDataset,
    model: OverfitModel,
    complexity: int,
    random_state: int,
) -> tuple[np.ndarray, int, dict] | None:
    complexity = clamp_complexity(model, complexity, len(dataset.x))
    result = extract_overfitting_features(
        dataset.x,
        dataset.y_noisy,
        model,
        complexity,
        random_state=random_state,
    )
    if result is None:
        return None

    try:
        fit = fit_model(model, dataset.x, dataset.y_noisy, complexity)
    except (np.linalg.LinAlgError, ValueError):
        return None

    x_grid = np.linspace(float(np.min(dataset.x)), float(np.max(dataset.x)), 300)
    y_clean_grid = np.interp(x_grid, dataset.x, dataset.y_clean)
    y_fit_grid = predict_model(model, fit, x_grid)
    clean_curve_rmse = rmse(y_clean_grid, y_fit_grid)
    clean_curve_max_error = float(np.max(np.abs(y_clean_grid - y_fit_grid)))
    y_range = max(float(np.ptp(dataset.y_clean)), 1.0)

    curve_wrong = (
        clean_curve_rmse > max(2.0 * dataset.noise_std, 0.15 * y_range)
        or clean_curve_max_error > max(4.0 * dataset.noise_std, 0.38 * y_range)
    )
    overfit = (
        (
            complexity >= 5
            and curve_wrong
            and (
                result.baseline_rmse_ratio > 0.92
                or result.wiggliness > 12
                or result.parameters_per_point > 0.18
            )
        )
        or (
            complexity >= 5
            and result.chosen_rmse_ratio > 0.86
            and result.parameters_per_point > 0.12
        )
    )
    underfit = (
        curve_wrong
        and result.validation.validation_ratio_median < 2.2
        and (
            result.more_complex_rmse_ratio > 1.04
            or (
                complexity <= minimum_complexity(model) + 1
                and result.fit_rmse_ratio > 0.10
            )
        )
        and not overfit
    )

    if overfit:
        label_name = "overfit"
    elif underfit:
        label_name = "underfit"
    else:
        label_name = "good"

    label = FIT_CLASS_LABELS[label_name]
    metadata = {
        "model": model,
        "n_points": len(dataset.x),
        "complexity": complexity,
        "noise_level": dataset.noise_level,
        "function_type": dataset.function_type,
        "label": label_name,
    }
    return result.feature_vector, label, metadata


def make_training_table(
    n_samples: int,
    random_state: int,
) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    rng = np.random.default_rng(random_state)
    rows: list[np.ndarray] = []
    labels: list[int] = []
    metadata: list[dict] = []
    risky_models = tuple(sorted(RISKY_OVERFIT_MODELS))

    while len(rows) < n_samples:
        dataset = make_synthetic_dataset(rng)
        model = str(rng.choice(risky_models))
        overfit_model: OverfitModel = "Fourier" if model == "Fourier" else "Polynomial"
        if rng.random() < 0.30:
            complexity = int(rng.integers(minimum_complexity(overfit_model), minimum_complexity(overfit_model) + 4))
        else:
            complexity = int(rng.integers(minimum_complexity(overfit_model), 26))
        row = synthetic_row(
            dataset,
            overfit_model,
            complexity,
            random_state=int(rng.integers(0, 2_000_000_000)),
        )
        if row is None:
            continue

        feature_row, label, row_metadata = row
        rows.append(feature_row)
        labels.append(label)
        metadata.append(row_metadata)

    return np.vstack(rows).astype(float), np.array(labels, dtype=int), metadata
