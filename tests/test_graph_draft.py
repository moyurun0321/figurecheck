"""Exercise column planning and research using deterministic provider fixtures."""
from base64 import b64encode
from io import BytesIO
import json
from urllib.parse import parse_qs, urlsplit

import pandas as pd
import pytest

from figurecheck.web import app, figures, graph_draft, help_chat, help_graph, projects, research_data


@pytest.mark.parametrize("rows", [
    [[1, 21], [3, 28]], [[1, 21], [1, 28]], [[1, 21], [2, None]],
    [[1, 21], [2, "20 (estimated)"]], [[1, 21], [2, 28], [3, 11]],
])
def test_public_series_rejects_ambiguous_pairs(rows):
    frame = pd.DataFrame({"x": [1, 2], "y": [4, 5]})
    with pytest.raises(ValueError):
        research_data.overlay({"headers": ["x", "More"], "rows": rows}, frame, "x_col=x&y_col=y")
    assert list(frame) == ["x", "y"]


def test_overlay_has_a_bounded_lifetime():
    history = [{"role": "user", "content": "Add the export totals as a second series"},
               {"role": "assistant", "content": "Which industry?"}]
    assert research_data.graph_target("Textiles", history) == "current"
    assert research_data.graph_target("do not add a series", history) is None
    assert research_data.graph_target("Graph a new set of observations", history) == "new"
    assert research_data.graph_target("What is a line?", history) is None
    assert research_data.graph_target("Textiles", [
        *history, {"role": "assistant", "content": "Added series to the current graph."}]) is None


def test_named_category_research_preview_and_reordered_overlay(monkeypatch):
    from figurecheck.web.calculated import match_observations

    answer = ("Annual measurements [1]\n| Rank | Location | Days |\n|---|---|---:|\n"
              "| 1 | **Test Bay** | 99 [1] |\n| 2 | 町 A | 101 (preliminary) |")
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: {
        "answer": answer, "sources": [{"url": "https://example.org/weather", "title": "Weather"}]})
    reply = _ask(intent="research", question="worldwide", history=[
        {"question": "Compare days per year across locations and plot a graph",
         "answer": "Which region?", "web": True}])
    assert reply["graph"]["kind"] == "Column"
    assert reply["readings"]["rows"] == [["Test Bay", 99], ["町 A", 101]]
    frame = pd.DataFrame({"Location": ["町 A", "Test Bay"], "Wind": [1, 2]})
    table = research_data.markdown_table(answer, "bar chart")
    assert table["kind"] == "Bar"
    report = research_data.overlay(table, frame, "graph_type=Column&x_col=Location&y_col=Wind")
    updated, stamp = match_observations(frame, report["column"]["request"])
    assert updated["Days"].tolist() == [101, 99] and stamp == report["column"]["stamp"]
    assert list(frame) == ["Location", "Wind"]


@pytest.mark.parametrize("row", ["Alpha | 3", "Beta | NA", "Beta | 5 mm", "=A1 | 5", "2 | 45", " | 2", "N/A | 3"])
def test_reject_ambiguous_category_tables(row):
    assert research_data.markdown_table(f"City | Days\n---|---\nAlpha | 23\n{row}", "graph") is None


def test_cited_comparison_table_keeps_the_original_series_and_partial_note():
    frame = pd.DataFrame({"Year": [2024, 2025], "Test A": [14, 12]})
    table = research_data.markdown_table(
        "| Year | Test A (your data) | Test B (public [2]) |\n|---|---:|---:|\n"
        "| 2025 | 12 | 25 (provisional) |\n| 2024 | 14 | 15 |", "Add the second series")
    assert "provisional" in table["note"]
    report = research_data.overlay(table, frame, "x_col=Year&y_col=Test+A")
    assert report["plotted"] == ["Test A", "Test B (public)"]
    assert report["column"]["request"]["observations"] == [[2025, 25], [2024, 15]]
    table["rows"][0][1] = 9
    with pytest.raises(ValueError, match="disagree"):
        research_data.overlay(table, frame, "x_col=Year&y_col=Test+A")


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


