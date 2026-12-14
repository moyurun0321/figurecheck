from __future__ import annotations

from base64 import b64decode, b64encode
from collections import OrderedDict
from binascii import Error as Base64Error
from datetime import UTC, date, datetime
from hashlib import sha256
from hmac import compare_digest
from io import StringIO
from threading import Lock
from typing import Any
import json
import uuid

import numpy as np
import pandas as pd

from figurecheck import __version__


PROJECT_SCHEMA_VERSION = 2
PROJECT_QUERY_EXCLUSIONS = {
    "new_column", "preview", "practice_operation", "plot_state", "project_open", "table_error",
    "append_calculation", "undo_calculation", "source_stamp", "outlier_action", "restore_outlier_rows",
    "restore_fit_rows", "suggested_outlier_rows", "generated_by", "from_image",
    "selected_outlier_rows",
    "sid",
    "table_action", "sheet_patch", "sheet_start", "sheet_height",
    "table_cell",
    "table_column",
    "table_row_position",
}


def _portable_scalar(value):
    if value is pd.NA or value is None or value is pd.NaT:
        return None
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        if np.isnan(value):
            return None
        return {"infinity": 1 if value > 0 else -1}
    if isinstance(value, (datetime, date)):
        return {"date": value.isoformat()}
    if isinstance(value, (str, int, bool, float)):
        return value
    return str(value)


def _frame_json(df: pd.DataFrame) -> str:
    """Store a string inside the project so browser JSON never rounds identifiers or floats."""
    def pack(column):
        kind = column.dtype.kind
        data = column.tolist()
        if kind in "iub" and not column.hasnans:
            return {"type": str(column.dtype), "values": data}
        if kind == "f" and np.isfinite(column.to_numpy(dtype=float, na_value=np.nan)).all():
            return {"type": str(column.dtype), "values": data}
        return {"type": str(column.dtype), "values": [_portable_scalar(v) for v in data]}

    return json.dumps({
        "columns": list(map(str, df.columns)), "index": pack(df.index),
        "data": [pack(df[c]) for c in df.columns],
    }, separators=(",", ":"), ensure_ascii=False, allow_nan=False, default=_portable_scalar)


_encoded_frames = OrderedDict()
_cache_lock = Lock()
_CACHE_LIMIT = 24 * 1024 * 1024


def _stored_frame(frame):
    """Reuse expensive numeric conversions, with a bounded cache and a content check."""
    if frame.size < 4000 or not frame.columns.is_unique:
        return _frame_json(frame)
    digest = sha256(repr(list(frame.columns)).encode())
    for column in (frame.index, *(frame[c] for c in frame)):
        if not isinstance(column.dtype, np.dtype) or column.dtype.kind not in "ifub":
            return _frame_json(frame)
        digest.update(f"{column.dtype.str}:{len(column)}:".encode())
        digest.update(np.ascontiguousarray(column.to_numpy()))
    key = digest.digest()
    with _cache_lock:
        saved = _encoded_frames.get(key)
        if saved is not None:
            _encoded_frames.move_to_end(key)
            return saved
    text = _frame_json(frame)
    # Count actual string memory (some headings require multi-byte Unicode).
    size = text.__sizeof__()
    if size <= _CACHE_LIMIT:
        with _cache_lock:
            while _encoded_frames and (len(_encoded_frames) >= 16 or
                    sum(entry.__sizeof__() for entry in _encoded_frames.values()) + size > _CACHE_LIMIT):
                _encoded_frames.popitem(last=False)
            _encoded_frames[key] = text
    return text


