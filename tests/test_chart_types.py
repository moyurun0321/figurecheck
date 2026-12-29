"""Category plots and distributions use the selected sheet rows, not XY fit data."""
from dataclasses import replace
from io import BytesIO, StringIO
from urllib.parse import parse_qs
import csv
import json

import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
import numpy as np
import pandas as pd
import pytest

from figurecheck.core.charts import bar_positions, chart_samples
from figurecheck.core.codegen import generate_matplotlib_script
from figurecheck.core.models import FigureSpec, SUMMARY_CHARTS
from figurecheck.core.plotting import create_figure
from figurecheck.core import chart_summary
from figurecheck.web import app, inspect_plot, projects


def sample_table():
    return pd.DataFrame({"Station": ["Delta", "Alpha", "Delta", "Next"], "A": [5., -3., 0., 6.],
                         "B": [0., 1., np.nan, 5.], "A err": [.1, .2, .3, .4], "unc B": [1., 2., 3., 4.]})


@pytest.mark.parametrize("kind", SUMMARY_CHARTS)
def test_chart_export_replays_the_same_plot_and_round_trips(kind, monkeypatch):
    df = sample_table()
    spec = FigureSpec("Station", "A", y_cols=("B",), yerr_col="A err", series_errors=(("B", "unc B"),),
                      graph_type=kind, histogram_bins=3, histogram_percent=True, fit_model="Linear",
                      data_colors=(("B", None, None, "#aa3366"),), show_residuals=True)
    query = parse_qs(app._query_from_spec("test", spec), keep_blank_values=True)
    payload = projects.serialize_web_project({"df":df}, query)
    restored, _, _, _, settings, _ = projects.restore_web_project(payload)
    actual = app._spec_from_query(restored, settings)
    assert actual.graph_type == kind and actual.histogram_bins == 3 and actual.histogram_percent
    assert actual.fit_model == "Linear"  # Retained for a later XY chart, not drawn here.
    fig, fit = create_figure(restored, actual)
    try:
        assert not fit and len(fig.axes) == 1
        assert app._plotted_columns(fig) == ["A", "B"]
        for ext, signature in (("png", b"\x89PNG"), ("svg", b"<?xml"), ("pdf", b"%PDF"), ("jpeg", b"\xff\xd8")):
            output = BytesIO()
            app._write_graph(fig, output, {"format": ext})
            assert output.getvalue().startswith(signature)
        source = generate_matplotlib_script(None, actual, embedded_csv=df.to_csv(index=False))
        assert "import figurecheck" not in source and "from figurecheck" not in source
        namespace = {}
        monkeypatch.setattr(plt, "show", lambda: None)
        exec(source, namespace)
        output = namespace["fig"]
        assert len(output.axes[0].patches) == len(fig.axes[0].patches)
        for before, after in zip(fig.axes[0].patches, output.axes[0].patches):
            np.testing.assert_allclose(before.get_path().vertices, after.get_path().vertices)
            np.testing.assert_allclose(before.get_facecolor(), after.get_facecolor())
            assert before._figurecheck_reading == after._figurecheck_reading
        assert any(np.allclose(p.get_facecolor()[:3], [170/255, 51/255, 102/255]) for p in fig.axes[0].patches)
    finally:
        fig.clear()
        plt.close("all")


@pytest.mark.parametrize("raw", [b"Velocity\n0\n1\n2\n3\n4", b"0\n1\n2\n3\n4"])
def test_single_column_keeps_first_observation_and_counts_boundary_once(raw):
    df = app._read_table_bytes("single.csv", raw)
    assert df.shape == (5, 1)
    spec = app._spec_from_query(df, {})
    assert spec.graph_type == "Histogram" and spec.y_label == "Count"
    samples, edges = chart_samples(df, replace(spec, histogram_bins=2))
    np.testing.assert_allclose(edges, [0,2,4])
    assert samples[0].counts.tolist() == [2,3]
    loaded = app._render_app_page("one", df, {"histogram_bins": ["2"]}, "values.csv", refresh=True)
    result = json.loads(loaded)
    assert result["has_points"] and result["plotted"] == list(df)
    assert "2 equal intervals" in result["parts"]["overview"]
    assert "Pearson" not in result["parts"]["overview"] and not result["copy"]


