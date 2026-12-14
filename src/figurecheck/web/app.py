from __future__ import annotations

from base64 import b64encode
from dataclasses import dataclass, replace
from email.parser import BytesParser
from email.policy import default
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO, StringIO
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlencode, urlparse
import argparse
import csv
import json
import os
import textwrap
import uuid
import webbrowser

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg

from figurecheck import __build_timestamp__, __version__
from figurecheck.core import series_fits
from figurecheck.web import ai_access, help_chat, help_graph, research_data, sheet as grid
from figurecheck.web.agent import PUBLICATION_SETTINGS
from figurecheck.web import releases, home, transparency, inspect_plot, feedback, research, workflow, figures
from figurecheck.web.calculated import derive
from figurecheck.core.classification_study import benjamini_hochberg, compare_series_distributions
from figurecheck.core.comparison import CANDIDATES, study
from figurecheck.core.data import (
    AXIS_OPERATIONS,
    AXIS_TRANSFORMS,
    COMBINED_GROUP_COL,
    COMBINED_ROW_LABEL_COL,
    COMBINED_X_COL,
    COMBINED_Y_COL,
    blank_data_table,
    clean_combined_xy,
    error_arrays,
    included_fit_rows,
    guess_label,
    normalize_edited_table,
    numeric_columns,
    read_delimited,
    read_excel_workbook,
    y_series_columns,
)
from figurecheck.core.fitting import fit_series
from figurecheck.core.formulas import SpreadsheetFormulaError, evaluate_spreadsheet_formulas
from figurecheck.core.sheet_functions import FUNCTIONS
from figurecheck.core.inference import infer_figure_spec
from figurecheck.core.models import FIT_MODELS, FigureSpec
from figurecheck.core.overfitting import assess_fit_overfitting
from figurecheck.core.plotting import create_figure
from figurecheck.core.reviewer import review_figure
from figurecheck.core.statistics import (
    GradientUncertainty,
    compare_paired_t_test,
    describe_xy,
    detect_xy_outliers,
    gradient_uncertainty,
)
from figurecheck.desktop.translations import LANGUAGES, translate
from figurecheck.web.lessons import MEDIA_PATH, media_response, video_shelf
from figurecheck.web.labs import LABS, PRACTICE, analysis_example, calculate_lab, example_sheet, lab_csv, measurements
from figurecheck.web.seo import robots_txt, sitemap_xml
from figurecheck.web.science_guides import (
    render_about_page,
    render_science_guide,
    render_science_index,
)
from figurecheck.web.tutorials import (
    load_example_image,
    render_tutorial_index,
    render_tutorial_page,
    tutorial_practice,
    tutorial_tour_steps,
)
from figurecheck.web.tools import render_tool_page, render_tools_index
from figurecheck.web.ui import brand_row, build_label, load_favicon_png, page, site_header
from figurecheck.web.appearance import load_glass_asset
from figurecheck.web.projects import restore_web_project, serialize_web_project

WEB_VERSION = __version__
BUILD_TIMESTAMP = __build_timestamp__

SESSIONS: dict[str, dict[str, Any]] = {}

GRAPH_TYPES = ("Scatter", "Line", "Error bar")
OUTLIER_METHODS = (
    "Residual 1.5 IQR",
    "Residual 3 z-score",
    "Mahalanobis 97.5%",
    "Cook's distance",
)
EXPORT_FORMATS = ("PNG", "JPEG", "SVG", "PDF")
THEMES = ("System", "Light", "Dark")
WORKSPACE_MODES = ("Simple", "Pro")
LEGEND_LOCATIONS = (
    "best",
    "upper right",
    "upper left",
    "lower left",
    "lower right",
    "center right",
    "center left",
    "upper center",
    "lower center",
)
DEFAULT_MAX_UPLOAD_MB = 25
TABLE_PREVIEW_ROWS = grid.PAGE
TABLE_GROWTH_CELLS = grid.MAX_CELLS


def _max_upload_bytes() -> int:
    try:
        configured_mb = int(os.getenv("FIGURECHECK_MAX_UPLOAD_MB", DEFAULT_MAX_UPLOAD_MB))
    except ValueError:
        configured_mb = DEFAULT_MAX_UPLOAD_MB
    return min(max(configured_mb, 1), 200) * 1024 * 1024


