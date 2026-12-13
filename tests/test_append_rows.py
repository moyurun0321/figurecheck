import json

import numpy as np
import pandas as pd
import pytest

from figurecheck.web import workflow, projects


def send(session, action, query="sid=abc&x_col=X&y_col=Y", **payload):
    body = json.dumps({"action": action, "query": query, **payload}).encode()
    return json.loads(workflow.request(body, {"abc": session}))


def block(session, mapping=None):
    info = send(session, "plan-rows")
    values = {"headers":["Height","Time"], "source":"chart", "rows":[[42,21],[44.5,22]], "note":"Estimated values."}
    return {"version":info["version"], "mapping":mapping or ["Y", "X"], "readings":values}


def test_appending_after_preview_window_preserves_ids_and_reverts_exactly():
    source = pd.DataFrame({"X":range(300), "Y":range(300),
                           "id":np.arange(300, dtype=np.uint64) + np.uint64(2**63+3)})
    source.index = source.index.map(str)
    removed = source.iloc[[-1]].copy()
    removed.index = ["307"]
    session = {"df":source, "removed_outliers":removed}
    assert send(session, "plan-rows")["columns"] == [["X","A"], ["Y","B"], ["id","C"]]
    payload = block(session)
    preview = send(session, "preview-rows", **payload)
    assert (preview["start"],preview["end"]) == (301,302)
    assert session["df"] is source
    with pytest.raises(ValueError, match="destination changed"):
        send(session, "append-rows", **{**payload,"mapping":["X","Y"]}, stamp=preview["stamp"])
    result = send(session, "append-rows", **payload, stamp=preview["stamp"])
    current = session["df"]
    assert current.index[-2:].tolist() == ["308","309"]
    assert current.X.iloc[-2:].tolist() == [21,22] and current.Y.iloc[-2:].tolist() == [42,44.5]
    assert current.id.iloc[-1] is pd.NA
    reopened = projects._read_frame(projects._frame_json(current),2)
    assert reopened.id.iloc[:300].tolist() == source.id.tolist()
    assert session["analysis_history"][-1]["name"] == "Approximate graph coordinates"
    with pytest.raises(ValueError, match="changed"):
        send(session, "append-rows", **payload, stamp=preview["stamp"])
    send(session, "undo-rows", receipt=result["receipt"])
    assert session["df"] is source
    with pytest.raises(ValueError, match="Undo stopped"):
        send(session, "undo-rows", receipt=result["receipt"])


def test_new_column_is_explicit_and_cannot_be_removed_if_in_use():
    session = {"df":pd.DataFrame({"X":[1,2], "Y":[3,4]})}
    payload = block(session, ["Height","X"])
    result = send(session,"append-rows",**payload,stamp=send(session,"preview-rows",**payload)["stamp"])
    assert session["df"].columns.tolist() == ["X","Y","Height"]
    assert session["df"]["Height"].iloc[:2].isna().all() and session["df"]["Y"].iloc[2:].isna().all()
    with pytest.raises(ValueError, match="in use"):
        send(session,"undo-rows",query="sid=abc&y_col=Height",receipt=result["receipt"])
    session["df"] = session["df"].copy()
    with pytest.raises(ValueError, match="protect"):
        send(session,"undo-rows",receipt=result["receipt"])


def test_refuse_unsafe_destinations_incomplete_readings_and_linked_results():
    session = {"df":pd.DataFrame({"X":[1,2], "Y":[3,4]})}
    original = session["df"].copy()
    for mapping in (["Y","Y"], ["missing","X"], ["","Y"], ["X"]):
        with pytest.raises(ValueError, match="column"):
            send(session,"preview-rows", **block(session,mapping))
    with pytest.raises(ValueError, match="linked"):
        send(session,"plan-rows","sid=abc&analysis_id=example")
    for reading in ({"source":"unclear"},{"headers":["=1+2","time"]},{"rows":[[1,None]]},
                    {"rows":[[1,"=1+2"]]}, {"rows":[[2**53+1,2]]}):
        payload = block(session)
        payload["readings"].update(reading)
        with pytest.raises(ValueError):
            send(session,"preview-rows",**payload)
    pd.testing.assert_frame_equal(session["df"], original)


def test_fill_trailing_blanks_recalculates_only_approved_formulas_and_preserves_text():
    df = pd.DataFrame({"X":[1.,2.,None,None], "Y":[3.,4.,None,None],
                       "Average":[3.5,None,None,None], "Comment":["=not_a_formula",None,None,None]})
    session = {"df":df, "table_formulas":{("0","Average"):"=AVERAGE(B1:B4)"}}
    payload = block(session)
    preview = send(session, "preview-rows", **payload)
    assert (preview["start"],preview["end"]) == (3,4)
    result = send(session, "append-rows", **payload, stamp=preview["stamp"])
    assert session["df"].Average.iloc[0] == (3+4+42+44.5)/4
    assert session["df"].Comment.iloc[0] == "=not_a_formula"
    send(session, "undo-rows", receipt=result["receipt"])
    assert session["df"].Average.iloc[0] == 3.5
    assert session["table_formulas"] == {("0","Average"):"=AVERAGE(B1:B4)"}


def test_append_extends_whole_column_formulas_even_past_the_old_last_row():
    df = pd.DataFrame({"X": range(300), "Y": [1.]*300, "Total": [np.nan]*300})
    df.at[0, "Total"] = 300.
    df.at[287, "Total"] = 300.
    session = {"df": df, "table_formulas": {("0", "Total"): "=SUM(B:B)", ("287", "Total"): "=COUNT(B:B)"}}
    payload = block(session)
    preview = send(session, "preview-rows", **payload)
    receipt = send(session, "append-rows", **payload, stamp=preview["stamp"])
    assert session["df"].loc[0, "Total"] == 386.5
    assert session["df"].loc[287, "Total"] == 302
    send(session, "undo-rows", receipt=receipt["receipt"])
    pd.testing.assert_frame_equal(session["df"], df)
