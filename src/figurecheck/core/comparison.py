"""Model selection on a common sample and deterministic measurement propagation."""
from __future__ import annotations

import numpy as np

from figurecheck.core.data import COMBINED_X_COL, COMBINED_Y_COL, error_arrays
from figurecheck.core.fitting import exponential_parameters


CANDIDATES = ("Linear", "Quadratic", "Cubic", "Quartic", "Degree 8", "Logarithmic", "Log-log", "Exponential")
COLORS = ("#1264cf", "#d8540d", "#8843c2", "#007775", "#bd356d", "#5f7830", "#9a6008", "#136c91")


def compare_models(x, y, labels, exponential):
    """Use unweighted, unconstrained fits for a controlled comparison on the original response scale."""
    import numpy as np

    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    levels, groups = np.unique(x, return_inverse=True)
    folds = groups.ravel() % 5
    degrees = {"Linear": 1, "Quadratic": 2, "Cubic": 3, "Quartic": 4, "Degree 8": 8}

    def estimate(name, xx, yy):
        if name == "Exponential":
            if len(np.unique(xx)) <= 3:
                raise ValueError("Need more X values.")
            a, b, c = exponential(xx, yy)
            return lambda values: a * np.exp(b*values) + c, 3
        degree = degrees.get(name, 1)
        if len(np.unique(xx)) < degree + 1:
            raise ValueError("Not enough distinct X values for this degree in every training fold.")
        if name not in degrees:
            if np.any(x <= 0) or (name == "Log-log" and np.any(y <= 0)):
                raise ValueError("Logarithms require positive inputs across the full comparison.")
            design_x = np.log(xx)
            response = np.log(yy) if name == "Log-log" else yy
        else:
            design_x, response = xx, yy
        poly = np.polynomial.Polynomial.fit(design_x, response, degree)
        if name == "Log-log":
            return lambda vals: np.exp(poly(np.log(vals))), 2
        if name == "Logarithmic":
            return lambda vals: poly(np.log(vals)), 2
        return poly, degree + 1

    results = []
    n = len(x)
    for name in labels:
        try:
            if len(levels) < 6:
                raise ValueError("Use at least six distinct X values for five-fold validation.")
            if n > 50000:
                raise ValueError("Select at most 50,000 observations for this comparison.")
            if np.ptp(y) == 0:
                raise ValueError("The response must vary.")
            with np.errstate(over="raise", invalid="raise", divide="raise"):
                prediction = np.empty(n)
                for fold in range(5):
                    validation = folds == fold
                    predictor, _ = estimate(name, x[~validation], y[~validation])
                    prediction[validation] = predictor(x[validation])
                full, p = estimate(name, x, y)
                grid = np.linspace(np.min(x), np.max(x), 600)
                curve = full(grid)
                errors = y - full(x)
                rss = float(errors @ errors)
                rmse = float(np.sqrt(np.mean((prediction-y)**2)))
                if not np.isfinite(curve).all() or not np.isfinite(rmse + rss):
                    raise ValueError("Nonfinite predictions.")
                r2 = 1 - rss/float(np.sum((y-np.mean(y))**2))
                # All likelihoods use Gaussian residuals in original Y units, including their scale.
                # The log-log optimizer targets a different response; do not compare its likelihood.
                aicc, bic = None, None
                if name != "Log-log" and rss > np.finfo(float).eps**2 * max(float(y@y), 1.e-300):
                    k = p+1
                    deviance = n*(np.log(2*np.pi*rss/n)+1)
                    aicc = float(deviance+2*k + 2*k*(k+1)/(n-k-1)) if n > k+1 else None
                    bic = float(deviance + k*np.log(n))
                results.append({"label": name, "r2": float(r2), "train": (rss/n)**.5, "rmse": rmse,
                                "aicc": aicc, "bic": bic, "x": grid, "y": curve, "residual": errors,
                                "validation": prediction})
        except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
            results.append({"label": name, "error": str(exc)})
    return results


def propagate_measurements(x, y, ux, uy, draws=1000, seed=1741):
    """Independent signed Gaussian perturbations of each measurement, refitting an OLS line."""
    import numpy as np

    if ux is None and uy is None:
        raise ValueError("Choose an X or Y uncertainty column in Setup > Error bars.")
    if len(x) < 3 or np.ptp(x) <= 0:
        raise ValueError("Select at least three rows with different X values.")
    if len(x) * draws > 12000000:
        raise ValueError("Use a range of up to 12,000 points for 1,000 simulations.")
    for errors in (ux, uy):
        if errors is not None and (not np.isfinite(errors).all() or np.any(errors < 0)):
            raise ValueError("A finite nonnegative error is required for every included measurement.")
    rng = np.random.default_rng(seed)

    def perturb(values, errors, size):
        if errors is None:
            return np.broadcast_to(values, (size, len(x)))
        z = rng.standard_normal((size, len(x)))
        return values + z * np.where(z < 0., errors[0], errors[1])

    params = []
    for start in range(0, draws, 40):
        size = min(40, draws-start)
        a = perturb(x, ux, size)
        b = perturb(y, uy, size)
        u = a-a.mean(axis=1, keepdims=True)
        slope = (u*b).sum(axis=1)/(u*u).sum(axis=1)
        params.extend(zip(slope, b.mean(axis=1) - slope*a.mean(axis=1)))
    if not np.isfinite(params).all():
        raise ValueError("The simulated variation is too small for a stable line.")
    return np.asarray(params)


def study(clean, spec):
    if not (spec.comparison_models or spec.simulate_measurements):
        return [], None
    x = clean[COMBINED_X_COL].to_numpy(dtype=float)
    y = clean[COMBINED_Y_COL].to_numpy(dtype=float)
    models = compare_models(x, y, spec.comparison_models, exponential_parameters)
    simulation = None
    if spec.simulate_measurements:
        try:
            samples = propagate_measurements(x, y, *error_arrays(clean))
            simulation = tuple((name, float(np.std(values, ddof=1)), *np.percentile(values, [2.5, 50, 97.5]))
                               for name, values in zip(("Slope", "Intercept"), samples.T))
        except (ValueError, ArithmeticError) as exc:
            simulation = str(exc)
    return models, simulation


def plot_comparison(ax, residual_ax, x, rows, colors, show_curves, show_residuals):
    for i, row in enumerate(rows):
        if "error" in row:
            continue
        label = row["label"]
        if show_curves:
            ax.plot(row["x"], row["y"], color=colors[i], linewidth=1.7,
                    linestyle=["--", "-.", ":", "-"][i % 4], label=label)
        if show_residuals and residual_ax is not None:
            residual_ax.scatter(x, row["residual"], color=colors[i], marker=["o", "x", "+", "s"][i%4],
                                alpha=.72, s=18, label=label)
    if show_residuals and residual_ax is not None and any("error" not in r for r in rows):
        residual_ax.legend(fontsize=8, ncol=min(len(rows), 3), loc="best")


def plot_bands(ax, grid, fitted, mean, prediction, show_mean, show_prediction):
    import numpy as np

    for active, widths, name, color in (
        (show_prediction, prediction, "95% prediction interval", "#df8c1d"),
        (show_mean, mean, "95% confidence interval (mean)", "#1e74d4"),
    ):
        if active and len(widths):
            ax.fill_between(grid, np.asarray(fitted)-widths, np.asarray(fitted)+widths,
                            label=name, color=color, alpha=.17, linewidth=0, zorder=1)
