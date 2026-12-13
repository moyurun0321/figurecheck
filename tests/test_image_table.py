from base64 import b64encode
from io import BytesIO
import json
from urllib.parse import parse_qs, urlparse

import pandas as pd
from PIL import Image
import pytest

from figurecheck.core.formulas import evaluate_spreadsheet_formulas
from figurecheck.web import app, help_chat, help_graph, image_table


def sample():
    return {"source": "table", "mode": "mean", "title": "Time for ten oscillations",
            "x_label": "Angle (deg)", "y_label": "Time (s)", "note": "Stopwatch only.",
            "headers": ["Angle", "Trial 1", "Trial 2", "Trial 3"], "x": 0, "y": [1, 2, 3],
            "rows": [[5, 15, 16, 17], [10, 15, 17, 19]]}


@pytest.mark.parametrize("intent", ["plot", "agent"])
@pytest.mark.parametrize("prompt", ["make this a graph", "i only have this image"])
def test_graph_from_screenshot_does_not_replace_workspace(monkeypatch, intent, prompt):
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    source = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
    sessions = {"original": {"df": source, "settings": {"workspace_mode": "Pro"}}}
    monkeypatch.setattr(app, "SESSIONS", sessions)
    def fake(question, history, lesson, mode, summary, image, *, stage):
        assert stage == "image" and image.startswith("data:image/png;base64,")
        assert not history and not summary
        return sample()
    monkeypatch.setattr(help_chat, "_ask", fake)
    image = BytesIO()
    Image.new("RGB", (20, 10)).save(image, "PNG")
    body = json.dumps({"question": prompt, "intent": intent, "workspace": "original",
                       "table": "original", "file": {"kind": "png", "base64": b64encode(image.getvalue()).decode()}}).encode()
    status, raw = help_chat.respond(BytesIO(body), str(len(body)), "application/json", "same-origin",
                                    sessions=sessions, read_table=None, create_session=app._create_web_session)
    assert status == 200
    query = parse_qs(urlparse(json.loads(raw)["graph"]["url"]).query)
    session = sessions[query["sid"][0]]
    assert session["settings"]["workspace_mode"] == "Pro"
    assert sessions["original"]["df"] is source
    frame = session["df"]
    assert frame.iloc[:, :4].values.tolist() == sample()["rows"]
    assert frame[query["y_col"][0]].tolist() == [16, 17]
    assert session["table_formulas"][("0", "Mean Time (s)")] == "=AVERAGE(B1,C1,D1)"
    edited = frame.astype(object)
    edited.iloc[0, 1] = 18
    edited.iloc[0, 4] = session["table_formulas"][("0", "Mean Time (s)")]
    assert float(evaluate_spreadsheet_formulas(edited).values.iloc[0, 4]) == 17


@pytest.mark.parametrize("bad", [
    {"source": "unclear"}, {"rows": [[1, 2], [2, 3]]}, {"y": [0, 1]}, {"y": [8]},
    {"headers": ["=formula", "A", "B", "C"]}, {"rows": [[1, 2, 3, 4], [2, 3, 4, float("nan")]]},
])
def test_reject_unsafe_or_incomplete_transcription(bad):
    with pytest.raises(help_graph.AttachmentError):
        image_table.build({**sample(), **bad}, None, {}, {}, "luna")


def test_startup_ai_entry_only_when_configured(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert b"data-build-graph" not in app._render_upload_page()
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    page = app._render_upload_page()
    assert page.index(b"Build graph with AI") < page.index(b'data-analytics-event="homepage_upload"')


def test_pdf_append_reads_only_the_attached_file_and_does_not_commit(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "fixture")
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    source = pd.DataFrame({"Private":[1,2], "Reading":[3,4]})
    sessions = {"mine":{"df":source}}
    visual = {"source":"chart", "headers":["Time","Reading"], "rows":[[8,7.2]], "note":"Approximate."}
    def mocked(question, history, lesson, mode, summary, image, *, stage):
        assert stage == "image" and image.startswith("data:application/pdf;base64,")
        assert not history and not summary and "Private" not in question
        return visual
    monkeypatch.setattr(help_chat, "_ask", mocked)
    def post(**items):
        body = json.dumps({"question":"add these readings to my table", "intent":"plot", "workspace":"mine",
                           "file":{"kind":"pdf", "base64":b64encode(b"%PDF-1.4\n%%EOF").decode()},
                           "destination":"append", **items}).encode()
        code, raw = help_chat.respond(BytesIO(body), str(len(body)), "application/json", "same-origin",
                                      sessions=sessions, read_table=None, create_session=None)
        return code, json.loads(raw)
    status, response = post()
    assert status == 200 and response["readings"] == visual and "graph" not in response
    assert post(table="mine")[0] == 400
    visual.update(source="unclear", rows=[], note="The last digit of row 1 is unclear.")
    status, response = post()
    assert status == 400 and "last digit" in response["error"] and "readings" not in response
    assert list(sessions)==["mine"] and sessions["mine"]["df"] is source
