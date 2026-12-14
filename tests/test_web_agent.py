from io import BytesIO
import json
from urllib.parse import parse_qs, urlencode

import numpy as np
import pandas as pd
import pytest

from figurecheck.core.codegen import generate_matplotlib_script
from figurecheck.core.plotting import create_figure
from figurecheck.web import agent, app, help_chat, help_graph
from figurecheck.web.calculated import derive


def plan(*tools, **options):
    return {"answer": "Plan", "tools": list(tools), "edits": [], "cells": [],
            "series": [], "export": "", **options}


def state(**kwargs):
    return urlencode({"settings_present": "1", "x_col": "x", "y_col": "y", **kwargs}, doseq=True)


def test_compare_fits_handles_repeated_x_and_rejects_undefined_domains():
    x = np.repeat(np.linspace(-4.0, 4.0, 21), 2)
    data = pd.DataFrame({"x": x, "y": x*x - 3*x + 1})
    report = agent.execute(plan("statistics", "apply_best", "outliers", "review", "publication", export="PDF"),
                           data, state())
    assert report["scores"][0]["label"] == "Quadratic"
    assert report["scores"][0]["rmse"] < 1e-10
    assert len(report["scores"]) == 3
    assert report["edits"]["fit_model"] == "Polynomial" and report["edits"]["degree"] == "2"
    assert not report["points"]
    assert report["export"] == "PDF"
    assert "42 included" in report["steps"][0]["detail"]
    assert "Review figure" in [item["name"] for item in report["steps"]]
    tiny = agent.execute(plan("apply_best"), data.iloc[:8], state())
    assert not tiny["scores"] and not tiny["edits"]


def test_selected_groups_and_ranges_control_analysis():
    x = np.tile(np.arange(1, 24), 2)
    frame = pd.DataFrame({"x": x, "y": np.r_[x[:23] ** 2, 2 * x[23:]], "Group": ["A"]*23 + ["B"]*23})
    query = state(group_col="Group", analysis_series=json.dumps(["y", "B"]), x_range_min=4,
                  excluded_fit_rows="30")
    result = agent.execute(plan("apply_best", "compare_series", series=["A", "B"]), frame, query)
    assert "19 included" in result["steps"][0]["detail"]
    assert result["edits"]["fit_model"] == "Linear"
    assert "Welch" in result["steps"][1]["detail"]
    with pytest.raises(ValueError, match="visible"):
        agent.execute(plan("compare_series", series=["A", "B"]), frame,
                      query + "&series_visibility_present=1&visible_series=B")


def test_agent_only_proposes_changes_and_never_drops_points():
    x = np.arange(1.0, 24.0)
    data = pd.DataFrame({"x": x, "y": 2*x})
    data.loc[11, "y"] = 200
    original = data.copy()
    report = agent.execute(plan("outliers"), data, state(fit_model="Linear"))
    assert {"row": "11", "position": 12, "x": "12", "y": "200"} in report["points"]
    assert report["canExclude"]
    assert not agent.execute(plan("outliers"), data, state())["canExclude"]
    assert not report["edits"]
    pending = agent.execute(plan(cells=[{"address": "B12", "value": 24}]), data, state())
    assert pending["cells"] == {"B12": "24"}
    for cell in ({"address": "B12", "value": "=SUM(A1:A3)"}, {"address": "B100", "value": 0},
                 {"address": "A1", "value": np.inf}):
        with pytest.raises(ValueError):
            agent.execute(plan(cells=[cell]), data, state())
    for unsafe in (plan("delete_rows"), plan(export="other"), plan(edits=[{"field":"sid","value":"bad"}])):
        with pytest.raises(ValueError):
            agent.execute(unsafe, data, state())
    pd.testing.assert_frame_equal(data, original)


@pytest.mark.parametrize("intent", ["agent", "plot"])
@pytest.mark.parametrize("blank", [True, False])
def test_explicit_equation_creates_an_independent_project_without_model(monkeypatch, intent, blank):
    frame = app.blank_data_table() if blank else pd.DataFrame({"Time": [5, 6], "Height": [8, 9]})
    original = frame.copy()
    sessions = {}
    monkeypatch.setattr(app, "SESSIONS", sessions)
    monkeypatch.setenv("OPENAI_API_KEY", "mock")
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **k: pytest.fail("Unexpected model call"))
    sid, _ = app._create_web_session(frame, "Original.csv", {"workspace_mode": "Pro"})
    body = json.dumps({"question": "Create a graph of y=x^2 from 0 to 10", "intent": intent,
                       "workspace": sid, "table": sid, "state": state()}).encode()
    status, output = help_chat.respond(BytesIO(body), str(len(body)), "application/json", "same-origin",
                                       sessions=sessions, read_table=None, create_session=app._create_web_session)
    reply = json.loads(output)
    assert status == 200 and reply["mode"] == "local"
    graph = reply["graph"]
    assert graph["domain"] == [0, 10] and graph["rows"] == 401
    query = parse_qs(graph["url"].split("?")[1])
    new = sessions[query["sid"][0]]
    assert len(sessions) == 2 and new["settings"]["workspace_mode"] == "Pro"
    pd.testing.assert_frame_equal(sessions[sid]["df"], original)
    spec = app._spec_from_query(new["df"], query)
    fig, _ = create_figure(new["df"], spec)
    x, y = fig.axes[0].lines[0].get_data()
    np.testing.assert_allclose(x, np.linspace(0, 10, 401))
    np.testing.assert_allclose(y, x**2)


