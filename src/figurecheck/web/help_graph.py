"""Table and document input, validated plot edits and editable plot proposals."""
from __future__ import annotations

from base64 import b64decode
from io import BytesIO
import json
import re
from math import isfinite
from urllib.parse import urlencode
from zipfile import BadZipFile, ZipFile

import numpy as np
import pandas as pd
from PIL import Image, UnidentifiedImageError

from figurecheck.core.data import AXIS_TRANSFORMS, numeric_columns
from figurecheck.core.fitting import evaluate_manual_function, sample_function_branches
from figurecheck.core.models import BAR_CHARTS, GRAPH_TYPES


FITS = ("None", "Linear", "Polynomial", "Log-log linear", "Logarithmic", "Exponential", "Power")
KINDS = ("Scatter", "Line", "Error bar", "Area", "Step")


def _object(fields: dict) -> dict:
    return {
        "type": "object", "properties": fields,
        "required": list(fields), "additionalProperties": False,
    }


_TEXT = {"type": "string"}
_GRAPH = _object({
    "source": {"type": "string", "enum": ["table", "example", "provided", "estimate"]},
    "title": _TEXT, "x": _TEXT, "y": _TEXT, "y_error": _TEXT,
    "kind": {"type": "string", "enum": list(KINDS)},
    "fit": {"type": "string", "enum": list(FITS)}, "degree": {"type": "integer"},
    "points": {"type": "array", "items": _object({"x": {"type": "number"}, "y": {"type": "number"}})},
})
_CURVE = _object({"expression": _TEXT, "lower": {"type": "number"}, "upper": {"type": "number"}})
SPECIAL_FUNCTIONS = ("zeta", "gamma", "erf", "erfc", "digamma", "j0", "j1", "i0", "i1", "sinc")
CURVE_GUIDE = """For a mathematical function, use a calculated curve, not web observations. Use x,
pi, e, explicit multiplication, ^, sin, cos, tan, exp, sqrt, log, abs, or a single special function
of x: """ + ", ".join(SPECIAL_FUNCTIONS) + """. sinc is normalized. Avoid poles of special functions.
Use the full requested range for reciprocal and tangent graphs. The plotter separates their branches.
For zeta, gamma, erf, erfc or digamma on a complex vertical line use abs, real or imag around
the function, e.g. abs(gamma(0.5+i*x)). Choose a meaningful interval and projection from the
conversation, describe that choice, or ask a short question if the choice is unclear."""

CURVE_TOOL = {
    "type": "function", "name": "plot_function", "strict": True,
    "description": "Plot a mathematical function only, never approximate empirical observations. " + CURVE_GUIDE,
    "parameters": _CURVE,
}

_BOOL = {
    "show_gradient_bounds", "highlight_outliers", "log_x", "log_y", "show_legend", "show_data_legend", "invert_y_axis", "show_residuals",
    "force_fit_point", "show_fit_point", "force_fit_slope", "show_sd", "show_95",
    "confidence_band", "prediction_band", "histogram_percent",
}
_NUMERIC = {
    "outlier_iqr_multiplier": (0.5, 5), "degree": (1, 20), "font_size": (8, 48), "scale": (0.5, 3),
    "width_px": (400, 8000), "height_px": (300, 8000), "histogram_bins": (1, 100),
    **{key: (-1e100, 1e100) for key in (
        "fit_point_x", "fit_point_y", "fit_slope", "x_range_min", "x_range_max", "y_range_min", "y_range_max",
    )},
}
_CHOICES = {
    "fit_model": (*FITS, "Gaussian", "Sine", "Fourier", "Cubic spline"),
    "gradient_mode": ("Automatic", "Manual"),
    "x_transform": AXIS_TRANSFORMS, "y_transform": AXIS_TRANSFORMS,
    "regression_method": ("Ordinary", "Weighted", "Orthogonal"),
    "graph_type": GRAPH_TYPES,
    "stats_trend": ("Linear trend", "Selected fit model"),
    "outlier_method": ("Residual 1.5 IQR", "Residual 3 z-score", "Mahalanobis 97.5%", "Cook's distance"),
    "legend_location": ("best", "upper right", "upper left", "lower left", "lower right",
                        "center right", "center left", "upper center", "lower center"),
}
_COLORS = {"data_color", "fit_color", "outlier_color", "excluded_fit_color"}
_COLUMNS = {"x_col", "y_col", "yerr_col", "xerr_col", "group_col"}
_LABELS = {"title", "x_label", "y_label", "fit_label", "data_label", "spline_boundaries"}
FIELDS = _BOOL | _COLORS | _COLUMNS | _LABELS | _NUMERIC.keys() | _CHOICES.keys() | {"plot_code"}
_EDIT = _object({"field": {"type": "string", "enum": sorted(FIELDS)}, "value": _TEXT})
FORMAT = {
    "type": "json_schema", "name": "figurecheck_reply", "strict": True,
    "schema": _object({
        "answer": _TEXT, "graph": {"anyOf": [_GRAPH, {"type": "null"}]},
        "edits": {"type": "array", "items": _EDIT},
        "curve": {"anyOf": [_CURVE, {"type": "null"}]},
    }),
}


