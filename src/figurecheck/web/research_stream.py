"""Read provider research events. Only public site names leave this module before completion."""
from __future__ import annotations

from http.client import IncompleteRead
import json
import re
from time import monotonic
from urllib.parse import urlsplit


class SearchProgress:
    """Report sites in source order without exposing queries, paths or unverified text."""

    def __init__(self, progress):
        self.progress = progress
        self.sites = set()
        self.phase = "Searching the web"
        self.last_update = monotonic()

    def _site(self, url):
        if not isinstance(url, str) or len(url) > 4096 or len(self.sites) >= 24:
            return
        try:
            parts = urlsplit(url)
            host = (parts.hostname or "").removeprefix("www.")
        except ValueError:
            return
        if (parts.scheme not in ("http", "https") or parts.username is not None or "\\" in url
                or not re.fullmatch(r"(?=.{1,180}$)(?:[\w-]+\.)+[\w-]+", host) or host in self.sites):
            return
        self.sites.add(host)
        self.progress(self.phase, site=host)
        self.last_update = monotonic()

    def file(self, url):
        self.phase = "Calculating from public records"
        self._site(url)

    def item(self, item):
        if item.get("type") == "web_search_call" and item.get("status") == "completed":
            action = item.get("action") or {}
            self._site(action.get("url"))
            for source in action.get("sources") or []:
                if isinstance(source, dict):
                    self._site(source.get("url"))

    def event(self, data):
        kind = data.get("type")
        if kind == "response.output_item.done":
            self.item(data.get("item") or {})
        elif kind == "response.output_text.annotation.added":
            annotation = data.get("annotation") or {}
            if annotation.get("type") == "url_citation":
                self._site(annotation.get("url"))
        if monotonic() - self.last_update >= 10:
            # Keep the browser connection active even between searches. Never relay model deltas.
            self.progress(self.phase)
            self.last_update = monotonic()


def read_response(response, activity, deadline, limit):
    """Accept only a terminal Responses API event. Bound individual events and the entire stream."""
    size = 0
    while monotonic() < deadline:
        line = response.readline(limit + 1)
        size += len(line)
        if len(line) > limit or size > 16_000_000:
            raise ValueError("Search response too large")
        if not line or line.strip() == b"data: [DONE]":
            raise IncompleteRead(b"")
        if not line.startswith(b"data:"):
            continue
        data = json.loads(line[5:])
        kind = data.get("type")
        if kind in ("response.completed", "response.incomplete", "response.failed"):
            return data["response"]
        if kind == "error":
            raise IncompleteRead(b"")
        activity.event(data)
    raise TimeoutError
