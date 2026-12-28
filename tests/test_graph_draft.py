"""Exercise column planning and research using deterministic provider fixtures."""
from base64 import b64encode
from io import BytesIO
import json
from urllib.parse import parse_qs, urlsplit

import pandas as pd
import pytest

from figurecheck.web import app, figures, graph_draft, help_chat, help_graph, projects, research_data


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(app, "SESSIONS", {})
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.delenv("FIGURECHECK_OFFLINE", raising=False)


def _plan(**changes):
    return {"action": "plot", "x": "Time", "mode": "series", "title": "Measurements vs time",
            "y": [{"column": "Left", "error": "Error A"}, {"column": "Right", "error": "Error B"}],
            "y_label": "Length (mm)", "group": "Run", "x_error": "Clock", **changes}


def _frame():
    return pd.DataFrame({"Time": [1,2,3,4], "Left": [2.,3.,4.,6.], "Right": [0.,3.,9.,11.],
                         "Run": ["A","A","B","B"], "Clock": [0.1]*4,
                         "Error A": [0.15]*4, "Error B": [0.05]*4, "Keep": [None, "ok", "ok", None]})


def _ask(**params):
    raw = json.dumps({"intent": "plot", "question": "make a graph", **params}).encode()
    status, content = help_chat.respond(BytesIO(raw), str(len(raw)), "application/json", "same-origin",
                                        sessions=app.SESSIONS, read_table=app._read_table_bytes,
                                        create_session=app._create_web_session)
    assert status == 200, content
    return json.loads(content)


def _session(graph):
    query = figures.expand(app.SESSIONS, parse_qs(urlsplit(graph["url"]).query, keep_blank_values=True))
    return app.SESSIONS[query["sid"][0]], query


@pytest.mark.parametrize("kind", ["xlsx", "csv", "tsv"])
def test_attachments_keep_names_groups_values_and_each_uncertainty(monkeypatch, kind):
    original = _frame()
    buffer = BytesIO()
    if kind == "xlsx":
        original.to_excel(buffer, index=False)
    else:
        buffer.write(original.to_csv(index=False, sep="\t" if kind == "tsv" else ",").encode())
    file = {"kind": kind, "base64": b64encode(buffer.getvalue()).decode()}
    calls = []

    def plan(question, history, lesson, mode, summary, image, *, stage):
        assert stage == "table" and "Time,Left,Right" in summary and not image
        calls.append(history)
        if not history:
            return {"action":"clarify", "answer":"Which trials?"}
        return _plan()

    monkeypatch.setattr(help_chat, "_ask", plan)
    result = _ask(file=file)
    assert result["clarify"] and not app.SESSIONS
    reply = _ask(file=file, question="Both", history=[
        {"question":"make a graph", "answer":result["answer"], "web":False}])
    assert calls[-1][-1] == {"role":"assistant", "content":"Which trials?"}
    graph = reply["graph"]
    session, query = _session(graph)
    assert graph["ys"] == ["Left","Right"] and graph["group"] == "Run"
    assert graph["errors"] == {"Left":"Error A","Right":"Error B","Time":"Clock"}
    frame = session["df"]
    pd.testing.assert_frame_equal(frame,original,check_dtype=False)
    spec = app._spec_from_query(frame, query)
    assert spec.graph_type == "Error bar"
    assert spec.error_for("Right") == "Error B" and spec.error_for("Left") == "Error A"
    assert len(app._series_choices(frame, spec)) == 4
    loaded = projects.restore_web_project(projects.serialize_web_project(session,query))
    assert loaded[4]["y_cols"] == ["Right"]
    assert loaded[4]["yerr_for:Right"] == ["Error B"]


def test_computed_means_are_live_and_do_not_overwrite_trials():
    original = _frame()
    original.loc[1,"Left"] = None
    original.loc[2,["Left","Right"]] = None
    plan = _plan(mode="mean",group="",y=[{"column":c, "error":""} for c in ("Left","Right")])
    result = graph_draft.build(plan, original, app._create_web_session,app.SESSIONS, {}, "luna")
    session, _ = _session(result["graph"])
    frame = session["df"]
    name = result["graph"]["y"]
    pd.testing.assert_frame_equal(frame.iloc[:,:-1], original)
    assert frame.loc[0, name] == 1 and frame.loc[1, name] == 3 and pd.isna(frame.loc[2,name])
    assert result["graph"]["missing"] == {name:1}
    assert session["table_formulas"]["0",name] == "=AVERAGE(B1,C1)"
    assert session["table_formulas"]["2",name].startswith("=IF(COUNT(")
    assert name not in original


