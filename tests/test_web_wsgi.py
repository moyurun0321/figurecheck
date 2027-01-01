from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
from urllib.parse import parse_qs, urlencode, urlparse
import xml.etree.ElementTree as ET

import pandas as pd
import pytest

from figurecheck.web import private_workspaces as private
from figurecheck import __build_timestamp__, __version__
from figurecheck.web.app import SESSIONS, _pack_rows, _sheet_rows
from figurecheck.web.lessons import LESSONS, MEDIA_PATH, MEDIA_REVISION, video_metadata
from figurecheck.web.science_guides import science_guide_slugs, science_image_paths
from figurecheck.web.tutorials import tutorial_image_paths, tutorial_practice, tutorial_slugs
from figurecheck.web.tools import tool_slugs
from figurecheck.web.wsgi import application


_COOKIE = "a" * 43


@pytest.fixture(autouse=True)
def browser_session(monkeypatch):
    # Directly seeded tables belong to the same browser as the WSGI client.
    owner = sha256(_COOKIE.encode()).hexdigest()
    token = private._scope.set(private.Scope(owner, "test-nonce", "/app", False))
    monkeypatch.setattr(SESSIONS, "_items", {})
    try:
        yield
    finally:
        private._scope.reset(token)


def _view(location):
    return SESSIONS.resolve(parse_qs(urlparse(location).query))


def _request(
    path: str,
    *,
    method: str = "GET",
    body: bytes = b"",
    content_type: str = "application/x-www-form-urlencoded",
    byte_range: str = "",
    accept: str = "",
):
    captured: dict[str, object] = {}
    chunks = []

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)
        return chunks.append

    path_info, _, query = path.partition("?")
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path_info,
        "QUERY_STRING": query,
        "CONTENT_LENGTH": str(len(body)),
        "CONTENT_TYPE": content_type,
        "HTTP_RANGE": byte_range,
        "HTTP_ACCEPT": accept,
        "HTTP_COOKIE": f"__Host-fc-browser={_COOKIE}",
        "HTTP_HOST": "figurecheck.app",
        "wsgi.url_scheme": "https",
        "wsgi.input": BytesIO(body),
    }
    chunks.extend(application(environ, start_response))
    payload = b"".join(chunks)
    return str(captured["status"]), captured["headers"], payload


def test_changelog_covers_builds_in_order_with_linkable_entries():
    from figurecheck.web.changes import CHANGES

    versions = [tuple(map(int, entry.version.split("."))) for entry in CHANGES]
    assert versions == sorted(set(versions))
    assert [entry.version for entry in CHANGES[:2]] == ["0.1.0", "0.2.0"]
    assert CHANGES[0].date == CHANGES[1].date == "2026-06-30"
    assert CHANGES[-1].version == __version__
    dates = [datetime.fromisoformat(entry.date) for entry in CHANGES]
    assert dates == sorted(dates)
    assert dates[-1].strftime("%Y%m%d") <= __build_timestamp__[:8]
    status, _, body = _request("/changelog")
    assert status == "200 OK"
    page = body.decode()
    assert 'id="known-issues"' in page
    assert f'href="#v{__version__}" id="latest-change"' in page
    entries = page.split('<article id="v')[1:]
    assert len(entries) == len(CHANGES)
    for html, entry in zip(entries, CHANGES):
        assert html.startswith(f'{entry.version}"')
        assert f'href="#v{entry.version}"' in html
        assert f'<time datetime="{entry.date}">{entry.date}</time>' in html
        for name in ("Problem", "Approach", "Result"):
            assert f"<dt>{name}</dt><dd>" in html
            assert getattr(entry, name.lower()).strip()
    assert _request("/changelog/")[0] == "200 OK"
    for ext in ("css", "js"):
        url = f"/static/glass/changelog.{ext}?v={__version__}"
        assert url in page
        assert _request(url)[0] == "200 OK"


def test_tutorial_media_and_chapters_match_each_guide():
    index = _request("/tutorial")[2].decode()
    sitemap = ET.fromstring(_request("/sitemap.xml")[2])
    videos = sitemap.findall(".//{http://www.google.com/schemas/sitemap-video/1.1}content_loc")
    assert {video.text for video in videos} == {f"https://figurecheck.app{MEDIA_PATH}FigureCheck-Promo-3.mp4"} | {
        f"https://figurecheck.app{MEDIA_PATH}{slug}.mp4" for slug in tutorial_slugs()
    }
    assert set(LESSONS) == set(tutorial_slugs())
    status, headers, catalog = _request("/static/glass/videos.json")
    assert status == "200 OK" and headers["Content-Type"].startswith("application/json")
    assert json.loads(catalog) == LESSONS
    assert "<video" not in index
    assert 'data-help-chat' in index
    for slug in tutorial_slugs():
        assert f'href="/tutorial/{slug}#watch"' in index
        html = _request(f"/tutorial/{slug}")[2].decode()
        assert html.count("<video ") == 1 and 'preload="none" playsinline' in html
        assert 'data-help-chat' in html and 'get("step")' in html
        src = MEDIA_PATH + slug
        assert f'poster="{src}.jpg?v={MEDIA_REVISION}" src="{src}.mp4?v={MEDIA_REVISION}"' in html
        assert f'src="{src}.vtt?v={MEDIA_REVISION}"' in html
        status, headers, captions = _request(f"{src}.vtt?v={MEDIA_REVISION}")
        assert status == "200 OK" and headers["Content-Type"].startswith("text/vtt")
        cues = captions.decode().strip().split("\n\n")
        assert cues[0] == "WEBVTT" and len(cues) == 5
        parts = video_metadata(slug)["hasPart"]
        assert len(parts) == 4
        for i, (cue, chapter) in enumerate(zip(cues[1:], parts, strict=True)):
            assert cue.startswith(f"00:00:{i * 7:02}.000 --> 00:00:{(i + 1) * 7:02}.000\n")
            assert chapter["startOffset"] == i * 7 and chapter["endOffset"] == (i + 1) * 7
            assert chapter["name"] == LESSONS[slug]["steps"][i]["name"]
        assert '"@type":"VideoObject"' in html
        assert 'Video transcript' in html
        for second in (0, 7, 14, 21):
            assert f'data-seek="{second}"' in html
        status, headers, poster = _request(f"{MEDIA_PATH}{slug}.jpg")
        assert status == "200 OK" and headers["Content-Type"] == "image/jpeg"
        assert poster.startswith(b"\xff\xd8")
        status, headers, movie = _request(f"{MEDIA_PATH}{slug}.mp4", byte_range="bytes=0-31")
        assert status.startswith("206") and headers["Content-Type"] == "video/mp4"
        assert movie[4:8] == b"ftyp"


def test_home_promo_is_on_demand_and_supports_both_screen_shapes():
    from figurecheck.web.lessons import COVER, PORTRAIT, PROMO

    home = _request("/")[2].decode()
    assert 'id="watch-demo"' in home and 'aria-controls="demo"' in home
    assert home.count("<video ") == 1 and 'controls preload="none" playsinline' in home
    assert "<video " not in _request("/app")[2].decode()
    assert '"duration":"PT84S"' in home and 'Video transcript' in home
    assert '1:24' in home and 'data-demo-seek="44"' in home and 'kind="captions"' in home
    captions = _request(MEDIA_PATH + "FigureCheck-Promo-3.vtt")[2].decode()
    assert captions.startswith("WEBVTT") and "00:01:24.000" in captions and captions.count("-->") == 12
    csv_status, csv_headers, data = _request(MEDIA_PATH + "Cart-motion.csv")
    assert csv_status.startswith("200") and csv_headers["Content-Type"].startswith("text/csv")
    assert len(data.splitlines()) == 9 and b"3,5.8,0.35" in data
    assert _request(MEDIA_PATH + "demo.json")[0].startswith("404")
    assert home.index(f'src="{MEDIA_PATH}{PORTRAIT}?v={__version__}"') < home.index(
        f'src="{MEDIA_PATH}{PROMO}?v={__version__}"')
    for filename in (PROMO, PORTRAIT):
        status, headers, block = _request(MEDIA_PATH + filename, byte_range="bytes=0-31")
        assert status.startswith("206") and headers["Content-Type"] == "video/mp4"
        assert len(block) == 32 and block[4:8] == b"ftyp"
        # Both fast-start MP4s must advertise an AAC audio track before the media data.
        metadata = _request(MEDIA_PATH + filename, byte_range="bytes=0-131071")[2].split(b"mdat", 1)[0]
        assert b"soun" in metadata and b"mp4a" in metadata
    assert _request(MEDIA_PATH + COVER)[2].startswith(b"\xff\xd8")
    assert _request(MEDIA_PATH + "FigureCheck-Promo-2.jpg")[0].startswith("404")


