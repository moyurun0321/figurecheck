"""Named views on one project's measurements, and short URLs for long plot settings."""
from __future__ import annotations

from hashlib import sha256
from html import escape
import json
import re
from threading import RLock
from urllib.parse import parse_qs, urlencode
from uuid import uuid4

from figurecheck.web.projects import _saved_query
from figurecheck.web import private_workspaces


KEY = re.compile(r"main|[0-9a-f]{16}|linked-[0-9a-f]{16}")
PREFERENCES = ("workspace_mode", "language", "theme", "ui_scale", "export_format", "export_dpi", "jpeg_quality")
MAX_FIGURES = 120
_lock = RLock()


def id_for(query):
    uid = (query.get("analysis_id") or [""])[-1]
    key = (query.get("figure_id") or [""])[-1] or ("linked-" + uid if uid else "main")
    if not isinstance(key, str) or not KEY.fullmatch(key):
        raise ValueError("Unknown figure. Open a saved figure from this project.")
    return key


def _name(text):
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 100:
        raise ValueError("Give the figure a name of up to 100 characters.")
    return text.strip()


def clean_view(query):
    if not isinstance(query, dict) or len(query) > 5000 or any(
        not isinstance(v, list) or not all(isinstance(s, str) for s in v) for v in query.values()
    ):
        raise ValueError("Invalid figure settings.")
    if sum(map(len, query.values())) > 50000:
        raise ValueError("This figure has too many controls.")
    return _saved_query({k: v for k, v in query.items() if v and k != "figure_id"})


def _default_name(session, query):
    uid = (query.get("analysis_id") or [""])[-1]
    return session.get("analyses", {}).get(uid, {}).get("name") or "Figure 1"


def snapshot(session, query):
    """Capture the caller's controls, never a discarded background render."""
    key = id_for(query)
    figures = dict(session.get("figures", {}))
    item = figures.get(key)
    # Returning to the active figure via browser Back also restores it from the archive.
    if not item and len(figures) >= MAX_FIGURES:
        raise ValueError("This project is full. Save a portable copy and start a separate project.")
    figures[key] = {"name": item["name"] if item else _default_name(session, query),
                    "query": clean_view(query), "archived": False}
    return figures


def restore(session, payload, query):
    raw = payload.get("figures")
    if raw is None and payload.get("schema_version") == 1:
        session["figures"] = snapshot(session, query)
        return
    if not isinstance(raw, dict) or not 1 <= len(raw) <= MAX_FIGURES:
        raise ValueError("The project has an invalid figure list.")
    items = {}
    for key, item in raw.items():
        if (not isinstance(key, str) or not KEY.fullmatch(key)
                or not isinstance(item, dict) or not isinstance(item.get("archived"), bool)):
            raise ValueError("Invalid saved figure.")
        view = clean_view(item.get("query"))
        uid = view.get("analysis_id", [""])[-1]
        if uid and uid not in session.get("analyses", {}):
            raise ValueError("A saved figure refers to a missing analysis.")
        items[key] = {"name": _name(item.get("name")), "query": view, "archived": item["archived"]}
    active = items.get(id_for(query))
    if not active or active["archived"] or clean_view(query) != active["query"]:
        raise ValueError("The active figure does not match this project.")
    session["figures"] = items


def compact(session, encoded):
    """Keep long query strings out of GET request lines; state is private to this session."""
    if private_workspaces.protected() and session is not None:
        values = parse_qs(encoded, keep_blank_values=True, max_num_fields=5000)
        # Desktop requests first build a project on an isolated staging store.
        if private_workspaces.workspaces.get(values.get("sid", [""])[-1]) is not None:
            return private_workspaces.workspaces.remember(encoded)
    if len(encoded) < 3100 or session is None:
        return encoded
    query = parse_qs(encoded, keep_blank_values=True)
    sid = (query.get("sid") or [""])[-1]
    key = sha256(encoded.encode()).hexdigest()[:24]
    with _lock:
        views = session.setdefault("_plot_states", {})
        views.pop(key, None)
        views[key] = encoded
        while len(views) > 96 or (len(views) > 1 and sum(map(len, views.values())) > 2_000_000):
            del views[next(iter(views))]
    return urlencode({"sid": sid, "plot_state": key})