@pytest.mark.parametrize("bad", [
    {"x":"Imaginary"}, {"x":"Left"}, {"x_error":"Left"}, {"group":"Fake"}, {"mode":"mean"},
    {"y":[]}, {"y":[{"column":"Run","error":""}]}, {"fit":"Polynomial","degree":6},
    {"fit":"Unknown"}, {"kind":"Bad"}, {"y":[{"column":"Left","error":"Ghost"}]},
])
def test_invalid_columns_cannot_be_invented_or_create_a_project(bad):
    with pytest.raises(help_graph.AttachmentError):
        graph_draft.build(_plan(**bad), _frame(), app._create_web_session, app.SESSIONS, {}, "luna")
    assert not app.SESSIONS


def _web_output(rows, url="https://example.org/science", *, cite=True):
    table = {"title":"Temperature and rate", "kind":"Scatter", "x_label":"Temperature", "y_label":"Rate",
             "headers":["Temperature","Rate"],"rows":rows,"note":"Example table."}
    text = "Published observations (link)\nFIGURECHECK_TABLE\n" + json.dumps(table) + "\nEND_TABLE"
    start = text.index("(link)")
    annotations = [{"type":"url_citation","title":"Reference","url":url,
                    "start_index":start, "end_index":start+6}] if cite else []
    return {"output":[{"type":"web_search_call","status":"completed"},
                      {"type":"message","content":[{"type":"output_text","text":text,"annotations":annotations}]}]}


def test_research_only_builds_cited_explicit_graphs_and_keeps_the_source(monkeypatch):
    def ask(*a, **kw):
        return help_chat._research_reply(_web_output([[1,5],[2,7]]))

    monkeypatch.setattr(help_chat, "_ask", ask)
    assert "graph" not in _ask(intent="research",question="Explain temperature dependence")
    assert "graph" not in _ask(intent="research",question="Do not plot a graph.")
    assert not app.SESSIONS
    reply = _ask(intent="research", question="Please research", history=[
        {"web":True,"question":"Plot the annual rate","answer":"Which country?"},
        {"web":True,"question":"Japan","answer":"Checking sources."}])
    assert "FIGURECHECK_TABLE" not in json.dumps(reply)
    assert reply["readings"]["rows"] == [[1,5],[2,7]]
    session, query = _session(reply["graph"])
    data = projects.serialize_web_project(session,query)
    restored,_ = app._restore_web_session(data)
    panel = research_data.source_panel(app.SESSIONS[restored])
    assert 'https://example.org/science' in panel and 'Transcribed' in panel
    assert not research_data.source_panel({"data_origin":{"sources":[{"title":"Test","url":"javascript:x"}],"note":""}})


def test_malformed_or_uncited_web_transcriptions_never_create_data(monkeypatch):
    for bad in ([[0,1]], [[1,2],[1,7]], [[1,3],[2,None]], [[1,5],[2,"=X1"]]):
        monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: help_chat._research_reply(_web_output(bad)))
        reply = _ask(intent="research",question="Research and plot the history")
        assert "graph" not in reply and "warning" in reply and "FIGURECHECK_TABLE" not in reply["answer"]
    assert not help_chat._research_reply(_web_output([[1,5],[2,7]], cite=False))
    assert not help_chat._research_reply(_web_output([[1,5],[2,7]], url="javascript:bad"))
    assert not app.SESSIONS


def test_jma_graph_uses_checked_values_when_search_returns_the_wrong_measure(monkeypatch):
    result = help_chat._research_reply(_web_output([[2019, 4], [2020, 7]], "https://www.jma.go.jp/example"))
    result["dataset"].update(title="Flood warnings", headers=["Year", "Flood warnings"])
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: result)
    reply = _ask(intent="research", question="Graph annual JMA tsunami warning issuances in Japan")
    assert "not live results" in reply["answer"]
    assert reply["graph"]["ys"] == ["Tsunami warnings", "Major tsunami warnings"]
    assert reply["graph"]["source"] == "Published table"
    assert len(app.SESSIONS) == 1