def test_video_seek_head_and_missing_media():
    path = MEDIA_PATH + "getting-started.mp4"
    status, headers, movie = _request(path)
    assert status == "200 OK" and headers["Accept-Ranges"] == "bytes"
    size = len(movie)
    assert size == int(headers["Content-Length"]) > 10000
    status, headers, body = _request(path, method="HEAD")
    assert status == "200 OK" and int(headers["Content-Length"]) == size and not body
    for header, start, end in [
        ("bytes=0-1", 0, 1),
        ("bytes=23-65560", 23, 65560),
        ("bytes=-7", size - 7, size - 1),
        (f"bytes={size - 5}-", size - 5, size - 1),
        (f"bytes={size - 5}-{size + 2}", size - 5, size - 1),
    ]:
        status, headers, part = _request(path, byte_range=header)
        assert status.startswith("206") and part == movie[start:end + 1]
        assert headers["Content-Range"] == f"bytes {start}-{end}/{size}"
        assert int(headers["Content-Length"]) == len(part)
    for header in (f"bytes={size}-", "bytes=10-3", "bytes=-0"):
        status, headers, part = _request(path, byte_range=header)
        assert status.startswith("416") and headers["Content-Range"] == f"bytes */{size}"
        assert not part
    for name in ("../getting-started.mp4", "index.json", "unknown.mp4", "getting-started.py"):
        assert _request(MEDIA_PATH + name)[0].startswith("404")


def test_production_health_check_reports_release_metadata():
    status, headers, payload = _request("/healthz")

    assert status == "200 OK"
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert json.loads(payload) == {
        "status": "ok",
        "version": __version__,
        "build": __build_timestamp__,
    }


def test_official_glass_assets_are_self_hosted_with_correct_types():
    for filename, mime in (("glass.js", "text/javascript"), ("glass.css", "text/css"), ("LICENSE.txt", "text/plain")):
        status, headers, payload = _request('/static/glass/' + filename)
        assert status == '200 OK'
        assert headers['Content-Type'].startswith(mime)
        assert payload
        assert headers['X-Content-Type-Options'] == 'nosniff'
    assert _request('/static/glass/../../app.py')[0] == '404 Not Found'
    assert _request('/static/glass/unknown.js')[0] == '404 Not Found'


def test_tour_marker_round_trips_to_the_source_row_on_both_preview_sizes(monkeypatch):
    df = pd.DataFrame({"Time": [0, 1, 2, 4], "Height": [5, 7, 4, 1]}, index=[13, 16, 25, 32])
    monkeypatch.setitem(SESSIONS, "locate", {"df": df, "filename": "sample.csv"})
    for layout in ("", "portrait", "compact"):
        fields = {"sid": "locate", "x_col": "Time", "y_col": "Height", "preview": layout}
        marker = json.loads(_request(
            "/inspect", method="POST", body=urlencode({**fields, "locate_row": 3}).encode()
        )[2])
        assert marker["kind"] == "location"
        fields.update(u=marker["u"], v=marker["v"], radius=.015)
        result = json.loads(_request("/inspect", method="POST", body=urlencode(fields).encode())[2])
        assert result["kind"] == "point"
        assert (result["row"], result["key"], result["x"], result["y"]) == (3, "25", 2, 4)


def test_background_refresh_includes_matching_plot_fit_and_series_without_sheet(monkeypatch):
    from base64 import b64decode

    df = pd.DataFrame({"t": [1, 2, 3, 4], "A": [1, 3, 5, 7], "B": [2, 4, 6, 8],
                       "kind": ["red", "blue", "red", "blue"]})
    monkeypatch.setitem(SESSIONS, "refresh", {"df": df, "filename": "test.csv"})
    request = {"sid": "refresh", "x_col": "t", "y_col": "A", "y_cols": "B",
               "fit_model": "Linear", "export_format": "PDF"}
    status, headers, payload = _request("/refresh", method="POST", body=urlencode(request).encode())
    assert status.startswith("200") and "application/json" in headers["Content-Type"]
    result = json.loads(payload)
    assert b64decode(result["png"]).startswith(b"\x89PNG")
    assert "data-sheet-cell" not in result["parts"]["overview"]
    assert result["copy"] and result["filename"].endswith(".pdf")
    assert result["selectors"]["analysis_series"].count("<option") == 2
    assert parse_qs(result["query"])["y_cols"] == ["B"]
    request.pop("y_cols")
    request.update(group_col="kind", fit_model="None")
    result = json.loads(_request("/refresh", method="POST", body=urlencode(request).encode())[2])
    assert "red" in result["parts"]["visibility"] and "blue" in result["selectors"]["analysis_series"]
    assert not result["copy"]
    assert "error" in json.loads(_request("/refresh", method="POST", body=b"sid=expired")[2])


def test_help_validates_changes_and_keeps_current_table_in_place(monkeypatch):
    from figurecheck.web import help_chat

    def ask(data, content_type="application/json"):
        status, _, result = _request("/help/ask", method="POST", body=json.dumps(data).encode(),
                                     content_type=content_type)
        return int(status[:3]), json.loads(result)

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    question = {"question": "Plot distance against time"}
    assert ask(question)[0] == 503
    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: True)
    assert ask(question)[0] == 401
    monkeypatch.setattr("figurecheck.web.ai_access._web_user", lambda _: "test-edits")
    assert ask(question, "text/plain")[0] == 403
    assert ask({**question, "mode": "unsupported"})[0] == 400
    assert ask({**question, "table": "source"})[0] == 400
    df = pd.DataFrame({"time": range(22), "distance": range(1, 23)})
    monkeypatch.setitem(SESSIONS, "source", {"df": df})
    graph = {"source": "table", "title": "Distance", "kind": "Scatter", "fit": "Linear",
             "degree": 2, "x": "time", "y": "distance", "y_error": "", "points": []}

    stages = []

    def fake(question, history, lesson, mode, summary, image, *, stage=None):
        stages.append(stage)
        assert "21,22\n" in summary and "time,distance" in summary
        return {"answer": "Plot distance.", "graph": graph, "edits": []}

    monkeypatch.setattr(help_chat, "_ask", fake)
    current = {**question, "intent": "plot", "table": "source", "workspace": "source"}
    assert ask(current)[0] == 403
    current["consent"] = True
    for mode in ("luna", "terra"):
        status, reply = ask({**current, "mode": mode})
        assert status == 200 and "graph" not in reply
        assert reply["edits"]["fit_model"] == "Linear"
        assert reply["edits"]["y_col"] == "distance"
    # An unsolicited graph from the model is ignored on a question, not reported as a failed edit.
    status, answer = ask({**current, "intent": "ask"})
    assert stages == [None, None, "answer"]
    assert status == 200 and not {"warning", "edits", "graph"} & answer.keys()
    for invalid_history in ({"role": "system"}, [{"role": "developer", "content": "test"}],
                            [{"question": "x", "answer": "y", "web": "false"}],
                            [{"question": "x", "answer": "y" * 181000, "web": False}]):
        assert ask({**current, "history": invalid_history})[0] == 400
    graph["x"] = "not a column"
    assert "warning" in ask(current)[1]
    assert ask({**current, "file": {"kind": "jpeg", "base64": "?"}})[0] == 400
    edits = [{"field": "title", "value": "Speed"}, {"field": "log_y", "value": "true"}]
    monkeypatch.setattr(help_chat, "_ask", lambda *args: {"answer": "New title", "edits": edits})
    assert ask(current)[1]["edits"] == {"title": "Speed", "log_y": "true"}
    for invalid in ({"field": "sid", "value": "other"}, {"field": "y_col", "value": "other"},
                    {"field": "title", "value": "repeat"}, {"field": "degree", "value": "999"}):
        edits.append(invalid)
        assert "edits" not in ask(current)[1]
        edits.pop()
    pd.testing.assert_frame_equal(SESSIONS["source"]["df"], df)


