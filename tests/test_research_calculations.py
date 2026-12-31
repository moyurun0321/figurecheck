"""Web research, public data analysis and graph creation share no private state."""

import json
from unittest.mock import MagicMock
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pytest

from figurecheck.web import app, figures, help_chat, image_table, projects, research_data, research_files, research_stream
from figurecheck.web.help_graph import AttachmentError


SITE = "https://github.com/science/census"
FILE = "https://raw.githubusercontent.com/science/census/main/observations.csv"
SOURCE = {"url": "https://observatory.example.org/annual", "title": "Annual report"}
QUESTION = "Can you graph it, with year on x axis and North, Central, and South as series"
HISTORY = [{"role": "user", "content": "How many events every year from 2000 to 2025?"},
           {"role": "assistant", "content": "All events or confirmed only?"},
           {"role": "user", "content": "Confirmed only"},
           {"role": "assistant", "content": "Combined totals [1]"}]
ROWS = [[year, year - 1999, 2030 - year, 0] for year in range(2000, 2026)]
PLOT = {"title": "Confirmed events by region", "kind": "Line", "headers": ["Year", "North", "Central", "South"],
        "rows": ROWS[::-1], "y_label": "Events", "note": "Counted unique records."}


def discovery(*urls):
    return {"type": "function_call", "name": "analyze_public_files", "status": "completed",
            "arguments": json.dumps({"urls": urls or [FILE], "method": "Group confirmed events by year."})}


def answer(text):
    return {"type": "message", "content": [{"type": "output_text", "text": text}]}


def logs(plot):
    return {"type": "code_interpreter_call", "status": "completed",
            "outputs": [{"type": "logs", "logs": "private output\nPLOT_DATA=" + json.dumps(plot)}]}


def mock_provider(monkeypatch, *responses):
    client = MagicMock()
    monkeypatch.setattr(help_chat, "HTTPSConnection", lambda *a, **kw: client)
    response = client.getresponse.return_value
    response.status = 200
    response.getheader.return_value = "application/json"
    response.read.side_effect = [json.dumps({"output": r, "status": "completed"}).encode() for r in responses]
    return client


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(app, "SESSIONS", {})
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")


def run(question=QUESTION, history=HISTORY, progress=None):
    status, body = help_chat._research(question, history, "sol_xhigh", app._create_web_session,
                                       app.SESSIONS, progress)
    return status, json.loads(body)


def test_research_followup_calculates_public_file_into_reopenable_multi_series_figure(monkeypatch):
    events = []
    reservations = []
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: reservations.append(advanced) or True)
    client = mock_provider(monkeypatch, [
        {"type": "web_search_call", "status": "completed", "action": {"url": SITE + "/blob/main/README.md"}},
        discovery(),
    ], [logs(PLOT), answer("I counted confirmed events by region.")])
    status, reply = run(progress=lambda *a, **kw: events.append((a, kw)))
    assert status == 200
    assert reply["readings"]["rows"] == ROWS and reply["graph"]["ys"] == PLOT["headers"][1:]
    assert reply["graph"]["kind"] == "Line" and reply["graph"]["x"] == "Year"
    assert "using Python" in reply["graph"]["calculation"]
    assert reply["sources"][0]["url"] == FILE and "private output" not in str(reply)
    assert "Calculating from public records" in str(events) and reservations == [True]
    assert len(app.SESSIONS) == 1
    graph = reply["graph"]
    query = figures.expand(app.SESSIONS, parse_qs(urlsplit(graph["url"]).query, keep_blank_values=True))
    session = app.SESSIONS[query["sid"][0]]
    saved = projects.serialize_web_project(session, query)
    assert saved["data_origin"]["sources"] == reply["sources"]
    assert "using Python" in saved["data_origin"]["note"]
    frame, _, _, _, restored, _ = projects.restore_web_project(saved)
    assert frame.values.tolist() == ROWS and restored["y_cols"] == ["Central", "South"]
    search, calculate = [json.loads(c.args[2]) for c in client.request.call_args_list]
    assert all(req["model"] == "gpt-6.2-sol" and req["reasoning"]["effort"] == "xhigh"
               and not req["store"] and "2000 to 2025" in req["instructions"] for req in [search, calculate])
    assert [tool["type"] for tool in search["tools"]] == ["web_search", "code_interpreter", "function"]
    assert calculate["tools"] == [research_files.PYTHON] and calculate["include"] == ["code_interpreter_call.outputs"]
    assert calculate["input"][-1]["content"][-1] == {"type": "input_file", "file_url": FILE}
    assert all(req["input"][:-1] == HISTORY for req in (search, calculate))


def test_stream_heartbeat_preserves_calculation_even_on_previously_visited_site():
    events = []
    stream = research_stream.SearchProgress(lambda label, **kw: events.append(label))
    stream.item({"type": "web_search_call", "status": "completed", "action": {"url": FILE}})
    stream.file(FILE)
    stream.last_update -= 11
    stream.event({"type": "response.output_text.delta", "delta": "unverified text"})
    assert events == ["Searching the web", "Calculating from public records"]


