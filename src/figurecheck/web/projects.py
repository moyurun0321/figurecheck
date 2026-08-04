from __future__ import annotations

from base64 import b64decode, b64encode
from binascii import Error as Base64Error
from datetime import UTC, datetime
from io import StringIO
from typing import Any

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
    return {
        "schema_version": PROJECT_SCHEMA_VERSION,
        "figurecheck_version": __version__,
        "saved_at": datetime.now(UTC).isoformat(),
        "name": filename.rsplit(".", 1)[0] or "Untitled graph",
        "filename": filename,
        "table_json": df.to_json(
            orient="table",
            date_format="iso",
            force_ascii=False,
            default_handler=str,
        ),
        "table_formulas": formulas,
        "query": _saved_query(query),
        "reference_png": b64encode(reference).decode("ascii") if reference else None,
    }


def restore_web_project(
    payload: object,
) -> tuple[
    pd.DataFrame,
    str,
    dict[tuple[str, str], str],
    bytes | None,
    dict[str, list[str]],
]:
    if not isinstance(payload, dict):
        raise ValueError("That saved project is not a valid FigureCheck project.")
    if payload.get("schema_version") != PROJECT_SCHEMA_VERSION:
        raise ValueError("That saved project uses an unsupported format.")

    table_json = payload.get("table_json")
    if not isinstance(table_json, str) or not table_json.strip():
        raise ValueError("The saved project does not contain a data table.")
    try:
        df = pd.read_json(StringIO(table_json), orient="table")
    except (TypeError, ValueError) as exc:
        raise ValueError("The saved project's data table could not be read.") from exc
    if not len(df.columns):
        raise ValueError("The saved project has no data columns.")

    filename = str(payload.get("filename") or "Restored table")[:255]
    formulas: dict[tuple[str, str], str] = {}
    for item in payload.get("table_formulas", []) or []:
        if not isinstance(item, dict):
            continue
        row = str(item.get("row", ""))
        column = str(item.get("column", ""))
        formula = str(item.get("formula", ""))
        if row in {str(index) for index in df.index} and column in df.columns and formula.startswith("="):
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
    return df, filename, formulas, reference, query