def expand(sessions, query):
    if "view" in query:
        return private_workspaces.workspaces.resolve(query)
    if "plot_state" not in query:
        return query
    session = sessions.get((query.get("sid") or [""])[-1])
    if not session:
        return query
    encoded = session.get("_plot_states", {}).get(query["plot_state"][-1])
    if not encoded:
        raise ValueError("This temporary preview expired. Reopen a figure from Saved work.")
    restored = parse_qs(encoded, keep_blank_values=True)
    for key in ("workspace", "active_tab", "preview", "export_format", "title", "x_label", "y_label"):
        if key in query:
            restored[key] = query[key]
    return restored


def location(session, query):
    return "/app?" + compact(session, urlencode(query, doseq=True))


def _target_query(figures, key, query):
    target = figures.get(key)
    if not target or target["archived"]:
        raise ValueError("Select a current figure from this project.")
    view = {**target["query"], "figure_id": [key], "sid": query["sid"], "workspace": ["figure"]}
    for name in PREFERENCES:
        if name in query:
            view[name] = query[name]
    return view


def remember_table(session, query, next_query):
    """Linked tables have a default figure, plus any alternate views made by the user."""
    with _lock:
        figures = snapshot(session, query)
        key = id_for(next_query)
        if key in figures and not figures[key]["archived"]:
            next_query.update(_target_query(figures, key, query))
        elif key in figures:
            next_query["figure_id"] = [uuid4().hex[:16]]
        session["figures"] = snapshot({**session, "figures": figures}, next_query)


def _edited_view(session, query, edits):
    """Create an independent figure on the same measurements; never take navigation from AI."""
    from figurecheck.web import help_graph, workflow
    from figurecheck.core.charts import chart_samples
    from figurecheck.core.data import numeric_columns
    from figurecheck.core.models import SUMMARY_CHARTS
    from figurecheck.web.app import _spec_from_query, _fit_summary, _plot_rows, _series_choices

    if not isinstance(edits, dict) or len(edits) > 64:
        raise ValueError("Choose plot settings for the new figure.")
    frame = workflow.view(session, query)["df"]
    fields = [{"field": k, "value": v} for k, v in edits.items() if k in help_graph.FIELDS]
    kind = query.get("graph_type", ["Scatter"])[0]
    patch = help_graph.validated_edits(fields, frame, current_kind=kind) if fields else {}
    extras = {k: v for k, v in edits.items() if k not in patch}
    if any(k not in ("y_cols", "visible_series", "guides") and not k.startswith("yerr_for:") for k in extras):
        raise ValueError("Choose supported graph settings for the new figure.")
    source = clean_view(query)
    if "group_col" in patch and source.get("group_col") != [patch["group_col"]]:
        for key in ("group_names", "group_values", "group_label", "facet_by_group"):
            source.pop(key, None)
    if any(field in patch and source.get(field) != [patch[field]] for field in ("x_col", "y_col", "group_col")):
        for k in ("x_cols", "y_cols", "analysis_series", "analysis_y_col", "analysis_group", "series_fits",
                  "visible_series", "hidden_series", "series_visibility_present", "x_range_min", "x_range_max",
                  "y_range_min", "y_range_max", "excluded_fit_rows", "fit_model", "fit_label", "force_fit_point",
                  "force_fit_slope", "regression_method", "yerr_col", "yerr_upper", "xerr_col", "xerr_upper",
                  "x_label", "y_label", "title", "fit_color", "comparison_models", "plot_rows", "marked_rows",
                  "fit_source_group", "guides", "plot_code", "x_transform", "y_transform", "x_calc_op", "y_calc_op",
                  "show_gradient_bounds", "confidence_band", "prediction_band", "x_calc_col", "y_calc_col"):
            source.pop(k, None)
        source.update(series_fits=["[]"])
        x, y = (patch.get(k) or source.get(k, [""])[0] for k in ("x_col", "y_col"))
        source.update(x_label=[x], y_label=[y], title=[f"{y} vs {x}"])
    for key, value in patch.items():
        if key in help_graph._BOOL:
            source[key] = ["1" if value == "true" else "0"]
        else:
            source[key] = [value]
    if "guides" in extras:
        if not isinstance(extras["guides"], str):
            raise ValueError("Check the requested reference lines.")
        source["guides"] = [help_graph.guide_value(help_graph.read_guides(extras["guides"]))]
    for key in ("y_cols", "visible_series"):
        if key not in extras:
            continue
        values = extras[key]
        if (not isinstance(values, list) or not all(isinstance(n, str) and n for n in values)
                or len(values) != len(set(values)) or not 1 <= len(values) <= 512):
            raise ValueError("Choose distinct series for the new graph.")
        source[key] = values
        if key == "visible_series":
            source["series_visibility_present"] = ["1"]
        else:
            for field in ("y_range_min", "y_range_max"):
                source.pop(field, None)
    numeric = set(numeric_columns(frame))
    for key, value in extras.items():
        if key.startswith("yerr_for:"):
            col = key[len("yerr_for:"):]
            if (col not in source.get("y_cols", []) or not isinstance(value, str)
                    or (value and (value not in numeric or value == col))):
                raise ValueError("Choose the error column for a plotted Y series.")
            source[key] = [value]
    spec = _spec_from_query(frame, source)
    visible = _plot_rows(frame, source)
    choices = _series_choices(visible, spec)
    if spec.graph_type in SUMMARY_CHARTS and not chart_samples(visible, spec)[0]:
        raise ValueError("Choose a column that contains numbers.")
    if (not choices or ("y_cols" in extras and list(spec.y_cols) != extras["y_cols"])
            or ("visible_series" in extras and set(extras["visible_series"]) != {c.label for c in choices})
            or (spec.graph_type not in SUMMARY_CHARTS and spec.fit_model != "None" and not _fit_summary(visible, spec)[1])):
        raise ValueError("Check the data and requested fit before creating a second figure.")
    return source