def test_chat_stream_keeps_auth_errors_and_graph_results_separate(monkeypatch):
    from figurecheck.web import help_chat

    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: True)
    monkeypatch.setattr(help_chat, "_ask", lambda *args, **kwargs: {})
    monkeypatch.setattr("figurecheck.web.ai_access._web_user", lambda _: None)

    def request(question):
        body = json.dumps({"question": question, "intent": "research"}).encode()
        return _request("/help/ask", method="POST", body=body, content_type="application/json",
                        accept="application/x-ndjson")

    query = "Graph annual JMA tsunami warning issuances in Japan"
    status, headers, payload = request(query)
    assert status.startswith("401") and b"progress" not in payload
    monkeypatch.setattr("figurecheck.web.ai_access._web_user", lambda _: "stream-test")
    status, headers, payload = request(query)
    assert headers["Content-Type"].startswith("application/x-ndjson")
    assert headers["Cache-Control"] == "no-store" and "Content-Length" not in headers
    *updates, final = map(json.loads, payload.splitlines())
    assert [event["progress"] for event in updates] == [
        "Switching to Sol Extra High", "Searching the web", "Checking other sources"]
    assert all(set(event) == {"progress", "detail"} for event in updates)
    assert final["status"] == 503 and "graph" not in final["result"]
    _, _, payload = request("Graph annual unrelated observations")
    failure = json.loads(payload.splitlines()[-1])
    assert failure["status"] == 503 and "No verified" in failure["result"]["error"]


def test_research_graph_opens_with_private_view_and_sources(monkeypatch):
    from figurecheck.web import help_chat

    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    monkeypatch.setattr("figurecheck.web.ai_access._web_user", lambda _: "test-research")
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: True)
    source = {"title": "Observations", "url": "https://example.org/observations"}
    table = {"title": "Annual counts", "kind": "Line", "x_label": "Year", "y_label": "Count",
             "headers": ["Year", "Count"], "rows": [[2019, 2], [2020, 3]], "note": "Annual observations."}

    def search(*args, **kwargs):
        assert kwargs["research"]
        return {"answer": "Annual counts [1]", "sources": [source],
                "dataset_sources": [source], "dataset": table}

    monkeypatch.setattr(help_chat, "_ask", search)
    question = "Graph annual counts"
    body = json.dumps({"question": question, "intent": "research", "mode": "sol"}).encode()
    status, _, payload = _request("/help/ask", method="POST", body=body, content_type="application/json")
    assert status == "200 OK", payload
    reply = json.loads(payload)
    graph = reply["graph"]
    url = graph["url"]
    assert url.startswith("/app?view=") and "sid=" not in url
    sid = _view(url)["sid"][0]
    assert sid == graph["workspace"] and sid not in url
    session = SESSIONS[sid]
    assert session["data_origin"]["sources"] == reply["sources"]
    assert len(session["df"]) == 2
    assert _request(url.replace("/app?", "/plot?"))[2].startswith(b"\x89PNG")
    assert b"Original data sources" in _request(url)[2]


def test_chat_attachments_and_research_are_separate(monkeypatch):
    from base64 import b64encode

    from PIL import Image

    from figurecheck.web import help_chat

    monkeypatch.setenv("OPENAI_API_KEY", "mock-only")
    monkeypatch.setattr("figurecheck.web.ai_access._web_user", lambda _: "test-files")
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: True)
    calls = []
    output = []
    graph = {"source": "table", "title": "Distance", "kind": "Scatter", "fit": "Linear",
             "degree": 2, "x": "time", "y": "distance", "y_error": "", "points": []}

    class Stub:
        status = 200

        def __init__(self, host, timeout):
            assert host == "api.openai.com"

        def request(self, method, path, body, headers):
            calls.append(json.loads(body))

        def getresponse(self):
            return self

        def read(self, size):
            return json.dumps({"status": "completed", "output": output}).encode()

        def close(self):
            pass

    def ask(**kwargs):
        body = json.dumps({"question": "Plot these", "intent": "plot", **kwargs}).encode()
        status, _, payload = _request("/help/ask", method="POST", body=body, content_type="application/json")
        assert status.startswith("200"), payload
        return json.loads(payload)

    monkeypatch.setattr(help_chat, "HTTPSConnection", Stub)
    part = {"type": "output_text", "text": json.dumps({"answer": "Graph", "graph": graph, "edits": []})}
    output.append({"type": "message", "content": [part]})
    frame = pd.DataFrame({"time": range(25), "distance": range(1, 26)})
    excel, jpg = BytesIO(), BytesIO()
    frame.to_excel(excel, index=False)
    Image.new("RGB", (4, 4)).save(jpg, "JPEG")
    for kind, content in (("xlsx", excel.getvalue()), ("csv", frame.to_csv(index=False).encode()),
                          ("tsv", frame.to_csv(index=False, sep="\t").encode())):
        result = ask(file={"kind": kind, "base64": b64encode(content).decode()})
        sid = _view(result["graph"]["url"])["sid"][0]
        assert len(SESSIONS.pop(sid)["df"]) == 25
        assert "24,25" in calls[-1]["input"][0]["content"][1]["text"]
        assert calls[-1]["text"]["format"]["strict"] and "tools" not in calls[-1]
    part["text"] = "Document"
    for kind, content in (("pdf", b"%PDF-1.4\n%%EOF"), ("jpeg", jpg.getvalue())):
        response = ask(question="Describe this document", intent="ask", file={"kind": kind, "base64": b64encode(content).decode()})
        assert response["answer"] == "Document" and "text" not in calls[-1] and "tools" not in calls[-1]
        assert calls[-1]["input"][0]["content"][-1]["type"] == ("input_file" if kind == "pdf" else "input_image")
        part["text"] = json.dumps({"source": "table", "mode": "series", "title": "Test", "headers": ["X", "Y"],
                                  "x": 0, "y": [1], "rows": [[0, 1], [1, 2]]})
        imported = ask(file={"kind": kind, "base64": b64encode(content).decode()})
        assert calls[-1]["text"]["format"]["name"] == "visual_data"
        assert imported["graph"]["source"] == "Image transcription"
        SESSIONS.pop(_view(imported["graph"]["url"])["sid"][0])
        part["text"] = "Document"
    turns = [{"question": f"question {i}", "answer": f"answer {i}", "web": False} for i in range(40)]
    turns.append({"question": "I want a quadratic figure",
                  "answer": "Please provide the paired X and Y values.", "web": False})
    part["text"] = json.dumps({"answer": "Here is a parabola.", "graph": None, "edits": [],
                               "curve": {"expression": "x2", "lower": -5, "upper": 5}})
    question = "A theoretical graph of y=x2"
    for mode in ("luna", "terra"):
        result = ask(mode=mode, question=question, history=turns)
        assert len(calls[-1]["input"]) == 83
        assert calls[-1]["input"][0] == {"role": "user", "content": "question 0"}
        assert calls[-1]["input"][-3:-1] == [{"role": "user", "content": turns[-1]["question"]},
                                             {"role": "assistant", "content": turns[-1]["answer"]}]
        assert calls[-1]["input"][-1]["content"][0]["text"] == question
        assert not calls[-1]["store"]
        assert result["graph"]["title"] == "y = x²"
        query = _view(result["graph"]["url"])
        assert query["graph_type"] == ["Line"]
        plotted = SESSIONS.pop(query["sid"][0])["df"]
        assert len(plotted) == 401 and plotted["x"].iloc[[0, -1]].tolist() == [-5, 5]
        assert (plotted["x"] ** 2 == plotted["y"]).all()
    for expression in ("1/x", "unrecognized(x)", "x**"):
        part["text"] = json.dumps({"answer": "Test", "graph": None, "edits": [],
                                   "curve": {"expression": expression, "lower": -5, "upper": 5}})
        assert "warning" in ask()
    output.insert(0, {"type": "web_search_call", "status": "completed"})
    part.update(text="Gravity (link).", annotations=[{
        "type": "url_citation", "url": "https://example.org/science", "title": "Example",
        "start_index": 8, "end_index": 14,
    }])
    for mode in ("luna", "terra"):
        reply = ask(question="Explain gravity", intent="research", mode=mode, previous="private",
                    table="secret", settings="private", file={"kind": "pdf", "base64": "private"})
        assert reply["answer"] == "Gravity  [1]."
        assert reply["sources"][0]["url"] == "https://example.org/science"
        assert calls[-1]["tools"] == [{"type": "web_search"}]
        assert calls[-1]["input"] == [{"role": "user", "content": [{"type": "input_text", "text": "Explain gravity"}]}]
    turns.append({"question": "What is gravity?", "answer": "Gravity [1].", "web": True})
    ask(question="How about on the moon?", intent="research", history=turns)
    assert calls[-1]["input"] == [
        {"role": "user", "content": "What is gravity?"}, {"role": "assistant", "content": "Gravity [1]."},
        {"role": "user", "content": [{"type": "input_text", "text": "How about on the moon?"}]},
    ]
    part["annotations"][0]["url"] = "javascript:bad"
    assert not help_chat._research_reply({"output": output})


