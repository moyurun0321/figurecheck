from __future__ import annotations

import pandas as pd

from figurecheck.core.data import (
    COMBINED_GROUP_COL,
    COMBINED_X_COL,
    COMBINED_Y_COL,
    clean_combined_xy,
    included_fit_rows,
    label_has_unit,
    likely_uncertainty_columns,
)
from figurecheck.core.fitting import fit_curve
from figurecheck.core.models import FigureSpec, ReviewFinding
from figurecheck.core.overfitting import assess_fit_overfitting


def review_figure(df: pd.DataFrame, spec: FigureSpec) -> list[ReviewFinding]:
    """Return transparent figure-quality checks, supplemented by fit diagnostics."""
    findings: list[ReviewFinding] = []

    if not spec.title.strip():
        findings.append(
            ReviewFinding(
                "info",
                "Missing title",
                "A title is not always required for journal figures, but it helps drafts and posters.",
                "Add a short title or plan to describe the figure in the caption.",
            )
        )

    if not spec.x_label.strip():
        findings.append(
            ReviewFinding(
                "warning",
                "Missing x-axis label",
                "The x-axis should state the measured variable.",
                f"Use something like '{spec.x_col.replace('_', ' ')} / unit'.",
            )
        )
    elif not label_has_unit(spec.x_label):
        findings.append(
            ReviewFinding(
                "info",
                "Possible missing x-axis unit",
                "The x-axis label does not appear to include a unit.",
                "Use a format such as 'Time / days' or 'Temperature / K'.",
            )
        )

    if not spec.y_label.strip():
        findings.append(
            ReviewFinding(
                "warning",
                "Missing y-axis label",
                "The y-axis should state the measured variable.",
                f"Use something like '{spec.y_col.replace('_', ' ')} / unit'.",
            )
        )
    elif not label_has_unit(spec.y_label):
        findings.append(
            ReviewFinding(
                "info",
                "Possible missing y-axis unit",
                "The y-axis label does not appear to include a unit.",
                "Use a format such as 'Flux / mJy' or 'Magnitude / mag'.",
            )
        )

    if spec.graph_type != "Error bar" and not spec.yerr_col:
        guesses = likely_uncertainty_columns(df, spec.y_col)
        if guesses:
            findings.append(
                ReviewFinding(
                    "warning",
                    "Possible uncertainty column unused",
                    f"The file contains likely uncertainty columns: {', '.join(guesses)}.",
                    "Use an error-bar plot if these columns represent measurement uncertainty.",
                )
            )

    if spec.fit_model != "None" and not spec.show_residuals:
        findings.append(
            ReviewFinding(
                "warning",
                "Fit without residuals",
                "A fitted curve alone can hide systematic mismatch.",
                "Enable residuals when showing a fit.",
            )
        )

    if spec.fit_model != "None":
        analysis_y_col = spec.analysis_y_col or spec.y_col
        analysis_yerr_col = spec.yerr_col if analysis_y_col == spec.y_col else None
        selected_xy = clean_combined_xy(
            df,
            spec.x_col,
            analysis_y_col,
            x_cols=spec.x_cols,
            yerr_col=analysis_yerr_col,
            group_col=spec.group_col,
            group_values=spec.group_values,
            group_label=spec.group_label,
            group_merge_rules=spec.group_merge_rules,
            x_calc_op=spec.x_calc_op,
            x_calc_col=spec.x_calc_col,
            y_calc_op=spec.y_calc_op,
            y_calc_col=spec.y_calc_col,
            x_transform=spec.x_transform,
            y_transform=spec.y_transform,
        )
        if spec.analysis_group is not None and COMBINED_GROUP_COL in selected_xy.columns:
            selected_xy = selected_xy[selected_xy[COMBINED_GROUP_COL].astype(str) == spec.analysis_group]
        selected_xy = included_fit_rows(selected_xy, spec.excluded_fit_rows)
        fit = fit_curve(
            selected_xy[COMBINED_X_COL].to_numpy(dtype=float),
            selected_xy[COMBINED_Y_COL].to_numpy(dtype=float),
            spec.fit_model,
            spec.polynomial_degree,
            spec.spline_boundaries,
            spec.manual_function,
            spec.force_fit_point,
            spec.fit_point_x,
            spec.fit_point_y,
            spec.force_fit_slope,
            spec.fit_slope,
        )

        if fit is not None and fit.pearson_r is not None and abs(fit.pearson_r) < 0.75:
            findings.append(
                ReviewFinding(
                    "warning",
                    "Possible underfitting",
                    f"The fitted curve has a weak Pearson correlation with the data (r = {fit.pearson_r:.2f}).",
                    "Try a better-matched model, inspect residuals, or avoid showing a fit.",
                )
            )

    if spec.fit_model == "Polynomial" and spec.polynomial_degree >= 4:
        findings.append(
            ReviewFinding(
                "warning",
                "High-degree polynomial risk",
                "High-degree polynomial fits can overfit and look convincing even when the model is weak.",
                "Use the lowest degree that is theoretically justified, or inspect residuals carefully.",
            )
        )

    if spec.fit_model in {"Polynomial", "Fourier"} and spec.polynomial_degree > 6:
        findings.append(
            ReviewFinding(
                "warning",
                "Fit complexity above recommended range",
                f"{spec.fit_model} complexity is set to {spec.polynomial_degree}, which is above the recommended range.",
                "Use values above 6 only when residuals and scientific context support the extra complexity.",
            )
        )

    if spec.fit_model in {"Polynomial", "Fourier"}:
        analysis_y_col = spec.analysis_y_col or spec.y_col
        analysis_yerr_col = spec.yerr_col if analysis_y_col == spec.y_col else None
        selected_xy = clean_combined_xy(
            df,
            spec.x_col,
            analysis_y_col,
            x_cols=spec.x_cols,
            yerr_col=analysis_yerr_col,
            group_col=spec.group_col,
            group_values=spec.group_values,
            group_label=spec.group_label,
            group_merge_rules=spec.group_merge_rules,
            x_calc_op=spec.x_calc_op,
            x_calc_col=spec.x_calc_col,
            y_calc_op=spec.y_calc_op,
            y_calc_col=spec.y_calc_col,
            x_transform=spec.x_transform,
            y_transform=spec.y_transform,
        )
        if spec.analysis_group is not None and COMBINED_GROUP_COL in selected_xy.columns:
            selected_xy = selected_xy[selected_xy[COMBINED_GROUP_COL].astype(str) == spec.analysis_group]

        selected_xy = included_fit_rows(selected_xy, spec.excluded_fit_rows)
        assessment = assess_fit_overfitting(
            selected_xy[COMBINED_X_COL].to_numpy(dtype=float),
            selected_xy[COMBINED_Y_COL].to_numpy(dtype=float),
            spec.fit_model,
            spec.polynomial_degree,
        )

        if assessment is not None and assessment.is_concerning:
            reason_text = "; ".join(assessment.reasons[:3]) or "the fitted curve looks unstable"
            if assessment.diagnosis == "underfit" or assessment.risk == "underfit":
                findings.append(
                    ReviewFinding(
                        "warning",
                        "Possible underfitting",
                        (
                            f"The {spec.fit_model.lower()} fit may be too simple "
                            f"(score {assessment.score:.0%}): {reason_text}."
                        ),
                        assessment.recommendation or "Try a better-matched model or inspect residuals.",
                    )
                )
            else:
                findings.append(
                    ReviewFinding(
                        "warning",
                        "Possible overfitting",
                        (
                            f"The {spec.fit_model.lower()} fit has {assessment.risk} overfitting risk "
                            f"(score {assessment.score:.0%}): {reason_text}."
                        ),
                        "Try a simpler model, lower the polynomial degree, or inspect residuals.",
                    )
                )

    if spec.width_px < 1200 or spec.height_px < 800:
        findings.append(
            ReviewFinding(
                "warning",
                "Low export resolution",
                f"The current image size is {spec.width_px} x {spec.height_px} px.",
                "Use a larger pixel size for presentations, posters, or publication drafts.",
            )
        )

    selected = pd.to_numeric(df[spec.y_col], errors="coerce").dropna()
    if len(selected) > 0 and spec.log_y and (selected <= 0).any():
        findings.append(
            ReviewFinding(
                "error",
                "Invalid log y-axis",
                "The selected y data includes zero or negative values, so a log y-axis is invalid.",
                "Turn off log y-axis or filter/transform the data appropriately.",
            )
        )

    selected_x_values = []
    for selected_x_col in tuple(dict.fromkeys((spec.x_col, *spec.x_cols))):
        if selected_x_col in df.columns:
            selected_x_values.append(pd.to_numeric(df[selected_x_col], errors="coerce"))
    selected_x = pd.concat(selected_x_values).dropna() if selected_x_values else pd.Series(dtype=float)
    if len(selected_x) > 0 and spec.log_x and (selected_x <= 0).any():
        findings.append(
            ReviewFinding(
                "error",
                "Invalid log x-axis",
                "The selected x data includes zero or negative values, so a log x-axis is invalid.",
                "Turn off log x-axis or filter/transform the data appropriately.",
            )
        )

    if len(df) > 300 and spec.graph_type == "Line":
        findings.append(
            ReviewFinding(
                "info",
                "Dense line plot",
                "Large line plots can hide individual observations.",
                "Consider scatter points, transparency, binning, or a residual/error panel.",
            )
        )

    return findings
