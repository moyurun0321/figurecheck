"""Linked analyses, visible history and a preview/commit boundary shared by both web servers."""
from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256
from html import escape
import json
import re
from urllib.parse import parse_qs
from uuid import uuid4

import pandas as pd

from figurecheck import __version__
from figurecheck.core.data import COMBINED_ROW_LABEL_COL, included_fit_rows, numeric_columns
from figurecheck.core.processing import OPERATIONS, run
from figurecheck.web.projects import _saved_query
from figurecheck.web import figures


_RECIPE_FIELDS = {"op", "x", "y", "method", "offset", "from", "to", "target", "count", "period",
                  "epoch", "seed", "min_period", "max_period", "trials", "rows", "outputs"}
_ID = re.compile("[a-f0-9]{16}")


def stamp(frame):
    data = pd.util.hash_pandas_object(frame, index=True).values.tobytes()
    return sha256(repr(frame.columns.tolist()).encode() + data).hexdigest()


def record(session, name, detail, kind="analysis"):
    if not session:
        return
    items = session.setdefault("analysis_history", [])
    entry = {"time": datetime.now(UTC).isoformat(timespec="seconds"), "version": __version__,
             "name": name[:120], "detail": detail[:2048], "kind": kind}
    last = next((item for item in reversed(items) if item.get("kind") == kind), None)
    if last and all(last.get(key) == entry[key] for key in ("name", "detail")):
        return
    items.append(entry)


def record_fit(session, spec, fit, rows, view):
    if not session:
        return
    series = spec.analysis_y_col or spec.y_col
    prefix = f"{series} vs {spec.x_col}" + (f" · {spec.analysis_group}" if spec.analysis_group else "")
    if view:
        prefix += " · " + session.get("analyses", {}).get(view, {}).get("name", "Linked table")
    if fit:
        if spec.x_range_min is not None and spec.x_range_max is not None:
            prefix += f" · X: {spec.x_range_min:.7g} to {spec.x_range_max:.7g}"
        if spec.y_range_min is not None and spec.y_range_max is not None:
            prefix += f" · Y: {spec.y_range_min:.7g} to {spec.y_range_max:.7g}"
        record(session, f"{fit.model} fit",
               f"{prefix} · n={len(fit.x_sorted)} · {spec.regression_method} · "
               + (f"R²={fit.r_squared:.9g} · " if fit.r_squared is not None else "")
               + (fit.copy_text or fit.equation) + (f" · {spec.custom_regression}" if fit.model == "Custom regression" else "")
               + (f" · excluded row IDs: {', '.join(spec.excluded_fit_rows)}" if spec.excluded_fit_rows else ""), "fit")
    if rows:
        detail = prefix + " · " + " · ".join(f"{row['label']}: {row['rmse']:.7g}" for row in rows if "rmse" in row)
        record(session, "Five-fold validation RMSE", detail, "comparison")


def key(query):
    return query.get("analysis_id", [""])[0]


def clean_recipe(item):
    if not isinstance(item, dict) or not all(isinstance(item.get(k), str) for k in ("op", "x", "y")):
        raise ValueError("Choose an operation and both source columns.")
    if item["op"] not in OPERATIONS:
        raise ValueError("Unknown operation.")
    out = {}
    for field, val in item.items():
        if field not in _RECIPE_FIELDS:
            continue
        if field in ("rows", "trials", "outputs"):
            if (not isinstance(val, list) or len(val) > (100000 if field == "rows" else 64)
                    or any(not isinstance(c, str) or len(c) > 255 for c in val)):
                raise ValueError("Invalid row or column selection.")
        elif not isinstance(val, str) or len(val) > 255:
            raise ValueError("Check the calculation settings.")
        out[field] = val
    return out


