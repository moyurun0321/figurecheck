from io import BytesIO
import json
from urllib.parse import urlencode

import numpy as np
import pandas as pd
import pytest

from figurecheck.web import agent, help_chat


def plan(*tools, **options):
    return {"answer": "Plan", "tools": list(tools), "edits": [], "cells": [],
            "series": [], "export": "", **options}


def state(**kwargs):
    return urlencode({"settings_present": "1", "x_col": "x", "y_col": "y", **kwargs}, doseq=True)


def test_compare_fits_handles_repeated_x_and_rejects_undefined_domains():
    x = np.repeat(np.linspace(-4.0, 4.0, 21), 2)
    data = pd.DataFrame({"x": x, "y": x*x - 3*x + 1})
    report = agent.execute(plan("statistics", "apply_best", "outliers", "review", "publication", export="PDF"),
                           data, state())
    assert report["scores"][0]["label"] == "Quadratic"
    assert report["scores"][0]["rmse"] < 1e-10
    assert len(report["scores"]) == 3
    assert report["edits"]["fit_model"] == "Polynomial" and report["edits"]["degree"] == "2"
    assert not report["points"]
    assert report["export"] == "PDF"
    assert "42 included" in report["steps"][0]["detail"]
    assert "Review figure" in [item["name"] for item in report["steps"]]
    tiny = agent.execute(plan("apply_best"), data.iloc[:8], state())
    assert not tiny["scores"] and not tiny["edits"]


def test_selected_groups_and_ranges_control_analysis():
    x = np.tile(np.arange(1, 24), 2)
    frame = pd.DataFrame({"x": x, "y": np.r_[x[:23] ** 2, 2 * x[23:]], "Group": ["A"]*23 + ["B"]*23})
    query = state(group_col="Group", analysis_series=json.dumps(["y", "B"]), x_range_min=4,
                  excluded_fit_rows="30")
    result = agent.execute(plan("apply_best", "compare_series", series=["A", "B"]), frame, query)
    assert "19 included" in result["steps"][0]["detail"]
    assert result["edits"]["fit_model"] == "Linear"
    assert "Welch" in result["steps"][1]["detail"]
    with pytest.raises(ValueError, match="visible"):
        agent.execute(plan("compare_series", series=["A", "B"]), frame,
                      query + "&series_visibility_present=1&visible_series=B")


def test_agent_only_proposes_changes_and_never_drops_points():
    x = np.arange(1.0, 24.0)
    data = pd.DataFrame({"x": x, "y": 2*x})
    data.loc[11, "y"] = 200
    original = data.copy()
    report = agent.execute(plan("outliers"), data, state(fit_model="Linear"))
    assert {"row": "11", "position": 12, "x": "12", "y": "200"} in report["points"]
    assert report["canExclude"]
    assert not agent.execute(plan("outliers"), data, state())["canExclude"]
    assert not report["edits"]
    pending = agent.execute(plan(cells=[{"address": "B12", "value": 24}]), data, state())
    assert pending["cells"] == {"B12": "24"}
    for cell in ({"address": "B12", "value": "=SUM(A1:A3)"}, {"address": "B100", "value": 0},
                 {"address": "A1", "value": np.inf}):
        with pytest.raises(ValueError):
            agent.execute(plan(cells=[cell]), data, state())
    for unsafe in (plan("delete_rows"), plan(export="other"), plan(edits=[{"field":"sid","value":"bad"}])):
        with pytest.raises(ValueError):
            agent.execute(unsafe, data, state())
    pd.testing.assert_frame_equal(data, original)


def test_agent_endpoint_limits_calls_repairs_and_preserves_session(monkeypatch):
    frame = pd.DataFrame({"x": range(1, 20), "y": np.arange(1, 20)**2})
    sessions = {"private-session": {"df": frame}}
    monkeypatch.setenv("OPENAI_API_KEY", "mock")
    monkeypatch.setattr(help_chat, "_reserve", lambda _: True)
    calls = []
    outputs = []

    def fake(question, history, lesson, mode, summary, image, *, stage):
        assert "private-session" not in summary
        calls.append((stage, summary))
        return outputs.pop(0)

    def post(**options):
        body = json.dumps({"question": "Choose a fit", "intent": "agent", "workspace": "private-session",
                           "table": "private-session", "state": state(), **options}).encode()
        status, payload = help_chat.respond(BytesIO(body), str(len(body)), "application/json", "same-origin",
                                            sessions=sessions, read_table=None, create_session=None)
        return status, json.loads(payload)

    monkeypatch.setattr(help_chat, "_ask", fake)
    assert post(table="")[0] == 400 and calls == []
    outputs.extend([plan("apply_best"), {"answer": "The quadratic leads."}])
    status, reply = post()
    assert status == 200 and reply["answer"] == "The quadratic leads."
    assert calls[0][0] == "plan" and calls[1][0] == "explain"
    assert "Quadratic" in calls[1][1] and "19,361" not in calls[1][1]
    outputs.extend([plan("remove"), plan("apply_best")])
    status, reply = post()
    assert status == 200 and reply["agent"]["steps"][0]["name"] == "Revise plan"
    assert len(calls) == 4 and "Validation failed" in calls[-1][1]
    outputs.extend([plan("remove"), plan("delete")])
    assert post()[0] == 400 and len(calls) == 6
    assert len(sessions) == 1 and len(frame) == 19

    outputs.append({"answer": "Summary.", "edits": [{"field": "title", "value": "Not requested"}]})
    status, reply = post(preset="inspect")
    assert status == 200 and calls[-1][0] == "explain" and len(calls) == 7
    assert not reply["agent"]["edits"] and reply["agent"]["steps"]
    assert post(preset="not-a-tool")[0] == 400