class AttachmentError(ValueError):
    pass


def attachment(data: dict, sessions: dict, read_table) -> tuple[pd.DataFrame | None, str]:
    sid = data.get("table", "")
    if sid:
        if not isinstance(sid, str) or sid not in sessions:
            raise AttachmentError("The table expired. Reopen it and try again.")
        frame = sessions[sid]["df"]
    else:
        frame = None
    image = ""
    if "file" in data:
        file = data["file"]
        if not isinstance(file, dict) or not isinstance(file.get("base64"), str):
            raise AttachmentError("Select the attachment again.")
        try:
            content = b64decode(file["base64"], validate=True)
            kind = file.get("kind")
            if not 0 < len(content) <= 1024 * 1024:
                raise AttachmentError("Choose a nonempty file up to 1 MB.")
            if kind == "pdf":
                if not content.startswith(b"%PDF-") or b"%%EOF" not in content[-1024:]:
                    raise AttachmentError("Choose a readable PDF document.")
                image = "data:application/pdf;base64," + file["base64"]
            elif kind in ("jpeg", "png"):
                with Image.open(BytesIO(content), formats=[kind.upper()]) as img:
                    if max(img.size) > 1600:
                        raise AttachmentError("Resize the image to 1600 pixels or less.")
                    img.verify()
                image = f"data:image/{kind};base64," + file["base64"]
            elif kind in ("csv", "tsv", "xlsx") and frame is None:
                if kind == "xlsx":
                    with ZipFile(BytesIO(content)) as workbook:
                        if sum(entry.file_size for entry in workbook.infolist()) > 8 * 1024 * 1024:
                            raise AttachmentError("This workbook is too large. Try a smaller CSV.")
                try:
                    frame = read_table("attachment." + kind, content)
                except Exception as exc:
                    # Spreadsheet readers can also raise engine-specific parsing errors.
                    raise AttachmentError("This file could not be read. Try exporting it as CSV.") from exc
            else:
                raise AttachmentError("Choose one table, optionally with a chart image or PDF.")
        except AttachmentError:
            raise
        except (BadZipFile, UnidentifiedImageError, Image.DecompressionBombError, ValueError,
                TypeError, KeyError, OSError, ImportError, OverflowError) as exc:
            raise AttachmentError("Could not read this file. Try a CSV or a chart image.") from exc
    if frame is not None and frame.empty:
        raise AttachmentError("The selected table is empty.")
    return frame, image


def describe(frame: pd.DataFrame) -> str:
    # Send all values or none. Bound the request by size, not an arbitrary row sample.
    message = "This full table is too large to send. Use a smaller table or turn off Share current table."
    if frame.size > 200_000:
        raise AttachmentError(message)
    table = frame.to_csv(index=False, lineterminator="\n")
    if len(table.encode()) > 400_000:
        raise AttachmentError(message)
    return table


GUIDE_KINDS = ("x", "y", "x_band", "y_band", "curve")


