import json
from dataclasses import replace
from urllib.parse import parse_qs

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from figurecheck.core.codegen import generate_matplotlib_script
from figurecheck.core.plotting import create_figure
from figurecheck.core import series_fits
from figurecheck.web.app import _clean_table_query, _query_from_spec, _render_app_page, _spec_from_query


def test_per_series_models_exclusions_and_python_roundtrip(monkeypatch):
    monkeypatch.setattr(plt, "show", lambda: None)
    x = np.arange(8)
    df = pd.DataFrame({"x": x, "curve": x**2 - 4*x + 4, "line": 3*x - 2})
    df.loc[3, "line"] = 400
    options = {"fit_model": "Linear", "excluded_fit_rows": ["3"], "fit_label": "Standards",
               "fit_color": "#124799", "force_fit_point": True, "fit_point_y": -2}
    query = {"x_col": ["x"], "y_col": ["line"], "y_cols": ["curve"],
             "analysis_series": ['["curve",null]'], "fit_model": ["Polynomial"],
             "series_fits": [json.dumps([["line", None, None, options]])]}
    spec = _spec_from_query(df, query)
    assert spec == _spec_from_query(df, parse_qs(_query_from_spec("test", spec), keep_blank_values=True))
    figure, fit = create_figure(df, spec)
    assert " + -" not in fit.equation
    assert len(fit.x_sorted) == 8 and fit.params == pytest.approx((1., -4., 4.))
    by_series = {line._figurecheck_fit[0]: line for line in figure.axes[0].lines}
    assert by_series["line"].get_label() == "Standards"
    assert by_series["line"].get_color() == "#124799"
    other_fit = by_series["line"]._figurecheck_fit[1]
    assert len(other_fit.x_sorted) == 7 and other_fit.params == pytest.approx((3., -2.))
    source = generate_matplotlib_script(None, spec, embedded_csv=df.to_csv(index=False))
    namespace = {}
    try:
        exec(compile(source, "per-series.py", "exec"), namespace)
        lines = namespace["ax"].lines
        assert len(lines) == 2
        for line, expected in zip(lines, (lambda x: 3*x - 2, lambda x: x**2 - 4*x + 4)):
            np.testing.assert_allclose(line.get_ydata(), expected(line.get_xdata()), atol=1e-10)
        np.testing.assert_allclose(namespace["baseline_y"], df.curve, atol=1e-10)
    finally:
        plt.close(namespace.get("fig"))

    renamed = _clean_table_query(query, {"line": "reference", "curve": "sample"})
    active = _spec_from_query(df.rename(columns={"line": "reference", "curve": "sample"}), renamed)
    assert active.analysis_y_col == "sample"
    assert active.for_series("reference", None).fit_label == "Standards"
    assert active.for_series("reference", None).excluded_fit_rows == ("3",)
    assert not active.excluded_fit_rows


@pytest.mark.parametrize("panels", [False, True])
def test_category_fit_can_be_removed_without_losing_other_group(panels):
    df = pd.DataFrame({"x": list(range(5)) * 2, "y": [0, 1, 4, 9, 16, 1, 3, 5, 7, 9],
                       "kind": ["A"] * 5 + ["B"] * 5})
    spec = _spec_from_query(df, {"x_col": ["x"], "y_col": ["y"], "group_col": ["kind"],
            "analysis_series": ['["y","A"]'], "fit_model": ["None"],
            "series_fits": ['[["y","B","kind",{"fit_model":"Linear","fit_label":"Second"}]]']})
    fig, active = create_figure(df, replace(spec, facet_by_group=panels))
    fits = [line for ax in fig.axes for line in ax.lines if hasattr(line, "_figurecheck_fit")]
    assert active is None and len(fits) == 1 and fits[0].get_label() == "Second"
    assert fits[0]._figurecheck_fit[1].params == pytest.approx((2., 1.))
    next_spec = series_fits.select(spec, "y", "B")
    assert next_spec.fit_model == "Linear" and next_spec.for_series("y", "A").fit_model == "None"
    assert replace(spec, group_col="category").for_series("y", "B").fit_model == "None"


def test_legacy_fits_become_separately_editable_and_hidden_series_is_not_active():
    df = pd.DataFrame({"x": range(4), "a": range(4), "b": [10, 8, 6, 4]})
    query = {"x_col": ["x"], "y_col": ["a"], "y_cols": ["b"], "fit_model": ["Linear"]}
    result = json.loads(_render_app_page("abc", df, query, None, refresh=True))
    updated = parse_qs(result["query"], keep_blank_values=True)
    assert _spec_from_query(df, updated).for_series("b", None).fit_model == "Linear"
    updated.update(hidden_series=["a"], fit_model=["None"])
    hidden = json.loads(_render_app_page("abc", df, updated, None, refresh=True))
    assert "a</option>" not in hidden["selectors"]["analysis_series"]
    assert hidden["fit_controls"]["fit_model"] == "Linear"
    assert "−" in hidden["copy"] or "-2" in hidden["copy"]


