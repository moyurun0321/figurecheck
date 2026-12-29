"""Plan independent figures on one editable table, without trusting AI-generated URLs."""
from __future__ import annotations

from dataclasses import replace
from hashlib import sha256
import json
import re
from urllib.parse import parse_qs, urlencode

from figurecheck.core import series_fits
from figurecheck.core.charts import chart_samples
from figurecheck.core.models import DISTRIBUTIONS, SUMMARY_CHARTS
from figurecheck.core.data import axis_expression_label, numeric_columns, series_x_column_for_y
from figurecheck.core.uncertainty import error_hints
from figurecheck.core import chart_summary
from figurecheck.web import help_graph

MAX_BATCH = 25
_NOUN = r"(?:graphs?|figures?|charts?|plots?)"
_NUMBER = r"(?:[0-9]{1,3}|two|three|four|five|six|seven|eight|nine|ten)"
_COUNTS = {word: i for i, word in enumerate("two three four five six seven eight nine ten".split(), 2)}


def requested_layout(question):
    """Return (split, requested count) only for explicit layout instructions."""
    text = " ".join(question.casefold().replace("’", "'").split())
    if re.search(r"\b(?:do not|don't|never|not|no)\s+(?:make |create |use )?(?:separat\w*|split|different)\b"
                 rf"|\b(?:on|in|into) (?:the |a )?(?:one|same|single) {_NOUN}\b"
                 rf"|\b(?:one|single) {_NOUN}\s+(?:with|showing|containing)\b", text):
        return False, None
    count = re.search(rf"\b({_NUMBER}) (?:different |distinct |individual |separate )?{_NOUN}\b", text)
    split = bool(count or re.search(
        r"\b(?:different|separate|distinct|individual|independent|their own) (?:graphs|figures|charts|plots)\b"
        rf"|\b(?:one|a|separate) {_NOUN} (?:each|per|for each)\b"
        rf"|\b(?:split|separate|divide)\b.{{0,100}}\b(?:into|to|across) (?:multiple )?{_NOUN}\b"
        r"|\b(?:graph|plot|show|draw|chart|display)\b.{0,80}\b(?:separately|individually)\b", text))
    if not split:
        return None, None
    count = count or re.search(rf"\b({_NUMBER}) (?:data )?(?:points|series|measurements|columns|variables|curves|lines)\b", text)
    if not count:
        return True, None
    n = count[1]
    number = int(n) if n.isdigit() else _COUNTS[n]
    return number > 1, number


def visible_split(question):
    """Short, unqualified requests refer to the plotted series, not the individual rows."""
    return bool(re.fullmatch(
        rf"(?:(?:can|could|would) you |please |now |just )*(?:split|separate|divide|put|show|plot|draw|give|make|display)"
        rf"(?: (?:the|my|these|those|all|visible|current|plotted|each|of|{_NUMBER}))*"
        rf"(?: (?:them|series|curves|columns|lines|measurements|data points|variables|traces))?"
        rf"(?: (?:into|in|on|as|across))?(?: (?:a|their own|separate|individual|different|distinct|{_NUMBER}|multiple))*"
        rf" (?:{_NOUN}|separately|individually)(?: in (?:the |this )?same project)?(?: please)?[.?!]*",
        " ".join(question.casefold().split())))


def label(name):
    """Make snake-case measurements legible without changing their physical units."""
    stem = name.strip()
    unit = ""
    for suffix, symbol in (("km_h", "km/h"), ("km_s", "km/s"), ("m_s2", "m/s²"), ("m_s", "m/s"),
                           ("km", "km"), ("cm", "cm"), ("mm", "mm"), ("m", "m"), ("s", "s"),
                           ("ms", "ms"), ("kg", "kg"), ("g", "g")):
        if stem.endswith("_" + suffix):
            stem = stem[:-len(suffix)-1]
            unit = f" ({symbol})"
            break
    stem = stem.replace("_", " ").strip()
    return (stem[:1].upper() + stem[1:] + unit) or name


