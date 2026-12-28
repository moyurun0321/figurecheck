"""Optional, explicit Windows AI connection. No account, project or OpenAI credentials are saved."""
from __future__ import annotations

import json
import re
from http.client import HTTPException, HTTPSConnection
from secrets import token_urlsafe
from threading import Lock
from time import monotonic
from urllib.parse import parse_qs

from figurecheck.web import projects, workflow

_lock = Lock()
_links: dict[str, tuple[float, str]] = {}


def _call(path, data, access=""):
    # No redirects, user-supplied hosts, local cookies, or arbitrary forwarded headers.
    raw = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
    if len(raw) > 3_200_000:
        return 413, {"error": "This table or attachment is too large. Nothing was sent."}
    headers = {"Content-Type": "application/json"}
    if access:
        headers["Authorization"] = "Desktop " + access
    client = HTTPSConnection("figurecheck.app", timeout=140 if access else 15)
    try:
        client.request("POST", path, raw, headers)
        response = client.getresponse()
        if response.getheader("Content-Type", "").split(";")[0] != "application/json":
            raise ValueError
        payload = json.loads(response.read(4_000_000))
        if not isinstance(payload, dict):
            raise ValueError
        return response.status, payload
    finally:
        client.close()


def _request(data):
    from figurecheck.web.app import SESSIONS, _restore_web_session

    action = data.pop("action", "ask")
    if action == "connect":
        code = data.get("code")
        if not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9_-]{20}", code):
            return 400, {"error": "Paste the one-time code from figurecheck.app."}
        status, result = _call("/help/connect", {"code": code})
        if status != 200:
            return status, result
        local = token_urlsafe(24)
        seconds = min(1800, int(result["seconds"]))
        with _lock:
            for stale in [k for k, item in _links.items() if item[0] <= monotonic()]:
                del _links[stale]
            _links[local] = (monotonic() + seconds, result["access"])
        return 200, {"connection": local, "seconds": seconds}
    local = data.pop("connection", None)
    with _lock:
        expiry, access = _links.get(local, (0, ""))
        if expiry <= monotonic() or action == "disconnect":
            _links.pop(local, None)
    if action == "status":
        # Restore only this tab's local handle; this check must not contact the remote service.
        return 200, {"seconds": max(0, int(expiry - monotonic())) if access else 0}
    if action == "disconnect":
        if access:
            try:
                _call("/help/disconnect", {}, access)
            except (HTTPException, OSError, ValueError):
                pass  # Local access was already revoked.
        return 200, {"ok": True}
    if not access or expiry <= monotonic():
        return 401, {"error": "Connect to FigureCheck AI before going online."}
    if action != "ask" or data.pop("online", False) is not True:
        return 403, {"error": "Confirm going online first."}
    args = {k: v for k, v in data.items() if k in (
        "mode", "fast", "question", "history", "file", "lesson", "settings", "intent", "preset", "startup", "destination",
    )}
    if data.get("table"):
        if data.get("consent") is not True or data.get("table") != data.get("workspace") or data.get("intent") == "research":
            return 403, {"error": "Choose Share current table before sending measurements."}
        active = SESSIONS.get(data["table"])
        if active is None:
            return 400, {"error": "Reopen your local project first."}
        state = parse_qs(data.get("state", ""), keep_blank_values=True, max_num_fields=4000)
        from urllib.parse import urlencode
        state = projects._saved_query(state)
        frame = workflow.view(active, state)["df"]
        if frame.size > 200_000:
            return 413, {"error": "This table is too large for AI. Nothing was sent."}
        args.update(measurements=projects._frame_json(frame), consent=True, state=urlencode(state, doseq=True))
    else:
        args.pop("settings", None)
        if data.get("workspace"):
            args["editing"] = True
    status, result = _call("/help/desktop", args, access)
    if status == 401:
        with _lock:
            _links.pop(local, None)
    if status == 200 and result.get("graph"):
        # A graph must refer to a new, validated local session, never a URL from the network.
        sid, location = _restore_web_session(result.pop("new_project"), independent=True)
        result["graph"]["url"] = location
        result["graph"]["workspace"] = sid
        views = SESSIONS[sid].get("figures", {})
        if len(views) > 1:
            from figurecheck.web.figure_sets import descriptors
            result["graph"]["figures"] = descriptors(SESSIONS[sid], sid, views.values())
    return status, result


def respond(environ):
    from http import HTTPStatus
    try:
        if environ.get("CONTENT_TYPE", "").split(";")[0] != "application/json":
            return HTTPStatus.FORBIDDEN, b"{}"
        length = int(environ["CONTENT_LENGTH"])
        if not 0 < length <= 1_700_000:
            return HTTPStatus.REQUEST_ENTITY_TOO_LARGE, b"{}"
        data = json.loads(environ["wsgi.input"].read(length))
        if not isinstance(data, dict):
            raise ValueError
        status, result = _request(data)
        return HTTPStatus(status), json.dumps(result, allow_nan=False).encode()
    except (HTTPException, OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, ArithmeticError):
        return HTTPStatus.SERVICE_UNAVAILABLE, json.dumps({
            "error": "Unable to reach FigureCheck AI. Use built-in help or reconnect. Your graph is unchanged."
        }).encode()