def test_equation_routing_distinguishes_overlays_and_fit_requests():
    assert help_graph.explicit_curve("Plot y = x² from −2 to 2")["lower"] == -2
    assert help_graph.explicit_curve("Graph f(x) = sin(x) from 0 to 6.28.")["upper"] == 6.28
    for question in ("How do I plot y=x^2 from 0 to 10?", "Overlay y=x^2 from 0 to 10",
                     "Fit y=x^2 from 0 to 10", "Plot y=x^2 from 0 to 10 and export"):
        assert help_graph.explicit_curve(question) is None


def test_planner_can_create_curves_without_an_existing_series(monkeypatch):
    curve = {"expression": "sin(x)", "lower": -2, "upper": 2}
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **k: plan(curve=curve))
    created = []

    def create(frame, *_):
        created.append(frame)
        return "test", ""

    def run():
        return help_chat._run_agent("Graph a sine wave", [], "luna", "", "", app.blank_data_table(),
                                    state(), create_session=create)

    assert run()["graph"]["domain"] == [-2, 2]
    np.testing.assert_allclose(created[0].y, np.sin(created[0].x))
    curve["expression"] = "1/x"
    with pytest.raises(help_graph.AttachmentError, match="X range"):
        run()
    assert len(created) == 1


def test_agent_endpoint_limits_calls_repairs_and_preserves_session(monkeypatch):
    frame = pd.DataFrame({"x": range(1, 20), "y": np.arange(1, 20)**2})
    sessions = {"private-session": {"df": frame}}
    monkeypatch.setenv("OPENAI_API_KEY", "mock")
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    calls = []
    outputs = []

    def fake(question, history, lesson, mode, summary, image, *, stage):
        assert "private-session" not in summary
        calls.append((stage, summary))
        return outputs.pop(0)

    def post(**options):
        body = json.dumps({"question": "Choose a fit", "intent": "agent", "workspace": "private-session",
                           "table": "private-session", "state": state(), **options}).encode()
        status, payload = help_chat.respond(BytesIO(body), str(len(body)), "application/json", "same-origin",
                                            sessions=sessions, read_table=None, create_session=None)
        return status, json.loads(payload)

    monkeypatch.setattr(help_chat, "_ask", fake)
    assert post(table="")[0] == 400 and calls == []
    outputs.extend([plan("apply_best"), {"answer": "The quadratic leads."}])
    status, reply = post()
    assert status == 200 and reply["answer"] == "The quadratic leads."
    assert calls[0][0] == "plan" and calls[1][0] == "explain"
    assert "Quadratic" in calls[1][1] and "19,361" not in calls[1][1]
    outputs.extend([plan("remove"), plan("apply_best")])
    status, reply = post()
    assert status == 200 and reply["agent"]["steps"][0]["name"] == "Revise plan"
    assert len(calls) == 4 and "Validation failed" in calls[-1][1]
    outputs.extend([plan("remove"), plan("delete")])
    assert post()[0] == 400 and len(calls) == 6
    assert len(sessions) == 1 and len(frame) == 19

    outputs.append({"answer": "Summary.", "edits": [{"field": "title", "value": "Not requested"}]})
    status, reply = post(preset="inspect")
    assert status == 200 and calls[-1][0] == "explain" and len(calls) == 7
    assert not reply["agent"]["edits"] and reply["agent"]["steps"]
    assert post(preset="not-a-tool")[0] == 400


def test_calculate_and_plot_whole_column_is_append_only(monkeypatch):
    x = np.arange(315)
    data = pd.DataFrame({"x": x, "y": (x-100)/50})
    data.loc[8, "y"] = np.nan
    request = {"name": "Brightness", "source": "y", "expression": "10^(-0.4*x)"}
    result = agent.execute(plan(calculate={**request, "axis": "y"}), data, state(title="y vs x", x_label="x", y_label="y"))
    assert result["edits"]["y_col"] == "Brightness"
    assert result["edits"]["title"] == "Brightness vs x"
    assert result["edits"]["yerr_col"] == ""
    assert "Brightness" not in data
    session = {"df": data, "table_formulas": {("1", "x"): "=1"}}
    monkeypatch.setitem(app.SESSIONS, "brightness", session)
    query = {"sid": ["brightness"], "append_calculation": [json.dumps(request)],
             "source_stamp": [result["column"]["stamp"]]}
    with pytest.raises(ValueError, match="changed"):
        app._save_sheet({**query, "source_stamp": ["stale"]})
    preview = json.loads(app._save_sheet(query))
    assert len(preview["values"]) == app.TABLE_PREVIEW_ROWS and preview["values"][8] == ""
    assert session["df"].loc[100, "Brightness"] == 1
    np.testing.assert_allclose(session["df"]["Brightness"], 10**(-.4*data.y), equal_nan=True)
    pd.testing.assert_frame_equal(session["df"][["x", "y"]], data)
    assert session["table_formulas"] == {("1", "x"): "=1"}
    with pytest.raises(ValueError, match="already exists"):
        app._save_sheet(query)
    for expression in ("unknown(x)", "1/x", "x.real"):
        with pytest.raises(ValueError):
            derive(data, {**request, "expression": expression})


