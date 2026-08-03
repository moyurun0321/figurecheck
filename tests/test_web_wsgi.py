from __future__ import annotations

from io import BytesIO
import json

from figurecheck.web.wsgi import application


def _request(path: str, *, method: str = "GET", body: bytes = b""):
    captured: dict[str, object] = {}

    def start_response(status, headers):
        captured["status"] = status
        captured["headers"] = dict(headers)

    path_info, _, query = path.partition("?")
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path_info,
        "QUERY_STRING": query,
        "CONTENT_LENGTH": str(len(body)),
        "CONTENT_TYPE": "application/x-www-form-urlencoded",
        "wsgi.input": BytesIO(body),
    }
    payload = b"".join(application(environ, start_response))
    return str(captured["status"]), captured["headers"], payload


def test_production_health_check_reports_release_metadata():
    status, headers, payload = _request("/healthz")

    assert status == "200 OK"
    assert headers["Content-Type"] == "application/json; charset=utf-8"
    assert json.loads(payload) == {
        "status": "ok",
        "version": "0.15.6",
        "build": "20260803-223710",
    }


def test_production_root_has_windows_download_and_security_headers():
    status, headers, payload = _request("/")
    html = payload.decode("utf-8")

    assert status == "200 OK"
    assert 'href="/windows"' in html
    assert "Download for Windows (.exe)" in html
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in headers["Content-Security-Policy"]


def test_windows_download_redirects_to_configured_release(monkeypatch):
    download_url = "https://downloads.example.com/FigureCheck-v0.15.6-windows.zip"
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
