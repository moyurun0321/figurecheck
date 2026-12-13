"""Authentication and a short-lived, AI-only capability for the Windows client."""
from __future__ import annotations

from collections import deque
from contextvars import ContextVar
from hashlib import sha256
from http import HTTPStatus
from http.client import HTTPSConnection, HTTPException
from io import BytesIO
import json
import re
import secrets
from threading import Lock, BoundedSemaphore
from time import monotonic
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from figurecheck.web import help_chat, projects
from figurecheck.web.persistence_ui import supabase_browser_config

PATHS = (help_chat.PATH, "/help/pair", "/help/connect", "/help/desktop", "/help/disconnect")
DAY = 86400
PAIR_SECONDS = 180
SESSION_SECONDS = 1800
LOCK = Lock()
AUTH_SLOTS = BoundedSemaphore(3)
_codes: dict[str, tuple[float, str]] = {}
_sessions: dict[str, tuple[float, str]] = {}
_limits: dict[tuple[str, str], deque] = {}
_subject = ContextVar("figurecheck_subject", default="")


def digest(value):
    return sha256(value.encode()).hexdigest()


def _web_user(authorization):
    """Check identity with the project's Auth service, never trust a decoded claim."""
    if not re.fullmatch(r"Bearer [a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+", authorization):
        return ""
    config = supabase_browser_config()
    host = urlsplit(config["url"])
    if host.scheme != "https" or not host.hostname or not config["publishableKey"]:
        return ""
    client = HTTPSConnection(host.hostname, timeout=5)
    try:
        client.request("GET", "/auth/v1/user", headers={
            "Authorization": authorization, "apikey": config["publishableKey"], "Accept": "application/json",
        })
        result = client.getresponse()
        if result.status != 200:
            return ""
        user = json.loads(result.read(64_000))
        if (not isinstance(user, dict) or user.get("is_anonymous") or user.get("role") != "authenticated"
                or not user.get("email_confirmed_at")):
            return ""
        return digest(str(UUID(str(user.get("id")))))
    finally:
        client.close()


def _limit(action, subject, minute, day):
    """Charge both editions to the same user. One process owns all limits."""
    now = monotonic()
    with LOCK:
        key = (action, subject)
        if key not in _limits and len(_limits) >= 4096:
            for old in list(_limits):
                if not _limits[old] or _limits[old][-1] <= now - DAY:
                    del _limits[old]
            if len(_limits) >= 4096:
                return False
        log = _limits.setdefault(key, deque())
        while log and log[0] <= now - DAY:
            log.popleft()
        if len(log) >= day or (len(log) >= minute and log[-minute] > now - 60):
            return False
        log.append(now)
        return True


def allow_attempt(advanced):
    user = _subject.get()
    if not user:
        return True  # Internal calls only; both HTTP handlers require identity before dispatch.
    return _limit("requests", user, 6, 36) and (not advanced or _limit("advanced", user, 2, 6))


def _result(status, **data):
    return HTTPStatus(status), json.dumps(data, allow_nan=False).encode()


def _connection(path, token, user, body):
    now = monotonic()
    with LOCK:
        for store in (_codes, _sessions):
            for key, (expiry, _) in tuple(store.items()):
                if expiry <= now:
                    del store[key]
        if path == "/help/pair":
            if body != {"approve": True} or not user:
                return _result(400, error="Approve the connection first.")
            for store in (_codes, _sessions):
                for key in [k for k, value in store.items() if value[1] == user]:
                    del store[key]
            code = secrets.token_urlsafe(15)
            _codes[digest(code)] = (now + PAIR_SECONDS, user)
            return _result(200, code=code, seconds=PAIR_SECONDS)
        if path == "/help/connect":
            code = body.get("code")
            if isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_-]{20}", code):
                item = _codes.pop(digest(code), None)
                if item:
                    capability = secrets.token_urlsafe(32)
                    _sessions[digest(capability)] = (now + SESSION_SECONDS, item[1])
                    return _result(200, access=capability, seconds=SESSION_SECONDS)
            return _result(401, error="This code is invalid, expired or already used. Get a new code.")
        if path == "/help/disconnect":
            if user:
                for store in (_codes, _sessions):
                    for key in [k for k, value in store.items() if value[1] == user]:
                        del store[key]
            if token:
                _sessions.pop(digest(token), None)
            return _result(200, ok=True)
        return _result(404)


