from io import BytesIO
from urllib.parse import parse_qs, urlencode

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pytest

from figurecheck.core.codegen import generate_matplotlib_script
from figurecheck.core.plotting import create_figure
from figurecheck.web import agent, app, live_code, projects
from figurecheck.core.models import GRAPH_TYPES


FRAME = pd.DataFrame({"Time": [0, 1, 2, 3], "Altitude": [4, 9, 5, 8], "Speed": [2, 6, 1, 3]})
SETTINGS = {"x_col": "Time", "y_col": "Altitude", "fit_model": "None", "show_legend": "1"}
MEAN = 'ax.axhline(np.mean(y), color="red", linestyle="--", label="Mean")'
SECOND = 'right = ax.twinx()\nright.plot(df["Time"], df["Speed"], color="orange")\nright.set_ylabel("Speed")'


def spec_for(source, **options):
    values = {**SETTINGS, "plot_code": source, **options}
    return app._spec_from_query(FRAME, {k: [v] for k, v in values.items()})


@pytest.mark.parametrize("kind", GRAPH_TYPES)
def test_live_source_round_trips_all_chart_types(kind):
    spec = spec_for(SECOND, graph_type=kind, title="It's a \"test\"")
    text = live_code.source(spec)
    assert f"graph_type = {kind!r}" in text or "(x, y, color=" in text
    assert "y_col = 'Altitude'" in text
    assert "ax.set_title(" in text and text.endswith(SECOND)
    assert live_code.edits(spec, text) == {"plot_code": SECOND}


def test_live_edits_keep_drawing_separate_from_generated_settings():
    spec = spec_for(MEAN, title="Old", fit_model="Linear", data_color="#123456")
    source = live_code.source(spec)
    assert "ax.scatter(x, y, color='#123456')" in source
    assert live_code.edits(spec, source.replace("ax.scatter(", "ax.plot(")) == dict(graph_type="Line", plot_code=MEAN)
    draft = (source.replace("Old", "New").replace("Linear", "Polynomial")
             .replace("#123456", "#e71832").replace("show_legend = True", "show_legend = False"))
    assert live_code.edits(spec, draft) == dict(title="New", fit_model="Polynomial", data_color="#e71832",
                                               show_legend="false", plot_code=MEAN)
    assert live_code.edits(spec, SECOND) == {"plot_code": SECOND}
    assert spec_for("data:image/png;base64," + "A" * 12000).plot_code == ""


@pytest.mark.parametrize("bad", [
    "x_col = f()", "x_col = 42", "not_a_field = 'Time'", "x_col = 'Time'\nimport sys",
    "x_col = 'Time'\nax.set_title('duplicate')", "x_col = 'Time'\nax.clear()",
    "x_col = 'Time'\nax.plot(x, y, color='red')", "x_col = 'Time'\nax.scatter(f(), y, color='#123456')",
])
def test_live_settings_only_allow_expected_literal_edits(bad):
    spec = spec_for("")
    with pytest.raises(ValueError):
        live_code.edits(spec, live_code.source(spec).replace("x_col = 'Time'", bad))


def test_code_tracks_exclusions_and_project():
    source = MEAN + "\n" + SECOND
    spec = spec_for(source)
    serialized = parse_qs(app._query_from_spec("local", spec), keep_blank_values=True)
    saved = projects.serialize_web_project({"df": FRAME}, serialized)
    restored = app._spec_from_query(FRAME, saved["query"])
    assert restored.plot_code == source
    fig, _ = create_figure(FRAME, restored)
    ax, right = fig.axes
    assert right.get_ylabel() == "Speed"
    np.testing.assert_allclose(right.lines[0].get_ydata(), FRAME.Speed)
    np.testing.assert_allclose(ax.lines[-1].get_ydata(), 6.5)
    assert ax.lines[-1].get_color() == "red"
    assert "Mean" in [t.get_text() for t in ax.get_legend().texts]
    changed, _ = create_figure(FRAME.assign(Altitude=FRAME.Altitude * 2), restored)
    np.testing.assert_allclose(changed.axes[0].lines[-1].get_ydata(), 13)


@pytest.mark.parametrize("drawing", [
    'ax.hexbin(x, y, gridsize=10, mincnt=1, cmap="viridis")',
    'ax.bar(x, y)', 'ax.hist(y, bins=3)', 'ax.fill_between(x, y-1, y+1)',
    'ax.step(x,y)', 'ax.scatter(x,y, c=y, cmap="plasma")',
])
def test_custom_chart_is_exportable(drawing):
    spec = spec_for('ax.clear()\n' + drawing + '\nax.set_title("Custom")')
    fig, _ = create_figure(FRAME, spec)
    assert fig.axes[0].get_title() == "Custom"
    assert app._plotted_columns(fig) == ["Altitude"]
    buf = BytesIO()
    app._write_graph(fig, buf, {"format": "pdf"})
    assert buf.getvalue().startswith(b"%PDF")


@pytest.mark.parametrize("kind", ["Scatter", "Histogram", "Column"])
def test_python_download_reproduces_drawing(kind, monkeypatch):
    spec = spec_for(MEAN + "\n" + SECOND, graph_type=kind)
    assert spec.graph_type == kind
    original, _ = create_figure(FRAME, spec)
    script = generate_matplotlib_script(None, spec, embedded_csv=FRAME.to_csv(index=False))
    monkeypatch.setattr(plt, "show", lambda: None)
    try:
        exec(compile(script, "download.py", "exec"), {})
        ax, right = plt.gcf().axes
        np.testing.assert_allclose(original.axes[0].lines[-1].get_ydata(), ax.lines[-1].get_ydata())
        np.testing.assert_allclose(right.lines[-1].get_ydata(), FRAME.Speed)
    finally:
        plt.close("all")


@pytest.mark.parametrize("source", [
    "import os", "while True: pass", "print(x)", 'open("anything")', "ax.figure.savefig('file')",
    "ax.plot(x,y,**opts)", 'ax.plot(x,y,url="file")', 'df["Other"] = 42',
    "x = 0", "ax.__class__()", "ax.hist(y, bins=1e8)", "ax.hexbin(x,y,gridsize=10000)",
    "np.linspace(0,1,1e9)", "ax.clear()", "ax.plot(x,y)\nax.clear()", "a = np.linspace(0,1,100000000)",
    "ax.axvline(np.mean(x)/0)", "ax.axhline(0)\n"*33, "# "*3500, "ax.set_title(\n",
    "ax.plot(x, df['Missing'])", "ax.plot(x,y,linewidth=1e9)", "a = x[:, None]",
])
def test_unsupported_untrusted_code_is_rejected(source):
    with pytest.raises(ValueError):
        create_figure(FRAME, spec_for(source))


def test_ai_can_propose_code_but_cannot_execute_python():
    state = urlencode(dict(SETTINGS, plot_code=MEAN))
    assert "Applied plot_code" in agent.context(FRAME, state)
    plan = dict(tools=[], cells=[], series=[], export="", edits=[{"field": "plot_code", "value": SECOND}])
    report = agent.execute(plan, FRAME, state)
    assert report["edits"]["plot_code"] == SECOND
    assert any(step["name"] == "Graph code" for step in report["steps"])
    plan["edits"][0]["value"] = 'ax.set_title("a")\nimport sys'
    with pytest.raises(ValueError, match="Line 2"):
        agent.execute(plan, FRAME, state)
