"""Update checks are opt-in, read-only, and separate from connected assistance."""
import json

import pytest

from figurecheck.web import offline


@pytest.mark.parametrize("package,expected", [
    ({"version": "2.3.1", "url": "https://example.invalid/never-opened.zip"}, "2.3.1"),
    ({}, None),
    ({"version": "2.3.1/other"}, "error"),
])
def test_windows_reads_only_public_version(monkeypatch, package, expected):
    calls = []

    class Response:
        status = 200

        def getheader(self, key, _default):
            assert key == "Content-Type"
            return "application/json; charset=utf-8"

        def read(self, maximum):
            assert maximum <= 16384
            return json.dumps({"version": "20.0.1", "offline_windows": package}).encode()

    class Connection:
        def __init__(self, host, timeout):
            assert host == "figurecheck.app" and timeout <= 10

        def request(self, method, path, *, headers):
            calls.append((method, path, headers))

        def getresponse(self):
            return Response()

        def close(self):
            calls.append("closed")

    monkeypatch.setattr(offline, "HTTPSConnection", Connection)
    if expected == "error":
        with pytest.raises(ValueError):
            offline.latest_offline_version()
    else:
        assert offline.latest_offline_version() == expected
    assert calls == [("GET", "/release.json", {"Accept": "application/json"}), "closed"]


def test_update_needs_local_approval_and_no_data(monkeypatch):
    calls = []
    responses = []

    def check():
        calls.append("check")
        raise OSError

    monkeypatch.setattr(offline, "latest_offline_version", check)
    service = offline.local_only(None, 48751, None)
    args = {"HTTP_HOST": "127.0.0.1:48751", "REMOTE_ADDR": "127.0.0.1",
            "REQUEST_METHOD": "POST", "PATH_INFO": "/offline/update", "HTTP_X_FIGURECHECK": "check-version"}
    for override in ({"REQUEST_METHOD": "GET"}, {"CONTENT_LENGTH": "5"}, {"HTTP_X_FIGURECHECK": ""},
                     {"HTTP_ORIGIN": "https://example.org"}, {"HTTP_SEC_FETCH_SITE": "cross-site"}):
        service({**args, **override}, lambda s, _: responses.append(s))
        assert responses[-1].startswith("403")
    assert not calls
    service(args, lambda s, _: responses.append(s))
    assert responses[-1].startswith("503") and len(calls) == 1
    monkeypatch.setattr(offline, "latest_offline_version", lambda: "2.0.2")
    result = service(args, lambda s, _: responses.append(s))
    assert responses[-1].startswith("200") and json.loads(result[0]) == {"version": "2.0.2"}
