from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
from matplotlib.figure import Figure

from figurecheck.core.comparison import COLORS, plot_bands, plot_comparison, study
from figurecheck.core.plot_code import draw_plot_code
from figurecheck.core.data import (
    error_arrays,
    COMBINED_ROW_LABEL_COL,
    COMBINED_SEGMENT_COL,
    COMBINED_GROUP_COL,
    COMBINED_X_COL,
    COMBINED_X_SOURCE_COL,
    COMBINED_Y_COL,
    COMBINED_YERR_COL,
    clean_combined_xy,
    included_fit_rows,
    y_series_columns,
)
from figurecheck.core.fitting import evaluate_manual_function, fit_series
from figurecheck.core.legend import fit_legend_width
from figurecheck.core.charts import create_chart, draw_series_line, series_color
from figurecheck.core.models import SUMMARY_CHARTS, FigureSpec, FitResult
from figurecheck.core.statistics import detect_xy_outliers, gradient_uncertainty, trend_band


def _draw_guides(ax, x, spec):
    if not spec.guides or not len(x):
        return
    for kind, value, end, label, color in spec.guides:
        if kind == "curve":
            grid = np.linspace(float(x.min()), float(x.max()), 801)
            try:
                values = evaluate_manual_function(value, grid)
            except (ValueError, TypeError, SyntaxError, ArithmeticError, RecursionError) as exc:
                raise ValueError("The reference curve is undefined in this X range.") from exc
            ax.plot(grid, values, linestyle="--", color=color, label=label)
        elif kind in ("x", "y"):
            line = ax.axvline if kind == "x" else ax.axhline
            line(float(value), color=color, linestyle="--", label=label)
        else:
            span = ax.axvspan if kind == "x_band" else ax.axhspan
            span(float(value), float(end), color=color, alpha=0.14, label=label)


def _draw_gradient_bounds(ax, x, y, yerr, spec, line_width, short_labels=False, xerr=None):
    result = gradient_uncertainty(x, y, yerr, x_uncertainties=xerr, **spec.gradient_options())
    if result.minimum_gradient is None:
        ax.text(0.02, 0.02, "No acceptable automatic gradient limits.\nSee Stats for details.",
                transform=ax.transAxes, fontsize=9, color="#9a3412",
                bbox={"facecolor": "white", "edgecolor": "#d97706", "alpha": 0.95})
        return
    xx = np.asarray([result.x_min, result.x_max])
    endpoints = [
        [result.minimum_y_at_x_min, result.minimum_y_at_x_max],
        [result.maximum_y_at_x_min, result.maximum_y_at_x_max],
    ]
    if not np.all(np.isfinite(endpoints)):
        ax.text(0.02, 0.02, "Gradient limits exceed the numeric plotting range.",
                transform=ax.transAxes, fontsize=9, color="#9a3412")
        return
    if ((spec.log_x and np.any(xx <= 0))
            or (spec.log_y and np.any(np.asarray(endpoints) <= 0))):
        ax.text(0.02, 0.02, "Gradient limits cross zero; use linear axes to view them.",
                transform=ax.transAxes, fontsize=9, color="#9a3412")
        return
    for name, key, slope, yy, color, style, missed in zip(
        ("Minimum", "Maximum"), ("min", "max"),
        (result.minimum_gradient, result.maximum_gradient), endpoints,
        ("#7c3aed", "#d97706"), ("-.", "--"),
        (result.minimum_missed_indices, result.maximum_missed_indices),
    ):
        label = f"{name} gradient" if short_labels else f"{name} gradient (m_{key} = {slope:.4g})"
        ax.plot(xx, yy, color=color, linestyle=style,
                linewidth=max(line_width * 1.35, 1.5), label=label, zorder=4)
        if missed:
            indices = np.asarray(missed, dtype=int)
            ax.scatter(np.asarray(x)[indices], np.asarray(y)[indices], facecolors="none",
                       edgecolors=color, marker="s" if key == "min" else "D", s=95,
                       linewidths=1.5, zorder=6, label="_nolegend_")
    if not result.acceptable:
        ax.text(0.02, 0.02, "Manual limits are not acceptable; uncertainty unavailable.",
                transform=ax.transAxes, fontsize=9, color="#9a3412",
                bbox={"facecolor": "white", "edgecolor": "#d97706", "alpha": 0.95})


