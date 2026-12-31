from __future__ import annotations

from pathlib import Path
import re
from typing import IO

import numpy as np
import pandas as pd

from figurecheck.core.formulas import spreadsheet_column_name
from figurecheck.core.uncertainty import error_hints

COMBINED_X_COL = "__figurecheck_x__"
COMBINED_Y_COL = "__figurecheck_y__"
COMBINED_YERR_COL = "__figurecheck_yerr__"
COMBINED_XERR_COL = "__figurecheck_xerr__"
COMBINED_X_PLUS = "__figurecheck_xerr_upper__"
COMBINED_Y_PLUS = "__figurecheck_yerr_upper__"
COMBINED_X_SOURCE_COL = "__figurecheck_x_source__"
COMBINED_ROW_LABEL_COL = "__figurecheck_row_label__"
COMBINED_GROUP_COL = "__figurecheck_group__"
COMBINED_SEGMENT_COL = "__figurecheck_segment__"
AXIS_OPERATIONS = ("None", "+", "-", "*", "/")
AXIS_TRANSFORMS = ("None", "sin(x)", "cos(x)", "tan(x)", "ln(x)", "log10(x)", "e^x", "sqrt(x)", "x^2", "1/x", "abs(x)")


def _worksheet_column_name(columns: set[str]) -> str:
    preferred = "Worksheet"
    if preferred not in columns:
        return preferred
    counter = 2
    while f"{preferred} {counter}" in columns:
        counter += 1
    return f"{preferred} {counter}"


def included_fit_rows(clean: pd.DataFrame, excluded_rows: tuple[str, ...]) -> pd.DataFrame:
    """Keep source rows chosen for fitting without altering the displayed data."""
    if not excluded_rows:
        return clean
    return clean.loc[~clean[COMBINED_ROW_LABEL_COL].astype(str).isin(excluded_rows)].copy()


def _with_measurement_headers(read) -> pd.DataFrame:
    """An all-numeric first row is data. Read it again to undo pandas' duplicate-name suffixes."""
    frame = read(header=0)
    names = [str(label).strip() for label in frame.columns]
    if names and all(
        re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?(?:\.\d+)?", name) for name in names
    ):
        frame = read(header=None)
        frame.columns = [f"Column {spreadsheet_column_name(i)}" for i in range(frame.shape[1])]
        frame.attrs["figurecheck_numeric_first_row"] = True
    else:
        frame.columns = [name or f"Column {spreadsheet_column_name(i)}" for i, name in enumerate(names)]
        if not frame.columns.is_unique:
            raise ValueError("Two column names match after removing spaces. Give each column a different name.")
    return frame


def read_delimited(source: str | Path | IO[bytes], separator: str) -> pd.DataFrame:
    def read(*, header):
        for encoding in ("utf-8-sig", "cp932"):
            if hasattr(source, "seek"):
                source.seek(0)
            try:
                return pd.read_csv(source, sep=separator, encoding=encoding, header=header)
            except UnicodeDecodeError:
                if encoding == "cp932":
                    raise

    return _with_measurement_headers(read)


def read_excel_workbook(source: str | Path | IO[bytes], *, check_size=None) -> pd.DataFrame:
    """Read every non-empty XLSX worksheet into one lossless table."""
    with pd.ExcelFile(source) as book:
        sheets = {
            name: _with_measurement_headers(lambda header, name=name: book.parse(name, header=header))
            for name in book.sheet_names
        }
    usable = [
        (str(name), frame.dropna(how="all").dropna(axis=1, how="all"))
        for name, frame in sheets.items()
    ]
    usable = [(name, frame) for name, frame in usable if not frame.empty]
    if not usable:
        return pd.DataFrame()
    if len(usable) == 1:
        return usable[0][1].reset_index(drop=True)

    all_columns = {str(column) for _name, frame in usable for column in frame.columns}
    if check_size:
        check_size(sum(len(frame) for _, frame in usable), len(all_columns) + 1)
    worksheet_col = _worksheet_column_name(all_columns)
    combined: list[pd.DataFrame] = []
    for sheet_name, frame in usable:
        sheet_frame = frame.copy()
        sheet_frame.insert(0, worksheet_col, sheet_name)
        combined.append(sheet_frame)
    result = pd.concat(combined, ignore_index=True, sort=False)
    result.attrs["figurecheck_worksheet_column"] = worksheet_col
    result.attrs["figurecheck_worksheets"] = tuple(name for name, _frame in usable)
    return result