def test_fit_exclusion_actions_keep_source_data_and_can_be_restored():
    sid = "exclude-fit-only"
    df = pd.DataFrame({"x": [0, 1, 2, 3], "y": [1, 3, 50, 7]}, index=[10, 11, 12, 13])
    SESSIONS[sid] = {"df": df.copy(), "filename": "stars.csv"}
    try:
        body = urlencode({"sid": sid, "x_col": "x", "y_col": "y", "fit_model": "Linear",
                          "selected_outlier_rows": "12", "outlier_action": "exclude_fit"}).encode()
        status, headers, _ = _request("/remove", method="POST", body=body)
        assert status.startswith("303")
        query = _view(headers["Location"])
        assert query["excluded_fit_rows"] == ["12"]
        pd.testing.assert_frame_equal(SESSIONS[sid]["df"], df)
        query["outlier_action"] = ["restore_fit_all"]
        status, headers, _ = _request("/remove", method="POST", body=urlencode(query, doseq=True).encode())
        assert status.startswith("303")
        assert "excluded_fit_rows" not in _view(headers["Location"])
        pd.testing.assert_frame_equal(SESSIONS[sid]["df"], df)
    finally:
        SESSIONS.pop(sid, None)


def test_home_sign_in_uses_configured_account_and_stays_offline_safe(monkeypatch):
    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    html = _request("/")[2].decode()
    header = html.partition("</header>")[0]
    assert 'href="/app?signin=account">Sign in</a>' in header
    assert header.index("Sign in</a>") < header.index("Open app")
    assert "/static/glass/cloud.js" in html and 'id="save-manager"' not in html
    assert 'id="google-sign-in-button"' in _request("/app?signin=account")[2].decode()
    monkeypatch.setenv("FIGURECHECK_OFFLINE", "1")
    assert b"signin=account" not in _request("/")[2]


def test_production_auth_callback_can_complete_supabase_sign_in(monkeypatch):
    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")

    status, headers, payload = _request("/auth/callback?code=test-code")

    assert status == "200 OK"
    assert headers["Content-Type"] == "text/html; charset=utf-8"
    html = payload.decode("utf-8")
    assert "FigureCheck Web" in html
    assert 'AUTH_CALLBACK_PATH = "/auth/callback"' in html
    assert "detectSessionInUrl: true" in html


def test_production_root_has_windows_download_and_security_headers():
    status, headers, payload = _request("/")
    html = payload.decode("utf-8")

    assert status == "200 OK"
    assert 'href="/windows"' in html
    assert "Download for Windows (.exe)" in html
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert "script-src 'self' 'nonce-" in headers["Content-Security-Policy"]
    assert "script-src-attr 'none'" in headers["Content-Security-Policy"]
    assert "https://*.supabase.co" not in headers["Content-Security-Policy"]
    assert headers["Strict-Transport-Security"] == "max-age=31536000"
    assert "connect-src 'self' https://*.google-analytics.com" in headers["Content-Security-Policy"]


def test_production_named_tutorial_routes_and_entry_button():
    status, _, root_payload = _request("/")
    root_html = root_payload.decode("utf-8")

    assert status == "200 OK"
    assert 'href="/tutorial"' in root_html
    assert "View tutorials" in root_html
    assert 'data-help-chat>Help chat' in root_html
    assert 'href="/tools"' in root_html
    assert 'href="/science"' in root_html
    assert "Read science guides" in root_html
    assert "Free Scientific Graph Maker and Curve Fitting Tool" in root_html

    status, _, payload = _request("/tutorial")
    index_html = payload.decode("utf-8")
    assert status == "200 OK"
    assert "Scientific plotting tutorials and practical guides" in index_html
    assert '<link rel="canonical" href="https://figurecheck.app/tutorial">' in index_html

    for slug in tutorial_slugs():
        status, _, payload = _request(f"/tutorial/{slug}")
        html = payload.decode("utf-8")
        assert status == "200 OK"
        assert html.count("https://www.googletagmanager.com/gtag/js") == 1
        assert f'href="/tutorial/{slug}" class="active"' in html
        assert len(payload) < 60000

    status, _, payload = _request("/tutorial/missing")
    assert status == "404 Not Found"
    assert payload == b"Tutorial not found."


def test_public_learning_pages_are_lightweight_and_cacheable():
    for path in ["/tutorial", "/tutorial/getting-started", "/tools", *(f"/tools/{slug}" for slug in tool_slugs()), "/science", *(f"/science/{slug}" for slug in science_guide_slugs()), "/about"]:
        status, headers, payload = _request(path)
        html = payload.decode("utf-8")

        assert status == "200 OK"
        assert headers["Cache-Control"] == "public, max-age=300, stale-while-revalidate=86400"
        assert len(payload) < 60000
        assert "figurecheck-save-manager" not in html
        assert "PUBLIC_JS" not in html


def test_science_guides_have_useful_content_sources_and_structured_data():
    assert len(science_guide_slugs()) == len(set(science_guide_slugs()))
    assert set(science_guide_slugs()).isdisjoint(tutorial_slugs())

    status, _, payload = _request("/science")
    index_html = payload.decode("utf-8")
    assert status == "200 OK"
    assert "<h1>Science guides</h1>" in index_html
    assert 'id="science-search"' in index_html
    assert "About and editorial standards" in index_html

    for slug in science_guide_slugs():
        status, _, payload = _request(f"/science/{slug}")
        html = payload.decode("utf-8")
        assert status == "200 OK"
        assert f'<link rel="canonical" href="https://figurecheck.app/science/{slug}">' in html
        assert '"@type":"Article"' in html
        assert '"@type":"BreadcrumbList"' in html
        assert "Short answer" in html
        assert "Worked example" in html
        assert "Common mistakes to avoid" in html
        assert "Sources and further reading" in html
        assert 'href="/about#ai-use"' in html
        assert "Try this in FigureCheck" in html
        assert 'action="/tutorial/start"' in html
        assert html.count("https://www.googletagmanager.com/gtag/js") == 1
        assert len(payload) < 70000

    status, _, payload = _request("/science/missing")
    assert status == "404 Not Found"
    assert payload == b"Science guide not found."

    status, _, payload = _request("/about")
    about = payload.decode("utf-8")
    assert status == "200 OK"
    assert "Editorial standards" in about
    assert 'id="ai-use"' in about
    assert "ChatGPT and Codex" in about
    assert "Ask AI is optional" in about
    assert "asks before sharing your current table" in about
    assert "without sending your table to OpenAI" in about
    assert "FigureCheck Editorial Team" not in about
    assert "We do not claim credentials or endorsements" in about


def test_free_tools_have_canonical_metadata_and_workflows():
    status, _, payload = _request("/tools/scientific-graph-maker")
    html = payload.decode("utf-8")
    assert status == "200 OK"
    assert '<link rel="canonical" href="https://figurecheck.app/tools/scientific-graph-maker">' in html
    assert 'action="/new"' in html

    status, _, payload = _request("/tools/curve-fitting")
    html = payload.decode("utf-8")
    assert status == "200 OK"
    assert 'value="choosing-a-curve-fit"' in html

    status, _, payload = _request("/tools/uncertainty-calculator")
    html = payload.decode("utf-8")
    assert status == "200 OK"
    assert 'id="unc-calculate"' in html
    assert 'id="gradient-calculate"' in html

    status, _, payload = _request("/tools/missing")
    assert status == "404 Not Found"
    assert payload == b"Tool not found."


def test_google_site_verification_meta_is_optional_and_escaped(monkeypatch):
    monkeypatch.delenv("FIGURECHECK_GOOGLE_SITE_VERIFICATION", raising=False)
    _, _, payload = _request("/tools")
    assert "google-site-verification" not in payload.decode("utf-8")

    monkeypatch.setenv("FIGURECHECK_GOOGLE_SITE_VERIFICATION", 'token<&"')
    _, _, payload = _request("/tools")
    assert '<meta name="google-site-verification" content="token&lt;&amp;&quot;">' in payload.decode("utf-8")


def test_tutorial_practice_actions_open_configured_editable_sessions():
    for slug in tutorial_slugs():
        body = urlencode({"slug": slug}).encode("utf-8")
        status, headers, _ = _request("/tutorial/start", method="POST", body=body)
        location = headers["Location"]
        query = _view(location)
        sid = query["sid"][0]
        practice = tutorial_practice(slug)

        assert status == "303 See Other"
        assert practice is not None
        assert query["active_tab"] == [dict(practice.query)["active_tab"]]
        assert query["workspace_mode"] == [practice.mode]
        assert list(SESSIONS[sid]["df"].columns) == list(practice.columns)
        assert len(SESSIONS[sid]["df"]) == len(practice.rows)
        assert SESSIONS[sid]["tutorial_slug"] == slug
        SESSIONS.pop(sid)