def _px_to_points(px: int) -> float:
    return px * 72 / 96


def _automatic_fit_label(spec: FigureSpec, fit: FitResult) -> str:
    if spec.fit_model == "Polynomial" and (len(fit.params) > 4 or len(fit.equation) > 52):
        return f"Polynomial degree {len(fit.params) - 1}"
    if len(fit.equation) > 60:
        return f"{spec.fit_model} fit"
    return fit.equation


def _fit_label(
    spec: FigureSpec,
    series_col: str,
    display_label: str,
    grouped: bool,
    fit: FitResult,
    analysis_y_col: str,
    selected_display_label: str,
) -> str:
    custom_label = spec.fit_label.strip()
    if custom_label and display_label == selected_display_label:
        return custom_label
    if grouped:
        return f"{display_label} fit"
    if series_col == analysis_y_col:
        return custom_label or _automatic_fit_label(spec, fit)
    return f"{series_col} fit"


def _filter_visible_range(clean: pd.DataFrame, spec: FigureSpec) -> pd.DataFrame:
    if clean.empty:
        return clean
    mask = np.ones(len(clean), dtype=bool)
    if spec.x_range_min is not None:
        mask &= clean[COMBINED_X_COL].to_numpy(dtype=float) >= spec.x_range_min
    if spec.x_range_max is not None:
        mask &= clean[COMBINED_X_COL].to_numpy(dtype=float) <= spec.x_range_max
    if spec.y_range_min is not None:
        mask &= clean[COMBINED_Y_COL].to_numpy(dtype=float) >= spec.y_range_min
    if spec.y_range_max is not None:
        mask &= clean[COMBINED_Y_COL].to_numpy(dtype=float) <= spec.y_range_max
    return clean.loc[mask].copy()


def _attach_point_metadata(artist: object, group_data: pd.DataFrame, display_label: str, series_col: str) -> None:
    """Attach source-row metadata so the desktop canvas can inspect exact points."""
    if artist is None:
        return
    setattr(artist, "_figurecheck_rows", tuple(group_data[COMBINED_ROW_LABEL_COL].tolist()))
    setattr(artist, "_figurecheck_x_sources", tuple(group_data[COMBINED_X_SOURCE_COL].astype(str).tolist()))
    setattr(artist, "_figurecheck_x_values", tuple(group_data[COMBINED_X_COL].astype(float).tolist()))
    setattr(artist, "_figurecheck_y_values", tuple(group_data[COMBINED_Y_COL].astype(float).tolist()))
    artist._figurecheck_errors = error_arrays(group_data)
    setattr(artist, "_figurecheck_series", display_label)
    setattr(artist, "_figurecheck_y_column", series_col)
    if hasattr(artist, "set_picker"):
        artist.set_picker(7)
    if hasattr(artist, "set_pickradius"):
        artist.set_pickradius(7)