def test_add_second_function_renders_two_real_series_and_can_be_retried(monkeypatch):
    x = np.linspace(0, 10, 401)
    frame = pd.DataFrame({"x": x, "y": x**2})
    session = {"df": frame, "table_formulas": {}, "filename": "Theoretical curve.csv"}
    monkeypatch.setitem(app.SESSIONS, "quadratic", session)
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: pytest.fail("Unexpected model call"))
    original = state(sid="quadratic", title="y = x²", graph_type="Line", series_visibility_present=1,
                     visible_series="Data", legend_settings_present=1)
    prompt = "on another series, i want y=100-x^2"
    reply = help_chat._run_agent(prompt, [], "luna", "", "", frame, original)
    report = reply["agent"]
    assert "y_col" not in report["edits"]
    assert report["plotted"] == ["y", "y = 100-x²"]
    assert report["seriesLabels"] == ["y = x²", "y = 100-x²"]
    col = report["column"]
    app._save_sheet({"sid": ["quadratic"], "append_calculation": [json.dumps(col["request"])],
                     "source_stamp": [col["stamp"]]})
    edited = {**parse_qs(original), **report["edits"]}
    preview = json.loads(app._refresh_figure(urlencode(edited, doseq=True).encode()))
    assert preview["plotted"] == report["plotted"]
    data = session["df"]
    spec = app._spec_from_query(data, parse_qs(preview["query"], keep_blank_values=True))
    figure, _ = create_figure(data, spec)
    first, second = figure.axes[0].lines
    assert first.get_color() != second.get_color()
    np.testing.assert_allclose(first.get_ydata(), x**2)
    np.testing.assert_allclose(second.get_ydata(), 100-x**2)
    assert figure.axes[0].get_legend_handles_labels()[1] == ["y = x²", "y = 100-x²"]
    retry = help_chat._run_agent("Add y = 100 - x²", [], "luna", "", "", data, preview["query"])
    assert "column" not in retry["agent"]
    assert retry["agent"]["plotted"] == report["plotted"]
    assert retry["agent"]["edits"]["y_cols"] == ["y = 100-x²"]
    third = help_chat._run_agent("Add y=x^3", [], "luna", "", "", data, preview["query"])
    assert third["agent"]["edits"]["y_cols"] == ["y = 100-x²", "y = x³"]
    assert third["agent"]["edits"]["title"] == "y = x² and y = 100-x² and y = x³"
    assert agent.series_request("Plot y=x^2", frame, original) is None


def test_show_both_recovers_previous_replacement_without_duplicating_data():
    x = np.arange(11)
    frame = pd.DataFrame({"x": x, "y": x**2, "100 - x^2": 100-x**2})
    old = state(y_col="100 - x^2", title="y = x²", series_visibility_present=1, visible_series="Data")
    for text in ("i wanted both though", "Show both series", "on another series, i want y=100-x^2"):
        report = help_chat._run_agent(text, [], "luna", "", "", frame, old)["agent"]
        assert "column" not in report
        assert report["edits"]["y_cols"] == ["y"]
        assert report["plotted"] == ["100 - x^2", "y"]
    frame.loc[1, "100 - x^2"] = 75
    with pytest.raises(help_graph.AttachmentError):
        help_chat._run_agent("add y=100-x^2", [], "luna", "", "", frame, old)


def test_planner_add_series_preserves_hidden_columns_and_rejects_x():
    frame = pd.DataFrame({"x": range(5), "y": range(5), "hidden": range(5), "more": range(10, 15)})
    current = state(y_cols="hidden", series_visibility_present=1, visible_series="y")
    report = agent.execute(plan("add_series", series=["more"]), frame, current)
    assert report["edits"]["y_cols"] == ["hidden", "more"]
    assert report["edits"]["visible_series"] == ["y", "more"]
    assert report["plotted"] == ["y", "more"]
    with pytest.raises(ValueError):
        agent.execute(plan("add_series", series=["x"]), frame, current)
    assert agent.series_request("Show both", frame, current) is None


def test_calculation_preview_and_undo_preserve_source_and_formulas(monkeypatch):
    frame = pd.DataFrame({"x": np.arange(401), "y": np.arange(401) ** 2})
    session = {"df": frame, "table_formulas": {("0", "x"): "=0"}, "filename": "Values.csv"}
    monkeypatch.setitem(app.SESSIONS, "large", session)
    request = {"name": "Double", "source": "y", "expression": "2*x"}
    _, stamp = derive(frame, request)
    change = {"sid": "large", "append_calculation": json.dumps(request), "source_stamp": stamp}
    query = parse_qs(urlencode(change))
    preview = json.loads(app._refresh_figure(urlencode({**change, "x_col": "x", "y_col": "Double"}).encode()))
    assert preview["plotted"] == ["Double"] and session["df"] is frame
    result = json.loads(app._save_sheet(query))
    assert session["df"]["Double"].iloc[-1] == 320000 and result["undo"]
    undo = {"sid": ["large"], "undo_calculation": [result["undo"]]}
    with pytest.raises(ValueError, match="protect"):
        app._save_sheet({**undo, "undo_calculation": ["made-up"]})
    assert "Double" in session["df"]
    json.loads(app._save_sheet(undo))
    pd.testing.assert_frame_equal(frame, session["df"])
    assert session["table_formulas"] == {("0", "x"): "=0"}
    again = json.loads(app._save_sheet(query))
    assert again["undo"] != result["undo"]
    with pytest.raises(ValueError, match="protect"):
        app._save_sheet(undo)
    app._save_sheet({"sid": ["large"], "table_column": ["x", "y", "Double"], "table_row_position": ["0"],
                     "table_cell": ["0", "0", "123"]})
    with pytest.raises(ValueError, match="protect"):
        app._save_sheet({**undo, "undo_calculation": [again["undo"]]})
    assert session["df"]["Double"].iloc[0] == 123


