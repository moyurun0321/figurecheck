from dataclasses import replace
from urllib.parse import parse_qs
import json

import numpy as np
import pandas as pd
import pytest

from figurecheck.core.codegen import generate_matplotlib_script
from figurecheck.core.comparison import compare_models, propagate_measurements
from figurecheck.core.fitting import exponential_parameters, fit_curve
from figurecheck.core.models import FigureSpec
from figurecheck.core.plotting import create_figure
from figurecheck.core.statistics import gradient_uncertainty
from figurecheck.web.app import _query_from_spec, _spec_from_query, _stats_csv, WebSettings


def test_asymmetric_boxes_limit_all_intersections():
    # x1 ∈ [−.1, .2], x2 ∈ [1.8, 2.3], y1 ∈ [.5,1.25], y2 ∈ [4.7,5.2].
    ux = np.array([[.1, .2], [.2, .3]])
    uy = np.array([[.5, .3], [.25, .2]])
    result = gradient_uncertainty([0, 2], [1, 5], uy, x_uncertainties=ux)
    assert result.acceptable
    assert result.minimum_gradient == pytest.approx((4.7-1.25)/2.4)
    assert result.maximum_gradient == pytest.approx((5.2-.5)/1.6)
    negative = gradient_uncertainty([0, 2], [-1, -5], uy[::-1], x_uncertainties=ux)
    assert negative.maximum_gradient == pytest.approx(-result.minimum_gradient)
    assert negative.minimum_gradient == pytest.approx(-result.maximum_gradient)
    crossing = gradient_uncertainty([0, 2], [1, 5], uy, x_uncertainties=[1.5, 1.5])
    assert crossing.absolute_uncertainty is None and "unbounded" in crossing.message


def test_orthogonal_regression_matches_total_least_squares():
    x = np.array([0., 1, 2, 3, 4, 5])
    y = np.array([1.1, 1.9, 2.6, 4.3, 5.5, 5.8])
    sd = np.ones_like(x)*.23
    fit = fit_curve(x, y, "Linear", sigma=sd, sx=sd)
    direction = np.linalg.svd(np.column_stack([x-x.mean(), y-y.mean()]), full_matrices=False)[2][0]
    m = direction[1]/direction[0]
    assert fit.params == pytest.approx((m, y.mean()-m*x.mean()))
    assert fit.report.reduced_chi2 == pytest.approx(np.sum(np.square(fit.residuals)/(sd**2*(1+m*m)))/4)
    assert fit.report.aicc is None and not fit.report.prediction_band


def test_comparison_keeps_repeated_x_together():
    x = np.repeat(np.arange(1., 17), 2)
    y = 4*x*x-2*x+11 + .2*np.sin(np.arange(len(x)))
    rows = compare_models(x, y, ["Linear", "Quadratic", "Degree 8", "Log-log"], exponential_parameters)
    assert rows[1]["rmse"] < rows[0]["rmse"]
    assert rows[-1]["aicc"] is None
    for r in rows:
        assert r["validation"][1] == pytest.approx(r["validation"][0])
    y[0:2] = 1000
    same = compare_models(x, y, ["Quadratic"], exponential_parameters)[0]["validation"]
    assert same[0] == pytest.approx(rows[1]["validation"][0])


def test_prediction_interval_wider_than_mean_response():
    x = np.linspace(-1, 1, 11)
    fit = fit_curve(x, 3*x+.2*np.cos(5*x), "Linear", diagnostics=True)
    r = fit.report
    assert np.all(np.array(r.prediction_band) > r.mean_band)
    assert r.mean_band[0] > r.mean_band[200]
    y = 3*x+.2*np.cos(5*x)
    for i, cook in enumerate(r.cooks):
        keep = np.arange(len(x)) != i
        deletion = np.polyval(np.polyfit(x[keep], y[keep], 1), x)
        assert cook == pytest.approx(np.sum((fit.y_fit-deletion)**2)/(2*r.residual_sd**2))
    from scipy.stats import t
    assert r.mean_band[0] == pytest.approx(t.ppf(.975, 9)*r.residual_sd*np.sqrt(1/11+1/(x@x)))


def test_monte_carlo_matches_analytical_slope_sd():
    x = np.arange(10.)
    y = 3*x + 1
    sy = np.full((2, 10), .2)
    params = propagate_measurements(x, y, None, sy, draws=8000)
    expected = .2 / np.sqrt(np.sum((x-x.mean())**2))
    assert np.std(params[:, 0], ddof=1) == pytest.approx(expected, rel=.03)
    assert np.array_equal(params[:100], propagate_measurements(x, y, None, sy, draws=100))


@pytest.mark.parametrize("method", ["Ordinary", "Orthogonal", "Weighted", "Custom"])
def test_reproducible_extended_figure_and_analysis(method, monkeypatch):
    import matplotlib.pyplot as plt
    monkeypatch.setattr(plt, "show", lambda: None)
    x = np.arange(1., 19.)
    frame = pd.DataFrame(dict(x=x, y=1.4*x+.24*np.cos(x), sx=.2, sy=.3, upper=.4))
    spec = FigureSpec("x", "y", yerr_col="sy", xerr_col="sx", graph_type="Error bar", fit_model="Linear",
                      confidence_band=True, prediction_band=True, show_gradient_bounds=True, simulate_measurements=True,
                      compare_show_residuals=True, compare_show_lines=True, comparison_models=("Linear", "Quadratic", "Degree 8"))
    if method == "Ordinary":
        spec = replace(spec, xerr_upper="upper", yerr_upper="upper")
    elif method == "Custom":
        spec = replace(spec, fit_model="Custom regression", custom_regression=json.dumps(dict(expression="m*x+c")))
    else:
        spec = replace(spec, regression_method=method)
    spec = _spec_from_query(frame, parse_qs(_query_from_spec("sid", spec), keep_blank_values=True))
    fig, fit = create_figure(frame, spec)
    assert fit and fit.report
    assert len(fig.axes) == 2 and len(fig.axes[1].collections) == 3
    csv = _stats_csv(frame, "measurements", spec, WebSettings()).decode("utf-8-sig")
    assert "Monte Carlo OLS" in csv and "Validation RMSE" in csv and "Degree 8" in csv
    script = generate_matplotlib_script(None, spec, frame.to_csv(index=False))
    ns = {"__name__": "__main__"}
    try:
        exec(compile(script, "reproduce.py", "exec"), ns)
        assert np.allclose(ns["baseline_y"], fit.y_fit)
        assert len(ns["fig"].axes) == 2
        assert np.allclose(ns["report"].mean_band, fit.report.mean_band)
        assert np.allclose(ns["samples"], propagate_measurements(x, frame.y.to_numpy(), ns["x_errors"], ns["y_errors"]))
    finally:
        plt.close("all")