def read_guides(value: str) -> tuple[tuple[str, str, str, str, str], ...]:
    if not value:
        return ()
    if len(value) > 1200:
        raise ValueError("Keep reference layers short.")
    try:
        raw = json.loads(value)
    except RecursionError as exc:
        raise ValueError("Invalid reference layers.") from exc
    if not isinstance(raw, list) or len(raw) > 4:
        raise ValueError("Use up to four reference layers.")
    for item in raw:
        if (not isinstance(item, list) or len(item) != 5 or
                not all(isinstance(v, str) and v.isprintable() for v in item)):
            raise ValueError("Invalid reference layer.")
        kind, start, end, label, color = item
        if (kind not in GUIDE_KINDS or not 0 < len(label) <= 48 or not 0 < len(start) <= 96 or
                not re.fullmatch("#[0-9a-fA-F]{6}", color)):
            raise ValueError("Use a valid layer type, short label, and hex color.")
        if kind != "curve":
            bounds = [float(start), float(end)] if kind.endswith("_band") else [float(start)]
            if not all(abs(bound) <= 1e100 for bound in bounds) or (len(bounds) > 1 and bounds[1] <= bounds[0]):
                raise ValueError("Specify finite bounds in increasing order.")
    return tuple(tuple(item) for item in raw)


def guide_value(guides) -> str:
    return json.dumps(guides, ensure_ascii=False, separators=(",", ":")) if guides else ""


def edit_catalog() -> dict:
    """Describe precisely the same fields and limits the validator accepts."""
    return {"options": _CHOICES, "true/false": sorted(_BOOL), "limits": _NUMERIC,
            "columns": sorted(_COLUMNS), "text": sorted(_LABELS), "#RRGGBB": sorted(_COLORS),
            "code": {"plot_code": "Full graph editor source (up to 32 statements). Empty string removes it."}}


def validated_edits(edits: list, frame: pd.DataFrame, *, current_kind="Scatter") -> dict[str, str]:
    """Validate the whole change, never partially apply a malformed response."""
    if not isinstance(edits, list) or not 1 <= len(edits) <= len(FIELDS):
        raise ValueError
    kind = next((e.get("value") for e in edits if isinstance(e, dict) and e.get("field") == "graph_type"), current_kind)
    patch = {}
    for edit in edits:
        if not isinstance(edit, dict) or edit.keys() != {"field", "value"}:
            raise ValueError
        key, value = edit["field"], edit["value"]
        if key not in FIELDS or key in patch or not isinstance(value, str):
            raise ValueError
        if key == "plot_code":
            if len(value) > 6000 or value.count("\n") > 119:
                raise ValueError("Keep graph code within 120 lines and 6,000 characters.")
            patch[key] = value.replace("\r\n", "\n")
            continue
        if len(value) > 180 or not value.isprintable():
            raise ValueError
        if key in _BOOL and value not in ("true", "false"):
            raise ValueError
        if key in _COLORS and not re.fullmatch("#[0-9a-fA-F]{6}", value):
            raise ValueError
        if key in _CHOICES and value not in _CHOICES[key]:
            raise ValueError(f"Choose an available option for {key}.")
        if key in _NUMERIC:
            lower, upper = _NUMERIC[key]
            if not lower <= float(value) <= upper:
                raise ValueError
            if key in ("degree", "font_size", "width_px", "height_px", "histogram_bins"):
                value = str(int(value))
        if key in _COLUMNS and (value or key in ("x_col", "y_col")):
            labels = key == "group_col" or (key == "x_col" and kind in BAR_CHARTS)
            if value not in (frame.columns if labels else numeric_columns(frame)):
                raise ValueError(f"Select an existing column for {key}.")
        patch[key] = value
    for axis in ("x", "y"):
        if {axis + "_range_min", axis + "_range_max"} <= patch.keys():
            if float(patch[axis + "_range_min"]) >= float(patch[axis + "_range_max"]):
                raise ValueError
    if patch.get("show_gradient_bounds") == "true":
        patch.setdefault("gradient_mode", "Automatic")
        patch.setdefault("graph_type", "Error bar")
    return patch


_BOUND = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?"
_EXPLICIT_CURVE = re.compile(
    r"(?:(?:can|could|would) you )?(?:please )?"
    r"(?:(?:create|make|draw|generate|show(?: me)?) )?(?:(?:a|the) )?"
    r"(?:(?:graph|plot|curve)(?: of| for)? )?"
    r"(?:y|f\s*\(\s*x\s*\))\s*=\s*(?P<expression>[a-z0-9.+*/^%() ²³-]{1,120}?)"
    rf"\s+from\s+(?:x\s*=\s*)?(?P<lower>{_BOUND})\s+to\s+(?:x\s*=\s*)?(?P<upper>{_BOUND})[.?!]?",
    re.IGNORECASE,
)