def test_read_only_agent_cannot_mutate_session_or_force_new_graph(monkeypatch):
    frame = pd.DataFrame({"x": range(12), "y": np.arange(12)**2})
    outputs = [plan("apply_best", "publication", edits=[{"field": "title", "value": "Surprise"}],
                    curve={"lower": 0, "upper": 10, "expression": "x^3"}, cells=[{"address":"A1", "value": 45}],
                    calculate={"name":"Double","source":"x","expression":"2*x","axis":"y"}, export="PDF"),
               {"answer": "Quadratic."}]
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **k: outputs.pop(0))
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    result = help_chat._run_agent("Compare fits, but don't change my graph.", [], "luna", "", "", frame, state())
    report = result["agent"]
    assert report["readOnly"] and report["scores"][0]["label"] == "Quadratic"
    assert not report["edits"] and not report["export"] and "column" not in report and "cells" not in report
    assert "graph" not in result
    assert help_chat._read_only("Use my table to explain the slope and intercept.")
    assert not help_chat._read_only("Explain this and then plot the best fit.")


def test_each_y_has_its_own_uncertainty_and_gradient_bounds():
    frame = pd.DataFrame({"x": [0, 1, 2], "y": [1, 3, 5], "y2": [2, 5, 8],
                          "a": [.1]*3, "b": [.4]*3})
    query = parse_qs(state(y_cols="y2", graph_type="Error bar", analysis_y_col="y2",
                           yerr_col="a", show_gradient_bounds=1, **{"yerr_for:y2": "b"}))
    spec = app._spec_from_query(frame, query)
    assert spec.error_for("y") == "a" and spec.error_for("y2") == "b"
    fig, _ = create_figure(frame, spec)
    assert len(fig.axes[0].containers) == 2
    first, second = fig.axes[0].containers
    np.testing.assert_allclose(first.lines[2][0].get_segments()[0][:, 1], [.9, 1.1])
    np.testing.assert_allclose(second.lines[2][0].get_segments()[0][:, 1], [1.6, 2.4])
    clean = app._clean_series(frame, spec, "y2", None)
    gradient, _ = app._gradient_uncertainty_result(clean, spec, "y2")
    assert gradient.absolute_uncertainty == pytest.approx(.4)
    exported = parse_qs(app._query_from_spec("test", spec))
    project = app.serialize_web_project({"df": frame}, exported)
    data, _, _, _, restored, _ = app.restore_web_project(project)
    assert app._spec_from_query(data, restored).series_errors == (("y2", "b"),)
    assert b'name="yerr_for:y2"' in app._render_app_page("test", data, restored, "test.csv")
    script = generate_matplotlib_script(None, spec, embedded_csv=frame.to_csv(index=False))
    compile(script, "plot.py", "exec")
    assert "series_errors = {'y2': 'b'}" in script
    assert "series_errors.get(analysis_y_col)" in script


def test_agent_gradients_agree_with_figure_and_refuse_impossible_bounds():
    frame = pd.DataFrame({"x": [0, 1, 2], "y": [1, 3, 5], "Error": [.1, .1, .1]})
    report = agent.execute(plan("gradients"), frame, state())
    assert "Minimum 1.9" in report["steps"][-1]["detail"]
    assert "maximum 2.1" in report["steps"][-1]["detail"]
    spec = app._spec_from_query(frame, parse_qs(state(**report["edits"])))
    assert spec.show_gradient_bounds and spec.graph_type == "Error bar" and spec.yerr_col == "Error"
    fig, _ = create_figure(frame, spec)
    labels = fig.axes[0].get_legend_handles_labels()[1]
    assert any("Minimum gradient" in label for label in labels)
    assert any("Maximum gradient" in label for label in labels)
    frame.loc[1, "y"] = 10
    invalid = agent.execute(plan("gradients"), frame, state())
    assert "show_gradient_bounds" not in invalid["edits"]
    assert "No straight line" in invalid["steps"][-1]["detail"]
    missing = agent.execute(plan("gradients"), frame.drop(columns="Error"), state())
    assert missing["edits"] == {} and "Y-error" in missing["steps"][-1]["detail"]