def test_percentages_normalize_each_sample_and_use_the_same_edges():
    df = pd.DataFrame({"A": [0., 1., 2., np.nan, 2.], "B": [np.nan, 3., 6., np.nan, np.nan]})
    spec = FigureSpec("B", "A", y_cols=("B",), graph_type="Histogram", histogram_bins=3, histogram_percent=True)
    samples, edges = chart_samples(df, spec)
    assert edges.tolist() == [0, 2, 4, 6]
    assert [s.counts.tolist() for s in samples] == [[2, 2, 0], [0, 1, 1]]
    fig, _ = create_figure(df, spec)
    assert [p.get_height() for p in fig.axes[0].patches] == [50,50,0,0,50,50]
    fig.clear()
    rows = list(csv.reader(StringIO(chart_summary.csv_bytes(df, spec).decode("utf-8-sig"))))
    assert ["Count", "4"] in rows and ["Count", "2"] in rows
    assert ["4.0", "6.0", "True", "1", "50.0"] in rows
    samples, _ = chart_samples(df, replace(spec, hidden_series=("A",)))
    assert [s.column for s in samples] == ["B"]


def test_identical_values_and_grouped_histograms_do_not_lose_rows():
    df = pd.DataFrame({"Run": ["D", "A", "B", "D"], "Size": [4,4,4,4]})
    spec = FigureSpec("Run", "Size", graph_type="Histogram", group_col="Run",
                      group_merge_rules=(("Earlier", ("A", "B")),))
    samples, edges = chart_samples(df, spec)
    assert edges[0] < 4 < edges[-1]
    assert {s.group: sum(s.counts) for s in samples} == {"D":2, "Earlier":2}
    spec = replace(spec, graph_type="Box plot")
    samples, _ = chart_samples(df, spec)
    assert all(s.box["med"] == 4 for s in samples)


@pytest.mark.parametrize("kind", ["Scatter", "Histogram", "Column"])
def test_category_names_survive_project_and_script_without_changing_the_keys(kind, monkeypatch):
    df = pd.DataFrame({"Time":[1,2,3,4,5,6], "Score":[2,3,5,8,9,12],
                       "Award":[None,"Gold","Silver",None,"Gold","Silver"]})
    spec = FigureSpec("Time", "Score", graph_type=kind, group_col="Award",
                      group_names=(("(blank)", "No award"), ("Gold", "Top group")),
                      data_colors=(("Score","(blank)","Award","#09a47a"),),
                      analysis_group="(blank)", hidden_series=("Gold",))
    query = parse_qs(app._query_from_spec("test", spec), keep_blank_values=True)
    data, _, _, _, settings, _ = projects.restore_web_project(projects.serialize_web_project({"df":df}, query))
    actual = app._spec_from_query(data, settings)
    assert actual.group_names == spec.group_names
    assert data["Award"].isna().sum() == 2
    choices = app._series_choices(data, actual)
    assert [(item.label,item.caption) for item in choices] == [("(blank)","No award"), ("Silver","Silver")]
    html = app._series_style_rows(choices, actual)
    assert 'value="(blank)"' in html and 'Data color: No award' in html and "#09a47a" in html
    fig, _ = create_figure(data, actual)
    try:
        monkeypatch.setattr(plt, "show", lambda: None)
        scope = {}
        exec(generate_matplotlib_script(None, actual, embedded_csv=data.to_csv(index=False)), scope)
        for graph in (fig, scope["fig"]):
            legend = graph.axes[0].get_legend_handles_labels()[1]
            assert "No award" in legend and "Silver" in legend
            assert not {"Gold", "Top group", "(blank)"}.intersection(legend)
    finally:
        fig.clear()
        plt.close("all")


def test_display_names_do_not_hide_or_merge_other_series():
    df = pd.DataFrame({"Time":[0,1,2,3], "A":[1,3,4,5], "B":[6,2,1,4], "Exp":["a","a","b","b"]})
    spec = FigureSpec("Time","A",y_cols=("B",),group_col="Exp",group_names=(("b","Control <b>"),))
    choices = app._series_choices(df, spec)
    assert {item.caption for item in choices} == {"A: a", "B: a", "A: Control <b>", "B: Control <b>"}
    assert "Control &lt;b&gt;" in app._series_style_rows(choices,spec)
    assert app._series_choices(df, replace(spec, group_names=()))[1].token == choices[1].token
    for raw in ('"x"', '[1]', '[["a","_hidden"]]', '[["a","first\\nnext"]]'):
        with pytest.raises(ValueError, match="category name"):
            app._group_names(raw)