def explicit_curve(question: str) -> dict | None:
    """Only standalone equation commands with numeric bounds bypass the planner."""
    text = " ".join(question.split()).replace("−", "-").replace("×", "*")
    match = _EXPLICIT_CURVE.fullmatch(text)
    if not match:
        return None
    expression = match["expression"].strip().lower()
    # Leave prose, implicit multiplication and compound requests to the planner.
    if re.search(r"\w\s+\w|\d[a-df-z]|\b[a-z]{2,}\b(?!\s*\()", expression.replace("pi", "1")):
        return None
    return {"expression": expression, "lower": float(match["lower"]), "upper": float(match["upper"])}


def curve_title(expression: str) -> str:
    powers = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
    return "y = " + re.sub(r"(?:\^|\*\*)\s*(-?\d+)(?![\w.])",
                           lambda match: match[1].translate(powers), expression)


def _function_samples(expression, x):
    """Evaluate a bounded special function or a projection along a vertical complex slice."""
    match = re.fullmatch(
        r"(?:(abs|real|imag)\(([a-z0-9]+)\(([+-]?\d+(?:\.\d+)?)\+i\*x\)\)|([a-z0-9]+)\(x\))",
        expression.replace(" ", "").lower(),
    )
    if not match or (name := match[2] or match[4]) not in SPECIAL_FUNCTIONS:
        return evaluate_manual_function(expression, x)
    from scipy import special

    if np.max(np.abs(x)) > 10000:
        raise ValueError
    arg = x
    if match[1]:
        offset = float(match[3])
        if name not in {"zeta", "gamma", "erf", "erfc", "digamma"} or abs(offset) > 100:
            raise ValueError
        arg = offset + 1j * x
    crosses_real = not match[1] or x[0] <= 0 <= x[-1]
    lo, hi = float(arg.real[0]), float(arg.real[-1])
    if crosses_real and ((name == "zeta" and lo <= 1 <= hi) or
                         (name in {"gamma", "digamma"} and np.ceil(lo) <= min(0, hi))):
        raise ValueError
    with np.errstate(all="ignore"):
        values = getattr(special, name)(arg)
        if match[1]:
            values = {"abs": np.abs, "real": np.real, "imag": np.imag}[match[1]](values)
    if not np.all(np.isfinite(values)):
        raise ValueError
    return values


def theoretical_curve(curve: dict, create_session, settings: dict | None = None, *, question="") -> dict:
    """Sample a theoretical function with the same restricted parser as Manual function."""
    if not isinstance(curve, dict) or curve.keys() != _CURVE["properties"].keys():
        raise ValueError
    expression, lower, upper = curve["expression"], curve["lower"], curve["upper"]
    if not isinstance(expression, str) or not expression.isprintable() or not 0 < len(expression) <= 120:
        raise ValueError
    if not all(type(v) in (int, float) and isfinite(v) and abs(v) <= 1e100 for v in (lower, upper)):
        raise ValueError
    if lower >= upper:
        raise ValueError
    expression = re.sub(r"^y\s*=\s*", "", expression.strip(), flags=re.I)
    expression = re.sub(r"\bx2\b", "x^2", expression.replace("²", "^2").replace("³", "^3"))
    x = np.linspace(lower, upper, 401)
    groups = np.ones(len(x), dtype=int)
    try:
        if (re.search(r"/|\^|\*\*|\btan\s*\(", expression)
                and re.search(r"[/÷]|\b(?:reciprocal|rational|tan|tangent|asymptotes?|discontinu\w*|gaps?)\b|(?:\^|\*\*)\s*-", question, re.I)):
            y, groups = sample_function_branches(expression, x)
            x, y, groups = x[groups > 0], y[groups > 0], groups[groups > 0]
        else:
            y = _function_samples(expression, x)
    except (SyntaxError, ArithmeticError, RecursionError, TypeError) as exc:
        raise ValueError from exc
    if np.any(np.abs(y) > 1e100) or len(np.unique(x)) != len(x):
        raise ValueError
    preferences = {k: v for k, v in (settings or {}).items() if k in {"workspace_mode", "language", "theme"}}
    frame = pd.DataFrame({"x": x, "y": y})
    style = {"hide_line_markers": "1"}
    if groups.max() > 1:
        frame["Branch"] = ["Part " + str(group) for group in groups]
        style.update(group_col="Branch", data_colors=json.dumps([
            ["y", part, "Branch", "#1f77b4"] for part in frame["Branch"].unique()
        ]))
    sid, _ = create_session(frame, "Theoretical curve.csv", preferences)
    title = curve_title(expression)
    query = urlencode({
        "sid": sid, "workspace": "figure", "settings_present": 1,
        "graph_type": "Line", "x_col": "x", "y_col": "y", "yerr_col": "",
        "title": title, "x_label": "x", "y_label": "y", "fit_model": "None",
        "legend_settings_present": 1, "data_label": title, **style,
    })
    return {"url": "/app?" + query, "title": title, "source": "Theoretical curve",
            "rows": len(x), "x": "x", "y": "y", "kind": "Line", "fit": "None",
            "domain": [lower, upper], "branches": int(groups.max())}