def test_reference_layers_round_trip_to_plot_and_python():
    frame = pd.DataFrame({"x": range(10), "y": range(10)})
    guides = [{"kind": k, "value": val, "end": end, "label": k, "color": "#105bb6"}
              for k, val, end in [("curve", "0.5*x^2", ""), ("x", "3", ""), ("y_band", "4", "5")]]
    result = agent.execute(plan(guides=guides), frame, state())
    spec = app._spec_from_query(frame, parse_qs(state(**result["edits"])))
    saved = app.serialize_web_project({"df": frame}, parse_qs(app._query_from_spec("test", spec)))
    restored, _, _, _, query, _ = app.restore_web_project(saved)
    loaded = app._spec_from_query(restored, query)
    assert loaded.guides == spec.guides and len(spec.guides) == 3
    fig, _ = create_figure(frame, loaded)
    assert {"curve", "x", "y_band"}.issubset(fig.axes[0].get_legend_handles_labels()[1])
    script = generate_matplotlib_script(None, spec, embedded_csv=frame.to_csv(index=False))
    compile(script, "plot.py", "exec")
    assert "ax.axhspan" in script and "ax.axvline" in script and "guide_y" in script
    assert agent.execute(plan("clear_guides"), frame, state(**result["edits"]))["edits"] == {"guides": ""}
    with pytest.raises(ValueError):
        agent.execute(plan(guides=[{**guides[0], "value": "unknown(x)"}]), frame, state())


@pytest.mark.parametrize("initial", [
    plan(answer="Please confirm the individual cell values."),
    plan(needs_sol=True),
])
def test_escalate_once_and_never_request_100_cell_confirmations(monkeypatch, initial):
    frame = pd.DataFrame({"x": range(100), "y": np.arange(100) / 100})
    calls = []
    budget = []
    def fake(question, history, lesson, mode, summary, image, *, stage):
        calls.append((mode, stage))
        if mode == "luna":
            return initial
        return plan(calculate={"source": "y", "name": "Brightness", "expression": "10^(-0.4*x)", "axis": "y"})

    monkeypatch.setattr(help_chat, "_ask", fake)
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: budget.append(advanced) or True)
    reply = help_chat._run_agent("yes.", [], "luna", "", "", frame, state())
    assert calls == [("luna", "plan"), ("sol", "plan")] and budget == [True]
    assert reply["mode"] == "sol" and reply["agent"]["edits"]["y_col"] == "Brightness"
    assert "cells" not in reply["agent"]


def test_review_uses_the_engine_and_respects_the_actual_span(monkeypatch):
    x = np.arange(1., 32.)
    frame = pd.DataFrame({"x": x, "y": .6*x*x + x})
    question = "Explain the residuals and the slope."
    answers = [plan(), {"answer": "The slope is 45672, trust me."}]
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    monkeypatch.setattr(help_chat, "_ask", lambda *args, **kwargs: answers.pop(0))
    reply = help_chat._run_agent(question, [], "luna", "", "", frame, state(fit_model="Linear"))
    assert "45672" not in json.dumps(reply)
    steps = {r["name"]: r["detail"] for r in reply["agent"]["steps"]}
    assert "unit" in steps["Review figure"]
    assert "extrapolation" in steps["Range check"]
    assert "curvature" in steps["Residual pattern"]
    assert "Pearson" in steps["Summarize data"]
    assert reply["agent"]["readOnly"] and not reply["agent"]["edits"]
    sliced = agent.execute(plan("review", "outliers"), frame,
                           state(fit_model="Cubic spline", spline_boundaries="4,10,20,24"))
    assert any("21 measurements" in s["detail"] for s in sliced["steps"])


def test_agent_uses_linked_measurements_without_disclosing_original_columns(monkeypatch):
    frame = pd.DataFrame({"x": range(10), "y": np.arange(10.)**2, "unused": ["confidential"]*10})
    key = "ba" * 8
    sessions = {"sid": {"df": frame, "analyses": {key: {
        "name": "Rate", "recipe": {"op": "derivative", "x": "x", "y": "y"}, "parent": ""}}}}
    monkeypatch.setenv("OPENAI_API_KEY", "mock")
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    calls = []

    def reply(question, history, lesson, mode, summary, image, *, stage):
        calls.append(summary)
        return plan("statistics") if stage == "plan" else {"answer": "Linear."}

    monkeypatch.setattr(help_chat, "_ask", reply)
    view = state(y_col="d(y) / d(x)", analysis_id=key)
    body = json.dumps(dict(question="Explain the derivative", intent="agent", workspace="sid", table="sid",
                           state=view)).encode()
    status, payload = help_chat.respond(BytesIO(body), str(len(body)), "application/json", "same-origin",
                                        sessions=sessions, read_table=None, create_session=None)
    assert status == 200 and len(calls) == 2
    assert all("confidential" not in message for message in calls)
    assert "d(y) / d(x)" in calls[0] and "Y mean 9" in payload.decode()
    with pytest.raises(help_graph.AttachmentError, match="linked"):
        agent.execute(plan(cells=[{"address": "A1", "value": 1}]), frame, view)
    assert frame.equals(sessions["sid"]["df"])