def test_production_sitemap_lists_only_stable_public_pages():
    status, headers, payload = _request("/sitemap.xml")

    assert status == "200 OK"
    assert headers["Content-Type"] == "application/xml; charset=utf-8"
    root = ET.fromstring(payload)
    namespace = {
        "sm": "http://www.sitemaps.org/schemas/sitemap/0.9",
        "image": "http://www.google.com/schemas/sitemap-image/1.1",
    }
    locations = [node.text for node in root.findall("sm:url/sm:loc", namespace)]
    modified = [node.text for node in root.findall("sm:url/sm:lastmod", namespace)]
    assert locations == [
        "https://figurecheck.app/",
        "https://figurecheck.app/app",
        "https://figurecheck.app/tutorial",
        "https://figurecheck.app/tools",
        "https://figurecheck.app/science",
        "https://figurecheck.app/about",
        "https://figurecheck.app/validation",
        "https://figurecheck.app/stats",
        "https://figurecheck.app/changelog",
        *(f"https://figurecheck.app/tutorial/{slug}" for slug in tutorial_slugs()),
        *(f"https://figurecheck.app/tools/{slug}" for slug in tool_slugs()),
        *(f"https://figurecheck.app/science/{slug}" for slug in science_guide_slugs()),
    ]
    build_date = datetime.strptime(__build_timestamp__, "%Y%m%d-%H%M%S").date()
    assert modified == [build_date.isoformat()] * len(locations)
    image_locations = [node.text for node in root.findall("sm:url/image:image/image:loc", namespace)]
    assert image_locations == [
        "https://figurecheck.app/static/examples/scientific-scatter-plot-with-error-bars.png",
        *(f"https://figurecheck.app{path}" for path in tutorial_image_paths().values()),
        *(f"https://figurecheck.app{path}" for path in science_image_paths().values()),
    ]
    assert b"sid=" not in payload
    assert b"/download" not in payload

    status, headers, payload = _request("/robots.txt")
    assert status == "200 OK"
    assert headers["Content-Type"] == "text/plain; charset=utf-8"
    assert payload.decode("utf-8") == (
        "User-agent: *\n"
        "Allow: /\n"
        "Sitemap: https://figurecheck.app/sitemap.xml\n"
    )


def test_production_example_images_are_public_cacheable_pngs():
    for image_path in tutorial_image_paths().values():
        status, headers, payload = _request(image_path)
        assert status == "200 OK"
        assert headers["Content-Type"] == "image/png"
        assert headers["Cache-Control"] == "public, max-age=31536000, immutable"
        assert payload.startswith(b"\x89PNG\r\n\x1a\n")

    status, _, payload = _request("/static/examples/not-allowed.png")
    assert status == "404 Not Found"
    assert payload == b"Image not found."


def test_production_favicon_supports_explicit_and_browser_fallback_paths():
    for path in ("/favicon.png", "/favicon.ico"):
        status, headers, payload = _request(path)

        assert status == "200 OK"
        assert headers["Content-Type"] == "image/png"
        assert headers["Cache-Control"] == "public, max-age=604800"
        assert payload.startswith(b"\x89PNG\r\n\x1a\n")


def test_mac_uses_workspace_instead_of_unsigned_launcher():
    home = _request("/")[2].decode()
    assert 'href="#mac" data-mac-only' in home
    assert "Add to Dock" in home and 'href="/mac"' not in home
    for method in ("GET", "HEAD"):
        status, headers, body = _request("/mac", method=method)
        assert status.startswith("303") and headers["Location"] == "/app"
        assert not body and "Content-Disposition" not in headers
    mac = json.loads(_request("/release.json")[2])["mac"]
    assert mac["type"] == "web" and mac["url"] == "https://figurecheck.app/app"


def test_windows_file_and_release_information(monkeypatch):
    from hashlib import sha256
    monkeypatch.delenv("FIGURECHECK_WINDOWS_DOWNLOAD_URL", raising=False)
    status, _, manifest = _request("/release.json")
    assert status == "200 OK"
    info = json.loads(manifest)["windows"]
    status, headers, data = _request("/windows")
    assert status == "200 OK" and data.startswith(b"MZ")
    assert headers["Content-Type"] == "application/octet-stream"
    filename = f"FigureCheck-v{info['version']}.exe"
    assert filename in headers["Content-Disposition"]
    assert sha256(data).hexdigest() == info["sha256"]
    assert _request("/windows.sha256")[2].decode().split() == [info["sha256"], filename]


def test_promotional_example_uses_same_wave_fit_in_editor_and_preserves_tutorial():
    from figurecheck.web import home
    from figurecheck.web.app import _create_tutorial_session

    wave = home.examples()[0]
    assert max(wave["curve"]) - min(wave["curve"]) > 1.9
    for demo, expected in ((True, "2"), (False, "1")):
        sid, location = _create_tutorial_session(wave["slug"], example=demo)
        try:
            assert urlparse(location).path == "/app"
            assert _view(location)["degree"] == [expected]
        finally:
            SESSIONS.pop(sid, None)


def test_landing_page_and_workspace_paths():
    home = _request("/?utm_source=example")[2]
    assert b'id="live-example"' in home and b'id="upload-form"' not in home
    assert b'href="/app"' in home
    for url in ("/app", "/app/", "/?sid=old", "/auth/callback"):
        status, _, html = _request(url)
        assert status == "200 OK"
        assert b'id="upload-form"' in html and b'id="release-notice"' in html
        assert b'link rel="canonical" href="https://figurecheck.app/app"' in html
    assert b'id="live-example"' not in _request("/app?build=ai")[2]


def test_windows_download_redirects_to_configured_release(monkeypatch):
    download_url = "https://downloads.example.com/FigureCheck-v2.2.0-windows.zip"
    monkeypatch.setenv("FIGURECHECK_WINDOWS_DOWNLOAD_URL", download_url)

    status, headers, _ = _request("/windows")

    assert status == "302 Found"
    assert headers["Location"] == download_url


def test_production_upload_limit_returns_friendly_error(monkeypatch):
    monkeypatch.setenv("FIGURECHECK_MAX_UPLOAD_MB", "1")
    captured: dict[str, object] = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    environ = {
        "REQUEST_METHOD": "POST",
        "PATH_INFO": "/upload",
        "QUERY_STRING": "",
        "CONTENT_LENGTH": str(2 * 1024 * 1024),
        "CONTENT_TYPE": "multipart/form-data; boundary=test",
        "wsgi.input": BytesIO(b""),
    }
    payload = b"".join(application(environ, start_response)).decode("utf-8")

    assert str(captured["status"]).startswith("413 ")
    assert "That upload is too large" in payload
    assert "Traceback" not in payload


def test_project_restore_uses_its_separate_larger_request_limit(monkeypatch):
    monkeypatch.setenv("FIGURECHECK_MAX_UPLOAD_MB", "1")
    monkeypatch.setenv("FIGURECHECK_MAX_PROJECT_MB", "8")

    def request_with_length(length: int) -> tuple[str, str]:
        captured: dict[str, object] = {}

        def start_response(status, headers):
            captured["status"] = status
            captured["headers"] = dict(headers)

        environ = {
            "REQUEST_METHOD": "POST",
            "PATH_INFO": "/project/restore",
            "QUERY_STRING": "",
            "CONTENT_LENGTH": str(length),
            "CONTENT_TYPE": "application/json",
            "wsgi.input": BytesIO(b""),
        }
        payload = b"".join(application(environ, start_response)).decode("utf-8")
        return str(captured["status"]), payload

    status, payload = request_with_length(1536 * 1024)
    assert status.startswith("400 ")
    assert "upload was interrupted" in payload

    status, payload = request_with_length(9 * 1024 * 1024)
    assert status.startswith("413 ")
    assert "8 MB" in payload