def name_for(y, index):
    return (f"{index}. " + label(y))[:100].strip()


def descriptors(session, sid, views):
    from figurecheck.web.figures import compact
    result = []
    for item in views:
        view = item["query"]
        params = {**view, "sid": [sid], "preview": ["1"]}
        result.append({"name": item["name"], "x": view["x_col"][0], "y": view["y_col"][0],
                       "fit": view.get("fit_model", ["None"])[0],
                       "xError": view.get("xerr_col", [""])[0], "yError": view.get("yerr_col", [""])[0],
                       "preview": "/plot?" + compact(session, urlencode(params, doseq=True))})
    return result


def proposal(frame, state, selected, *, edits=None, count=None, keep=False):
    """Resolve a split against live measurements, not a previous uncommitted preview."""
    from figurecheck.web.app import _series_choices, _spec_from_query
    query = parse_qs(state, keep_blank_values=True, max_num_fields=4000)
    spec = _spec_from_query(frame, query)
    visible = list(dict.fromkeys(c.y_col for c in _series_choices(frame, spec)))
    if not isinstance(selected, list) or not all(isinstance(y, str) for y in selected):
        raise ValueError("Select numeric column names for the separate figures.")
    ys = selected or visible
    if count and len(ys) != count:
        raise ValueError(f"You asked for {count} figures. Which {count} Y columns should I use? "
                         f"I found {len(ys)}: {', '.join(ys[:MAX_BATCH])}.")
    if not 2 <= len(ys) <= MAX_BATCH or len(ys) != len(set(ys)):
        raise ValueError(f"Choose 2 to {MAX_BATCH} different Y columns, one per figure.")
    patch = help_graph.validated_edits(edits, frame, current_kind=spec.graph_type) if edits else {}
    if patch.keys() - {"x_col", "x_label", "fit_model", "degree", "graph_type"}:
        raise ValueError("Choose a shared X column, graph type and optional fit for the separate figures.")
    x = patch.get("x_col", spec.x_col)
    kind = patch.get("graph_type", spec.graph_type)
    if kind in SUMMARY_CHARTS and patch.get("fit_model", "None") != "None":
        raise ValueError("Choose Scatter or Line to use a fit.")
    if not set(ys) <= set(numeric_columns(frame)) or (kind not in DISTRIBUTIONS and x in ys):
        raise ValueError("Select different numeric X and Y columns for the figures.")
    # Only offer to archive an exact split of a combined view, never an unrelated figure.
    combined = (len(ys) > 1 and set(ys) == set(visible) == {spec.y_col, *spec.y_cols} and x == spec.x_col)
    return {"ys": ys, "edits": edits or [], "combined": combined, "keep": keep or not combined}


