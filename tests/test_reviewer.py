import pandas as pd

from figurecheck.core.models import FigureSpec
from figurecheck.core.reviewer import review_figure


def test_reviewer_flags_missing_labels_and_unused_uncertainty():
    df = pd.DataFrame({"time_days": [0, 1, 2], "flux_mJy": [1, 2, 3], "flux_uncertainty": [0.1, 0.1, 0.1]})
    spec = FigureSpec(x_col="time_days", y_col="flux_mJy", x_label="", y_label="")
    findings = review_figure(df, spec)
    titles = {f.title for f in findings}
    assert "Missing x-axis label" in titles
    assert "Missing y-axis label" in titles
    assert "Possible uncertainty column unused" in titles


def test_reviewer_flags_fit_without_residuals():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 6]})
    spec = FigureSpec(x_col="x", y_col="y", fit_model="Linear", show_residuals=False)
    titles = {f.title for f in review_figure(df, spec)}
    assert "Fit without residuals" in titles


def test_reviewer_flags_invalid_log_axis():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 2, 3]})
    spec = FigureSpec(x_col="x", y_col="y", log_x=True)
    titles = {f.title for f in review_figure(df, spec)}
    assert "Invalid log x-axis" in titles