def _plot_data_points(ax, data: pd.DataFrame, spec: FigureSpec, color: str, label: str, series_col: str,
                      display_label: str | None = None) -> None:
    scale = max(spec.scale, 0.1)
    excluded_mask = data[COMBINED_ROW_LABEL_COL].astype(str).isin(spec.excluded_fit_rows)
    for excluded, points in ((False, data.loc[~excluded_mask]), (True, data.loc[excluded_mask])):
        if points.empty:
            continue
        point_color = spec.excluded_fit_color if excluded else color
        legend_label = label if spec.show_data_legend else "_nolegend_"
        if excluded:
            legend_label = "Excluded from fit" if "Excluded from fit" not in ax.get_legend_handles_labels()[1] else "_nolegend_"
        x = points[COMBINED_X_COL].to_numpy(dtype=float)
        y = points[COMBINED_Y_COL].to_numpy(dtype=float)
        ux, uy = error_arrays(points)
        if spec.graph_type == "Error bar" and (ux is not None or uy is not None):
            artist = ax.errorbar(
                x, y, xerr=ux, yerr=uy,
                fmt="x" if excluded else "o", color=point_color, ecolor=point_color,
                capsize=3 * scale, markersize=5 * scale if excluded else 4 * scale,
                label=legend_label, zorder=5 if excluded else 2,
            ).lines[0]
        elif spec.graph_type in ("Line", "Area", "Step") and not excluded:
            artist = draw_series_line(ax, spec.graph_type, x, y, point_color, legend_label, scale,
                                      spec.show_line_markers, spec.log_y, ux, uy, points.get(COMBINED_SEGMENT_COL))
            if len(artist.get_xdata()) != len(points):
                # Line breaks add a NaN vertex, but inspection indexes only actual observations.
                artist._figurecheck_pick_indices = np.cumsum(np.isfinite(artist.get_xdata())) - 1
        else:
            artist = ax.scatter(x, y, color=point_color, s=40 * scale**2 if excluded else 28 * scale**2,
                                marker="x" if excluded else "o", label=legend_label,
                                zorder=5 if excluded else 2)
        _attach_point_metadata(artist, points, display_label or label, series_col)


