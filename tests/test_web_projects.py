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
