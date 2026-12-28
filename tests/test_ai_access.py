"""No real sign-in, customer information or paid model calls are used in these tests."""
import os
import sqlite3
from io import BytesIO
import json
from urllib.parse import parse_qs, urlencode, urlsplit

import pandas as pd
import pytest

from figurecheck.web import ai_access, app, help_chat, offline_ai, projects


real_ask = help_chat._ask


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    monkeypatch.delenv("FIGURECHECK_OFFLINE", raising=False)
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: {"answer": "A test.", "edits": [], "graph": None})
    monkeypatch.setattr(app, "SESSIONS", {})
    for attr in ("_codes", "_sessions"):
        monkeypatch.setattr(ai_access, attr, {})
    monkeypatch.setattr(offline_ai, "_links", {})


def test_live_audio_only(monkeypatch):
    from unittest.mock import MagicMock
    identify(monkeypatch)
    client = MagicMock()
    monkeypatch.setattr(ai_access, "HTTPSConnection", lambda *a, **kw: client)
    response = client.getresponse.return_value
    response.status = 201
    response.read.return_value = b'{"transport":{"sdp":"v=0 answer"},"secret":"private"}'
    payload = {"sdp": "v=0\\r\\nm=audio 9", "consent": True}
    auth = "Bearer signed"
    assert call("/help/live", payload)[0] == 401
    assert call("/help/live", dict(payload, consent=False), auth)[0] == 400
    assert call("/help/live", dict(payload, sdp="v=0 m=audio m=video "), auth)[0] == 400
    client.request.assert_not_called()
    assert call("/help/live", payload, auth) == (200, {"sdp": "v=0 answer"})
    session = json.loads(client.request.call_args.args[2])["session"]
    assert session["model"] == "gpt-live-1.2"
    assert session["delegation"] == {"type": "client"}
    assert call("/help/live", payload, auth)[0] == 429


def test_denied_optional_upgrade_keeps_luna_but_not_at_the_expense_of_limits(monkeypatch):
    identify(monkeypatch)
    attempts = []
    def reserve(advanced):
        attempts.append(advanced)
        return not advanced
    monkeypatch.setattr(help_chat, "_reserve", reserve)
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: {"answer": "Which region?", "clarify": True})
    prompt = {"intent": "research", "question": "Graph annual rainfall"}
    status, result = call("/help/ask", prompt, "Bearer signed")
    assert status == 200 and result["mode"] == "luna" and attempts == [True, False]
    status, result = call("/help/ask", dict(prompt, mode="sol"), "Bearer signed")
    assert status == 429 and result["error"] and attempts == [True, False, True]
    monkeypatch.setattr(help_chat, "_reserve", lambda advanced: False)
    assert call("/help/ask", prompt, "Bearer signed")[0] == 429


def test_busy_worker_waits_before_returning_busy_message(monkeypatch):
    from unittest.mock import Mock
    identify(monkeypatch)
    lock = Mock()
    lock.acquire.side_effect = [False, False, False, True]
    monkeypatch.setattr(help_chat, "_busy", lock)
    status, result = call("/help/ask", {"question":"test"}, "Bearer signed")
    assert status == 429 and "busy" in result["error"]
    lock.acquire.assert_called_with(timeout=5)
    assert call("/help/ask", {"question":"test"}, "Bearer signed")[0] == 200
    lock.release.assert_called_once()


def test_owner_requires_verified_identity_and_can_be_revoked(monkeypatch):
    uid = "23456789-1234-4567-9123-456789abcdef"
    owner = ai_access.digest(uid)
    monkeypatch.setattr(ai_access, "_web_user", lambda auth: owner if auth == "Bearer verified" else "")
    monkeypatch.setattr(ai_access.ai_limits, "reserve", lambda *rules: rules[0][0] == "verify")
    for setting in ("", "invalid", "12345678-1234-4567-9123-456789abcdef", uid):
        monkeypatch.setenv("FIGURECHECK_AI_OWNER_ID", setting)
        status, _ = call("/help/ask", {"question":"test","mode":"sol"}, "Bearer verified")
        assert status == (200 if setting == uid else 429)
    assert call("/help/ask", {"question":"test","owner":uid})[0] == 401
    monkeypatch.delenv("FIGURECHECK_AI_OWNER_ID")
    assert call("/help/ask", {"question":"test"}, "Bearer verified")[0] == 429