def test_production_blank_table_can_be_created_and_edited_without_upload():
    boundary = "figurecheck-test-boundary"
    multipart = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="workspace_mode"\r\n\r\n'
        "Simple\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="language"\r\n\r\n'
        "English\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="theme"\r\n\r\n'
        "System\r\n"
        f"--{boundary}--\r\n"
    ).encode("utf-8")

    status, headers, _ = _request(
        "/new",
        method="POST",
        body=multipart,
        content_type=f"multipart/form-data; boundary={boundary}",
    )

    assert status == "303 See Other"
    location = str(headers["Location"])
    sid = _view(location)["sid"][0]
    assert SESSIONS[sid]["df"].isna().all().all()

    cells: list[str] = []
    for row in range(8):
        cells.extend([str(row + 1) if row < 3 else "", str((row + 1) * 10) if row < 3 else ""])
    table_body = urlencode(
        [
            ("sid", sid),
            ("x_col", "X"),
            ("y_col", "Y"),
            ("table_column", "X"),
            ("table_column", "Y"),
            *(("table_row_position", str(row)) for row in range(8)),
            *(("table_cell", value) for value in cells),
            ("table_action", "apply"),
        ]
    ).encode("utf-8")
    status, headers, _ = _request("/table", method="POST", body=table_body)

    assert status == "303 See Other"
    assert SESSIONS[sid]["df"].to_dict(orient="list") == {
        "X": [1.0, 2.0, 3.0],
        "Y": [10.0, 20.0, 30.0],
    }
    assert _view(headers["Location"])["workspace"] == ["data"]

    status, headers, payload = _request(f"/plot?sid={sid}&x_col=X&y_col=Y")
    assert status == "200 OK"
    assert headers["Content-Type"] == "image/png"
    assert payload.startswith(b"\x89PNG\r\n\x1a\n")


def test_phone_preview_dimensions_do_not_change_exports():
    sid = "phone-preview"
    SESSIONS[sid] = {"df": pd.DataFrame({"X": [1, 2, 3], "Y": [3, 5, 7]}), "filename": "test.csv"}
    for route, view, expected in [
        ("plot", "portrait", (840, 1080)),
        ("plot", "landscape", (1200, 760)),
        ("plot", "compact", (1024, 820)),
        ("download", "compact", (1400, 900)),
        ("download", "portrait", (1400, 900)),
    ]:
        status, _, png = _request(
            f"/{route}?sid={sid}&x_col=X&y_col=Y&preview={view}&width_px=1400&height_px=900&export_dpi=100"
        )
        assert status == "200 OK"
        assert (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big")) == expected


def test_production_outlier_removal_matches_string_and_numeric_row_labels():
    sid = "remove-outlier-test"
    SESSIONS[sid] = {
        "df": pd.DataFrame({"x": [1, 2, 3], "y": [2, 50, 6]}, index=[10, 11, 12]),
        "filename": "data.csv",
    }
    body = urlencode(
        [
            ("sid", sid),
            ("x_col", "x"),
            ("y_col", "y"),
            ("selected_outlier_rows", "11"),
        ]
    ).encode("utf-8")

    status, headers, _ = _request("/remove", method="POST", body=body)

    assert status == "303 See Other"
    assert list(SESSIONS[sid]["df"].index) == [10, 12]
    assert list(SESSIONS[sid]["removed_outliers"].index) == [11]
    assert _view(headers["Location"])["active_tab"] == ["stats"]

    restore_body = urlencode(
        [
            ("sid", sid),
            ("x_col", "x"),
            ("y_col", "y"),
            ("outlier_action", "restore_all"),
        ]
    ).encode("utf-8")
    status, headers, _ = _request("/restore-outliers", method="POST", body=restore_body)

    assert status == "303 See Other"
    assert list(SESSIONS[sid]["df"].index) == [10, 11, 12]
    assert SESSIONS[sid]["removed_outliers"].empty

    SESSIONS[sid]["suggested_outlier_rows"] = ("11",)
    remove_all_body = urlencode(
        [
            ("sid", sid),
            ("x_col", "x"),
            ("y_col", "y"),
            ("outlier_action", "remove_all"),
        ]
    ).encode("utf-8")
    status, _, _ = _request("/remove", method="POST", body=remove_all_body)

    assert status == "303 See Other"
    assert list(SESSIONS[sid]["df"].index) == [10, 12]
    assert list(SESSIONS[sid]["removed_outliers"].index) == [11]


def test_production_table_error_stays_in_the_active_project():
    sid = "table-error-test"
    SESSIONS[sid] = {
        "df": pd.DataFrame({"X": [1.0], "Y": [2.0]}),
        "filename": "data.csv",
    }
    body = urlencode(
        [
            ("sid", sid),
            ("x_col", "X"),
            ("y_col", "Y"),
            ("table_column", "X"),
            ("table_column", "X"),
            ("table_row_position", "0"),
            ("table_cell", "1"),
            ("table_cell", "2"),
            ("table_action", "apply"),
        ]
    ).encode("utf-8")

    status, headers, _ = _request("/table", method="POST", body=body)

    assert status == "303 See Other"
    location = str(headers["Location"])
    assert "sid=" not in location
    assert _view(location)["sid"] == [sid]
    assert "table_error" in _view(location)


def test_production_figure_download_returns_a_named_file():
    sid = "download-test"
    SESSIONS[sid] = {
        "df": pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 8]}),
        "filename": "data.csv",
    }

    status, headers, payload = _request(f"/download?sid={sid}&x_col=x&y_col=y")

    assert status == "200 OK"
    assert headers["Content-Type"] == "image/png"
    assert f"figurecheck-v{__version__}-figure.png" in headers["Content-Disposition"]
    assert payload.startswith(b"\x89PNG\r\n\x1a\n")


def test_production_invalid_figure_download_returns_text_not_html_attachment():
    sid = "invalid-download-test"
    SESSIONS[sid] = {
        "df": pd.DataFrame({"X": [pd.NA] * 8, "Y": [pd.NA] * 8}),
        "filename": "Untitled spreadsheet",
    }

    status, headers, payload = _request(f"/download?sid={sid}&x_col=X&y_col=Y")

    assert status == "400 Bad Request"
    assert headers["Content-Type"] == "text/plain; charset=utf-8"
    assert "Content-Disposition" not in headers
    assert b"<!doctype html>" not in payload.lower()
    assert payload


def test_production_table_formula_calculates_and_reports_friendly_errors():
    sid = "formula-table-test"
    SESSIONS[sid] = {
        "df": pd.DataFrame({"X": [pd.NA, pd.NA], "Y": [pd.NA, pd.NA]}),
        "filename": "Untitled spreadsheet",
        "table_formulas": {},
    }
    body = urlencode(
        [
            ("sid", sid),
            ("x_col", "X"),
            ("y_col", "Y"),
            ("table_column", "X"),
            ("table_column", "Y"),
            ("table_row_position", "0"),
            ("table_row_position", "1"),
            ("table_cell", "2"),
            ("table_cell", "10"),
            ("table_cell", "4"),
            ("table_cell", "=AVERAGE(A1:A2)"),
            ("table_action", "apply"),
        ]
    ).encode("utf-8")

    status, headers, _ = _request("/table", method="POST", body=body)

    assert status == "303 See Other"
    assert SESSIONS[sid]["df"].to_dict(orient="list") == {
        "X": [2.0, 4.0],
        "Y": [10.0, 3.0],
    }
    assert SESSIONS[sid]["table_formulas"] == {("1", "Y"): "=AVERAGE(A1:A2)"}
    assert "table_error" not in _view(headers["Location"])

    bad_body = body.replace(b"%3DAVERAGE%28A1%3AA2%29", b"%3D1%2F0")
    status, headers, _ = _request("/table", method="POST", body=bad_body)
    assert status == "303 See Other"
    assert "table_error" in _view(headers["Location"])
    assert SESSIONS[sid]["df"].to_dict(orient="list") == {
        "X": [2.0, 4.0],
        "Y": [10.0, 3.0],
    }


def test_production_table_autosave_returns_json_and_preserves_last_valid_table():
    sid = "table-autosave-test"
    original = pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]})
    SESSIONS[sid] = {
        "df": original.copy(),
        "filename": "Untitled spreadsheet",
        "table_formulas": {},
    }
    body = urlencode(
        [
            ("sid", sid),
            ("x_col", "X"),
            ("y_col", "Y"),
            ("table_column", "Time"),
            ("table_column", "Signal"),
            ("y_range_min", "1.25"),
            ("y_range_max", "10"),
            ("table_row_position", "0"),
            ("table_row_position", "1"),
            ("table_cell", "1"),
            ("table_cell", "3"),
            ("table_cell", "2"),
            ("table_cell", "=A2*2"),
            ("table_action", "apply"),
        ]
    ).encode("utf-8")

    status, headers, payload = _request("/table/autosave", method="POST", body=body)

    assert status == "200 OK"
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    result = json.loads(payload)
    assert result["ok"] is True
    assert result["renames"] == {"X": "Time", "Y": "Signal"}
    target = _view(result["location"])
    assert target["y_range_min"] == ["1.25"]
    assert target["y_range_max"] == ["10"]
    assert target["x_col"] == ["Time"]
    assert target["y_col"] == ["Signal"]
    assert target["workspace"] == ["data"]
    assert SESSIONS[sid]["df"].to_dict(orient="list") == {
        "Time": [1.0, 2.0],
        "Signal": [3.0, 4.0],
    }
    accepted = SESSIONS[sid]["df"].copy()

    bad_body = body.replace(b"%3DA2%2A2", b"%3D1%2F0")
    status, headers, payload = _request("/table/autosave", method="POST", body=bad_body)

    assert status == "400 Bad Request"
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert "divides by zero" in json.loads(payload)["error"]
    pd.testing.assert_frame_equal(SESSIONS[sid]["df"], accepted)


