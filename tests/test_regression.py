from dataclasses import replace
import json
from urllib.parse import parse_qs

import numpy as np
import pandas as pd
import pytest
from scipy.stats import linregress

from figurecheck.core.fitting import fit_curve
from figurecheck.core.models import FigureSpec
from figurecheck.core.plotting import create_figure
from figurecheck.web.app import _fit_summary, _query_from_spec, _spec_from_query
from figurecheck.web.labs import analysis_example


def regression(expression, parameters=None, **kwargs):
    x = np.arange(1., 11.)
    y = 3*x + 2 + .1*np.cos(x)
    config = json.dumps(dict(expression=expression, parameters=parameters or {}))
    return fit_curve(x, y, "Custom regression", config=config, **kwargs)


def test_custom_line_matches_linear_statistics():
    fit = regression("y = m*x + offset")
    x = np.arange(1., 11.)
    reference = linregress(x, 3*x + 2 + .1*np.cos(x))
    assert fit.params == pytest.approx((reference.slope, reference.intercept))
    assert fit.report.stderr == pytest.approx((reference.stderr, reference.intercept_stderr))
    assert fit.report.dof == 8 and fit.report.rank == 2
    assert fit.report.covariance[0][1] < 0
    assert fit.report.aicc is not None and fit.report.bic is not None
    assert len(fit.report.mean_band) == len(fit.curve_x)


def test_fixed_and_bounded_parameters():
    fit = regression("a*x+c", {"c": {"fixed": True, "start": 2}})
    assert fit.params[1] == 2 and fit.report.free == (0,) and fit.report.dof == 9
    fit = regression("a*x+c", {"a": {"max": 2}})
    assert fit.params[0] == pytest.approx(2)
    assert "Bound" in fit.report.warning
    assert not fit.report.intervals and not fit.report.covariance
    fit = regression("a*x", {"a": {"start": 3, "fixed": True}})
    assert fit.params == (3,) and fit.report.dof == 10


@pytest.mark.parametrize("expression", ["a*x.__class__", "f(x)", "a*x[0]", "lambda x: x", "b*(x>1)", "log(-x)+a",
                                        "a*x + 1e500", "pi+x", "a+b", "a*x #not a coefficient", "a*x + y"])
def test_custom_numeric_language(expression):
    with pytest.raises(ValueError):
        regression(expression)


def test_unidentifiable_fit_has_no_interval_or_ic():
    fit = regression("a*x + b*x")
    assert fit.report.warning
    assert not fit.report.intervals and fit.report.bic is None


def test_absolute_sigma_uses_known_scale_and_correct_rows():
    x = np.arange(1., 11.)
    y = 3*x + 2 + .1*np.cos(x)
    s = np.linspace(.1, 1., len(x))
    linear = fit_curve(x[::-1], y[::-1], "Linear", sigma=s[::-1], diagnostics=True)
    fit = regression("m*x+b", sigma=s)
    design = np.vander(x, 2) / s[:, None]
    cov = np.linalg.inv(design.T @ design)
    assert fit.params == pytest.approx(linear.params)
    assert np.allclose(fit.report.covariance, cov)
    assert fit.report.reduced_chi2 == pytest.approx(np.sum(((np.asarray(fit.y_fit)-y)/s)**2)/8)
    assert fit.report.prediction_band == ()
    assert fit.report.intervals[0][1]-fit.params[0] == pytest.approx(1.959964 * fit.report.stderr[0])
    with pytest.raises(ValueError):
        regression("m*x+b", sigma=np.zeros_like(s))


def test_custom_graph_queries_and_guided_example():
    frame, _, settings = analysis_example("custom-nonlinear-regression")
    query = {k: [v] for k, v in settings.items()}
    spec = _spec_from_query(frame, {**query, "settings_present": ["1"]})
    assert spec.fit_model == "Custom regression"
    restored = _spec_from_query(frame, parse_qs(_query_from_spec("sid", spec)))
    assert restored.custom_regression == spec.custom_regression
    fig, fit = create_figure(frame, restored)
    assert fit.params[1] == pytest.approx(1.9688, rel=.0001)
    assert fit.report.intervals[1] == pytest.approx((1.89677, 2.04084), rel=.0001)
    assert len(fig.axes) == 2
    bad = replace(spec, regression_method="Weighted")
    html, invalid = _fit_summary(frame, bad)
    assert "positive" in html and not invalid
    fig, invalid = create_figure(frame, bad)
    assert fig.axes[0].collections and invalid is None


def test_different_series_get_independent_weighted_fits():
    data = pd.DataFrame(dict(x=[1, 2, 3, 4], a=[2, 4, 6, 25], b=[5, 7, 7, 12], sa=[1, 1, 1, 300], sb=[1, 1, 200, 1]))
    spec = FigureSpec("x", "a", y_cols=("b",), fit_model="Linear", regression_method="Weighted",
                      yerr_col="sa", series_errors=(("b", "sb"),))
    fig, _ = create_figure(data, spec)
    lines = dict(line._figurecheck_fit for line in fig.axes[0].lines)
    assert lines["a"].params[0] == pytest.approx(2., rel=.001)
    assert lines["b"].params[0] == pytest.approx(np.polyfit(data.x, data.b, 1, w=1/data.sb)[0])


def test_custom_practice_opens_and_refreshes_all_panels():
    from urllib.parse import urlsplit
    from figurecheck.web.app import SESSIONS, _create_tutorial_session, _refresh_figure, _render_app_page

    sid, location = _create_tutorial_session("custom-nonlinear-regression")
    session = SESSIONS[sid]
    try:
        fields = urlsplit(location).query
        html = _render_app_page(sid, session["df"], parse_qs(fields), session["filename"], session)
        assert b"1.9688" in html and b"regression-expression" in html
        result = json.loads(_refresh_figure(fields.encode()))
        assert "1.9688" in result["parts"]["regression"]
    finally:
        SESSIONS.pop(sid)