def _max_project_bytes() -> int:
    default_mb = max(64, (_max_upload_bytes() // (1024 * 1024)) * 4)
    try:
        configured_mb = int(os.getenv("FIGURECHECK_MAX_PROJECT_MB", default_mb))
    except ValueError:
        configured_mb = default_mb
    return min(max(configured_mb, 8), 200) * 1024 * 1024


def _windows_download_url() -> str:
    configured = os.getenv("FIGURECHECK_WINDOWS_DOWNLOAD_URL", "").strip()
    parsed = urlparse(configured)
    if parsed.scheme != "https" or not parsed.netloc:
        return ""
    return configured


@dataclass(frozen=True)
class WebSettings:
    workspace_mode: str = "Simple"
    theme: str = "System"
    language: str = "English"
    ui_scale: int = 100
    export_format: str = "PNG"
    export_dpi: int = 100
    jpeg_quality: int = 95
    active_tab: str = "data"
    stats_trend: str = "Linear trend"
    study_series_a: str = ""
    study_series_b: str = ""
    paired_data: bool = False


@dataclass(frozen=True)
class SeriesChoice:
    token: str
    label: str
    y_col: str
    group: str | None


@dataclass(frozen=True)
class AxisRangeLimits:
    domain_min: float
    domain_max: float
    view_min: float
    view_max: float
    automatic: bool


def _read_table_bytes(filename: str, payload: bytes) -> pd.DataFrame:
    suffix = Path(filename).suffix.lower()
    if suffix == ".xlsx":
        df = read_excel_workbook(BytesIO(payload))
    elif suffix == ".xls":
        raise ValueError("Legacy .xls files are not supported. Save the workbook as .xlsx and upload it again.")
    elif suffix in {".tsv", ".tab", ".csv"}:
        df = read_delimited(BytesIO(payload), "," if suffix == ".csv" else "\t")
    else:
        raise ValueError("Choose a CSV, TSV, TAB, or XLSX data file.")
    cleaned = df.dropna(how="all").dropna(axis=1, how="all")
    if cleaned.empty:
        raise ValueError("The selected file does not contain any usable rows.")
    return cleaned


def _startup_choices(fields: dict[str, str]) -> tuple[str, str, str]:
    mode = _choice(fields.get("workspace_mode", "Simple"), WORKSPACE_MODES, "Simple")
    language = fields.get("language", "English")
    if language not in LANGUAGES:
        language = "English"
    theme = _choice(fields.get("theme", "System"), THEMES, "System")
    return mode, language, theme


def _create_web_session(
    df: pd.DataFrame,
    filename: str,
    fields: dict[str, str],
) -> tuple[str, str]:
    mode, language, theme = _startup_choices(fields)
    sid = uuid.uuid4().hex
    SESSIONS[sid] = {
        "df": df,
        "project_id": str(uuid.uuid4()),
        "filename": filename,
        "table_formulas": {},
        "settings": {"workspace_mode": mode, "language": language, "theme": theme},
        "removed_outliers": pd.DataFrame(columns=df.columns),
    }
    location = "/app?" + urlencode(
        {
            "sid": sid,
            "workspace_mode": mode,
            "language": language,
            "theme": theme,
            "workspace": "figure" if df.notna().any().any() and len(numeric_columns(df)) >= 2 else "data",
        }
    )
    return sid, location


def _create_tutorial_session(slug: str, *, example: bool = False, edits: str = "", inputs: str = "") -> tuple[str, str]:
    activity = analysis_example(slug)
    if slug in LABS or activity:
        frame, formulas, settings = activity or example_sheet(
            LABS[slug], measurements(LABS[slug], inputs) if inputs else None
        )
        sid, _ = _create_web_session(frame, settings["title"] + ".csv", {"workspace_mode": "Pro"})
        SESSIONS[sid]["table_formulas"] = formulas
        return sid, "/app?" + urlencode({"sid": sid, "workspace_mode": "Pro", "settings_present": 1, **settings}, doseq=True)
    practice = tutorial_practice(slug)
    if practice is None:
        raise ValueError("That tutorial practice could not be found.")
    df = pd.DataFrame.from_records(practice.rows, columns=practice.columns)
    if edits and example:
        df[practice.columns[1]] = home.values(slug, edits)
    sid, _ = _create_web_session(
        df,
        f"FigureCheck tutorial - {slug}",
        {"workspace_mode": practice.mode, "language": "English", "theme": "System"},
    )
    if not example:
        SESSIONS[sid]["tutorial_slug"] = slug
    pairs = [
        ("sid", sid),
        ("settings_present", "1"),
        ("workspace_mode", practice.mode),
        ("language", "English"),
        ("theme", "System"),
        *(home.example_settings(slug).items() if example else practice.query),
    ]
    return sid, "/app?" + urlencode(pairs)


def _restore_web_session(payload: object, *, independent: bool = False) -> tuple[str, str]:
    df, filename, formulas, reference, query, removed_outliers = restore_web_project(payload)
    pending = {"df": df, "table_formulas": formulas, "removed_outliers": removed_outliers}
    if isinstance(payload.get("name"), str) and payload["name"].isprintable():
        pending["project_name"] = payload["name"].strip()[:120]
    if "row_order" in payload:
        order = payload["row_order"]
        keys = set(df.index.map(str)).union(removed_outliers.index.map(str))
        if (not isinstance(order, list) or not all(isinstance(k, str) for k in order)
                or len(order) != len(keys) or set(order) != keys):
            raise ValueError("Invalid saved row order. Open another recovery copy.")
        pending["row_order"] = order
    if research_data.source_panel(payload):
        pending["data_origin"] = payload["data_origin"]
    workflow.restore(pending, payload)
    figures.restore(pending, payload, query)
    if not independent and payload.get("project_id"):
        try:
            pending["project_id"] = str(uuid.UUID(str(payload["project_id"])))
        except (ValueError, TypeError, AttributeError):
            pass
    if reference:
        pending["reference"] = reference
    # Do not publish a partially restored session. A broken view leaves the source accessible.
    if workflow.key(query):
        try:
            workflow.view(pending, query)
        except (ValueError, ArithmeticError, KeyError):
            query = {**pending.get("table_views", {}).get("", {}), "analysis_id": [""],
                     "table_error": ["This linked view needs attention. Your original measurements are available."]}
            query.pop("figure_id", None)
    fields = {key: values[-1] for key, values in query.items() if values}
    sid, _ = _create_web_session(df, filename, fields)
    session = SESSIONS[sid]
    session.update(pending)
    query["sid"] = [sid]
    query.setdefault("workspace", ["figure"])
    return sid, figures.location(session, query)


def _restore_response(body: bytes, *, independent: bool) -> bytes:
    try:
        payload = json.loads(body.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError("That saved project is not valid JSON.") from exc
    _, location = _restore_web_session(payload, independent=independent)
    return json.dumps({"location": location}).encode("utf-8")


def _project_snapshot(query):
    session = SESSIONS.get(_first(query, "sid"))
    if not session:
        raise ValueError("The data session has expired. Open a saved project or data file again.")
    # A project name belongs to the whole workbook, never to an axis, file or figure.
    name = _first(query, "project_name").strip()
    copy_name = _first(query, "copy_name").strip()
    query = {k: v for k, v in query.items() if k not in {"project_name", "copy_name"}}
    if name and name.isprintable():
        session["project_name"] = name[:120]
    return json.dumps(serialize_web_project(session, query, copy_name=copy_name), ensure_ascii=False).encode("utf-8")


def _next_row_index(df: pd.DataFrame, removed: pd.DataFrame | None = None) -> int:
    # A restored outlier must never share a row ID with a freshly entered point.
    return 1 + max(
        (int(key) for frame in (df, removed) if frame is not None
         for key in frame.index if str(key).isdecimal()),
        default=-1,
    )


def _unique_column_name(df: pd.DataFrame, preferred: str) -> str:
    existing = {str(column) for column in df.columns}
    if preferred not in existing:
        return preferred
    counter = 2
    while f"{preferred} {counter}" in existing:
        counter += 1
    return f"{preferred} {counter}"


def _updated_table_from_query(
    df: pd.DataFrame,
    query: dict[str, list[str]],
    existing_formulas: dict[tuple[str, str], str] | None = None,
    *,
    preserve_blank_rows: bool = False,
    removed: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, dict[str, str], dict[tuple[str, str], str]]:
    column_names = [name.strip() for name in query.get("table_column", [])]
    original_column_count = len(df.columns)
    if len(column_names) < original_column_count:
        raise ValueError("The table columns changed unexpectedly. Reload the page and try again.")

    row_positions = query.get("table_row_position", [])
    cells = query.get("table_cell", [])
    expected_cells = len(row_positions) * len(column_names)
    if len(cells) != expected_cells:
        raise ValueError("Some edited table cells were missing. Reload the page and try again.")

    width = len(column_names)
    if width > original_column_count:
        # Keep interior columns so pasted formula references do not shift.
        used = original_column_count
        for column in range(original_column_count, width):
            if column_names[column] or any(value.strip() for value in cells[column::width]):
                used = column + 1
        if (used - original_column_count) * max(1, len(df)) > max(TABLE_GROWTH_CELLS, len(df)):
            raise ValueError("Too many new cells. Import the complete spreadsheet as a file instead.")
        if used < width:
            cells = [value for i, value in enumerate(cells) if i % width < used]
            column_names = column_names[:used]
        taken = set(column_names)
        for column in range(original_column_count, used):
            if column_names[column]:
                continue
            base = f"Column {_spreadsheet_column_name(column)}"
            name = base
            suffix = 2
            while name in taken:
                name = f"{base} {suffix}"
                suffix += 1
            column_names[column] = name
            taken.add(name)

    if any(not name for name in column_names):
        raise ValueError("Every used table column needs a name.")
    if len(set(column_names)) != len(column_names):
        raise ValueError("Table column names must be unique.")

    positions: list[int] = []
    for value in row_positions:
        try:
            position = int(value)
        except ValueError as exc:
            raise ValueError("A table row could not be identified.") from exc
        if position < 0 or position >= TABLE_PREVIEW_ROWS:
            raise ValueError("A table row is no longer available. Reload the page and try again.")
        positions.append(position)
    if len(set(positions)) != len(positions):
        raise ValueError("The edited table contains duplicate rows.")
    if not positions or positions != list(range(len(positions))):
        raise ValueError("The sheet changed. Reopen the table before saving these cells.")
    if len(positions) > len(df):
        first = _next_row_index(df, removed)
        rows = range(first, first + len(positions) - len(df))
        df = df.reindex([*df.index, *rows])

    records = [
        cells[offset : offset + len(column_names)]
        for offset in range(0, len(cells), len(column_names))
    ]
    edited_index = [df.index[position] for position in positions]
    raw_edited = pd.DataFrame(records, columns=column_names, index=edited_index)
    formula_result = evaluate_spreadsheet_formulas(
        raw_edited, original=df, visible=(TABLE_PREVIEW_ROWS, max(width, 8)),
    )
    edited = normalize_edited_table(
        formula_result.values,
        blank_row_count=max(1, len(positions)),
        preserve_blank_rows=preserve_blank_rows,
    )
    visible_formulas = {
        (str(raw_edited.index[row]), str(column_names[column])): formula
        for (row, column), formula in formula_result.formulas.items()
        if raw_edited.index[row] in edited.index
    }

    position_set = set(positions)
    untouched = df.iloc[[position for position in range(len(df)) if position not in position_set]]
    if not untouched.empty:
        preserved = pd.DataFrame(index=untouched.index)
        for position, name in enumerate(column_names):
            if position < original_column_count:
                preserved[name] = untouched[df.columns[position]]
            else:
                preserved[name] = np.nan
        updated = pd.concat([edited, preserved], axis=0)
    else:
        updated = edited

    action = _first(query, "table_action", "apply")
    if action == "add_row":
        new_index = _next_row_index(updated, removed)
        new_row = pd.DataFrame(
            {column: [np.nan] for column in updated.columns},
            index=[new_index],
        )
        updated = (
            pd.concat([new_row, updated], axis=0)
            if len(updated) >= TABLE_PREVIEW_ROWS
            else pd.concat([updated, new_row], axis=0)
        )
    elif action == "add_column":
        new_column = _first(query, "new_column").strip()
        if not new_column:
            letter = _spreadsheet_column_name(len(updated.columns))
            new_column = _unique_column_name(updated, f"Column {letter}")
        if new_column in updated.columns:
            raise ValueError(f"A column named '{new_column}' already exists.")
        updated[new_column] = np.nan
    elif action != "apply":
        raise ValueError("That table action is not available.")

    rename_map = {
        str(old): new
        for old, new in zip(df.columns, column_names[:original_column_count], strict=True)
        if str(old) != new
    }
    position_set_labels = {str(df.index[position]) for position in positions}
    preserved_formulas = {
        (row_label, rename_map.get(column_name, column_name)): formula
        for (row_label, column_name), formula in (existing_formulas or {}).items()
        if row_label not in position_set_labels
        and rename_map.get(column_name, column_name) in updated.columns
    }
    formulas = {**preserved_formulas, **visible_formulas}
    available_rows = {str(index) for index in updated.index}
    if removed is not None:
        available_rows.update(removed.index.map(str))
    formulas = {
        key: formula
        for key, formula in formulas.items()
        if key[0] in available_rows and key[1] in updated.columns
    }
    return updated, rename_map, formulas


def _clean_table_query(
    query: dict[str, list[str]],
    rename_map: dict[str, str],
) -> dict[str, list[str]]:
    cleaned = {key: list(values) for key, values in query.items()}
    for key in (
        "table_column",
        "table_row_position",
        "table_cell",
        "table_action", "sheet_patch", "sheet_start", "sheet_height",
        "new_column",
        "table_error",
        "selected_outlier_rows",
    ):
        cleaned.pop(key, None)
    for key in (
        "x_col",
        "y_col",
        "yerr_col", "xerr_col", "xerr_upper", "yerr_upper",
        "group_col",
        "x_calc_col",
        "y_calc_col",
        "x_cols",
        "y_cols",
        "analysis_y_col", "fit_source_group",
    ):
        if key in cleaned:
            cleaned[key] = [rename_map.get(value, value) for value in cleaned[key]]
    for key in list(cleaned):
        if key.startswith(("yerr_for:", "yerr_plus:")):
            kind, col = key.split(":", 1)
            values = cleaned.pop(key)
            cleaned[kind + ":" + rename_map.get(col, col)] = [rename_map.get(v, v) for v in values]
    for key in ("analysis_series", "study_series_a", "study_series_b"):
        if chosen := _decode_series_choice(_first(query, key)):
            column, group = chosen
            cleaned[key] = [_encode_series_choice(rename_map.get(column, column), group)]
    if rename_map and "series_fits" in cleaned:
        cleaned["series_fits"] = [series_fits.encode(series_fits.parse(_first(query, "series_fits"), rename_map))]
    old_x, old_y = _first(query, "x_col"), _first(query, "y_col")
    new_x, new_y = _first(cleaned, "x_col"), _first(cleaned, "y_col")
    if old_x and old_y and (old_x, old_y) != (new_x, new_y):
        for field, previous, current in (
            ("x_label", old_x, new_x),
            ("y_label", old_y, new_y),
            ("title", f"{old_y} vs {old_x}", f"{new_y} vs {new_x}"),
        ):
            if _first(query, field) == previous:
                cleaned[field] = [current]
    cleaned["workspace"] = ["data"]
    return cleaned


def _has_table_data(frame: pd.DataFrame) -> bool:
    # Blank tables have real rows and columns before the first measurement.
    return any(column.notna().any() for _, column in frame.items())


def _apply_table_query(
    query: dict[str, list[str]],
    *,
    preserve_blank_rows: bool = False,
) -> tuple[dict[str, Any], dict[str, list[str]], str, dict[str, str]]:
    sid = _first(query, "sid")
    session = SESSIONS.get(sid)
    if session is None:
        raise ValueError("The data session has expired. Open a data file or start a new table again.")
    workflow.editable(query)
    source = session["df"]
    if "sheet_patch" in query:
        updated, rename_map, formulas = grid.update(
            source, session.get("table_formulas", {}), json.loads(_first(query, "sheet_patch")),
            _next_row_index(source, session.get("removed_outliers")),
        )
    else:
        updated, rename_map, formulas = _updated_table_from_query(
            source, query, session.get("table_formulas"),
            preserve_blank_rows=preserve_blank_rows, removed=session.get("removed_outliers"),
        )
    if source is not session["df"]:
        raise ValueError("The table changed. Your edits have not been applied.")
    workflow.update_columns(session, rename_map, updated.columns)
    workflow.record(session, "Spreadsheet updated", f"{len(updated)} rows · {len(updated.columns)} columns · "
                    f"{len(formulas)} formulas · {workflow.stamp(updated)[:12]}", "table")
    session["df"] = updated
    session.pop("agent_columns", None)
    session["table_formulas"] = formulas
    session["filename"] = session.get("filename") or "Untitled table"
    clean_query = _clean_table_query(query, rename_map)
    location = figures.location(session, clean_query)
    return session, clean_query, location, rename_map


def _calculation_change(session, query):
    """Preview and commit use the same guarded, last-column-only operation."""
    workflow.editable(query)
    original = session["df"]
    history = session.get("agent_columns", [])
    if "undo_calculation" in query:
        if (not history or history[-1][0] != _first(query, "undo_calculation")
                or original.columns[-1] != history[-1][1]):
            raise ValueError("The table changed. Undo stopped to protect your edits.")
        return original.iloc[:, :-1].copy(deep=False), history[:-1]
    request = json.loads(_first(query, "append_calculation"))
    updated, digest = derive(original, request)
    if digest != _first(query, "source_stamp"):
        raise ValueError("The table changed. Run the calculation again.")
    return updated, [*history[-19:], (uuid.uuid4().hex, request["name"])]


def _save_sheet(query: dict[str, list[str]]) -> bytes:
    with grid.WRITE_LOCK:
        return _commit_sheet(query)


def _commit_sheet(query: dict[str, list[str]]) -> bytes:
    start = max(int(_first(query, "sheet_start", "0")), 0)
    stop = start + min(max(int(_first(query, "sheet_height", str(grid.PAGE))), 1), grid.MAX_BLOCK_ROWS)
    if "append_calculation" in query or "undo_calculation" in query:
        session = SESSIONS.get(_first(query, "sid"))
        if not session:
            raise ValueError("Reopen your table to calculate a column.")
        original = session["df"]
        updated, history = _calculation_change(session, query)
        preview = []
        if "undo_calculation" not in query:
            preview = ["" if pd.isna(v) else str(v) for v in updated.iloc[start:stop, -1]]
        if session["df"] is not original:
            raise ValueError("The table changed. Run the calculation again.")
        workflow.update_columns(session, {}, updated.columns)
        workflow.record(session, "Calculated column" if preview else "Undo calculated column",
                        _first(query, "append_calculation") if preview else str(original.columns[-1]), "column")
        session.update(df=updated, agent_columns=history)
        return json.dumps({"ok": True, "columns": list(updated.columns), "numeric": numeric_columns(updated),
                           "version": grid.version(updated, session.get("table_formulas", {})),
                           "undo": history[-1][0] if preview else "", "rows": len(updated), "values": preview}).encode()
    session, _, location, renames = _apply_table_query(query, preserve_blank_rows=True)
    df = session["df"]
    # Send only computed values, never a replacement for the focused editor.
    positions = {str(key): i for i, key in enumerate(df.index[start:stop], start)}
    results = [
        (positions[key], int(df.columns.get_loc(column)), "" if pd.isna(df.at[df.index[positions[key]], column]) else str(df.at[df.index[positions[key]], column]))
        for key, column in session["table_formulas"]
        if key in positions and column in df.columns
    ]
    return json.dumps({
        "ok": True, "version": grid.version(df, session["table_formulas"]),
        "location": location, "renames": renames, "results": results, "has_data": _has_table_data(df),
        "columns": df.columns.map(str).tolist(), "numeric": numeric_columns(df), "rows": len(df),
    }).encode("utf-8")


def _table_error_location(
    query: dict[str, list[str]],
    error: Exception,
) -> str:
    cleaned = _clean_table_query(query, {})
    cleaned["table_error"] = [str(error)]
    return figures.location(SESSIONS.get(_first(cleaned, "sid")), cleaned)


def _outlier_action_location(query: dict[str, list[str]]) -> str:
    cleaned = {key: list(values) for key, values in query.items()}
    for key in (
        "selected_outlier_rows",
        "suggested_outlier_rows",
        "restore_outlier_rows",
        "outlier_action",
        "restore_fit_rows",
    ):
        cleaned.pop(key, None)
    cleaned["active_tab"] = ["stats"]
    return figures.location(SESSIONS.get(_first(cleaned, "sid")), cleaned)


def _update_fit_exclusions(query: dict[str, list[str]], session: dict[str, Any]) -> bool:
    action = _first(query, "outlier_action")
    if action not in {"exclude_fit", "restore_fit", "restore_fit_all"}:
        return False
    excluded = set(query.get("excluded_fit_rows", []))
    if action == "exclude_fit":
        available = set(workflow.view(session, query)["df"].index.map(str))
        excluded.update(available.intersection(query.get("selected_outlier_rows", [])))
    elif action == "restore_fit":
        excluded.difference_update(query.get("restore_fit_rows", []))
    else:
        excluded.clear()
    query["excluded_fit_rows"] = sorted(excluded)
    label = session.get("analyses", {}).get(workflow.key(query), {}).get("name", "Original measurements")
    workflow.record(session, "Fit exclusions", label + " · excluded row IDs: "
                    + (", ".join(sorted(excluded)) or "none"), "exclusions")
    return True


def _remove_outlier_rows(session: dict[str, Any], row_labels: set[str]) -> int:
    return grid.move_outliers(session, row_labels, restoring=False)


def _restore_outlier_rows(session: dict[str, Any], row_labels: set[str] | None) -> int:
    return grid.move_outliers(session, row_labels, restoring=True)


def _change_outliers(session, query, rows, *, restoring=False):
    try:
        workflow.editable(query)
        if restoring:
            _restore_outlier_rows(session, rows)
        else:
            _remove_outlier_rows(session, rows)
    except ValueError as exc:
        return _table_error_location(query, exc)
    return _outlier_action_location(query)


def _first(values: dict[str, list[str]], key: str, default_value: str = "") -> str:
    found = values.get(key, [])
    return found[-1] if found else default_value


def _checked(values: dict[str, list[str]], key: str) -> bool:
    return any(value.casefold() in {"1", "true", "on", "yes"} for value in values.get(key, []))


def _int_value(values: dict[str, list[str]], key: str, fallback: int, minimum: int, maximum: int) -> int:
    try:
        value = int(float(_first(values, key, str(fallback))))
    except (TypeError, ValueError, OverflowError):
        value = fallback
    return max(minimum, min(maximum, value))


def _float_value(
    values: dict[str, list[str]],
    key: str,
    fallback: float,
    minimum: float,
    maximum: float,
) -> float:
    try:
        value = float(_first(values, key, str(fallback)))
    except (TypeError, ValueError):
        value = fallback
    if not np.isfinite(value):
        value = fallback
    return max(minimum, min(maximum, value))


def _optional_float(values: dict[str, list[str]], key: str) -> float | None:
    raw = _first(values, key).strip()
    if not raw:
        return None
    try:
        value = float(raw)
    except ValueError:
        return None
    return value if np.isfinite(value) else None


def _choice(value: str, allowed: tuple[str, ...], fallback: str) -> str:
    return value if value in allowed else fallback


def _parse_group_merge_rules(encoded_rules: list[str]) -> tuple[tuple[str, tuple[str, ...]], ...]:
    rules: list[tuple[str, tuple[str, ...]]] = []
    for encoded in encoded_rules:
        if "::" not in encoded:
            continue
        label, values_text = encoded.split("::", 1)
        values = tuple(value for value in values_text.split("||") if value)
        if label.strip() and values:
            rules.append((label.strip(), values))
    return tuple(rules)


def _format_group_merge_rule(label: str, values: tuple[str, ...]) -> str:
    return f"{label}::{'||'.join(values)}"


def _encode_series_choice(y_col: str, group: str | None) -> str:
    return json.dumps([y_col, group], ensure_ascii=False, separators=(",", ":"))


def _decode_series_choice(value: str) -> tuple[str, str | None] | None:
    if not value:
        return None
    try:
        decoded = json.loads(value)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None
    if not isinstance(decoded, list) or len(decoded) != 2 or not isinstance(decoded[0], str):
        return None
    group = decoded[1] if isinstance(decoded[1], str) else None
    return decoded[0], group


def _settings_from_query(query: dict[str, list[str]], session: dict[str, Any] | None = None) -> WebSettings:
    defaults = (session or {}).get("settings", {})
    workspace_mode = _choice(
        _first(query, "workspace_mode", str(defaults.get("workspace_mode", "Simple"))),
        WORKSPACE_MODES,
        "Simple",
    )
    theme = _choice(_first(query, "theme", str(defaults.get("theme", "System"))), THEMES, "System")
    language = _first(query, "language", str(defaults.get("language", "English")))
    if language not in LANGUAGES:
        language = "English"
    export_format = _choice(
        _first(query, "export_format", str(defaults.get("export_format", "PNG"))),
        EXPORT_FORMATS,
        "PNG",
    )
    active_tab = _first(query, "active_tab", "data")
    if active_tab not in {"data", "graph", "fit", "stats", "review", "export"}:
        active_tab = "data"
    stats_trend = _choice(
        _first(query, "stats_trend", "Selected fit model"),
        ("Linear trend", "Selected fit model"),
        "Selected fit model",
    )
    return WebSettings(
        workspace_mode=workspace_mode,
        theme=theme,
        language=language,
        ui_scale=_int_value(query, "ui_scale", int(defaults.get("ui_scale", 100)), 50, 200),
        export_format=export_format,
        export_dpi=_int_value(query, "export_dpi", int(defaults.get("export_dpi", 100)), 72, 600),
        jpeg_quality=_int_value(query, "jpeg_quality", int(defaults.get("jpeg_quality", 95)), 1, 100),
        active_tab=active_tab,
        stats_trend=stats_trend,
        study_series_a=_first(query, "study_series_a"),
        study_series_b=_first(query, "study_series_b"),
        paired_data=_checked(query, "paired_data"),
    )


def _plotted_columns(fig) -> list[str]:
    """Use the actual visible data artists for both previews and downloads."""
    return list(dict.fromkeys(
        artist._figurecheck_y_column
        for ax in fig.axes for artist in ax.get_children()
        if hasattr(artist, "_figurecheck_y_column") and artist.get_visible()
    ))


def _write_graph(fig, buffer, options):
    if not _plotted_columns(fig):
        raise ValueError("No points to download. Choose two columns with numbers on the same rows in Setup.")
    fig.savefig(buffer, **options)


def _editor_columns(df: pd.DataFrame) -> list[str]:
    # A sheet can be saved mid-entry, e.g. with only a group name filled in.
    numeric = numeric_columns(df)
    return numeric if len(numeric) >= 2 else list(map(str, df.columns))


def _default_spec(df: pd.DataFrame, filename: str | None) -> FigureSpec:
    try:
        return infer_figure_spec(df, filename).spec
    except Exception:
        cols = _editor_columns(df)
        if len(cols) < 2:
            raise ValueError("Use two columns, one for horizontal values (X) and one for vertical values (Y).")
        return FigureSpec(
            x_col=cols[0],
            y_col=cols[1],
            title=f"{guess_label(cols[1])} vs {guess_label(cols[0])}",
            x_label=guess_label(cols[0]),
            y_label=guess_label(cols[1]),
        )


def _pack_rows(keys: tuple[str, ...]) -> str:
    """Keep contiguous numeric selections short enough for graph and export URLs."""
    packed: list[str | int | list[int]] = []
    for key in keys:
        if not key.isdecimal() or len(key) > 15 or str(int(key)) != key:
            packed.append(key)
            continue
        number = int(key)
        last = packed[-1] if packed else None
        if isinstance(last, list) and last[1] + 1 == number:
            last[1] = number
        elif isinstance(last, int) and last + 1 == number:
            packed[-1] = [last, number]
        else:
            packed.append(number)
    return json.dumps(packed, separators=(",", ":"))


def _sheet_rows(query: dict[str, list[str]], key: str) -> tuple[str, ...]:
    try:
        values = json.loads(_first(query, key, "[]"))
    except ValueError:
        return ()
    if not isinstance(values, list):
        return ()
    keys = []
    for value in values:
        if isinstance(value, (str, int)):
            keys.append(str(value))
        elif isinstance(value, list) and len(value) == 2 and all(isinstance(i, int) for i in value):
            start, end = value
            if start <= end and end - start < grid.MAX_BLOCK_ROWS:
                keys.extend(str(i) for i in range(start, end + 1))
        if len(keys) > grid.MAX_BLOCK_ROWS:
            raise ValueError(f"Select at most {grid.MAX_BLOCK_ROWS:,} rows.")
    return tuple(keys)


def _plot_rows(df: pd.DataFrame, query: dict[str, list[str]]) -> pd.DataFrame:
    selected = _sheet_rows(query, "plot_rows")
    return df.loc[df.index.map(str).isin(selected)] if selected else df


def _spec_from_query(df: pd.DataFrame, query: dict[str, list[str]], filename: str | None = None) -> FigureSpec:
    cols = _editor_columns(df)
    all_cols = [str(column) for column in df.columns]

    default_spec = _default_spec(df, filename)
    initial_request = not any(key in query for key in ("x_col", "y_col", "settings_present"))
    x_col = _first(query, "x_col", default_spec.x_col)
    y_col = _first(query, "y_col", default_spec.y_col)
    if x_col not in cols:
        x_col = cols[0]
        if y_col == x_col:
            y_col = cols[1]
    if y_col not in cols:
        y_col = next(col for col in cols if col != x_col)

    x_cols = tuple(col for col in query.get("x_cols", []) if col in cols and col != x_col)
    y_cols = tuple(col for col in query.get("y_cols", []) if col in cols and col not in {x_col, y_col})
    analysis_y_col = _first(query, "analysis_y_col", y_col)
    analysis_group = _first(query, "analysis_group") or None
    encoded_analysis = _decode_series_choice(_first(query, "analysis_series"))
    if encoded_analysis is not None:
        analysis_y_col, analysis_group = encoded_analysis
    previous_column, previous_group = analysis_y_col, analysis_group
    if analysis_y_col not in (y_col, *y_cols):
        analysis_y_col = y_col
        analysis_group = None

    group_col = _first(query, "group_col", default_spec.group_col or "")
    if group_col not in all_cols:
        group_col = ""
    group_values = tuple(query.get("group_values", []))
    group_label = _first(query, "group_label")
    group_merge_rules = _parse_group_merge_rules(query.get("group_merge_rules", []))

    yerr_col = _first(query, "yerr_col", default_spec.yerr_col or "")
    if yerr_col not in cols:
        yerr_col = ""
    x_calc_op = _choice(_first(query, "x_calc_op", default_spec.x_calc_op), tuple(AXIS_OPERATIONS), "None")
    x_calc_col = _first(query, "x_calc_col", default_spec.x_calc_col or "")
    if x_calc_col not in cols:
        x_calc_col = ""
    y_calc_op = _choice(_first(query, "y_calc_op", default_spec.y_calc_op), tuple(AXIS_OPERATIONS), "None")
    y_calc_col = _first(query, "y_calc_col", default_spec.y_calc_col or "")
    if y_calc_col not in cols:
        y_calc_col = ""
    x_transform = _choice(_first(query, "x_transform", default_spec.x_transform), tuple(AXIS_TRANSFORMS), "None")
    y_transform = _choice(_first(query, "y_transform", default_spec.y_transform), tuple(AXIS_TRANSFORMS), "None")

    spec = FigureSpec(
        x_col=x_col,
        y_col=y_col,
        x_cols=x_cols,
        y_cols=y_cols,
        analysis_y_col=analysis_y_col,
        analysis_group=analysis_group,
        group_col=group_col or None,
        group_values=group_values,
        group_label=group_label,
        group_merge_rules=group_merge_rules,
        facet_by_group=(
            default_spec.facet_by_group if initial_request else _checked(query, "facet_by_group")
        ),
        x_calc_op=x_calc_op,  # type: ignore[arg-type]
        x_calc_col=x_calc_col or None,
        y_calc_op=y_calc_op,  # type: ignore[arg-type]
        y_calc_col=y_calc_col or None,
        x_transform=x_transform,  # type: ignore[arg-type]
        y_transform=y_transform,  # type: ignore[arg-type]
        yerr_col=yerr_col or None,
        xerr_col=_choice(_first(query, "xerr_col"), tuple(cols), "") or None,
        xerr_upper=_choice(_first(query, "xerr_upper"), tuple(cols), "") or None,
        yerr_upper=_choice(_first(query, "yerr_upper"), tuple(cols), "") or None,
        series_upper_errors=tuple((col, up) for col in y_cols
                                  if (up := _first(query, "yerr_plus:" + col)) in cols and up != col),
        confidence_band=_checked(query, "confidence_band"),
        prediction_band=_checked(query, "prediction_band"),
        comparison_models=tuple(m for m in CANDIDATES if m in query.get("comparison_models", ())),
        compare_show_lines=_checked(query, "compare_show_lines"),
        compare_show_residuals=_checked(query, "compare_show_residuals"),
        simulate_measurements=_checked(query, "simulate_measurements"),
        series_errors=tuple((col, error) for col in y_cols
                            if (error := _first(query, "yerr_for:" + col)) in cols and error != col),
        graph_type=_choice(_first(query, "graph_type", default_spec.graph_type), GRAPH_TYPES, "Scatter"),  # type: ignore[arg-type]
        other_fits=series_fits.parse(_first(query, "series_fits")) if "series_fits" in query else None,
        fit_model=_choice(_first(query, "fit_model", "None"), FIT_MODELS, "None"),  # type: ignore[arg-type]
        polynomial_degree=_int_value(query, "degree", default_spec.polynomial_degree, 1, 999),
        spline_boundaries=_first(query, "spline_boundaries", default_spec.spline_boundaries),
        manual_function=_first(query, "manual_function", default_spec.manual_function),
        custom_regression=_first(query, "custom_regression", "")[:4096],
        regression_method=_choice(_first(query, "regression_method", "Ordinary"), ("Ordinary", "Weighted", "Orthogonal"), "Ordinary"),
        force_fit_point=default_spec.force_fit_point if initial_request else (
            _checked(query, "force_fit_point") and _first(query, "fit_model") != "Custom regression"
        ),
        fit_point_x=_float_value(query, "fit_point_x", default_spec.fit_point_x, -1e300, 1e300),
        fit_point_y=_float_value(query, "fit_point_y", default_spec.fit_point_y, -1e300, 1e300),
        force_fit_slope=(
            default_spec.force_fit_slope if initial_request else _checked(query, "force_fit_slope")
        ),
        fit_slope=_float_value(query, "fit_slope", default_spec.fit_slope, -1e300, 1e300),
        show_fit_point=(
            default_spec.show_fit_point
            if initial_request or "fit_point_display_present" not in query
            else _checked(query, "show_fit_point")
        ),
        fit_label=_first(query, "fit_label"),
        data_label=_first(query, "data_label", default_spec.data_label).strip() or "Data",
        show_data_legend=(
            _checked(query, "show_data_legend")
            if "legend_settings_present" in query else default_spec.show_data_legend
        ),
        show_legend=(
            _checked(query, "show_legend")
            if "legend_settings_present" in query else default_spec.show_legend
        ),
        show_residuals=default_spec.show_residuals if initial_request else _checked(query, "show_residuals"),
        title=_first(query, "title", default_spec.title),
        x_label=_first(query, "x_label", default_spec.x_label),
        y_label=_first(query, "y_label", default_spec.y_label),
        dpi=100,
        scale=_float_value(query, "scale", 1.0, 0.5, 3.0),
        font_size=_int_value(query, "font_size", 16, 8, 48),
        width_px=_int_value(query, "width_px", 1600, 400, 8000),
        height_px=_int_value(query, "height_px", 1000, 300, 8000),
        log_x=default_spec.log_x if initial_request else _checked(query, "log_x"),
        log_y=default_spec.log_y if initial_request else _checked(query, "log_y"),
        invert_y_axis=default_spec.invert_y_axis if initial_request else _checked(query, "invert_y_axis"),
        x_range_min=_optional_float(query, "x_range_min"),
        x_range_max=_optional_float(query, "x_range_max"),
        y_range_min=_optional_float(query, "y_range_min"),
        y_range_max=_optional_float(query, "y_range_max"),
        legend_location=_choice(
            _first(query, "legend_location", default_spec.legend_location),
            LEGEND_LOCATIONS,
            "best",
        ),  # type: ignore[arg-type]
        show_standard_deviation_band=(
            default_spec.show_standard_deviation_band if initial_request else _checked(query, "show_sd")
        ),
        show_standard_error_band=(
            default_spec.show_standard_error_band if initial_request else _checked(query, "show_95")
        ),
        show_gradient_bounds=(
            default_spec.show_gradient_bounds
            if initial_request
            else _checked(query, "show_gradient_bounds")
        ),
        gradient_mode=_choice(_first(query, "gradient_mode", "Automatic"), ("Automatic", "Manual"), "Automatic"),
        gradient_min_slope=_optional_float(query, "gradient_min_slope"),
        gradient_min_intercept=_optional_float(query, "gradient_min_intercept"),
        gradient_max_slope=_optional_float(query, "gradient_max_slope"),
        gradient_max_intercept=_optional_float(query, "gradient_max_intercept"),
        highlight_outliers=default_spec.highlight_outliers if initial_request else _checked(query, "highlight_outliers"),
        outlier_method=_choice(
            _first(query, "outlier_method", "Residual 1.5 IQR"), OUTLIER_METHODS, "Residual 1.5 IQR"
        ),  # type: ignore[arg-type]
        outlier_baseline=_choice(
            _first(query, "stats_trend", "Selected fit model"),
            ("Linear trend", "Selected fit model"),
            "Selected fit model",
        ),  # type: ignore[arg-type]
        outlier_iqr_multiplier=_float_value(query, "outlier_iqr_multiplier", 1.5, 0.5, 5.0),
        selected_outlier_rows=tuple(query.get("selected_outlier_rows", [])),
        excluded_fit_rows=tuple(dict.fromkeys(query.get("excluded_fit_rows", []))),
        excluded_fit_color=_first(query, "excluded_fit_color", default_spec.excluded_fit_color),
        table_highlight_rows=_sheet_rows(query, "marked_rows") or tuple(query.get("table_highlight_rows", [])),
        data_color=_first(query, "data_color", "#1f77b4"),
        fit_color=_first(query, "fit_color"),
        outlier_color=_first(query, "outlier_color", "#d62728"),
        hidden_series=tuple(query.get("hidden_series", [])),
        guides=help_graph.read_guides(_first(query, "guides")),
    )
    if spec.other_fits is not None:
        previous_split = _first(query, "fit_source_group", group_col) or None
        if previous_column != analysis_y_col or previous_split != spec.group_col:
            spec = series_fits.select(spec, analysis_y_col, None, (previous_column, previous_group, previous_split))
    if "series_visibility_present" in query:
        visible = set(query.get("visible_series", []))
        all_series = _plot_series_keys(df, spec)
        spec = replace(spec, hidden_series=tuple(key for key in all_series if key not in visible))
    return spec


def _settings_pairs(settings: WebSettings) -> list[tuple[str, str]]:
    return [
        ("workspace_mode", settings.workspace_mode),
        ("theme", settings.theme),
        ("language", settings.language),
        ("ui_scale", str(settings.ui_scale)),
        ("export_format", settings.export_format),
        ("export_dpi", str(settings.export_dpi)),
        ("jpeg_quality", str(settings.jpeg_quality)),
        ("active_tab", settings.active_tab),
        ("stats_trend", settings.stats_trend),
        ("study_series_a", settings.study_series_a),
        ("study_series_b", settings.study_series_b),
    ] + ([("paired_data", "1")] if settings.paired_data else [])


def _draw_preview(fig, buffer: BytesIO) -> None:
    # print_png runs constrained layout and draws once; savefig pre-draws the same scene.
    FigureCanvasAgg(fig).print_png(buffer, pil_kwargs={"compress_level": 3})


def _preview_spec(spec: FigureSpec, query: dict[str, list[str]]) -> FigureSpec:
    # Size the preview for the available screen, independently of the export.
    view = _first(query, "preview", "")
    size = min(spec.font_size, 15)
    if view == "portrait" and not spec.facet_by_group:
        title = "\n".join(textwrap.fill(line, 30, break_on_hyphens=False) for line in spec.title.splitlines())
        return replace(spec, width_px=840, height_px=1080, font_size=size, dpi=180, title=title)
    if view == "compact" and not spec.facet_by_group:
        title = "\n".join(textwrap.fill(line, 48, break_on_hyphens=False) for line in spec.title.splitlines())
        return replace(spec, width_px=1024, height_px=820, font_size=size, dpi=140, title=title)
    if view in {"portrait", "landscape", "compact"}:
        return replace(spec, width_px=1200, height_px=760, font_size=size, dpi=150)
    return replace(spec, width_px=1200, height_px=760, font_size=size, dpi=100)


def _query_from_spec(sid: str, spec: FigureSpec, settings: WebSettings | None = None) -> str:
    pairs: list[tuple[str, str]] = [
        ("sid", sid),
        ("settings_present", "1"),
        ("x_col", spec.x_col),
        ("y_col", spec.y_col),
        ("analysis_y_col", spec.analysis_y_col or spec.y_col),
        ("analysis_group", spec.analysis_group or ""),
        ("group_col", spec.group_col or ""),
        ("group_label", spec.group_label),
        ("x_calc_op", spec.x_calc_op),
        ("x_calc_col", spec.x_calc_col or ""),
        ("y_calc_op", spec.y_calc_op),
        ("y_calc_col", spec.y_calc_col or ""),
        ("x_transform", spec.x_transform),
        ("y_transform", spec.y_transform),
        ("yerr_col", spec.yerr_col or ""),
        ("xerr_col", spec.xerr_col or ""),
        ("xerr_upper", spec.xerr_upper or ""),
        ("yerr_upper", spec.yerr_upper or ""),
        ("graph_type", spec.graph_type),
        ("fit_model", spec.fit_model),
        ("degree", str(spec.polynomial_degree)),
        ("spline_boundaries", spec.spline_boundaries),
        ("manual_function", spec.manual_function),
        ("custom_regression", spec.custom_regression),
        ("regression_method", spec.regression_method),
        ("fit_point_x", str(spec.fit_point_x)),
        ("fit_point_y", str(spec.fit_point_y)),
        ("fit_slope", str(spec.fit_slope)),
        ("fit_point_display_present", "1"),
        ("fit_label", spec.fit_label),
        ("data_label", spec.data_label),
        ("legend_settings_present", "1"),
        ("title", spec.title),
        ("x_label", spec.x_label),
        ("y_label", spec.y_label),
        ("scale", str(spec.scale)),
        ("font_size", str(spec.font_size)),
        ("width_px", str(spec.width_px)),
        ("height_px", str(spec.height_px)),
        ("x_range_min", "" if spec.x_range_min is None else str(spec.x_range_min)),
        ("x_range_max", "" if spec.x_range_max is None else str(spec.x_range_max)),
        ("y_range_min", "" if spec.y_range_min is None else str(spec.y_range_min)),
        ("y_range_max", "" if spec.y_range_max is None else str(spec.y_range_max)),
        ("legend_location", spec.legend_location),
        ("gradient_mode", spec.gradient_mode),
        *((key, "" if getattr(spec, key) is None else str(getattr(spec, key))) for key in (
            "gradient_min_slope", "gradient_min_intercept", "gradient_max_slope", "gradient_max_intercept",
        )),
        ("outlier_method", spec.outlier_method),
        ("outlier_iqr_multiplier", str(spec.outlier_iqr_multiplier)),
        ("data_color", spec.data_color),
        ("fit_color", spec.fit_color),
        ("outlier_color", spec.outlier_color),
        ("excluded_fit_color", spec.excluded_fit_color),
    ]
    if spec.guides:
        pairs.append(("guides", help_graph.guide_value(spec.guides)))
    pairs.extend(("x_cols", col) for col in spec.x_cols)
    pairs.extend(("y_cols", col) for col in spec.y_cols)
    pairs.extend(("yerr_for:" + col, error) for col, error in spec.series_errors)
    pairs.extend(("yerr_plus:" + col, error) for col, error in spec.series_upper_errors)
    pairs.extend(("comparison_models", m) for m in spec.comparison_models)
    for key in ("confidence_band", "prediction_band", "compare_show_lines", "compare_show_residuals", "simulate_measurements"):
        if getattr(spec, key):
            pairs.append((key, "1"))
    pairs.extend(("group_values", value) for value in spec.group_values)
    pairs.extend(
        ("group_merge_rules", _format_group_merge_rule(label, values))
        for label, values in spec.group_merge_rules
    )
    pairs.extend(("hidden_series", value) for value in spec.hidden_series)
    pairs.extend(("selected_outlier_rows", value) for value in spec.selected_outlier_rows)
    pairs.extend(("excluded_fit_rows", value) for value in spec.excluded_fit_rows)
    if spec.table_highlight_rows:
        pairs.append(("marked_rows", _pack_rows(spec.table_highlight_rows)))
    for key, enabled in [
        ("force_fit_point", spec.force_fit_point),
        ("force_fit_slope", spec.force_fit_slope),
        ("show_fit_point", spec.show_fit_point),
        ("show_data_legend", spec.show_data_legend),
        ("show_legend", spec.show_legend),
        ("show_residuals", spec.show_residuals),
        ("log_x", spec.log_x),
        ("log_y", spec.log_y),
        ("invert_y_axis", spec.invert_y_axis),
        ("facet_by_group", spec.facet_by_group),
        ("show_sd", spec.show_standard_deviation_band),
        ("show_95", spec.show_standard_error_band),
        ("show_gradient_bounds", spec.show_gradient_bounds),
        ("highlight_outliers", spec.highlight_outliers),
    ]:
        if enabled:
            pairs.append((key, "1"))
    if spec.other_fits is not None:
        pairs.append(("series_fits", series_fits.encode(spec.other_fits)))
    if settings is not None:
        pairs.extend(_settings_pairs(settings))
    return urlencode(pairs, doseq=True)


def _selected(value: str, current: str) -> str:
    return " selected" if value == current else ""


def _checked_attr(enabled: bool) -> str:
    return " checked" if enabled else ""


def _options(
    values: tuple[str, ...] | list[str],
    current: str,
    allow_blank: bool = False,
    labels: dict[str, str] | None = None,
) -> str:
    parts = ["<option value=''></option>"] if allow_blank else []
    for value in values:
        label = (labels or {}).get(value, value)
        parts.append(
            f"<option value='{escape(value, quote=True)}'{_selected(value, current)}>{escape(label)}</option>"
        )
    return "\n".join(parts)


def _checkboxes(name: str, values: list[str], selected: tuple[str, ...], excluded: set[str]) -> str:
    selected_set = set(selected)
    parts = []
    for value in values:
        if value in excluded:
            continue
        parts.append(
            "<label class='check-row'>"
            f"<input type='checkbox' name='{name}' value='{escape(value, quote=True)}'"
            f"{_checked_attr(value in selected_set)}>"
            f"<span>{escape(value)}</span></label>"
        )
    return "".join(parts) or "<p class='muted'>No additional numeric columns.</p>"


def _group_value_checkboxes(df: pd.DataFrame, spec: FigureSpec) -> str:
    if not spec.group_col or spec.group_col not in df.columns:
        return "<p class='muted'>Choose a grouping column first.</p>"
    values = [str(value) if not pd.isna(value) else "(blank)" for value in pd.unique(df[spec.group_col])]
    values = sorted(dict.fromkeys(values))
    selected = set(spec.group_values)
    return "".join(
        "<label class='check-row'>"
        f"<input type='checkbox' name='group_values' value='{escape(value, quote=True)}'"
        f"{_checked_attr(value in selected)}><span>{escape(value)}</span></label>"
        for value in values
    ) or "<p class='muted'>No values found.</p>"


def _clean_series(df: pd.DataFrame, spec: FigureSpec, y_col: str, group: str | None) -> pd.DataFrame:
    clean = clean_combined_xy(
        df,
        spec.x_col,
        y_col,
        x_cols=spec.x_cols,
        yerr_col=spec.error_for(y_col),
        error_columns=spec.error_columns(y_col),
        group_col=spec.group_col,
        group_values=spec.group_values,
        group_label=spec.group_label,
        group_merge_rules=spec.group_merge_rules,
        x_calc_op=spec.x_calc_op,
        x_calc_col=spec.x_calc_col,
        y_calc_op=spec.y_calc_op,
        y_calc_col=spec.y_calc_col,
        x_transform=spec.x_transform,
        y_transform=spec.y_transform,
    )
    if group is not None and COMBINED_GROUP_COL in clean.columns:
        clean = clean[clean[COMBINED_GROUP_COL].astype(str) == group]
    if spec.x_range_min is not None:
        clean = clean[clean[COMBINED_X_COL] >= spec.x_range_min]
    if spec.x_range_max is not None:
        clean = clean[clean[COMBINED_X_COL] <= spec.x_range_max]
    if spec.y_range_min is not None:
        clean = clean[clean[COMBINED_Y_COL] >= spec.y_range_min]
    if spec.y_range_max is not None:
        clean = clean[clean[COMBINED_Y_COL] <= spec.y_range_max]
    return clean


def _series_choices(df: pd.DataFrame, spec: FigureSpec, *, visible_only: bool = True) -> tuple[SeriesChoice, ...]:
    choices: list[SeriesChoice] = []
    y_series = y_series_columns(spec.y_col, spec.y_cols, spec.analysis_y_col)
    hidden = set(spec.hidden_series)
    for y_col in y_series:
        if y_col not in df.columns:
            continue
        clean = _clean_series(df, spec, y_col, None)
        grouped = bool(spec.group_col and COMBINED_GROUP_COL in clean.columns)
        groups: list[str | None]
        if grouped:
            groups = [str(value) for value in pd.unique(clean[COMBINED_GROUP_COL])]
        else:
            groups = [None]
        for group in groups:
            label = group or ("Data" if len(y_series) == 1 else y_col)
            display = f"{y_col}: {label}" if group is not None and len(y_series) > 1 else label
            if visible_only and (display in hidden or y_col in hidden):
                continue
            choices.append(SeriesChoice(_encode_series_choice(y_col, group), display, y_col, group))
    return tuple(choices)


def _plot_series_keys(df: pd.DataFrame, spec: FigureSpec) -> tuple[str, ...]:
    return tuple(choice.label for choice in _series_choices(df, replace(spec, hidden_series=()), visible_only=False))


def _series_select_options(choices: tuple[SeriesChoice, ...], current: str) -> str:
    missing = current and not any(choice.token == current for choice in choices)
    placeholder = '<option selected value="missing">Choose a visible series</option>' if missing else ""
    return placeholder + "".join(
        f"<option value='{escape(choice.token, quote=True)}'{_selected(choice.token, current)}>{escape(choice.label)}</option>"
        for choice in choices
    )


def _current_series_token(spec: FigureSpec) -> str:
    return _encode_series_choice(spec.analysis_y_col or spec.y_col, spec.analysis_group)


def _selected_choice(choices: tuple[SeriesChoice, ...], token: str) -> SeriesChoice | None:
    if not token and choices:
        return choices[0]
    return next((choice for choice in choices if choice.token == token), None)


def _fit_check_text(df: pd.DataFrame, spec: FigureSpec) -> tuple[str, str]:
    if spec.fit_model not in {"Polynomial", "Fourier"}:
        return "Fit check is available for Polynomial and Fourier models.", "neutral"
    clean = _clean_series(df, spec, spec.analysis_y_col or spec.y_col, spec.analysis_group)
    clean = included_fit_rows(clean, spec.excluded_fit_rows)
    if len(clean) < 5:
        return "Fit check needs at least five usable points.", "neutral"
    assessment = assess_fit_overfitting(
        clean[COMBINED_X_COL].to_numpy(dtype=float),
        clean[COMBINED_Y_COL].to_numpy(dtype=float),
        spec.fit_model,
        spec.polynomial_degree,
    )
    reasons = "; ".join(assessment.reasons[:2]) or "the selected complexity looks reasonable"
    if assessment.diagnosis == "overfit":
        state = "danger" if assessment.score >= 0.55 else "warning"
        signal = "overfitting evidence"
    elif assessment.diagnosis == "underfit":
        state = "warning"
        signal = "underfitting evidence"
    else:
        state = "good" if assessment.score < 0.25 else "warning"
        signal = "fit evidence"
    ml_note = ""
    if assessment.diagnosis == "underfit" and assessment.underfit_signal is not None:
        ml_note = f" ML underfitting signal: {assessment.underfit_signal:.0%}."
    elif assessment.ml_signal is not None:
        ml_note = f" ML overfitting signal: {assessment.ml_signal:.0%}."
    return f"Validation {signal}: {assessment.score:.0%}.{ml_note} Evidence: {reasons}.", state


def _fmt(value: float | None, digits: int = 4) -> str:
    if value is None or not np.isfinite(value):
        return "n/a"
    return f"{value:.{digits}g}"


def _gradient_uncertainty_result(
    clean: pd.DataFrame,
    spec: FigureSpec,
    analysis_y_col: str,
) -> tuple[GradientUncertainty | None, str]:
    if not spec.error_for(analysis_y_col):
        return None, "Choose a Y-error column to calculate gradient uncertainty."
    if spec.y_transform != "None" or spec.y_calc_op != "None":
        return None, (
            "Create a propagated uncertainty column before calculating gradient bounds for a "
            "transformed or calculated Y axis."
        )
    ux, uy = error_arrays(clean)
    if uy is None:
        return None, "No usable Y uncertainties are available for this series."
    if not np.isfinite(uy).all() or (ux is not None and not np.isfinite(ux).all()):
        return None, "Enter complete error magnitudes for all included points."
    result = gradient_uncertainty(
        clean[COMBINED_X_COL].to_numpy(dtype=float),
        clean[COMBINED_Y_COL].to_numpy(dtype=float),
        uy, x_uncertainties=ux,
        **spec.gradient_options(),
    )
    if result.best_gradient is None:
        return None, "At least two uncertain points with different X values are required."
    return result, result.message + (" Includes independent X and Y ranges." if ux is not None else " Y ranges only.")


def _fit_summary(df: pd.DataFrame, spec: FigureSpec) -> tuple[str, Any]:
    clean = _clean_series(df, spec, spec.analysis_y_col or spec.y_col, spec.analysis_group)
    clean = included_fit_rows(clean, spec.excluded_fit_rows)
    try:
        fit = fit_series(clean, spec)
    except (ValueError, ArithmeticError, np.linalg.LinAlgError) as exc:
        return f'<p class="warning" role="alert">Fit unavailable: {escape(str(exc))}</p>', None
    if fit is None:
        if spec.force_fit_point:
            return (
                "<p><b>Fit quality</b><br>The selected fit could not satisfy the required point. "
                "Check the point and model domain; logarithmic and power fits require a positive X value, "
                "and spline points must be inside the spline span.</p>",
                None,
            )
        if spec.fit_model == "Manual function":
            return (
                "<p><b>Fit quality</b><br>The manual function could not be drawn. "
                "Check its syntax and make sure it is defined across the selected X range.</p>",
                None,
            )
        if spec.fit_model == "Cubic spline":
            return (
                "<p><b>Fit quality</b><br>The spline could not be fitted. Check that its boundaries "
                "are ordered, inside the data range, and supported by enough points.</p>",
                None,
            )
        if spec.fit_model != "None":
            return "<p><b>Fit unavailable</b><br>Check the model domain and number of distinct points.</p>", None
        return "<p><b>Fit quality</b><br>No fitted line selected.</p>", None
    if fit.model == "Log-log linear":
        quality = "These scores compare measured and fitted log Y values."
    else:
        quality = "R² describes how closely the curve follows these points. Pearson r compares measured and fitted Y."
    html = (
        f"<p><b>Fit quality</b> · {escape(spec.analysis_y_col or spec.y_col)}"
        f"{' / ' + escape(spec.analysis_group) if spec.analysis_group else ''} · {len(fit.y_fit)} points</p>"
        f"<p>R<sup>2</sup> = {_fmt(fit.r_squared)} &nbsp;|&nbsp; Pearson r = {_fmt(fit.pearson_r)}</p>"
        f"<p>{escape(quality)}</p>"
    )
    return html, fit


def _statistics_html(
    df: pd.DataFrame,
    spec: FigureSpec,
    fit: Any,
) -> tuple[str, str, tuple[str, ...]]:
    clean = _clean_series(df, spec, spec.analysis_y_col or spec.y_col, spec.analysis_group)
    x = clean[COMBINED_X_COL].to_numpy(dtype=float)
    y = clean[COMBINED_Y_COL].to_numpy(dtype=float)
    baseline = None
    if spec.outlier_baseline == "Selected fit model" and fit is not None and len(fit.y_fit) == len(y):
        baseline = np.asarray(fit.y_fit, dtype=float)
    training = included_fit_rows(clean, spec.excluded_fit_rows)
    summary = describe_xy(
        training[COMBINED_X_COL].to_numpy(dtype=float),
        training[COMBINED_Y_COL].to_numpy(dtype=float),
        np.asarray(fit.y_fit, dtype=float) if fit is not None and len(fit.y_fit) == len(training) else None,
    )
    if spec.outlier_baseline == "Selected fit model" and fit is not None and spec.excluded_fit_rows:
        baseline = np.interp(x, fit.curve_x, fit.curve_y)
    analysis_y_col = spec.analysis_y_col or spec.y_col
    gradient, gradient_note = _gradient_uncertainty_result(training, spec, analysis_y_col)
    gradient_manual_controls = ""
    if gradient is None:
        gradient_metrics = ""
        gradient_manual_controls = f'<input type="hidden" name="gradient_mode" value="{spec.gradient_mode}">'
        for key in ("gradient_min_slope", "gradient_min_intercept", "gradient_max_slope", "gradient_max_intercept"):
            if getattr(spec, key) is not None:
                gradient_manual_controls += f'<input type="hidden" name="{key}" value="{getattr(spec, key):.12g}">'
        gradient_control = f"""
        <label class="check-row disabled-control" title="{escape(gradient_note, quote=True)}">
          <input type="checkbox" name="show_gradient_bounds" value="1" disabled>
          <span>Show maximum and minimum gradient lines on graph</span>
        </label>
        """
    else:
        gradient_manual_controls = f'''<div class="field-row"><label for="gradient-mode">Gradient limits</label>
          <select id="gradient-mode" name="gradient_mode">{_options(("Automatic", "Manual"), spec.gradient_mode)}</select></div>'''
        if spec.gradient_mode == "Manual":
            for key, label, default in (
                ("gradient_min_slope", "Minimum slope (m)", gradient.minimum_gradient),
                ("gradient_min_intercept", "Minimum intercept (c)", gradient.minimum_intercept),
                ("gradient_max_slope", "Maximum slope (m)", gradient.maximum_gradient),
                ("gradient_max_intercept", "Maximum intercept (c)", gradient.maximum_intercept),
            ):
                value = getattr(spec, key)
                value = default if value is None else value
                gradient_manual_controls += f'''<div class="field-row"><label for="{key}">{label}</label>
                  <input id="{key}" type="number" name="{key}" step="any" value="{value:.12g}"></div>'''
            gradient_manual_controls += '<p class="note">Lines use y = mx + c. Squares mark bars missed by the minimum line; diamonds mark bars missed by the maximum line. Manual limits require your judgement by eye.</p>'
        else:
            for key in ("gradient_min_slope", "gradient_min_intercept", "gradient_max_slope", "gradient_max_intercept"):
                if getattr(spec, key) is not None:
                    gradient_manual_controls += f'<input type="hidden" name="{key}" value="{getattr(spec, key):.12g}">'
        gradient_percentage = (
            "n/a"
            if gradient.percentage_uncertainty is None
            else f"{_fmt(gradient.percentage_uncertainty)}%"
        )
        gradient_metrics = f"""
        <div class="metric"><b>Points used</b><span>{gradient.count}</span></div>
        <div class="metric"><b>X endpoints</b><span>{_fmt(gradient.x_min)} to {_fmt(gradient.x_max)}</span></div>
        <div class="metric"><b>Best gradient</b><span>{_fmt(gradient.best_gradient)}</span></div>
        <div class="metric"><b>Minimum gradient</b><span>{_fmt(gradient.minimum_gradient)}</span></div>
        <div class="metric"><b>Maximum gradient</b><span>{_fmt(gradient.maximum_gradient)}</span></div>
        <div class="metric"><b>Gradient uncertainty</b><span>+/- {_fmt(gradient.absolute_uncertainty)}</span></div>
        <div class="metric"><b>Percentage uncertainty</b><span>{gradient_percentage}</span></div>
        """
        gradient_control = f"""
        <label class="check-row">
          <input type="checkbox" name="show_gradient_bounds" value="1"{_checked_attr(spec.show_gradient_bounds)}>
          <span>Show maximum and minimum gradient lines on graph</span>
        </label>
        """
    overview = f"""
    <div class="metric-grid">
      <div class="metric"><b>Usable points</b><span>{summary.count}</span></div>
      <div class="metric"><b>Pearson r</b><span>{_fmt(summary.pearson_r)}</span></div>
      <div class="metric"><b>Spearman rho</b><span>{_fmt(summary.spearman_r)}</span></div>
      <div class="metric"><b>Residual RMSE</b><span>{_fmt(summary.residual_rmse)}</span></div>
    </div>
    <p class="note">Pearson measures a straight-line relationship. Spearman measures how consistently Y rises or falls as X increases. Both run from −1 to +1. A value near zero can still hide a curved pattern.</p>
    <p class="note">Residual RMSE measures vertical gaps from the fit, or from a straight line if there is no fit. It uses the same units as Y.</p>
    <div class="stats-card" id="gradient-uncertainty-card">
      <p><b>Gradient uncertainty</b></p>
      <div class="metric-grid">{gradient_metrics}</div>
      {gradient_control}
      {gradient_manual_controls}
      <p class="note" role="status"><strong>{escape(gradient_note)}</strong></p>
      <p class="note"><a href="/tutorial/uncertainty-calculations">Uncertainty calculation guide</a> &middot; <a href="/tutorial/ib-gradient-uncertainty">IB gradient uncertainty guide</a></p>
    </div>
    """
    outliers = detect_xy_outliers(
        x,
        y,
        spec.outlier_method,
        baseline,
        spec.outlier_iqr_multiplier,
    )
    row_labels = clean[COMBINED_ROW_LABEL_COL].astype(str).to_numpy()
    excluded = set(spec.excluded_fit_rows)
    candidate_indices = tuple(int(index) for index in outliers.indices if row_labels[index] not in excluded)
    candidates = tuple(row_labels[list(candidate_indices)]) if candidate_indices else ()
    if candidate_indices:
        candidate_html = "".join(
            "<label class='check-row'>"
            f"<input type='checkbox' name='selected_outlier_rows' value='{escape(row, quote=True)}'"
            f"{_checked_attr(row in spec.selected_outlier_rows)} data-no-auto='true' data-outlier-choice>"
            f"<span><b>Row {escape(row)}</b><small>x = {_fmt(float(x[index]), 7)}, "
            f"y = {_fmt(float(y[index]), 7)}</small></span></label>"
            for index, row in zip(candidate_indices, candidates, strict=True)
        )
    else:
        candidate_html = "<p class='muted'>No points are suggested by this method.</p>"
    return overview, candidate_html, candidates


def _comparison_values(df, spec, choices, settings):
    if len(choices) < 2:
        return [], "At least two visible series are needed."
    choice_a = _selected_choice(choices, settings.study_series_a)
    choice_b = _selected_choice(choices, settings.study_series_b) if settings.study_series_b else choices[1]
    if choice_a is None or choice_b is None or choice_a.token == choice_b.token:
        return [], "Choose two different visible series."
    clean_a = _clean_series(df, spec, choice_a.y_col, choice_a.group)
    clean_b = _clean_series(df, spec, choice_b.y_col, choice_b.group)
    if settings.paired_data:
        if any(frame[COMBINED_ROW_LABEL_COL].duplicated().any() for frame in (clean_a, clean_b)):
            return [], "Pairing requires a unique source row for each measurement."
        joined = clean_a[[COMBINED_ROW_LABEL_COL, COMBINED_Y_COL]].merge(
            clean_b[[COMBINED_ROW_LABEL_COL, COMBINED_Y_COL]],
            on=COMBINED_ROW_LABEL_COL,
            suffixes=("_a", "_b"),
        )
        paired_a = joined[f"{COMBINED_Y_COL}_a"].to_numpy(dtype=float)
        paired_b = joined[f"{COMBINED_Y_COL}_b"].to_numpy(dtype=float)
        if len(joined) < 2:
            return [], "At least two deliberately matched rows are needed. The series must share source rows."
        result = compare_paired_t_test(paired_a, paired_b)
        rows = [
            ("Mean of paired differences", result.t_statistic, result.p_value,
             "Paired t: differences are approximately normal and pairs are independent."),
            ("Direction of change", None, result.sign_p_value,
             "Sign test: are positive and negative differences equally likely? Ties are omitted."),
        ]
        if not result.difference_standard_deviation or (
            result.t_statistic is not None and not np.isfinite(result.t_statistic)
        ):
            rows[0] = ("Mean of paired differences", None, None,
                       "All differences are identical; there is no variance to estimate a t statistic.")
        metrics = [("Matched rows", result.count), ("Mean A − B", result.mean_difference),
                   ("SD of differences", result.difference_standard_deviation)]
    else:
        result = compare_series_distributions(
            clean_a[COMBINED_Y_COL].to_numpy(dtype=float),
            clean_b[COMBINED_Y_COL].to_numpy(dtype=float),
            series_a=choice_a.label,
            series_b=choice_b.label,
            x_a_values=clean_a[COMBINED_X_COL].to_numpy(dtype=float),
            x_b_values=clean_b[COMBINED_X_COL].to_numpy(dtype=float),
        )
        if min(result.count_a, result.count_b) < 2:
            return [], "Each independent series needs at least two finite measurements."
        rows = [
            ("Difference in means", result.welch_t_statistic, result.welch_p,
             "Welch t: compares group means without assuming equal variance."),
            ("Ranks", result.mann_whitney_u, result.mann_whitney_p,
             "Mann-Whitney U: compares ranks. A positive rank effect means A tends to be larger."),
            ("Distribution", result.ks_statistic, result.ks_p,
             "KS D: largest gap between the two cumulative distributions. Ties can affect this test."),
            ("Residual means", None, result.residual_welch_p,
             "Welch comparison after a common linear trend. Exploratory: the trend is estimated from these data."),
        ]
        metrics = [("A observations", result.count_a), ("B observations", result.count_b),
                   ("Mean A − B", result.mean_difference), ("Hedges’ g", result.hedges_g),
                   ("95% CI lower", result.mean_difference_ci_low), ("95% CI upper", result.mean_difference_ci_high),
                   ("Rank effect", result.rank_biserial), ("Residual A − B", result.residual_mean_difference)]
    adjusted = benjamini_hochberg([row[2] for row in rows])
    return metrics, [(*row, q) for row, q in zip(rows, adjusted)]


def _comparison_html(df, spec, choices, settings):
    metrics, tests = _comparison_values(df, spec, choices, settings)
    if not metrics:
        return f"<p class='muted'>{escape(tests)}</p>"
    summary = "".join(f"<div class='metric'><b>{label}</b><span>{_fmt(value, 6)}</span></div>"
                      for label, value in metrics)
    rows = "".join(f"<tr><th scope='row'>{name}</th><td>{_fmt(stat)}</td><td>{_fmt(p)}</td><td>{_fmt(q)}</td></tr>"
                   for name, stat, p, _, q in tests)
    notes = "".join(f"<li>{note}</li>" for _, _, _, note, _ in tests)
    design = "Matched observations" if settings.paired_data else "Independent observations"
    mean = dict(metrics)["Mean A − B"]
    contrast = "The two averages are equal."
    if mean is None or not np.isfinite(mean):
        contrast = "There are not enough values to compare the averages."
    elif mean != 0:
        contrast = f"On average, A is {_fmt(abs(mean))} Y units {'higher' if mean > 0 else 'lower'} than B."
    if not settings.paired_data:
        lo, hi = (dict(metrics)[f"95% CI {side}"] for side in ("lower", "upper"))
        if lo is not None and hi is not None and np.isfinite([lo, hi]).all():
            contrast += " The 95% interval for the difference " + (
                "includes zero, so a difference in averages is unclear." if lo <= 0 <= hi else
                "does not include zero. Check the adjusted tests below too.")
    return f"""
    <div class="stats-card">
      <p><b>{design}</b></p><p>{contrast}</p>
      <div class="metric-grid">{summary}</div>
      <div class="table-window" tabindex="0"><table>
        <thead><tr><th scope="col">Question</th><th scope="col">Statistic</th><th scope="col">p</th><th scope="col">BH q</th></tr></thead>
        <tbody>{rows}</tbody></table></div>
      <details><summary>How to read these results</summary>
        <p>Mean A − B is the difference between the two averages. A positive number means A is higher. For independent groups, the 95% confidence interval (CI) shows the uncertainty in this difference. Hedges’ g expresses it in standard deviations.</p>
        <p>A small p-value means a difference at least this extreme would be unusual if the test’s no-difference assumption were true. It does not tell you how large or important the difference is.</p>
        <ul>{notes}</ul>
        <p>BH q adjusts the available p-values in this table for multiple testing. It does not cover other comparisons in the project. Related tests on the same observations are not independent confirmations.</p>
        <a href="/tutorial/comparing-two-groups" target="_blank" rel="noopener">Which comparison fits my data?</a>
      </details>
      <p class="note">A − B uses the selected order. These comparisons use the visible rows, including points excluded only from a fit.</p>
    </div>
    """


def _excluded_fit_html(df: pd.DataFrame, spec: FigureSpec) -> str:
    clean = _clean_series(df, spec, spec.analysis_y_col or spec.y_col, spec.analysis_group)
    excluded = clean.loc[clean[COMBINED_ROW_LABEL_COL].astype(str).isin(spec.excluded_fit_rows)]
    fields = "".join(
        f'<input type="hidden" name="excluded_fit_rows" value="{escape(row, quote=True)}">'
        for row in spec.excluded_fit_rows
    )
    points = "".join(
        "<label class='check-row'>"
        f"<input type='checkbox' name='restore_fit_rows' value='{escape(str(row[COMBINED_ROW_LABEL_COL]), quote=True)}' data-no-auto='true'>"
        f"<span>Row {escape(str(row[COMBINED_ROW_LABEL_COL]))}: "
        f"x = {_fmt(row[COMBINED_X_COL], 7)}, y = {_fmt(row[COMBINED_Y_COL], 7)}</span></label>"
        for _, row in excluded.iterrows()
    ) or "<p class='muted'>No points in this series are excluded from fitting.</p>"
    return fields + points


def _removed_outliers_html(session: dict[str, Any] | None) -> str:
    history = (session or {}).get("removed_outliers")
    if not isinstance(history, pd.DataFrame) or history.empty:
        return "<p class='muted'>No removed outliers. Removed rows will remain available here.</p>"
    rows: list[str] = []
    for index, row in history.iterrows():
        details = ", ".join(
            f"{column}={value}"
            for column, value in row.items()
            if not pd.isna(value)
        )
        if len(details) > 120:
            details = details[:117] + "..."
        rows.append(
            "<label class='check-row removed-outlier-row'>"
            f"<input type='checkbox' name='restore_outlier_rows' value='{escape(str(index), quote=True)}' "
            "data-no-auto='true' data-restore-outlier-choice>"
            f"<span><b>Row {escape(str(index))}</b><small>{escape(details)}</small></span></label>"
        )
    return (
        "<div class='checks removed-outlier-list'>" + "".join(rows) + "</div>"
        "<div class='button-row'>"
        "<button class='button' id='restore-outliers-button' type='submit' formaction='/restore-outliers' "
        "formmethod='post' formnovalidate name='outlier_action' value='restore_selected' "
        "data-show-busy='Restoring selected rows...' disabled>Restore checked</button>"
        "<button class='button' type='submit' formaction='/restore-outliers' formmethod='post' formnovalidate "
        "name='outlier_action' value='restore_all' data-show-busy='Restoring all removed rows...'>Restore all</button>"
        "</div>"
    )


def _review_html(df: pd.DataFrame, spec: FigureSpec, fit=None) -> str:
    findings = review_figure(df, spec, selected_fit=fit)
    if not findings:
        return "<li><b>No major issues found.</b><br><span>The current figure passes the available checks.</span></li>"
    return "".join(
        f"<li><b>{escape(item.title)}</b><br><span>{escape(item.detail)}</span>"
        + (f"<br><span class='muted'>{escape(item.suggested_fix)}</span>" if item.suggested_fix else "")
        + "</li>"
        for item in findings
    )


def _axis_range_bounds(df: pd.DataFrame, spec: FigureSpec, axis: str) -> tuple[float, float]:
    try:
        unrestricted = replace(
            spec,
            x_range_min=None,
            x_range_max=None,
            y_range_min=None,
            y_range_max=None,
        )
        column = COMBINED_X_COL if axis == "x" else COMBINED_Y_COL
        if spec.y_cols and not spec.group_col:
            columns = (col for col in (spec.y_col, *spec.y_cols) if col not in spec.hidden_series)
            values = np.concatenate([_clean_series(df, unrestricted, col, None)[column].to_numpy(dtype=float)
                                     for col in columns])
        else:
            clean = _clean_series(df, unrestricted, spec.analysis_y_col or spec.y_col, spec.analysis_group)
            values = clean[column].to_numpy(dtype=float)
        if (axis == "x" and spec.log_x) or (axis == "y" and spec.log_y):
            values = values[values > 0]
        if len(values):
            minimum = float(np.min(values))
            maximum = float(np.max(values))
            if minimum == maximum:
                padding = max(abs(minimum) * 0.05, 0.5)
                minimum -= padding
                maximum += padding
                if ((axis == "x" and spec.log_x) or (axis == "y" and spec.log_y)) and minimum <= 0:
                    minimum = max(maximum / 1000.0, np.finfo(float).tiny)
            return minimum, maximum
    except Exception:
        pass
    return (0.1, 1.0) if ((axis == "x" and spec.log_x) or (axis == "y" and spec.log_y)) else (0.0, 1.0)


def _axis_range_limits(
    minimum: float,
    maximum: float,
    logarithmic: bool,
    requested_min: float | None = None,
    requested_max: float | None = None,
) -> AxisRangeLimits:
    if logarithmic:
        minimum = max(minimum, np.finfo(float).tiny) if np.isfinite(minimum) else 0.1
        maximum = max(maximum, minimum)
        if not np.isfinite(maximum):
            maximum = max(minimum * 10.0, 1.0)
        data_low = float(np.log10(minimum))
        data_high = float(np.log10(maximum))
        span = data_high - data_low
        basis = span if span > np.finfo(float).eps else np.log10(1.05) * 2.0
        view_padding = basis * 0.025 if span > np.finfo(float).eps else basis / 2.0
        domain_padding = max(basis * 0.5, np.log10(2.0))

        def transform(value: float) -> float:
            return float(np.log10(value))

        def restore(value: float) -> float:
            exponent = np.clip(
                value,
                np.log10(np.finfo(float).tiny),
                np.log10(np.finfo(float).max),
            )
            return float(10.0**exponent)

        valid_requested_min = (
            requested_min is not None and np.isfinite(requested_min) and requested_min > 0
        )
        valid_requested_max = (
            requested_max is not None and np.isfinite(requested_max) and requested_max > 0
        )
    else:
        data_low = minimum
        data_high = maximum
        span = data_high - data_low
        basis = span if span > np.finfo(float).eps else max(abs(minimum), 1.0)
        view_padding = basis * 0.025
        domain_padding = basis * 0.5

        def transform(value: float) -> float:
            return float(value)

        def restore(value: float) -> float:
            return float(value)

        valid_requested_min = requested_min is not None and np.isfinite(requested_min)
        valid_requested_max = requested_max is not None and np.isfinite(requested_max)

    default_low = data_low - view_padding
    default_high = data_high + view_padding
    view_low = transform(float(requested_min)) if valid_requested_min else default_low
    view_high = transform(float(requested_max)) if valid_requested_max else default_high
    if view_low >= view_high:
        view_low, view_high = default_low, default_high

    domain_low = min(data_low - domain_padding, view_low - basis * 0.25)
    domain_high = max(data_high + domain_padding, view_high + basis * 0.25)
    # Older saved URLs include the displayed (12-digit) bounds even when untouched.
    automatic = (
        f"{restore(view_low):.12g}" == f"{restore(default_low):.12g}"
        and f"{restore(view_high):.12g}" == f"{restore(default_high):.12g}"
    )
    return AxisRangeLimits(
        domain_min=restore(domain_low),
        domain_max=restore(domain_high),
        view_min=restore(view_low),
        view_max=restore(view_high),
        automatic=automatic,
    )


def _range_position(value: float, minimum: float, maximum: float, logarithmic: bool) -> int:
    if logarithmic:
        minimum, maximum, value = np.log10([minimum, maximum, value])
    if maximum <= minimum:
        return 0
    return int(round(np.clip((value - minimum) / (maximum - minimum), 0.0, 1.0) * 1000))


def _axis_range_control(
    axis: str,
    limits: AxisRangeLimits,
    logarithmic: bool,
) -> str:
    minimum, maximum = limits.domain_min, limits.domain_max
    lower, upper = limits.view_min, limits.view_max
    lower_position = _range_position(lower, minimum, maximum, logarithmic)
    upper_position = _range_position(upper, minimum, maximum, logarithmic)
    scale_name = "Logarithmic scale" if logarithmic else "Linear scale"
    return f"""
    <div class="axis-range" data-axis-range data-range-axis="{axis}" data-range-min="{minimum:.17g}" data-range-max="{maximum:.17g}" data-range-log="{str(logarithmic).lower()}" data-range-auto="{str(limits.automatic).lower()}">
      <div class="axis-range-heading"><b>{axis.upper()} range</b><span>{scale_name}</span></div>
      <div class="dual-range" style="--range-start:{lower_position / 10:.1f}%;--range-end:{upper_position / 10:.1f}%">
        <div class="dual-range-track" aria-hidden="true"></div>
        <input type="range" min="0" max="1000" step="1" value="{lower_position}" data-range-handle="lower" data-no-auto="true" aria-label="{axis.upper()} lower bound">
        <input type="range" min="0" max="1000" step="1" value="{upper_position}" data-range-handle="upper" data-no-auto="true" aria-label="{axis.upper()} upper bound">
      </div>
      <div class="range-bound-inputs">
        <label><span>Lower</span><input type="number" name="{axis}_range_min" value="{lower:.12g}" step="any" data-range-bound="lower"></label>
        <label><span>Upper</span><input type="number" name="{axis}_range_max" value="{upper:.12g}" step="any" data-range-bound="upper"></label>
      </div>
    </div>
    """


def _legend_options(selected: str) -> str:
    labels = {"best": "Automatic (best fit)"}
    return "".join(
        f"<option value='{location}'{_selected(location, selected)}>"
        f"{escape(labels.get(location, location.title()))}</option>"
        for location in LEGEND_LOCATIONS
    )


def _spreadsheet_column_name(position: int) -> str:
    name = ""
    value = position + 1
    while value:
        value, remainder = divmod(value - 1, 26)
        name = chr(65 + remainder) + name
    return name


def _data_table_html(
    df: pd.DataFrame,
    spec: FigureSpec,
    formulas: dict[tuple[str, str], str] | None = None,
    translate_text: Any | None = None,
    next_row: int | None = None,
) -> str:
    t = translate_text or (lambda text: text)
    preview = df.head(TABLE_PREVIEW_ROWS)
    header_parts: list[str] = []
    for position, column in enumerate(preview.columns):
        column_name = str(column)
        roles: list[str] = []
        if column_name == spec.x_col or column_name in spec.x_cols:
            roles.append("X")
        if column_name == spec.y_col or column_name in spec.y_cols:
            roles.append("Y")
        if (column_name in (spec.yerr_col, spec.xerr_col, spec.xerr_upper, spec.yerr_upper)
                or column_name in dict(spec.series_upper_errors).values()
                or column_name in dict(spec.series_errors).values()):
            roles.append("Uncertainty")
        if column_name == spec.group_col:
            roles.append("Group")
        role_text = " / ".join(roles)
        role_html = (
            f"<span class='sheet-column-role'>{escape(role_text)}</span>" if role_text else ""
        )
        letter = _spreadsheet_column_name(position)
        header_parts.append(
            "<th class='sheet-column-header' "
            f"data-sheet-column-header='{position}' data-column-name='{escape(column_name, quote=True)}'>"
            "<button class='sheet-column-selector' type='button' "
            f"data-sheet-column-select='{position}' title='{escape(t('Select this column for the graph'), quote=True)}' "
            f"aria-label='{escape(t('Select column'), quote=True)} {letter}: {escape(column_name, quote=True)}'>"
            f"<span class='sheet-column-letter'>{letter}</span>{role_html}</button>"
            "<input class='table-header-input' type='text' "
            f"data-table-name='table_column' data-no-auto='true' value='{escape(column_name, quote=True)}' "
            f"aria-label='Column {position + 1} name'>"
            f"<span role='separator' tabindex='0' class='column-edge' aria-label='Resize column {letter}' "
            "aria-orientation='vertical' title='Resize column or double-click to fit' aria-valuemin='66' aria-valuemax='600' aria-valuenow='138'></span></th>"
        )
    new_column_position = len(preview.columns)
    new_column_letter = _spreadsheet_column_name(new_column_position)
    header_parts.append(
        "<th class='sheet-column-header sheet-new-column' "
        f"data-sheet-column-header='{new_column_position}' data-column-name='' data-sheet-new-column>"
        "<button class='sheet-column-selector' type='button' "
        f"data-sheet-column-select='{new_column_position}' title='{escape(t('Select this column for the graph'), quote=True)}' "
        f"aria-label='{escape(t('Select column'), quote=True)} {new_column_letter}'>"
        f"<span class='sheet-column-letter'>{new_column_letter}</span></button>"
        "<input class='table-header-input' type='text' data-table-name='table_column' data-no-auto='true' "
        f"value='' aria-label='Column {new_column_position + 1} name'>"
        f"<span role='separator' tabindex='0' class='column-edge' aria-label='Resize column {new_column_letter}' "
        "aria-orientation='vertical' title='Resize column or double-click to fit' aria-valuemin='66' aria-valuemax='600' aria-valuenow='138'></span></th>"
    )
    header = "".join(header_parts)
    if next_row is None:
        next_row = _next_row_index(df)
    rows = []
    for position, (index, *row) in enumerate(preview.itertuples(name=None)):
        row_label = str(index)
        cell_html: list[str] = []
        for column_position, (column, value) in enumerate(zip(preview.columns, row, strict=True)):
            formula = (formulas or {}).get((row_label, str(column)), "")
            formula_attribute = (
                f" data-cell-formula='{escape(formula, quote=True)}'" if formula else ""
            )
            cell_html.append(
                "<td class='sheet-cell'><input class='table-cell-input' type='text' data-table-name='table_cell' "
                f"data-no-auto='true' value='{escape('' if pd.isna(value) else str(value), quote=True)}'"
                f"{formula_attribute} data-sheet-cell data-sheet-row='{position}' "
                f"data-sheet-column='{column_position}' "
                f"aria-label='Row {position + 1}, {escape(str(column), quote=True)}'>"
                "<span class='sheet-fill-handle' data-fill-handle draggable='true' aria-hidden='true'></span></td>"
            )
        cell_html.append(
            "<td class='sheet-cell sheet-new-column'><input class='table-cell-input' type='text' "
            "data-table-name='table_cell' data-no-auto='true' value='' data-sheet-cell "
            f"data-sheet-row='{position}' data-sheet-column='{new_column_position}' "
            f"aria-label='Row {position + 1}, {new_column_letter}'>"
            "<span class='sheet-fill-handle' data-fill-handle draggable='true' aria-hidden='true'></span></td>"
        )
        cells = "".join(cell_html)
        rows.append(
            f"<tr data-row-id='{escape(row_label, quote=True)}'>"
            f"<th class='sheet-row-header' scope='row' title='Source row: {escape(row_label, quote=True)}'>"
            f"<button type='button' data-sheet-row-select='{position}' aria-label='Select row {position + 1}'>{position + 1}</button>"
            f"<input type='hidden' data-table-name='table_row_position' "
            f"data-no-auto='true' value='{position}'></th>{cells}</tr>"
        )
    note = (
        f"<div class='note sheet-pages' data-sheet-pages{'' if len(df) > len(preview) else ' hidden'}>"
        "<button type='button' data-sheet-page='-1' data-phone-icon='previous' aria-label='Previous rows' title='Previous rows' disabled></button>"
        f"<span role='status'>1&#8211;{len(preview):,} of {len(df):,} rows</span>"
        "<button type='button' data-sheet-page='1' data-phone-icon='arrow' aria-label='Next rows' title='Next rows'></button></div>"
    )
    return (
        f"<div class='table-editor' data-row-limit='{grid.MAX_BLOCK_ROWS}' data-growth-limit='{TABLE_GROWTH_CELLS}' "
        f"data-page-size='{grid.PAGE}' data-sheet-version='{grid.version(df, formulas or {})}' "
        f"data-next-row='{next_row}' data-total-rows='{len(df)}' "
        f"data-formula-functions='{escape(json.dumps(FUNCTIONS, separators=(',', ':')), quote=True)}'>"
        f"<input type='hidden' name='marked_rows' value='{escape(_pack_rows(spec.table_highlight_rows), quote=True)}'>"
        "<div class='table-toolbar' role='toolbar' aria-label='Spreadsheet actions'>"
        "<button class='icon-button' type='button' data-icon='undo' title='Undo' aria-label='Undo' disabled>Undo</button>"
        "<button class='icon-button' type='button' data-icon='redo' title='Redo' aria-label='Redo' disabled>Redo</button>"
        "<button class='icon-button' type='button' data-icon='row' title='Add row' aria-label='Add row'>Add row</button>"
        "<button class='icon-button' type='button' data-icon='column' title='Add column' aria-label='Add column'>Add column</button>"
        "<button class='icon-button' type='button' data-icon='more' data-sheet-menu title='Sheet actions' aria-haspopup='dialog' aria-label='Sheet actions'>Sheet actions</button>"
        "<button type='button' class='plain-action sheet-find' data-find-cell title='Find in table (Ctrl+F)' aria-label='Find in table' data-phone-icon='search'></button>"
        "<button type='button' class='plain-action sheet-function' data-formula-picker title='Insert a function'><span data-phone-icon='sum'></span>Functions</button>"
        "<span class='sheet-divider'></span>"
        "<button class='button compact' type='button' data-icon='highlight' aria-label='Highlight' data-mark-rows aria-pressed='false' title='Highlight selected rows on the figure'>Highlight</button>"
        "<button class='button compact primary' type='button' data-icon='chart' data-sheet-role='chart' title='Plot the selected range'>"
        f"{escape(t('Make chart'))}</button>"
        "<span class='table-toolbar-spacer'></span>"
        "<button class='plain-action sheet-watch' type='button' data-lesson='select-chart-range' title='Watch how to chart a selection'><span data-phone-icon='play'></span>Chart a range</button>"
        "<span class='table-inline-error' id='table-inline-error' role='alert' hidden></span>"
        "<span class='table-save-state' id='table-save-state' role='status'>Saved automatically</span>"
        "</div>"
        "<div class='sheet-column-actions' id='sheet-column-actions' role='toolbar' aria-label='Graph column actions' hidden>"
        f"<strong id='sheet-column-selection'>{escape(t('Select column headers to build the graph'))}</strong>"
        f"<button class='button compact' type='button' data-sheet-role='x'>{escape(t('Set as X'))}</button>"
        f"<button class='button compact' type='button' data-sheet-role='y'>{escape(t('Set as Y'))}</button>"
        f"<button class='button compact' type='button' data-sheet-role='series'>{escape(t('Add series'))}</button>"
        f"<button class='button compact' type='button' data-sheet-role='uncertainty'>{escape(t('Use as uncertainty'))}</button>"
        "<button class='button compact pro-only' type='button' data-sheet-role='group'>Group by column</button>"
        "</div>"
        "<div class='formula-bar'><input class='cell-reference' id='sheet-cell-reference' type='text' data-no-auto='true' "
        "value='A1' aria-label='Cell or range address' title='Go to a cell or range, for example B2 or A1:C5' autocomplete='off' spellcheck='false'>"
        "<button type='button' class='formula-list' aria-label='Insert function' aria-haspopup='listbox' title='Insert function'>fx</button>"
        "<input id='sheet-formula-input' type='text' data-no-auto='true' placeholder='Value or formula, e.g. =AVERAGE(A1:A5)' aria-label='Selected cell value' spellcheck='false' autocomplete='off'>"
        "<button type='button' class='phone-range' data-phone-icon='range' title='Select range' aria-label='Select range' aria-pressed='false'>Range</button></div>"
        "<div class='table-wrap'><table class='data-table' aria-label='Editable data spreadsheet'><thead><tr>"
        "<th class='sheet-corner-header'><button type='button' data-select-all title='Select all' aria-label='Select all'></button></th>"
        f"{header}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
        f"<div class='sheet-footer'>{note}<span class='sheet-selection-status' data-selection-status></span><span id='sheet-summary'></span></div></div>"
    )


def _render_upload_page(error: str = "", *, mode: str = "Simple", language: str = "English", theme: str = "System") -> bytes:
    language = language if language in LANGUAGES else "English"

    def t(text: str) -> str:
        return translate(text, language)

    error_html = f"<div class='alert'>{escape(error)}</div>" if error else ""
    build_ai = (
        '<button type="button" class="create-item startup-ai" data-help-chat data-build-graph '
        'data-analytics-event="homepage_build_graph"><span data-phone-icon="sparkles"></span>'
        '<strong>Build graph with AI</strong><small>Attach a table, photo or PDF</small></button>'
        if help_chat.enabled() else ""
    )
    body = f"""
    <main class="upload-page">
      {site_header("app")}
      <section class="startup">
        <div class="start-heading"><h1>Start a graph</h1>
          <button type="button" class="plain-action" data-start-preferences aria-expanded="false" aria-controls="workspace-options">
            <span data-phone-icon="controls"></span><span id="mode-summary">{escape(t(mode))}</span><span data-phone-icon="expand"></span>
          </button>
        </div>
        <div class="startup-card">
          {error_html}
          <form method="post" action="/upload" enctype="multipart/form-data" id="upload-form">
            <input type="hidden" name="workspace_mode" id="startup-mode" value="{escape(mode, quote=True)}">
            <div class="create-items">
              <button class="create-item new-sheet" type="submit" formaction="/new" formmethod="post" formnovalidate data-start-blank="true" data-analytics-event="homepage_blank_table" title="{escape(t('Start with blank table'), quote=True)}">
                <span data-phone-icon="plus"></span><strong>{'Blank table' if language == 'English' else escape(t('Start with blank table'))}</strong>
                <small>Enter your own values</small>
              </button>
              {build_ai}
              <label class="create-item upload-sheet" for="file-select">
                <span data-phone-icon="upload"></span>
                <strong>{escape(t('Open data file'))}</strong>
                <small>CSV, TSV, XLSX, .figurecheck</small>
                <input id="file-select" type="file" name="datafile" aria-label="CSV, TSV or Excel file" accept=".csv,.tsv,.tab,.xlsx,.figurecheck" required data-analytics-event="homepage_upload">
              </label>
              <button class="create-item paste-sheet" type="button" id="paste-open">
                <span data-phone-icon="clipboard"></span><strong>Paste data</strong><small>From Excel or Google Sheets</small>
              </button>
              <noscript><button type="submit">{escape(t('Open data file'))}</button></noscript>
            </div>
            <section class="workspace-options" id="workspace-options" aria-label="Workspace preferences" hidden>
              <h2>{escape(t('Choose your workspace'))}</h2>
            <div class="mode-choices startup-mode">
              <label class="mode-choice"><input type="radio" name="mode_choice" value="Simple"{_checked_attr(mode == 'Simple')}><span><strong>{escape(t('Simple'))}</strong><small>{escape(t('Core plotting and export'))}</small></span></label>
              <label class="mode-choice"><input type="radio" name="mode_choice" value="Pro"{_checked_attr(mode == 'Pro')}><span><strong>{escape(t('Pro'))}</strong><small>{escape(t('All tools and statistics'))}</small></span></label>
            </div>
              <p class="note">You can switch modes later in Settings without changing your data.</p>
              <div class="startup-grid">
                <div class="stack-field"><label>{escape(t('Language'))}</label><select name="language">{_options(list(LANGUAGES), language)}</select></div>
                <div class="stack-field"><label>{escape(t('Theme'))}</label><select name="theme" id="startup-theme">{_options(list(THEMES), theme)}</select></div>
              </div>
            </section>
          </form>
        </div>
        <section class="start-group" id="recent-projects" hidden>
          <div class="shelf-title"><h2>Recent on this device</h2><button class="plain-action" type="button" data-open-saves>All saves <span data-phone-icon="next"></span></button></div>
          <div data-recent></div>
        </section>
        <section class="start-group learn-first">
          <div class="shelf-title"><h2>Learn by doing</h2>
            <a href="/tutorial" data-analytics-event="homepage_tutorials">All tutorials <span data-phone-icon="next"></span></a></div>
          {video_shelf(("getting-started", "average-trials", "first-trend-line", "save-and-reopen"), practice=True)}
        </section>
        <nav class="startup-resources" aria-label="Resources">
          <form action="/tutorial/start" method="post"><button class="inline-link" name="slug" value="getting-started">Try a guided example</button></form>
          <a href="/science">Science labs</a>
          <a href="/#windows">FigureCheck for Windows</a>
          <a href="/tutorial" data-help-chat>Help chat</a>
        </nav>
        <p class="build-note">FigureCheck {'Offline' if os.getenv("FIGURECHECK_OFFLINE") == "1" else 'Web'} {escape(build_label())}</p>
      </section>
      <dialog class="studio-dialog" id="paste-dialog" aria-labelledby="paste-heading">
        <header><h2 id="paste-heading">Paste data</h2><button aria-label="Close" type="button" data-phone-icon="close" data-dismiss></button></header>
        <label>Table with two or more numeric columns<textarea rows="7" id="paste-values" placeholder="Time,Distance&#10;0,0&#10;1,3&#10;2,6"></textarea></label>
        <p role="alert" hidden></p>
        <button type="button" class="button primary" id="paste-plot">Plot data</button>
      </dialog>
    </main>
    """
    return page(
        "Free Scientific Graph Maker and Curve Fitting Tool | FigureCheck",
        body,
        theme=theme,
        mode=mode,
        description=(
            "Create publication-ready scientific graphs online from CSV, TSV, XLSX, or a "
            "built-in spreadsheet, with curve fitting, statistics, and reproducible exports."
        ),
        canonical_path="/app",
        image_path="/static/examples/scientific-scatter-plot-with-error-bars.png",
        og_type="website",
        structured_data={
            "@context": "https://schema.org",
            "@type": "SoftwareApplication",
            "name": "FigureCheck",
            "applicationCategory": "EducationalApplication",
            "operatingSystem": "Web, Windows, macOS",
            "url": "https://figurecheck.app/app",
            "description": (
                "No-code scientific plotting with fitting, statistics, figure review, and "
                "reproducible export tools."
            ),
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            "featureList": [
                "Scientific graph maker",
                "Curve fitting and residual analysis",
                "Error bars and uncertainty calculations",
                "Reproducible figure and Python exports",
            ],
        },
    ).encode("utf-8")


def _inspect_figure(body: bytes) -> bytes:
    query = parse_qs(body.decode("utf-8"), keep_blank_values=True)
    session = SESSIONS.get(_first(query, "sid"))
    if not session:
        raise ValueError("The data session has expired.")
    sheet = workflow.view(session, query)["df"]
    spec = _preview_spec(_spec_from_query(sheet, query, session.get("filename")), query)
    data = _plot_rows(sheet, query)
    if "locate_row" in query:
        try:
            row = int(_first(query, "locate_row"))
        except ValueError:
            row = 0
        if not 1 <= row <= len(sheet):
            raise ValueError("Choose a row in the current table.")
        result = inspect_plot.inspect(data, spec, 0, 0, .01, locate=str(sheet.index[row - 1]))
    else:
        result = inspect_plot.inspect(data, spec, float(_first(query, "u")),
                                      float(_first(query, "v")), float(_first(query, "radius")))
    if result.get("kind") == "point":
        result["row"] = int(sheet.index.map(str).get_loc(result["key"])) + 1
    return json.dumps(result, allow_nan=False).encode()


def _refresh_figure(body: bytes) -> bytes:
    query = parse_qs(body.decode("utf-8"), keep_blank_values=True)
    sid = _first(query, "sid")
    session = SESSIONS.get(sid)
    if not session:
        return json.dumps({"error": "Session expired. Reopen your saved project."}).encode()
    try:
        # A proposed edit must not change saved settings, analysis history or active row choices.
        if _first(query, "preview_only") == "1":
            session = {**session, "analysis_history": list(session.get("analysis_history", [])),
                       "_plot_states": dict(session.get("_plot_states", {}))}
        if "append_calculation" in query or "undo_calculation" in query:
            candidate, _ = _calculation_change(session, query)
            session = {**session, "df": candidate}
        return _render_app_page(sid, session["df"], query, session.get("filename"), session, refresh=True)
    except ValueError as exc:
        return json.dumps({"error": str(exc)}).encode()


def _axis_setup(axis: str, cols: list[str], spec: FigureSpec) -> str:
    """Keep an ordinary column selection separate from optional derived values."""
    x = axis == "x"
    letter = axis.upper()
    column = spec.x_col if x else spec.y_col
    operation = spec.x_calc_op if x else spec.y_calc_op
    other = spec.x_calc_col if x else spec.y_calc_col
    transform = spec.x_transform if x else spec.y_transform
    operators = {"None": "Just this column", "+": "Add (+)", "-": "Subtract (−)", "*": "Multiply (×)", "/": "Divide (÷)"}
    return f"""
      <div class="field-row axis-column">
        <label for="{axis}-column">{'Horizontal (X)' if x else 'Vertical (Y)'}</label>
        <select id="{axis}-column" name="{axis}_col">{_options(cols, column)}</select>
      </div>
      <details class="axis-math pro-only" data-axis-math="{axis}"{' open' if operation != 'None' or transform != 'None' else ''}>
        <summary>Calculate {letter} from columns</summary>
        <div class="field-row"><label for="{axis}-op">Calculation</label>
          <select id="{axis}-op" name="{axis}_calc_op">{_options(AXIS_OPERATIONS, operation, labels=operators)}</select></div>
        <div class="field-row" data-operand{' hidden' if operation == 'None' else ''}>
          <label for="{axis}-other">Second column</label>
          <select id="{axis}-other" name="{axis}_calc_col">{_options(cols, other or '', True)}</select>
        </div>
        <div class="field-row"><label for="{axis}-function">Apply a function</label>
          <select id="{axis}-function" name="{axis}_transform">{_options(AXIS_TRANSFORMS, transform)}</select></div>
        <p class="note" data-expression aria-live="polite"></p>
      </details>"""


def _render_app_page(
    sid: str,
    df: pd.DataFrame,
    query: dict[str, list[str]],
    filename: str | None,
    session: dict[str, Any] | None = None,
    *,
    refresh: bool = False,
) -> bytes:
    original_session = session
    uid = workflow.key(query)
    if uid and session:
        session = workflow.view(session, query)
        df = session["df"]
    settings = _settings_from_query(query, session)
    spec = _spec_from_query(df, query, filename)
    table_error = _first(query, "table_error")
    table_error_html = (
        f'<div class="alert table-error" role="alert">{escape(table_error)}</div>'
        if table_error
        else ""
    )
    table_formulas = session.get("table_formulas", {}) if session else {}

    def t(text: str) -> str:
        return translate(text, settings.language)

    sheet = df
    df = _plot_rows(sheet, query)
    row_ids = _sheet_rows(query, "plot_rows")
    row_filter = (
        f'<div class="sheet-filter"><span>Plotting {len(df):,} of {len(sheet):,} rows</span>'
        '<button type="button" class="button compact" data-clear-plot>Show all rows</button></div>'
        if row_ids else ""
    )
    choices = _series_choices(df, spec)
    current_token = _current_series_token(spec)
    if choices and current_token not in {choice.token for choice in choices}:
        choice = choices[0]
        if spec.other_fits is None:
            spec = replace(spec, analysis_y_col=choice.y_col, analysis_group=choice.group)
        else:
            spec = series_fits.select(spec, choice.y_col, choice.group)
        current_token = choice.token
    if spec.other_fits is None:
        spec = series_fits.migrate(spec, ((c.y_col, c.group) for c in choices))

    if choices:
        default_a = settings.study_series_a or choices[0].token
        default_b = settings.study_series_b or next((c.token for c in choices if c.token != default_a), "")
        settings = replace(settings, study_series_a=default_a, study_series_b=default_b)

    image_extension = settings.export_format.casefold()
    figure_download_name = f"figurecheck-v{WEB_VERSION}-figure.{image_extension}"
    code_download_name = f"figurecheck-v{WEB_VERSION}-plot.py"
    stats_download_name = f"figurecheck-v{WEB_VERSION}-statistics.csv"
    cols = _editor_columns(sheet)
    all_cols = [str(column) for column in sheet.columns]
    fit_summary, fit = _fit_summary(df, spec)
    fit_check, fit_state = _fit_check_text(df, spec)
    stats_overview, outlier_candidates, suggested_outlier_rows = _statistics_html(df, spec, fit)
    if session is not None:
        session["suggested_outlier_rows"] = tuple(suggested_outlier_rows)
    suggested_row_set = set(suggested_outlier_rows)
    if any(row not in suggested_row_set for row in spec.selected_outlier_rows):
        spec = replace(
            spec,
            selected_outlier_rows=tuple(
                row for row in spec.selected_outlier_rows if row in suggested_row_set
            ),
        )
    figure_id = figures.id_for(query)
    query_string = _query_from_spec(sid, spec, settings) + "&" + urlencode({"figure_id": figure_id})
    if uid:
        query_string += "&" + urlencode({"analysis_id": uid})
    if row_ids:
        query_string += "&" + urlencode({"plot_rows": _pack_rows(row_ids)})
    short_query = figures.compact(original_session, query_string)
    removed_outliers = "" if refresh else _removed_outliers_html(session)
    comparison = _comparison_html(df, spec, choices, settings)
    selected_rows = _clean_series(df, spec, spec.analysis_y_col or spec.y_col, spec.analysis_group)
    train = included_fit_rows(selected_rows, spec.excluded_fit_rows)
    has_points = bool(choices) and (
        not selected_rows.empty or any(
            not _clean_series(df, spec, choice.y_col, choice.group).empty
            for choice in choices if choice.token != current_token
        )
    )
    has_data = has_points or _has_table_data(sheet)
    models, simulation = study(train, spec)
    if original_session is not None and "append_calculation" not in query and "undo_calculation" not in query:
        workflow.record_fit(original_session, spec, fit, models, uid)
    model_table = research.model_table(models, spec)
    regression = research.results(fit) + research.influence_table(fit, train)
    simulated = research.simulation_table(simulation)
    findings_html = _review_html(df, spec, fit)
    x_data_min, x_data_max = _axis_range_bounds(df, spec, "x")
    y_data_min, y_data_max = _axis_range_bounds(df, spec, "y")
    x_limits = _axis_range_limits(
        x_data_min,
        x_data_max,
        spec.log_x,
        spec.x_range_min,
        spec.x_range_max,
    )
    y_limits = _axis_range_limits(
        y_data_min,
        y_data_max,
        spec.log_y,
        spec.y_range_min,
        spec.y_range_max,
    )
    x_range_control = _axis_range_control("x", x_limits, spec.log_x)
    y_range_control = _axis_range_control("y", y_limits, spec.log_y)
    reference_available = bool((session or {}).get("reference"))
    tutorial_slug = str((session or {}).get("tutorial_slug") or "")
    tour_steps = tutorial_tour_steps(tutorial_slug)
    if tour_steps:
        tour_payload = json.dumps(
            {
                "slug": tutorial_slug,
                "sid": sid,
                "steps": [vars(step) for step in tour_steps],
            },
            ensure_ascii=False,
            separators=(",", ":"),
        ).replace("</", "<\\/")
        tour_button = (
            '<button class="toolbar-button tutorial-guide-button" id="tutorial-guide-button" '
            'type="button" data-no-auto="true">Guide</button>'
        )
        tour_html = f"""
        <script type="application/json" id="tutorial-tour-data">{tour_payload}</script>
        <div class="tutorial-tour" id="tutorial-tour" hidden>
          <button type="button" aria-label="Inspect the highlighted point" id="tutorial-point" hidden></button>
          <div class="tutorial-tour-spot" hidden></div>
          <div class="tutorial-tour-backdrop"></div>
          <section class="tutorial-tour-popover" id="tutorial-tour-popover" role="dialog" aria-modal="true" aria-labelledby="tutorial-tour-title" aria-describedby="tutorial-tour-text">
            <div class="tutorial-tour-header">
              <span class="tutorial-tour-progress" id="tutorial-tour-progress">Step 1</span>
              <button class="tutorial-tour-skip" id="tutorial-tour-skip" type="button">Skip guide</button>
            </div>
            <h2 id="tutorial-tour-title"></h2>
            <p id="tutorial-tour-text"></p>
            <div class="tutorial-tour-actions">
              <button type="button" class="plain-action" data-lesson="{escape(tutorial_slug, quote=True)}"><span data-phone-icon="play"></span>Watch</button>
              <button class="button compact" id="tutorial-tour-back" type="button">Back</button>
              <button class="button compact primary" id="tutorial-tour-next" type="button">Next</button>
            </div>
          </section>
        </div>
        """
    else:
        tour_button = ""
        tour_html = ""
    requested_workspace = _choice(
        _first(query, "workspace", "figure"),
        ("figure", "figure-2", "figure-3", "figure-4", "data", "reference", "results"),
        "figure",
    )

    series_visibility = "".join(
        "<label class='check-row'>"
        f"<input type='checkbox' name='visible_series' value='{escape(choice.label, quote=True)}'"
        f"{_checked_attr(choice.label not in spec.hidden_series and choice.y_col not in spec.hidden_series)}>"
        f"<span>{escape(choice.label)}</span></label>"
        for choice in _series_choices(df, replace(spec, hidden_series=()), visible_only=False)
    ) or "<p class='muted'>No plotted series.</p>"
    errors = dict(spec.series_errors)
    x_columns = _checkboxes("x_cols", cols, spec.x_cols,
                            {spec.x_col, spec.y_col, spec.yerr_col or "", *spec.y_cols, *errors.values()})
    error_rows = "".join(
        f'<div class="field-row"><label for="series-error-{i}">{escape(t("Error bars"))}: {escape(col)}</label>'
        f'<select id="series-error-{i}" name="yerr_for:{escape(col, quote=True)}" data-error-series="{escape(col, quote=True)}">'
        f'{_options([c for c in cols if c != col], errors.get(col, ""), True)}</select></div>'
        f'<div class="field-row pro-only"{" hidden" if not errors.get(col) else ""}><label>Upper error: {escape(col)}</label>'
        f'<select name="yerr_plus:{escape(col, quote=True)}">{_options(cols, dict(spec.series_upper_errors).get(col, ""), True)}</select></div>'
        for i, col in enumerate(spec.y_cols)
    )
    y_columns = _checkboxes("y_cols", cols, spec.y_cols, {spec.x_col, *spec.x_cols, spec.y_col})
    if refresh:
        # Only send the new plot and its dependent results. The user's editor stays mounted.
        preview = _preview_spec(spec, query)
        fig, _ = create_figure(df, preview, selected_fit=fit, comparison=models)
        buffer = BytesIO()
        try:
            _draw_preview(fig, buffer)
            plotted = _plotted_columns(fig)
        finally:
            fig.clear()
        if session is not None:
            session["settings"] = dict(_settings_pairs(settings))
        return json.dumps({
            "png": b64encode(buffer.getvalue()).decode("ascii"),
            "plotted": plotted, "has_data": has_data, "has_points": has_points and bool(plotted),
            "query": query_string, "short_query": short_query,
            "fit_controls": series_fits.values(spec),
            "selectors": {
                "analysis_series": _series_select_options(choices, current_token),
                "study_series_a": _series_select_options(choices, settings.study_series_a),
                "study_series_b": _series_select_options(choices, settings.study_series_b),
            },
            "parts": {
                "regression": regression, "model-table": model_table, "simulation": simulated,
                "fit": fit_summary, "group-values": _group_value_checkboxes(df, spec),
                "x-columns": x_columns, "y-columns": y_columns, "visibility": series_visibility,
                "series-errors": error_rows,
                "overview": stats_overview, "candidates": outlier_candidates, "excluded": _excluded_fit_html(df, spec),
                "comparison": comparison, "review": findings_html, "bounds": x_range_control + y_range_control,
                "filter": row_filter,
            },
            "check": fit_check, "state": fit_state,
            "copy": (fit.copy_text or fit.equation) if fit else "",
            "export_format": settings.export_format, "filename": figure_download_name,
            "can_include": bool(spec.excluded_fit_rows),
        }).encode()
    extra_figure_panes = "".join(
        f'<section class="workspace-page figure-workspace" data-workspace-page="figure-{number}">'
        f'<header class="workspace-pane-header"><strong>{escape(t("Figure"))} {number}</strong>'
        f'<button type="button" data-close-workspace-pane="figure-{number}" '
        f'aria-label="Close Figure {number} pane" title="Close pane">&#215;</button></header>'
        f'<div class="figure-surface"><img class="plot-preview" id="plot-preview-{number}" '
        f'data-live-src="/plot?{short_query}" '
        f'alt="Figure preview {number}"></div></section>'
        for number in range(2, 5)
    )

    body = f"""
    <form class="app-shell" id="figure-form" method="get" action="/app"
          data-publication="{escape(json.dumps(PUBLICATION_SETTINGS), quote=True)}"
          data-has-data="{int(has_data)}" data-has-points="{int(has_points)}">
      <input type="hidden" name="sid" value="{escape(sid, quote=True)}">
      <input type="hidden" name="figure_id" value="{escape(figure_id)}">
      <input type="hidden" name="series_fits" value="{escape(series_fits.encode(spec.other_fits), quote=True)}"
             data-fit-defaults="{escape(json.dumps(series_fits.values(series_fits.DEFAULT)), quote=True)}">
      <input type="hidden" name="analysis_id" value="{escape(uid, quote=True)}">
      <input type="hidden" name="settings_present" value="1">
      <input type="hidden" name="guides" value="{escape(help_graph.guide_value(spec.guides), quote=True)}">
      <input type="hidden" name="series_visibility_present" value="1">
      <input type="hidden" name="plot_rows" value="{escape(_pack_rows(row_ids), quote=True)}">
      <input type="hidden" name="active_tab" id="active-tab" value="{escape(settings.active_tab, quote=True)}">
      <input type="hidden" name="workspace" id="active-workspace" value="{escape(requested_workspace, quote=True)}">
      {brand_row(t('Settings'), t('Tutorials'), tour_button,
                 (original_session or {}).get("project_name") or (filename or 'Untitled table').rsplit(".", 1)[0])}
      <aside class="controls" id="chart-editor" aria-label="Chart editor">
        <div class="controls-inner">
          <header class="controls-header">
          <div class="editor-heading"><strong>Chart editor</strong>
            <button type="button" class="plain-action" data-lesson="select-chart-range" data-editor-video
                title="Watch a short example"><span data-phone-icon="play"></span>Watch</button>
            <button type="button" class="plain-action" data-collapse-editor aria-label="Close editor"
                title="Close editor" data-phone-icon="close"></button>
          </div>
          <nav class="control-tabs" aria-label="Edit your graph">
            <button class="tab-button" type="button" data-tab="data" title="Choose columns and error bars">{'Setup' if settings.language == 'English' else escape(t('Data'))}</button>
            <button class="tab-button" type="button" data-tab="graph" title="Change titles, colors and scales">{'Style' if settings.language == 'English' else escape(t('Graph'))}</button>
            <button class="tab-button" type="button" data-tab="fit" title="Add a line or curve">{escape(t('Fit'))}</button>
            <button class="tab-button" type="button" data-tab="stats" title="Check for unusual points or compare data">{escape(t('Stats'))}</button>
            <button class="tab-button" type="button" data-tab="export" title="Review and download your graph">{escape(t('Export'))}</button>
          </nav>
          </header>

          <div data-part="filter">{row_filter}</div>
          <section class="control-page" data-page="data">
            <section class="first-sheet">
              <h2>Your first graph</h2>
              <p>Put the values you change in X and the measurements in Y. For example, time and distance.</p>
              <button type="button" class="button primary" data-open-workspace="data" data-start-entry data-icon="sheet">Enter data</button>
              <button class="inline-link" type="submit" form="first-example">Try a guided example in a new project</button>
            </section>
            <div class="plot-setup">
              <fieldset class="control-section" id="series-editor">
                <legend>What to plot</legend>
                <p class="note" data-no-pairs>Choose two columns with numbers on the same rows, or check the visible range in Style.</p>
                {_axis_setup("x", cols, spec)}
                {_axis_setup("y", cols, spec)}
                <div id="extra-series-list"></div>
                <button type="button" class="button" id="add-series" data-icon="plus" aria-expanded="false" aria-controls="series-choices">Add another Y column</button>
                <div id="series-choices" hidden>
                  <p class="note">Each Y column gets its own color and can have its own fit.</p>
                  <div class="checks" data-part="y-columns">{y_columns}</div>
                  <button type="button" class="inline-link" data-open-workspace="data">Edit columns in the table</button>
                </div>
              </fieldset>
              {research_data.source_panel(original_session or {})}
              <details class="setup-option" id="error-columns"{' open' if spec.yerr_col or spec.xerr_col or spec.series_errors else ''}>
                <summary>{escape(t('Error bars'))} <span>Measurement uncertainty</span></summary>
                <p class="note">For 12 ± 0.5, choose the column containing 0.5. Leave blank if you have no uncertainty values.</p>
                <div class="field-row"><label for="yerr">Y error: <span data-primary-y>{escape(spec.y_col)}</span></label><select name="yerr_col" id="yerr">{_options(cols, spec.yerr_col or '', True)}</select></div>
                <div data-part="series-errors">{error_rows}</div>
              <details class="analysis-fold"{' open' if spec.xerr_col or spec.yerr_upper else ''}>
                <summary>X and asymmetric errors</summary>
                <div class="field-row"><label for="xerr">X error (± or −)</label><select name="xerr_col" id="xerr">{_options(cols, spec.xerr_col or '', True)}</select></div>
                <div class="field-row"><label for="xplus">Upper X error (+)</label><select name="xerr_upper" id="xplus">{_options(cols, spec.xerr_upper or '', True)}</select></div>
                <div class="field-row"><label for="yplus">Upper Y error (+)</label><select name="yerr_upper" id="yplus">{_options(cols, spec.yerr_upper or '', True)}</select></div>
                <p class="note">For unequal errors such as −0.2 and +0.4, enter 0.2 in the usual error column and 0.4 in the upper one. Use the same units as your plotted values. X errors apply to all series.</p>
              </details>
              </details>
              <details class="setup-option pro-only"{' open' if spec.group_col else ''}>
                <summary>Group by category <span>Use a different color for each group</span></summary>
              <div class="field-row pro-only"><label for="group-column">Group by column</label><select id="group-column" name="group_col" aria-describedby="group-hint">{_options(all_cols, spec.group_col or '', True)}</select></div>
              <p class="note pro-only" id="group-hint">Split the same X and Y points by category. For example, grouping by Treatment gives Control and Treated their own colors and fits.</p>
              <div id="merge-series" class="pro-only">
              <div class="field-row"><label>{escape(t('Merge label'))}</label><input type="text" name="group_label" value="{escape(spec.group_label, quote=True)}" placeholder="Example: Treatment A"></div>
              <h3>{escape(t('Values for this merge group'))}</h3><div class="checks" data-part="group-values">{_group_value_checkboxes(df, spec)}</div>
              </div>
              </details>
              <details class="setup-option pro-only"{' open' if spec.x_cols else ''}>
                <summary>Use different X columns</summary>
                <p class="note">Each Y column uses the last selected X to its left in the table. All series share a scale.</p>
                <div class="checks" data-part="x-columns">{x_columns}</div>
              </details>
              <details class="setup-option"{' open' if uid else ''}>
                <summary>Process data <span>Calculations and history</span></summary>
                <p class="note">Average repeated measurements or calculate new values while keeping your original table.</p>
                {workflow.tools(session or {}, uid)}
              </details>
            </div>
            <div class="data-actions">
              <a class="button" data-icon="upload" href="/app">{escape(t('Open data file'))}</a>
              <button type="button" class="button" data-icon="{'sparkles' if help_chat.enabled() else 'tutorials'}" data-help-chat>{'Ask AI' if help_chat.enabled() else 'Get help'}</button>
            </div>
            <details class="setup-option plot-setup">
              <summary>More data options</summary>
              <a class="button" href="/app?{urlencode([('sid', sid), ('analysis_id', uid), ('figure_id', figure_id), *_settings_pairs(settings)])}" data-show-busy="Auto-detecting graph setup...">{escape(t('Auto-detect graph setup'))}</a>
            <button class="button" data-icon="sheet" type="button" data-open-workspace="data">{escape(t('Open data table'))}</button>
            <button class="button pro-only" data-icon="reference" id="reference-button" type="button">{escape(t('Open reference graph PNG'))}</button>
            <input id="reference-file" type="file" accept=".png,image/png" hidden data-no-auto="true">
            </details>
          </section>

          <section class="control-page" data-page="graph">
            <fieldset class="control-section"><legend>Chart and labels</legend>
              <div class="field-row"><label>{escape(t('Type'))}</label><select name="graph_type">{_options(list(GRAPH_TYPES), spec.graph_type)}</select></div>
              <div class="field-row"><label>{escape(t('Title'))}</label><input type="text" name="title" value="{escape(spec.title, quote=True)}"></div>
              <div class="field-row"><label>{escape(t('X-axis label'))}</label><input type="text" name="x_label" value="{escape(spec.x_label, quote=True)}"></div>
              <div class="field-row"><label>{escape(t('Y-axis label'))}</label><input type="text" name="y_label" value="{escape(spec.y_label, quote=True)}"></div>
            </fieldset>
            <details class="setup-option legend-controls"><summary>Legend <span>Names and position</span></summary>
              <input type="hidden" name="legend_settings_present" value="1">
              <label class="check-row"><input type="checkbox" name="show_legend" value="1"{_checked_attr(spec.show_legend)}><span>Show legend</span></label>
              <label class="check-row"><input type="checkbox" name="show_data_legend" value="1"{_checked_attr(spec.show_data_legend)}><span>Show data in legend</span></label>
              <div class="field-row"><label>Data legend label</label><input type="text" name="data_label" value="{escape(spec.data_label, quote=True)}" placeholder="Data"></div>
              <div class="field-row"><label>Legend position</label><select name="legend_location">{_legend_options(spec.legend_location)}</select></div>
            </details>
            <details class="setup-option"><summary>Range and axes <span>Zoom, reverse or use a log scale</span></summary>
              <label class="check-row"><input type="checkbox" name="log_x" value="1"{_checked_attr(spec.log_x)}><span>{escape(t('Log x'))}</span></label>
              <label class="check-row"><input type="checkbox" name="log_y" value="1"{_checked_attr(spec.log_y)}><span>{escape(t('Log y'))}</span></label>
              <label class="check-row"><input type="checkbox" name="invert_y_axis" value="1"{_checked_attr(spec.invert_y_axis)}><span>{escape(t('Invert y-axis'))}</span></label>
              <div data-part="bounds">{x_range_control}{y_range_control}</div>
            </details>
            <details class="setup-option"><summary>Colors and visible series</summary>
              <div class="field-row"><label>Data color</label><input type="color" name="data_color" value="{escape(spec.data_color, quote=True)}"></div>
              <div class="field-row"><label>Fit color</label><input type="color" name="fit_color" data-auto-color="{int(not spec.fit_color)}" value="{escape(spec.fit_color or spec.data_color, quote=True)}"></div>
              <div class="field-row pro-only"><label>Outlier color</label><input type="color" name="outlier_color" value="{escape(spec.outlier_color, quote=True)}"></div>
              <div class="field-row"><label>Excluded point color</label><input type="color" name="excluded_fit_color" value="{escape(spec.excluded_fit_color, quote=True)}"></div>
              <label class="check-row pro-only"><input type="checkbox" name="facet_by_group" value="1"{_checked_attr(spec.facet_by_group)}{' disabled' if not spec.group_col else ''}><span>Separate groups into panels</span></label>
              <p class="note pro-only">Group by category in Setup to fit each panel independently.</p>
              <div><h3>{escape(t('Visible series'))}</h3><div class="checks" data-part="visibility">{series_visibility}</div></div>
            </details>
            <details class="setup-option"><summary>Image and text size</summary>
              <div class="field-row"><label>{escape(t('Image width'))} (px)</label><input type="number" name="width_px" value="{spec.width_px}" min="400" max="8000" step="100"></div>
              <div class="field-row"><label>{escape(t('Image height'))} (px)</label><input type="number" name="height_px" value="{spec.height_px}" min="300" max="8000" step="100"></div>
              <div class="field-row"><label>{escape(t('Font size'))}</label><input type="number" name="font_size" value="{spec.font_size}" min="8" max="48"></div>
              <div class="field-row"><label>{escape(t('Plot size'))}</label><input type="number" name="scale" value="{spec.scale}" min="0.5" max="3" step="0.1"></div>
            </details>
          </section>

          <section class="control-page" data-page="fit">
            <div class="field-row"><label for="fit-series">{escape(t('Series'))}</label><select id="fit-series" name="analysis_series">{_series_select_options(choices, current_token)}</select></div>
            <div class="field-row"><label for="active-model">{escape(t('Fit model'))}</label><select id="active-model" name="fit_model" aria-describedby="fit-purpose">{_options(list(FIT_MODELS), spec.fit_model)}</select></div>
            <p class="note" id="fit-purpose"></p>
            <a id="fit-guide" target="_blank" rel="noopener noreferrer" href="/tutorial/choosing-a-curve-fit#watch">Watch: Choose a fit</a>
            <div class="fit-complexity" data-fit-complexity data-polynomial-label="{escape(t('Polynomial degree'), quote=True)}" data-fourier-label="{escape(t('Terms'), quote=True)}"{' hidden' if spec.fit_model not in {'Polynomial', 'Fourier'} else ''}><div class="field-row"><label data-fit-complexity-label>{escape(t('Terms') if spec.fit_model == 'Fourier' else t('Polynomial degree'))}</label><input type="number" name="degree" value="{spec.polynomial_degree}" min="1" max="999"></div>
            <p class="note" data-high-degree{' hidden' if spec.polynomial_degree <= 6 else ''}>Above 6 is not recommended unless your data supports the extra bends. Compare prediction errors first.</p></div>
            <div class="fit-model-options" data-spline-options{' hidden' if spec.fit_model != 'Cubic spline' else ''}>
              <div class="field-row"><label>Spline region boundaries</label><input type="text" name="spline_boundaries" value="{escape(spec.spline_boundaries, quote=True)}" placeholder="Example: 0, 5, 10, 20"></div>
              <p class="note">Enter ordered X values to balance short and long regions. The first and last values set the fitted span. Leave blank for automatic regions.</p>
            </div>
            {research.controls(spec)}
            <div class="fit-model-options" data-manual-function-options{' hidden' if spec.fit_model != 'Manual function' else ''}>
              <div class="field-row"><label>Function y =</label><input type="text" name="manual_function" value="{escape(spec.manual_function, quote=True)}" placeholder="Example: sin(x) + 0.5*x"></div>
              <p class="note">Use x with arithmetic, powers, sin, cos, tan, exp, ln/log, log10, sqrt, abs, pi, or e.</p>
            </div>
            <label class="check-row fit-model-options" data-fit-point-toggle{' hidden' if spec.fit_model == 'None' else ''}><input type="checkbox" name="force_fit_point" value="1"{_checked_attr(spec.force_fit_point)}><span>Require fit to pass through a point</span></label>
            <div class="fit-model-options" data-fit-point-options{' hidden' if spec.fit_model == 'None' or not spec.force_fit_point else ''}>
              <input type="hidden" name="fit_point_display_present" value="1">
              <div class="field-row"><label>Required X</label><input type="number" step="any" name="fit_point_x" value="{spec.fit_point_x:.12g}"></div>
              <div class="field-row"><label>Required Y</label><input type="number" step="any" name="fit_point_y" value="{spec.fit_point_y:.12g}"></div>
              <label class="check-row" data-fit-slope-toggle{' hidden' if spec.fit_model not in {'Linear', 'Polynomial', 'Fourier', 'Cubic spline'} else ''}><input type="checkbox" name="force_fit_slope" value="1"{_checked_attr(spec.force_fit_slope)}><span>Also require a slope at this point</span></label>
              <div class="field-row" data-fit-slope-options{' hidden' if spec.fit_model not in {'Linear', 'Polynomial', 'Fourier', 'Cubic spline'} or not spec.force_fit_slope else ''}><label>Required slope</label><input type="number" step="any" name="fit_slope" value="{spec.fit_slope:.12g}"></div>
              <label class="check-row"><input type="checkbox" name="show_fit_point" value="1"{_checked_attr(spec.show_fit_point)}><span>Show required point on graph</span></label>
              <p class="note">The least-squares fit is constrained to pass exactly through this coordinate. Use X = 0 and Y = 0 for the origin.</p>
            </div>
            <div data-has-fit>
            <div class="field-row pro-only"><label>{escape(t('Fitted line label'))}</label><input type="text" name="fit_label" value="{escape(spec.fit_label, quote=True)}" placeholder="Leave blank for automatic equation label"></div>
            <button class="button" type="button" data-copy-fit="{escape((fit.copy_text or fit.equation) if fit else '', quote=True)}"{' disabled' if fit is None else ''}>{escape(t('Copy fitted function'))}</button>
            <label class="check-row"><input type="checkbox" name="show_residuals" value="1"{_checked_attr(spec.show_residuals)}><span>{escape(t('Show residuals'))}</span></label>
            </div>
            {research.model_tools(spec, model_table)}
            <div data-part="regression">{regression}</div>
            <div class="fit-diagnostics">
              <p class="note">The fit check estimates whether this curve misses the trend or follows noise. It is a warning, not a verdict.</p>
              <div class="fit-card" data-state="{fit_state}">{escape(fit_check)}</div>
            </div>
          </section>

          <section class="control-page" data-page="stats">
            <fieldset class="control-section" id="analysis-setup"><legend>Analyze your data</legend>
              <div class="field-row"><label for="stats-series">{escape(t('Series to inspect'))}</label><select id="stats-series" name="analysis_series">{_series_select_options(choices, current_token)}</select></div>
              <details class="axis-math pro-only"><summary>Which line to compare points with</summary>
              <div class="field-row pro-only"><label>{escape(t('Trend for residuals'))}</label><select name="stats_trend">{_options(['Linear trend', 'Selected fit model'], settings.stats_trend)}</select></div>
                <p class="note">A residual is the vertical distance from a point to this line, positive above it and negative below it.</p>
              </details>
            </fieldset>
            <div class="stats-subtabs">
              <button class="stats-subtab active" type="button" data-stats-tab="overview">{escape(t('Overview'))}</button>
              <button class="stats-subtab" type="button" data-stats-tab="outliers">{escape(t('Outliers'))}</button>
              <button class="stats-subtab pro-tab" type="button" data-stats-tab="compare">{escape(t('Compare'))}</button>
            </div>
            <div class="stats-subpage active" data-stats-page="overview">
              <details class="analysis-fold pro-only"{' open' if spec.simulate_measurements else ''}>
                <summary>Monte Carlo uncertainty</summary>
                <p class="note">How much might the slope change if you took the measurements again? Use standard uncertainties (1σ) in the same units as your data.</p>
                {research.toggle("simulate_measurements", "Propagate errors through a straight-line fit", spec.simulate_measurements)}
                <div data-part="simulation">{simulated}</div>
              </details>
              <div data-part="overview">{stats_overview}</div>
            </div>
            <div class="stats-subpage" data-stats-page="outliers">
              <fieldset class="control-section"><legend>{escape(t('Find unusual points'))}</legend>
                <div class="field-row"><label>{escape(t('Detection method'))}</label><select name="outlier_method">{_options(list(OUTLIER_METHODS), spec.outlier_method)}</select></div>
                <div class="field-row"><label>IQR distance from fit</label><div class="range-control"><input type="range" name="outlier_iqr_multiplier" min="0.5" max="5" step="0.1" value="{spec.outlier_iqr_multiplier:g}"><output data-range-output="outlier_iqr_multiplier">{spec.outlier_iqr_multiplier:g} x IQR</output></div></div>
                <p class="note">Candidates are measured relative to the selected trend and are not automatically bad data.</p>
              </fieldset>
              <fieldset class="control-section"><legend>{escape(t('Show on graph'))}</legend>
                <label class="check-row"><input type="checkbox" name="highlight_outliers" value="1"{_checked_attr(spec.highlight_outliers)}><span>Highlight suggested x-y outliers relative to baseline</span></label>
                <label class="check-row"><input type="checkbox" name="show_sd" value="1"{_checked_attr(spec.show_standard_deviation_band)}><span>{escape(t('Show fit/trend +/- 1 residual SD'))}</span></label>
                <label class="check-row"><input type="checkbox" name="show_95" value="1"{_checked_attr(spec.show_standard_error_band)}><span>{escape(t('Show visual 95% residual band'))}</span></label>
              </fieldset>
              <fieldset class="control-section"><legend>{escape(t('Suggested points'))}</legend>
                <div class="checks" data-part="candidates">{outlier_candidates}</div>
                <button class="button" id="exclude-fit-button" type="submit" formaction="/remove" formmethod="post" formnovalidate name="outlier_action" value="exclude_fit">Exclude checked from fit</button>
                <div class="button-row"><button class="button danger" id="remove-outliers-button" type="submit" formaction="/remove" formmethod="post" formnovalidate name="outlier_action" value="remove_selected" data-show-busy="Removing selected rows...">{escape(t('Remove checked outliers'))}</button>
                <button class="button danger secondary-danger" id="remove-all-outliers-button" type="submit" formaction="/remove" formmethod="post" formnovalidate name="outlier_action" value="remove_all" data-show-busy="Removing all suggested rows..."{' disabled' if not suggested_outlier_rows else ''}>Remove all suggested</button></div>
              </fieldset>
              <fieldset class="control-section"><legend>Excluded from fit</legend>
                <p class="note">Excluded points remain visible in their own color and do not contribute to fitting.</p>
                <div class="checks" data-part="excluded">{_excluded_fit_html(df, spec)}</div>
                <div class="button-row">
                  <button class="button" type="submit" formaction="/remove" formmethod="post" formnovalidate name="outlier_action" value="restore_fit"{' disabled' if not spec.excluded_fit_rows else ''}>Include checked in fit</button>
                  <button class="button" type="submit" formaction="/remove" formmethod="post" formnovalidate name="outlier_action" value="restore_fit_all"{' disabled' if not spec.excluded_fit_rows else ''}>Include all in fit</button>
                </div>
              </fieldset>
              <fieldset class="control-section"><legend>Removed outliers</legend>{removed_outliers}</fieldset>
            </div>
            <div class="stats-subpage pro-only" data-stats-page="compare">
              <p class="note" data-compare-help>Choose another Y column in Setup or group the points by category. Both series need to be visible.</p>
              <fieldset class="control-section" data-compare-series><legend>{escape(t('Choose the two series'))}</legend>
                <div class="field-row"><label for="compare-a">{escape(t('Series A'))}</label><select name="study_series_a" id="compare-a">{_series_select_options(choices, settings.study_series_a)}</select></div>
                <div class="field-row"><label for="compare-b">{escape(t('Series B'))}</label><select name="study_series_b" id="compare-b">{_series_select_options(choices, settings.study_series_b)}</select></div>
                <label class="check-row"><input type="checkbox" name="paired_data" value="1"{_checked_attr(settings.paired_data)}><span>{escape(t('Data are intentionally matched'))}</span></label>
                <p class="note">Check this only when each row deliberately pairs A with B, such as before and after for the same person. Leave it off for separate groups.</p>
              </fieldset>
              <div data-part="comparison">{comparison}</div>
            </div>
          </section>

          <section class="control-page" data-page="export">
            <h2>Download your graph</h2>
            <div class="field-row"><label for="download-format">File type</label>
              <select id="download-format" data-no-auto="true">{_options(list(EXPORT_FORMATS), settings.export_format)}</select>
            </div>
            <p class="note" id="format-hint"></p>
            <a class="button primary" href="/download?{short_query}" download="{escape(figure_download_name, quote=True)}" data-download-link data-download-name="{escape(figure_download_name, quote=True)}">{escape(t('Export figure'))} {escape(settings.export_format)}</a>
            <details class="setup-option" id="figure-review" data-page="review">
              <summary>Check before exporting</summary>
              <div class="review-card"><ul class="review-list" data-part="review">{findings_html}</ul></div>
            </details>
            <a class="button" href="/code?{short_query}" download="{escape(code_download_name, quote=True)}" data-download-link data-download-name="{escape(code_download_name, quote=True)}">{escape(t('Export Python code'))}</a>
            <a class="button pro-only" href="/stats.csv?{short_query}" download="{escape(stats_download_name, quote=True)}" data-download-link data-download-name="{escape(stats_download_name, quote=True)}">{escape(t('Export stat data'))}</a>
            <p class="note" id="download-status" role="status">Downloads are saved by your browser.</p>
          </section>

          <section class="settings-page">
            <div class="studio-links"><a href="/validation" target="_blank" rel="noopener">Validation</a>
              <a href="/changelog" target="_blank" rel="noopener">Release notes</a>
              <button type="button" id="report-issue">Report a problem</button>
            </div>
            <div class="settings-header"><button class="icon-button back-button" id="settings-back" type="button" title="Back" aria-label="Back">&#8592;</button><h2>{escape(t('Settings'))}</h2></div>
            <fieldset class="control-section"><legend>{escape(t('Appearance'))}</legend>
              <div class="field-row"><label>{escape(t('Workspace mode'))}</label><div class="mode-switch"><label><input type="radio" name="workspace_mode" value="Simple"{_checked_attr(settings.workspace_mode == 'Simple')}><span>{escape(t('Simple'))}</span></label><label><input type="radio" name="workspace_mode" value="Pro"{_checked_attr(settings.workspace_mode == 'Pro')}><span>{escape(t('Pro'))}</span></label></div></div>
              <div class="field-row"><label>{escape(t('Theme'))}</label><select name="theme">{_options(list(THEMES), settings.theme)}</select></div>
              <div class="field-row"><label>{escape(t('UI size'))} (%)</label><input type="number" name="ui_scale" value="{settings.ui_scale}" min="50" max="200" step="5"></div>
            </fieldset>
            <fieldset class="control-section"><legend>{escape(t('Language'))}</legend><div class="field-row"><label>{escape(t('Language'))}</label><select name="language">{_options(list(LANGUAGES), settings.language)}</select></div></fieldset>
            <fieldset class="control-section"><legend>{escape(t('Export'))}</legend>
              <div class="field-row"><label>{escape(t('Default image type'))}</label><select name="export_format">{_options(list(EXPORT_FORMATS), settings.export_format)}</select></div>
              <div class="field-row"><label>{escape(t('Export resolution'))}</label><input type="number" name="export_dpi" value="{settings.export_dpi}" min="72" max="600" step="1"></div>
              <div class="field-row"><label>{escape(t('JPEG quality'))}</label><input type="number" name="jpeg_quality" value="{settings.jpeg_quality}" min="1" max="100"></div>
            </fieldset>
          </section>

          <div class="fit-card" data-part="fit">{fit_summary}</div>
          <div class="status-card"><strong>{escape(filename or 'Untitled table')}</strong><span data-table-size>{len(sheet):,} rows, {len(sheet.columns):,} columns</span></div>
        </div>
      </aside>

      <main class="workspace">
        <div id="preview-state" role="status" hidden></div>
        <nav class="workspace-toolbar" aria-label="Project views">
          <div class="workspace-tabs">
            <button class="workspace-tab" type="button" data-workspace-tab="figure" title="View your graph and inspect points">{escape(t('Figure'))}</button>
            <button class="workspace-tab" type="button" data-workspace-tab="data" title="Edit measurements and formulas">{escape(t('Data table'))}</button>
            <button class="workspace-tab pro-only" type="button" data-workspace-tab="reference">{escape(t('Reference'))}</button>
            <button class="workspace-tab pro-only" type="button" data-workspace-tab="results">{escape(t('Results'))}</button>
          </div>
          <span class="workspace-toolbar-spacer"></span>
          {figures.toolbar(original_session, query)}
          <button class="workspace-add-pane" id="workspace-add-pane" type="button" title="Add a pane to see views side by side">{'Split view' if settings.language == 'English' else escape(t('Add pane'))}</button>
          <button type="button" class="plain-action editor-toggle" data-toggle-editor aria-controls="chart-editor"
              aria-expanded="true" title="Chart editor"><span data-phone-icon="inspector"></span><span>Chart editor</span></button>
        </nav>
        <div class="phone-plot-tools" role="toolbar" aria-label="Figure view">
          <a class="brand-title" href="/" title="FigureCheck home"><img class="brand-mark" src="/favicon.png?v={WEB_VERSION}" alt="">FigureCheck</a>
          <button type="button" data-phone-icon="minus" data-zoom="out" aria-label="Zoom out" title="Zoom out" disabled></button>
          <button type="button" data-zoom="reset" aria-label="Fit to screen" title="Fit to screen">100%</button>
          <button type="button" data-phone-icon="plus" data-zoom="in" aria-label="Zoom in" title="Zoom in"></button>
          <button type="button" data-phone-icon="more" data-plot-menu aria-label="Figure options" aria-haspopup="menu" title="Figure options"></button>
        </div>
        <div class="plot-bar" role="toolbar" aria-label="Edit the figure">
          <button type="button" class="plain-action" data-jump="graph" title="Edit labels and appearance"><span data-phone-icon="style"></span>Style</button>
          <button type="button" class="plain-action" data-jump="data" title="Choose an uncertainty column"><span data-phone-icon="error"></span>Error bars</button>
          <button type="button" class="plain-action" data-jump="fit" title="Fit a line or curve"><span data-phone-icon="figure"></span>Fit curve</button>
          <button type="button" class="plain-action" data-jump="stats" title="Explore your measurements"><span data-phone-icon="results"></span>Analyze</button>
        </div>
        <div class="workspace-pane-grid" id="workspace-pane-grid">
          <section class="workspace-page figure-workspace" data-workspace-page="figure"><header class="workspace-pane-header"><strong>{escape(t('Figure'))}</strong><button type="button" data-close-workspace-pane="figure" aria-label="Close Figure pane" title="Close pane">&#215;</button></header><div class="figure-surface"><div class="empty-plot"><h2>Your graph starts with two columns</h2><button type="button" class="button primary" data-open-workspace="data" data-start-entry data-icon="sheet">Enter data</button></div><img class="plot-preview" id="plot-preview" data-live-src="/plot?{short_query}" alt="Figure preview"></div></section>
          {extra_figure_panes}
          <section class="workspace-page table-workspace" data-workspace-page="data"><header class="workspace-pane-header"><strong>{escape(t('Data table'))}</strong><button type="button" data-close-workspace-pane="data" aria-label="Close Data table pane" title="Close pane">&#215;</button></header>{table_error_html}{workflow.table_html(sheet, session["analysis_note"]) if uid and session else _data_table_html(sheet, spec, table_formulas, t, _next_row_index(sheet, (session or {}).get("removed_outliers")))}</section>
          <section class="workspace-page reference-workspace pro-only" data-workspace-page="reference"><header class="workspace-pane-header"><strong>{escape(t('Reference'))}</strong><button type="button" data-close-workspace-pane="reference" aria-label="Close Reference pane" title="Close pane">&#215;</button></header>{f'<img class="reference-image" src="/reference-image?sid={escape(sid, quote=True)}" alt="Reference graph">' if reference_available else '<div class="workspace-empty">Open a reference graph PNG from the Data tab.</div>'}</section>
          <section class="workspace-page results-workspace pro-only" data-workspace-page="results"><header class="workspace-pane-header"><strong>{escape(t('Results'))}</strong><button type="button" data-close-workspace-pane="results" aria-label="Close Results pane" title="Close pane">&#215;</button></header><div class="all-results">
              <div data-part="regression">{regression}</div>
              <h3>Model comparison</h3><div data-part="model-table">{model_table}</div>
              <div data-part="simulation">{simulated}</div>
              <h3>Compare two series</h3><div data-part="comparison">{comparison}</div></div></section>
          <section class="workspace-page chat-workspace" data-workspace-page="chat" aria-label="Chat pane"></section>
        </div>
        <div class="workspace-pane-dialog-layer" id="workspace-pane-dialog" hidden>
          <section class="workspace-pane-dialog" role="dialog" aria-modal="true" aria-labelledby="workspace-pane-dialog-title">
            <header><div><h2 id="workspace-pane-dialog-title">{escape(t('Add pane'))}</h2><p>{escape(t('Choose another view to place beside the current pane.'))}</p></div><button class="icon-button" id="workspace-pane-dialog-close" type="button" aria-label="Close add pane dialog" title="Close">&#215;</button></header>
            <div class="workspace-pane-choices">
              <button type="button" data-add-workspace-pane="figure"><strong>{escape(t('Figure'))}</strong><span>Graph preview and point selection</span></button>
              <button type="button" data-add-workspace-pane="data"><strong>{escape(t('Data table'))}</strong><span>Spreadsheet values and formulas</span></button>
              <button type="button" data-add-workspace-pane="chat"><strong>Chat</strong><span>Keep help and reviewed AI suggestions beside your work</span></button>
              <button class="pro-only" type="button" data-add-workspace-pane="reference"><strong>{escape(t('Reference'))}</strong><span>Uploaded reference graph</span></button>
              <button class="pro-only" type="button" data-add-workspace-pane="results"><strong>{escape(t('Results'))}</strong><span>Advanced comparison results</span></button>
            </div>
            <p class="workspace-pane-dialog-status" id="workspace-pane-dialog-status" role="status"></p>
          </section>
        </div>
        <div class="figure-context-menu" id="figure-context-menu" role="menu" hidden>
          <button type="button" role="menuitem" data-figure-action="freeze">Freeze current figure</button>
          <button type="button" role="menuitem" data-figure-action="revert">Revert settings to frozen figure</button>
          <button type="button" role="menuitem" data-figure-action="follow">Unfreeze and show current settings</button>
          <button type="button" role="menuitem" data-figures>Project figures</button>
          <button type="button" role="menuitem" data-help-chat>Help chat</button>
          <span id="figure-context-status" role="status"></span>
        </div>
      </main>
      <nav class="phone-nav" aria-label="Workspace">
        <button type="button" data-phone-view="figure" data-phone-icon="chart">{escape(t('Figure'))}</button>
        <button type="button" data-phone-view="data" data-phone-icon="sheet">{escape(t('Data table'))}</button>
        <button type="button" data-phone-view="controls" data-phone-icon="controls">{escape(t('Tools'))}</button>
        <button type="button" data-help-chat data-phone-icon="{'sparkles' if help_chat.enabled() else 'tutorials'}">{'Ask AI' if help_chat.enabled() else 'Help'}</button>
        <button type="button" class="pro-only" data-phone-view="reference" data-phone-icon="reference">{escape(t('Reference'))}</button>
        <button type="button" class="pro-only" data-phone-view="results" data-phone-icon="results">{escape(t('Results'))}</button>
      </nav>
    </form>
    <form id="new-sheet" method="post" action="/new" target="_blank" rel="noopener">
      <input type="hidden" name="workspace_mode" value="{escape(settings.workspace_mode)}">
    </form>
    <form id="open-sheet" method="post" action="/upload" target="_blank" rel="noopener" enctype="multipart/form-data">
      <input type="hidden" name="workspace_mode" value="{escape(settings.workspace_mode)}">
      <input type="file" name="datafile" hidden accept=".csv,.tsv,.tab,.xlsx,.figurecheck">
    </form>
    <form id="first-example" method="post" action="/tutorial/start" target="_blank" rel="noopener"><input type="hidden" name="slug" value="getting-started"></form>
    {figures.DIALOG}
    {workflow.dialogs(sheet, spec, _first(query, 'practice_operation'))}
    <dialog class="studio-dialog" id="reading" aria-labelledby="reading-heading">
      <header><h2 id="reading-heading">Inspect figure</h2><button data-dismiss type="button" data-phone-icon="close" aria-label="Close"></button></header>
      <div id="reading-content" aria-live="polite"></div>
    </dialog>
    <dialog class="studio-dialog" id="issue" aria-labelledby="issue-title">
      <header><h2 id="issue-title">Report a problem</h2><button type="button" data-phone-icon="close" aria-label="Close" data-dismiss></button></header>
      <label>What happened?<textarea maxlength="1600" rows="5" placeholder="Steps to reproduce and what you expected"></textarea></label>
      <p>Sent to the FigureCheck server log. Leave out personal data, measurements and credentials.</p>
      <label><input type="checkbox" id="report-details"> Include diagnostics</label><pre hidden></pre>
      <button type="button" class="button primary" id="send-issue">Send report</button><output aria-live="polite"></output>
    </dialog>
    {tour_html}
    """
    return page(
        f"FigureCheck Web v{WEB_VERSION}",
        body,
        theme=settings.theme,
        ui_scale=settings.ui_scale,
        mode=settings.workspace_mode,
        robots="noindex,nofollow",
    ).encode("utf-8")


def _parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, tuple[str, bytes]], dict[str, str]]:
    message = BytesParser(policy=default).parsebytes(
        b"Content-Type: " + content_type.encode("utf-8") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body
    )
    if not message.is_multipart():
        raise ValueError("Expected a file upload.")
    files: dict[str, tuple[str, bytes]] = {}
    fields: dict[str, str] = {}
    for part in message.iter_parts():
        if "form-data" not in part.get("Content-Disposition", ""):
            continue
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if filename:
            files[name] = (filename, payload)
        else:
            fields[name] = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
    return files, fields


def _parse_upload(content_type: str, body: bytes) -> tuple[str, bytes]:
    files, _ = _parse_multipart(content_type, body)
    if "datafile" not in files:
        raise ValueError("No uploaded data file was found.")
    return files["datafile"]


def _friendly_error(exc: Exception) -> str:
    if isinstance(exc, ZeroDivisionError):
        return "The calculation tried to divide by zero. Check the selected columns or function."
    if isinstance(exc, OverflowError):
        return "The calculation produced values that are too large. Try a smaller range or another function."
    if isinstance(exc, KeyError):
        return "A selected column is no longer available. Reopen the file or choose another column."
    text = str(exc).strip()
    return text or "FigureCheck could not complete that action. Please review the selected options."


def _stats_csv(df: pd.DataFrame, filename: str | None, spec: FigureSpec, settings: WebSettings) -> bytes:
    fit_summary, fit = _fit_summary(df, spec)
    del fit_summary
    clean = _clean_series(df, spec, spec.analysis_y_col or spec.y_col, spec.analysis_group)
    clean = included_fit_rows(clean, spec.excluded_fit_rows)
    stats = describe_xy(
        clean[COMBINED_X_COL].to_numpy(dtype=float),
        clean[COMBINED_Y_COL].to_numpy(dtype=float),
        np.asarray(fit.y_fit, dtype=float) if fit is not None and len(fit.y_fit) == len(clean) else None,
    )
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["FigureCheck version", WEB_VERSION])
    writer.writerow(["Build timestamp", BUILD_TIMESTAMP])
    writer.writerow(["Source file", filename or "Uploaded data"])
    writer.writerow(["Rows", len(df)])
    writer.writerow(["Columns", len(df.columns)])
    writer.writerow(["Workspace mode", settings.workspace_mode])
    research.write_regression(writer, fit)
    research.write_study(writer, *study(clean, spec))
    choices = _series_choices(df, spec)
    metrics, tests = _comparison_values(df, spec, choices, settings)
    if metrics:
        writer.writerow([])
        writer.writerow(["Two series", "Matched rows" if settings.paired_data else "Independent observations"])
        writer.writerow(["A", _selected_choice(choices, settings.study_series_a).label])
        second = _selected_choice(choices, settings.study_series_b) if settings.study_series_b else choices[1]
        writer.writerow(["B", second.label])
        writer.writerows(metrics)
        writer.writerow(["Question", "Statistic", "p", "BH q", "Method"])
        writer.writerows((label, stat, p, q, note) for label, stat, p, note, q in tests)
    if fit and fit.report and fit.report.cooks:
        writer.writerow(["X", "Y", "Cook's distance"])
        writer.writerows(zip(fit.x_sorted, clean[COMBINED_Y_COL], fit.report.cooks))
    writer.writerow([])
    writer.writerow(["Metric", "Value"])
    for key, value in vars(stats).items():
        writer.writerow([key, "" if value is None else value])
    gradient, gradient_note = _gradient_uncertainty_result(
        clean,
        spec,
        spec.analysis_y_col or spec.y_col,
    )
    writer.writerow([])
    writer.writerow(["Gradient uncertainty method", gradient_note])
    if gradient is not None:
        for key, value in vars(gradient).items():
            writer.writerow([f"gradient_{key}", "" if value is None else value])
    return output.getvalue().encode("utf-8-sig")


