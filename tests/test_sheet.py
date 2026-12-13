"""The editor pages by position; identities and formula references stay global."""
import json
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pandas as pd
import pytest

from figurecheck.web import app, sheet


@pytest.fixture
def table(monkeypatch):
    df = pd.DataFrame({"ID": np.arange(527, dtype=np.uint64) + np.uint64(2**63+1),
                       "X": np.arange(527), "Y": [2]*527, "Total": [np.nan]*527, "Comment": ["=keep literal"]*527})
    df.index = pd.RangeIndex(10, len(df)*2 + 10, 2)
    df.loc[10, "Total"] = 1054.
    source = {"df": df, "table_formulas": {("10", "Total"): "=SUM(C:C)"}, "settings": {}}
    monkeypatch.setattr(app, "SESSIONS", {"current": source})
    return source


def payload(table, cells, start=250, height=250, columns=None):
    return {"start": start, "height": height, "columns": columns or list(table["df"]),
            "version": sheet.version(table["df"], table["table_formulas"]), "cells": cells}


def save(request):
    return json.loads(app._save_sheet({"sid": ["current"], "sheet_patch":[json.dumps(request)],
                                      "sheet_start":[str(request["start"])], "sheet_height":[str(request["height"])]}))


def test_edit_middle_page_preserves_other_types_and_recalculates_both_directions(table):
    source = table["df"].copy()
    request = payload(table, [[300,2,"5.25"],[306,3,"=D1+B307"]])
    response = save(request)
    assert response["results"] == [[306,3,"1363.25"]]
    assert "sheet_patch" not in parse_qs(urlsplit(response["location"]).query)
    assert response["version"] != request["version"]
    assert table["df"].iloc[0,3] == 1057.25
    assert table["df"].index.equals(source.index)
    pd.testing.assert_frame_equal(table["df"][["ID","Comment"]],source[["ID","Comment"]])
    assert table["table_formulas"] == {("10","Total"): "=SUM(C:C)", ("622","Total"): "=D1+B307"}
    view = json.loads(sheet.window(json.dumps({"sid":"current","start":250,"version":response["version"]}).encode(), app.SESSIONS))
    assert view["ids"][50] == "610" and view["cells"][50][2] == "5.25"
    assert view["formulas"] == [[56,3,"=D1+B307"]]
    with pytest.raises(ValueError, match="another window"):
        save(request)
    assert table["df"].iloc[300,2] == 5.25


def test_blank_extensions_and_undoable_cells(table):
    source = table["df"].copy()
    names = list(source) + [""]
    result = save(payload(table, [[527,2,"3"],[527,5,"=C528+D1"],[526,5,"'001"]], 500,28,names))
    assert result["columns"][-1] == "Column F"
    assert len(table["df"]) == 528 and table["df"].iloc[527,5] == 1060.
    assert table["df"].iloc[526,5] == "001"
    assert table["df"]["ID"].iloc[1] == source["ID"].iloc[1]
    assert pd.isna(table["df"].iloc[527,0])
    save(payload(table, [[527,5,""]], 500,28))
    assert list(table["table_formulas"].values()) == ["=SUM(C:C)"]


@pytest.mark.parametrize("edits", [
    [[249,2,"9"]], [[500,2,"9"]], [[300,-1,"4"]], [[300,1,"1"],[300,1,"2"]], [[300,4,"=1/0"]],
    [[300,2,"=D1"]], [[300,2,"=BAD(1)"]], [[300,1,False]], [[0]],
])
def test_invalid_patch_does_not_mutate_any_rows(table, edits):
    original = table["df"].copy()
    with pytest.raises(ValueError):
        save(payload(table, edits))
    pd.testing.assert_frame_equal(table["df"], original)
    assert len(table["table_formulas"]) == 1