@pytest.mark.parametrize("extra, count", [("C | 7\nD | 8", 4), ("C | 7", 3), ("A | 9", 2), ("", 2)])
def test_named_comparison_rechecks_coverage_without_discarding_evidence(monkeypatch, extra, count):
    calls = []

    def ask(*args, **kwargs):
        calls.append(kwargs)
        if len(calls) == 2 and not extra:
            raise TimeoutError
        answer = "## Comparison [1]\nLocation | Time (s)\n---|---\nA | 2\nB | 6"
        if len(calls) == 2:
            answer += "\n" + extra
        return {"answer": answer, "sources": [{"url": "https://example.org/times", "title": "Times"}]}

    monkeypatch.setattr(help_chat, "_ask", ask)
    reply = _ask(intent="research", question="worldwide", history=[{
        "question": "Compare the time across 4 of the largest locations and plot a graph",
        "answer": "What region?", "web": True}])
    assert len(calls) == 2 and "2 of 4" in calls[1]["missing"]
    assert reply["graph"]["rows"] == count
    assert reply["readings"]["rows"][:2] == [["A", 2], ["B", 6]]
    assert "##" not in reply["readings"]["note"]
    if count < 4:
        assert f"{count} of 4" in reply["graph"]["coverage"]
    else:
        assert "coverage" not in reply["graph"]


@pytest.mark.parametrize("prompt, count", [("plot the top 10 sites", 10), ("compare three labs", 3),
                                           ("plot rainfall over 10 years", None), ("plot for 3 mm or more", None)])
def test_named_sample_size_is_not_a_period_or_threshold(prompt, count):
    assert research_data.category_target(prompt, [], {"rows": [["Lab", 5]]}) == count


@pytest.mark.parametrize("expr, branches", [("1/x", 2), ("1/(x-0.123)", 2), ("tan(x)", 3), ("x^2", 1)])
def test_theoretical_lines_reopen_and_export_with_visible_gaps(monkeypatch, expr, branches):
    import matplotlib.pyplot as plt
    from figurecheck.core.codegen import generate_matplotlib_script
    from figurecheck.core.plotting import create_figure

    monkeypatch.setattr(plt, "show", lambda: None)
    reply = _ask(question=f"Plot y={expr} from -4 to 4")
    session, query = _session(reply["graph"])
    df = session["df"]
    spec = app._spec_from_query(df, query)
    assert not spec.show_line_markers and reply["graph"]["branches"] == branches
    if expr == "1/x":
        assert len(df) == 400 and not df["x"].eq(0).any()
    restored = app._spec_from_query(df, parse_qs(app._query_from_spec("test", spec)))
    fig, _ = create_figure(df, restored)
    try:
        namespace = {}
        exec(generate_matplotlib_script(None, restored, embedded_csv=df.to_csv(index=False)), namespace)
        for output in [fig, namespace["fig"]]:
            lines = output.axes[0].lines
            assert len(lines) == branches and len({line.get_color() for line in lines}) == 1
            assert all(line.get_marker() in ("None", None) for line in lines)
            if expr.startswith("1/"):
                assert all(line.get_ydata().max() < 0 or line.get_ydata().min() > 0 for line in lines)
    finally:
        plt.close("all")
        fig.clear()


def test_means_keep_common_units_only():
    df = pd.DataFrame({"Trial 1 (mm)": [1], "Trial 2 (mm)": [3], "Other": [5]})
    name, _ = graph_draft._mean(df, list(df)[:2], "")
    assert name == "Mean of trials (mm)" and df[name].iloc[0] == 2
    name, _ = graph_draft._mean(df, ["Other", "Trial 1 (mm)"], "")
    assert name == "Mean of trials"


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
    text = "Published observations (link)\n| Temperature | Rate |\n| --- | --- |\n"
    text += "\n".join("| " + " | ".join(map(str, row)) + " |" for row in rows)
    start = text.index("(link)")
    annotations = [{"type":"url_citation","title":"Reference","url":url,
                    "start_index":start, "end_index":start+6}] if cite else []
    return {"output":[{"type":"web_search_call","status":"completed"},
                      {"type":"message","content":[{"type":"output_text","text":text,"annotations":annotations}]}]}