def _create_group_panel_figure(
    df: pd.DataFrame,
    spec: FigureSpec,
) -> tuple[Figure, FitResult | None] | None:
    """Create one independently fitted axes per visible category."""
    if not spec.group_col or spec.group_col not in df.columns:
        return None

    series_col = spec.analysis_y_col or spec.y_col
    if series_col not in df.columns:
        return None
    clean = clean_combined_xy(
        df,
        spec.x_col,
        series_col,
        x_cols=spec.x_cols,
        yerr_col=spec.error_for(series_col),
        error_columns=spec.error_columns(series_col),
        mark_gaps=spec.graph_type == "Line",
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
    clean = _filter_visible_range(clean, spec)
    if clean.empty or COMBINED_GROUP_COL not in clean.columns:
        return None

    hidden = set(spec.hidden_series)
    grouped = []
    for index, (group, group_data) in enumerate(clean.groupby(COMBINED_GROUP_COL, sort=True, dropna=False)):
        label = str(group)
        display_label = f"{series_col}: {label}" if spec.y_cols else label
        if label in hidden or display_label in hidden or series_col in hidden:
            continue
        grouped.append((label, group_data, index))
    if not grouped:
        return None

    panel_count = len(grouped)
    columns = 1 if panel_count == 1 else 2 if panel_count <= 4 else 3
    rows = int(np.ceil(panel_count / columns))
    fig = Figure(
        figsize=(spec.width_px / spec.dpi, spec.height_px / spec.dpi),
        dpi=spec.dpi,
        constrained_layout=True,
    )
    axes = np.asarray(fig.subplots(rows, columns, squeeze=False)).ravel()
    scale = max(spec.scale, 0.1)
    font_size = _px_to_points(spec.font_size)
    line_width = 1.3 * scale
    selected_fit: FitResult | None = None
    first_fit: FitResult | None = None

    for (label, group_data, index), ax in zip(grouped, axes, strict=False):
        color = series_color(spec, series_col, label, label, index)
        panel = spec.for_series(series_col, label)
        caption = dict(spec.group_names).get(label, label)
        _plot_data_points(ax, group_data, panel, color, spec.data_label.strip() or "Data", series_col, caption)
        training = included_fit_rows(group_data, panel.excluded_fit_rows)
        x = training[COMBINED_X_COL].to_numpy(dtype=float)
        y = training[COMBINED_Y_COL].to_numpy(dtype=float)
        xerr, yerr = error_arrays(training)

        panel_fit = fit_series(training, panel, strict=False)
        if panel_fit is not None:
            first_fit = first_fit or panel_fit
            if (spec.analysis_group is None and selected_fit is None) or label == spec.analysis_group:
                selected_fit = panel_fit
            fit_color = panel.fit_color or color
            curve, = ax.plot(
                panel_fit.curve_x,
                panel_fit.curve_y,
                color=fit_color,
                linewidth=1.8 * scale,
                label=panel.fit_label.strip() or "Best fit",
            )
            curve._figurecheck_fit = (label, panel_fit)
            if panel_fit.report:
                plot_bands(ax, panel_fit.curve_x, panel_fit.curve_y, panel_fit.report.mean_band,
                           panel_fit.report.prediction_band, panel.confidence_band, panel.prediction_band)
            if panel_fit.r_squared is not None:
                ax.text(
                    0.03,
                    0.05,
                    f"R² = {panel_fit.r_squared:.4f}",
                    transform=ax.transAxes,
                    fontsize=max(font_size - 2, 6),
                    bbox={"facecolor": "white", "edgecolor": "#cbd5e1", "alpha": 0.85},
                )

        can_show_gradients = (
            spec.show_gradient_bounds
            and yerr is not None
            and spec.y_transform == "None"
            and spec.y_calc_op == "None"
        )
        if can_show_gradients:
            _draw_gradient_bounds(ax, x, y, yerr, spec, line_width, short_labels=True, xerr=xerr)

        _draw_guides(ax, x, spec)
        ax.set_title(f"{spec.group_col} = {caption}", fontsize=font_size + 1)
        ax.set_xlabel(spec.x_label, fontsize=font_size)
        ax.set_ylabel(spec.y_label, fontsize=font_size)
        ax.tick_params(labelsize=max(font_size - 1, 6))
        ax.grid(True, alpha=0.25)
        if spec.log_x:
            ax.set_xscale("log")
        if spec.log_y:
            ax.set_yscale("log")
        if spec.x_range_min is not None or spec.x_range_max is not None:
            ax.set_xlim(left=spec.x_range_min, right=spec.x_range_max)
        if spec.y_range_min is not None or spec.y_range_max is not None:
            ax.set_ylim(bottom=spec.y_range_min, top=spec.y_range_max)
        if spec.invert_y_axis:
            ax.invert_yaxis()
        if spec.show_legend and ax.get_legend_handles_labels()[0]:
            ax.legend(loc=spec.legend_location, fontsize=max(font_size - 3, 6))

    for unused_ax in axes[panel_count:]:
        unused_ax.set_visible(False)
    if spec.title:
        fig.suptitle(spec.title, fontsize=font_size + 3)
    fit_legend_width(fig)
    return fig, selected_fit if spec.analysis_group is not None else first_fit


def create_figure(df: pd.DataFrame, spec: FigureSpec, *, selected_fit: FitResult | None = None, comparison=None) -> tuple[Figure, FitResult | None]:
    """Create a Matplotlib figure from a FigureSpec."""
    if spec.graph_type in SUMMARY_CHARTS:
        return create_chart(df, spec), None
    if spec.yerr_col == "":
        spec = replace(spec, yerr_col=None)

    if spec.facet_by_group:
        if spec.plot_code:
            raise ValueError("Use one graph instead of separate group panels for custom code.")
        panel_figure = _create_group_panel_figure(df, spec)
        if panel_figure is not None:
            return panel_figure

    analysis_y_col = spec.analysis_y_col or spec.y_col
    analysis_group = spec.analysis_group
    analysis_yerr_col = spec.error_for(analysis_y_col)
    clean = clean_combined_xy(
        df,
        spec.x_col,
        analysis_y_col,
        x_cols=spec.x_cols,
        yerr_col=analysis_yerr_col,
        error_columns=spec.error_columns(analysis_y_col),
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
    if analysis_group is not None and COMBINED_GROUP_COL in clean.columns:
        clean = clean[clean[COMBINED_GROUP_COL].astype(str) == analysis_group]
    clean = _filter_visible_range(clean, spec)
    clean = included_fit_rows(clean, spec.excluded_fit_rows)
    x = clean[COMBINED_X_COL].to_numpy(dtype=float)
    y = clean[COMBINED_Y_COL].to_numpy(dtype=float)
    row_labels = clean[COMBINED_ROW_LABEL_COL].astype(str).to_numpy()
    y_series = y_series_columns(spec.y_col, spec.y_cols, analysis_y_col)
    hidden_series = set(spec.hidden_series)

    fit = selected_fit or fit_series(clean, spec, strict=False)
    scale = max(spec.scale, 0.1)
    font_size = _px_to_points(spec.font_size)
    scatter_size = 28 * scale * scale
    line_width = 1.3 * scale
    fit_line_width = 1.8 * scale
    residual_size = 20 * scale * scale

    if comparison is None:
        comparison = study(clean, spec)[0] if spec.comparison_models else []
    comparison_residuals = spec.compare_show_residuals and any("error" not in row for row in comparison)
    has_residuals = bool((spec.show_residuals and fit is not None) or comparison_residuals)
    figsize = (spec.width_px / spec.dpi, spec.height_px / spec.dpi)
    if has_residuals:
        fig = Figure(figsize=figsize, dpi=spec.dpi, constrained_layout=True)
        ax = fig.add_gridspec(2, 1, height_ratios=[3, 1], hspace=0.08).subplots()
        main_ax = ax[0]
        residual_ax = ax[1]
    else:
        fig = Figure(figsize=figsize, dpi=spec.dpi, constrained_layout=True)
        main_ax = fig.add_subplot(111)
        residual_ax = None

    plot_index = 0
    plotted_series: list[tuple[str, str, pd.DataFrame, str, str | None, FigureSpec]] = []
    for series_index, series_col in enumerate(y_series):
        if series_col not in df.columns:
            continue
        series_clean = clean_combined_xy(
            df,
            spec.x_col,
            series_col,
            x_cols=spec.x_cols,
            yerr_col=spec.error_for(series_col),
            error_columns=spec.error_columns(series_col),
            mark_gaps=spec.graph_type == "Line",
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
        series_clean = _filter_visible_range(series_clean, spec)
        grouped_by_category = bool(spec.group_col and spec.group_col in df.columns and COMBINED_GROUP_COL in series_clean.columns)
        if grouped_by_category:
            grouped_series = [
                (str(group), group_data)
                for group, group_data in series_clean.groupby(COMBINED_GROUP_COL, sort=True, dropna=False)
            ]
        else:
            label = (spec.data_label.strip() or "Data") if len(y_series) == 1 else str(series_col)
            grouped_series = [(label, series_clean)]

        for label, group_data in grouped_series:
            display_label = f"{series_col}: {label}" if grouped_by_category and len(y_series) > 1 else label
            group_key = label if grouped_by_category else None
            color = series_color(spec, series_col, group_key, display_label, plot_index)
            plot_index += 1
            if display_label in hidden_series or series_col in hidden_series:
                continue
            display_label = spec.display_series(series_col, group_key, display_label)
            series_spec = spec.for_series(series_col, group_key)
            plotted_series.append((series_col, display_label, group_data, color, group_key, series_spec))
            legend_label = display_label
            if not grouped_by_category and series_col == spec.y_col and spec.data_label.strip() not in ("", "Data"):
                legend_label = spec.data_label.strip()
            _plot_data_points(main_ax, group_data, series_spec, color, legend_label, series_col, display_label)

    if spec.table_highlight_rows:
        highlighted_rows = set(spec.table_highlight_rows)
        highlight_label_used = False
        for series_col, display_label, group_data, _color, _group, _spec in plotted_series:
            row_text = group_data[COMBINED_ROW_LABEL_COL].astype(str)
            highlighted = group_data[row_text.isin(highlighted_rows)]
            if highlighted.empty:
                continue
            highlight_artist = main_ax.scatter(
                highlighted[COMBINED_X_COL].to_numpy(dtype=float),
                highlighted[COMBINED_Y_COL].to_numpy(dtype=float),
                marker="D",
                s=max(scatter_size * 2.2, 64),
                facecolors=spec.table_highlight_color,
                edgecolors="#ffffff",
                linewidths=max(line_width, 1.1),
                label=spec.table_highlight_label if not highlight_label_used else "_nolegend_",
                zorder=6,
            )
            _attach_point_metadata(highlight_artist, highlighted, display_label, series_col)
            highlight_label_used = True

    baseline_x = x
    baseline_y = None
    baseline_observed_y = y
    residual_label = "fit" if fit is not None else "trend"
    if fit is not None:
        baseline_x = np.asarray(fit.x_sorted, dtype=float)
        baseline_y = np.asarray(fit.y_fit, dtype=float)
        baseline_observed_y = baseline_y + np.asarray(fit.residuals, dtype=float)

    if spec.show_standard_deviation_band:
        band = trend_band(baseline_x, baseline_observed_y, "residual_sd", baseline_y)
        if band is not None:
            band_x, lower, upper = band
            if not (spec.log_y and lower.min() <= 0):
                main_ax.fill_between(
                    band_x,
                    lower,
                    upper,
                    color="#4c78a8",
                    alpha=0.12,
                    label=f"{residual_label.title()} +/- 1 residual SD",
                )

    if spec.show_standard_error_band:
        band = trend_band(baseline_x, baseline_observed_y, "residual_95", baseline_y)
        if band is not None:
            band_x, lower, upper = band
            if not (spec.log_y and lower.min() <= 0):
                main_ax.fill_between(
                    band_x,
                    lower,
                    upper,
                    color="#f28e2b",
                    alpha=0.16,
                    label=f"{residual_label.title()} +/- visual 95% residual band",
                )

    can_show_gradient_bounds = (
        spec.show_gradient_bounds
        and bool(analysis_yerr_col)
        and spec.y_transform == "None"
        and spec.y_calc_op == "None"
        and COMBINED_YERR_COL in clean.columns
    )
    if can_show_gradient_bounds:
        ux, uy = error_arrays(clean)
        if uy is not None:
            _draw_gradient_bounds(main_ax, x, y, uy, spec, line_width, xerr=ux)

    if spec.highlight_outliers:
        outlier_baseline = (
            baseline_y
            if spec.outlier_baseline == "Selected fit model" and fit is not None
            else None
        )
        outlier_baseline_label = "fit" if outlier_baseline is not None else "linear trend"
        outliers = detect_xy_outliers(
            baseline_x,
            baseline_observed_y,
            spec.outlier_method,
            outlier_baseline,
            spec.outlier_iqr_multiplier,
        )
        if len(outliers.indices) > 0:
            main_ax.scatter(
                baseline_x[outliers.mask],
                baseline_observed_y[outliers.mask],
                s=max(scatter_size * 2.0, 48),
                facecolors="none",
                edgecolors=spec.outlier_color,
                linewidths=max(line_width * 1.2, 1.2),
                label=f"Suggested x-y outliers vs {outlier_baseline_label} ({spec.outlier_method})",
            )

    if spec.selected_outlier_rows:
        selected_rows = set(spec.selected_outlier_rows)
        selected_mask = np.array([row_label in selected_rows for row_label in row_labels], dtype=bool)
        if np.any(selected_mask):
            main_ax.scatter(
                x[selected_mask],
                y[selected_mask],
                s=max(scatter_size * 2.8, 72),
                facecolors="none",
                edgecolors=spec.selected_outlier_color,
                linewidths=max(line_width * 1.6, 1.8),
                label="Selected outlier",
            )

    selected_display_label = (spec.data_label.strip() or "Data") if len(y_series) == 1 else analysis_y_col
    if analysis_group is not None:
        selected_display_label = analysis_group if len(y_series) == 1 else f"{analysis_y_col}: {analysis_group}"
        selected_display_label = spec.display_series(analysis_y_col, analysis_group, selected_display_label)

    for series_col, display_label, group_data, color, group_key, series_spec in plotted_series:
        if series_spec.fit_model == "None":
            continue
        current = series_col == analysis_y_col and group_key == analysis_group
        group_data = included_fit_rows(group_data, series_spec.excluded_fit_rows)
        series_fit = fit if current else fit_series(group_data, series_spec, strict=False)
        if series_fit is None:
            continue
        if spec.other_fits is None:
            legend = _fit_label(spec, series_col, display_label, group_key is not None,
                                series_fit, analysis_y_col, selected_display_label)
            line_color = (spec.fit_color if current else "") or color
        else:
            automatic = _automatic_fit_label(series_spec, series_fit)
            legend = series_spec.fit_label.strip() or (
                automatic if len(plotted_series) == 1 else f"{display_label}: {automatic}"
            )
            line_color = series_spec.fit_color or color
        curve, = main_ax.plot(series_fit.curve_x, series_fit.curve_y, color=line_color,
                              linewidth=fit_line_width, label=legend)
        curve._figurecheck_fit = (display_label, series_fit)
        if series_spec.force_fit_point and series_spec.show_fit_point and (current or spec.other_fits is not None):
            main_ax.scatter(
                [series_spec.fit_point_x], [series_spec.fit_point_y],
                marker="X", s=max(scatter_size * 1.8, 52), color=line_color,
                edgecolors="#ffffff", linewidths=max(line_width, 1.0),
                label=f"Required fit point ({series_spec.fit_point_x:.4g}, {series_spec.fit_point_y:.4g})",
                zorder=7,
            )
        if series_fit.report and (current or spec.other_fits is not None):
            plot_bands(main_ax, series_fit.curve_x, series_fit.curve_y, series_fit.report.mean_band,
                       series_fit.report.prediction_band, series_spec.confidence_band, series_spec.prediction_band)

    _draw_guides(main_ax, x, spec)
    plot_comparison(main_ax, residual_ax, x, comparison, COLORS, spec.compare_show_lines, comparison_residuals)
    main_ax.set_title(spec.title, fontsize=font_size + 2)
    main_ax.set_xlabel("" if has_residuals else spec.x_label, fontsize=font_size)
    main_ax.set_ylabel(spec.y_label, fontsize=font_size)
    main_ax.tick_params(labelsize=max(font_size - 1, 6))
    main_ax.grid(True, alpha=0.25)
    if spec.show_legend and main_ax.get_legend_handles_labels()[0]:
        main_ax.legend(loc=spec.legend_location, fontsize=max(font_size - 2, 6))

    if spec.log_x:
        main_ax.set_xscale("log")
    if spec.log_y:
        main_ax.set_yscale("log")
    x_left = spec.x_range_min if not spec.log_x or (spec.x_range_min or 0) > 0 else None
    x_right = spec.x_range_max if not spec.log_x or (spec.x_range_max or 0) > 0 else None
    y_bottom = spec.y_range_min if not spec.log_y or (spec.y_range_min or 0) > 0 else None
    y_top = spec.y_range_max if not spec.log_y or (spec.y_range_max or 0) > 0 else None
    if x_left is not None and x_right is not None and x_left >= x_right:
        x_left = x_right = None
    if y_bottom is not None and y_top is not None and y_bottom >= y_top:
        y_bottom = y_top = None
    if x_left is not None or x_right is not None:
        main_ax.set_xlim(left=x_left, right=x_right)
    if y_bottom is not None or y_top is not None:
        main_ax.set_ylim(bottom=y_bottom, top=y_top)
    if spec.invert_y_axis:
        main_ax.invert_yaxis()

    if residual_ax is not None:
        residual_ax.axhline(0, linewidth=max(line_width * 0.8, 0.8))
        if fit is not None and not comparison_residuals:
            residual_ax.scatter(fit.x_sorted, fit.residuals, s=residual_size)
        residual_ax.set_xlabel(spec.x_label, fontsize=font_size)
        residual_ax.set_ylabel("Residual", fontsize=font_size)
        residual_ax.tick_params(labelsize=max(font_size - 1, 6))
        residual_ax.grid(True, alpha=0.25)
        if spec.log_x:
            residual_ax.set_xscale("log")
        if x_left is not None or x_right is not None:
            residual_ax.set_xlim(left=x_left, right=x_right)

    draw_plot_code(main_ax, df, x, y, spec.plot_code, analysis_y_col, spec.show_legend, spec.legend_location)
    fit_legend_width(fig)
    return fig, fit


def save_figure(fig: Figure, path: str, dpi: int = 300) -> None:
    fig.savefig(path, dpi=dpi)