def _unpack_column(column):
    if not isinstance(column, dict) or not isinstance(column.get("values"), list):
        raise ValueError("Invalid saved column.")
    values = column["values"]
    dtype = column.get("type")
    for i, value in enumerate(values):
        if isinstance(value, dict) and set(value) == {"date"} and isinstance(value["date"], str):
            values[i] = pd.Timestamp(value["date"])
        elif isinstance(value, dict) and set(value) == {"infinity"} and value["infinity"] in (1, -1):
            values[i] = np.inf * value["infinity"]
        elif not (value is None or isinstance(value, (str, int, float, bool))):
            raise ValueError("Unsupported cell type.")
    # Never use an arbitrary dtype or decoder supplied by a file.
    if dtype in ("int64", "uint64", "int32", "uint32", "int16", "uint16", "int8", "uint8",
                 "Int64", "UInt64", "float64", "float32", "Float64", "Float32", "bool", "boolean",
                 "string", "str", "object", "datetime64[ns]", "datetime64[us]", "datetime64[ms]"):
        return pd.Series(values, dtype=dtype)
    return pd.Series(values) if values else pd.Series(dtype=object)


def _read_frame(text: str, version: int) -> pd.DataFrame:
    if version == 1:
        frame = pd.read_json(StringIO(text), orient="table", precise_float=True)
    else:
        obj = json.loads(text)
        if not isinstance(obj, dict) or not isinstance(obj.get("data"), list):
            raise ValueError("Invalid saved table.")
        names = obj["columns"]
        if not isinstance(names, list) or not all(isinstance(c, str) for c in names):
            raise ValueError("Invalid column names.")
        if len(names) != len(obj["data"]) or len(set(names)) != len(names):
            raise ValueError("Missing or repeated columns.")
        index = _unpack_column(obj["index"])
        columns = {k: _unpack_column(c) for k, c in zip(names, obj["data"], strict=True)}
        if any(len(column) != len(index) for column in columns.values()):
            raise ValueError("Inconsistent column lengths.")
        frame = pd.DataFrame(columns)
        frame.index = pd.Index(index)
    if not frame.columns.is_unique or not frame.index.map(str).is_unique or frame.index.hasnans:
        raise ValueError("The column names and row IDs must be unique.")
    return frame