def test_slow_stream_keeps_only_sites_until_citations_arrive(monkeypatch):
    from unittest.mock import MagicMock
    from figurecheck.web import research_stream

    now = [20.]
    monkeypatch.setattr(help_chat.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(research_stream, "monotonic", lambda: now[0])
    output = _web_output([["North", 5], ["South", 8]])
    search = output["output"][0]
    search["action"] = {"url": "https://www.met.example.org/a?q=secret", "sources": [
        {"url": u} for u in ("https://met.example.org/b", "https://bad@bad.org", "file:///bad", "javascript:test")]}
    events = iter([
        {"type": "response.created"},
        {"type": "response.output_item.done", "item": search},
        {"type": "response.output_text.delta", "delta": "unverified secret"},
        {"type": "response.output_text.annotation.added",
         "annotation": output["output"][1]["content"][0]["annotations"][0]},
        {"type": "response.completed", "response": {"status": "completed", **output}},
    ])
    def line(_):
        now[0] += 35
        return ("data: " + json.dumps(next(events)) + "\n").encode()

    client = MagicMock()
    monkeypatch.setattr(help_chat, "HTTPSConnection", lambda *a, **kw: client)
    response = client.getresponse.return_value
    response.status = 200
    response.getheader.return_value = "text/event-stream; charset=utf-8"
    response.readline.side_effect = line
    steps = []
    status, body = help_chat._research("Plot observations by region", [], "sol_xhigh",
                                      app._create_web_session, app.SESSIONS,
                                      lambda *a, **kw: steps.append((a, kw)))
    assert status == 200 and json.loads(body)["graph"]["kind"] == "Column"
    assert now[0] > 180 and client.request.call_count == 1
    assert json.loads(client.request.call_args.args[2])["stream"] is True
    assert [k["site"] for a, k in steps if "site" in k] == ["met.example.org", "example.org"]
    assert "secret" not in str(steps) and "secret" not in body.decode()
    client.close.assert_called_once()


def test_cut_off_stream_never_turns_into_a_graph(monkeypatch):
    from unittest.mock import MagicMock

    client = MagicMock()
    monkeypatch.setattr(help_chat, "HTTPSConnection", lambda *a, **kw: client)
    response = client.getresponse.return_value
    response.status = 200
    response.getheader.return_value = "text/event-stream"
    response.readline.side_effect = [b'data: {"type":"response.output_text.delta","delta":"secret"}\n', b""] * 2
    status, body = help_chat._research("Plot the counts", [], "luna", app._create_web_session, app.SESSIONS,
                                      lambda *a, **kw: None)
    assert status == 503 and client.request.call_count == 2 and not app.SESSIONS
    assert b"secret" not in body


def test_web_data_with_trailing_citations_and_markdown(monkeypatch):
    raw = _web_output([[2010, 10], [2011, 12]])
    part = raw["output"][1]["content"][0]
    part["text"] = "| Year | Count |\n| --- | --- |\n| 2010 | 10 |\n| 2011 | 12 |\nCounts (link)"
    start = part["text"].index("(link)")
    part["annotations"][0].update(start_index=start, end_index=start+6)
    part["annotations"].append({"type": "url_citation", "url": None})
    part["annotations"].append(dict(part["annotations"][0], url="https://example.org/report"))
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: help_chat._research_reply(raw))
    reply = _ask(intent="research", question="Graph annual counts from 2010 to 2011")
    assert reply["graph"]["kind"] == "Column"
    assert reply["answer"].endswith("Counts  [1] [2]") and len(reply["sources"]) == 2
    assert reply["readings"]["rows"] == [[2010, 10], [2011, 12]]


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


def test_missing_series_preserves_cited_explanation_without_sample_graph(monkeypatch):
    def search(*args, **kwargs):
        return {"answer": "The report explains the cause [1] but has no complete counts.",
                "sources": [{"url": "https://example.org/reports", "title": "Reports"}]}
    monkeypatch.setattr(help_chat, "_ask", search)
    reply = _ask(intent="research", mode="sol_xhigh",
                 question="Graph annual JMA tsunami warning/advisory issuances in Japan and tell me what caused these")
    assert "cause" in reply["answer"] and "warning" in reply and reply["mode"] == "sol_xhigh"
    assert "graph" not in reply and not app.SESSIONS