def test_read_only_descriptions_and_proposed_measurements_must_be_grounded(monkeypatch):
    for text in ("Analyze these measurements", "Compare my fits", "Are these outliers?",
                 "Check my data", "Calculate the slope of this line", "Is this a good fit?"):
        assert help_chat._read_only(text)
    for text in ("Compare fits and apply the best", "Analyze this and make a second figure", "Add a column"):
        assert not help_chat._read_only(text)
    frame = pd.DataFrame({"x":range(4), "y":range(4)})
    change = plan(cells=[{"address":"B2", "value":4.2}])
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **k: change)
    for question in ("Please fix the table", "set B3 to 4.2", "Set B2 to -4.2", "Set B2 to 4.25"):
        with pytest.raises(help_graph.AttachmentError, match="Which cells"):
            help_chat._run_agent(question, [], "luna", "", "", frame, state())
    reply = help_chat._run_agent("Please change B2 to 4.20", [], "luna", "", "", frame, state())
    assert reply["agent"]["cells"] == {"B2":"4.2"} and frame.y.iloc[1] == 1
    pairs = {"source":"provided","points":[{"x":1, "y":3}, {"x":2,"y":4.2}]}
    messages = [{"role":"assistant", "content":"(1,3)"}, {"role":"user","content":"(2,4.20)"}]
    help_chat._check_pairs(pairs, messages, "also include (1, 3)")
    for question in ("plot my results", "include (3,1)", "add (1,3.1)"):
        with pytest.raises(help_graph.AttachmentError, match="couldn't match"):
            help_chat._check_pairs(pairs, messages, question)
    with pytest.raises(help_graph.AttachmentError):
        help_chat._check_pairs({"source":"example"}, [], "plot my test results")


def test_interpret_current_graph_uses_history_without_applying_model_edits(monkeypatch):
    question = "how can this be interpreted as"
    assert help_chat._read_only(question)
    frame = pd.DataFrame({"x": range(15), "y": np.linspace(1.6, 1.8, 15)})
    transcript = [{"role": "user", "content": "Make a graph based on this please"},
                  {"role": "assistant", "content": "Read the measured and predicted periods."}]
    calls = []

    def simulated(prompt, history, lesson, mode, summary, image, *, stage):
        calls.append(stage)
        assert history == transcript
        if stage == "plan":
            return plan("publication", edits=[{"field":"title","value":"Unexpected change"}], export="PDF")
        assert "Summarize data" in summary
        return {"answer": "The period increases with angle."}

    monkeypatch.setattr(help_chat, "_ask", simulated)
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    reply = help_chat._run_agent(question, transcript, "luna", "", "", frame, state())
    assert calls == ["plan", "explain"]
    assert "increases" in reply["answer"]
    assert reply["agent"]["readOnly"] and not reply["agent"]["edits"] and not reply["agent"]["export"]


def test_plain_y_error_edit_switches_graph_type_and_renders_the_selected_values():
    frame = pd.DataFrame({"x": range(15), "y": np.linspace(1.6, 1.8, 15),
                          "Measured period uncertainty (s)": [.02]*15, "Theory uncertainty (s)": [.0006]*15})
    edits = [{"field": "yerr_col", "value": "Measured period uncertainty (s)"}]
    report = agent.execute(plan(edits=edits), frame, state(graph_type="Scatter"))
    assert report["edits"]["graph_type"] == "Error bar"
    spec = app._spec_from_query(frame, parse_qs(state(**report["edits"])))
    fig, _ = create_figure(frame, spec)
    try:
        bars = fig.axes[0].containers[0].lines[2][0].get_segments()
        np.testing.assert_allclose(np.asarray(bars)[:, :, 1], np.column_stack([frame.y - .02, frame.y + .02]))
    finally:
        fig.clear()


def test_agent_can_use_trial_results_to_decide_before_proposing_one_edit(monkeypatch):
    frame = pd.DataFrame({"x": range(1, 20), "y": np.arange(1, 20)**2,
                          "sensor spread": [.2]*19, "clock": [.1]*19})
    original = frame.copy()
    calls, limits = [], []
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: limits.append(advanced) or True)

    def simulate(question, history, lesson, mode, summary, image, *, stage):
        assert stage == "plan" and mode == "luna"
        calls.append(summary)
        if len(calls) == 1:
            return plan("inspect_columns", "compare_fits", "review", next="inspect",
                        edits=[{"field": "title", "value": "Trial only"}])
        assert "Trial 1" in summary and "sensor spread" in summary and "Quadratic" in summary
        return plan("publication", "apply_best", next="propose", export="PDF",
                    edits=[{"field":"xerr_col", "value":"clock"}],
                    error_bars=[{"series":"y", "column":"sensor spread"}])

    monkeypatch.setattr(help_chat, "_ask", simulate)
    result = help_chat._run_agent("Get it ready for my lab handout with the best model and errors.",
                                  [], "luna", "", "", frame, state())
    assert limits == [False] and len(calls) == 2
    report = result["agent"]
    assert report["export"] == "PDF" and report["steps"][0]["name"] == "Check before editing"
    assert "title" not in report["edits"]
    assert report["edits"].items() >= dict(fit_model="Polynomial", degree="2", xerr_col="clock",
                                         yerr_col="sensor spread", graph_type="Error bar").items()
    pd.testing.assert_frame_equal(frame, original)