def axis_validation_messages(
    df: pd.DataFrame,
    base_col: str,
    op: str = "None",
    other_col: str | None = None,
    transform: str = "None",
    axis_name: str = "axis",
) -> list[str]:
    """Return readable warnings for axis calculations that would create invalid values."""
    if base_col not in df.columns:
        return [f"{axis_name}: column '{base_col}' is not available."]

    messages: list[str] = []
    values = pd.to_numeric(df[base_col], errors="coerce")
    expression = str(base_col)

    if op in AXIS_OPERATIONS and op != "None" and other_col:
        expression = f"{base_col} {op} {other_col}"
        if other_col not in df.columns:
            messages.append(f"{axis_name}: column '{other_col}' is not available for '{expression}'.")
        else:
            other = pd.to_numeric(df[other_col], errors="coerce")
            if op == "/":
                zero_count = int((other == 0).sum())
                if zero_count:
                    messages.append(
                        f"{axis_name}: '{expression}' divides by zero in {zero_count} row"
                        f"{'s' if zero_count != 1 else ''}. Choose another denominator or edit those cells."
                    )
            if op == "+":
                values = values + other
            elif op == "-":
                values = values - other
            elif op == "*":
                values = values * other
            elif op == "/":
                values = values / other.where(other != 0)

    if transform == "ln(x)":
        invalid_count = int((values <= 0).sum())
        if invalid_count:
            messages.append(f"{axis_name}: ln({expression}) needs positive values; {invalid_count} row{'s' if invalid_count != 1 else ''} are <= 0.")
    elif transform == "log10(x)":
        invalid_count = int((values <= 0).sum())
        if invalid_count:
            messages.append(f"{axis_name}: log10({expression}) needs positive values; {invalid_count} row{'s' if invalid_count != 1 else ''} are <= 0.")
    elif transform == "sqrt(x)":
        invalid_count = int((values < 0).sum())
        if invalid_count:
            messages.append(f"{axis_name}: sqrt({expression}) needs non-negative values; {invalid_count} row{'s' if invalid_count != 1 else ''} are < 0.")
    elif transform == "1/x":
        zero_count = int((values == 0).sum())
        if zero_count:
            messages.append(f"{axis_name}: 1/({expression}) divides by zero in {zero_count} row{'s' if zero_count != 1 else ''}.")

    return messages


