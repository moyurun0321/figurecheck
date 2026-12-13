"""Numerical release checks. Only the offline build command runs generated code."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from importlib.metadata import version
import json
import math
import os
from pathlib import Path

import numpy as np

from figurecheck import __version__, __build_timestamp__
from figurecheck.core.fitting import fit_curve
from figurecheck.core.comparison import propagate_measurements
from figurecheck.core.classification_study import benjamini_hochberg, compare_series_distributions
from figurecheck.core.processing import run
from figurecheck.core.overfitting import assess_fit_overfitting
from figurecheck.core.references import NIST
from figurecheck.core.statistics import compare_t_test, describe_values, gradient_uncertainty


@dataclass(frozen=True)
class Check:
    case: str
    quantity: str
    expected: float
    actual: float | None
    tolerance: float

    @property
    def passed(self) -> bool:
        return self.actual is not None and abs(self.actual - self.expected) <= self.tolerance


def reference_fit(name):
    x, y = zip(*NIST[name])
    model = {"Norris": "Linear", "Pontius": "Polynomial"}.get(name, "Exponential")
    return fit_curve(x, y, model, force_point=model == "Exponential")


# Reference values are in StRD's order. The saturating form is c*(1-exp(-k*x)).
CERTIFIED = {
    "Norris": (("intercept", -0.262323073774029), ("slope", 1.00211681802045), ("RSS", 26.6173985294224)),
    "Pontius": (("constant", 0.673565789473684e-3), ("linear", 0.732059160401003e-6),
                ("quadratic", -0.316081871345029e-14), ("RSS", 0.155761768796992e-5)),
    "Misra1a": (("plateau", 2.3894212918e2), ("rate", 5.5015643181e-4), ("RSS", 1.2455138894e-1)),
    "BoxBOD": (("plateau", 2.1380940889e2), ("rate", 5.4723748542e-1), ("RSS", 1.1680088766e3)),
}


def _export_error(name, fit, config=""):
    """Use only package-owned, fixed datasets, never request or user data."""
    from figurecheck.core.codegen import generate_matplotlib_script
    from figurecheck.core.models import FigureSpec
    import matplotlib.pyplot as plt
    from unittest.mock import patch

    csv = "x,y\n" + "".join(f"{x},{y}\n" for x, y in NIST[name])
    spec = FigureSpec("x", "y", fit_model=fit.model, force_fit_point=fit.model == "Exponential", custom_regression=config)
    program = generate_matplotlib_script(None, spec, csv)
    namespace = {}
    with patch.object(plt, "show"):
        try:
            exec(compile(program, "<release test>", "exec"), namespace)
            return float(np.max(np.abs(namespace["baseline_y"] - fit.y_fit)))
        finally:
            plt.close("all")


def _multi_curve_export_error():
    """One excluded value changes only its own line. Compare every drawn sample with the analytical functions."""
    from unittest.mock import patch
    import matplotlib.pyplot as plt

    from figurecheck.core.codegen import generate_matplotlib_script
    from figurecheck.core.models import FigureSpec, SeriesFit

    table = "x,line,curve\n" + "".join(f"{x},{500 if x == 3 else 2*x+1},{x*x-3*x+2}\n" for x in range(9))
    extra = SeriesFit("line", None, None, (("fit_model", "Linear"), ("excluded_fit_rows", ("3",))))
    spec = FigureSpec("x", "curve", y_cols=("line",), fit_model="Polynomial", polynomial_degree=2,
                      other_fits=(extra,))
    namespace = {}
    program = generate_matplotlib_script(None, spec, table)
    with patch.object(plt, "show"):
        try:
            exec(compile(program, "<two-series release test>", "exec"), namespace)
            line, curve = namespace["ax"].lines
            x = curve.get_xdata()
            return float(max(np.max(np.abs(line.get_ydata() - (2*line.get_xdata()+1))),
                             np.max(np.abs(curve.get_ydata() - (x*x-3*x+2)))))
        finally:
            plt.close(namespace.get("fig"))


def _additional_checks():
    import pandas as pd
    from scipy.stats import f_oneway

    # NIST StRD SiRstv, five successive readings for each instrument (columns).
    values = np.array([
        [196.3052, 196.3042, 196.1303, 196.2795, 196.2119],
        [196.1240, 196.3825, 196.2005, 196.1748, 196.1051],
        [196.1890, 196.1669, 196.2889, 196.1494, 196.1850],
        [196.2569, 196.3257, 196.0343, 196.1485, 196.0052],
        [196.3403, 196.0422, 196.1811, 195.9885, 196.2090],
    ])
    # For completely separated ranks, only two of C(8, 4) assignments are as extreme.
    tests = compare_series_distributions([1, 2, 3, 4], [5, 6, 7, 8])
    ranks = benjamini_hochberg([.01, .04, .03, .001])
    x = np.array([0., .3, .55, 2., 3., 3.1])
    frame = pd.DataFrame({"time": x, "position": x*x, "velocity": 2*x})
    derivative, _ = run(frame, dict(op="derivative", x="time", y="position"))
    integral, _ = run(frame, dict(op="integral", x="time", y="velocity"))
    return [
        Check("SiRstv · SciPy", "one-way ANOVA F", 1.18046237440255,
              float(f_oneway(*values.T).statistic), 1e-10),
        Check("Independent samples", "Mann-Whitney U", 0., tests.mann_whitney_u, 1e-12),
        Check("Independent samples", "two-sided Mann-Whitney p", 2/70., tests.mann_whitney_p, 1e-12),
        Check("Independent samples", "KS D", 1., tests.ks_statistic, 1e-12),
        Check("Independent samples", "two-sided KS p", 2/70., tests.ks_p, 1e-12),
        Check("Multiple comparisons", "max BH adjustment error", 0.,
              float(np.max(np.abs(np.array(ranks) - [.02, .04, .04, .004]))), 1e-12),
        Check("Uneven sampling", "max derivative error for t²", 0.,
              float(np.max(np.abs(derivative.iloc[:, 1] - 2*x))), 1e-12),
        Check("Uneven sampling", "max integral error for 2t", 0.,
              float(np.max(np.abs(integral.iloc[:, 1] - x*x))), 1e-12),
    ]


def checks(*, exports=False) -> list[Check]:
    rows = []
    for name, targets in CERTIFIED.items():
        fit = reference_fit(name)
        linear = name in {"Norris", "Pontius"}
        values = []
        if fit:
            values = list(reversed(fit.params)) if linear else [fit.params[2], -fit.params[1]]
            values.append(float(np.dot(fit.residuals, fit.residuals)))
        for i, (label, target) in enumerate(targets):
            rows.append(Check(name, label, target, values[i] if values else None,
                              abs(target) * (1e-8 if linear else 1e-6)))
        if exports:
            rows.append(Check("Python export", name + " max |difference|", 0.,
                              _export_error(name, fit) if fit else None, 1e-8))

    for name, start in (("Misra1a", .0005), ("BoxBOD", .5)):
        config = json.dumps({"expression": "a*(1-exp(-b*x))+c", "parameters": {
            "a": {"start": 200}, "b": {"start": start, "min": 0}, "c": {"start": 0, "fixed": True}}})
        x_data, y_data = zip(*NIST[name])
        fitted = fit_curve(x_data, y_data, "Custom regression", config=config)
        for (label, target), actual in zip(CERTIFIED[name], fitted.params[:2]):
            rows.append(Check(name + " custom", label, target, actual, abs(target)*1.e-6))
        if exports:
            rows.append(Check("Python export", name + " custom", 0., _export_error(name, fitted, config), 1.e-8))

    stats = describe_values([1., 2., 3.])
    test = compare_t_test([1., 2., 3.], [2., 3., 4.])
    limits = gradient_uncertainty([0, 1, 2], [1, 3, 5], [.2, .2, .2])
    rows.extend((
        Check("Three repeats", "sample SD", 1., stats.standard_deviation, 1e-12),
        Check("Three repeats", "SEM", 1 / math.sqrt(3), stats.standard_error, 1e-12),
        Check("Welch", "t", -math.sqrt(1.5), test.t_statistic, 1e-10),
        Check("Welch", "two-sided p", 0.2878641347266908, test.p_value, 1e-10),
        Check("Y error bars", "min slope", 1.8, limits.minimum_gradient, 1e-8),
        Check("Y error bars", "max slope", 2.2, limits.maximum_gradient, 1e-8),
    ))
    boxes = gradient_uncertainty([0, 2], [1, 5], [[.5, .3], [.25, .2]], x_uncertainties=[[.1, .2], [.2, .3]])
    grid = np.arange(10.)
    observations = 3 * grid + 1
    known = .2 / np.sqrt(np.sum((grid-grid.mean())**2))
    simulated = propagate_measurements(grid, observations, None, np.full((2, len(grid)), .2), draws=8000)
    orthogonal = fit_curve(grid, observations, "Linear", sigma=np.ones_like(grid), sx=np.ones_like(grid))
    rows.extend((
        Check("X and Y", "lower gradient", 3.45/2.4, boxes.minimum_gradient, 1.e-8),
        Check("X and Y", "upper gradient", 4.7/1.6, boxes.maximum_gradient, 1.e-8),
        Check("Orthogonal", "slope", 3., orthogonal.params[0], 1.e-6),
        Check("Monte Carlo", "slope SD", float(known), float(np.std(simulated[:, 0], ddof=1)), float(.03*known)),
    ))
    x = np.linspace(-1, 1, 28)
    flagged = 0
    for seed in range(202612, 202615):
        y = 1 + 2 * x + .12 * np.random.default_rng(seed).normal(size=len(x))
        low, high = (assess_fit_overfitting(x, y, "Polynomial", d) for d in (2, 15))
        flagged += int(bool(low and high and high.score > low.score and high.is_concerning))
    rows.append(Check("Fit diagnostic", "higher risk at degree 15", 3, flagged, 0))
    rows.extend(_additional_checks())
    if exports:
        rows.append(Check("Python export", "Two independent fits with exclusion", 0., _multi_curve_export_error(), 1.e-10))
    return rows


def report(*, exports=False):
    rows = checks(exports=exports)
    return {
        "version": __version__, "build": __build_timestamp__, "exports": exports,
        "packages": {name: version(name) for name in ("numpy", "scipy", "pandas", "matplotlib", "scikit-learn")},
        "checks": [{**asdict(r), "passed": bool(r.passed)} for r in rows],
    }


@lru_cache(maxsize=1)
def published_report():
    filename = os.environ.get("FIGURECHECK_BUILD_CHECKS")
    if filename:
        data = json.loads(Path(filename).read_text(encoding="utf-8"))
        if data["version"] == __version__ and data["build"] == __build_timestamp__:
            return data
    return report()


if __name__ == "__main__":
    result = report(exports=True)
    for item in result["checks"]:
        if not item["passed"]:
            print(item)
            raise SystemExit("Numerical check failed")
    path = os.environ.get("FIGURECHECK_BUILD_CHECKS")
    if path:
        Path(path).write_text(json.dumps(result, allow_nan=False), encoding="utf-8")
    print(f"FigureCheck {__version__}: {len(result['checks'])} checks passed")
