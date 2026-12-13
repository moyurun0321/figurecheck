"""Science-guide examples rendered from the same input and processing code as the workspace."""
from pathlib import Path

from matplotlib.figure import Figure
import numpy as np

from figurecheck.core.processing import run
from figurecheck.web.labs import PRACTICE, practice_frame, practice_recipe

PAPER, BLUE, CORAL, VIOLET = "#f8fafe", "#115bd2", "#b54422", "#6040bb"


def axes(fig, box, x, y):
    ax = fig.add_axes(box, facecolor=PAPER)
    ax.grid(color="#dae4f0", linewidth=.8)
    ax.set_axisbelow(True)
    ax.spines[["right", "top"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#9baec1")
    ax.tick_params(colors="#33465c", labelsize=12)
    ax.ticklabel_format(useOffset=False)
    ax.locator_params(axis="x", nbins=6)
    ax.set_xlabel(x, fontsize=14, color="#162b47", labelpad=8)
    ax.set_ylabel(y, fontsize=14, color="#162b47", labelpad=9)
    return ax


def generate():
    output = Path(__file__).parents[1] / "src/figurecheck/web/static/examples"
    for slug, (op, name) in PRACTICE.items():
        data = practice_frame(slug)
        result, _ = run(data, practice_recipe(slug))
        x, y = result.iloc[:, 0], result.iloc[:, 1]
        fig = Figure(figsize=(10, 5.6), dpi=120, facecolor=PAPER)
        labels = {
            "repeats": ("Length (m)", "Time for ten oscillations (s)"),
            "interpolate": ("Time (min)", "Temperature (°C)"),
            "derivative": ("Time (s)", "Downward velocity (m/s)"),
            "baseline": ("Wavelength (nm)", "Absorbance"),
            "bootstrap": ("Slope (g/cm)", "Intercept (g)"),
        }
        if op == "periodogram":
            ax = axes(fig, (.105, .18, .375, .715), "Frequency (cycles/day)", "Normalized power")
            ax.plot(x, y, color=VIOLET, lw=2.5)
            period = result.loc[y.idxmax(), "Period"]
            ax.set_title(f"Peak at {period:.3f} days", loc="left", pad=12)
            folded = axes(fig, (.60, .18, .375, .715), "Phase (cycles)", "Relative flux")
            phase = np.mod(data.iloc[:, 0]/period, 1)
            folded.scatter(phase, data.iloc[:, 1], color=BLUE, s=31, alpha=.85)
            folded.set_title("Same measurements, folded", loc="left", pad=12)
        else:
            ax = axes(fig, (.137, .17, .812, .742), *labels[op])
            if op == "repeats":
                for i, trial in enumerate(data.columns[1:]):
                    ax.scatter(data.iloc[:, 0] + (i-1)*.009, data[trial], color=CORAL, s=24,
                               label=None if i else "Individual timing (offset for clarity)")
                ax.errorbar(x, y, yerr=result["SEM"], fmt="o", ms=5, color=BLUE, capsize=5,
                            lw=2, label="Mean ± SEM")
            if op == "derivative":
                ax.plot(x, y, lw=2, color=BLUE, alpha=.45)
                ax.scatter(x[1:-1], y[1:-1], color=BLUE, s=82, label="Centered difference")
                ax.scatter(x.iloc[[0, -1]], y.iloc[[0, -1]], color=CORAL, s=85, marker="s", label="One-sided")
            if op == "baseline":
                ax.plot(data.iloc[:, 0], data.iloc[:, 1], "o--", lw=2.1, color=CORAL, label="Measured")
                ax.plot(x, y, "o-", lw=2.2, color=BLUE, label="Corrected")
                ax.axvspan(400, 440, color=VIOLET, alpha=.11, label="Blank region")
            if op == "interpolate":
                ax.plot(x, y, "o-", ms=5, color=BLUE, lw=2, label="One-minute grid")
                ax.scatter(data.iloc[:, 0], data.iloc[:, 1], s=85, color=CORAL,
                           edgecolor="white", zorder=3, label="Recorded")
            if op == "bootstrap":
                ax.scatter(x, y, s=15, alpha=.22, color=VIOLET, label="Resampled fits")
                low, high = np.percentile(x, [2.5, 97.5])
                ax.axvspan(low, high, color=BLUE, alpha=.10, label="Central 95% of slopes")
            ax.legend(fontsize=12, facecolor=PAPER, framealpha=.97, edgecolor="none")
        fig.savefig(output / f"process-{slug}.png", metadata={"Title": name, "Description": "Simulated measurements"})
        fig.clear()


if __name__ == "__main__":
    generate()