def prepare(session, query, plan):
    """Validate every graph before recording any. Recompute at Apply to reject stale data."""
    from figurecheck.web import figures, workflow
    from figurecheck.web.app import _clean_series, _fit_summary, _plot_rows, _query_from_spec, _spec_from_query
    if not isinstance(plan, dict) or not isinstance(plan.get("ys"), list) or len(plan["ys"]) > MAX_BATCH:
        raise ValueError("Check the columns for the separate figures.")
    frame = workflow.view(session, query)["df"]
    checked = proposal(frame, urlencode(query, doseq=True), plan["ys"], edits=plan.get("edits"))
    ys = checked["ys"]
    patch = {item["field"]: item["value"] for item in checked["edits"]}
    spec = _spec_from_query(frame, query)
    plotted = {spec.y_col, *spec.y_cols}
    x = patch.get("x_col", spec.x_col)
    matches = error_hints(frame, numeric_columns(frame)).for_axes(x, tuple(ys))
    data = _plot_rows(frame, query)
    views = []
    for i, y in enumerate(ys, 1):
        kind = patch.get("graph_type", spec.graph_type)
        shared = x == spec.x_col and y in plotted and kind not in SUMMARY_CHARTS
        horizontal = series_x_column_for_y(frame, x, y, spec.x_cols) if shared else x
        if kind not in DISTRIBUTIONS and horizontal == y:
            raise ValueError("Use a different horizontal column for " + y + ".")
        same_x = horizontal == spec.x_col
        existing = y in plotted and x == spec.x_col
        group = spec.analysis_group if y == spec.analysis_y_col else None
        item = series_fits.select(spec, y, group) if spec.other_fits is not None else spec
        if not existing or "fit_model" in patch:
            item = replace(item, **{field: getattr(series_fits.DEFAULT, field) for field in series_fits.NAMES.values()})
        xerr = spec.xerr_col if same_x else matches.get(horizontal)
        yerr = spec.error_for(y) if existing else matches.get(y)
        if kind in SUMMARY_CHARTS:
            xerr = None
            if kind in DISTRIBUTIONS:
                yerr = None
        elif kind == "Error bar" and not (xerr or yerr):
            kind = "Scatter"
        elif kind not in ("Area", "Step") and not existing and (xerr or yerr) and "graph_type" not in patch:
            kind = "Error bar"
        if not same_x:
            item = replace(item, x_calc_op="None", x_calc_col=None, x_transform="None",
                           log_x=False, x_range_min=None, x_range_max=None)
        if not existing:
            item = replace(item, y_calc_op="None", y_calc_col=None, y_transform="None", log_y=False, invert_y_axis=False)
        xlabel = patch.get("x_label") or (spec.x_label if same_x else "") or label(horizontal)
        ylabel = (label(y) if item.y_calc_op == item.y_transform == "None" else
                  axis_expression_label(y, item.y_calc_op, item.y_calc_col, item.y_transform))
        item = replace(item, x_col=horizontal, x_cols=(), y_col=y, y_cols=(), analysis_y_col=y,
                       analysis_group=group, y_range_min=None, y_range_max=None, hidden_series=(),
                       xerr_col=xerr, xerr_upper=spec.xerr_upper if same_x else None,
                       yerr_col=yerr, yerr_upper=spec.error_columns(y)[2] if existing else None,
                       series_errors=(), series_upper_errors=(), graph_type=kind,
                       x_label=xlabel, y_label=ylabel, title=f"{ylabel} vs {xlabel}", data_label=ylabel,
                       fit_model=patch.get("fit_model", item.fit_model),
                       polynomial_degree=int(patch.get("degree", item.polynomial_degree)),
                       other_fits=tuple(f for f in item.other_fits or () if f.key[0] == y) if item.other_fits is not None else None,
                       guides=(), show_gradient_bounds=False, selected_outlier_rows=())
        if kind in SUMMARY_CHARTS:
            title, xlabel, ylabel = chart_summary.labels(kind, horizontal, ylabel, item.histogram_percent)
            item = replace(item, title=title, x_label=xlabel, y_label=ylabel, fit_model="None")
            if not chart_samples(data, item)[0]:
                raise ValueError(f"Choose a column with numbers for {y}. No figures were added.")
        elif len(_clean_series(data, item, y, None)) < 2:
            raise ValueError(f"Choose at least two paired values for {horizontal} and {y}. No figures were added.")
        if item.fit_model != "None" and not _fit_summary(data, item)[1]:
            raise ValueError(f"The fit for {y} is unavailable. Check its range or remove the fit.")
        view = parse_qs(_query_from_spec("", item), keep_blank_values=True)
        for k in ("analysis_id", "plot_rows", *figures.PREFERENCES):
            if k in query:
                view[k] = query[k]
        views.append({"name": name_for(y, i), "query": figures.clean_view(view), "archived": False})
    stamp = sha256(json.dumps([workflow.stamp(frame), figures.id_for(query), checked["combined"], views],
                              sort_keys=True).encode()).hexdigest()
    return views, stamp, checked["combined"]
