from __future__ import annotations

import pandas as pd
import pytest

from figurecheck.web.projects import restore_web_project, serialize_web_project


def test_web_project_round_trips_table_formulas_query_and_reference():
    session = {
        "df": pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]}, index=[10, 11]),
        "project_id": "8ec3f88d-1706-4a26-bab9-61864ab631a2",
        "filename": "measurements.csv",
        "table_formulas": {("11", "Y"): "=A1+A2"},
        "reference": b"png-bytes",
        "removed_outliers": pd.DataFrame({"X": [9.0], "Y": [99.0]}, index=[15]),
    }
    query = {
        "sid": ["temporary"],
        "x_col": ["X"],
        "y_col": ["Y"],
        "theme": ["Dark"],
        "table_cell": ["not saved"],
    }

    payload = serialize_web_project(session, query)
    df, filename, formulas, reference, restored_query, removed = restore_web_project(payload)

    pd.testing.assert_frame_equal(df, session["df"])
    assert filename == "measurements.csv"
    assert formulas == {("11", "Y"): "=A1+A2"}
    assert reference == b"png-bytes"
    assert restored_query == {"x_col": ["X"], "y_col": ["Y"], "theme": ["Dark"]}
    pd.testing.assert_frame_equal(removed, session["removed_outliers"])
    assert payload["project_id"] == session["project_id"]
    assert payload["integrity"]["algorithm"] == "sha256"
    assert len(payload["integrity"]["digest"]) == 64


def test_web_project_integrity_rejects_tampering_without_changing_the_source():
    session = {
        "df": pd.DataFrame({"X": [1.0], "Y": [2.0]}),
        "project_id": "6e890f44-03c6-4602-8937-cda12d99791d",
        "filename": "safe.csv",
    }
    payload = serialize_web_project(session, {"x_col": ["X"], "y_col": ["Y"]})
    original_table = payload["table_json"]
    payload["table_json"] = payload["table_json"].replace("2.0", "200.0")

    with pytest.raises(ValueError, match="integrity check"):
        restore_web_project(payload)

    assert original_table != payload["table_json"]


def test_web_project_restore_accepts_legacy_v1_without_integrity():
    legacy = {
        "schema_version": 1,
        "filename": "legacy.csv",
        "table_json": pd.DataFrame({"X": [1.0], "Y": [2.0]}).to_json(orient="table"),
        "query": {"x_col": ["X"], "y_col": ["Y"]},
    }

    df, filename, formulas, reference, query, removed = restore_web_project(legacy)

    assert filename == "legacy.csv"
    assert df.to_dict(orient="list") == {"X": [1.0], "Y": [2.0]}
    assert formulas == {}
    assert reference is None
    assert query == {"x_col": ["X"], "y_col": ["Y"]}
    assert removed.empty


@pytest.mark.parametrize(
    "payload, message",
    [
        ({}, "unsupported format"),
        ({"schema_version": 1}, "does not contain a data table"),
        ({"schema_version": 1, "table_json": "not json"}, "could not be read"),
        ({"schema_version": 999, "table_json": "not json"}, "unsupported format"),
    ],
)
def test_web_project_restore_rejects_invalid_payload(payload, message):
    with pytest.raises(ValueError, match=message):
        restore_web_project(payload)


def test_project_precision_ids_and_typed_measurements_survive_browser_json():
    import json
    import numpy as np

    frame = pd.DataFrame({
        "index": [1.2345678901234567, 8.71e-22, np.nextafter(0., 1.), np.nan],
        "large id": [2**60+1, 2**60+3, 2**60+5, 2**60+7],
        "name": ["00001", "", "alpha", "λ"],
        "dates": pd.to_datetime(["2019-01-01", "2024-04-02", None, "2026-12-12"]),
        "integer": pd.Series([1, pd.NA, 3, 4], dtype="Int64"),
        "second": [1.5, 1e45, -1e-50, 0.],
        "notes": pd.Series(["0", 17, "not a formula", False], dtype=object),
    }, index=range(4))
    saved = serialize_web_project({"df": frame}, {"figure_id":["main"]})
    result = restore_web_project(json.loads(json.dumps(saved)))[0]
    pd.testing.assert_frame_equal(result, frame, check_exact=True)
    assert saved["schema_version"] == 2
    with pytest.raises(ValueError, match="integrity"):
        restore_web_project({k:v for k,v in saved.items() if k != "integrity"})