def proposal(graph: dict, frame: pd.DataFrame | None, has_image: bool, create_session, *,
             current=False, preferences=None) -> dict:
    """Accept only known plot settings. Never accept an action, URL or code from a model."""
    if not isinstance(graph, dict) or graph.keys() != _GRAPH["properties"].keys():
        raise ValueError
    title, x, y, error = (graph[k] for k in ("title", "x", "y", "y_error"))
    if not all(isinstance(v, str) and len(v) <= 100 and v.isprintable() for v in (title, x, y, error)):
        raise ValueError
    if not x.strip() or not y.strip() or x == y:
        raise ValueError
    source, points = graph["source"], graph["points"]
    if frame is not None:
        if source != "table" or points != []:
            raise ValueError
        caption = "Table"
    else:
        if source not in ("example", "provided", "estimate") or (source == "estimate" and not has_image):
            raise ValueError
        if not isinstance(points, list) or not 2 <= len(points) <= 60 or error:
            raise ValueError
        if any(not isinstance(p, dict) or p.keys() != {"x", "y"} or any(
            type(n) not in (int, float) or not isfinite(n) or abs(n) > 1e100 for n in p.values()
        ) for p in points):
            raise ValueError
        if any(c.startswith(("=", "+", "@")) for c in (x, y)):
            raise ValueError
        frame = pd.DataFrame({x: [p["x"] for p in points], y: [p["y"] for p in points]})
        caption = "Estimated from image" if has_image else (
            "Illustrative example" if source == "example" else "AI-transcribed values"
        )
        title = f"{caption}: {title or y + ' vs ' + x}"

    kind, fit, degree = graph["kind"], graph["fit"], graph["degree"]
    if kind not in KINDS or fit not in FITS or type(degree) is not int:
        raise ValueError
    if fit == "Polynomial" and not 1 <= degree <= 6:
        raise ValueError
    if (kind not in ("Area", "Step") and bool(error) != (kind == "Error bar")) or error in (x, y):
        raise ValueError
    cols = [x, y] + ([error] if error else [])
    if not set(cols).issubset(numeric_columns(frame)):
        raise ValueError
    valid = frame[cols].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if len(valid) < 2 or (error and (valid[error] < 0).any()):
        raise ValueError
    minimum = degree + 1 if fit == "Polynomial" else (2 if fit == "Linear" else 3)
    if fit != "None" and valid[x].nunique() < minimum:
        raise ValueError
    if fit in ("Logarithmic", "Log-log linear", "Power") and (valid[x] <= 0).any():
        raise ValueError
    if fit in ("Log-log linear", "Power", "Exponential") and (valid[y] <= 0).any():
        raise ValueError

    if current:
        return {"edits": {"x_col": x, "y_col": y, "yerr_col": error, "x_label": x, "y_label": y,
                          "title": title or f"{y} vs {x}", "graph_type": kind, "fit_model": fit,
                          **({"degree": str(degree)} if fit == "Polynomial" else {})}}
    sid, _ = create_session(frame.copy(), "FigureCheck draft.csv", preferences or {})
    query = urlencode({
        "sid": sid, "workspace": "figure", "settings_present": 1,
        "graph_type": kind, "x_col": x, "y_col": y, "yerr_col": error, "group_col": "",
        "title": title or f"{y} vs {x}", "x_label": x, "y_label": y,
        "fit_model": fit, "degree": degree if fit == "Polynomial" else 2,
    })
    return {"url": "/app?" + query, "title": title or f"{y} vs {x}", "source": caption,
            "rows": len(frame), "x": x, "y": y, "kind": kind, "fit": fit}