def restore(session, payload):
    history = payload.get("analysis_history", [])
    if not isinstance(history, list) or len(history) > 100000:
        raise ValueError("Invalid analysis history.")
    if any(not isinstance(r, dict) or not all(isinstance(r.get(k), str) for k in ("name", "detail", "time", "kind", "version"))
           for r in history):
        raise ValueError("Cannot read an analysis history item.")
    analyses = payload.get("analyses", {})
    if not isinstance(analyses, dict) or len(analyses) > 80:
        raise ValueError("Invalid linked tables.")
    session["analysis_history"] = list(history)
    session["analyses"] = {}
    for uid, item in analyses.items():
        if not _ID.fullmatch(uid) or not isinstance(item, dict):
            raise ValueError("Invalid linked analysis.")
        parent = item.get("parent", "")
        if not isinstance(parent, str) or (parent and parent not in analyses):
            raise ValueError("Cannot find a source analysis.")
        session["analyses"][uid] = {"recipe": clean_recipe(item.get("recipe")),
                                    "name": str(item.get("name", "Analysis"))[:100], "parent": parent,
                                    "time": str(item.get("time", ""))[:50], "note": str(item.get("note", ""))[:1600]}
    for uid in analyses:
        chain(session, uid)
    session["table_views"] = {}
    views = payload.get("table_views", {})
    if isinstance(views, dict):
        for uid, query in views.items():
            if (not uid or uid in analyses) and isinstance(query, dict):
                session["table_views"][uid] = _saved_query({k: v for k, v in query.items() if isinstance(v, list)})


def chain(session, uid):
    recipes = []
    while uid:
        item = session.get("analyses", {}).get(uid)
        if item is None or len(recipes) >= 10:
            raise ValueError("Invalid source link. Create at most ten consecutive transformations.")
        recipes.append(item["recipe"])
        uid = item["parent"]
    return list(reversed(recipes))


def view(session, query):
    uid = key(query)
    if not uid:
        return session
    recipes = chain(session, uid)
    frame = session["df"]
    # Only reuse results while the source frame and recipe list are unchanged.
    cache = session.get("_analysis_cache")
    if cache and cache[0] is frame and cache[1] == uid:
        result, note = cache[2:]
    else:
        result = frame
        for recipe in recipes:
            result, note = run(result, recipe)
        session["_analysis_cache"] = (frame, uid, result, note)
    return {**session, "df": result, "source_df": frame, "recipes": recipes, "analysis_note": note,
            "table_formulas": {}, "removed_outliers": pd.DataFrame(columns=result.columns)}


def editable(query):
    if key(query):
        raise ValueError("This is a linked result. Edit the original measurements or exclude points from the fit.")


def _default_view(frame, recipe):
    x, y = list(frame.columns[:2])
    op = recipe["op"]
    fields = {"x_col": x, "y_col": y, "x_label": x, "y_label": y, "settings_present": "1",
              "fit_model": "None", "workspace": "figure", "active_tab": "data", "show_legend": "1",
              "data_label": y, "show_data_legend": "1", "title": OPERATIONS[op],
              "graph_type": "Line" if op in {"periodogram", "integral", "interpolate"} else "Scatter"}
    if op == "repeats" and frame.iloc[:, 4].notna().any():
        fields.update(yerr_col=frame.columns[4], graph_type="Error bar")
    return {k: [v] for k, v in fields.items()}


def _linked_request(session, query, payload):
    source = view(session, query)["df"]
    recipe = clean_recipe(payload.get("recipe"))
    recipe.pop("rows", None)
    recipe.pop("outputs", None)
    if payload.get("scope") == "selected":
        from figurecheck.web.app import _clean_series, _plot_rows, _spec_from_query
        spec = _spec_from_query(source, query, session.get("filename"))
        clean = _clean_series(_plot_rows(source, query), spec, spec.analysis_y_col or spec.y_col, spec.analysis_group)
        selected = included_fit_rows(clean, spec.excluded_fit_rows)
        recipe["rows"] = selected[COMBINED_ROW_LABEL_COL].map(str).tolist()
        if not recipe["rows"] or len(recipe["rows"]) > 100000:
            raise ValueError("Select between 1 and 100,000 included rows.")
    result, note = run(source, recipe)
    signature = sha256((stamp(source)+json.dumps(recipe, sort_keys=True)).encode()).hexdigest()
    return recipe, result, note, signature