def test_jma_clarification_preserves_measure_type_not_weather_or_us(monkeypatch):
    history = [{"web":True,"question":"Plot annual tsunami warning issuances over the years",
                "answer":"Do you mean NOAA or a different source?"}]
    monkeypatch.setattr(help_chat,"_ask",lambda *a,**kw: pytest.fail("Checked reference should not need a search"))
    reply = _ask(intent="research",history=history,question="Japan JMA")
    assert reply["graph"]["source"] == "Published table" and reply["mode"] == "local"
    session, query = _session(reply["graph"])
    assert query["y_col"] == ["Tsunami warnings"] and query["y_cols"] == ["Major tsunami warnings"]
    assert session["df"]["Year"].tolist() == list(range(2013,2025))
    assert session["df"].iloc[-1].tolist() == [2024,5,2]
    assert not research_data.published_example("Graph JMA heavy rain warnings by year", [])
    assert not research_data.published_example("Graph JMA tsunami warnings since 2020 by year", [])
    assert not research_data.published_example("What does this mean?",help_chat._history({"history":history},research=True))


def test_published_example_never_overrides_the_next_research_subject():
    history = [{"role": "user", "content": "Graph annual tsunami warning issuances"},
               {"role": "assistant", "content": "Which agency?"},
               {"role": "user", "content": "Japan JMA"}]
    assert research_data.published_example("Please research", history)
    for question in ("Graph CO2 levels", "Chart annual earthquakes", "Tsunami warnings by province",
                     "Only advisories please", "Compare the two", "Graph annual sunshine totals"):
        assert not research_data.published_example(question, history)
    finished = [*history, {"role": "assistant", "content": "Opened editable graph: JMA"}]
    assert not research_data.published_example("Enterprise reports", finished)
    assert not research_data.published_example("Plot it", finished)


def test_draft_keeps_missing_uncertainties_distinct_from_missing_points():
    data = _frame()
    data.loc[1, "Error A"] = None
    result = graph_draft.build(_plan(fit="Linear"), data, app._create_web_session, app.SESSIONS, {}, "luna")
    assert not result["graph"]["missing"]
    assert result["graph"]["missingErrors"] == {"Left / Error A": 1}
    assert "kept without" in result["answer"]


def test_group_fit_cannot_borrow_points_from_other_groups():
    data = _frame()
    data.loc[1, "Run"] = "B"
    with pytest.raises(help_graph.AttachmentError, match=r"Left \(A\)"):
        graph_draft.build(_plan(fit="Linear"), data, app._create_web_session, app.SESSIONS, {}, "luna")
    assert not app.SESSIONS

def _telemetry():
    return pd.DataFrame({
        "t_plus_s": range(149), "height_km": [i / 2 for i in range(149)],
        "speed_km_h": [2 * i for i in range(149)], "g_force_g": [1 + i / 100 for i in range(149)],
        "err height_km": [0.01] * 149,
    })


def _telemetry_plan():
    return _plan(x="t_plus_s", group="", x_error="", y_label="",
                 y=[{"column": col, "error": ""} for col in ("height_km", "speed_km_h", "g_force_g")])


@pytest.mark.parametrize("question", [
    "make three figures, height, speed, and acceleration",
    "in different graphs in the same project",
    "one chart per measurement",
])
def test_attachment_produces_independent_figures_even_if_model_suggests_overlay(monkeypatch, question):
    original = _telemetry()
    attached = {"kind": "csv", "base64": b64encode(original.to_csv(index=False).encode()).decode()}
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: _telemetry_plan())
    result = _ask(file=attached, question=question, history=[
        {"question": "make three figures", "answer": "Preview not applied.", "web": False}])
    graph = result["graph"]
    session, query = _session(graph)
    columns = list(original)[1:4]
    assert [v["y"] for v in graph["figures"]] == columns
    assert [v["yError"] for v in graph["figures"]] == ["err height_km", "", ""]
    assert len({v["name"] for v in graph["figures"]}) == 3
    assert len(session["df"]) == 149 and len(session["figures"]) == 3
    for row, col in zip(session["figures"].values(), columns):
        spec = app._spec_from_query(original, row["query"])
        assert spec.x_col == "t_plus_s" and spec.y_col == col and not spec.y_cols
    restored = projects.serialize_web_project(session, query)
    assert projects.restore_web_project(restored)[0].shape == original.shape
    assert len(restored["figures"]) == 3


