"""Generate indexable lab figures using the same fit and observations as the editor."""
from pathlib import Path

from matplotlib.figure import Figure

from figurecheck.web.labs import EXPERIMENTS


def generate():
    output = Path(__file__).parents[1] / "src/figurecheck/web/static/examples"
    for lab in EXPERIMENTS:
        frame, _ = lab.frame()
        fit, _ = lab.analyze()
        x, y = lab.labels
        tone = {"Chemistry": "#097875", "Mechanics": "#115bd2",
                "Electricity & optics": "#b94528", "Astronomy": "#644bc0"}[lab.topic]
        fig = Figure(figsize=(10, 5.6), dpi=120, facecolor="#f8fafe")
        ax = fig.add_axes((.137, .17, .812, .742), facecolor="#f8fafe")
        ax.grid(color="#dce5f1", linewidth=.85)
        ax.set_axisbelow(True)
        ax.plot(fit.curve_x, fit.curve_y, color=tone, lw=2.7, zorder=2)
        ax.scatter(frame[x], frame[y], color=tone, edgecolor="white", s=96, lw=1.5, zorder=3)
        ax.spines[["right", "top"]].set_visible(False)
        ax.spines[["bottom", "left"]].set_color("#9baec1")
        ax.tick_params(colors="#33465c", labelsize=12)
        ax.ticklabel_format(useOffset=False)
        ax.locator_params(axis="x", nbins=6)
        ax.set_xlabel(x, fontsize=14, color="#162b47", labelpad=10)
        ax.set_ylabel(y, fontsize=14, color="#162b47", labelpad=9)
        if lab.invert:
            ax.invert_yaxis()
        fig.savefig(output / lab.image, metadata={"Title": lab.title, "Description": lab.relation})
        fig.clear()


if __name__ == "__main__":
    generate()