def test_confirmed_assistant_range_and_new_topic_boundary():
    history = [{"role": "user", "content": "Can you graph it by region?"},
               {"role": "assistant", "content": "Annual counts for 1980 to 2026?"}]
    assert research_data.annual_range("yes yes", history, None) == set(range(1980, 2027))
    assert research_data.annual_range("Plot it every year from 2010 to 2012", HISTORY, None) == {2010, 2011, 2012}
    assert not research_data.annual_range("Graph annual rainfall by region", HISTORY, {"x_label": "Year"})
    assert not research_data.annual_range("Plot a new series of this year's sales", HISTORY, None)


def test_cited_single_year_retries_missing_years_and_keeps_separate_groups(monkeypatch):
    calls = []
    header = "Year | North | Central | South\n---|---|---|---\n"
    def search(*a, **kw):
        calls.append(kw)
        rows = ROWS[-1:] if len(calls) == 1 else ROWS[::-1]
        text = header + "\n".join(" | ".join(map(str, row)) for row in rows)
        return {"sources": [SOURCE], "answer": text + "\n\nRegion | Average\n---|---\nNorth | 13.5\nSee [1]"}
    monkeypatch.setattr(help_chat, "_ask", search)
    status, result = run()
    assert status == 200 and len(calls) == 2 and calls[1]["missing"] == list(range(2000, 2025))
    assert result["graph"]["kind"] == "Line" and result["readings"]["rows"] == ROWS


@pytest.mark.parametrize("table, message", [
    ("Year|A|B|C\n---|---|---|---\n2025|2|3|4", "2000 to 2024"),
    ("Year|Total\n---|---\n" + "\n".join(f"{y}|23" for y in range(2000, 2026)), "separate series"),
])
def test_partial_or_aggregate_only_is_not_a_complete_answer(monkeypatch, table, message):
    search = MagicMock(return_value={"sources": [SOURCE], "answer": table})
    monkeypatch.setattr(help_chat, "_ask", search)
    status, reply = run()
    assert status == 200 and search.call_count == 2 and message in reply["warning"]
    assert "graph" not in reply and not app.SESSIONS and reply["answer"] == table


def test_two_of_three_lines_are_retried_and_not_presented_as_complete(monkeypatch):
    search = MagicMock(return_value={"sources": [SOURCE], "answer": "Year|A|B\n---|---|---\n2010|2|3\n2011|4|5"})
    monkeypatch.setattr(help_chat, "_ask", search)
    status, reply = run("Graph annual counts as three separate lines from 2010 to 2011", [])
    assert status == 200 and search.call_count == 2 and "separate series" in reply["warning"]
    assert "graph" not in reply and not app.SESSIONS
    assert not research_data.needs_breakdown("Plot 3 lines", [], PLOT)
    assert not research_data.needs_breakdown("Plot 2003 series", [], PLOT)


@pytest.mark.parametrize("url", [
    "http://other.example.org/data.csv", "https://example.org/other.csv", "file:///tmp/input.csv",
    "https://user@github.com/science/census/a.csv", "https://127.0.0.1/secret.csv",
    "https://raw.githubusercontent.com/science/other/main/observations.csv",
    "https://raw.githubusercontent.com/science/census/main/../other.csv", FILE + "?token=1", FILE + ".exe",
])
def test_public_input_requires_a_completed_search_and_a_matching_file(url):
    assert research_files.requested_files(discovery(url), [SITE]) is None
    assert research_files.requested_files(discovery(), []) is None
    assert research_files.requested_files(discovery(FILE, FILE), [SITE]) is None
    assert research_files.requested_files(discovery(FILE), [SITE])["urls"] == [FILE]


@pytest.mark.parametrize("plot", [
    {**PLOT, "rows": [[2000, 1, 2, 3], [2000, 2, 1, 4]]},
    {**PLOT, "rows": [[2000, 1, 2, None], [2001, 2, 1, 4]]},
    {**PLOT, "rows": [[2000, 1, 2, 3], [2001, "9", 1, 4]]},
    {**PLOT, "headers": ["Year", "=1+1", "Central", "South"]}, {**PLOT, "kind": "invalid"}, {},
])
def test_bad_calculation_cannot_appear_as_a_verified_chart(plot):
    data = {"output": [logs(plot), answer("The graph is ready.")]}
    assert not research_files.calculated_reply(data, {"urls": [FILE]})


def test_partial_answer_survives_file_failure_and_denied_retry(monkeypatch):
    monkeypatch.setattr(help_chat, "_reserve", lambda _: False)
    search = MagicMock(return_value={"answer": "Some observations [1].", "sources": [SOURCE],
                                    "files": {"urls": [FILE], "method": "Total by group"}})
    monkeypatch.setattr(help_chat, "_ask", search)
    status, reply = run()
    assert status == 200 and search.call_count == 1 and not app.SESSIONS
    assert reply["sources"] == [SOURCE] and "files" not in reply and "graph" not in reply