def _remote_ask(data, read_table):
    """Keep desktop data request-local. Never look up a browser session from another client."""
    temporary = {}
    if not isinstance(data, dict) or any(k in data for k in ("table", "workspace")):
        return _result(400)
    if "measurements" in data:
        text = data.pop("measurements")
        if data.pop("consent", None) is not True or not isinstance(text, str) or data.get("intent") == "research":
            return _result(403, error="Confirm sharing the active table.")
        frame = projects._read_frame(text, 2)
        if frame.size > 200_000 or len(frame.columns) > 2000:
            return _result(413, error="The full table is too large to send. No data was truncated.")
        temporary["active"] = {"df": frame}
        data["workspace"] = data["table"] = "active"
    elif "state" in data:
        return _result(403, error="Table access was not requested.")
    elif data.pop("editing", False):
        data["workspace"] = "active"
        temporary["active"] = {}

    def create(frame, name, settings):
        key = uuid4().hex
        temporary[key] = {"df": frame, "filename": name, "settings": settings, "table_formulas": {}}
        return key, "/app?sid=" + key

    status, payload = _dispatch(data, temporary, read_table, create, desktop=True)
    if status != 200:
        return status, payload
    result = json.loads(payload)
    if graph := result.get("graph"):
        from urllib.parse import parse_qs
        query = parse_qs(urlsplit(graph["url"]).query, keep_blank_values=True)
        from figurecheck.web import figures
        query = figures.expand(temporary, query)
        sid = query.pop("sid")[0]
        if sid == "active" or sid not in temporary:
            return _result(400)
        result["new_project"] = projects.serialize_web_project(temporary[sid], query)
        del graph["url"]
    return _result(200, **result)


def _dispatch(data, sessions, read_table, create_session, desktop=False):
    raw = json.dumps(data, allow_nan=False, ensure_ascii=False).encode()
    return help_chat.respond(BytesIO(raw), str(len(raw)), "application/json", "same-origin",
                             sessions=sessions, read_table=read_table, create_session=create_session,
                             desktop=desktop)


def endpoint(path, stream, length, content_type, site, authorization, *, sessions, read_table, create_session):
    if not help_chat.enabled():
        return _result(503, error="Online AI is not available. You can still use local help.")
    if site not in ("", "same-origin") or content_type.split(";")[0].strip() != "application/json":
        return _result(403)
    try:
        size = int(length)
        desktop = path in ("/help/desktop", "/help/connect", "/help/disconnect")
        if not 0 < size <= (3_200_000 if desktop else help_chat._MAX_BODY):
            return _result(413, error="The request is too large. No changes were made.")
        if path == "/help/connect" and not _limit("pair-check", "server", 45, 1500):
            return _result(429)
        if not isinstance(authorization, str) or len(authorization) > 8192:
            return _result(401)
        credential = authorization.removeprefix("Desktop ") if authorization.startswith("Desktop ") else ""
        user = ""
        if path == "/help/desktop":
            with LOCK:
                expiry, owner = _sessions.get(digest(credential), (0, ""))
            if expiry > monotonic():
                user = owner
        elif path != "/help/connect" and not (path == "/help/disconnect" and credential):
            if authorization and not _limit("verify", "server", 100, 6000):
                return _result(429)
            if not AUTH_SLOTS.acquire(blocking=False):
                return _result(429)
            try:
                user = _web_user(authorization)
            finally:
                AUTH_SLOTS.release()
        if not user and not (path == "/help/connect" or (path == "/help/disconnect" and credential)):
            return _result(401, error="Sign in to use online AI. Built-in help is always available.")
        if user and path != "/help/disconnect" and not _limit("api", user, 15, 140):
            return _result(429)
        data = json.loads(stream.read(size).decode())
        if not isinstance(data, dict):
            return _result(400)
        if path in ("/help/pair", "/help/connect", "/help/disconnect"):
            if size > 512:
                return _result(400)
            return _connection(path, credential, user, data)
        context = _subject.set(user)
        try:
            if path == "/help/desktop":
                return _remote_ask(data, read_table)
            # Legacy clients can include edit fields in a search request. Never read those fields.
            if data.get("intent") == "research":
                data = {k: v for k, v in data.items() if k in ("intent", "question", "mode", "history")}
            consent = data.pop("consent", False)
            if data.get("table") and data.get("table") != data.get("workspace"):
                return _result(400, error="Reopen the active project.")
            if data.get("table") and consent is not True:
                return _result(403, error="Confirm sharing the active table first.")
            if data.get("state") and not data.get("table"):
                return _result(403, error="Choose Share current table to send analysis settings.")
            return _dispatch(data, sessions, read_table, create_session)
        finally:
            _subject.reset(context)
    except (HTTPException, OSError):
        return _result(503, error="The sign-in service is unavailable. No changes were made.")
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, ArithmeticError, RecursionError):
        return _result(400, error="Check the attachment and try again. No changes were made.")