def test_clarification_carries_the_requested_period_through_retry(monkeypatch):
    calls = []
    def search(question, history, lesson, mode, summary, image, **kwargs):
        calls.append((question, history, mode, kwargs))
        rows = [[2011, 2], [2012, 3]] if len(calls) == 1 else [[year, year-2000] for year in range(2011, 2027)]
        result = help_chat._research_reply(_web_output(rows))
        result["answer"] = result["answer"].replace("Temperature | Rate", "Year | Public warnings")
        return result
    monkeypatch.setattr(help_chat,"_ask",search)
    history = [{"web":True,"question":"I want to graph the EEW occurrences in Japan every year from 2011 to 2026",
                "answer":"Public warnings or all forecasts?"}]
    reply = _ask(intent="research",history=history,question="public EEW 緊急地震速報警報")
    assert len(calls) == 2 and calls[0][:3] == calls[1][:3] and calls[1][3]["stage"] == "retry"
    assert calls[0][1][0]["content"] == history[0]["question"] and calls[0][2] == "sol_xhigh"
    assert reply["graph"]["source"] == "Web research" and reply["mode"] == "sol_xhigh"
    assert len(reply["readings"]["rows"]) == 16 and len(app.SESSIONS) == 1


def test_unrelated_incomplete_annual_data_never_fills_gaps(monkeypatch):
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: help_chat._research_reply(_web_output([[2018,3],[2020,1]])))
    reply = _ask(intent="research",question="Plot annual rainfall in Oslo from 2018 to 2020")
    assert "2019" in reply["warning"] and not app.SESSIONS


@pytest.mark.parametrize("mode", ["sol_xhigh", "astra"])
@pytest.mark.parametrize("request_text,explanation,expression", [
    ("Plot zeta", "The zeta function on the critical line", "abs(zeta(0.5+i*x))"),
    ("Draw the curve", "The error function", "erf(x)"),
])
def test_public_math_followup_computes_function_locally(monkeypatch, mode, request_text, explanation, expression):
    from unittest.mock import MagicMock
    client = MagicMock()
    monkeypatch.setattr(help_chat, "HTTPSConnection", lambda *a, **kw: client)
    response = client.getresponse.return_value
    response.status = 200
    response.read.return_value = json.dumps({"status": "completed", "output": [
        {"type": "function_call", "name": "plot_function", "status": "completed",
         "arguments": json.dumps({"expression": expression, "lower": 0, "upper": 30})}]})
    reply = _ask(intent="research", mode=mode, question=request_text, history=[
        {"web": False, "question": "Private", "answer": "secret"},
        {"web": True, "question": "Explain the definition", "answer": explanation}])
    params = json.loads(client.request.call_args.args[2])
    assert params["tools"][1]["name"] == "plot_function" and params["tool_choice"] == "auto"
    assert "secret" not in str(params) and explanation in str(params)
    assert params["model"] == help_chat.MODELS[mode] and client.request.call_count == 1
    graph = reply["graph"]
    session, _ = _session(graph)
    values = session["df"]["y"]
    assert graph["source"] == "Theoretical curve" and reply["mode"] == mode
    assert len(values) == 401 and values.iloc[0] == pytest.approx(1.4603545088095868 if "zeta" in expression else 0)
    if "zeta" in expression:
        assert values.iloc[188:190].min() < 0.04
    assert not research_data.function_request("Plot annual counts from 1992 to 1996", params["input"][:-1])


@pytest.mark.parametrize("expression", ["zeta(x)", "gamma(x)", "abs(zeta(1+i*x))", "eval(x)", "imag(erf(0.5+i*x))"])
def test_function_tool_rejects_poles_overflow_or_code(expression):
    with pytest.raises(ValueError):
        help_graph.theoretical_curve({"expression": expression, "lower": -1, "upper": 32}, app._create_web_session)
    assert not app.SESSIONS


def test_unconstrained_web_answer_before_private_graph_preview(monkeypatch):
    from unittest.mock import MagicMock
    client = MagicMock()
    monkeypatch.setattr(help_chat, "HTTPSConnection", lambda *a, **kw: client)
    response = client.getresponse.return_value
    response.status = 200
    raw = _web_output([[2013, 5], [2014, "1,234"]])
    part = raw["output"][1]["content"][0]
    part["text"] = part["text"].replace("Temperature | Rate", "Year | Observations")
    response.read.side_effect = [TimeoutError("sensitive error"), json.dumps({"status": "completed", **raw})]
    reply = _ask(intent="research",question="Can you graph how many measurements from 2013 to 2014?")
    first, retry = [json.loads(c.args[2]) for c in client.request.call_args_list]
    assert first["model"] == "gpt-6.2-sol" and first["reasoning"] == {"effort":"xhigh"}
    assert "text" not in first and "FIGURECHECK_TABLE" not in first["instructions"]
    assert "FigureCheck" not in first["instructions"] and first["store"] is False
    assert retry["tool_choice"] == "required" and "sensitive" not in str(reply)
    assert reply["readings"]["rows"] == [[2013,5],[2014,1234]]
    assert reply["graph"]["kind"] == "Column" and reply["mode"] == "sol_xhigh"