def test_legacy_project_migrates_in_memory_and_import_gets_fresh_identity():
    from figurecheck.web.app import _restore_web_session, SESSIONS
    from figurecheck.web.projects import _project_digest

    legacy = {
        "schema_version": 1, "filename": "old.csv",
        "project_id": "0641e9ef-c467-4355-83f6-34b7aa3fc3bd",
        "table_json": pd.DataFrame({"x":[0, 1, 2], "y":[0, 1, 4]}).to_json(orient="table"),
        "query": {"title":["Saved"], "x_col":["x"], "y_col":["y"]},
    }
    original = _project_digest(legacy)
    for copy in (True, False):
        sid, location = _restore_web_session(legacy, independent=copy)
        restored = SESSIONS.pop(sid)
        assert restored["figures"]["main"]["query"]["title"] == ["Saved"]
        assert "title=Saved" in location
        assert (restored["project_id"] != legacy["project_id"]) == copy
    assert _project_digest(legacy) == original


def test_broken_links_and_foreign_settings_fail_without_creating_session():
    from figurecheck.web.app import _restore_web_session, SESSIONS
    from figurecheck.web.projects import _project_digest

    package = serialize_web_project({"df": pd.DataFrame({"X": [1,2,3], "Y": [3,4,5]})}, {})
    original = set(SESSIONS)
    for broken in ({"analysis_id":["a"*16]}, {"x_col":"X"}, {"fit_model":["Polynomial"]}):
        package["figures"]["main"]["query"] = broken
        package["integrity"]["digest"] = _project_digest(package)
        with pytest.raises(ValueError):
            _restore_web_session(package, independent=True)
        assert set(SESSIONS) == original


def test_multi_figure_lifecycle_shared_frame_and_independent_settings():
    import json
    from urllib.parse import parse_qs, urlsplit
    from figurecheck.web import figures, workflow
    from figurecheck.web.app import _restore_web_session, SESSIONS, _create_web_session

    frame = pd.DataFrame(dict(x=[1,2,3,4,5,6], a=[2,4,6,8,10,12], b=[1,4,9,16,25,36]))
    sid, _ = _create_web_session(frame, "figures.csv", {})
    first = {"sid":[sid], "figure_id":["main"], "settings_present":["1"], "fit_model":["Linear"],
             "x_col":["x"], "y_col":["a"], "excluded_fit_rows":["2"], "x_range_min":["1"]}
    project = SESSIONS[sid]

    def invoke(view, op, **fields):
        return json.loads(figures.request(project, view, {"action":op, **fields}))

    invoke(first, "rename-figure", name="Kinetics")
    duplicate = invoke(first, "duplicate-figure", name="Different axes")
    second = parse_qs(urlsplit(duplicate["location"]).query)
    key = second["figure_id"][0]
    assert key != "main" and second["excluded_fit_rows"] == ["2"]
    del second["excluded_fit_rows"]
    second.update(fit_model=["Polynomial"], y_col=["b"], x_range_min=["2"], preview=["portrait"])
    comparison = invoke(second, "compare-figure", target="main")
    assert "preview=portrait" in comparison["preview"] and "fit_model=Linear" in comparison["preview"]
    assert "fit_model=Polynomial" in comparison["current"]
    assert first["y_col"] == ["a"]
    with pytest.raises(ValueError, match="another"):
        invoke(second, "archive-figure", target=key)
    invoke(second, "archive-figure", target="main")
    saved = serialize_web_project(project, second)
    assert "sid" not in saved["figures"]["main"]["query"] and "preview" not in saved["query"]
    restored, url = _restore_web_session(json.loads(json.dumps(saved)))
    project = SESSIONS[restored]
    second = parse_qs(urlsplit(url).query)
    assert project["figures"]["main"]["archived"]
    assert project["figures"][key]["name"] == "Different axes"
    invoke(second, "restore-figure", target="main")
    back = parse_qs(urlsplit(invoke(second, "open-figure",target="main")["location"]).query)
    assert back["x_range_min"] == ["1"] and back["y_col"] == ["a"] and back["excluded_fit_rows"] == ["2"]
    assert project["figures"][key]["query"]["y_col"] == ["b"]
    assert workflow.view(project, back)["df"] is workflow.view(project, second)["df"]
    new = parse_qs(urlsplit(invoke(second, "new-figure", name="Third")["location"]).query)
    assert "fit_model" not in new and "excluded_fit_rows" not in new
    workflow.update_columns(project, {"a":"A","b":"B"}, ["x","A","B"])
    assert project["figures"]["main"]["query"]["y_col"] == ["A"]
    assert project["figures"][key]["query"]["y_col"] == ["B"]
    for session in sid, restored:
        SESSIONS.pop(session)