def _project_digest(payload: dict[str, Any]) -> str:
    protected = {key: value for key, value in payload.items() if key != "integrity"}
    canonical = json.dumps(
        protected,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return sha256(canonical).hexdigest()


def _valid_project_id(value: object) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return str(uuid.uuid4())


def _saved_query(query: dict[str, list[str]]) -> dict[str, list[str]]:
    return {
        str(key): [str(value) for value in values]
        for key, values in query.items()
        if key not in PROJECT_QUERY_EXCLUSIONS
    }


def serialize_web_project(
    session: dict[str, Any],
    query: dict[str, list[str]],
    *,
    copy_name: str = "",
) -> dict[str, Any]:
    from figurecheck.web.figures import snapshot
    df = session["df"]
    filename = str(session.get("filename") or "Untitled table")
    formulas = [
        {"row": row, "column": column, "formula": formula}
        for (row, column), formula in session.get("table_formulas", {}).items()
    ]
    reference = session.get("reference")
    removed = session.get("removed_outliers")
    if not isinstance(removed, pd.DataFrame):
        removed = pd.DataFrame(columns=df.columns)
    project_id = _valid_project_id(session.get("project_id"))
    session["project_id"] = project_id
    name = session.get("project_name") or filename.rsplit(".", 1)[0] or "Untitled graph"
    if copy_name and copy_name.isprintable():
        name = copy_name[:120]
    payload = {
        "schema_version": PROJECT_SCHEMA_VERSION,
        "figurecheck_version": __version__,
        "project_id": project_id,
        "saved_at": datetime.now(UTC).isoformat(),
        "name": name,
        "filename": filename,
        "table_json": _stored_frame(df),
        "removed_outliers_json": _stored_frame(removed),
        "table_formulas": formulas,
        "query": _saved_query(query),
        "figures": snapshot(session, query),
        "analysis_history": list(session.get("analysis_history", [])),
        "analyses": session.get("analyses", {}),
        "table_views": session.get("table_views", {}),
        "reference_png": b64encode(reference).decode("ascii") if reference else None,
    }
    if session.get("row_order") and not removed.empty:
        order = session["row_order"]
        known = set(order)
        payload["row_order"] = [*order, *(key for key in df.index.map(str) if key not in known)]
    if session.get("data_origin"):
        payload["data_origin"] = session["data_origin"]
    payload["integrity"] = {"algorithm": "sha256", "digest": _project_digest(payload)}
    return payload


def restore_web_project(
    payload: object,
) -> tuple[
    pd.DataFrame,
    str,
    dict[tuple[str, str], str],
    bytes | None,
    dict[str, list[str]],
    pd.DataFrame,
]:
    if not isinstance(payload, dict):
        raise ValueError("That saved project is not a valid FigureCheck project.")
    schema_version = payload.get("schema_version")
    if type(schema_version) is not int or not 1 <= schema_version <= PROJECT_SCHEMA_VERSION:
        raise ValueError("That saved project uses an unsupported format.")

    integrity = payload.get("integrity")
    if integrity is not None or schema_version >= 2:
        if (
            not isinstance(integrity, dict)
            or integrity.get("algorithm") != "sha256"
            or not isinstance(integrity.get("digest"), str)
            or not integrity["digest"].isascii()
            or not compare_digest(integrity["digest"], _project_digest(payload))
        ):
            raise ValueError("The saved project failed its integrity check. Open an earlier recovery copy.")

    table_json = payload.get("table_json")
    if not isinstance(table_json, str) or not table_json.strip():
        raise ValueError("The saved project does not contain a data table.")
    try:
        df = _read_frame(table_json, schema_version)
    except (KeyError, TypeError, ValueError, OverflowError, IndexError, RecursionError) as exc:
        raise ValueError("The saved project's data table could not be read.") from exc
    if not len(df.columns):
        raise ValueError("The saved project has no data columns.")

    removed = pd.DataFrame(columns=df.columns)
    removed_json = payload.get("removed_outliers_json")
    if isinstance(removed_json, str) and removed_json.strip():
        try:
            removed = _read_frame(removed_json, schema_version)
        except (KeyError, TypeError, ValueError, OverflowError, IndexError, RecursionError) as exc:
            raise ValueError("The saved project's removed-outlier history could not be read.") from exc
        if list(removed.columns) != list(df.columns):
            raise ValueError("The saved project's removed-outlier columns do not match its data table.")

    if not removed.empty and df.index.map(str).isin(removed.index.map(str)).any():
        raise ValueError("Removed and active rows share row IDs. Use a different recovery copy.")
    filename = str(payload.get("filename") or "Restored table")[:255]
    formulas: dict[tuple[str, str], str] = {}
    valid_row_labels = {str(index) for index in df.index} | {str(index) for index in removed.index}
    for item in payload.get("table_formulas", []) or []:
        if not isinstance(item, dict):
            continue
        row = str(item.get("row", ""))
        column = str(item.get("column", ""))
        formula = str(item.get("formula", ""))
        if row in valid_row_labels and column in df.columns and formula.startswith("="):
            formulas[(row, column)] = formula

    reference: bytes | None = None
    encoded_reference = payload.get("reference_png")
    if encoded_reference:
        if not isinstance(encoded_reference, str):
            raise ValueError("The saved reference graph is invalid.")
        try:
            reference = b64decode(encoded_reference, validate=True)
        except (Base64Error, ValueError) as exc:
            raise ValueError("The saved reference graph is invalid.") from exc

    raw_query = payload.get("query", {})
    query = (
        {
            str(key): [str(value) for value in values]
            for key, values in raw_query.items()
            if key not in PROJECT_QUERY_EXCLUSIONS and isinstance(values, list)
        }
        if isinstance(raw_query, dict)
        else {}
    )
    return df, filename, formulas, reference, query, removed
