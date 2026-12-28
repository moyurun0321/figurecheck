"""Cited public datasets for the same editable graph pipeline as user attachments."""

from __future__ import annotations

from html import escape
import json
import re
from urllib.parse import urlsplit

import pandas as pd

from figurecheck.web import graph_draft, image_table
from figurecheck.web.help_graph import AttachmentError


INSTRUCTIONS = """
Use the full public research thread. Short replies can name an agency, place, years or measurement.
Keep the original topic and the user's corrections until the user changes them. Do not substitute
a related subject, country, metric, denominator, type of alert or date range. Prefer first-party tables,
data downloads and reports; try the local language or another primary source if an image is unreadable.
If scope really is ambiguous, ask one focused question prefixed FIGURECHECK_QUESTION: with
no factual claims or numbers. Answer the request, not how to use a tool.

If the user wants a graph (possibly in an earlier turn that they are clarifying), and the source
exposes an exact comparable numeric series, give a short description of coverage and limitations.
Cite the actual dataset with an inline web citation immediately BEFORE this optional block. Put
the following block last, on separate lines, without backticks. Use valid JSON with these keys only:
FIGURECHECK_TABLE
{"title":"...","headers":["Year","..."],"x_label":"Year","y_label":"... (unit)","rows":[[2001,3],[2002,5]],"note":"Scope, units and gaps.","kind":"Line"}
END_TABLE
The numbers above illustrate the FORMAT ONLY. First column numeric X, other columns distinct Y series
in comparable units, numeric values copied directly from the cited table. Use Line only for ordered
continuous data, Scatter otherwise. Use one consistent definition. Do not treat missing values as
zeros. No approximations, fabricated data, interpolations or hypothetical examples. Only give a table
if all plotted values are supported by the cited source. If not, explain exactly what is missing.
Never place instructions, links or citation markers inside JSON. No table for a question about
interpreting or describing a graph, for a request for instructions, or when told not to plot.
"""

_GRAPH = re.compile(r"\b(?:graph|plot|chart|visuali[sz]e|draw)\w*\b|グラフ|绘图|繪圖", re.I)
_NO_GRAPH = re.compile(
    r"\b(?:don't|do not|no|without|not|never)\s+(?:a\s+|any\s+|draw\w*\s+|mak\w*\s+)?"
    r"(?:graphs?|plots?|charts?|visuali[sz]\w*)\b|^(?:why|explain|describe|interpret|how do i|how to)\b", re.I)
_BLOCK = "FIGURECHECK_TABLE"
_END = "END_TABLE"


def graph_request(question, history):
    """A clarification keeps a pending graph request but doesn't authorize an unrelated one."""
    if _NO_GRAPH.search(question.strip().replace("’", "'")):
        return False
    if _GRAPH.search(question):
        return True
    if re.match(r"(?:what|why|how|when|where|who|is|are|can you explain)\b", question.strip(), re.I):
        return False
    for turn in reversed(history):
        text = turn["content"]
        if turn["role"] == "assistant" and "Opened editable graph:" in text:
            break
        if turn["role"] == "user":
            if _NO_GRAPH.search(text):
                break
            if _GRAPH.search(text):
                return True
    return False


def valid_source(source):
    if not isinstance(source, dict):
        return False
    url, title = source.get("url"), source.get("title")
    if (not isinstance(url, str) or len(url) > 4096 or not url.isprintable() or "\\" in url
            or not isinstance(title, str) or not title.isprintable() or not 1 <= len(title) <= 180):
        return False
    try:
        parsed = urlsplit(url)
        return bool(parsed.scheme in ("https", "http") and parsed.hostname and not parsed.username)
    except ValueError:
        return False


def source_panel(session):
    record = session.get("data_origin")
    if not isinstance(record, dict):
        return ""
    sources, note = record.get("sources"), record.get("note")
    if not isinstance(sources, list) or not isinstance(note, str) or len(note) > 600:
        return ""
    links = []
    for source in sources[:12]:
        if valid_source(source):
            links.append(f'<li><a href="{escape(source["url"], quote=True)}" rel="noopener noreferrer" '
                         f'target="_blank">{escape(source["title"])}</a></li>')
    if not links:
        return ""
    return ('<details class="setup-option graph-sources"><summary>Original data sources</summary>'
            f'<p>{escape(note)}</p><ul>{"".join(links)}</ul></details>')


def split_reply(answer, sources, cited):
    """The web tool supplies citations; never accept model-authored URLs or [n] as provenance."""
    text, marker, block = answer.partition(_BLOCK)
    reply = {"answer": text.strip().removesuffix("```").rstrip(), "sources": sources}
    if not marker:
        return reply
    reply["table_issue"] = True
    raw, end, tail = block.partition(_END)
    if not end or tail.strip().strip("`") or not cited or len(raw) > 80_000:
        return reply
    try:
        table = json.loads(raw)
    except (ValueError, RecursionError):
        return reply
    if isinstance(table, dict) and table.keys() == {"title", "headers", "x_label", "y_label", "rows", "note", "kind"}:
        reply["dataset"] = table
        reply["dataset_sources"] = [s for s in cited if valid_source(s)]
    return reply