def test_astra(monkeypatch):
    identify(monkeypatch)
    assert call("/help/ask", {"mode": "astra", "question": "Explain regression"}, "Bearer signed")[0] == 200
    assert help_chat.MODELS["astra"] == "gpt-6.3-astra"


@pytest.mark.parametrize("mode,model,effort", [
    ("luna", "gpt-6-luna", "medium"), ("terra", "gpt-6.1-terra", "medium"),
    ("sol", "gpt-6.2-sol", "medium"), ("sol_xhigh", "gpt-6.2-sol", "xhigh"),
    ("astra", "gpt-6.3-astra", "high"),
])
@pytest.mark.parametrize("fast", [False, True])
def test_model_presets(monkeypatch, mode, model, effort, fast):
    from unittest.mock import MagicMock
    client = MagicMock()
    identify(monkeypatch)
    monkeypatch.setattr(help_chat, "_ask", real_ask)
    monkeypatch.setattr(help_chat, "HTTPSConnection", lambda *a, **kw: client)
    client.getresponse.return_value.status = 200
    client.getresponse.return_value.read.return_value = json.dumps({
        "status":"completed", "service_tier":"fast" if fast else "default", "output":[{"type":"message",
        "content":[{"type":"output_text","text":"Which measurement?"}]}]})
    status, result = call("/help/ask", {"intent":"research","mode":mode,"question":"Find annual counts",
                                        "fast":fast}, "Bearer signed")
    assert status == 200 and result["clarify"] and result["mode"] == mode
    assert result.get("tier") == ("fast" if fast else None)
    assert help_chat.fast_tiers.get() is None
    body = json.loads(client.request.call_args.args[2])
    assert (body["model"], body["reasoning"]["effort"]) == (model, effort)
    assert body["tools"] == [{"type": "web_search"}] and body["tool_choice"] == "auto"
    assert body.get("service_tier") == ("fast" if fast else None)


def test_fast_attempts_cost_two_units_including_retry_then_standard_costs_one(monkeypatch):
    identify(monkeypatch)
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: {})
    status, _ = call("/help/ask", {"question":"Graph annual energy use","fast":True,
                                    "intent":"research","mode":"sol_xhigh"}, "Bearer signed")
    assert status == 503 and _charges() == 4
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: {"answer":"Done"})
    assert call("/help/ask", {"question":"Explain inertia","mode":"sol"}, "Bearer signed")[0] == 200
    assert _charges() == 5
    # One remaining advanced slot cannot fund Fast. No unit is spent on a rejected upgrade.
    assert call("/help/ask", {"question":"Hello","mode":"sol","fast":True}, "Bearer signed")[0] == 429
    assert _charges() == 5
    assert call("/help/ask", {"question":"Hello","mode":"sol"}, "Bearer signed")[0] == 200
    assert _charges() == 6


def test_only_a_citation_can_turn_a_search_lead_into_a_source(monkeypatch):
    from unittest.mock import MagicMock
    identify(monkeypatch)
    client = MagicMock()
    monkeypatch.setattr(help_chat, "_ask", real_ask)
    monkeypatch.setattr(help_chat, "HTTPSConnection", lambda *a, **kw: client)
    response = client.getresponse.return_value
    response.status = 200
    lead = "https://example.org/undated-news"
    search = {"type": "web_search_call", "status": "completed",
              "action": {"sources": [{"url": lead}, {"url": "javascript:bad"}]}}
    answer = {"type": "message", "content": [{"type": "output_text", "text": "Records (link)",
              "annotations": [{"type": "url_citation", "start_index": 8, "end_index": 14,
                               "url": "https://example.org/registry", "title": "Records"}]}]}
    response.read.side_effect = [json.dumps({"status": "completed", "output": items})
                                 for items in ([search], [search, answer])]
    status, result = call("/help/ask", {"intent":"research", "question":"Find the original transit records"},
                          "Bearer signed")
    first, second = [json.loads(c.args[2]) for c in client.request.call_args_list]
    assert first["include"] == ["web_search_call.action.sources"]
    assert lead in str(second["input"]) and "javascript:" not in str(second["input"])
    assert status == 200 and result["sources"] == [{"url": "https://example.org/registry", "title": "Records"}]
    assert lead not in str(result) and "graph" not in result


