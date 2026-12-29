"""Whole-sheet actions. Graphs track column names and stable row IDs, not screen positions."""

from __future__ import annotations

from collections import OrderedDict
import json
from uuid import uuid4

import numpy as np
import pandas as pd

from figurecheck.core.formula_references import adjust
from figurecheck.core.formulas import spreadsheet_cell_name, spreadsheet_column_name
from figurecheck.core.sheet_functions import SpreadsheetFormulaError
from figurecheck.web import figures, sheet, workflow


def _used_columns(session, query):
    views = [item["query"] for item in figures.snapshot(session, query).values()]
    views.append(session.get("table_views", {}).get("", {}))
    for view in views:
        if workflow.key(view):
            continue
        for key, values in view.items():
            if key.endswith(("_col", "_cols", "err_upper")) or key.startswith(("yerr_for:", "yerr_plus:")):
                yield from values
    for item in session.get("analyses", {}).values():
        if not item.get("parent"):
            recipe = item["recipe"]
            for key in ("x", "y", "target"):
                yield recipe.get(key)
            yield from recipe.get("trials", [])


def _protect(session, query, frame, updated):
    deleted = set(frame) - set(updated)
    if deleted and deleted.intersection(_used_columns(session, query)):
        raise ValueError("A column is still in use. Change the figure or linked calculation before removing it.")
    if len(updated) < len(frame):
        from figurecheck.web.app import _sheet_rows
        missing = set(frame.index.difference(updated.index).map(str))
        views = [f["query"] for f in figures.snapshot(session, query).values()]
        for view in views:
            if workflow.key(view):
                continue
            if (missing.intersection(view.get("excluded_fit_rows", []))
                    or any(missing.intersection(_sheet_rows(view, key)) for key in ("plot_rows", "marked_rows"))):
                raise ValueError("Remove the highlight, selection or fit exclusion on those rows before deleting them.")
        for item in session.get("analyses", {}).values():
            if not item["parent"] and missing.intersection(item["recipe"].get("rows", [])):
                raise ValueError("A linked calculation uses those rows. Keep the source measurements.")
    hidden = session.get("removed_outliers")
    if hidden is not None and not hidden.empty:
        if deleted and hidden.reindex(columns=list(deleted)).notna().any().any():
            raise ValueError("This column holds removed measurements. Restore those rows first.")
        if not updated.index.equals(frame.index):
            raise ValueError("Restore the removed outliers before rearranging rows so their positions stay correct.")


def _sort(frame, index, reverse):
    # Stable ties and blanks last. Always move the entire row, including its ID.
    values = frame.iloc[:, index]
    blanks = values.isna() | (values.astype(str).str.strip() == "")
    filled = values[~blanks]
    if filled.empty:
        raise ValueError("Choose a column containing values to sort.")
    order = pd.to_numeric(filled, errors="coerce")
    if order.isna().any():
        order = filled.astype(str).str.casefold()
    ids = order.sort_values(ascending=not reverse, kind="stable").index.append(values[blanks].index)
    return frame.loc[ids].copy()


def _reshape(frame, session, action, index, count):
    from figurecheck.web.app import _next_row_index, _unique_column_name

    columns = action.endswith("column")
    size = frame.shape[int(columns)]
    adding = action.startswith("insert")
    if (not sheet._integer(index) or not sheet._integer(count) or not 1 <= count <= sheet.PAGE
            or (index > size if adding else index + count > size)):
        raise ValueError("Choose adjacent rows or columns in the table.")
    if adding:
        if count * frame.shape[int(not columns)] > max(sheet.MAX_CELLS, len(frame)):
            raise ValueError("Insert fewer rows or columns at once.")
        if columns:
            if size + count > 1024:
                raise ValueError("This table is too wide for another column.")
            result = frame.copy()
            for pos in range(index, index + count):
                name = _unique_column_name(result, "Column " + spreadsheet_column_name(pos))
                result.insert(pos, name, np.nan)
            return result
        start = _next_row_index(frame, session.get("removed_outliers"))
        keys = list(range(start, start + count))
        if isinstance(frame.index[0], str):
            keys = list(map(str, keys))
        return sheet.with_rows(frame, [*frame.index[:index], *keys, *frame.index[index:]])
    if size - count < (2 if columns else 1):
        raise ValueError("Keep at least one row and two columns. Use Clear contents to empty cells instead.")
    if columns:
        return frame.drop(columns=frame.columns[index:index+count])
    return frame.drop(index=frame.index[index:index+count])


def _formulas(original, result, formulas, action, index, count):
    if not formulas:
        return {}
    positions = {str(key): i for i, key in enumerate(original.index)}
    current = {str(key): i for i, key in enumerate(result.index)}
    axis = "column" if action.endswith("column") else "row"
    changed = {}
    for (key, column), value in formulas.items():
        if column not in result or (key in positions and key not in current):
            continue
        try:
            if action.startswith("sort"):
                value = adjust(value, "row", 0, current[key] - positions[key], moving=True)
            else:
                value = adjust(value, axis, index, count, removed=action.startswith("delete"))
        except SpreadsheetFormulaError as exc:
            cell = spreadsheet_cell_name(positions.get(key, 0), original.columns.get_loc(column))
            raise ValueError(f"{cell}: {exc} Edit the formula first. Nothing changed.") from exc
        changed[key, column] = value
    sheet.recalculate(result, changed)
    return changed