def load_table(path: str | Path) -> pd.DataFrame:
    """Load a CSV, TSV, or Excel table and drop completely empty rows/columns."""
    table_path = Path(path)
    suffix = table_path.suffix.lower()

    if suffix in {".tsv", ".tab"}:
        df = read_delimited(table_path, "\t")
    elif suffix == ".xlsx":
        df = read_excel_workbook(table_path)
    elif suffix == ".xls":
        raise ValueError("Legacy .xls files are not supported. Save the workbook as .xlsx and open it again.")
    else:
        df = read_delimited(table_path, ",")
    df = df.dropna(how="all").dropna(axis=1, how="all")
    return df


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a tabular data file. Kept for compatibility with older GUI code."""
    return load_table(path)


def numeric_columns(df: pd.DataFrame) -> list[str]:
    """Return columns that can be treated as numeric."""
    numeric: list[str] = []
    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]):
            numeric.append(str(col))
            continue
        converted = pd.to_numeric(df[col], errors="coerce")
        if converted.notna().sum() >= max(2, int(0.5 * len(df))):
            numeric.append(str(col))
    return numeric


def blank_data_table(row_count: int = 8, columns: tuple[str, ...] = ("X", "Y")) -> pd.DataFrame:
    """Create an editable numeric starter table without inventing measurements."""
    safe_rows = max(1, int(row_count))
    safe_columns = tuple(str(column).strip() for column in columns if str(column).strip())
    if len(set(safe_columns)) != len(safe_columns) or len(safe_columns) < 2:
        raise ValueError("A blank data table needs at least two uniquely named columns.")
    return pd.DataFrame(
        {column: pd.Series([np.nan] * safe_rows, dtype=float) for column in safe_columns}
    )


def normalize_edited_table(
    df: pd.DataFrame,
    *,
    blank_row_count: int = 1,
    preserve_blank_rows: bool = False,
) -> pd.DataFrame:
    """Clean table-editor text while retaining numeric columns and a usable blank state."""
    normalized = df.copy()
    for column in normalized.columns:
        values = normalized[column].map(
            lambda value: np.nan
            if pd.isna(value) or (isinstance(value, str) and not value.strip())
            else value.strip()
            if isinstance(value, str)
            else value
        )
        converted = pd.to_numeric(values, errors="coerce")
        populated = values.notna()
        if not populated.any() or converted[populated].notna().all():
            normalized[column] = converted.astype(float)
        else:
            normalized[column] = values

    if preserve_blank_rows:
        return normalized
    normalized = normalized.dropna(how="all")
    if normalized.empty:
        return blank_data_table(blank_row_count, tuple(str(column) for column in df.columns))
    return normalized


def axis_expression_label(
    base_col: str,
    op: str = "None",
    other_col: str | None = None,
    transform: str = "None",
) -> str:
    """Return a readable label for a calculated axis."""
    if op not in AXIS_OPERATIONS or op == "None" or not other_col:
        expression = guess_label(base_col)
    else:
        expression = f"{guess_label(base_col)} {op} {guess_label(other_col)}"
    if transform not in AXIS_TRANSFORMS or transform == "None":
        return expression
    return transform.replace("x", expression)


def apply_axis_transform(values: pd.Series, transform: str = "None") -> pd.Series:
    """Apply a numeric transform to an axis series."""
    if transform not in AXIS_TRANSFORMS or transform == "None":
        return values
    values = pd.to_numeric(values, errors="coerce")
    if transform == "sin(x)":
        return np.sin(values)
    if transform == "cos(x)":
        return np.cos(values)
    if transform == "tan(x)":
        return np.tan(values)
    if transform == "ln(x)":
        return np.log(values.where(values > 0))
    if transform == "log10(x)":
        return np.log10(values.where(values > 0))
    if transform == "e^x":
        return np.exp(values)
    if transform == "sqrt(x)":
        return np.sqrt(values.where(values >= 0))
    if transform == "x^2":
        return values**2
    if transform == "1/x":
        return 1 / values.where(values != 0)
    if transform == "abs(x)":
        return values.abs()
    return values


def compute_axis_values(
    df: pd.DataFrame,
    base_col: str,
    op: str = "None",
    other_col: str | None = None,
    transform: str = "None",
) -> pd.Series:
    """Coerce one column, optionally combined with another numeric column."""
    if base_col not in df.columns:
        return pd.Series(np.nan, index=df.index, dtype="float64")

    values = pd.to_numeric(df[base_col], errors="coerce")
    if op not in AXIS_OPERATIONS or op == "None" or not other_col:
        return apply_axis_transform(values, transform)
    if other_col not in df.columns:
        return apply_axis_transform(values, transform)

    other = pd.to_numeric(df[other_col], errors="coerce")
    if op == "+":
        values = values + other
    elif op == "-":
        values = values - other
    elif op == "*":
        values = values * other
    elif op == "/":
        denominator = other.where(other != 0)
        values = values / denominator
    return apply_axis_transform(values, transform)


def clean_xy(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    yerr_col: str | None = None,
    group_col: str | None = None,
    group_values: tuple[str, ...] = (),
    group_label: str = "",
    group_merge_rules: tuple[tuple[str, tuple[str, ...]], ...] = (),
    x_calc_op: str = "None",
    x_calc_col: str | None = None,
    y_calc_op: str = "None",
    y_calc_col: str | None = None,
    x_transform: str = "None",
    y_transform: str = "None",
) -> pd.DataFrame:
    """Coerce selected columns to numeric and keep rows needed for plotting."""
    extra_cols = [col for col in [x_calc_col, y_calc_col] if col]
    columns = [
        col
        for col in dict.fromkeys([x_col, y_col, *extra_cols] + ([yerr_col] if yerr_col else []))
        if col in df.columns
    ]
    out = df[columns].copy()
    for col in columns:
        if col is not None:
            out[col] = pd.to_numeric(out[col], errors="coerce")
    out[x_col] = compute_axis_values(df, x_col, x_calc_op, x_calc_col, x_transform)
    out[y_col] = compute_axis_values(df, y_col, y_calc_op, y_calc_col, y_transform)
    out = out.dropna(subset=[x_col, y_col])
    if yerr_col:
        out = out[out[yerr_col].isna() | (out[yerr_col] >= 0)]
    return out.sort_values(x_col)


def line_segments(frame, x, y, group):
    """Count blank measurements in X order within each line, before dropping invalid pairs."""
    ordered = frame.dropna(subset=[x]).sort_values(x, kind="stable")
    missing = ordered[y].isna()
    return missing.groupby(ordered[group], dropna=False).cumsum() if ordered[group].notna().any() else missing.cumsum()


def clean_combined_xy(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    x_cols: tuple[str, ...] = (),
    yerr_col: str | None = None,
    group_col: str | None = None,
    group_values: tuple[str, ...] = (),
    group_label: str = "",
    group_merge_rules: tuple[tuple[str, tuple[str, ...]], ...] = (),
    x_calc_op: str = "None",
    x_calc_col: str | None = None,
    y_calc_op: str = "None",
    y_calc_col: str | None = None,
    x_transform: str = "None",
    y_transform: str = "None",
    error_columns: tuple = (),
    mark_gaps: bool = False,
) -> pd.DataFrame:
    """Return one y series paired with the selected x column that owns it."""
    series_x_col = series_x_column_for_y(df, x_col, y_col, x_cols)
    if series_x_col not in df.columns or y_col not in df.columns:
        return pd.DataFrame(
            columns=[
                COMBINED_X_COL,
                COMBINED_Y_COL,
                COMBINED_YERR_COL,
                COMBINED_X_SOURCE_COL,
                COMBINED_ROW_LABEL_COL,
                COMBINED_GROUP_COL,
            ]
        )

    columns = [series_x_col, y_col]
    for candidate in [x_calc_col, y_calc_col, yerr_col, group_col]:
        if candidate and candidate in df.columns:
            columns.append(candidate)
    columns = list(dict.fromkeys(columns))
    combined = df[columns].copy()
    combined[COMBINED_X_COL] = compute_axis_values(df, series_x_col, x_calc_op, x_calc_col, x_transform)
    combined[COMBINED_Y_COL] = compute_axis_values(df, y_col, y_calc_op, y_calc_col, y_transform)
    combined[COMBINED_X_SOURCE_COL] = str(series_x_col)
    combined[COMBINED_ROW_LABEL_COL] = combined.index
    if group_col and group_col in combined.columns:
        group_text = combined[group_col].astype("string").fillna("(blank)")
        group_text = apply_group_merge_rules(group_text, group_values, group_label, group_merge_rules)
        combined[COMBINED_GROUP_COL] = group_text
    else:
        combined[COMBINED_GROUP_COL] = pd.NA
    if yerr_col and yerr_col in combined.columns:
        combined[COMBINED_YERR_COL] = pd.to_numeric(combined[yerr_col], errors="coerce")
    else:
        combined[COMBINED_YERR_COL] = pd.NA

    combined = combined[
        [
            COMBINED_X_COL,
            COMBINED_Y_COL,
            COMBINED_YERR_COL,
            COMBINED_X_SOURCE_COL,
            COMBINED_ROW_LABEL_COL,
            COMBINED_GROUP_COL,
        ]
    ]
    if mark_gaps and combined[COMBINED_Y_COL].isna().any():
        combined[COMBINED_SEGMENT_COL] = line_segments(combined, COMBINED_X_COL, COMBINED_Y_COL, COMBINED_GROUP_COL)
    combined = combined.dropna(subset=[COMBINED_X_COL, COMBINED_Y_COL])
    if yerr_col:
        combined = combined[combined[COMBINED_YERR_COL].isna() | (combined[COMBINED_YERR_COL] >= 0)]
    for name, col in zip((COMBINED_XERR_COL, COMBINED_X_PLUS, COMBINED_Y_PLUS), error_columns):
        if col and col in df.columns:
            values = pd.to_numeric(df.loc[combined.index, col], errors="coerce")
            combined[name] = values.where((values >= 0) & np.isfinite(values))
    return combined.sort_values(COMBINED_X_COL, kind="stable")


def error_arrays(rows):
    """Give Matplotlib and the numerical routines the same two-sided magnitudes."""
    def pair(lower, upper):
        if lower not in rows or (lower == COMBINED_YERR_COL and rows[lower].isna().all() and upper not in rows):
            return None
        lo = rows[lower].to_numpy(dtype=float, na_value=np.nan)
        hi = rows[upper].to_numpy(dtype=float, na_value=np.nan) if upper in rows else lo
        return np.vstack((lo, hi))

    return pair(COMBINED_XERR_COL, COMBINED_X_PLUS), pair(COMBINED_YERR_COL, COMBINED_Y_PLUS)


def apply_group_merge_rules(
    group_text: pd.Series,
    group_values: tuple[str, ...] = (),
    group_label: str = "",
    group_merge_rules: tuple[tuple[str, tuple[str, ...]], ...] = (),
) -> pd.Series:
    """Map category values into one or more user-defined group labels."""
    mapped = group_text.astype("string").fillna("(blank)")
    rules = list(group_merge_rules)
    if group_values and group_label.strip():
        rules.append((group_label.strip(), tuple(group_values)))
    for label, values in rules:
        clean_label = str(label).strip()
        selected_groups = {str(value) for value in values}
        if clean_label and selected_groups:
            mapped = mapped.map(lambda value, label=clean_label, selected=selected_groups: label if str(value) in selected else str(value))
    return mapped


def series_x_column_for_y(df: pd.DataFrame, x_col: str, y_col: str, x_cols: tuple[str, ...] = ()) -> str:
    """Choose the x column that governs a y column based on table order."""
    selected_x_cols = tuple(dict.fromkeys((x_col, *x_cols)))
    column_order = [str(column) for column in df.columns]
    if y_col not in column_order:
        return x_col

    y_position = column_order.index(y_col)
    best_x_col = x_col
    best_position = -1
    for selected_x_col in selected_x_cols:
        if selected_x_col not in column_order:
            continue
        selected_position = column_order.index(selected_x_col)
        if selected_position < y_position and selected_position > best_position:
            best_x_col = selected_x_col
            best_position = selected_position
    return best_x_col


def y_series_columns(y_col: str, y_cols: tuple[str, ...] = (), analysis_y_col: str | None = None) -> tuple[str, ...]:
    """Return the visible y series, preserving user order and uniqueness."""
    columns = [y_col, *y_cols]
    if analysis_y_col:
        columns.append(analysis_y_col)
    return tuple(dict.fromkeys(col for col in columns if col))


def likely_uncertainty_columns(df: pd.DataFrame, y_col: str) -> list[str]:
    """Report only plausible Y uncertainties, not a differently named measurement's errors."""
    hints = error_hints(df, numeric_columns(df))
    candidate = hints.matches.get(y_col, hints.y or hints.generic)
    return [candidate] if candidate and candidate != y_col else []


def guess_label(col: str) -> str:
    """Convert a raw column name into a readable axis label."""
    return col.replace("_", " ").strip().capitalize()


def label_has_unit(label: str) -> bool:
    """Heuristic for labels such as 'Flux / mJy', 'Temperature (K)', or 'Time [days]'."""
    text = label.strip()
    return any(marker in text for marker in ["/", "(", ")", "[", "]"])