def test_snapshot_cache_rejects_same_shape_changed_values_and_headers():
    import numpy as np

    df = pd.DataFrame({"a": np.arange(3200), "b": np.arange(3200,dtype=float)})
    source = {"df":df}
    first = serialize_web_project(source, {})
    assert serialize_web_project(source, {})["table_json"] == first["table_json"]
    df.at[313, "b"] = 8.3e-70
    second = serialize_web_project(source, {})
    assert first["table_json"] != second["table_json"]
    assert restore_web_project(second)[0].at[313,"b"] == 8.3e-70
    df.rename(columns={"b":"New"}, inplace=True)
    assert serialize_web_project(source, {})["table_json"] != second["table_json"]


def test_reviewed_figure_with_multiple_series_error_bars_and_layer_preserves_original():
    import json
    from urllib.parse import parse_qs, urlsplit
    from figurecheck.web import figures
    from figurecheck.web.app import _spec_from_query

    frame = pd.DataFrame({"x":range(8), "first":range(8), "second":list(range(8))[::-1],"err":[.5]*8})
    project = {"df":frame}
    query = {"sid":["example"],"x_col":["x"],"y_col":["first"],"fit_model":["Linear"],
             "series_fits":["[]"],"settings_present":["1"]}
    layers = json.dumps([["y","3","","Reference","#442299"]])
    patch = {"y_cols":["second"],"visible_series":["first","second"],"graph_type":"Error bar",
             "yerr_for:second":"err","guides":layers}
    def create(edits):
        return json.loads(figures.request(project,query,{"action":"add-figure","name":"Second","edits":edits}))
    for bad in ({"visible_series":["unavailable"]},{"y_cols":["x"]},{"yerr_for:second":"second"},
                {"sid":"other"},{"guides":"bad"}):
        with pytest.raises(ValueError):
            create({**patch,**bad})
    result = create(patch)
    assert len(result["figures"])==2
    assert not project["figures"]["main"]["query"].get("y_cols")
    assert project["figures"]["main"]["query"]["fit_model"] == ["Linear"]
    next_query = parse_qs(urlsplit(result["location"]).query,keep_blank_values=True)
    spec = _spec_from_query(frame, next_query)
    assert spec.y_cols==("second",) and spec.error_for("second")=="err"
    assert len(spec.guides)==1 and spec.guides[0][3]=="Reference"
    figures.request(project,next_query,{"action":"undo-add-figure","receipt":result["receipt"]})
    assert project["figures"][next_query["figure_id"][0]]["archived"]
    assert not project["figures"]["main"]["archived"] and project["df"] is frame
