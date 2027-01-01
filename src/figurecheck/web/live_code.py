"""Round-trip the current chart through editable Python settings and drawing commands."""
from __future__ import annotations

import ast
import json
import re

from figurecheck.core.models import DISTRIBUTIONS, SUMMARY_CHARTS, FigureSpec


DRAWING = "# Custom drawing"
LABELS = {"set_title": "title", "set_xlabel": "x_label", "set_ylabel": "y_label"}
NAMES = {"polynomial_degree": "degree", "fit_color_override": "fit_color"}
PLOTS = {"scatter": "Scatter", "plot": "Line", "step": "Step", "errorbar": "Error bar",
         "fill_between": "Area", "bar": "Column", "barh": "Bar"}


def _settings(spec: FigureSpec):
    """Use live bindings, not a snapshot of the numeric observations."""
    xy = spec.graph_type not in SUMMARY_CHARTS
    data = {}
    if spec.graph_type not in DISTRIBUTIONS:
        data["x_col"] = spec.x_col
    data["y_col"] = spec.y_col
    if spec.y_cols:
        data["y_cols"] = list(spec.y_cols)
    if spec.group_col:
        data["group_col"] = spec.group_col
    for axis in ("x", "y") if xy else ("y",):
        if (transform := getattr(spec, axis + "_transform")) != "None":
            data[axis + "_transform"] = transform
        if (error := getattr(spec, axis + "err_col")) and spec.graph_type not in DISTRIBUTIONS:
            data[axis + "err_col"] = error
    yield "Data", data

    chart = dict(graph_type=spec.graph_type, data_color=spec.data_color)
    if spec.data_colors:
        chart["data_colors"] = [list(row) for row in spec.data_colors]
    if spec.graph_type == "Histogram":
        chart.update(histogram_bins=spec.histogram_bins or None, histogram_percent=spec.histogram_percent)
    if xy:
        for name in ("log_x", "log_y", "invert_y_axis"):
            if getattr(spec, name):
                chart[name] = True
    yield "Chart", chart
    if xy:
        fit = dict(fit_model=spec.fit_model)
        if spec.fit_model != "None":
            if spec.fit_model in {"Polynomial", "Fourier"}:
                fit["polynomial_degree"] = spec.polynomial_degree
            fit.update(fit_color_override=spec.fit_color or None, fit_label=spec.fit_label)
            for name in ("show_residuals", "confidence_band", "prediction_band", "show_gradient_bounds"):
                if getattr(spec, name):
                    fit[name] = True
        target = spec.analysis_y_col or spec.y_col
        if spec.analysis_group is not None:
            target += ": " + spec.analysis_group
        yield "Fit: " + repr(target), fit
    yield "Appearance", dict(font_size=spec.font_size, scale=spec.scale, data_label=spec.data_label,
                             show_legend=spec.show_legend, legend_location=spec.legend_location)


def source(spec: FigureSpec) -> str:
    lines = []
    for title, settings in _settings(spec):
        lines.append("# " + title)
        if title == "Chart" and not (spec.y_cols or spec.group_col or spec.data_colors):
            for method, kind in PLOTS.items():
                if kind == spec.graph_type:
                    settings.pop("graph_type")
                    color = settings.pop("data_color")
                    lines.append(f"ax.{method}(x, y, color={color!r})")
                    break
        lines.extend(f"{name} = {value!r}" for name, value in settings.items())
        lines.append("")
    lines.extend(f"ax.{method}({getattr(spec, name)!r})" for method, name in LABELS.items())
    return "\n".join([*lines, "", DRAWING, spec.plot_code])


