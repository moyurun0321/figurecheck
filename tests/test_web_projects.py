from __future__ import annotations

import pandas as pd
import pytest

from figurecheck.web.projects import restore_web_project, serialize_web_project


def test_web_project_round_trips_table_formulas_query_and_reference():
    session = {
        "df": pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]}, index=[10, 11]),
        "filename": "measurements.csv",
        "table_formulas": {("11", "Y"): "=A1+A2"},
        "reference": b"png-bytes",
    }
    query = {
        "sid": ["temporary"],
        "x_col": ["X"],
        "y_col": ["Y"],
        "theme": ["Dark"],
        "table_cell": ["not saved"],
    }

    payload = serialize_web_project(session, query)
    df, filename, formulas, reference, restored_query = restore_web_project(payload)

    pd.testing.assert_frame_equal(df, session["df"])
    assert filename == "measurements.csv"
    assert formulas == {("11", "Y"): "=A1+A2"}
    assert reference == b"png-bytes"
    assert restored_query == {"x_col": ["X"], "y_col": ["Y"], "theme": ["Dark"]}


@pytest.mark.parametrize(
    "payload, message",
    [
        ({}, "unsupported format"),
        ({"schema_version": 1}, "does not contain a data table"),
        ({"schema_version": 1, "table_json": "not json"}, "could not be read"),
    ],
)
def test_web_project_restore_rejects_invalid_payload(payload, message):
    with pytest.raises(ValueError, match=message):
        restore_web_project(payload)