def test_unavailable_spreadsheet_retries_other_public_records(monkeypatch):
    search = MagicMock(side_effect=[
        {"files": {"urls": [FILE], "method": "Count by group."}},
        TimeoutError("private detail"),
        {"answer": "Country | Events\n---|---\nNorth | 2\nSouth | 3", "sources": [SOURCE]},
    ])
    monkeypatch.setattr(help_chat, "_ask", search)
    status, reply = run("Make a bar chart of events by country", [])
    assert status == 200 and reply["graph"]["kind"] == "Bar" and search.call_count == 3
    assert search.call_args.kwargs["stage"] == "retry" and "private detail" not in str(reply)


def test_chart_download_requires_the_matching_indicator_and_strips_filters():
    page = "https://ourworldindata.org/grapher/annual-test-index"
    visited = [page + "?country=A~B"]
    for selected in (page, page + ".csv", page + ".csv?country=X", page + ".csv?download-format=full"):
        assert research_files.requested_files(discovery(selected), visited)["urls"] == [page + ".csv"]
    for bad in (page + "-other.csv", page + "/data.csv", page.replace(".org/", ".org.example.com/") + ".csv",
                page + ".xlsx", page.replace("https:", "http:") + ".csv"):
        assert research_files.requested_files(discovery(bad), visited) is None
    assert research_files.requested_files(discovery(page + ".csv"), [SITE]) is None


def test_unverified_search_reports_the_failed_stage_not_a_model_answer(monkeypatch):
    result = [{"type": "web_search_call", "status": "completed", "action": {"url": SITE}},
              answer("Uncited observations")]
    mock_provider(monkeypatch, result, result)
    status, response = run()
    assert status == 503 and "citations" in response["error"]
    assert response["attemptedModel"] == "sol_xhigh" and "answer" not in response
    assert not app.SESSIONS


def test_prior_search_authorizes_exact_download_with_missing_years(monkeypatch):
    import matplotlib.pyplot as plt
    from figurecheck.core.codegen import generate_matplotlib_script
    from figurecheck.core.plotting import create_figure

    page = "https://ourworldindata.org/grapher/test-observations"
    rows = [[2000, 0, 3, 8], [2001, None, 4, 7], [2002, 2, 5, 6], [2003, 3, None, 5]]
    sources = [{"url": SOURCE["url"] + str(i)} for i in range(9)] + [{"url": page + "?tab=chart"}]
    client = mock_provider(monkeypatch, [
        {"type": "web_search_call", "status": "completed", "action": {"sources": sources}},
        answer("Uncited search text"),
    ], [discovery(page + ".csv")], [logs({**PLOT, "rows": rows[::-1]}), answer("Reported values only.")])
    status, reply = run("Plot three lines from 2000 through 2003 by year", [])
    assert status == 200 and reply["readings"]["rows"] == rows and client.request.call_count == 3
    assert reply["graph"]["missing"] == {"North": 1, "Central": 1}
    assert reply["sources"][0]["url"] == page + ".csv"
    retry = json.loads(client.request.call_args_list[1].args[2])["input"][-1]["content"]
    assert page + ".csv" in retry[-1]["text"] and "Uncited search text" not in str(reply)
    query = figures.expand(app.SESSIONS, parse_qs(urlsplit(reply["graph"]["url"]).query, keep_blank_values=True))
    session = app.SESSIONS[query["sid"][0]]
    saved = projects.serialize_web_project(session, query)
    frame, _, _, _, settings, _ = projects.restore_web_project(saved)
    assert frame["North"].isna().tolist() == [False, True, False, False]
    assert "not zeros" in saved["data_origin"]["note"]
    spec = app._spec_from_query(frame, settings)
    monkeypatch.setattr(plt, "show", lambda: None)
    fig, _ = create_figure(frame, spec)
    try:
        scope = {}
        exec(generate_matplotlib_script(None, spec, embedded_csv=frame.to_csv(index=False)), scope)
        for figure in (fig, scope["fig"]):
            north, central, south = figure.axes[0].lines
            np.testing.assert_equal(north.get_ydata(), [0, np.nan, 2, 3])
            np.testing.assert_equal(central.get_ydata(), [3, 4, 5])
            np.testing.assert_equal(south.get_ydata(), [8, 7, 6, 5])
        first = fig.axes[0].lines[0]
        assert first._figurecheck_rows[first._figurecheck_pick_indices[2]] == frame.index[2]
    finally:
        plt.close("all")


def test_explicit_missing_values_are_only_allowed_for_research_lines():
    text = "|Year|A|B|\n|---|---|---|\n|2020|4|0|\n|2021|—|1|\n|2022|3|N/A|"
    parsed = research_data.markdown_table(text, "Plot annual rates")
    assert parsed["rows"] == [[2020, 4, 0], [2021, None, 1], [2022, 3, None]]
    assert not research_data.markdown_table(text, "Draw a column chart")
    assert not research_data.markdown_table(text.replace("—", "=1+2"), "Plot annual rates")
    with pytest.raises(AttachmentError):
        image_table.readings({**parsed, "source": "table"})
    with pytest.raises(AttachmentError):
        image_table.readings({**parsed, "source": "table", "rows": [[None, 4, 2], [2021, 3, 4]]}, line_gaps=True)