def test_split_visible_graph_is_reviewed_atomic_and_undoable():
    from urllib.parse import urlencode

    frame = _telemetry()
    result = graph_draft.build(_telemetry_plan(), frame, app._create_web_session, app.SESSIONS, {}, "luna",
                               question="Show all three on the same graph")
    session, query = _session(result["graph"])
    question = "can you separate the three data points into different figures"
    report = help_chat._run_agent(question, [], "luna", "", None, frame, urlencode(query, doseq=True))
    plan = report["agent"]["figureSet"]
    assert plan["combined"] and not plan["keep"] and plan["ys"] == list(frame)[1:4]
    preview = json.loads(figures.request(session, query, {"action": "preview-figures", "plan": plan}))
    assert len(preview["figures"]) == 3 and len(figures.snapshot(session, query)) == 1
    apply = {"action": "add-figures", "plan": plan, "stamp": preview["stamp"], "archive": True}
    with pytest.raises(ValueError, match="Preview"):
        figures.request(session, {**query, "log_y": ["1"]}, apply)
    assert len(figures.snapshot(session, query)) == 1
    added = json.loads(figures.request(session, query, apply))
    assert len(added["created"]) == 3 and sum(not f["archived"] for f in added["figures"]) == 3
    active = parse_qs(urlsplit(added["location"]).query, keep_blank_values=True)
    undo = json.loads(figures.request(session, active, {"action": "undo-add-figure", "receipt": added["receipt"]}))
    assert [f["id"] for f in undo["figures"] if not f["archived"]] == ["main"]
    assert session["figures"]["main"]["query"]["y_cols"] == ["speed_km_h", "g_force_g"]
    pd.testing.assert_frame_equal(frame, _telemetry())


def test_explicit_count_mismatch_asks_instead_of_inventing_or_silently_combining():
    result = graph_draft.build(_telemetry_plan(), _telemetry(), app._create_web_session, app.SESSIONS, {},
                               "luna", question="create four figures")
    assert result["clarify"] and not app.SESSIONS


@pytest.mark.parametrize("kind", ["Column", "Bar", "Histogram", "Box plot"])
def test_attachment_chart_types_keep_raw_rows(monkeypatch, kind):
    distribution = kind in ("Histogram", "Box plot")
    raw = b"Mass\n12\n14\n13" if distribution else b"Room,Mass,Mass err\nBlue,12,0.1\nYellow,14,0.1\nRed,13,0.2"
    draft = _plan(kind=kind, x="" if distribution else "Room", y=[{"column": "Mass", "error": ""}],
                  x_error="", group="", title="", y_label="")
    monkeypatch.setattr(help_chat, "_ask", lambda *args, **kwargs: draft)
    result = _ask(question="Show a " + kind, file={"kind": "csv", "base64": b64encode(raw).decode()})
    session, query = _session(result["graph"])
    assert session["df"]["Mass"].tolist() == [12,14,13]
    spec = app._spec_from_query(session["df"], query)
    assert spec.graph_type == kind and spec.y_col == "Mass"
    if distribution:
        assert result["graph"]["x"] == "" and not spec.yerr_col
    else:
        assert spec.x_col == "Room" and spec.yerr_col == "Mass err"
        assert spec.x_label == ("Mass" if kind == "Bar" else "Room")


def test_image_with_one_column_supports_a_histogram():
    from figurecheck.web import image_table
    result = image_table.build({"headers":["Mass"], "rows":[[3],[4],[5]], "source":"table", "kind":"Histogram",
                                "x":-1, "y":[0], "mode":"series"}, app._create_web_session, app.SESSIONS, {}, "luna")
    assert result["graph"]["kind"] == "Histogram" and result["graph"]["rows"] == 3