@pytest.mark.parametrize("kind", ["Column", "Bar"])
def test_categories_keep_sheet_order_and_per_series_error_sizes(kind):
    df = sample_table()
    spec = app._spec_from_query(df, {"graph_type":[kind], "x_col":["Station"], "y_col":["A"],
                                    "y_cols":["B"], "yerr_col":["A err"], "yerr_for:B":["unc B"]})
    samples, _ = chart_samples(df, spec)
    ticks, positions = bar_positions(df, spec, samples)
    assert ticks == ["Delta", "Alpha", "Delta", "Next"]
    assert list(positions.values()) == [0,1,2,3]
    assert samples[0].values.tolist() == [5.,-3.,0.,6.]
    assert samples[1].errors[0].tolist() == [1.,2.,4.]
    assert samples[0].errors[0].tolist() == [.1,.2,.3,.4]
    fig, _ = create_figure(df, spec)
    ax = fig.axes[0]
    assert len(ax.patches) == 7
    bounds = ax.get_xlim() if kind == "Bar" else ax.get_ylim()
    assert bounds[0] < -3 < 0 < 6 < bounds[1]
    assert [t.get_text() for t in (ax.get_yticklabels() if kind == "Bar" else ax.get_xticklabels())] == ticks
    fig.clear()


def test_first_import_of_named_measurements_and_uncertainty():
    df = sample_table()[["Station", "A", "A err"]]
    spec = app._spec_from_query(df, {})
    assert (spec.x_col, spec.y_col, spec.graph_type, spec.yerr_col) == ("Station","A","Column","A err")
    assert spec.title == "A by Station"
    df["A err"] = [-1,0,0,0]
    with pytest.raises(ValueError, match="nonnegative"):
        chart_samples(df, spec)


@pytest.mark.parametrize("kind", SUMMARY_CHARTS)
def test_chart_inspection_resolves_real_artists(kind):
    df = sample_table()
    spec = FigureSpec("Station", "A", graph_type=kind, histogram_bins=3)
    fig, _ = create_figure(df, spec)
    FigureCanvasAgg(fig).draw()
    patch = fig.axes[0].patches[0]
    centre = patch.get_window_extent().get_points().mean(axis=0) / fig.bbox.size
    reading = inspect_plot.inspect(df, spec, float(centre[0]), float(1-centre[1]), .02)
    assert reading == patch._figurecheck_reading
    assert reading["kind"] in ("bar","bin","box","violin")
    if kind == "Violin plot":
        assert reading["kind"] == "violin" and "Median" in reading["detail"]
    if reading["kind"] == "bar":
        assert reading["key"] == "0" and "Delta" in reading["detail"]
    fig.clear()


@pytest.mark.parametrize("kind", ["Stacked bar", "Stacked column"])
def test_signed_stacks_preserve_rows_and_have_independent_bases(kind):
    df = pd.DataFrame({"label": ["A", "B", "A", "C"], "low": [2, -4, 6, None],
                       "mid": [-3, -1, 2, 9], "high": [4, 7, 1, 4]})
    spec = FigureSpec("label", "low", y_cols=("mid", "high"), graph_type=kind)
    fig, _ = create_figure(df, spec)
    bars = fig.axes[0].patches
    assert len(bars) == 11
    start = [bar.get_x() if kind == "Stacked bar" else bar.get_y() for bar in bars]
    assert start == [0, 0, 0, 0, -4, 6, 0, 2, 0, 8, 9]
    assert bars[-1]._figurecheck_reading["key"] == "3"
    assert "C: 4" in bars[-1]._figurecheck_reading["detail"]
    assert "13" in bars[-1]._figurecheck_reading["detail"]
    fig.clear()