def test_table_and_search_are_separate_calls_with_explicit_consent(monkeypatch):
    identify(monkeypatch)
    sid,_ = app._create_web_session(pd.DataFrame({"private":[1,2,3],"B":[2,4,6]}),"demo.csv",{})
    calls = []
    def ask(question, history, lesson, mode, summary, image, **kwargs):
        calls.append((mode, history, summary, kwargs))
        return {"answer":"Evidence [1]", "sources":[{"url":"https://example.org","title":"Reference"}]}
    monkeypatch.setattr(help_chat, "_ask", ask)
    body = {"intent":"research_table","question":"Compare these to published observations",
            "table":sid,"workspace":sid,"state":"x_col=private&y_col=B","history":[
                {"question":"Secret","answer":"Private","web":False}]}
    assert call("/help/ask", body, "Bearer signed")[0] == 403 and not calls
    status, result = call("/help/ask", {**body,"consent":True}, "Bearer signed")
    assert status == 200 and "Your table" in result["answer"]
    assert calls[0] == ("sol", [], "", {"research":True})
    assert "private" in calls[1][2] and calls[1][3]["stage"] == "compare" and not calls[1][3].get("research")
    assert len(calls) == 2


def test_researched_series_after_clarification_joins_existing_chart(monkeypatch):
    identify(monkeypatch)
    original = pd.DataFrame({"Year": [2020, 2021, 2022], "Private": [342, 132, 715]})
    sid, _ = app._create_web_session(original.copy(), "demo.csv", {})
    state = {"x_col": "Year", "y_col": "Private", "graph_type": "Column"}
    calls = []

    def ask(question, history, lesson, mode, summary, image, **kwargs):
        calls.append((question, history, summary, kwargs))
        return {"answer": "Records [1]\n\n| Year | Flights [1] |\n|---|---:|\n"
                          "| 2022 | 12 (preliminary) |\n| 2021 | 15 |\n| 2020 | 9 |",
                "sources": [{"title": "Records", "url": "https://example.org/records"}]}

    monkeypatch.setattr(help_chat, "_ask", ask)
    body = {"intent": "research_table", "workspace": sid, "table": sid, "state": urlencode(state),
            "consent": True, "question": "all flights", "history": [
                {"question": "Graph annual launches from 2020 to 2022", "answer": "Opened editable graph: A", "web": True},
                {"question": "Secret", "answer": "Private", "web": False},
                {"question": "On the same graph, plot the number of flights", "answer": "Domestic?", "web": True},
                {"question": "Flights operated", "answer": "All or only local?", "web": True}]}
    status, reply = call("/help/ask", body, "Bearer signed")
    assert status == 200 and "graph" not in reply and "preliminary" in reply["answer"]
    assert len(calls) == 1 and calls[0][2] == "" and calls[0][3]["research"] is True
    assert "Private" not in str(calls) and "715" not in str(calls)
    report = reply["agent"]
    assert report["plotted"] == ["Private", "Flights"]
    column = report["column"]
    change = {"sid": sid, "append_calculation": json.dumps(column["request"]), "source_stamp": column["stamp"]}
    preview = json.loads(app._refresh_figure(urlencode({**change, **state, **report["edits"]}, doseq=True).encode()))
    assert preview["plotted"] == report["plotted"]
    session = app.SESSIONS[sid]
    pd.testing.assert_frame_equal(original, session["df"])
    query = parse_qs(urlencode(change))
    committed = json.loads(app._save_sheet(query))
    assert session["df"]["Flights"].tolist() == [9, 15, 12]
    app._save_sheet({"sid": [sid], "undo_calculation": [committed["undo"]]})
    pd.testing.assert_frame_equal(original, session["df"])
    session["df"].loc[0, "Private"] = 100
    with pytest.raises(ValueError, match="table changed"):
        app._save_sheet(query)


def _charges():
    # One global and one account entry are reserved together for each call.
    with sqlite3.connect(os.environ["FIGURECHECK_AI_LIMIT_DB"]) as db:
        return db.execute("SELECT count(*) FROM attempts WHERE bucket=?",
                          (ai_access.digest("requests:global"),)).fetchone()[0]


