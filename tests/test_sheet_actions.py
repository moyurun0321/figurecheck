"""Structural edits, reference changes and Find use global addresses, not the preview grid."""

import json

import numpy as np
import pandas as pd
import pytest

from figurecheck.core.formula_references import adjust
from figurecheck.web import sheet, sheet_actions, workflow


@pytest.mark.parametrize("formula,axis,index,count,delete,expected", [
    ('=IF($A1>0,"A1",SUM(B1:D2))', "column", 0, 1, False, '=IF($B1>0,"A1",SUM(C1:E2))'),
    ("=LOG10(B$3)+SUM(2:4)", "row", 1, 2, False, "=LOG10(B$5)+SUM(4:6)"),
    ("=COUNT(A:A)+SUM(B2:E3)", "column", 1, 2, True, "=COUNT(A:A)+SUM(B2:C3)"),
    ("=SUM(B2:B7)", "row", 3, 1, True, "=SUM(B2:B6)"),
    ("=SUM(B7:B2)", "row", 5, 2, True, "=SUM(B5:B2)"),
    ("=SUM(B2:B7)", "row", 0, 3, True, "=SUM(B1:B4)"),
    ("=SUM(A1:A3)", "row", 1, 2, False, "=SUM(A1:A5)"),
    ('=B1&"A1"', "row", 3, 1, False, '=B1&"A1"'),
])
def test_adjust(formula, axis, index, count, delete, expected):
    assert adjust(formula, axis, index, count, removed=delete) == expected


@pytest.fixture
def table():
    frame = pd.DataFrame({"X":[3,2,1,2], "Y":[30,22,10,24], "Label":["Q","R","S","T"],
                          "Z":[33,24,11,26], "ID":np.arange(4,dtype=np.uint64)+np.uint64(2**63+1)},
                         index=[6,10,14,18])
    return {"df":frame, "table_formulas":{(str(i),"Z"): f"=A{n}+$B{n}" for n,i in enumerate(frame.index,1)}}


def apply(table, op, index=0, count=1, **extra):
    data = dict(version=sheet.version(table["df"], table.get("table_formulas", {})),
                operation=op, index=index, count=count)
    query = {"sid":["test"],"x_col":["X"],"y_col":["Y"]}
    return json.loads(sheet_actions.request(table, query, {**data, **extra}))


def test_recalculate_then_undo_and_rename_without_another_draw(monkeypatch):
    table = {"df": pd.DataFrame({"X": [.25], "Y": [.5]}),
             "table_formulas": {("0", "X"): "=RAND()", ("0", "Y"): "=2*A1"}}
    draws = iter([.75])
    monkeypatch.setattr("figurecheck.core.sheet_functions.random.random", lambda: next(draws))
    result = apply(table, "recalculate")
    assert result["cells"] == [["0.75", "1.5"]]
    restored = apply(table,"restore",receipt=result["receipt"])
    assert restored["cells"] == [["0.25", "0.5"]]
    renamed, _, formulas = sheet.update(table["df"], table["table_formulas"],
        dict(version=restored["version"], columns=["Draw", "Y"], start=0, height=1, cells=[]), 1)
    assert renamed.iat[0,0] == .25 and formulas["0", "Draw"] == "=RAND()"


def test_promote_first_row_updates_references_and_can_be_reversed():
    table = {"df":pd.DataFrame({"X":["Rank",1,2],"Y":["Score",2,4]}),
             "table_formulas":{("1","Y"):"=2*A2",("2","Y"):"=2*A3"},
             "figures":{"other":{"query":{"x_col":["X"],"y_col":["Y"]}}}}
    original = table["df"].copy()
    result = apply(table,"use-headers")
    assert result["columns"] == ["Rank","Score"] and result["ids"] == ["1","2"]
    assert result["renames"] == {"X":"Rank","Y":"Score"}
    assert result["formulas"] == [[0,1,"=2*A1"],[1,1,"=2*A2"]]
    assert table["figures"]["other"]["query"]["x_col"] == ["Rank"]
    restored = apply(table,"restore",receipt=result["receipt"])
    pd.testing.assert_frame_equal(table["df"],original)
    assert table["figures"]["other"]["query"]["x_col"] == ["X"]
    assert apply(table,"restore",receipt=restored["receipt"])["columns"] == ["Rank","Score"]


def test_use_headers_protects_first_measurement_and_formula(table):
    with pytest.raises(ValueError,match="measurements"):
        apply({"df":table["df"]},"use-headers")
    with pytest.raises(ValueError,match="formula"):
        apply(table,"use-headers")
    with pytest.raises(ValueError,match="match"):
        apply({"df":pd.DataFrame([["Name","Name"],[2,3]],columns=["X","Y"])},"use-headers")