def test_series_options_cannot_override_graph_or_share_a_hidden_fit():
    raw = '[["signal",null,null,{"x_col":"rogue","fit_model":"Linear","group_col":"wrong"}]]'
    saved = series_fits.parse(raw)
    restored = replace(series_fits.DEFAULT, x_col="x", y_col="y", other_fits=saved).for_series("signal", None)
    assert restored.x_col == "x" and not restored.group_col and restored.fit_model == "Linear"
    with pytest.raises(ValueError):
        series_fits.parse('[["a",null,null,{"fit_model":"bogus"}]]')


def test_remove_y_and_change_grouping_dont_transfer_active_fit():
    df = pd.DataFrame({"x": range(4), "a": range(4), "b": [10, 8, 6, 4],
                       "day": ["A", "B"]*2, "site": ["A", "A", "B", "B"]})
    query = {"x_col": ["x"], "y_col": ["a"], "fit_model": ["Linear"],
             "analysis_series": ['["b",null]'], "series_fits": ['[["a",null,null,{"fit_model":"Polynomial","degree":2}]]']}
    spec = _spec_from_query(df, query)
    assert spec.analysis_y_col == "a" and spec.fit_model == "Polynomial" and spec.polynomial_degree == 2
    assert spec.for_series("b", None).fit_model == "Linear"

    # The same group name in another column is not the same series.
    query.update(analysis_series=['["a","A"]'], fit_source_group=["day"], group_col=["site"], series_fits=["[]"])
    site = json.loads(_render_app_page("test", df, query, None, refresh=True))
    assert site["fit_controls"]["fit_model"] == "None"
    back = parse_qs(site["query"], keep_blank_values=True)
    back.update(group_col=["day"], fit_source_group=["site"])
    day = json.loads(_render_app_page("test", df, back, None, refresh=True))
    assert day["fit_controls"]["fit_model"] == "Linear"


def test_two_manual_functions_and_a_polynomial_export_independently(monkeypatch):
    monkeypatch.setattr(plt, "show", lambda: None)
    df = pd.DataFrame({"x":range(8), "y":np.arange(8)**2, "a":range(8), "b":range(8)})
    stored = [["a", None, None, {"fit_model":"Manual function","manual_function":"sin(x)"}],
              ["b", None, None, {"fit_model":"Manual function","manual_function":"2*x+4"}]]
    spec = _spec_from_query(df, {"x_col":["x"],"y_col":["y"],"y_cols":["a","b"],"fit_model":["Polynomial"],
                                "series_fits":[json.dumps(stored)]})
    program = generate_matplotlib_script(None, spec, embedded_csv=df.to_csv(index=False))
    namespace = {}
    try:
        exec(compile(program,"manual-functions.py","exec"),namespace)
        wave, line, parabola = namespace["ax"].lines
        np.testing.assert_allclose(wave.get_ydata(), np.sin(wave.get_xdata()))
        np.testing.assert_allclose(line.get_ydata(), 2*line.get_xdata()+4)
        np.testing.assert_allclose(parabola.get_ydata(), parabola.get_xdata()**2, atol=1e-11)
    finally:
        plt.close(namespace.get("fig"))


def test_agent_targets_new_y_before_dry_running_fit():
    from figurecheck.web.agent import _plot_context
    from figurecheck.web.help_graph import AttachmentError
    frame = pd.DataFrame({"x": range(10), "a": range(10), "b": range(10), "group": ["A", "B"] * 5})
    state = _query_from_spec("test", _spec_from_query(frame, {
        "x_col": ["x"], "y_col": ["a"], "fit_model": ["Linear"], "excluded_fit_rows": ["3"],
        "fit_label": ["Original"], "series_fits": ['[["b",null,null,{"fit_model":"Linear","fit_color":"#112233"}]]'],
    }))
    _, spec, _, choice, _ = _plot_context(frame, state, {"y_col": "b", "fit_model": "Polynomial"})
    assert choice.y_col == "b" and spec.fit_model == "Polynomial"
    assert spec.fit_color == "#112233" and not spec.excluded_fit_rows
    previous = spec.for_series("a", None)
    assert previous.fit_model == "Linear" and previous.excluded_fit_rows == ("3",)
    assert previous.fit_label == "Original"
    with pytest.raises(AttachmentError, match="Choose a group"):
        _plot_context(frame, state, {"group_col": "group", "fit_model": "Linear"})


def test_migrate_legacy_uses_one_copy_per_series():
    spec = replace(series_fits.DEFAULT, x_col="x", y_col="a", fit_model="Linear", fit_label="Label")
    migrated = series_fits.migrate(spec, [("a", None), ("b", None)])
    assert len(migrated.other_fits) == 1
    assert migrated.for_series("b", None).fit_model == "Linear"
    assert not migrated.for_series("b", None).fit_label
    assert migrated.fit_label == "Label"