def call(path, payload, auth="", site="same-origin"):
    body = json.dumps(payload).encode()
    status, raw = ai_access.endpoint(path, BytesIO(body), str(len(body)), "application/json", site, auth,
                                     sessions=app.SESSIONS, read_table=app._read_table_bytes,
                                     create_session=app._create_web_session)
    return int(status), json.loads(raw)


def identify(monkeypatch):
    monkeypatch.setattr(ai_access, "_web_user", lambda value: "person" if value == "Bearer signed" else "")


@pytest.mark.parametrize(("key", "value"), [("RENDER_GIT_BRANCH", "dev"), ("RENDER_SERVICE_NAME", "figurecheck-dev")])
def test_staging_requires_isolated_sign_in_and_usage_store(monkeypatch, key, value):
    from figurecheck.web import ai_limits, persistence_ui
    from figurecheck.web.deployment import PRODUCTION_PROJECT

    monkeypatch.setenv(key, value)
    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", f"https://{PRODUCTION_PROJECT}.supabase.co")
    monkeypatch.setenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_PASSWORD", "synthetic")
    monkeypatch.delenv("FIGURECHECK_AI_LIMIT_DATABASE_URL", raising=False)
    attempts = []

    def reserve(url, rules, units=1):
        attempts.append((url, rules, units))
        return True

    monkeypatch.setattr(ai_limits, "_shared", reserve)
    assert not persistence_ui.supabase_browser_config()["url"]
    assert not help_chat.enabled()
    assert not ai_limits.check_shared_store()
    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", "https://test.supabase.co")
    assert not help_chat.enabled()
    assert not ai_limits.reserve(("api", "user", 1, 1))
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_DATABASE_URL", f"postgresql://db.{PRODUCTION_PROJECT}.supabase.co/db")
    assert not help_chat.enabled()
    assert not ai_limits.check_shared_store()
    assert not attempts
    test_url = "postgresql://limiter@db.test.supabase.co/db"
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_DATABASE_URL", test_url)
    uid = "12345678-1234-1234-1234-123456789012"
    monkeypatch.setenv("FIGURECHECK_AI_OWNER_ID", uid)
    assert not ai_access._owner(ai_access.digest(uid))
    assert help_chat.enabled()
    assert 'id="dev-sign-in-email"' in persistence_ui.save_manager_html()
    assert 'id="google-sign-in-button"' not in persistence_ui.save_manager_html()
    identify(monkeypatch)
    prompt = {"question": "What is a plot?"}
    assert call("/help/ask", prompt)[0] == 401
    assert call("/help/ask", prompt, "Bearer signed")[0] == 200
    assert all(url == test_url for url, _, _ in attempts)
    assert any(("requests", "person", 12, 96) in rules for _, rules, _ in attempts)
    monkeypatch.setenv("FIGURECHECK_OFFLINE", "1")
    assert not help_chat.enabled()
    assert 'id="dev-sign-in-email"' not in persistence_ui.save_manager_html()


def test_unverified_anonymous_and_malformed_identities_are_denied(monkeypatch):
    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    user = {"role": "authenticated", "id": "a"*32, "email_confirmed_at": "date"}
    auth = "Bearer test.body.signature"

    class AuthService:
        status = 200

        def __init__(self, host, timeout):
            assert host == "test.supabase.co" and timeout <= 10

        def request(self, method, path, headers):
            assert (method, path) == ("GET", "/auth/v1/user")
            assert headers == {"Authorization": auth, "apikey": "sb_publishable_test", "Accept": "application/json"}

        def getresponse(self):
            return self

        def read(self, _):
            return json.dumps(user).encode()

        def close(self):
            pass

    monkeypatch.setattr(ai_access, "HTTPSConnection", AuthService)
    assert call("/help/ask", {"question": "test"}, auth)[0] == 200
    assert call("/help/ask", {"question": "test"}, "Bearer made-up")[0] == 401
    assert call("/help/ask", {"question": "test"}, auth, "cross-site")[0] == 403
    for changes in ({"is_anonymous": True}, {"is_anonymous": False, "email_confirmed_at": None},
                    {"role": "anon", "user_metadata": {"role": "authenticated"}}):
        user.update(changes)
        assert call("/help/ask", {"question": "test"}, auth)[0] == 401
    assert _charges() == 1


