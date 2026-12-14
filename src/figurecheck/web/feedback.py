"""User-initiated problem reports. Never attach the graph, sheet, URL or account."""
from collections import deque
import json
import logging
import re
from threading import Lock
from time import monotonic
from uuid import uuid4


_times: deque[float] = deque()
_lock = Lock()


def record(body, site):
    if site not in {None, "", "same-origin"} or len(body) > 7500:
        raise ValueError("Please use the report form inside FigureCheck.")
    fields = json.loads(body)
    if not isinstance(fields, dict) or set(fields) - {"message", "diagnostics"}:
        raise ValueError("Check the report format.")
    message = fields.get("message")
    if not isinstance(message, str) or not 5 <= len(message.strip()) <= 1600:
        raise ValueError("Describe the problem in 5 to 1,600 characters.")
    if re.search(r"sk-[a-zA-Z0-9_-]{12,}|(?:sid|view|code|token|cookie|authorization|fc-browser)\s*(?:=|:|%3D)"
                 r"|\b[a-f0-9]{32}\b|[\w.+-]+@[\w.-]+\.", message, re.I):
        raise ValueError("Remove keys, email addresses and private workspace links.")
    details = fields.get("diagnostics", "")
    if not isinstance(details, str) or not re.fullmatch(r"(?:v\d+\.\d+\.\d+ / (?:Simple|Pro) / (?:phone|desktop))?", details):
        raise ValueError("Invalid diagnostic details.")
    now = monotonic()
    with _lock:
        while _times and _times[0] <= now - 60:
            _times.popleft()
        if len(_times) >= 15:
            raise ValueError("Please wait a minute before sending another report.")
        _times.append(now)
    ticket = uuid4().hex[:10]
    logging.getLogger(__name__).warning("user_report %s", json.dumps({
        "ticket": ticket, "message": message.strip(), **({"diagnostics": details} if details else {}),
    }))
    return json.dumps({"reference": ticket}).encode()
