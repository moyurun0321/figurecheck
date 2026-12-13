import json
from urllib.parse import urlencode

from matplotlib.backends.backend_agg import FigureCanvasAgg
import pandas as pd
import pytest

from figurecheck.core.models import FigureSpec
from figurecheck.core.plotting import create_figure
from figurecheck.core.validation import checks
from figurecheck.web import feedback, home, inspect_plot, labs
from figurecheck.web.app import SESSIONS, _create_tutorial_session


def test_published_validation_matches_exports():
    failures = [row for row in checks(exports=True) if not row.passed]
    assert not failures


@pytest.mark.parametrize("lab", labs.EXPERIMENTS, ids=lambda lab: lab.slug)
def test_calculator_and_editable_science_example_agree(lab):
    raw = "\n".join(f"{a}\t{b}" for a, b in lab.rows)
    result = json.loads(labs.calculate_lab(urlencode({"slug": lab.slug, "measurements": raw}).encode()))
    assert result["n"] == len(lab.rows)
    assert result["equation"] == lab.analyze()[0].copy_text
    sid, location = _create_tutorial_session(lab.slug, inputs=raw)
    session = SESSIONS.pop(sid)
    assert "workspace=figure" in location
    assert session["df"].equals(lab.frame()[0])
    assert len(session["table_formulas"]) == len(lab.formulas) * len(lab.rows)
    assert labs.lab_csv(lab.slug).startswith(b"\xef\xbb\xbf")


@pytest.mark.parametrize("raw", ["1,1\n2,2\n3,0", "0,1\n1,1\n2,1", "1 1\n2 nan\n3 3", "1\t=1+1", "1 2\n" * 201])
def test_bad_measurement_input_is_not_a_spreadsheet(raw):
    data = urlencode({"slug": "arrhenius-activation-energy", "measurements": raw})
    assert "error" in json.loads(labs.calculate_lab(data.encode()))


def test_editable_homepage_is_not_mutating_global_example():
    example = home.examples()[2]
    response = [p[1] for p in example["points"]]
    response[0] = 99.8
    fields = {"slug": example["slug"], "example_y": json.dumps(response)}
    body = json.loads(home.preview(urlencode(fields).encode()))
    sid, _ = _create_tutorial_session(example["slug"], example=True, edits=fields["example_y"])
    assert SESSIONS.pop(sid)["df"].iloc[0, 1] == 99.8
    assert body["score"] != example["score"]
    assert example["points"][0][1] != 99.8


def test_inspect_log_axis_and_point_after_exclusion():
    df = pd.DataFrame({"x": [1, 10, 100, 110], "y": [2, 21, 200, 300], "unc": [2, 1, 4, 5]})
    spec = FigureSpec("x", "y", log_x=True, invert_y_axis=True, graph_type="Error bar",
                      fit_model="Linear", yerr_col="unc", excluded_fit_rows=("3",))
    fig, fit = create_figure(df, spec)
    FigureCanvasAgg(fig).draw()
    ax = fig.axes[0]
    x, y = ax.transData.transform((10, 21))
    w, h = fig.bbox.size
    point = inspect_plot.inspect(df, spec, x/w, 1-y/h, .015)
    assert point["key"] == "1" and point["x"] == 10 and point["uncertainty"] == 1
    assert point["residual"] == pytest.approx(21-fit.y_fit[1])
    assert inspect_plot.inspect(df, spec, .5, 1-(ax.bbox.y0-4)/h, .01)["axis"] == "x"


def test_report_rejects_identity_and_graph_data(caplog):
    assert "reference" in json.loads(feedback.record(b'{"message":"Graph is blank."}', "same-origin"))
    assert "diagnostics" not in caplog.text
    for body in (b'{"message":"https://example.org/app?sid=foo"}', b'{"message":"Testing","data":[3]}'):
        with pytest.raises(ValueError):
            feedback.record(body, "same-origin")
