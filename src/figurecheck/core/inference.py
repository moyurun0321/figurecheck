from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from figurecheck.core.data import guess_label, numeric_columns
from figurecheck.core.models import FigureSpec


@dataclass
class AutoFigureResult:
    spec: FigureSpec
    confidence: float
    reasons: list[str]


def infer_figure_spec(df: pd.DataFrame, csv_path: str | None = None) -> AutoFigureResult:
    """
    Guess a reasonable first graph setup from column names and numeric patterns.

    This is intentionally rule-based for now.
    Later, this can call an AI model only when confidence is low.
    """
    cols = numeric_columns(df)

    if len(cols) < 2:
        raise ValueError("Auto-detect needs at least two numeric columns.")

    reasons: list[str] = []
    confidence = 0.35

    x_col = _guess_x_column(df, cols, reasons)
    y_col = _guess_y_column(df, cols, x_col, reasons)
    yerr_col = _guess_uncertainty_column(cols, y_col, reasons)

    if x_col:
        confidence += 0.2

    if y_col:
        confidence += 0.2

    if yerr_col:
        confidence += 0.15

    x_label = guess_label(x_col)
    y_label = guess_label(y_col)

    title = _make_title(x_col, y_col, csv_path)

    graph_type = "Error bar" if yerr_col else "Scatter"

    invert_y_axis = _looks_like_magnitude(y_col)

    if invert_y_axis:
        reasons.append("The y column looks like astronomical magnitude, so the y-axis was inverted.")

    spec = FigureSpec(
        x_col=x_col,
        y_col=y_col,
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

    possible = [col for col in cols if col != x_col and not _looks_like_uncertainty(col)]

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


def _guess_uncertainty_column(
    cols: list[str],
    y_col: str,
    reasons: list[str],
) -> str | None:
    y_clean = _clean(y_col)

    uncertainty_words = [
        "err",
        "error",
        "uncertainty",
        "unc",
        "sigma",
        "std",
        "stdev",
        "sd",
    ]

    # Strong match: y column name plus error marker
    for col in cols:
        c = _clean(col)

        if col == y_col:
            continue

        if y_clean in c and any(word in c for word in uncertainty_words):
            reasons.append(f"Selected '{col}' as y-error because it appears to match '{y_col}'.")
            return col

    # General match: any uncertainty-looking numeric column
    for col in cols:
        c = _clean(col)

        if col == y_col:
            continue

        if any(word in c for word in uncertainty_words):
            reasons.append(f"Selected '{col}' as y-error because its name looks like an uncertainty column.")
            return col

    return None


def _make_title(x_col: str, y_col: str, csv_path: str | None) -> str:
    y_label = guess_label(y_col)
    x_label = guess_label(x_col)

    if csv_path:
        stem = Path(csv_path).stem.replace("_", " ").replace("-", " ").strip()

        if stem:
            return f"{y_label} vs {x_label}"

    return f"{y_label} vs {x_label}"


def _looks_like_uncertainty(col: str) -> bool:
    c = _clean(col)

    return any(
        word in c
        for word in [
            "err",
            "error",
            "uncertainty",
            "unc",
            "sigma",
            "std",
            "stdev",
            "sd",
        ]
    )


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