def _read_settings(header):
    try:
        tree = ast.parse(header)
    except (SyntaxError, ValueError, RecursionError, OverflowError) as exc:
        raise ValueError(f"Line {getattr(exc, 'lineno', 1)}: check the quotes and brackets.") from None
    settings = {}
    for stmt in tree.body:
        call = stmt.value if isinstance(stmt, ast.Expr) else None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
            key, node = stmt.targets[0].id, stmt.value
        elif (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
              and isinstance(call.func.value, ast.Name) and call.func.value.id == "ax"):
            method = call.func.attr
            if method in LABELS and len(call.args) == 1 and not call.keywords:
                key, node = LABELS[method], call.args[0]
            elif method in PLOTS:
                if "graph_type" in settings:
                    raise ValueError(f"Line {stmt.lineno}: put additional series below {DRAWING}.")
                if ([a.id if isinstance(a, ast.Name) else None for a in call.args] != ["x", "y"]
                        or len(call.keywords) != 1 or call.keywords[0].arg != "color"):
                    raise ValueError(f"Line {stmt.lineno}: use ax.{method}(x, y, color='#1769db').")
                settings["graph_type"] = PLOTS[method]
                key, node = "data_color", call.keywords[0].value
            else:
                raise ValueError(f"Line {stmt.lineno}: put additional commands below {DRAWING}.")
        else:
            raise ValueError(f"Line {stmt.lineno}: put additional commands below {DRAWING}.")
        if key in settings:
            raise ValueError(f"Line {stmt.lineno}: {key} is already set.")
        try:
            settings[key] = ast.literal_eval(node)
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise ValueError(f"Line {stmt.lineno}: use a quoted name, number, list, True, False or None.") from None
    return settings


def _value(key, value, old):
    if key == "histogram_bins":
        if value is None:
            return ""
        if type(value) is not int or not 1 <= value <= 100:
            raise ValueError("Use 1 to 100 bins or None for automatic bins.")
    elif key == "fit_color_override":
        if value is None:
            return ""
    elif key == "y_cols":
        if not isinstance(value, list) or not all(isinstance(col, str) for col in value):
            raise ValueError("Use a list of additional Y column names.")
        return value
    elif key == "data_colors":
        if not isinstance(value, list) or len(value) != len(old) or any(
            not isinstance(row, list) or len(row) != 4 or row[:3] != original[:3]
            or not isinstance(row[3], str) or not re.fullmatch("#[0-9a-fA-F]{6}", row[3])
            for row, original in zip(value, old)
        ):
            raise ValueError("Change only the six-digit hex color in each series.")
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    elif isinstance(old, bool):
        if type(value) is not bool:
            raise ValueError(f"Use True or False for {key}.")
        return str(value).lower()
    elif key in {"font_size", "polynomial_degree", "scale"}:
        low, high = {"font_size": (8, 48), "polynomial_degree": (1, 999), "scale": (.5, 3)}[key]
        if type(value) not in (int, float) or not low <= value <= high or (key != "scale" and type(value) is not int):
            raise ValueError(f"Check {key}: use a value from {low} to {high}.")
    elif not isinstance(value, str) or len(value) > 500 or not value.isprintable():
        raise ValueError(f"Use short, quoted text for {key}.")
    if key in {"fit_color_override", "data_color"} and (
        not isinstance(value, str) or not re.fullmatch("#[0-9a-fA-F]{6}", value)
    ):
        raise ValueError(f"Use a hex color like '#1769db' for {key}.")
    return str(value)


def edits(spec: FigureSpec, draft: str) -> dict:
    """Only the diff enters the normal preview path. Never evaluate a submitted script."""
    if len(draft) > 256_000:
        raise ValueError("This draft is too large. Edit the full Python download locally.")
    header, marker, custom = draft.partition("\n" + DRAWING + "\n")
    if not marker:
        if draft.rstrip().endswith("\n" + DRAWING):
            header, custom = draft.rstrip().removesuffix(DRAWING), ""
        else:
            # Pasting an existing standalone drawing is still supported.
            return {"plot_code": draft}
    original = {key: val for _, section in _settings(spec) for key, val in section.items()}
    original.update({key: getattr(spec, key) for key in LABELS.values()})
    new = _read_settings(header)
    if missing := original.keys() - new.keys():
        raise ValueError(f"Keep the {sorted(missing)[0]} setting. Reset to restore the current graph.")
    if extra := new.keys() - original.keys():
        raise ValueError(f"Unknown setting: {sorted(extra)[0]}. Put extra commands below {DRAWING}.")
    patch = {"plot_code": custom}
    for key, old in original.items():
        value = new[key]
        if type(value) is not type(old) or value != old:
            patch[NAMES.get(key, key)] = _value(key, value, old)
    return patch