def test_sort_whole_rows_stable_id_and_multiple_undo(table):
    source = table["df"].copy()
    order = apply(table, "sort-up")
    assert order["ids"] == ["14","10","18","6"]
    assert table["df"]["Label"].tolist() == ["S","R","T","Q"]
    assert table["df"]["Z"].tolist() == [11,24,26,33]
    assert table["table_formulas"]["14","Z"] == "=A1+$B1"
    inserted = apply(table, "insert-row", 1, 2)
    assert inserted["ids"] == ["14","19","20","10","18","6"]
    assert table["table_formulas"]["6","Z"] == "=A6+$B6"
    assert inserted["cells"][-1][-1] == str(2**63+1)
    undo = apply(table, "restore", receipt=inserted["receipt"])
    assert undo["version"] == order["version"]
    redo = apply(table, "restore", receipt=order["receipt"])
    pd.testing.assert_frame_equal(table["df"], source)
    assert apply(table, "restore", receipt=redo["receipt"])["ids"] == order["ids"]
    with pytest.raises(ValueError, match="no longer matches"):
        apply(table, "restore", receipt=order["receipt"])


def test_insert_then_remove_column_and_keep_formulas(table):
    result = apply(table, "insert-column", 1)
    assert result["columns"][:3] == ["X", "Column B", "Y"]
    assert result["formulas"][0] == [0,4,"=A1+$C1"]
    assert result["cells"][0][1] == ""
    removed = apply(table, "delete-column", 1)
    assert removed["columns"][1] == "Y"
    assert removed["formulas"][0] == [0,3,"=A1+$B1"]
    row = apply(table, "delete-row", 1)
    assert row["ids"] == ["6","14","18"]
    assert row["formulas"][1] == [1,3,"=A2+$B2"]
    assert float(row["cells"][1][3]) == 11


def test_protect_formulas_links_other_figures_and_hidden_data(table):
    source = table["df"].copy()
    table["table_formulas"]["6","Z"] = "=B2"
    with pytest.raises(ValueError, match="D1:.*formula"):
        apply(table, "delete-row", 1)
    with pytest.raises(ValueError, match="in use"):
        apply(table, "delete-column", 0)
    table["figures"] = {"other":{"query":{"y_cols":["Label"]}}}
    with pytest.raises(ValueError, match="in use"):
        apply(table, "delete-column", 2)
    table["figures"] = {}
    table["analyses"] = {"a":{"parent":"","recipe":{"trials":["Label"],"rows":["14"]}}}
    with pytest.raises(ValueError, match="in use"):
        apply(table, "delete-column", 2)
    with pytest.raises(ValueError, match="linked calculation"):
        apply(table, "delete-row", 2)
    table["removed_outliers"] = pd.DataFrame({"ID":[55]},index=[4])
    with pytest.raises(ValueError, match="removed measurements"):
        apply(table, "delete-column", 4)
    with pytest.raises(ValueError, match="outliers"):
        apply(table, "sort-down")
    pd.testing.assert_frame_equal(table["df"], source)


def test_find_body_across_pages_and_formula_matches(table):
    body = {"query":"sid=s", "action":"sheet", "operation":"find", "text":"$b", "position":3,
            "version": sheet.version(table["df"], table["table_formulas"])}
    response = workflow.request(json.dumps(body).encode(), {"s":table})
    assert json.loads(response) == {"count":4, "match":[1,3]}
    assert apply(table,"find",text="r",position=0)["match"] == [1,2]
    df = pd.DataFrame({"X":range(520), "Y":[1]*519 + [3]})
    larger = {"df":df}
    assert apply(larger,"find",text="519",position=0)["match"] == [519,0]
    assert apply(larger,"find",text="519",position=0,previous=True)["match"] == [519,0]
    assert apply(larger,"find",text="[.*]",position=0)["count"] == 0
    with pytest.raises(ValueError, match="another window"):
        apply(larger,"delete-column",version="stale")

def test_remove_restore_after_sort_survives_portable_project(table):
    from figurecheck.web import app

    apply(table, "sort-up")
    expected = table["df"].copy()
    formulas = table["table_formulas"].copy()
    app._remove_outlier_rows(table, {"10", "6"})
    assert table["df"].index.tolist() == [14,18]
    assert table["table_formulas"]["18","Z"] == "=A2+$B2"
    restored_id, _ = app._restore_web_session(
        app.serialize_web_project(table, {"x_col":["X"],"y_col":["Y"]}), independent=True)
    reopened = app.SESSIONS.pop(restored_id)
    app._restore_outlier_rows(reopened, {"10"})
    assert reopened["df"].index.tolist() == [14,10,18]
    assert reopened["table_formulas"]["18","Z"] == "=A3+$B3"
    app._restore_outlier_rows(reopened, None)
    pd.testing.assert_frame_equal(reopened["df"], expected)
    assert reopened["table_formulas"] == formulas
    assert "row_order" not in reopened


def test_refuse_damaging_cross_row_reference(table):
    from figurecheck.web import app

    before = table["df"].copy()
    table["table_formulas"]["14","Z"] = "=A2"
    with pytest.raises(ValueError,match="Exclude it from the fit"):
        app._remove_outlier_rows(table, {"10"})
    pd.testing.assert_frame_equal(table["df"], before)