def _find(frame, formulas, payload):
    term = payload.get("text")
    if not isinstance(term, str) or not term.strip() or len(term) > 256:
        raise ValueError("Enter text, a number or part of a formula.")
    term = term.strip().casefold()
    current = payload.get("position")
    reverse = payload.get("previous") is True
    if not sheet._integer(current):
        raise ValueError("Choose a starting cell.")
    # Keep the result bounded even if a very common digit matches every cell.
    count, candidate, distance = 0, None, frame.size + 1
    width = frame.shape[1]
    by_column = {}
    for (row, col), expr in formulas.items():
        if term in expr.casefold():
            by_column.setdefault(col, set()).add(row)
    for c, name in enumerate(frame):
        hit = frame[name].astype("string").str.casefold().str.contains(term, regex=False, na=False)
        if name in by_column:
            hit |= frame.index.map(str).isin(by_column[name])
        matches = np.flatnonzero(hit.to_numpy(dtype=bool)) * width + c
        count += len(matches)
        if len(matches):
            offsets = ((current - matches) if reverse else (matches - current)) % frame.size
            offsets[offsets == 0] = frame.size
            i = offsets.argmin()
            if offsets[i] < distance:
                candidate, distance = int(matches[i]), offsets[i]
    return json.dumps({"count": count, "match": divmod(candidate, width) if candidate is not None else None}).encode()


def _snapshot(frame, formulas):
    size = int(frame.memory_usage(index=True, deep=True).sum()) + sum(160 + 4 * len(x) for x in formulas.values())
    if size > 8_000_000:
        raise ValueError("This table is too large to keep an Undo copy for this operation. Use a smaller table.")
    return frame, formulas, size


def _use_headers(session, query, source, formulas):
    if len(source) < 2:
        raise ValueError("Keep at least one row of data below the headings.")
    if any(row == str(source.index[0]) for row, _ in formulas):
        raise ValueError("The first row contains a formula. Use plain text for column names.")
    values = ["" if pd.isna(value) else str(value).strip() for value in source.iloc[0]]
    if not any(values) or pd.to_numeric(pd.Series(values), errors="coerce").notna().any():
        raise ValueError("Use text headings in the first row, not measurements.")
    names = [value or name for value, name in zip(values, source)]
    if len(set(names)) < len(names):
        raise ValueError("Two headings match. Give them different names in row 1 first.")
    # Delete by row ID before changing the column keys, so linked data and formulas
    # receive the same protections as a normal structural edit.
    result = source.iloc[1:].copy().infer_objects()
    _protect(session, query, source, result)
    updated = _formulas(source, result, formulas, "delete-row", 0, 1)
    rename = dict(zip(source, names))
    result.columns = names
    return result, {(row, rename[col]): value for (row, col), value in updated.items()}


def request(session, query, payload):
    """Keep a bounded history for structural changes; normal cell undo stays in the editor."""
    from figurecheck.web.app import _column_info

    workflow.editable(query)
    with sheet.WRITE_LOCK:
        source, formulas = session["df"], session.get("table_formulas", {})
        sheet._check(payload.get("version"), source, formulas)
        action = payload.get("operation")
        if action == "find":
            return _find(source, formulas, payload)
        before = _snapshot(source, formulas)
        history = session.setdefault("_sheet_history", OrderedDict())
        if action == "restore":
            token = payload.get("receipt")
            entry = history.get(token) if isinstance(token, str) else None
            if not entry or payload["version"] != entry[0]:
                raise ValueError("This Undo no longer matches your table. No cells were changed.")
            result, updated, _ = entry[1]
            # Restoring a header change puts a row back and renames columns in place.
            _protect(session, query, source, result.set_axis(source.columns, axis=1)
                     if len(source.columns) == len(result.columns) else result)
        elif action == "use-headers":
            result, updated = _use_headers(session, query, source, formulas)
        elif action == "recalculate":
            if not formulas:
                return b'{"unchanged":true}'
            result, updated = source.copy(), formulas
            sheet.recalculate(result, updated)
            if result.equals(source):
                return b'{"unchanged":true}'
        else:
            index, count = payload.get("index"), payload.get("count", 1)
            if action in ("sort-up", "sort-down"):
                if not sheet._integer(index) or index >= len(source.columns):
                    raise ValueError("Select a column to sort.")
                result = _sort(source, index, action == "sort-down")
                if result.index.equals(source.index):
                    return b'{"unchanged":true}'
            elif action in ("insert-row", "delete-row", "insert-column", "delete-column"):
                result = _reshape(source, session, action, index, count)
            else:
                raise ValueError("Choose a spreadsheet action.")
            _protect(session, query, source, result)
            updated = _formulas(source, result, formulas, action, index, count)
        version = sheet.version(result, updated)
        receipt = uuid4().hex
        response = sheet.window_data(result, updated, session.get("removed_outliers"),
                                     min(max(int(payload.get("start", 0)), 0), len(result) - 1))
        renames = ({a: b for a, b in zip(source, result) if a != b}
                   if len(source.columns) == len(result.columns) else {})
        response.update(**_column_info(result), rows=len(result), renames=renames,
                        receipt=receipt, version=version, has_data=bool(result.notna().any().any()))
        body = json.dumps(response, ensure_ascii=False).encode()
        if session["df"] is not source:
            raise ValueError("The table changed. Reopen the project and try again.")
        if action == "restore":
            history.pop(token)
        history[receipt] = version, before
        while len(history) > 12 or sum(item[1][2] for item in history.values()) > 8_000_000:
            history.popitem(last=False)
        workflow.update_columns(session, renames, result.columns)
        session.update(df=result, table_formulas=updated)
        session.pop("agent_columns", None)
        workflow.record(session, "Spreadsheet " + action.replace("-", " "), f"{len(result)} rows · {len(result.columns)} columns · {version[:12]}", "table")
        return body
