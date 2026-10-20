from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from figurecheck.core.statistics import gradient_uncertainty


OUTPUT_DIR = Path(__file__).parents[1] / "src" / "figurecheck" / "web" / "static" / "examples"
BLUE = "#1267b3"
GREEN = "#16855b"
RED = "#c43f36"
GOLD = "#d48a0a"
INK = "#182230"
GRID = "#d7e0ea"


def _style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 12,
            "axes.titlesize": 16,
            "axes.labelsize": 13,
            "axes.edgecolor": "#697789",
            "axes.labelcolor": INK,
            "axes.titlecolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
            "grid.color": GRID,
            "grid.alpha": 0.7,
            "legend.frameon": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )


def _save(fig: plt.Figure, filename: str, title: str, description: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    fig.set_size_inches(12, 6.75)
    fig.savefig(
        OUTPUT_DIR / filename,
        dpi=100,
        facecolor="white",
        bbox_inches=None,
        metadata={"Title": title, "Author": "FigureCheck", "Description": description},
    )
    plt.close(fig)


def scatter_with_error_bars() -> None:
    rng = np.random.default_rng(12)
    temperature = np.linspace(10, 70, 18)
    uncertainty = rng.uniform(0.7, 1.5, temperature.size)
    rate = 2.8 + 0.42 * temperature + rng.normal(0, uncertainty)
    fit = np.poly1d(np.polyfit(temperature, rate, 1))
    x_fit = np.linspace(8, 72, 200)

    fig, ax = plt.subplots(layout="constrained")
    ax.errorbar(
        temperature,
        rate,
        yerr=uncertainty,
        fmt="o",
        color=BLUE,
        ecolor="#7fb0d8",
        capsize=3,
        markersize=6,
        label="Measured reaction rate (mean +/- SD)",
    )
    ax.plot(x_fit, fit(x_fit), color=GREEN, linewidth=2.4, label="Linear fitted trend")
    ax.set(
        title="Reaction rate increases with temperature",
        xlabel="Temperature (degrees C)",
        ylabel="Reaction rate (micromoles per minute)",
        xlim=(7, 73),
    )
    ax.grid(True)
    ax.legend(loc="upper left")
    _save(
        fig,
        "scientific-scatter-plot-with-error-bars.png",
        "Scientific scatter plot with error bars",
        "Paired temperature and reaction-rate measurements with standard-deviation error bars.",
    )


def gradient_uncertainty_bounds() -> None:
    x = np.arange(0, 7, dtype=float)
    y = np.array([1.1, 3.5, 5.6, 8.4, 10.2, 13.0, 15.1])
    uncertainty = np.array([0.45, 0.55, 0.5, 0.65, 0.55, 0.7, 0.75])
    x_line = np.linspace(x.min(), x.max(), 200)

    best_slope, best_intercept = np.polyfit(x, y, 1)
    limits = gradient_uncertainty(x, y, uncertainty)
    assert limits.acceptable
    max_slope = limits.maximum_gradient
    min_slope = limits.minimum_gradient
    max_line = max_slope * x_line + limits.maximum_intercept
    min_line = min_slope * x_line + limits.minimum_intercept

    fig, ax = plt.subplots(layout="constrained")
    ax.errorbar(
        x,
        y,
        yerr=uncertainty,
        fmt="o",
        color=BLUE,
        ecolor="#7fb0d8",
        capsize=4,
        markersize=7,
        label="Measurements with Y uncertainty",
        zorder=4,
    )
    ax.plot(
        x_line,
        best_slope * x_line + best_intercept,
        color=GREEN,
        linewidth=2.5,
        label=f"Best gradient = {best_slope:.2f}",
    )
    ax.plot(
        x_line,
        max_line,
        color=RED,
        linewidth=2,
        linestyle="--",
        label=f"Maximum gradient = {max_slope:.2f}",
    )
    ax.plot(
        x_line,
        min_line,
        color=GOLD,
        linewidth=2,
        linestyle="--",
        label=f"Minimum gradient = {min_slope:.2f}",
    )
    ax.set(
        title="Limiting gradients consider every included error bar",
        xlabel="Independent variable, x (unit)",
        ylabel="Dependent variable, y (unit)",
    )
    ax.grid(True)
    ax.legend(loc="upper left")
    _save(
        fig,
        "uncertainty-max-min-gradient.png",
        "Maximum and minimum gradient uncertainty calculation",
        "Best, maximum, and minimum gradient lines through symmetric Y error bars.",
    )


def linear_versus_logarithmic() -> None:
    rng = np.random.default_rng(27)
    concentration = np.arange(1, 10)
    response = 0.7 * 10 ** (0.48 * concentration) * rng.lognormal(0, 0.12, concentration.size)

    fig, axes = plt.subplots(1, 2, sharex=True, layout="constrained")
    for ax in axes:
        ax.scatter(concentration, response, color=BLUE, s=48, zorder=3)
        ax.plot(concentration, response, color="#7fb0d8", linewidth=1.5)
        ax.set_xlabel("Concentration step")
        ax.grid(True, which="both")
    axes[0].set_title("Linear Y axis")
    axes[0].set_ylabel("Fluorescence intensity (a.u.)")
    axes[1].set_title("Logarithmic Y axis")
    axes[1].set_yscale("log")
    fig.suptitle("The same exponential measurements on two axis scales", fontsize=17, color=INK)
    _save(
        fig,
        "linear-versus-logarithmic-scale.png",
        "Linear versus logarithmic axis scale",
        "The same exponential measurements displayed on linear and base-10 logarithmic y axes.",
    )


def polynomial_overfitting() -> None:
    rng = np.random.default_rng(41)
    x = np.linspace(-1, 1, 22)
    true_y = 1.8 + 0.9 * x - 1.3 * x**2
    y = true_y + rng.normal(0, 0.14, x.size)
    x_fit = np.linspace(-1.05, 1.05, 500)
    simple = np.poly1d(np.polyfit(x, y, 2))
    complex_fit = np.poly1d(np.polyfit(x, y, 14))

    fig, axes = plt.subplots(2, 2, height_ratios=(3, 1), sharex="col", layout="constrained")
    fits = [(simple, "Quadratic fit", GREEN), (complex_fit, "Degree-14 fit", RED)]
    for column, (model, title, color) in enumerate(fits):
        axes[0, column].scatter(x, y, color=BLUE, s=32, label="Measurements", zorder=3)
        axes[0, column].plot(x_fit, model(x_fit), color=color, linewidth=2.2, label=title)
        axes[0, column].plot(x_fit, 1.8 + 0.9 * x_fit - 1.3 * x_fit**2, color=INK, linestyle="--", label="Underlying trend")
        axes[0, column].set_title(title)
        axes[0, column].grid(True)
        axes[0, column].legend(loc="lower center")
        residuals = y - model(x)
        axes[1, column].axhline(0, color=INK, linewidth=1)
        axes[1, column].scatter(x, residuals, color=color, s=25)
        axes[1, column].set(xlabel="Scaled X", ylabel="Residual")
        axes[1, column].grid(True)
    axes[0, 0].set_ylabel("Measured response")
    fig.suptitle("A flexible polynomial can fit noise and become unstable", fontsize=17, color=INK)
    _save(
        fig,
        "polynomial-overfitting-and-residuals.png",
        "Polynomial overfitting and residual comparison",
        "A stable quadratic and unstable degree-14 polynomial fitted to the same noisy data.",
    )


def outlier_relative_to_trend() -> None:
    rng = np.random.default_rng(53)
    x = np.linspace(0, 10, 32)
    baseline = 5 + 0.6 * x + 0.11 * x**2
    y = baseline + rng.normal(0, 0.65, x.size)
    outlier_index = 23
    y[outlier_index] += 4.0
    keep = np.arange(x.size) != outlier_index
    model = np.poly1d(np.polyfit(x[keep], y[keep], 2))
    residual_sd = np.std(y[keep] - model(x[keep]), ddof=1)
    x_fit = np.linspace(0, 10, 300)
    y_fit = model(x_fit)

    fig, ax = plt.subplots(layout="constrained")
    ax.fill_between(
        x_fit,
        y_fit - 1.96 * residual_sd,
        y_fit + 1.96 * residual_sd,
        color=GOLD,
        alpha=0.18,
        label="Approximate 95% residual band",
    )
    ax.plot(x_fit, y_fit, color=GREEN, linewidth=2.3, label="Quadratic baseline")
    ax.scatter(x[keep], y[keep], color=BLUE, s=38, label="Measurements", zorder=3)
    ax.scatter(
        x[outlier_index],
        y[outlier_index],
        s=110,
        facecolors="none",
        edgecolors=RED,
        linewidths=2.5,
        label="Suggested point for review",
        zorder=4,
    )
    ax.set(
        title="An unusual point relative to a stated curved baseline",
        xlabel="Time (hours)",
        ylabel="Measured response (a.u.)",
    )
    ax.grid(True)
    ax.legend(loc="upper left")
    _save(
        fig,
        "outlier-relative-to-fitted-trend.png",
        "Outlier relative to a fitted trend",
        "A highlighted observation outside an approximate residual band around a quadratic fit.",
    )


def two_group_distributions() -> None:
    rng = np.random.default_rng(68)
    control = rng.normal(12.1, 1.6, 42)
    treatment = rng.normal(13.8, 2.0, 47)
    groups = [control, treatment]

    fig, ax = plt.subplots(layout="constrained")
    violin = ax.violinplot(groups, positions=[1, 2], widths=0.72, showextrema=False)
    for body, color in zip(violin["bodies"], [BLUE, GREEN], strict=True):
        body.set_facecolor(color)
        body.set_edgecolor(color)
        body.set_alpha(0.2)
    for position, values, color in zip([1, 2], groups, [BLUE, GREEN], strict=True):
        jitter = rng.normal(0, 0.055, len(values))
        ax.scatter(position + jitter, values, color=color, alpha=0.72, s=28, zorder=3)
        median = np.median(values)
        ax.plot([position - 0.24, position + 0.24], [median, median], color=INK, linewidth=3)
        ax.text(position, 17.75, f"n = {len(values)}", ha="center", color=INK)
    ax.set(
        title="Compare distributions, overlap, and effect size",
        ylabel="Measured concentration (millimoles per litre)",
        xticks=[1, 2],
        xticklabels=["Control", "Treatment"],
        ylim=(8, 18.3),
    )
    ax.grid(True, axis="y")
    _save(
        fig,
        "two-independent-group-distributions.png",
        "Two independent group distributions",
        "Individual observations, violin distributions, medians, and sample sizes for two groups.",
    )


def main() -> None:
    _style()
    scatter_with_error_bars()
    gradient_uncertainty_bounds()
    linear_versus_logarithmic()
    polynomial_overfitting()
    outlier_relative_to_trend()
    two_group_distributions()


if __name__ == "__main__":
    main()