def request(session, query, payload):
    from figurecheck.web import workflow
    action = payload.get("action")
    with _lock:
        figures = snapshot(session, query)
        active = id_for(query)
        key = payload.get("target", active)
        if not isinstance(key, str) or key not in figures:
            raise ValueError("Choose a figure from this project.")
        item = figures[key]
        changed = ""
        result = {}
        if action == "undo-add-figure":
            saved = session.get("_figure_undo")
            if (not saved or payload.get("receipt") != saved["receipt"] or active not in saved["created"]
                    or not all(k in figures for k in [saved["original"], *saved["created"]])):
                raise ValueError("Open one of the new figures before undoing this change.")
            key = saved["original"]
            if figures[key]["archived"] and not saved["archived"]:
                raise ValueError("Restore the original figure before undoing this change.")
            for created in saved["created"]:
                figures[created] = {**figures[created], "archived": True}
            figures[key] = {**figures[key], "archived": False}
            action = "open-figure"
            changed = "Restored original figure"
        if action in ("preview-figures", "add-figures"):
            from figurecheck.web import figure_sets
            plan = payload.get("plan")
            views, stamp, combined = figure_sets.prepare(session, query, plan)
            if len(figures) + len(views) > MAX_FIGURES:
                raise ValueError("These figures would exceed the project limit of 120, including archived figures.")
            if action == "preview-figures":
                return json.dumps({"figures": figure_sets.descriptors(session, query["sid"][0], views),
                                   "combined": combined, "stamp": stamp}).encode()
            if payload.get("stamp") != stamp:
                raise ValueError("The data or settings changed. Preview the figures again before applying.")
            archive = combined and payload.get("archive") is True
            if archive:
                figures[active] = {**figures[active], "archived": True}
            created = {uuid4().hex[:16]: view for view in views}
            figures.update(created)
            key = next(iter(created))
            result.update(receipt=uuid4().hex, created=list(created))
            changed = f"Created {len(views)} figures"
        elif action in ("duplicate-figure", "new-figure", "add-figure"):
            if len(figures) >= MAX_FIGURES:
                raise ValueError("Up to 120 figures are supported per project, including archived figures.")
            key = uuid4().hex[:16]
            source = dict(item["query"])
            if action == "new-figure":
                source = {"analysis_id": source.get("analysis_id", [""]), "active_tab": ["data"]}
            if action == "add-figure":
                source = _edited_view(session, query, payload.get("edits"))
                result["receipt"] = uuid4().hex
            figures[key] = {"name": _name(payload.get("name")), "query": source, "archived": False}
            changed = "Duplicated figure" if action == "duplicate-figure" else "Created figure"
        elif action == "rename-figure":
            figures[key] = {**item, "name": _name(payload.get("name"))}
            changed = "Renamed " + item["name"]
        elif action in ("archive-figure", "restore-figure"):
            archive = action == "archive-figure"
            if archive and key == active:
                raise ValueError("Open another figure before archiving this one.")
            figures[key] = {**item, "archived": archive}
            changed = "Archived figure" if archive else "Restored figure"
        elif action not in ("open-figure", "compare-figure", "figures"):
            raise ValueError("Unknown figure action.")
        if action in ("open-figure", "new-figure", "duplicate-figure", "compare-figure", "add-figure", "add-figures"):
            target = _target_query(figures, key, query)
            workflow.view(session, target)
            if action == "compare-figure":
                if "preview" in query:
                    target["preview"] = query["preview"]
                result["preview"] = "/plot?" + compact(session, urlencode(target, doseq=True))
                result["current"] = "/plot?" + compact(session, urlencode(query, doseq=True))
            else:
                result["location"] = location(session, target)
        if action in ("add-figure", "add-figures"):
            session["_figure_undo"] = {"receipt": result["receipt"], "created": result.get("created", [key]),
                                       "original": active, "archived": figures[active]["archived"]}
        elif payload.get("action") == "undo-add-figure":
            session.pop("_figure_undo", None)
        if changed:
            workflow.record(session, changed, figures[key]["name"], "figure")
        session["figures"] = figures
        result["active"] = active
        result["figures"] = [
            {"id": k, "name": v["name"], "archived": v["archived"],
             "source": session.get("analyses", {}).get(v["query"].get("analysis_id", [""])[0], {}).get("name",
                                                                                                      "Original measurements"),
             "x": (v["query"].get("x_col") or [""])[0], "y": (v["query"].get("y_col") or [""])[0],
             "fit": (v["query"].get("fit_model") or ["None"])[0]}
            for k, v in figures.items()
        ]
        return json.dumps(result).encode()


