from __future__ import annotations

from base64 import b64decode, b64encode
from binascii import Error as Base64Error
from datetime import UTC, datetime
from hashlib import sha256
from hmac import compare_digest
from io import StringIO
from typing import Any
import json
import uuid

import pandas as pd

from figurecheck import __version__


PROJECT_SCHEMA_VERSION = 1
PROJECT_QUERY_EXCLUSIONS = {
    "new_column",
    "selected_outlier_rows",
    "sid",
    "table_action",
    "table_cell",
    "table_column",
    "table_error",
    "table_row_position",
}


def _frame_json(df: pd.DataFrame) -> str:
    return df.to_json(
        orient="table",
        date_format="iso",
        force_ascii=False,
        default_handler=str,
    )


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
) -> dict[str, Any]:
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
    payload = {
        "schema_version": PROJECT_SCHEMA_VERSION,
        "figurecheck_version": __version__,
        "project_id": project_id,
        "saved_at": datetime.now(UTC).isoformat(),
        "name": filename.rsplit(".", 1)[0] or "Untitled graph",
        "filename": filename,
        "table_json": _frame_json(df),
        "removed_outliers_json": _frame_json(removed),
        "table_formulas": formulas,
        "query": _saved_query(query),
        "analysis_history": list(session.get("analysis_history", [])),
        "analyses": session.get("analyses", {}),
        "table_views": session.get("table_views", {}),
        "reference_png": b64encode(reference).decode("ascii") if reference else None,
    }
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
    if not isinstance(schema_version, int) or not 1 <= schema_version <= PROJECT_SCHEMA_VERSION:
        raise ValueError("That saved project uses an unsupported format.")

    integrity = payload.get("integrity")
    if integrity is not None:
        if (
            not isinstance(integrity, dict)
            or integrity.get("algorithm") != "sha256"
            or not isinstance(integrity.get("digest"), str)
            or not compare_digest(integrity["digest"], _project_digest(payload))
        ):
            raise ValueError("The saved project failed its integrity check. Open an earlier recovery copy.")

    table_json = payload.get("table_json")
    if not isinstance(table_json, str) or not table_json.strip():
        raise ValueError("The saved project does not contain a data table.")
    try:
        df = pd.read_json(StringIO(table_json), orient="table")
    except (TypeError, ValueError) as exc:
        raise ValueError("The saved project's data table could not be read.") from exc
    if not len(df.columns):
        raise ValueError("The saved project has no data columns.")

    removed = pd.DataFrame(columns=df.columns)
    removed_json = payload.get("removed_outliers_json")
    if isinstance(removed_json, str) and removed_json.strip():
        try:
            removed = pd.read_json(StringIO(removed_json), orient="table")
        except (TypeError, ValueError) as exc:
            raise ValueError("The saved project's removed-outlier history could not be read.") from exc
        if list(removed.columns) != list(df.columns):
            raise ValueError("The saved project's removed-outlier columns do not match its data table.")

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