def test_connection_is_short_single_use_and_same_account_limit(monkeypatch):
    identify(monkeypatch)
    assert call("/help/pair", {"approve": True})[0] == 401
    assert call("/help/pair", {}, "Bearer signed")[0] == 400
    now = [10000]
    monkeypatch.setattr(ai_access, "monotonic", lambda: now[0])
    def pair():
        return {"code":call("/help/pair", {"approve": True}, "Bearer signed")[1]["code"]}
    old = pair()
    now[0] += 190
    assert call("/help/connect", old)[0] == 401
    code = pair()
    access = "Desktop " + call("/help/connect", code)[1]["access"]
    assert call("/help/connect", code)[0] == 401
    assert call("/help/ask", {"question": "ask"}, access)[0] == 401
    assert call("/help/desktop", {"question": "ask", "workspace": "other"}, access)[0] == 400
    assert call("/help/desktop", {"question": "ask", "measurements": "{}"}, access)[0] == 403
    for _ in range(6):
        assert call("/help/ask", {"question":"test"}, "Bearer signed")[0] == 200
        assert call("/help/desktop", {"question":"test"}, access)[0] == 200
    assert call("/help/ask", {"question":"test"}, "Bearer signed")[0] == 429
    assert call("/help/desktop", {"question":"test"}, access)[0] == 429
    assert _charges() == 12
    now[0] += 1801
    assert call("/help/desktop", {"question":"test"}, access)[0] == 401


def test_desktop_roundtrip_uses_local_data_only_with_consent(monkeypatch):
    identify(monkeypatch)
    requests = []

    def network(path, data, access=""):
        requests.append((path, data))
        return call(path, data, "Desktop "+access if access else "", "")

    monkeypatch.setattr(offline_ai, "_call", network)
    code = call("/help/pair", {"approve": True}, "Bearer signed")[1]["code"]
    linked = offline_ai._request({"action":"connect", "code":code})[1]
    assert set(linked) == {"seconds","connection"}
    client = {"connection": linked["connection"], "online": True, "question":"Examine the data"}
    sid, _ = app._create_web_session(pd.DataFrame({"x": [0,1,2,3], "y":[3,4,8,9]}), "private.csv", {})
    app.SESSIONS[sid]["reference"] = b"private"
    app.SESSIONS[sid]["removed_outliers"] = pd.DataFrame({"x":[1000], "y":[1337]})
    ask = {**client, "table":sid, "workspace":sid, "state":"x_col=x&y_col=y", "intent":"agent", "preset":"inspect"}
    assert offline_ai._request(ask.copy())[0] == 403
    status, info = offline_ai._request({"action":"status","connection":linked["connection"]})
    assert status == 200 and 0 < info["seconds"] <= 1800 and len(requests) == 1
    status, result = offline_ai._request({**ask, "consent":True})
    assert status == 200 and result["agent"]["steps"]
    body = json.dumps(requests[-1][1])
    assert all(value not in body for value in ("private", "reference", "1337", sid, "project_id", "removed_outliers"))
    status, _ = offline_ai._request({**client, "workspace":sid})
    assert status == 200 and "measurements" not in requests[-1][1]
    status, result = offline_ai._request({**client, "intent":"plot", "question":"Plot y=x^2 from 0 to 10"})
    assert status == 200
    target = parse_qs(urlsplit(result["graph"]["url"]).query)["sid"][0]
    assert target != sid and len(app.SESSIONS[target]["df"]) == 401
    assert offline_ai._request({**client, "action":"disconnect"})[0] == 200
    assert offline_ai._request(client.copy())[0] == 401
    assert "access" not in result and len(app.SESSIONS) == 2


def test_online_unavailable_preserves_offline_graph_and_project(monkeypatch):
    def disconnected(*args):
        raise OSError("private transport detail")
    monkeypatch.setattr(offline_ai, "_call", disconnected)
    request = json.dumps({"action":"connect", "code":"a"*20}).encode()
    status, raw = offline_ai.respond({"CONTENT_TYPE":"application/json", "CONTENT_LENGTH":str(len(request)),
                                      "wsgi.input":BytesIO(request)})
    assert status == 503 and b"private transport detail" not in raw
    assert not offline_ai._links
    monkeypatch.setenv("FIGURECHECK_OFFLINE","1")
    assert not help_chat.enabled()
    df = pd.DataFrame({"X":[1,2,3], "Y":[1,4,9]})
    assert projects._read_frame(projects._frame_json(df),2).equals(df)
    html = app._render_app_page("offline", df, {}, "example").decode()
    assert "data-offline" in html and "googletagmanager" not in html