def request(body, sessions):
    if len(body) > 250000:
        raise ValueError("This analysis request is too large.")
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        raise ValueError("Could not read the analysis request.") from None
    if not isinstance(payload, dict) or not isinstance(payload.get("query"), str):
        raise ValueError("Open the project before processing data.")
    query = figures.expand(sessions, parse_qs(payload["query"], keep_blank_values=True, max_num_fields=5000))
    sid = query.get("sid", [""])[0]
    session = sessions.get(sid)
    if not session:
        raise ValueError("This session ended. Reopen a saved copy.")
    action = payload.get("action")
    current = key(query)
    if action == "sheet":
        from figurecheck.web import sheet_actions
        return sheet_actions.request(session, query, payload)
    if action in ("plan-rows", "preview-rows", "append-rows", "undo-rows"):
        from figurecheck.web import append_rows
        return append_rows.request(session, query, payload)
    if action in ("figures", "preview-figures", "add-figures") or (isinstance(action, str) and action.endswith("-figure")):
        return figures.request(session, query, payload)
    if action == "history":
        return json.dumps({"history": session.get("analysis_history", []),
                           "analyses": session.get("analyses", {})}).encode()
    if action == "preview" or action == "apply":
        original = session["df"]
        if len(chain(session, current)) >= 10:
            raise ValueError("This linked table is already ten steps from the original.")
        recipe, result, note, digest = _linked_request(session, query, payload)
        if action == "preview":
            return json.dumps({"stamp": digest, "note": note, "columns": list(result.columns), "n": len(result),
                               "rows": json.loads(result.head(8).to_json(orient="values", double_precision=12))}).encode()
        if session["df"] is not original or digest != payload.get("stamp"):
            raise ValueError("The data or settings changed. Preview again before applying.")
        if len(figures.snapshot(session, query)) >= figures.MAX_FIGURES:
            raise ValueError("This project is full. Save a portable copy before starting another.")
        if len(session.get("analyses", {})) >= 80:
            raise ValueError("This project already has 80 analyses. Start a new project from the exported table.")
        uid = uuid4().hex[:16]
        name = str(payload.get("name", "")).strip()[:100] or OPERATIONS[recipe["op"]]
        recipe["outputs"] = list(result.columns)
        session.setdefault("analyses", {})[uid] = {"name": name, "recipe": recipe, "parent": current, "note": note,
                                                 "time": datetime.now(UTC).isoformat(timespec="seconds")}
        details = [f"{k.replace('_', ' ')}: {', '.join(v) if isinstance(v, list) else v}"
                   for k, v in recipe.items() if k not in ("rows", "op", "outputs") and v]
        settings = " · ".join(details)
        record(session, name, f"{OPERATIONS[recipe['op']]} · {note}\n{settings} · source {digest[:12]}")
        next_query = _default_view(result, recipe)
        session["_analysis_cache"] = (original, uid, result, note)
    elif action == "switch":
        uid = payload.get("target")
        if not isinstance(uid, str):
            raise ValueError("Choose a table to open.")
        target = view(session, {"analysis_id": [uid]})
        saved = session.get("table_views", {}).get(uid)
        next_query = dict(saved) if saved else (_default_view(target["df"], session["analyses"][uid]["recipe"]) if uid else {})
        next_query.pop("figure_id", None)
    else:
        raise ValueError("Unknown analysis action.")
    session.setdefault("table_views", {})[current] = _saved_query(query)
    for k in ("workspace_mode", "language", "theme", "ui_scale", "export_format", "export_dpi", "jpeg_quality"):
        if k in query:
            next_query[k] = query[k]
    next_query.update(sid=[sid], analysis_id=[uid], workspace=["figure"])
    figures.remember_table(session, query, next_query)
    return json.dumps({"location": figures.location(session, next_query)}).encode()


def table_html(frame, note):
    headers = "".join(f"<th>{escape(str(name))}</th>" for name in frame)
    rows = "".join("<tr>"+"".join(f"<td>{v:.9g}</td>" if pd.notna(v) else "<td></td>" for v in row)+"</tr>"
                   for row in frame.head(1000).to_numpy())
    intro = "First 1,000 of " if len(frame) > 1000 else ""
    return f"""<div class="linked-view"><h3>Linked result</h3><p>{escape(note)}</p>
        <p>{intro}{len(frame):,} rows · <button type="button" class="inline-link" data-source-open>Original measurements</button>
        · <button type="button" class="inline-link" data-download-table>Download full CSV</button></p>
        <div class="table-window" tabindex="0"><table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table></div></div>"""

