import json
from urllib.parse import parse_qs, urlencode, urlsplit

import numpy as np
import pandas as pd
import pytest

from figurecheck.core.processing import run, OPERATIONS
from figurecheck.web import workflow
from figurecheck.web.app import (_create_web_session, _render_app_page, _restore_web_session,
                                 _spec_from_query, SESSIONS, _save_sheet)
from figurecheck.web.projects import serialize_web_project


def recipe(op, **options):
    return {"op": op, "x": "time", "y": "signal", **options}


def source():
    x = np.linspace(0, 8, 40)
    return pd.DataFrame(dict(time=x, signal=x*x, trial=x*x+2))


def test_processing_does_not_mutate_and_matches_known_results():
    df = source()
    x = df.time.to_numpy()
    def table(op, **opts):
        return run(df, recipe(op, **opts))[0]
    assert len(OPERATIONS) == 9
    assert np.allclose(table("derivative").iloc[:, 1], 2*x)
    assert table("integral").iloc[-1, 1] == pytest.approx(8**3/3, rel=.001)
    assert np.allclose(table("baseline", method="constant", offset="3").iloc[:, 1], x*x-3)
    assert table("normalize", method="zscore").iloc[:, 1].std() == pytest.approx(1.)
    assert len(table("interpolate", count="20", method="pchip")) == 20
    repeated = table("repeats", trials=["trial"])
    assert np.allclose(repeated.iloc[:, 1], x*x+1)
    assert np.allclose(repeated["SD"], np.sqrt(2))
    assert np.allclose(repeated["SEM"], 1.)
    assert table("phase", period="2").Phase.between(0., 1., inclusive="left").all()
    boot = table("bootstrap")
    assert len(boot) == 1000 and boot.equals(table("bootstrap"))
    assert np.mean(boot.Slope) == pytest.approx(8., rel=.015)
    assert df.equals(source())


def test_periodogram_is_in_cycles_even_for_uneven_sampling_and_nonzero_offset():
    x = np.sort(np.random.default_rng(41).uniform(0, 60, 130))
    y = np.sin(2*np.pi*x/3.7) + 24
    frame = pd.DataFrame(dict(time=x, signal=y))
    periodogram, note = run(frame, recipe("periodogram", min_period="2", max_period="10"))
    assert periodogram.loc[periodogram["Normalized power"].idxmax(), "Period"] == pytest.approx(3.7, abs=.005)
    assert "not a significance test" in note


def test_duplicate_x_and_extrapolation():
    df = source()
    repeated = pd.concat([df, df])
    assert len(run(repeated, recipe("repeats"))[0]) == len(df)
    for op in ("integral", "interpolate", "derivative"):
        with pytest.raises(ValueError, match="Repeated X"):
            run(repeated, recipe(op))
    with pytest.raises(ValueError, match="inside"):
        run(df, recipe("interpolate", target="trial"))
    with pytest.raises(ValueError):
        run(df, recipe("phase", period="NaN"))


def call(query, action, **kw):
    return json.loads(workflow.request(json.dumps({"query": urlencode(query, doseq=True), "action": action,
                                                  **kw}).encode(), SESSIONS))


def test_analysis_round_trip_on_filtered_series_and_stale_guard(monkeypatch):
    import matplotlib.pyplot as plt
    monkeypatch.setattr(plt, "show", lambda: None)
    df = source()
    sid, _ = _create_web_session(df, "trials.csv", {"workspace_mode": "Pro"})
    query = dict(sid=[sid], x_col=["time"], y_col=["signal"], excluded_fit_rows=["0"],
                 x_range_min=[".2"], x_range_max=["7"], settings_present=["1"])
    args = dict(recipe=recipe("repeats", trials=["trial"]), scope="selected")
    session = SESSIONS[sid]
    preview = call(query, "preview", **args)
    assert preview["n"] == 34
    assert session["df"].equals(df)
    session["df"] = df.assign(signal=df.signal+2)
    with pytest.raises(ValueError, match="preview|Preview"):
        call(query, "apply", stamp=preview["stamp"], **args)
    session["df"] = df
    result = call(query, "apply", stamp=preview["stamp"], **args)
    linked = parse_qs(urlsplit(result["location"]).query)
    table = workflow.view(session, linked)["df"]
    assert len(table) == 34 and table["SEM"].iloc[0] == pytest.approx(1)
    assert "linked-view" in _render_app_page(sid, df, linked, "trials.csv", session).decode()
    with pytest.raises(ValueError, match="linked"):
        _save_sheet(linked)
    next_recipe = dict(op="derivative", x="time", y=table.columns[1])
    preview = call(linked, "preview", recipe=next_recipe)
    result = call(linked, "apply", recipe=next_recipe, stamp=preview["stamp"])
    last = parse_qs(urlsplit(result["location"]).query)
    saved = serialize_web_project(session, last)
    fresh, url = _restore_web_session(saved)
    reopened = parse_qs(urlsplit(url).query)
    copy = SESSIONS.pop(fresh)
    context = workflow.view(copy, reopened)
    assert np.allclose(context["df"].iloc[:, 1], 2*table.time)
    assert len(copy["analyses"]) == 2 and len(copy["analysis_history"]) >= 2
    spec = _spec_from_query(context["df"], reopened)
    program = workflow.code(context, spec)
    namespace = {}
    exec(compile(program, "export.py", "exec"), namespace)
    assert np.allclose(namespace["df"], context["df"])
    plt.close("all")
    session["df"] = df.assign(signal=2*df.signal)
    assert np.allclose(workflow.view(session, last)["df"].iloc[:, 1], 3*table.time)
    rename = {"time": "Time (s)", "signal": "y", "trial": "second"}
    session["df"] = session["df"].rename(columns=rename)
    workflow.update_columns(session, rename, session["df"].columns)
    assert np.allclose(workflow.view(session, last)["df"].iloc[:, 1], 3*table.time)
    back = call(last, "switch", target="")
    assert parse_qs(urlsplit(back["location"]).query)["x_range_max"] == ["7"]
    SESSIONS.pop(sid)


def test_linked_source_renames_remain_usable_with_removed_rows():
    df = source()
    session = {"df": df.iloc[1:], "removed_outliers": df.head(1)}
    key = "f3"*8
    session["analyses"] = {key: {"parent":"", "name": "Rate", "recipe": recipe("derivative")}}
    query = dict(analysis_id=[key])
    workflow.view(session, query)
    rename = {"time":"elapsed", "signal":"position"}
    session["df"] = session["df"].rename(columns=rename)
    workflow.update_columns(session, rename, session["df"].columns)
    result = workflow.view(session, query)["df"]
    assert np.allclose(result.iloc[:, 1], 2*session["df"].elapsed)
    assert session["removed_outliers"].columns.tolist() == ["elapsed", "position", "trial"]


def test_editing_the_sheet_preserves_formulas_of_removed_points():
    from figurecheck.web.app import _updated_table_from_query
    raw = pd.DataFrame({"X": [1, 2], "Y": [2, 4]})
    edited, _, formulas = _updated_table_from_query(
        raw.iloc[:1], {"table_column": ["Time", "Result"], "table_row_position": ["0"],
                       "table_cell": ["3", "=A1*2"]}, {("1", "Y"): "=A2*2"}, removed=raw.iloc[1:])
    assert formulas == {("1", "Result"): "=A2*2", ("0", "Result"): "=A1*2"}
    assert edited.iloc[0, 1] == 6
