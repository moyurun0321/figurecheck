"""Scope temporary workspaces to a browser. A view URL is never a credential."""
from __future__ import annotations

from collections import OrderedDict
from collections.abc import MutableMapping
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from http.cookies import CookieError, SimpleCookie
import os
import re
import secrets
from threading import Event, RLock, Thread
from time import monotonic
from urllib.parse import parse_qs, urlencode

IDLE = 2 * 60 * 60
LIFETIME = 24 * 60 * 60
MAX_VIEWS = 160
MAX_VIEW_BYTES = 2_000_000
MAX_RESIDENT_BYTES = 120 * 1024 * 1024
_RECOVERY = "This workspace is private or has expired. Reopen it from Saves in the original browser."


@dataclass
class Scope:
    owner: str
    nonce: str
    path: str
    local: bool
    private: bool = False


_scope: ContextVar[Scope | None] = ContextVar("figurecheck_browser", default=None)


def script_tag() -> str:
    return f'<script nonce="{nonce()}">' if protected() else "<script>"


def nonce() -> str:
    request = _scope.get()
    return request.nonce if request else ""


def private_page() -> bool:
    scope = _scope.get()
    return bool(scope and (scope.private or scope.path in ("/app", "/app/", "/auth/callback")))


def protected() -> bool:
    return _scope.get() is not None


@dataclass
class Entry:
    owner: str
    created: float
    touched: float
    value: dict
    frame_ids: tuple = ()
    frame_bytes: int = 0

    def payload_bytes(self):
        # Data edits replace a frame. Avoid scanning every cell in every workspace at admission.
        frames = [self.value.get(key) for key in ("df", "removed_outliers")]
        ids = tuple(id(frame) for frame in frames)
        if self.frame_ids != ids:
            self.frame_bytes = sum(int(frame.memory_usage(deep=True).sum()) for frame in frames
                                   if frame is not None and hasattr(frame, "memory_usage"))
            self.frame_ids = ids
        return (self.frame_bytes + len(self.value.get("reference") or b"")
                + sum(map(len, self.value.get("_private_views", {}).values()))
                + sum(len(self.value[key][1]) for key in ("_table_snapshot", "_removed_snapshot") if key in self.value))


class WorkspaceStore(MutableMapping):
    """The editor, downloads, analysis, sheet and AI tools must all use this mapping."""

    def __init__(self):
        self._items: dict[str, Entry] = {}
        self._next_sweep = 0
        self._cleaner = None
        self._lock = RLock()
        self.started = datetime.now(timezone.utc)
        self.opened = self.exports = 0

    def activity(self):
        """Use only existing session metadata, never project contents or a new identifier."""
        with self._lock:
            now = monotonic()
            visitors = {}
            for item in self._items.values():
                if item.owner and not self._expired(item, now):
                    visitors[item.owner] = max(item.touched, visitors.get(item.owner, 0))
            return (sum(now - last < 900 for last in visitors.values()), len(visitors),
                    self.opened, self.exports, self.started)

    def exported(self):
        with self._lock:
            self.exports += 1

    def _cleanup(self):
        tick = Event()
        while not tick.wait(60):
            self.sweep()
            with self._lock:
                if not self._items:
                    self._cleaner = None
                    return

    def _expired(self, item, now):
        return now - item.touched >= IDLE or now - item.created >= LIFETIME

    def sweep(self):
        now = monotonic()
        with self._lock:
            if now >= self._next_sweep:
                self._next_sweep = now + 60
                for key, item in list(self._items.items()):
                    if self._expired(item, now):
                        del self._items[key]

    def __getitem__(self, key):
        scope = _scope.get()
        with self._lock:
            item = self._items[key]
            now = monotonic()
            if self._expired(item, now):
                del self._items[key]
                raise KeyError(key)
            if scope and scope.owner != item.owner:
                raise KeyError(key)
            item.touched = now
            return item.value

    def _capacity(self, extra):
        if os.getenv("FIGURECHECK_OFFLINE") == "1" or not protected():
            return
        if extra + sum(item.payload_bytes() for item in self._items.values()) > MAX_RESIDENT_BYTES:
            raise ValueError("FigureCheck is busy. Please try again later or use a smaller file. "
                             "Your existing projects have not been removed.")

    def attach_reference(self, key, image):
        with self._lock:
            session = self[key]
            growth = len(image) - len(session.get("reference") or b"")
            if growth > 0:
                self._capacity(growth)
            session["reference"] = image

    def __setitem__(self, key, value):
        scope = _scope.get()
        now = monotonic()
        with self._lock:
            if scope and key in self._items:
                raise ValueError("Use a new workspace.")
            if scope:
                owned = sum(item.owner == scope.owner for item in self._items.values())
                if owned >= 64 or len(self._items) >= 1024:
                    raise ValueError("The temporary workspace limit was reached. Save your work and try again later.")
            entry = Entry(scope.owner if scope else "", now, now, value)
            if scope:
                self._capacity(entry.payload_bytes())
            self._items[key] = entry
            if scope:
                self.opened += 1
            if scope and not self._cleaner:
                self._cleaner = Thread(target=self._cleanup, name="workspace-expiry", daemon=True)
                self._cleaner.start()

    def __iter__(self):
        scope = _scope.get()
        with self._lock:
            return iter([k for k, item in self._items.items() if not scope or item.owner == scope.owner])

    def __len__(self):
        return sum(1 for _ in self)

    def __delitem__(self, key):
        with self._lock:
            self[key]
            del self._items[key]

    def remember(self, encoded: str) -> str:
        """Use a per-view lookup handle, not the workspace ID, credentials or settings, for GET."""
        query = parse_qs(encoded, keep_blank_values=True, max_num_fields=5000)
        sid = query.get("sid", [""])[-1]
        with self._lock:
            session = self.get(sid)
            if session is None:
                raise ValueError(_RECOVERY)
            views = session.setdefault("_private_views", OrderedDict())
            key = secrets.token_urlsafe(15)
            if len(encoded) > MAX_VIEW_BYTES:
                raise ValueError("This view is too large. Download a project file to keep your settings.")
            views[key] = encoded
            size = sum(map(len, views.values()))
            while len(views) > MAX_VIEWS or size > MAX_VIEW_BYTES:
                size -= len(views.popitem(last=False)[1])
            return urlencode({"view": key})

    def resolve(self, query: dict) -> dict:
        if "view" not in query:
            return query
        key = query["view"][-1]
        if "sid" in query or not re.fullmatch(r"[a-zA-Z0-9_-]{20}", key):
            raise ValueError(_RECOVERY)
        scope = _scope.get()
        with self._lock:
            for sid, item in list(self._items.items()):
                if scope and item.owner != scope.owner:
                    continue
                saved = item.value.get("_private_views", {}).get(key)
                if saved is None or self.get(sid) is None:
                    continue
                view = parse_qs(saved, keep_blank_values=True, max_num_fields=5000)
                for name in ("workspace", "active_tab", "preview", "export_format", "locate_row", "u", "v", "radius",
                             "generated_by", "from_image"):
                    if name in query:
                        view[name] = query[name]
                return view
        raise ValueError(_RECOVERY)


