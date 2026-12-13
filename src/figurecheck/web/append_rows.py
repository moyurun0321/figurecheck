"""Append only user-reviewed numeric readings, independently of the grid preview size."""
from __future__ import annotations

from hashlib import sha256
import json
from threading import Lock
from uuid import uuid4

import numpy as np

from figurecheck.web import figures, image_table, workflow

_lock = Lock()


def _start(session):
    source = session["df"]
    positions = np.flatnonzero(source.notna().any(axis=1).to_numpy())
    start = int(positions[-1]) + 1 if len(positions) else 0
    formulas = session.get("table_formulas", {})
    if formulas:
        ids = {key for key, _ in formulas}
        start = max(start, max((i + 1 for i, key in enumerate(source.index) if str(key) in ids), default=0))
    return start


def _plan(session, payload):
    source = session["df"]
    data = payload.get("readings")
    if not isinstance(data, dict) or data.get("source") not in ("table", "chart"):
        raise ValueError("Select measured values from a table or a readable graph.")
    readings = image_table.readings(data, single=True)
    mapping = payload.get("mapping")
    if (not isinstance(mapping, list) or len(mapping) != len(readings["headers"])
            or not all(isinstance(c, str) and (c in source or c == name)
                       for c, name in zip(mapping, readings["headers"], strict=True))
            or len(set(mapping)) != len(mapping)):
        raise ValueError("Choose a different destination column for each reading.")
    if len(set(mapping) - set(source.columns)) * max(1, len(source)) > 200_000:
        raise ValueError("Too many new cells. Import into a new project instead.")
    start = _start(session)
    formulas = session.get("table_formulas", {})
    end = start + len(readings["rows"])
    version = workflow.stamp(source)
    if payload.get("version") != version:
        raise ValueError("Your table changed. Check the new rows before adding measurements.")
    if (end - start) * len(source.columns) > 200_000:
        raise ValueError("This block is too wide. Add fewer rows at a time.")
    signature = sha256(json.dumps([version, sorted(formulas.items()), start, mapping, readings],
                                  sort_keys=True, allow_nan=False).encode()).hexdigest()
    return source, readings, mapping, start, end, signature


def _extend(source, removed, start, end, readings, mapping):
    from figurecheck.web.app import _next_row_index
    result = source.copy()
    if end > len(source):
        first = _next_row_index(source, removed)
        ids = list(range(first, first + end - len(source)))
        if len(source) and isinstance(source.index[0], str):
            ids = list(map(str, ids))
        # Construct columns individually to avoid rounding large integer IDs on concat with blanks.
        for col in result.columns:
            if result[col].dtype.kind in "iu" and not result[col].hasnans:
                result[col] = result[col].astype("UInt64" if result[col].dtype.kind == "u" else "Int64")
        result = result.reindex([*source.index, *ids])
    for name, values in zip(mapping, zip(*readings["rows"], strict=True), strict=True):
        if any(isinstance(value, int) and abs(value) > 2**53-1 for value in values):
            raise ValueError("Use a file import for long identifiers so they stay exact.")
        if name not in result:
            result[name] = np.nan
        col = result[name]
        if col.dtype.kind in "iu" and all(float(n).is_integer() and abs(n) <= 2**53-1 for n in values):
            if col.dtype.kind == "u" and min(values) < 0:
                raise ValueError("Choose a signed numeric column for negative readings.")
            values = list(map(int, values))
        elif col.dtype.kind in "iuf":
            if col.dtype.kind in "iu" and (col.dropna().gt(2**53-1).any() or col.dropna().lt(1-2**53).any()):
                raise ValueError("Adding decimals to this column could round an existing identifier.")
            result[name] = col.astype("float64")
        elif col.isna().all():
            result[name] = np.nan
        else:
            raise ValueError("Choose numeric destination columns, not a label or date.")
        result.loc[result.index[start:end], name] = list(values)
    return result


def _refresh_formulas(result, formulas):
    """Recalculate references to newly occupied blanks, but never treat imported text as a formula."""
    from figurecheck.core.formulas import evaluate_spreadsheet_formulas
    from figurecheck.web.app import TABLE_PREVIEW_ROWS
    visible = result.iloc[:TABLE_PREVIEW_ROWS].astype(object)
    by_row = {str(key): i for i, key in enumerate(visible.index)}
    known = {(by_row[key], visible.columns.get_loc(col)): value for (key, col), value in formulas.items()
             if key in by_row and col in visible}
    if not known:
        return
    for position, value in known.items():
        visible.iat[position] = value
    calculated = evaluate_spreadsheet_formulas(visible, approved=known)
    for row, col in known:
        value = calculated.values.iat[row, col]
        column = result.columns[col]
        if result[column].dtype.kind in "iu" and not float(value).is_integer():
            # A column can also hold long integer IDs; converting the entire column to float can round them.
            result[column] = result[column].astype(object)
        result.iat[row, col] = value


def request(session, query, payload):
    workflow.editable(query)
    with _lock:
        action = payload.get("action")
        if action == "plan-rows":
            from figurecheck.web.app import _spreadsheet_column_name
            return json.dumps({"start": _start(session) + 1, "version": workflow.stamp(session["df"]),
                               "columns": [[col, _spreadsheet_column_name(i)] for i, col in enumerate(session["df"].columns)]}).encode()
        if action == "undo-rows":
            undo = session.get("_append_undo")
            if not undo or payload.get("receipt") != undo[0] or session["df"] is not undo[2]:
                raise ValueError("The table has changed. Undo stopped to protect newer measurements.")
            added = set(undo[2]) - set(undo[1])
            if added and (
                any(c in added for item in session.get("analyses", {}).values()
                    for c in [item["recipe"].get(k) for k in ("x", "y", "target")] + item["recipe"].get("trials", []))
                or any(added.intersection(v) for item in session.get("figures", {}).values()
                       for v in item["query"].values())
                or any(added.intersection(v) for v in query.values())
            ):
                raise ValueError("A new column is in use. Change the graph or analysis first.")
            session["df"] = undo[1]
            workflow.update_columns(session, {}, undo[1].columns)
            del session["_append_undo"]
            workflow.record(session, "Undid row import", undo[3], "table")
            return json.dumps({"location": figures.location(session, query)}).encode()
        source, data, mapping, start, end, signature = _plan(session, payload)
        info = {"start": start + 1, "end": end, "stamp": signature}
        if action == "preview-rows":
            return json.dumps(info).encode()
        if action != "append-rows" or payload.get("stamp") != signature:
            raise ValueError("The table or destination changed. Review the measurements again.")
        result = _extend(source, session.get("removed_outliers"), start, end, data, mapping)
        if session.get("table_formulas") and start < len(source):
            _refresh_formulas(result, session["table_formulas"])
        if session["df"] is not source:
            raise ValueError("The spreadsheet changed. Nothing was appended.")
        label = "Approximate graph coordinates" if data["source"] == "chart" else "Reviewed readings"
        detail = f"Rows {start + 1} to {end}: " + ", ".join(
            f"{header} to {column}" for header, column in zip(data["headers"], mapping, strict=True))
        receipt = uuid4().hex
        session["_append_undo"] = (receipt, source, result, detail)
        session["df"] = result
        workflow.update_columns(session, {}, result.columns)
        session.pop("agent_columns", None)
        workflow.record(session, label, detail + " " + data["note"], "table")
        query["workspace"] = ["data"]
        return json.dumps({**info, "receipt": receipt, "location": figures.location(session, query)}).encode()
