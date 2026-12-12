"""Small data previews for the assistant and validated, editable plot proposals."""
from __future__ import annotations

from base64 import b64decode
from io import BytesIO
import json
from math import isfinite
from urllib.parse import urlencode
from zipfile import BadZipFile, ZipFile

import numpy as np
import pandas as pd
from PIL import Image, UnidentifiedImageError

from figurecheck.core.data import numeric_columns


FITS = ("None", "Linear", "Polynomial", "Log-log linear", "Logarithmic", "Exponential", "Power")
KINDS = ("Scatter", "Line", "Error bar")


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
FORMAT = {
    "type": "json_schema", "name": "figurecheck_reply", "strict": True,
    "schema": _object({"answer": _TEXT, "graph": {"anyOf": [_GRAPH, {"type": "null"}]}}),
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
            if kind == "jpeg":
                with Image.open(BytesIO(content), formats=["JPEG"]) as img:
                    if max(img.size) > 1600:
                        raise AttachmentError("Resize the image to 1600 pixels or less.")
                    img.verify()
                image = "data:image/jpeg;base64," + file["base64"]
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
                raise AttachmentError("Choose one table, optionally with a chart image.")
        except AttachmentError:
            raise
        except (BadZipFile, UnidentifiedImageError, Image.DecompressionBombError, ValueError,
                TypeError, KeyError, OSError, ImportError, OverflowError) as exc:
            raise AttachmentError("Could not read this file. Try a CSV or a chart image.") from exc
    if frame is not None:
        if frame.empty or len(frame.columns) > 40 or len(frame) > 10000 or frame.size > 150000:
            raise AttachmentError("Use a table with up to 40 columns, 10,000 rows and 150,000 cells.")
    return frame, image


def describe(frame: pd.DataFrame) -> str:
    # Bound the prompt independently of file size. Do not send a session ID,
    # filename, index, original workbook, formulas or other project settings.
    columns = [str(c)[:80] for c in frame.columns]
    ranges = {}
    for name in numeric_columns(frame):
        numbers = pd.to_numeric(frame[name], errors="coerce").dropna()
        numbers = numbers[np.isfinite(numbers)]
        if len(numbers):
            ranges[name[:80]] = [float(numbers.min()), float(numbers.max())]
    sample = frame.head(12).astype(object)
    rows = []
    for row in sample.where(sample.notna(), "").astype(str).values.tolist():
        item = [value[:60] for value in row]
        if len(json.dumps(rows + [item], ensure_ascii=False)) > 3600:
            break
        rows.append(item)
    return json.dumps({"columns": columns, "row_count": len(frame), "numeric_ranges": ranges,
                       "first_rows": rows}, ensure_ascii=False)


def proposal(graph: dict, frame: pd.DataFrame | None, has_image: bool, create_session) -> dict:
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
    if bool(error) != (kind == "Error bar") or error in (x, y):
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

    sid, _ = create_session(frame.copy(), "FigureCheck draft.csv", {})
    query = urlencode({
        "sid": sid, "workspace": "figure", "settings_present": 1,
        "graph_type": kind, "x_col": x, "y_col": y, "yerr_col": error, "group_col": "",
        "title": title or f"{y} vs {x}", "x_label": x, "y_label": y,
        "fit_model": fit, "degree": degree if fit == "Polynomial" else 2,
    })
    return {"url": "/?" + query, "title": title or f"{y} vs {x}", "source": caption,
            "rows": len(frame), "x": x, "y": y, "kind": kind, "fit": fit}