def test_sheet_growth_preserves_ids_and_returns_formula_values():
    sid = "sheet-growth"
    SESSIONS[sid] = {
        "df": pd.DataFrame({"X": [1], "Y": [2]}, index=[3]),
        "removed_outliers": pd.DataFrame({"X": [5], "Y": [6]}, index=[4]),
    }
    body = urlencode({
        "sid": sid, "x_col": "X", "y_col": "Y", "title": "Y vs X",
        "x_label": "Time (s)", "y_label": "Y",
        "table_column": ["Time", "Height", "", "Signal", ""],
        "table_row_position": ["0", "1", "2"],
        "table_cell": ["1", "2", "", "4", "", "2", "4", "", "8", "", "3", "6", "=SUM(B1:B3)", "12", ""],
    }, doseq=True).encode()
    status, _, payload = _request("/table/autosave", method="POST", body=body)
    assert status == "200 OK"
    result = json.loads(payload)
    assert result["columns"] == ["Time", "Height", "Column C", "Signal"]
    assert result["results"] == [[2, 2, "12.0"]]
    assert result["rows"] == 3
    query = _view(result["location"])
    assert query["title"] == ["Height vs Time"]
    assert query["x_label"] == ["Time (s)"]
    assert query["y_label"] == ["Height"]
    assert list(SESSIONS[sid]["df"].index) == [3, 5, 6]
    assert list(SESSIONS[sid]["removed_outliers"].index) == [4]
    before = SESSIONS[sid]["df"].copy()
    status, _, _ = _request("/table/autosave", method="POST", body=body.replace(
        b"table_row_position=2", b"table_row_position=250"
    ))
    assert status == "400 Bad Request"
    pd.testing.assert_frame_equal(SESSIONS[sid]["df"], before)


def test_large_row_selections_have_short_urls_and_keep_exact_ids():
    keys = tuple(str(i) for i in range(250))
    encoded = _pack_rows(keys)
    assert encoded == "[[0,249]]"
    assert _sheet_rows({"plot_rows": [encoded]}, "plot_rows") == keys
    mixed = ("003", "1", "2", "4", "label", "7", "8", "9")
    assert _sheet_rows({"marked_rows": [_pack_rows(mixed)]}, "marked_rows") == mixed


def test_plot_rows_affects_graph_and_exports_but_not_table_or_saved_project():
    sid = "selected-plot"
    df = pd.DataFrame({"X": [1, 2, 3, 4], "Y": [2, 4, 6, 10001]}, index=[5, 10, 20, 30])
    SESSIONS[sid] = {"df": df, "filename": "selected.csv"}
    query = urlencode({
        "sid": sid, "plot_rows": "[5,10,20]", "marked_rows": "[10,20]",
        "x_col": "X", "y_col": "Y", "fit_model": "Linear",
    })
    status, _, html = _request("/?" + query)
    assert status == "200 OK"
    assert b"Plotting 3 of 4 rows" in html and b"Row 4, Y" in html
    assert b'plot_rows=%5B' not in html and b'marked_rows=%5B' not in html
    assert b'name="plot_rows" value="[5,10,20]"' in html
    assert b"name='marked_rows' value='[10,20]'" in html
    status, _, code = _request("/code?" + query)
    assert status == "200 OK"
    assert b"10001" not in code
    status, _, payload = _request("/project.json?" + query)
    assert status == "200 OK"
    project = json.loads(payload)
    assert "10001" in project["table_json"]
    assert project["query"]["plot_rows"] == ["[5,10,20]"]
    pd.testing.assert_frame_equal(SESSIONS[sid]["df"], df)


def test_production_project_package_restores_after_original_session_is_gone():
    sid = "project-save-test"
    SESSIONS[sid] = {
        "df": pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]}, index=[10, 11]),
        "filename": "saved.csv",
        "table_formulas": {("11", "Y"): "=A1+A2"},
        "settings": {"workspace_mode": "Simple", "theme": "Dark", "language": "English"},
    }

    status, headers, payload = _request(
        f"/project.json?sid={sid}&x_col=X&y_col=Y&theme=Dark&title=Saved+graph"
    )

    assert status == "200 OK"
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    project = json.loads(payload)
    assert project["schema_version"] == 2
    assert project["project_id"] == SESSIONS[sid]["project_id"]
    assert project["integrity"]["algorithm"] == "sha256"
    assert project["query"]["title"] == ["Saved graph"]
    assert "sid" not in project["query"]

    del SESSIONS[sid]
    status, headers, payload = _request(
        "/project/restore",
        method="POST",
        body=json.dumps(project).encode("utf-8"),
        content_type="application/json",
    )

    assert status == "200 OK"
    result = json.loads(payload)
    restored_query = _view(result["location"])
    restored_sid = restored_query["sid"][0]
    assert restored_query["title"] == ["Saved graph"]
    pd.testing.assert_frame_equal(
        SESSIONS[restored_sid]["df"],
        pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]}, index=[10, 11]),
    )
    assert SESSIONS[restored_sid]["table_formulas"] == {("11", "Y"): "=A1+A2"}
    assert SESSIONS[restored_sid]["project_id"] == project["project_id"]


def test_named_copy_keeps_original_file_and_figure_titles_separate(monkeypatch):
    df = pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]})
    monkeypatch.setitem(SESSIONS, "original", {"df": df, "filename": "readings.csv"})
    fields = {"sid": "original", "x_col": "X", "y_col": "Y", "title": "My graph",
              "project_name": "Lab 1.2", "copy_name": 'Run "A" <trial>'}
    status, _, snapshot = _request("/project/snapshot", method="POST", body=urlencode(fields).encode())
    assert status == "200 OK"
    copy = json.loads(snapshot)
    assert copy["name"] == fields["copy_name"]
    assert copy["filename"] == "readings.csv"
    assert copy["query"]["title"] == ["My graph"]
    assert not {"project_name", "copy_name"}.intersection(copy["query"])
    assert SESSIONS["original"]["project_name"] == "Lab 1.2"
    status, _, data = _request("/project/import", method="POST", body=snapshot, content_type="application/json")
    assert status == "200 OK"
    location = json.loads(data)["location"]
    sid = _view(location)["sid"][0]
    try:
        assert SESSIONS[sid]["project_id"] != copy["project_id"]
        assert SESSIONS[sid]["project_name"] == fields["copy_name"]
        assert 'value="Run &quot;A&quot; &lt;trial&gt;"' in _request(location)[2].decode()
        pd.testing.assert_frame_equal(SESSIONS[sid]["df"], df)
    finally:
        SESSIONS.pop(sid, None)


def test_production_project_restore_returns_json_error():
    status, headers, payload = _request(
        "/project/restore",
        method="POST",
        body=b"not-json",
        content_type="application/json",
    )

    assert status == "400 Bad Request"
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert "valid JSON" in json.loads(payload)["error"]


def test_processing_guides_open_the_documented_calculation_and_share_source():
    from figurecheck.web.labs import PRACTICE, practice_recipe
    from figurecheck.core.processing import run
    from figurecheck.web.app import SESSIONS
    from urllib.parse import urlsplit
    import pandas as pd

    sitemap = _request("/sitemap.xml")[2].decode()
    for slug in PRACTICE:
        assert "/science/" + slug in sitemap
        assert f"process-{slug}.png" in sitemap
        assert _request(f"/static/examples/process-{slug}.png")[2].startswith(b"\x89PNG")
        status, _, csv = _request(f"/examples/{slug}.csv")
        assert status == "200 OK"
        status, headers, _ = _request("/tutorial/start", method="POST", body=urlencode({"slug":slug}).encode())
        location = headers["Location"]
        query = _view(location)
        key = query["sid"][0]
        try:
            assert query["practice_operation"] == [slug]
            first = SESSIONS[key]["df"]
            pd.testing.assert_frame_equal(pd.read_csv(BytesIO(csv)), first, check_dtype=False)
            settings = practice_recipe(slug)
            expected, note = run(first, settings)
            status, _, payload = _request("/analysis", method="POST", content_type="application/json",
                body=json.dumps(dict(action="preview", recipe=settings, query=urlsplit(location).query)).encode())
            assert status == "200 OK" and json.loads(payload)["n"] == len(expected)
            assert json.loads(payload)["note"] == note
        finally:
            SESSIONS.pop(key)


