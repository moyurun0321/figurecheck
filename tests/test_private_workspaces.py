"""The synthetic workbooks in these tests never leave the in-process WSGI server."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import json
import os
import re
import sqlite3
import subprocess
import sys
from urllib.parse import urlencode, urlsplit

import pytest

from figurecheck.web import ai_access, ai_limits, help_chat
from figurecheck.web import private_workspaces as private
from figurecheck.web.wsgi import application


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(private.workspaces, "_items", {})
    monkeypatch.setattr(private.workspaces, "_next_sweep", 0)
    monkeypatch.delenv("FIGURECHECK_OFFLINE", raising=False)


class Browser:
    def __init__(self):
        self.cookie = ""

    def request(self, path, data=None, content="application/x-www-form-urlencoded", **headers):
        result = {}

        def receive(status, pairs):
            result.update(pairs)
            result["status"] = int(status[:3])
            if "Set-Cookie" in result:
                self.cookie = result["Set-Cookie"].split(";", 1)[0]

        target = urlsplit(path)
        body = data if isinstance(data, bytes) else urlencode(data or {}).encode()
        environ = {
            "REQUEST_METHOD": "POST" if data is not None else "GET",
            "HTTP_HOST": "figurecheck.app", "HTTP_COOKIE": self.cookie, "wsgi.url_scheme": "https",
            "PATH_INFO": target.path, "QUERY_STRING": target.query,
            "CONTENT_TYPE": content, "CONTENT_LENGTH": str(len(body)), "wsgi.input": BytesIO(body),
            **headers,
        }
        result["body"] = b"".join(application(environ, receive))
        return result

    def create(self):
        payload = (b'--test\r\nContent-Disposition: form-data; name="datafile"; filename="lab.csv"\r\n'
                   b'Content-Type: text/csv\r\n\r\nSeconds,PrivateReadings\n0,123.45\n1,130\n2,155\r\n--test--\r\n')
        response = self.request("/upload", payload, "multipart/form-data; boundary=test",
                                HTTP_ORIGIN="https://figurecheck.app", HTTP_SEC_FETCH_SITE="same-origin")
        assert response["status"] == 303
        link = response["Location"]
        assert re.fullmatch(r"/app\?view=[\w-]{20}", link)
        html = self.request(link)["body"]
        assert b"PrivateReadings" in html
        return link


def test_public_usage_counts_existing_sessions_only(monkeypatch):
    store = private.workspaces
    monkeypatch.setattr(store, "opened", 0)
    monkeypatch.setattr(store, "exports", 0)
    a, b = Browser(), Browser()
    link = a.create()
    a.create()
    assert store.activity()[:3] == (1, 1, 2)
    b.create()
    assert a.request("/download?" + urlsplit(link).query)["status"] == 200
    page = Browser().request("/stats")
    assert page["status"] == 200 and b"PrivateReadings" not in page["body"]
    assert b"Last 15 minutes</dt><dd>2</dd>" in page["body"]
    assert store.activity()[:4] == (2, 2, 3, 1)
    now = private.monotonic()
    monkeypatch.setattr(private, "monotonic", lambda: now + 901)
    assert store.activity()[:2] == (0, 2)


def test_guest_ownership_across_read_write_and_ai_routes(monkeypatch):
    alice, bob = Browser(), Browser()
    location = alice.create()
    assert alice.cookie.startswith("__Host-fc-browser=")
    sid = next(iter(private.workspaces))
    assert sid not in location
    assert b"PrivateReadings" not in bob.request(location)["body"]
    assert bob.cookie and bob.cookie != alice.cookie
    assert bob.request("/app?sid=" + sid)["body"].find(b"PrivateReadings") < 0
    before = alice.request("/project.json?" + urlsplit(location).query)
    assert before["status"] == 200 and b"PrivateReadings" in before["body"]
    for query in [urlsplit(location).query, "sid=" + sid]:
        for endpoint in ("plot", "project.json", "analysis.csv", "stats.csv", "reference-image", "code", "download"):
            result = bob.request("/" + endpoint + "?" + query)
            assert result["status"] in (400, 404), endpoint
            assert b"PrivateReadings" not in result["body"]
        for endpoint in ("project/snapshot", "inspect", "table/autosave"):
            assert bob.request("/" + endpoint, query.encode())["status"] == 400
        analysis = json.dumps(dict(action="preview", query=query)).encode()
        assert bob.request("/analysis", analysis, "application/json")["status"] == 400
    assert "error" in json.loads(bob.request("/refresh", {"sid": sid})["body"])
    assert bob.request("/remove", dict(sid=sid, selected_outlier_rows=0))["status"] == 400
    monkeypatch.setenv("OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(ai_access, "_web_user", lambda _: "other-account")
    monkeypatch.setattr(help_chat, "_ask", lambda *a, **kw: pytest.fail("No access to a foreign table"))
    data = json.dumps(dict(workspace=sid, table=sid, consent=True, question="Summarize this")).encode()
    assert bob.request("/help/ask", data, "application/json")["status"] == 400
    after = alice.request("/project.json?" + urlsplit(location).query)
    assert json.loads(before["body"])["table_json"] == json.loads(after["body"])["table_json"]
    assert b"PrivateReadings" in alice.request(location)["body"]


def test_no_store_csrf_nonce_and_no_credentials_in_shared_cache(monkeypatch):
    client = Browser()
    assert "Set-Cookie" not in client.request("/about")
    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    editor = client.request("/app")
    cookie = editor["Set-Cookie"]
    assert all(flag in cookie for flag in ("__Host-", "Secure", "HttpOnly", "SameSite=Lax", "Path=/"))
    assert "Domain" not in cookie and editor["Cache-Control"] == "no-store"
    assert editor["Strict-Transport-Security"] == "max-age=31536000"
    assert editor["Referrer-Policy"] == "strict-origin"
    policy = editor["Content-Security-Policy"]
    script = policy.split("script-src ", 1)[1].split(";")[0]
    nonce = re.search(r"'nonce-(.*?)'", script)[1]
    assert f'nonce="{nonce}"'.encode() in editor["body"]
    assert not any(term in script for term in ("unsafe-", "https:", "*"))
    assert "https://test.supabase.co" in policy and "google" not in policy
    assert b"googletagmanager.com/gtag/js" not in editor["body"]
    assert nonce not in client.request("/app")["Content-Security-Policy"]
    for headers in (dict(HTTP_SEC_FETCH_SITE="cross-site"), dict(HTTP_ORIGIN="https://other.invalid"),
                    dict(HTTP_ORIGIN="null"), dict(HTTP_ORIGIN="http://figurecheck.app")):
        assert client.request("/tutorial/start", dict(slug="average-trials"), **headers)["status"] == 403
    assert not private.workspaces
    assert client.request("/app", HTTP_COOKIE="__Host-fc-browser=invalid")["Set-Cookie"] != cookie


def test_expiry_is_absolute_and_idle_and_recovery_is_independent(monkeypatch):
    clock = [10.]
    monkeypatch.setattr(private, "monotonic", lambda: clock[0])
    owner, other = Browser(), Browser()
    link = owner.create()
    saved = owner.request("/project.json?" + urlsplit(link).query)["body"]
    clock[0] += private.IDLE - 1
    assert b"PrivateReadings" not in other.request(link)["body"]
    clock[0] += 1
    assert b"PrivateReadings" not in owner.request(link)["body"]
    assert not private.workspaces
    response = owner.request("/project/restore", saved, "application/json")
    restored = json.loads(response["body"])["location"]
    assert restored != link and "sid=" not in restored
    assert b"PrivateReadings" in owner.request(restored)["body"]
    for _ in range(private.LIFETIME // 3600 - 1):
        clock[0] += 3600
        assert owner.request("/project.json?" + urlsplit(restored).query)["status"] == 200
    clock[0] += 3600
    owner.request("/healthz")
    assert not private.workspaces


def test_rolling_five_hour_reset(monkeypatch):
    now = 100000
    monkeypatch.setattr(ai_limits, "time", lambda: now)
    rule = ("advanced", "test", 1, 2)
    assert ai_limits.reserve(rule)
    assert not ai_limits.reserve(rule)
    assert "1 minute" in ai_limits.limit_message()
    now += 60
    assert ai_limits.reserve(rule)
    assert not ai_limits.reserve(rule)
    assert "4 hours 59 minutes" in ai_limits.limit_message()
    now += 17939
    assert not ai_limits.reserve(rule)
    now += 1
    assert ai_limits.reserve(rule)


def test_fast_needs_two_free_units_in_every_window(monkeypatch):
    now = 100000
    monkeypatch.setattr(ai_limits, "time", lambda: now)
    user, service = ("model", "account", 3, 4), ("model", "service", 5, 5)
    assert ai_limits.reserve(user, service, units=2)
    assert not ai_limits.reserve(user, service, units=2)
    assert "1 minute" in ai_limits.limit_message()
    assert ai_limits.reserve(user, service)
    now += 60
    assert not ai_limits.reserve(user, service, units=2)
    assert "4 hours 59 minutes" in ai_limits.limit_message()
    assert ai_limits.reserve(user, service)
    assert ai_limits.reserve(service)
    assert not ai_limits.reserve(user, units=0)
    now += 18000
    with ThreadPoolExecutor(6) as pool:
        assert sum(pool.map(lambda _: ai_limits.reserve(service, units=2), range(6))) == 2
    assert ai_limits.reserve(service)


def test_parallel_rate_reservations_survive_process_restart(monkeypatch):
    rule = ("call", "synthetic account", 6, 8)
    with ThreadPoolExecutor(12) as pool:
        assert sum(pool.map(lambda _: ai_limits.reserve(rule), range(24))) == 6
    check = ("from figurecheck.web.ai_limits import reserve; "
             "assert not reserve(('call','synthetic account',6,8))")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)}
    subprocess.run([sys.executable, "-c", check], env=env, check=True, timeout=20)
    now = ai_limits.time()
    monkeypatch.setattr(ai_limits, "time", lambda: now + 61)
    assert [ai_limits.reserve(rule) for _ in range(3)] == [True, True, False]
    monkeypatch.setattr(ai_limits, "time", lambda: now + 86462)
    assert ai_limits.reserve(rule)
    with sqlite3.connect(os.environ["FIGURECHECK_AI_LIMIT_DB"]) as db:
        records = db.execute("SELECT bucket FROM attempts").fetchall()
    assert len(records) == 1 and "synthetic" not in records[0][0]


def test_global_and_account_charges_are_atomic_and_fail_closed(monkeypatch, tmp_path):
    user = ("paid", "client", 1, 1)
    global_cap = ("paid", "service", 2, 2)
    assert ai_limits.reserve(global_cap, user)
    assert not ai_limits.reserve(global_cap, user)
    assert ai_limits.reserve(global_cap, ("paid", "other", 1, 1))
    assert not ai_limits.reserve(global_cap)
    monkeypatch.setenv("FIGURECHECK_REQUIRE_SHARED_AI_LIMITS", "1")
    assert not ai_limits.reserve(("new", "request", 2, 2))
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_DATABASE_URL", "configured")
    monkeypatch.setattr(ai_limits, "_shared", lambda *_: (_ for _ in ()).throw(OSError()))
    assert not ai_limits.reserve(("new", "request", 2, 2))
    monkeypatch.delenv("FIGURECHECK_REQUIRE_SHARED_AI_LIMITS")
    monkeypatch.delenv("FIGURECHECK_AI_LIMIT_DATABASE_URL")
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_DB", str(tmp_path))
    assert not ai_limits.reserve(("new", "request", 2, 2))

def test_import_budgets_reject_oversized_sheets_before_reading_cells(monkeypatch):
    from zipfile import ZipFile
    from figurecheck.web import resource_limits as limits

    monkeypatch.setattr(limits, "MAX_CELLS", 8)
    with pytest.raises(ValueError, match="large"):
        limits.check_delimited(b"A,B,C\n1,2,3\n4,5,6\n", ",")
    tiny = BytesIO()
    with ZipFile(tiny, "w") as archive:
        for i in range(2):
            archive.writestr(f"xl/worksheets/sheet{i}.xml",
                             '<worksheet><row r="2"><c r="C2"/></row></worksheet>')
    with pytest.raises(ValueError, match="sheets"):
        limits.check_workbook(tiny.getvalue())
    with pytest.raises(ValueError, match="PNG"):
        limits.reference_png(b"not a PNG")

def test_resource_pressure_refuses_new_sessions_and_preserves_open_projects(monkeypatch):
    owner = Browser()
    location = owner.create()
    snapshot = owner.request("/project.json?" + urlsplit(location).query)["body"]
    monkeypatch.setattr(private, "MAX_RESIDENT_BYTES", 1)
    failed = Browser().request("/project/restore", snapshot, "application/json")
    assert failed["status"] == 400 and "busy" in json.loads(failed["body"])["error"]
    assert len(private.workspaces) == 1
    assert b"PrivateReadings" in owner.request(location)["body"]
    assert b"PrivateReadings" not in Browser().request(location)["body"]

def test_boot_probe_does_not_accept_failed_second_read_or_log_database_secrets(monkeypatch, caplog):
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_DATABASE_URL", "synthetic-url")
    attempts = []

    def claim(url, rules):
        attempts.append(rules)
        if len(attempts) == 1:
            return True
        detail = ai_limits._failure_category(Exception("password authentication failed; synthetic-secret"))
        raise ai_limits._StoreFailure(detail)

    monkeypatch.setattr(ai_limits, "_shared", claim)
    assert not ai_limits.check_shared_store()
    assert len(attempts) == 2 and attempts[0] == attempts[1]
    assert "authentication" in caplog.text
    assert "synthetic" not in caplog.text

def test_hosted_limiter_trusts_only_the_public_pooler_root(monkeypatch):
    import hashlib
    from pathlib import Path
    import ssl
    from types import SimpleNamespace

    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", "https://hlmtvesvjaxnjeqartos.supabase.co")
    monkeypatch.setenv("FIGURECHECK_AI_LIMIT_PASSWORD", "synthetic")
    monkeypatch.delenv("FIGURECHECK_AI_LIMIT_CA", raising=False)

    def connect(url, **options):
        assert not url and options["sslmode"] == "verify-full"
        assert options["prepare_threshold"] is None and options["port"] == 6543
        root = Path(options["sslrootcert"])
        pem = root.read_text(encoding="ascii")
        assert "PRIVATE KEY" not in pem
        assert hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest() == (
            "807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa"
        )
        raise ConnectionError("synthetic failure")

    monkeypatch.setitem(sys.modules, "psycopg", SimpleNamespace(connect=connect, Error=ConnectionError))
    assert not ai_limits.check_shared_store()
