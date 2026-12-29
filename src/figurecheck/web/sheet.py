"""Bounded sheet windows and transactional edits in absolute spreadsheet coordinates."""
from __future__ import annotations

from hashlib import sha256
import json
import math
import re
from threading import Lock

import numpy as np
import pandas as pd

from figurecheck.core.formulas import formula_values, spreadsheet_column_name
from figurecheck.web import workflow

PAGE = 250
MAX_CELLS = 16000
MAX_BLOCK_ROWS = 2000
WRITE_LOCK = Lock()


def version(frame, formulas):
    """Two tabs must not apply different writes against the same snapshot."""
    digest = sha256(workflow.stamp(frame).encode())
    if formulas:
        digest.update(json.dumps(sorted(formulas.items())).encode())
    return digest.hexdigest()


def _integer(n):
    return type(n) is int and n >= 0


def _check(current, frame, formulas):
    if current != version(frame, formulas):
        raise ValueError("The table changed in another window. Copy your edits before reloading. Nothing was overwritten.")


def window(body, sessions):
    """Only the requested block travels to the grid. Full data stays available for plotting."""
    request = json.loads(body.decode())
    if not isinstance(request, dict) or not isinstance(request.get("sid"), str):
        raise ValueError("Choose a table.")
    session = sessions.get(request["sid"])
    if not session:
        raise ValueError("Reopen your saved project to view these rows.")
    start = request.get("start")
    frame, formulas = session["df"], session.get("table_formulas", {})
    _check(request.get("version"), frame, formulas)
    if not _integer(start) or start >= len(frame):
        raise ValueError("Choose a row in the table.")
    return json.dumps(window_data(frame, formulas, session.get("removed_outliers"), start), ensure_ascii=False).encode()


def window_data(frame, formulas, removed, start):
    from figurecheck.web.app import _next_row_index
    rows = frame.iloc[start:start + PAGE]
    return {
        "nextRow": str(_next_row_index(frame, removed)),
        "start": start,
        "ids": rows.index.map(str).tolist(),
        "cells": [["" if pd.isna(x) else str(x) for x in line] for line in rows.itertuples(index=False, name=None)],
        "formulas": [[i, j, f] for i, key in enumerate(rows.index)
                     for j, col in enumerate(rows.columns) if (f := formulas.get((str(key), col)))],
    }


def _value(text):
    if text.startswith("'"):
        return text[1:]
    if not text:
        return np.nan
    if re.fullmatch(r"[+-]?\d+", text):
        if len(text) > 16 or abs(int(text)) > 2**53 - 1:
            return text
        return int(text)
    try:
        value = float(text)
    except ValueError:
        return text
    return value if math.isfinite(value) else text


def _set_values(frame, values):
    """Replace only touched columns. Avoid coercing untouched IDs through a float dtype."""
    for col, changes in values.items():
        series = frame.iloc[:, col].astype(object)
        for pos, value in changes.items():
            series.iat[pos] = value
        column = series.infer_objects()
        if column.dtype.kind == "f" and any(
            isinstance(v, (int, np.integer)) and abs(int(v)) > 2**53 - 1 for v in series
        ):
            column = series
        frame.isetitem(col, column)


def recalculate(frame, formulas):
    if not formulas:
        return {}
    keys = {key for key, _ in formulas}
    positions = {str(key): i for i, key in enumerate(frame.index) if str(key) in keys}
    known = {(positions[key], frame.columns.get_loc(col)): formula
             for (key, col), formula in formulas.items() if key in positions and col in frame}
    results = formula_values(frame, known, visible=(max(PAGE, len(frame)), max(8, len(frame.columns))))
    changes = {}
    for (row, col), value in results.items():
        changes.setdefault(col, {})[row] = np.nan if value == "" else value
    _set_values(frame, changes)
    return results


def with_rows(frame, ids):
    """Fill new rows with missing values without casting large integer identifiers to floats."""
    result = frame.copy()
    for col in frame:
        if frame[col].dtype.kind in "iu":
            result[col] = frame[col].astype("UInt64" if frame[col].dtype.kind == "u" else "Int64")
    return result.reindex(ids)