class PreviewServer(ThreadingHTTPServer):
    # Several browser tabs can open their bundles, posters and captions at once.
    request_queue_size = 64


class FigureCheckHandler(BaseHTTPRequestHandler):
    server_version = f"FigureCheckWeb/{WEB_VERSION}"

    def handle(self) -> None:
        try:
            super().handle()
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            # Navigating away and seeking a video can both cancel an in-flight response.
            self.close_connection = True

    def _send_lesson(self, path: str) -> None:
        result = media_response(path, self.headers.get("Range", ""))
        self.send_response(result.status)
        for key, value in result.headers.items():
            self.send_header(key, value)
        self.end_headers()
        if self.command == "GET":
            for block in result.chunks():
                self.wfile.write(block)

    def do_HEAD(self) -> None:
        path = urlparse(self.path).path
        if path.startswith(MEDIA_PATH):
            self._send_lesson(path)
        else:
            self.send_error(HTTPStatus.NOT_IMPLEMENTED)

    def do_GET(self) -> None:
        try:
            parsed = urlparse(self.path)
            query = figures.expand(SESSIONS, parse_qs(parsed.query, keep_blank_values=True))
            if parsed.path.startswith(MEDIA_PATH):
                self._send_lesson(parsed.path)
            elif parsed.path == "/plot":
                self._handle_plot(query, download=False)
            elif parsed.path == "/download":
                self._handle_plot(query, download=True)
            elif parsed.path == "/code":
                self._handle_code(query)
            elif parsed.path == "/stats.csv":
                self._handle_stats(query)
            elif parsed.path == "/analysis.csv":
                context, _, _ = self._session_spec(query)
                if not workflow.key(query):
                    raise ValueError("Open a linked table first.")
                self._send_bytes(context["df"].to_csv(index=False, float_format="%.15g").encode("utf-8-sig"),
                                 "text/csv; charset=utf-8", "processed.csv")
            elif parsed.path == "/project.json":
                self._handle_project_json(query)
            elif parsed.path == "/sitemap.xml":
                self._send_bytes(sitemap_xml(), "application/xml; charset=utf-8")
            elif parsed.path == "/robots.txt":
                self._send_bytes(robots_txt(), "text/plain; charset=utf-8")
            elif parsed.path in {"/favicon.png", "/favicon.ico"}:
                self._send_bytes(
                    load_favicon_png(),
                    "image/png",
                    cache_control="public, max-age=604800",
                )
            elif parsed.path == "/reference-image":
                self._handle_reference_image(query)
            elif parsed.path == "/release.json":
                self._send_bytes(releases.release_info(), "application/json; charset=utf-8")
            elif parsed.path in {"/windows", "/windows.sha256"}:
                self._handle_windows_download(parsed.path == "/windows.sha256")
            elif parsed.path.startswith("/static/glass/"):
                asset = load_glass_asset(parsed.path.removeprefix("/static/glass/"))
                if asset is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                else:
                    self._send_bytes(asset[0], asset[1], cache_control="public, max-age=3600")
            elif parsed.path.startswith("/examples/") and parsed.path.endswith(".csv"):
                slug = parsed.path[10:-4]
                if slug not in LABS and slug not in PRACTICE:
                    self.send_error(HTTPStatus.NOT_FOUND)
                else:
                    self._send_bytes(lab_csv(slug), "text/csv; charset=utf-8", slug + ".csv")
            elif parsed.path.startswith("/static/examples/"):
                payload = load_example_image(parsed.path.removeprefix("/static/examples/"))
                if payload is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                else:
                    self._send_bytes(
                        payload,
                        "image/png",
                        cache_control="public, max-age=31536000, immutable",
                    )
            elif parsed.path == "/tutorial":
                self._send_html(render_tutorial_index(), cache_control="public, max-age=300, stale-while-revalidate=86400")
            elif parsed.path.startswith("/tutorial/"):
                payload = render_tutorial_page(parsed.path.removeprefix("/tutorial/"))
                if payload is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                else:
                    self._send_html(payload, cache_control="public, max-age=300, stale-while-revalidate=86400")
            elif parsed.path == "/tools":
                self._send_html(render_tools_index(), cache_control="public, max-age=300, stale-while-revalidate=86400")
            elif parsed.path.startswith("/tools/"):
                payload = render_tool_page(parsed.path.removeprefix("/tools/"))
                if payload is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                else:
                    self._send_html(payload, cache_control="public, max-age=300, stale-while-revalidate=86400")
            elif parsed.path == "/science":
                self._send_html(render_science_index(), cache_control="public, max-age=300, stale-while-revalidate=86400")
            elif parsed.path.startswith("/science/"):
                payload = render_science_guide(parsed.path.removeprefix("/science/"))
                if payload is None:
                    self.send_error(HTTPStatus.NOT_FOUND)
                else:
                    self._send_html(payload, cache_control="public, max-age=300, stale-while-revalidate=86400")
            elif parsed.path == "/about":
                self._send_html(render_about_page(), cache_control="public, max-age=300, stale-while-revalidate=86400")
            elif parsed.path in {"/validation", "/changelog", "/validation.json"}:
                self._send_bytes(*transparency.document(parsed.path))
            elif parsed.path == "/healthz":
                self._send_bytes(
                    json.dumps(
                        {"status": "ok", "version": WEB_VERSION, "build": BUILD_TIMESTAMP}
                    ).encode("utf-8"),
                    "application/json; charset=utf-8",
                )
            elif parsed.path == "/" and home.is_home(query):
                self._send_html(home.render())
            elif parsed.path in {"/", "/app", "/app/", "/auth/callback"}:
                self._handle_index(query)
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.close_connection = True
        except Exception as exc:
            parsed = urlparse(self.path)
            if parsed.path in {"/download", "/code", "/stats.csv", "/project.json"}:
                self._send_bytes(
                    _friendly_error(exc).encode("utf-8"),
                    "text/plain; charset=utf-8",
                    status=HTTPStatus.BAD_REQUEST,
                )
            else:
                self._send_html(_render_upload_page(_friendly_error(exc)), HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ai_access.PATHS:
            status, payload = ai_access.endpoint(
                parsed.path, self.rfile, self.headers.get("Content-Length", "0"),
                self.headers.get("Content-Type", ""), self.headers.get("Sec-Fetch-Site", ""),
                self.headers.get("Authorization", ""),
                sessions=SESSIONS, read_table=_read_table_bytes, create_session=_create_web_session,
            )
            self._send_bytes(payload, "application/json; charset=utf-8", status=status)
            return
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            request_limit = (
                _max_project_bytes()
                if parsed.path in {"/project/restore", "/project/import"}
                else _max_upload_bytes()
            )
            if content_length > request_limit:
                raise ValueError(
                    f"That upload is too large. The current limit is "
                    f"{request_limit // (1024 * 1024)} MB."
                )
            body = self.rfile.read(content_length)
            if parsed.path == "/analysis":
                self._send_bytes(workflow.request(body, SESSIONS), "application/json")
            elif parsed.path == "/inspect":
                self._send_bytes(_inspect_figure(body), "application/json; charset=utf-8")
            elif parsed.path == "/feedback":
                self._send_bytes(feedback.record(body, self.headers.get("Sec-Fetch-Site")), "application/json")
            elif parsed.path == "/lab/calculate":
                self._send_bytes(calculate_lab(body), "application/json")
            elif parsed.path == "/example/preview":
                self._send_bytes(home.preview(body), "application/json; charset=utf-8")
            elif parsed.path == "/refresh":
                self._send_bytes(_refresh_figure(body), "application/json; charset=utf-8")
            elif parsed.path == "/upload":
                self._handle_upload(body)
            elif parsed.path == "/new":
                self._handle_new(body)
            elif parsed.path == "/tutorial/start":
                self._handle_tutorial_start(body)
            elif parsed.path == "/table":
                self._handle_table(body)
            elif parsed.path == "/table/window":
                self._send_bytes(grid.window(body, SESSIONS), "application/json; charset=utf-8")
            elif parsed.path == "/table/autosave":
                self._handle_table_autosave(body)
            elif parsed.path == "/reference":
                self._handle_reference_upload(parse_qs(parsed.query), body)
            elif parsed.path == "/remove":
                self._handle_remove(body)
            elif parsed.path == "/restore-outliers":
                self._handle_restore_outliers(body)
            elif parsed.path in {"/project/restore", "/project/import"}:
                self._send_bytes(_restore_response(body, independent=parsed.path == "/project/import"), "application/json")
            elif parsed.path == "/project/snapshot":
                query = parse_qs(body.decode("utf-8"), keep_blank_values=True)
                self._send_bytes(_project_snapshot(query), "application/json")
            else:
                self.send_error(HTTPStatus.NOT_FOUND)
        except (BrokenPipeError, ConnectionAbortedError, ConnectionResetError):
            self.close_connection = True
        except Exception as exc:
            if parsed.path in {"/project/restore", "/project/import", "/project/snapshot", "/table/window", "/table/autosave", "/inspect", "/feedback", "/analysis"}:
                self._send_bytes(
                    json.dumps({"error": _friendly_error(exc)}).encode("utf-8"),
                    "application/json; charset=utf-8",
                    status=HTTPStatus.BAD_REQUEST,
                )
            else:
                self._send_html(_render_upload_page(_friendly_error(exc)), HTTPStatus.BAD_REQUEST)

    def _handle_upload(self, body: bytes) -> None:
        files, fields = _parse_multipart(self.headers.get("Content-Type", ""), body)
        if "datafile" not in files:
            raise ValueError("No uploaded data file was found.")
        filename, payload = files["datafile"]
        df = _read_table_bytes(filename, payload)
        _, location = _create_web_session(df, filename, fields)
        self._redirect(location)

    def _handle_new(self, body: bytes) -> None:
        _, fields = _parse_multipart(self.headers.get("Content-Type", ""), body)
        _, location = _create_web_session(blank_data_table(), "Untitled table", fields)
        self._redirect(location)

    def _handle_tutorial_start(self, body: bytes) -> None:
        fields = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        _, location = _create_tutorial_session(_first(fields, "slug"), example=_first(fields, "example") == "1",
                                               edits=_first(fields, "example_y"), inputs=_first(fields, "measurements"))
        self._redirect(location)

    def _handle_table(self, body: bytes) -> None:
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        try:
            _, _, location, _ = _apply_table_query(query)
        except (SpreadsheetFormulaError, ValueError) as exc:
            self._redirect(_table_error_location(query, exc))
            return
        self._redirect(location)

    def _handle_table_autosave(self, body: bytes) -> None:
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        self._send_bytes(_save_sheet(query), "application/json; charset=utf-8")

    def _handle_reference_upload(self, query: dict[str, list[str]], body: bytes) -> None:
        sid = _first(query, "sid")
        session = SESSIONS.get(sid)
        if session is None:
            raise ValueError("The data session has expired. Open the data file again.")
        files, _ = _parse_multipart(self.headers.get("Content-Type", ""), body)
        filename, payload = files.get("referencefile", ("", b""))
        if Path(filename).suffix.lower() != ".png" or not payload:
            raise ValueError("Choose a PNG reference graph.")
        session["reference"] = payload
        self._send_bytes(b"Reference graph opened.", "text/plain; charset=utf-8")

    def _handle_remove(self, body: bytes) -> None:
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        sid = _first(query, "sid")
        session = SESSIONS.get(sid)
        if session is None:
            raise ValueError("The data session has expired. Open the data file again.")
        action = _first(query, "outlier_action", "remove_selected")
        if _update_fit_exclusions(query, session):
            self._redirect(_outlier_action_location(query))
            return
        rows = set(
            session.get("suggested_outlier_rows", ())
            if action == "remove_all"
            else query.get("selected_outlier_rows", [])
        )
        self._redirect(_change_outliers(session, query, rows))

    def _handle_restore_outliers(self, body: bytes) -> None:
        query = parse_qs(body.decode("utf-8"), keep_blank_values=True)
        session = SESSIONS.get(_first(query, "sid"))
        if session is None:
            raise ValueError("The data session has expired. Open the data file again.")
        action = _first(query, "outlier_action", "restore_selected")
        rows = None if action == "restore_all" else set(query.get("restore_outlier_rows", []))
        self._redirect(_change_outliers(session, query, rows, restoring=True))

    def _handle_index(self, query: dict[str, list[str]]) -> None:
        sid = _first(query, "sid")
        session = SESSIONS.get(sid)
        if not session:
            settings = _settings_from_query(query)
            self._send_html(
                _render_upload_page(
                    mode=settings.workspace_mode,
                    language=settings.language,
                    theme=settings.theme,
                )
            )
            return
        settings = _settings_from_query(query, session)
        session["settings"] = {
            "workspace_mode": settings.workspace_mode,
            "language": settings.language,
            "theme": settings.theme,
            "ui_scale": settings.ui_scale,
            "export_format": settings.export_format,
            "export_dpi": settings.export_dpi,
            "jpeg_quality": settings.jpeg_quality,
        }
        self._send_html(_render_app_page(sid, session["df"], query, session.get("filename"), session))

    def _session_spec(
        self, query: dict[str, list[str]]
    ) -> tuple[dict[str, Any], FigureSpec, WebSettings]:
        sid = _first(query, "sid")
        session = SESSIONS.get(sid)
        if not session:
            raise ValueError("The data session has expired. Open the data file again.")
        session = workflow.view(session, query)
        spec = _spec_from_query(session["df"], query, session.get("filename"))
        return {**session, "df": _plot_rows(session["df"], query)}, spec, _settings_from_query(query, session)

    def _handle_plot(self, query: dict[str, list[str]], download: bool) -> None:
        session, spec, settings = self._session_spec(query)
        if download:
            render_spec = replace(spec, dpi=settings.export_dpi)
            output_format = settings.export_format.casefold()
            matplotlib_format = "jpeg" if output_format == "jpeg" else output_format
        else:
            render_spec = _preview_spec(spec, query)
            matplotlib_format = "png"
        fig, _ = create_figure(session["df"], render_spec)
        buffer = BytesIO()
        save_options: dict[str, Any] = {"format": matplotlib_format, "dpi": render_spec.dpi}
        if matplotlib_format == "jpeg":
            save_options["pil_kwargs"] = {"quality": settings.jpeg_quality}
        try:
            if download:
                _write_graph(fig, buffer, save_options)
            else:
                _draw_preview(fig, buffer)
        finally:
            fig.clear()
        mime = {
            "png": "image/png",
            "jpeg": "image/jpeg",
            "svg": "image/svg+xml",
            "pdf": "application/pdf",
        }[matplotlib_format]
        filename = f"figurecheck-v{WEB_VERSION}-figure.{matplotlib_format}"
        self._send_bytes(buffer.getvalue(), mime, filename if download else None)

    def _handle_code(self, query: dict[str, list[str]]) -> None:
        session, spec, _ = self._session_spec(query)
        source = workflow.code(session, spec)
        self._send_bytes(source, "text/x-python; charset=utf-8", f"figurecheck-v{WEB_VERSION}-plot.py")

    def _handle_stats(self, query: dict[str, list[str]]) -> None:
        session, spec, settings = self._session_spec(query)
        payload = _stats_csv(session["df"], session.get("filename"), spec, settings)
        self._send_bytes(payload, "text/csv; charset=utf-8", f"figurecheck-v{WEB_VERSION}-statistics.csv")

    def _handle_project_json(self, query: dict[str, list[str]]) -> None:
        self._send_bytes(_project_snapshot(query), "application/json; charset=utf-8")

    def _handle_reference_image(self, query: dict[str, list[str]]) -> None:
        session = SESSIONS.get(_first(query, "sid"))
        if not session or not session.get("reference"):
            self.send_error(HTTPStatus.NOT_FOUND, "Reference graph not found")
            return
        self._send_bytes(session["reference"], "image/png")

    def _handle_windows_download(self, checksum: bool = False) -> None:
        download_url = _windows_download_url()
        if not download_url:
            self._send_bytes(*releases.download(checksum))
            return
        self.send_response(HTTPStatus.FOUND)
        self.send_header("Location", download_url + ".sha256.txt" if checksum else download_url)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def _redirect(self, location: str) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", location)
        self.end_headers()

    def _send_html(
        self,
        payload: bytes,
        status: HTTPStatus = HTTPStatus.OK,
        cache_control: str = "no-store",
    ) -> None:
        self._send_bytes(payload, "text/html; charset=utf-8", status=status, cache_control=cache_control)

    def _send_bytes(
        self,
        payload: bytes,
        content_type: str,
        filename: str | None = None,
        status: HTTPStatus = HTTPStatus.OK,
        cache_control: str = "no-store",
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", cache_control)
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if content_type.startswith("text/html"):
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data: https://*.google-analytics.com "
                "https://www.googletagmanager.com; style-src 'self' 'unsafe-inline'; "
                "script-src 'self' 'unsafe-inline' https://www.googletagmanager.com "
                "https://cdn.jsdelivr.net; "
                "connect-src 'self' https://*.google-analytics.com https://analytics.google.com "
                "https://www.googletagmanager.com https://*.supabase.co; "
                "form-action 'self'; frame-ancestors 'none'; "
                "base-uri 'self'",
            )
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args: Any) -> None:
        return


def main() -> None:
    parser = argparse.ArgumentParser(description="Run FigureCheck as a local web app.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    server = PreviewServer((args.host, args.port), FigureCheckHandler)
    url = f"http://{args.host}:{args.port}"
    print(f"FigureCheck Web v{WEB_VERSION} ({BUILD_TIMESTAMP}) running at {url}")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