def test_multi_figure_long_project_restores_and_exports_only_requested_data():
    from figurecheck.web.app import _create_web_session
    from figurecheck.web.projects import serialize_web_project

    sid, _ = _create_web_session(pd.DataFrame({"t":range(35), "v":range(35)}), "measurements.csv", {})
    # Deliberately use long but valid labels for mutually independent snapshots.
    title = "Measurement with a long caption " * 140
    data = dict(sid=[sid], x_col=["t"], y_col=["v"], fit_model=["Linear"], settings_present=["1"],
                title=[title], export_format=["PDF"])
    payload = serialize_web_project(SESSIONS[sid], data)
    status, _, body = _request("/project/import", method="POST", body=json.dumps(payload).encode(),
                               content_type="application/json")
    assert status == "200 OK"
    url = json.loads(body)["location"]
    assert len(url) < 150 and "?view=" in url and "sid=" not in url
    query = urlparse(url).query
    fresh = _view(url)["sid"][0]
    try:
        assert SESSIONS[sid]["project_id"] != SESSIONS[fresh]["project_id"]
        assert json.loads(_request("/project.json?"+query)[2])["query"]["title"] == [title]
        for path, start in [("plot", b"\x89PNG"), ("download", b"%PDF"), ("stats.csv", b"\xef\xbb\xbf"),
                            ("code", b"")]:
            status, _, content = _request("/"+path+"?"+query)
            assert status == "200 OK" and content.startswith(start) and len(content)>100
            if path == "code":
                assert "Linear" in content.decode()
        post = _request("/project/snapshot", method="POST", body=urlencode({**data, "sid":[fresh]},doseq=True).encode())
        assert post[0]=="200 OK" and json.loads(post[2])["query"]["title"]==[title]
        assert _request("/download?" + query + "x")[0].startswith("400")
    finally:
        SESSIONS.pop(sid)
        SESSIONS.pop(fresh)


def test_offline_archive_is_optional_verified_and_separate(monkeypatch):
    url = "https://downloads.example.org/tools/FigureCheck-Offline-v2.zip"
    key = "FIGURECHECK_OFFLINE_WINDOWS_URL"
    monkeypatch.delenv("FIGURECHECK_OFFLINE_WINDOWS_VERSION", raising=False)
    monkeypatch.setenv(key, url)
    monkeypatch.delenv("FIGURECHECK_OFFLINE_WINDOWS_SHA256", raising=False)
    assert "offline_windows" not in json.loads(_request("/release.json")[2])
    monkeypatch.setenv("FIGURECHECK_OFFLINE_WINDOWS_SHA256", "FE" * 32)
    manifest = json.loads(_request("/release.json")[2])
    assert manifest["offline_windows"] == {"url": url, "sha256": "fe" * 32}
    monkeypatch.setenv(key, url.replace("v2.zip", "v2.1.0-20261213-221759-r5.zip"))
    assert json.loads(_request("/release.json")[2])["offline_windows"]["version"] == "2.1.0"
    monkeypatch.setenv(key, url)
    monkeypatch.setenv("FIGURECHECK_OFFLINE_WINDOWS_VERSION", "1.9.3")
    assert json.loads(_request("/release.json")[2])["offline_windows"]["version"] == "1.9.3"
    html = _request("/")[2].decode()
    assert url in html and "fe" * 32 in html and 'href="/windows"' in html
    for unsafe in (url + "?key=private", url.replace("https:", "http:"), url.replace("//", "//token@")):
        monkeypatch.setenv(key, unsafe)
        assert "offline_windows" not in json.loads(_request("/release.json")[2])
    monkeypatch.setenv(key, url)
    monkeypatch.setenv("FIGURECHECK_OFFLINE", "1")
    assert "offline_windows" not in json.loads(_request("/release.json")[2])


def test_live_editor_source_and_draft_python_match_selected_figure(monkeypatch):
    sheet = pd.DataFrame({"Time": range(4), "A": [1, 3, 5, 8], "B": [2, 4, 6, 10]})
    session = {"df": sheet, "filename": "source.csv", "analysis_history": []}
    monkeypatch.setitem(SESSIONS, "live-code", session)
    params = {"sid": "live-code", "x_col": "Time", "y_col": "B", "fit_model": "Linear", "title": "B vs time"}

    def request(**extra):
        return _request("/code", method="POST", body=urlencode({**params, **extra}).encode())

    status, _, body = request()
    source = json.loads(body)["source"]
    assert status.startswith("200") and "y_col = 'B'" in source and "fit_model = 'Linear'" in source
    assert "data:image" not in source
    draft = source.replace("B vs time", "Revised") + "ax.axhline(np.mean(y))"
    edits = json.loads(request(editor_source=draft)[2])["edits"]
    assert edits == {"title": "Revised", "plot_code": "ax.axhline(np.mean(y))"}
    status, headers, script = request(editor_action="python", **edits)
    assert status.startswith("200") and "text/x-python" in headers["Content-Type"]
    assert b"ax.set_title('Revised'" in script and b"ax.axhline(np.mean(y))" in script
    compile(script, "preview.py", "exec")
    assert not session["analysis_history"] and json.loads(request()[2])["source"] == source
    assert request(sid="missing")[0].startswith("400")


def test_proposed_graph_returns_real_image_without_recording_an_applied_change(monkeypatch):
    from base64 import b64decode

    sheet = pd.DataFrame({"Time": range(7), "Reading": [1, 3, 5, 8, 9, 13, 14]})
    session = {"df": sheet, "filename": "source.csv", "analysis_history": [],
               "settings": {"theme": "Dark"}, "suggested_outlier_rows": ("3",)}
    monkeypatch.setitem(SESSIONS, "draft", session)
    params = {"sid": "draft", "x_col": "Time", "y_col": "Reading", "fit_model": "Linear", "theme": "Light"}
    data = urlencode({**params, "preview_only": "1"}).encode()
    status, _, response = _request("/refresh", method="POST", body=data)
    result = json.loads(response)
    assert status.startswith("200") and b64decode(result["png"]).startswith(b"\x89PNG") and result["copy"]
    assert session["analysis_history"] == [] and session["settings"] == {"theme": "Dark"}
    assert session["suggested_outlier_rows"] == ("3",) and session["df"] is sheet
    _request("/refresh", method="POST", body=urlencode(params).encode())
    assert session["analysis_history"][-1]["name"] == "Linear fit"

def test_sheet_windows_and_portable_project_keep_cross_page_formulas():
    from figurecheck.web import sheet

    sid = "cross-page-formula"
    frame = pd.DataFrame({"X": range(1050), "Y": [2]*1050, "Note": ["=literal"]*1050})
    SESSIONS[sid] = {"df":frame, "filename":"experiment.csv", "table_formulas":{}}
    version = sheet.version(frame, {})
    formula = "=SUM(B1:B1000)"
    body = urlencode({"sid":sid, "x_col":"X", "y_col":"Y", "sheet_start":1000, "sheet_height":50,
                      "sheet_patch":json.dumps({"version": version, "columns":list(frame), "start":1000,
                                                "height":50, "cells":[[1000,1,formula]]})}).encode()
    status, _, payload = _request("/table/autosave", method="POST", body=body)
    assert status == "200 OK"
    result = json.loads(payload)
    assert float(result["results"][0][2]) == 2000
    assert "sheet_patch" not in result["location"]
    status, _, payload = _request("/table/window", method="POST", content_type="application/json",
                                  body=json.dumps({"sid":sid, "start":1000, "version":result["version"]}).encode())
    assert status == "200 OK"
    window = json.loads(payload)
    assert len(window["cells"]) == 50 and window["formulas"] == [[0,1,formula]]
    assert window["cells"][0][2] == "=literal"
    status, _, artifact = _request(f"/project.json?sid={sid}&x_col=X&y_col=Y")
    assert status == "200 OK"
    del SESSIONS[sid]
    status, _, response = _request("/project/restore", method="POST", body=artifact, content_type="application/json")
    assert status == "200 OK"
    session = SESSIONS[_view(json.loads(response)["location"])["sid"][0]]
    assert session["table_formulas"] == {("1000","Y"):formula}
    assert session["df"].shape == frame.shape and session["df"].iat[1000,1] == 2000
    assert session["df"].iat[1000,2] == "=literal"