def update(frame, formulas, request, next_id):
    """Validate an edit, then calculate its dependents before publishing any changes."""
    if not isinstance(request, dict):
        raise ValueError("Choose a range to edit.")
    _check(request.get("version"), frame, formulas)
    start, height, names, edits = (request.get(k) for k in ("start", "height", "columns", "cells"))
    n, width = frame.shape
    if (not _integer(start) or not _integer(height) or not 1 <= height <= MAX_BLOCK_ROWS or start > n
            or not isinstance(names, list) or len(names) < width or len(names) > max(width, 1024)
            or not all(isinstance(name, str) for name in names) or not isinstance(edits, list)
            or len(edits) > max(MAX_CELLS, width * PAGE)):
        raise ValueError("Choose a smaller range or import the complete file.")
    end = start + height
    if (max(n, end) * len(names) - frame.size) > max(MAX_CELLS, n):
        raise ValueError("Too many new cells. Add one column at a time or import the complete file.")
    names = [s.strip() for s in names]
    taken = set(names)
    for col in range(width, len(names)):
        if not names[col]:
            base = "Column " + spreadsheet_column_name(col)
            name = base
            suffix = 2
            while name in taken:
                name = f"{base} {suffix}"
                suffix += 1
            taken.add(name)
            names[col] = name
    if any(not name for name in names) or len(set(names)) != len(names):
        raise ValueError("Give each used column a different, nonempty name.")
    renamed = {key: name for key, name in zip(frame.columns, names) if key != name}
    if end > n:
        ids = range(next_id, next_id + end - n)
        result = with_rows(frame, [*frame.index, *(map(str, ids) if n and isinstance(frame.index[0], str) else ids)])
    else:
        result = frame.copy()
    result.columns = names[:width]
    if len(names) > width:
        result = result.reindex(columns=names)
    approved = {(row, renamed.get(col, col)): expr for (row, col), expr in formulas.items()}
    changes, seen = {}, set()
    for entry in edits:
        if not isinstance(entry, list) or len(entry) != 3:
            raise ValueError("Check the edited cells.")
        row, col, text = entry
        if (not _integer(row) or not start <= row < end or not _integer(col) or col >= len(names)
                or not isinstance(text, str) or (row, col) in seen):
            raise ValueError("A cell is outside this selection. The table was not changed.")
        seen.add((row, col))
        key = str(result.index[row]), names[col]
        text = text.strip()
        if text.startswith("="):
            approved[key] = text
        else:
            approved.pop(key, None)
            changes.setdefault(col, {})[row] = _value(text)
    _set_values(result, changes)
    # A rename or an empty save is not a calculation. Keep the last random draw.
    if edits or end > n or len(names) > width:
        recalculate(result, approved)
    return result, renamed, approved

def move_outliers(session, keys, *, restoring):
    """Formulas of temporarily removed rows use the original order, active formulas use the grid."""
    from figurecheck.core.formula_references import remap_rows

    with WRITE_LOCK:
        frame = session["df"]
        removed = session.get("removed_outliers")
        if not isinstance(removed, pd.DataFrame):
            removed = frame.iloc[:0]
        source = removed if restoring else frame
        mask = source.index.map(str).isin(keys) if keys is not None else np.ones(len(source), dtype=bool)
        moved = source.loc[mask]
        if moved.empty:
            return 0
        if not restoring and len(moved) == len(frame):
            raise ValueError("Keep at least one row in the table. You can exclude points from the fit instead.")
        original = list(frame.index.map(str))
        # Older version 2 projects used ascending row IDs for restored measurements.
        order = session.get("row_order")
        if not order:
            if removed.empty:
                order = original
            else:
                combined = frame.index.append(removed.index)
                try:
                    combined = combined.sort_values()
                except TypeError:
                    pass
                order = list(combined.map(str))
        else:
            known = set(order)
            order = [*order, *(key for key in original if key not in known)]
        if restoring:
            result = pd.concat([frame, moved])
            available = dict(zip(result.index.map(str), result.index))
            result = result.loc[[available[k] for k in order if k in available]].copy()
            hidden = source.loc[~mask].copy()
        else:
            result = frame.loc[~mask].copy()
            hidden = moved.copy() if removed.empty else pd.concat([removed, moved])
        before, after = set(original), {str(key): n for n, key in enumerate(result.index)}
        complete = {key:n for n, key in enumerate(order)}
        if len(complete) != len(frame) + len(removed) or len(result)+len(hidden) != len(complete):
            raise ValueError("The table changed. Reopen your project to restore these points.")
        formulas = {}
        for cell, value in session.get("table_formulas", {}).items():
            row, _ = cell
            formulas[cell] = remap_rows(value, original if row in before else order,
                                        after if row in after else complete) if row in before or row in after else value
        recalculate(result, formulas)
        session.update(df=result, removed_outliers=hidden, table_formulas=formulas)
        if hidden.empty:
            session.pop("row_order", None)
        else:
            session["row_order"] = order
        session.pop("agent_columns", None)
        session.pop("_sheet_history", None)
        workflow.record(session, "Restored rows" if restoring else "Removed rows", ", ".join(moved.index.map(str)), "removal")
        return len(moved)
