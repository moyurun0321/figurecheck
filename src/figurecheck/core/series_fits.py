"""Per-series fit settings shared by both editors. Never cache data or coefficients."""
from __future__ import annotations

from dataclasses import replace
import json
import math
import re

from figurecheck.core.models import FIT_MODELS, FigureSpec, SeriesFit


# Each key names exactly one editable setting. Do not hydrate arbitrary FigureSpec fields.
NAMES = {
    "fit_model": "fit_model", "degree": "polynomial_degree", "spline_boundaries": "spline_boundaries",
    "manual_function": "manual_function", "custom_regression": "custom_regression",
    "regression_method": "regression_method", "fit_point_x": "fit_point_x", "fit_point_y": "fit_point_y",
    "fit_slope": "fit_slope", "force_fit_point": "force_fit_point", "force_fit_slope": "force_fit_slope",
    "show_fit_point": "show_fit_point", "fit_label": "fit_label", "fit_color": "fit_color",
    "confidence_band": "confidence_band", "prediction_band": "prediction_band",
    "excluded_fit_rows": "excluded_fit_rows",
}
DEFAULT = FigureSpec("", "")


def values(spec):
    return {name: getattr(spec, field) for name, field in NAMES.items()}


def _decode(options):
    result = {}
    for name, field in NAMES.items():
        value = options.get(name, getattr(DEFAULT, field))
        default = getattr(DEFAULT, field)
        if field == "excluded_fit_rows":
            if not isinstance(value, (list, tuple)) or not all(isinstance(v, str) for v in value):
                raise ValueError
            value = tuple(dict.fromkeys(value))
        elif isinstance(default, bool):
            if not isinstance(value, bool):
                raise ValueError
        elif field == "polynomial_degree":
            value = min(999, max(1, int(float(value or 2))))
        elif isinstance(default, float):
            value = float(value or 0)
            if not math.isfinite(value) or abs(value) > 1e300:
                raise ValueError
        elif not isinstance(value, str):
            raise ValueError
        if field == "fit_model" and value not in FIT_MODELS:
            raise ValueError
        if field == "regression_method" and value not in ("Ordinary", "Weighted", "Orthogonal"):
            raise ValueError
        if field == "fit_color" and value and not re.fullmatch("#[a-fA-F0-9]{6}", value):
            raise ValueError
        if field == "custom_regression" and len(value) > 4096:
            raise ValueError
        result[field] = value
    return tuple(result.items())


def parse(text, renames=None):
    if not text:
        return ()
    try:
        entries = json.loads(text)
        if not isinstance(entries, list) or len(entries) > 512:
            raise ValueError
        fits = {}
        for row in entries:
            if not isinstance(row, list) or len(row) != 4:
                raise ValueError
            column, group, split, options = row
            if not isinstance(column, str) or not isinstance(options, dict):
                raise ValueError
            if (group is not None and not isinstance(group, str)) or (split is not None and not isinstance(split, str)):
                raise ValueError
            if renames:
                column, split = renames.get(column, column), renames.get(split, split)
            item = SeriesFit(column, group, split, _decode(options))
            fits[item.key] = item
        return tuple(fits.values())
    except (ValueError, TypeError, RecursionError, OverflowError) as exc:
        raise ValueError("The saved series settings are invalid. Check this figure or restore an earlier copy.") from exc


def encode(fits):
    entries = []
    for item in fits or ():
        fields = dict(item.settings)
        options = {key: fields[field] for key, field in NAMES.items()
                   if field in fields and fields[field] != getattr(DEFAULT, field)}
        if options:
            entries.append([*item.key, options])
    return json.dumps(entries, ensure_ascii=False, separators=(",", ":"))


def select(spec, column, group, previous=None):
    """Keep ownership when the active series is hidden, removed or regrouped."""
    previous = previous or (spec.analysis_y_col or spec.y_col, spec.analysis_group, spec.group_col)
    target = (column, group, spec.group_col)
    if previous == target:
        return spec
    stored = [item for item in spec.other_fits or () if item.key not in (previous, target)]
    if previous[1] is not None or not previous[2]:
        stored.append(SeriesFit(*previous, _decode(values(spec))))
    config = next((item for item in spec.other_fits or () if item.key == target), None)
    return replace(spec, analysis_y_col=column, analysis_group=group, other_fits=tuple(stored),
                   **dict(config.settings if config else _decode({})))


def migrate(spec, choices):
    """Older projects applied the active model independently to every visible line."""
    settings = values(spec)
    settings.update(fit_color="", fit_label="")
    stored = tuple(SeriesFit(column, group, spec.group_col, _decode(settings))
                   for column, group in choices if (column, group) != (spec.analysis_y_col or spec.y_col, spec.analysis_group))
    return replace(spec, other_fits=stored)