def test_followup_repair_after_inspecting_keeps_scope_and_attempt_budget(monkeypatch):
    frame = pd.DataFrame({"x": range(10), "y": range(10), "z": np.arange(10)**2})
    calls = []
    limits = []
    history = [{"role": "user", "content": "The other line please."}]

    def simulate(question, previous, lesson, mode, summary, image, *, stage):
        assert previous == history and stage == "plan"
        calls.append(mode)
        if len(calls) == 1:
            return plan("statistics", target="z", next="inspect")
        if len(calls) == 2:
            assert "Inspect z" in summary
            return plan("apply_best", target="invisible")
        assert "Validation failed" in summary and "visible series" in summary
        return plan("apply_best", target="z")

    monkeypatch.setattr(help_chat, "_ask", simulate)
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: limits.append(advanced) or True)
    original = state(y_cols="z", series_fits="[]", fit_model="Linear")
    result = help_chat._run_agent("Pick the most predictive option for that one", history, "luna",
                                  "", "", frame, original)
    assert calls == ["luna", "luna", "sol"] and limits == [False, True]
    assert result["agent"]["edits"] == {"analysis_series":'["z",null]', "fit_model":"Polynomial", "degree":"2"}
    assert app._spec_from_query(frame, parse_qs(original)).fit_model == "Linear"


def test_trial_budget_and_clarification_cannot_commit_provisional_edits(monkeypatch):
    frame = pd.DataFrame({"x": range(10), "y": range(10)})
    calls = []

    def repeat(*args, **kwargs):
        calls.append(args[3])
        return plan("publication", next="inspect", export="PDF")

    monkeypatch.setattr(help_chat, "_ask", repeat)
    for allow, count in ((False, 1), (True, 3)):
        calls.clear()
        monkeypatch.setattr(help_chat, "_reserve", lambda advanced: allow)
        with pytest.raises(help_graph.AttachmentError, match="Nothing changed"):
            help_chat._run_agent("Optimize this", [], "luna", "", "", frame, state())
        assert calls == ["luna"]*count

    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: plan(
        "publication", next="clarify", destination="new_figure", answer="Which of the two runs?", export="PDF"))
    reply = help_chat._run_agent("The other run", [], "luna", "", "", frame, state())
    assert reply == {"answer":"Which of the two runs?", "mode":"luna"}


def test_agent_targets_visible_groups_and_handles_read_only_trial(monkeypatch):
    frame = pd.DataFrame({"x": np.tile(np.arange(1, 20), 2),
                          "y": np.r_[np.arange(1, 20), np.arange(1, 20)**2], "run": ["A"]*19+["B"]*19})
    data = state(group_col="run", analysis_series='["y","A"]', fit_model="Linear", series_fits="[]")
    result = agent.execute(plan("apply_best", target="B"), frame, data)
    assert result["edits"]["analysis_series"] == '["y","B"]'
    assert result["edits"]["fit_model"] == "Polynomial"
    assert 'Inspect B' in result["steps"][0]["name"]
    with pytest.raises(ValueError, match="visible series"):
        agent.execute(plan("apply_best", target="B"), frame, data+"&series_visibility_present=1&visible_series=A")

    def simulate(question, previous, lesson, mode, summary, image, *, stage):
        if "Trial 1" not in summary:
            return plan("apply_best", target="B", next="inspect", destination="new_figure")
        assert "Compare fits" in summary and '"edits": {}' in summary
        return plan("apply_best", target="B", next="propose", export="PDF", destination="new_figure")

    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: True)
    monkeypatch.setattr(help_chat, "_ask", simulate)
    report = help_chat._run_agent("Which model is better for B?", [], "luna", "", "", frame, data)["agent"]
    assert report["readOnly"] and report["scores"][0]["label"] == "Quadratic"
    assert not report["edits"] and not report.get("newFigure") and not report["export"]


def test_model_and_validator_use_the_same_control_catalog():
    catalog = help_graph.edit_catalog()
    assert {key for group in catalog.values() for key in group} == help_graph.FIELDS
    assert set(agent.PLAN["properties"]["tools"]["items"]["enum"]) == set(agent.TOOLS)
    assert "Weighted" in catalog["options"]["regression_method"]
    assert "log10(x)" in catalog["options"]["x_transform"]
    assert "xerr_col" in catalog["columns"]


def test_promises_need_an_action_and_answers_cannot_edit(monkeypatch):
    frame = pd.DataFrame({"x": range(10), "y": range(10)})
    outputs = [
        plan(next="propose", answer="I will prepare the graph."),
        plan(next="propose", destination="new_figure", edits=[{"field":"fit_model","value":"Linear"}]),
        plan(next="answer", answer="That was only a suggestion.", edits=[{"field":"title","value":"Ignored"}]),
    ]
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: True)
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **k: outputs.pop(0))
    result = help_chat._run_agent("Keep a separate version with the line", [], "luna", "", "", frame, state())
    assert result["agent"]["newFigure"] and result["agent"]["edits"] == {"fit_model":"Linear"}
    assert result["agent"]["steps"][0]["name"] == "Revise plan"
    assert "agent" not in help_chat._run_agent("Oh?", [], "luna", "", "", frame, state())
    assert not outputs