def test_explicit_browser_consent_and_research_isolation(monkeypatch):
    identify(monkeypatch)
    sid,_ = app._create_web_session(pd.DataFrame({"x":[1,2,3],"private":[10,20,30]}),"report.csv",{})
    calls = []
    def ask(question, history, lesson, mode, summary, image, **kwargs):
        calls.append((summary,image,history))
        return {"answer":"Test","sources":[{"title":"A source","url":"https://example.org/test"}]}
    monkeypatch.setattr(help_chat, "_ask", ask)
    body = {"question":"What do these points mean?","table":sid,"workspace":sid,"state":"x_col=x&y_col=private"}
    for consent in (None, False, "true", 1):
        assert call("/help/ask",{**body,"consent":consent},"Bearer signed")[0] == 403
    assert not calls
    assert call("/help/ask",{**body,"consent":True},"Bearer signed")[0] == 200
    assert "private" in calls[0][0]
    assert call("/help/ask",{**body,"intent":"research","consent":True},"Bearer signed")[0] == 200
    assert calls[1] == ("","",[])
    unshared = {"question": "Explain the legend", "workspace": sid,
                "settings": json.dumps({"title": "Private project"})}
    assert call("/help/ask", unshared, "Bearer signed")[0] == 200
    assert "Private project" not in calls[-1][0] and "private" not in calls[-1][0]


def test_revoke_remains_available_at_usage_limit(monkeypatch):
    identify(monkeypatch)
    code = call("/help/pair",{"approve":True},"Bearer signed")[1]
    session = call("/help/connect",{"code":code["code"]})[1]
    access = "Desktop " + session["access"]
    assert call("/help/desktop",{"question":"check"} ,access)[0] == 200
    for _ in range(16):
        call("/help/ask",{"question":"test"},"Bearer signed")
    assert call("/help/ask",{"question":"test"},"Bearer signed")[0] == 429
    assert call("/help/disconnect",{},"Bearer signed")[0] == 200
    assert call("/help/desktop",{"question":"check"},access)[0] == 401


def test_desktop_imports_live_trial_formulas_and_cited_graphs_into_local_projects(monkeypatch):
    from base64 import b64encode

    identify(monkeypatch)
    monkeypatch.setattr(offline_ai, "_call", lambda path, data, access="":
                        call(path, data, "Desktop " + access if access else "", ""))
    code = call("/help/pair", {"approve": True}, "Bearer signed")[1]["code"]
    link = offline_ai._request({"action": "connect", "code": code})[1]
    client = {"connection": link["connection"], "online": True}

    def planner(*args, **kwargs):
        assert kwargs == {"stage": "table"} and "Time,Run A,Run B" in args[4]
        return {"action": "plot", "mode": "mean", "x": "Time", "y_label": "Distance",
                "y": [{"column": c, "error": ""} for c in ("Run A", "Run B")]}

    monkeypatch.setattr(help_chat, "_ask", planner)
    table = b64encode(b"Time,Run A,Run B\n1,3,5\n2,5,7\n3,7,9").decode()
    status, reply = offline_ai._request({**client, "intent": "plot", "question": "Plot mean distance",
                                         "file": {"kind": "csv", "base64": table}})
    assert status == 200 and "new_project" not in reply
    local = app.SESSIONS[parse_qs(urlsplit(reply["graph"]["url"]).query)["sid"][0]]
    assert local["df"]["Mean Distance"].tolist() == [4, 6, 8]
    assert local["table_formulas"]["1", "Mean Distance"] == "=AVERAGE(B2,C2)"
    searches = []

    def unavailable(question, history, lesson, mode, summary, image, *, research, stage=''):
        assert research and not summary and not image
        searches.append(question)
        return {}

    monkeypatch.setattr(help_chat, "_ask", unavailable)
    status, reply = offline_ai._request({**client, "intent": "research",
                                         "question": "Graph JMA tsunami warning issuances over the years"})
    assert status == 503 and "new_project" not in reply and "graph" not in reply
    assert searches and set(searches) == {"Graph JMA tsunami warning issuances over the years"}
    assert len(app.SESSIONS) == 1
