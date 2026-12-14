from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from figurecheck.core.data import guess_label, numeric_columns
from figurecheck.core.models import FigureSpec
from figurecheck.core.uncertainty import error_hints


@dataclass
class AutoFigureResult:
    spec: FigureSpec
    confidence: float
    reasons: list[str]


def infer_figure_spec(df: pd.DataFrame, csv_path: str | None = None) -> AutoFigureResult:
    """Choose measurements before matching their uncertainty columns."""
    numeric = numeric_columns(df)
    hints = error_hints(df, numeric)
    reserved = set(hints.columns)
    cols = [c for c in numeric if c not in reserved]
    measured = [name for name in cols if df[name].notna().any()]
    if len(measured) == 1:
        from figurecheck.core.chart_summary import labels

        y = measured[0]
        category = next((str(col) for col in df if col not in numeric and df[col].notna().any()), None)
        if category and len(df) <= 500:
            x, kind = category, "Column"
            reason = f"Each row has a name in {x} and a measurement in {y}."
        else:
            x, kind = next((str(c) for c in df if c != y), y), "Histogram"
            reason = f"One measurement column, {y}, can be shown as a distribution."
        title, xlabel, ylabel = labels(kind, x, y)
        err = hints.for_axes(x, (y,)).get(y) if kind == "Column" else None
        spec = FigureSpec(x, y, graph_type=kind, title=title, x_label=xlabel, y_label=ylabel,
                          yerr_col=err, show_legend=True)
        return AutoFigureResult(spec, 0.8, [reason])
    if len(cols) < 2:
        raise ValueError("Choose a numeric measurement column in addition to any error columns.")

    reasons: list[str] = []
    confidence = 0.35

    x_col = _guess_x_column(df, cols, reasons)
    y_col = _guess_y_column(df, cols, x_col, reasons)
    matches = hints.for_axes(x_col, (y_col,))
    xerr_col, yerr_col = matches.get(x_col), matches.get(y_col)
    for axis, column, error in (("X", x_col, xerr_col), ("Y", y_col, yerr_col)):
        if error:
            reasons.append(f"Using '{error}' for {axis} error bars on '{column}'.")

    if x_col:
        confidence += 0.2

    if y_col:
        confidence += 0.2

    if matches:
        confidence += 0.15

    x_label = guess_label(x_col)
    y_label = guess_label(y_col)

    title = _make_title(x_col, y_col, csv_path)

    graph_type = "Error bar" if matches else "Scatter"

    invert_y_axis = _looks_like_magnitude(y_col)

    if invert_y_axis:
        reasons.append("The y column looks like astronomical magnitude, so the y-axis was inverted.")

    spec = FigureSpec(
        x_col=x_col,
        y_col=y_col,
        xerr_col=xerr_col,
        yerr_col=yerr_col,
        graph_type=graph_type,
        fit_model="None",
        polynomial_degree=2,
        show_residuals=False,
        title=title,
        x_label=x_label,
        y_label=y_label,
        dpi=100,
        scale=1.0,
        font_size=16,
        width_px=1600,
        height_px=1000,
        log_x=False,
        log_y=False,
        invert_y_axis=invert_y_axis,
    )

    return AutoFigureResult(
        spec=spec,
        confidence=min(confidence, 0.95),
        reasons=reasons,
    )


def _guess_x_column(df: pd.DataFrame, cols: list[str], reasons: list[str]) -> str:
    priority_words = [
        "phase",
        "time",
        "date",
        "jd",
        "mjd",
        "bjd",
        "hjd",
        "temperature",
        "temp",
        "concentration",
        "distance",
        "wavelength",
        "frequency",
        "period",
    ]

    for col in cols:
        if _clean(col) == "x":
            reasons.append(f"Selected '{col}' because it is labeled X.")
            return col
    for word in priority_words:
        for col in cols:
            if word in _clean(col):
                reasons.append(f"Selected '{col}' as x because its name contains '{word}'.")
                return col

    # Fallback: first numeric column
    reasons.append(f"Selected '{cols[0]}' as x because it is the first numeric column.")
    return cols[0]


def _guess_y_column(
    df: pd.DataFrame,
    cols: list[str],
    x_col: str,
    reasons: list[str],
) -> str:
    priority_words = [
        "mag",
        "magnitude",
        "flux",
        "intensity",
        "brightness",
        "luminosity",
        "radius",
        "temperature",
        "temp",
        "absorbance",
        "voltage",
        "current",
        "rate",
        "velocity",
        "height",
        "pressure",
        "mass",
    ]

    possible = [col for col in cols if col != x_col]

    for col in possible:
        if _clean(col) == "y":
            reasons.append(f"Selected '{col}' because it is labeled Y.")
            return col
    for word in priority_words:
        for col in possible:
            if word in _clean(col):
                reasons.append(f"Selected '{col}' as y because its name contains '{word}'.")
                return col

    if possible:
        reasons.append(f"Selected '{possible[0]}' as y because it is the first available numeric column after x.")
        return possible[0]

    # Very rare fallback
    return cols[1]


def _make_title(x_col: str, y_col: str, csv_path: str | None) -> str:
    y_label = guess_label(y_col)
    x_label = guess_label(x_col)

    if csv_path:
        stem = Path(csv_path).stem.replace("_", " ").replace("-", " ").strip()

        if stem:
            return f"{y_label} vs {x_label}"

    return f"{y_label} vs {x_label}"


def _looks_like_magnitude(col: str) -> bool:
    c = _clean(col)

    return (
        c == "mag"
        or "magnitude" in c
        or c.endswith("_mag")
        or c.startswith("mag_")
    )


def _clean(text: str) -> str:
    return text.strip().lower().replace(" ", "_").replace("-", "_")