@pytest.mark.parametrize("wrong", [False, True, None])
def test_transcription_never_invents_numbers_or_discards_the_public_answer(monkeypatch, wrong):
    calls = []
    def ask(question, history, lesson, mode, summary, image, **kwargs):
        calls.append(kwargs)
        prose = "2001 had 79 observations. 2002 had 47 observations. [1]"
        if kwargs.get("research"):
            assert summary == ""
            return {"sources":[{"title":"Annual report", "url":"https://example.org/report"}], "answer":prose}
        assert kwargs["stage"] == "extract" and not history and prose in summary
        if wrong is None:
            raise TimeoutError("secret")
        return {"title":"Observations","kind":"Column","x_label":"Year","y_label":"Count","note":"Annual",
                "headers":["Year","Count"],"rows":[{"quote":"2001 had 79","values":[2001,47 if wrong else 79]},
                                                    {"quote":"2002 had 47","values":[2002,47]}]}
    monkeypatch.setattr(help_chat, "_ask", ask)
    reply = _ask(intent="research",question="Plot annual observations from 2001 to 2002")
    assert len(calls)==2 and "79 observations" in reply["answer"] and "secret" not in str(reply)
    if wrong is False:
        assert reply["readings"]["rows"] == [[2001,79],[2002,47]]
    else:
        assert "graph" not in reply and reply["sources"] and reply["warning"] and not app.SESSIONS


def test_incomplete_japanese_range_is_not_filled_or_replaced(monkeypatch):
    answer = "Observations [1]\n| 年 | Total |\n|---|---|\n| 2017 | 1 |\n| 2019 | 0 |"
    calls = []
    def ask(*args, **kwargs):
        calls.append(kwargs)
        if len(calls) == 2:
            assert kwargs["missing"] == [2018]
            raise TimeoutError
        return {"answer":answer, "sources":[{"title":"Annual report", "url":"https://example.org/report"}]}
    monkeypatch.setattr(help_chat, "_ask", ask)
    result = _ask(intent="research",question="2017年から2019年までの記録をグラフ化")
    assert len(calls) == 2 and result["answer"] == answer and "2018" in result["warning"]
    assert "graph" not in result and not app.SESSIONS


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


@pytest.mark.parametrize("kind", ["Area", "Step"])
def test_separate_numeric_figures_keep_selected_type_and_uncertainties(kind):
    frame = _frame()
    result = graph_draft.build(_plan(mode="figures", kind=kind), frame, app._create_web_session,
                               app.SESSIONS, {}, "luna")
    session, _ = _session(result["graph"])
    assert len(session["figures"]) == 2
    for view, err in zip(session["figures"].values(), ("Error A", "Error B")):
        spec = app._spec_from_query(frame, view["query"])
        assert (spec.graph_type, spec.xerr_col, spec.yerr_col) == (kind, "Clock", err)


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


@pytest.mark.parametrize("kind", ["Column", "Bar", "Stacked column", "Stacked bar", "Histogram", "Box plot", "Violin plot"])
def test_attachment_chart_types_keep_raw_rows(monkeypatch, kind):
    distribution = kind in ("Histogram", "Box plot", "Violin plot")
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
        assert spec.x_label == ("Mass" if kind in ("Bar", "Stacked bar") else "Room")


def test_image_with_one_column_supports_a_histogram():
    from figurecheck.web import image_table
    result = image_table.build({"headers":["Mass"], "rows":[[3],[4],[5]], "source":"table", "kind":"Histogram",
                                "x":-1, "y":[0], "mode":"series"}, app._create_web_session, app.SESSIONS, {}, "luna")
    assert result["graph"]["kind"] == "Histogram" and result["graph"]["rows"] == 3