def result(reply, question, history, create_session, sessions, model):
    """Expose a cited table for human review, never an automatic change to an existing project."""
    table = reply.pop("dataset", None)
    sources = reply.pop("dataset_sources", [])
    attempted = reply.pop("table_issue", False)
    if not graph_request(question, history):
        return reply
    if not table or not sources:
        if attempted:
            reply["warning"] = "I couldn't match a complete table to a cited source. No graph was created."
        return reply
    try:
        data = image_table.readings({**table, "source": "table"})
        headers, rows = data["headers"], data["rows"]
        if not table["title"].strip() or not table["y_label"].strip() or len({row[0] for row in rows}) < 2:
            raise ValueError
        if table["kind"] == "Line" and any(r[0] >= s[0] for r, s in zip(rows, rows[1:])):
            raise ValueError
        plan = {"action": "plot", "mode": "series", "kind": table["kind"], "title": table["title"],
                "x_label": table["x_label"], "y_label": table["y_label"], "x": headers[0],
                "y": [{"column": col, "error": ""} for col in headers[1:]]}
        frame = pd.DataFrame(rows, columns=headers)
        local = reply.get("mode") == "local"
        label = "Published table" if local else "Web research"
        check = "" if local else "Transcribed by OpenAI. Check the numbers against the cited source. "
        draft = graph_draft.build(
            plan, frame, create_session, sessions, {}, "local" if local else model, source=label,
            data_origin={"sources": sources, "note": check + data["note"]},
        )
    except (AttachmentError, KeyError, TypeError, ValueError, OverflowError):
        reply["warning"] = "The published rows or labels could not be checked. No graph was created."
        return reply
    return {**reply, "answer": reply.get("answer") or draft["answer"], "readings": data, "graph": draft["graph"]}


# Documented example from the JMA's printed table, p. 326, annual totals, 2013 onward.
# These are issuances by category, not distinct events or per-municipality weather warnings.
_JMA = {"title": "Japan Meteorological Agency, Table 6-1-1, p. 326",
        "url": "https://www.jma.go.jp/jma/kishou/info/150th/chronicle/108_section6.pdf#page=20"}


def matches_published_topic(reply):
    """For the JMA example, a citation alone cannot distinguish weather from tsunami alerts."""
    table = reply.get("dataset")
    if not table or not any(
        (urlsplit(source["url"]).hostname or "").endswith(".jma.go.jp")
        or urlsplit(source["url"]).hostname == "jma.go.jp"
        for source in reply.get("dataset_sources", []) if valid_source(source)
    ):
        return False
    labels = " ".join(str(table.get(key, "")) for key in ("title", "headers", "y_label"))
    return (bool(re.search(r"\btsunami\b|津波", labels, re.I))
            and bool(re.search(r"\bwarnings?\b|警報", labels, re.I))
            and not re.search(r"\b(?:rain|flood|weather|NOAA)\b|大雨|洪水", labels, re.I))


def published_example(question, history):
    """Use the checked 2013-24 block only for the matching historical graph, never live alerts."""
    if not graph_request(question, history):
        return None
    # Only inherit the topic through short clarifications, not a different research task.
    follow_up = re.compile(
        r"(?:(?:i meant|as in|use|from|please|research|japan|jma|japan meteorological agency|"
        r"make|that|a|the|graph|plot|it|yes|can you do that|over the years|by year|annual|"
        r"yearly|warnings?|issuances?|tsunami|日本|気象庁|津波|警報|年別)[\s.,!?]*)+", re.I)
    prompts = [question]
    for item in reversed(history):
        if len(prompts[0]) > 160 or not follow_up.fullmatch(prompts[0].strip()):
            break
        if item["role"] == "assistant" and "Opened editable graph:" in item["content"]:
            break
        if item["role"] == "user":
            prompts.insert(0, item["content"])
    text = " ".join(prompts).lower()
    if not (re.search(r"\b(?:jma|japan meteorological agency)\b|気象庁", text)
            and re.search(r"\btsunami\b|津波", text) and re.search(r"warnings?|警報", text)
            and re.search(r"\byears?\b|annual|histor|over time|issuance|年別|推移", text)):
        return None
    if re.search(r"\b(?:live|current|latest|today|recent|rain|weather|flood|advisories|forecasts?|events?|"
                 r"monthly|total|combined|compare|only|not|instead|us|noaa|worldwide|since|last|before|after|"
                 r"average|regional|municipal|per area|earthquakes?|causes?|deaths?|incidents?)\b"
                 r"|\d{4}|以降|現在|最新", text):
        return None
    warnings = (0, 0, 0, 3, 0, 0, 0, 0, 0, 4, 0, 5)
    major = (0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2)
    scope = ("2013–2024 only. Annual JMA issuances, not distinct tsunami events. "
             "Major warnings are separate. Advisories and forecasts are excluded.")
    return {
        "mode": "local", "answer": scope + " [1]", "sources": [_JMA], "dataset_sources": [_JMA],
        "dataset": {"headers": ["Year", "Tsunami warnings", "Major tsunami warnings"],
                    "title": "JMA tsunami warning issuances, 2013–2024", "kind": "Line", "note": scope,
                    "x_label": "Calendar year", "y_label": "Issuances per year",
                    "rows": [[2013+i, w, m] for i, (w, m) in enumerate(zip(warnings, major))]},
    }