@pytest.mark.parametrize("values", [[1], [2, 2, 2]])
def test_constant_violin_reports_values_without_inventing_spread(values):
    df = pd.DataFrame({"reading": values})
    spec = FigureSpec("reading", "reading", graph_type="Violin plot")
    fig, _ = create_figure(df, spec)
    FigureCanvasAgg(fig).draw()
    assert not fig.axes[0].patches and app._plotted_columns(fig) == ["reading"]
    centre = fig.axes[0].transData.transform([0, values[0]]) / fig.bbox.size
    reading = inspect_plot.inspect(df, spec, float(centre[0]), float(1-centre[1]), .02)
    assert reading["kind"] == "violin" and str(len(values)) in reading["detail"]
    fig.clear()


@pytest.mark.parametrize("kind", ["Area", "Step"])
def test_numeric_chart_draws_sorted_points_fit_and_uncertainty_in_export(monkeypatch, kind):
    df = pd.DataFrame({"x": [3, 1, 2, 4], "y": [6, 2, 4, 8], "err": [.5, .2, .3, .1]})
    spec = FigureSpec("x", "y", graph_type=kind, yerr_col="err", fit_model="Linear", show_line_markers=False)
    restored = app._spec_from_query(df, parse_qs(app._query_from_spec("test", spec)))
    assert restored.graph_type == kind and restored.yerr_col == "err"
    fig, fit = create_figure(df, restored)
    assert fit.model == "Linear"
    namespace = {}
    monkeypatch.setattr(plt, "show", lambda: None)
    try:
        exec(generate_matplotlib_script(None, restored, embedded_csv=df.to_csv(index=False)), namespace)
        for output in [fig, namespace["fig"]]:
            ax = output.axes[0]
            assert len(ax.collections) == (2 if kind == "Area" else 1)
            line = next(line for line in ax.lines if line.get_label() == "Data")
            np.testing.assert_allclose(line.get_xdata(), [1, 2, 3, 4])
            assert line.get_drawstyle() == ("steps-post" if kind == "Step" else "default")
            assert line.get_marker() in (None, "None")
    finally:
        fig.clear()
        plt.close("all")


def test_too_many_bars_rejected_without_truncation():
    df = pd.DataFrame({"Time": range(501), "Temperature": range(501)})
    with pytest.raises(ValueError, match="500"):
        chart_samples(df, FigureSpec("Time", "Temperature", graph_type="Column"))
    assert len(df) == 501


@pytest.mark.parametrize("group,limit", [("", "500"), ("Time", "50")])
def test_saved_view_over_chart_limit_is_still_editable(group, limit):
    df = pd.DataFrame({"Time":range(502), "Value":range(502)})
    query = {"x_col":["Time"], "y_col":["Value"], "group_col":[group], "graph_type":["Column"],
             "series_visibility_present":["1"], "visible_series":["Data"]}
    body = app._render_app_page("recover", df, query, "measurements.csv").decode()
    assert 'id="figure-form"' in body and 'data-chart-error="' in body
    assert limit in body.split('data-chart-error="', 1)[1].split('"', 1)[0]
    assert "502 rows" in body
    # Changing only the chart and grouping must recover all observations.
    query.update(graph_type=["Histogram"], group_col=[""])
    result = json.loads(app._render_app_page("recover",df,query,"measurements.csv",refresh=True))
    assert result["plotted"] == ["Value"] and "502" in result["parts"]["overview"]


def test_single_numeric_column_uses_row_numbers_as_default_bar_labels():
    df = pd.DataFrame({"Weight":[7,5,9]})
    spec = app._spec_from_query(df, {"graph_type":["Bar"]})
    ticks, _ = bar_positions(df, spec, chart_samples(df, spec)[0])
    assert ticks == ["Row 1", "Row 2", "Row 3"]
    assert spec.y_label == "Row" and spec.x_label == "Weight"


def test_summary_download_records_provenance_and_neutralizes_spreadsheet_strings():
    df = pd.DataFrame({"=Temperature":[15.,16.,17.]})
    spec = app._spec_from_query(df, {})
    payload = app._stats_csv(df, "=file.csv", spec, app.WebSettings())
    rows = list(csv.reader(StringIO(payload.decode("utf-8-sig"))))
    assert ["FigureCheck version", app.WEB_VERSION] in rows
    assert ["Source file", "'=file.csv"] in rows and ["Series", "'=Temperature"] in rows