def test_numeric_questions_use_verified_values_without_editing(monkeypatch):
    frame = pd.DataFrame({"x": np.arange(1., 10.), "y": 7. - 2. * np.arange(1., 10.)})
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    monkeypatch.setattr(help_chat, "_ask", lambda *a, stage, **kw:
                        plan("statistics") if stage == "plan" else {"answer": "Slope = 45672."})

    def reading(question, **kw):
        reply = help_chat._run_agent(question, [], "luna", "", "", frame, state(**kw))
        assert reply["agent"]["readOnly"] and not reply["agent"]["edits"]
        assert "45672" not in json.dumps(reply)
        return next((s["detail"] for s in reply["agent"]["steps"] if s["name"] == "FigureCheck calculation"), "")

    line = reading("What are the slope, intercept and R²?", fit_model="Linear")
    assert "Slope = -2" in line and "falls by 2" in line and "Y = 7" in line
    assert "R² = 1" in line and "outside" in line
    assert "No line was added" in reading("Calculate the slope")
    assert "specific X" in reading("What is the slope?", fit_model="Polynomial", degree="2")
    assert "X mean = 5" in reading("What is the mean of X?")
    assert "Y median = -3" in reading("What is the median of Y?")
    assert not reading("What does this mean?")
    assert not reading("What is the maximum gradient?")


def test_agent_and_stats_use_same_design_and_adjusted_tests(monkeypatch):
    frame = pd.DataFrame({"x":[5,4,3,2,1,0], "before":[6.,3.,9.,3.,8.,2.], "after":[5.,7.,8.,3.,9.,4.]})
    data = state(y_col="before", y_cols="after", paired_data=1)
    def provider(*args, stage, **kwargs):
        return (plan("compare_series", series=["before","after"], next="answer")
                if stage == "plan" else {"answer": "Check the mean difference."})

    monkeypatch.setattr(help_chat, "_ask", provider)
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    for prompt, matched in [("Compare the before and after series", True), ("Compare as independent samples", False),
                            ("Compare using a paired t-test", True)]:
        response = help_chat._run_agent(prompt, [], "luna", "", "", frame, data)
        spec = app._spec_from_query(frame,parse_qs(data))
        choices = app._series_choices(frame, spec)
        metrics, tests = app._comparison_values(frame, spec, choices,
            app.WebSettings(study_series_a=choices[0].token,study_series_b=choices[1].token, paired_data=matched))
        result = response["agent"]
        assert result["readOnly"] and not result["edits"]
        label = "matched rows" if matched else "independent Y samples"
        first = next(s["detail"] for s in result["steps"] if label in s["name"])
        assert agent._number(dict(metrics)["Mean A − B"]) in first
        assert ("Paired t" if matched else "Welch") in first
        for _, _, p, _, q in tests:
            assert any(f"p = {agent._number(p)}, adjusted q = {agent._number(q)}" in s["detail"]
                       for s in result["steps"])

    grouped = pd.DataFrame({"x": range(10), "y": range(10), "run": ["before","after"]*5})
    with pytest.raises(help_graph.AttachmentError, match="share source rows"):
        help_chat._run_agent("Compare using a paired t-test", [], "luna", "", "", grouped, state(group_col="run"))

def test_comparison_does_not_inspect_an_unrelated_active_series():
    frame = pd.DataFrame({"x":range(9), "y":range(9), "Group":["A"]*4 + ["B"]*4 + ["C"]})
    query = state(group_col="Group", analysis_series=json.dumps(["y", "C"]))
    request = help_chat._validated_plan(plan("compare_series", series=["A", "B"]), True, frame)
    result = agent.execute(request, frame, query)
    assert result["steps"][0]["name"].startswith("A vs B")
    assert not result.get("metrics") and not result["edits"]


def test_histogram_tools_do_not_require_complete_xy_pairs():
    frame = pd.DataFrame({"x": [None, 1, 2, None], "y": [1, 2, 3, 4]})
    edits = [{"field": "graph_type", "value": "Histogram"}, {"field": "histogram_bins", "value": "2"},
             {"field": "histogram_percent", "value": "true"}]
    report = agent.execute(plan("statistics", edits=edits), frame, state(fit_model="Linear"))
    assert report["edits"]["y_label"] == "Percent"
    assert report["edits"]["x_label"] == "y"
    assert "2 equal intervals" in report["steps"][0]["detail"]
    assert "4 values" in report["steps"][1]["detail"] and "2, 2" in report["steps"][1]["detail"]
    assert "Pearson" not in str(report)
    with pytest.raises(ValueError):
        agent.execute(plan("apply_best", edits=edits), frame, state())
    with pytest.raises(ValueError):
        agent.execute(plan(edits=edits + [{"field": "histogram_bins", "value": "999"}]), frame, state())


def test_change_to_categories_and_keep_vertical_error_bars():
    frame = pd.DataFrame({"Room": ["A", "B"], "x": [1, 2], "y": [2, 4], "err": [0.2, 0.1]})
    edits = [{"field": "x_col", "value": "Room"}, {"field": "graph_type", "value": "Column"}]
    report = agent.execute(plan("review", edits=edits, error_bars=[{"series":"y","column":"err"}]), frame, state())
    assert report["edits"]["graph_type"] == "Column"
    assert report["edits"]["yerr_col"] == "err"
    assert report["edits"]["x_label"] == "Room"
    assert "2 values" in report["steps"][0]["detail"]
    with pytest.raises(ValueError):
        agent.execute(plan(edits=edits[:1]), frame, state())
