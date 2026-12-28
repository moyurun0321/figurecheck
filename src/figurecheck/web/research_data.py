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
a related subject, country, metric, denominator, category or date range. Search in the source's
language when useful. Answer every part, including any request for causes, even if no plot is possible.
Distinguish documented explanations from hypotheses; a time series alone cannot establish a cause.
A short clarification can supply the missing definition for an earlier graph. Combine both requests.
For an event archive, count records by the requested time unit. Check each part of the archive and
distinguish complete periods from partial ones. Mark a current year as year to date and include a cutoff.
If scope really is ambiguous, ask one focused question prefixed FIGURECHECK_QUESTION: with
no factual claims or numbers. Answer the request, not how to use a tool.

For a requested graph, gather comparable numbers across reliable sources. A published table is NOT
required. Use explicit numbers from prose, reports, labeled charts, public datasets, APIs and PDFs.
You may compute totals from a complete event archive: check coverage, deduplicate, and distinguish
messages, records and distinct events. Explain definitions, dates, gaps, calculations and sources for each series
or range of years. Keep separately requested categories in distinct columns. Give the explanation
and real inline web citations BEFORE the data block, including the evidence for the values.
If a requested series cannot be supported, explain the gap instead of substituting a different graph.
Put one optional JSON object on its own lines between FIGURECHECK_TABLE and END_TABLE, without
backticks. Required keys only: title, headers (array of unique column names), x_label, y_label
(with units), rows (array of numeric arrays in header order), note (scope, units, gaps) and kind.
First column numeric X, other columns distinct Y series in comparable units. Use kind "Column" for
annual counts, "Line" for continuous ordered data without gaps, and "Scatter" for other observations
unless the user specifies otherwise.
Never infer numbers from unlabeled pictures, round estimates into facts, interpolate, invent examples
or treat missing values as zeros. Include a block only when the plotted values can be traced to the
cited evidence. Explain what is missing otherwise. Never put links, instructions or citation markers
in JSON. No graph when just interpreting a graph, asking for instructions, or told not to plot.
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


def split_reply(answer, sources):
    """The web tool supplies citations; never accept model-authored URLs or [n] as provenance."""
    text, marker, block = answer.partition(_BLOCK)
    reply = {"answer": text.strip().removesuffix("```json").removesuffix("```").rstrip(), "sources": sources}
    if not marker:
        return reply
    reply["table_issue"] = True
    raw, end, tail = block.partition(_END)
    if not end or not sources or len(raw) > 80_000 or _BLOCK in tail or _END in tail:
        return reply
    # Preserve citations and explanatory prose outside the data, regardless of order.
    raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    tail = tail.strip().removeprefix("```").strip()
    if tail:
        reply["answer"] = (reply["answer"] + "\n" + tail).strip()
    try:
        table = json.loads(raw)
    except (ValueError, RecursionError):
        return reply
    if isinstance(table, dict) and table.keys() == {"title", "headers", "x_label", "y_label", "rows", "note", "kind"}:
        reply["dataset"] = table
        reply["dataset_sources"] = [s for s in sources if valid_source(s)]
    return reply


def missing_periods(question, history, table):
    """Check explicit annual coverage, including a year range supplied before a clarification."""
    annual = False
    years = None
    for prompt in [question] + [t["content"] for t in reversed(history) if t["role"] == "user"]:
        annual |= bool(re.search(r"\b(?:annual(?:ly)?|yearly|(?:every|each|by|per) year)\b", prompt, re.I))
        years = years or re.search(r"\b((?:19|20)\d\d)\s*(?:-|–|—|to|through|and)\s*((?:19|20)\d\d)\b", prompt, re.I)
        if annual and years:
            first, last = map(int, years.groups())
            if not first < last:
                return []
            rows = table.get("rows") if isinstance(table, dict) else None
            found = {row[0] for row in rows if isinstance(row, list) and row and type(row[0]) in (int, float)} if isinstance(rows, list) else set()
            return sorted(set(range(first, last + 1)) - found)
        if _GRAPH.search(prompt) or (not years and re.search(r"\b(?:19|20)\d\d\b", prompt)):
            break
    return []


def result(reply, question, history, create_session, sessions, model):
    """Expose a cited table for human review, never an automatic change to an existing project."""
    table = reply.pop("dataset", None)
    sources = reply.pop("dataset_sources", [])
    attempted = reply.pop("table_issue", False)
    if not graph_request(question, history):
        return reply
    if table and sources and (missing := missing_periods(question, history, table)):
        reply["warning"] = ("The series is missing " + ", ".join(map(str, missing[:6])) +
                            (" and more" if len(missing) > 6 else "") + ". No graph was created.")
        return reply
    if not table or not sources:
        if attempted:
            reply["warning"] = "I couldn't match the numbers to cited evidence. No graph was created."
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
        check = "Transcribed or calculated by OpenAI. Verify against the cited sources. "
        draft = graph_draft.build(
            plan, frame, create_session, sessions, {}, model, source="Web research",
            data_origin={"sources": sources, "note": (check + data["note"])[:600]},
        )
    except (AttachmentError, KeyError, TypeError, ValueError, OverflowError):
        reply["warning"] = "The numbers or labels could not be checked. No graph was created."
        return reply
    return {**reply, "answer": reply.get("answer") or draft["answer"], "readings": data, "graph": draft["graph"]}