def toolbar(session, query):
    key = id_for(query)
    current = (session or {}).get("figures", {}).get(key)
    name = current["name"] if current else _default_name(session or {}, query)
    return f"""<button class="workspace-add-pane figure-book" type="button" data-figures
      title="Manage graphs in this project" aria-haspopup="dialog" data-icon="chart"><strong data-figure-name>{escape(name)}</strong></button>"""


DIALOG = """<dialog class="studio-dialog" id="project-figures" aria-labelledby="figures-title">
    <header><h2 id="figures-title">Project figures</h2>
        <button type="button" aria-label="Close" data-phone-icon="close" data-dismiss></button></header>
    <div class="book-actions">
        <button type="button" class="button primary" data-figure-create="new-figure">New figure</button>
        <button type="button" class="button" data-figure-create="duplicate-figure">Duplicate current</button>
        <p class="note">New starts with automatic axes. Duplicate keeps this setup. Both share the table, but each has its own axes, labels and fits.</p>
    </div>
    <form id="figure-name-form" hidden>
        <label for="figure-name-input">Figure name</label>
        <input type="text" maxlength="100" id="figure-name-input" required>
        <div class="book-actions"><button class="button primary" type="submit">Save</button>
        <button class="button" type="button" data-cancel-name>Cancel</button></div>
    </form>
    <output role="status" aria-live="polite"></output>
    <ol data-current-figures></ol>
    <section data-figure-pair hidden>
        <button class="button" type="button" data-end-compare>Back to figures</button>
        <div></div>
    </section>
    <details data-figure-archive hidden><summary>Archived figures</summary><ol></ol></details>
</dialog>"""