workspaces = WorkspaceStore()


def private_url(url: str) -> str:
    if not protected() or not url.startswith(("/app?", "/plot?")):
        return url
    path, query = url.split("?", 1)
    if "sid" not in parse_qs(query, max_num_fields=5000):
        return url
    return path + "?" + workspaces.remember(query)


def secure(application):
    """Apply the browser boundary before any handler can read even a nested workspace ID."""
    def handle(environ, start_response):
        host = environ.get("HTTP_HOST", "").lower()
        local = bool(re.fullmatch(r"(?:127\.0\.0\.1|localhost|\[::1\])(?::\d{1,5})?", host)) and (
            environ.get("REMOTE_ADDR") in ("127.0.0.1", "::1") and not os.getenv("RENDER")
        )
        https = not local or environ.get("wsgi.url_scheme") == "https"
        path = environ.get("PATH_INFO", "")
        method = environ.get("REQUEST_METHOD", "GET").upper()
        if method == "POST":
            origin = environ.get("HTTP_ORIGIN", "")
            if (environ.get("HTTP_SEC_FETCH_SITE", "") not in ("", "none", "same-origin")
                    or (origin and origin.lower() != ("https://" if https else "http://") + host)):
                start_response("403 Forbidden", [("Content-Type", "text/plain"), ("Cache-Control", "no-store")])
                return [b"Open FigureCheck in this browser and try again."]
        name = "__Host-fc-browser" if https else "fc-local-" + host.rpartition(":")[2]
        cookies = SimpleCookie()
        try:
            cookies.load(environ.get("HTTP_COOKIE", ""))
        except CookieError:
            cookies.clear()
        cookie = cookies[name].value if name in cookies else ""
        fresh = not re.fullmatch(r"[A-Za-z0-9_-]{43}", cookie)
        if fresh:
            cookie = secrets.token_urlsafe(32)
        private = path == "/" and bool(environ.get("QUERY_STRING"))
        token = _scope.set(Scope(sha256(cookie.encode()).hexdigest(), secrets.token_urlsafe(24), path, local, private))

        def respond(status, headers, *args):
            headers = list(headers)
            if https:
                headers.append(("Strict-Transport-Security", "max-age=31536000"))
            # A shared cache must never receive a browser credential, even on a public lesson.
            uncached = any(k.lower() == "cache-control" and "no-store" in v for k, v in headers)
            if fresh and uncached and (method == "POST" or any(
                k == "Content-Type" and v.startswith("text/html") for k, v in headers
            )):
                flags = "; Path=/; HttpOnly; SameSite=Lax" + ("; Secure" if https else "")
                headers.append(("Set-Cookie", f"{name}={cookie}{flags}"))
            return start_response(status, headers, *args)

        try:
            workspaces.sweep()
            return application(environ, respond)
        finally:
            _scope.reset(token)

    return handle