def tools(session, uid):
    active = session.get("analyses", {}).get(uid, {}).get("name", "Original measurements")
    source = '<button type="button" class="inline-link" data-source-open>Back to measurements</button>' if uid else ""
    return f"""<div class="analysis-bar" data-linked="{escape(uid)}">
        <button type="button" class="button" data-work-study="calculate">Process data</button>
        <button type="button" class="button" data-work-study="history">Analysis history</button>
        <div><strong>{escape(active)}</strong> {source}</div></div>"""


def dialogs(frame, spec, practice=""):
    from figurecheck.web.labs import PRACTICE, practice_recipe
    example = practice_recipe(practice) if practice in PRACTICE else None
    cols = numeric_columns(frame)

    def options(selected):
        return "".join(f'<option{" selected" if c == selected else ""}>{escape(c)}</option>' for c in cols)
    methods = "".join(f'<option value="{key}">{escape(label)}</option>' for key, label in OPERATIONS.items())
    return f"""<dialog id="scientific" class="studio-dialog" aria-labelledby="process-heading">
      <header><h2 id="process-heading">Process data</h2><button type="button" data-phone-icon="close" aria-label="Close" data-dismiss></button></header>
      <section data-processor>
        <form id="process-form" data-preset="{escape(json.dumps(example), quote=True)}">
          <p class="note">Preview the results before adding them. A linked table updates when you edit the original measurements.</p>
          <label>Calculation<select name="op">{methods}</select></label>
          <div class="lab-pair">
            <label>X column<select name="x">{options(spec.x_col)}</select></label>
            <label>Y column<select name="y">{options(spec.analysis_y_col or spec.y_col)}</select></label>
          </div>
          <label>Measurements<select name="scope"><option value="all">Entire active table</option>
            <option value="selected">Included rows of the selected series and range</option></select></label>
          <div data-operation-options></div>
          <p class="note" data-op-description></p>
          <a class="inline-link" href="/science" data-process-guide target="_blank" rel="noopener">Worked example</a>
          <button class="button primary" type="submit">Preview calculation</button>
        </form>
        <section data-processed hidden>
          <h3></h3><p></p>
          <div class="table-window" tabindex="0"><table></table></div>
          <label>Result name<input type="text" id="process-title" maxlength="100"></label>
          <button class="button primary" type="button" id="process-apply">Create linked table and plot</button>
        </section>
      </section>
      <section data-work-history hidden>
        <button type="button" class="inline-link" data-source-open>Original measurements</button>
        <div data-analysis-list></div>
        <h3>Activity</h3>
        <button type="button" class="inline-link" id="download-log">Download history (JSON)</button>
        <ol></ol>
      </section>
      <output role="status"></output>
    </dialog>"""


def update_columns(session, renames, columns):
    removed = session.get("removed_outliers")
    if isinstance(removed, pd.DataFrame):
        session["removed_outliers"] = removed.rename(columns=renames).reindex(columns=columns)
    if not renames:
        return
    from figurecheck.web.app import _clean_table_query
    for item in session.get("figures", {}).values():
        if not key(item["query"]):
            item["query"] = _clean_table_query(item["query"], renames)
    if "" in session.get("table_views", {}):
        session["table_views"][""] = _clean_table_query(session["table_views"][""], renames)
    for item in session.get("analyses", {}).values():
        if item["parent"]:
            continue
        recipe = item["recipe"]
        for k in ("x", "y", "target"):
            if k in recipe:
                recipe[k] = renames.get(recipe[k], recipe[k])
        if recipe.get("trials"):
            recipe["trials"] = [renames.get(c, c) for c in recipe["trials"]]
    session.pop("_analysis_cache", None)


def code(session, spec):
    from figurecheck.core.codegen import generate_matplotlib_script
    source = session.get("source_df", session["df"])
    return generate_matplotlib_script(None, spec, embedded_csv=source.to_csv(index=False),
                                      row_labels=source.index.map(str).tolist(),
                                      recipes=session.get("recipes"), analysis_rows=session["df"].index.tolist()).encode()
