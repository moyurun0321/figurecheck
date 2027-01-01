from __future__ import annotations

from inspect import getsource
from pathlib import Path
from textwrap import dedent

from figurecheck.core.charts import draw_series_line
from figurecheck.core.data import line_segments
from figurecheck.core.plot_code import draw_plot_code
from figurecheck.core.legend import fit_legend_width
from figurecheck.core.fitting import exponential_parameters, manual_function_python_expression
from figurecheck.core.comparison import COLORS, compare_models, plot_bands, plot_comparison, propagate_measurements
from figurecheck.core.regression import custom_solver, orthogonal_line, summarize
from figurecheck.core.statistics import GradientUncertainty, _linear_fit, gradient_uncertainty
from figurecheck.core.models import SUMMARY_CHARTS, FigureSpec, RegressionReport


def generate_matplotlib_script(
    csv_path: str | None, spec: FigureSpec, embedded_csv: str | None = None,
    row_labels: list[str] | None = None,
    recipes: list[dict] | None = None, analysis_rows: list | None = None,
) -> str:
    """Generate a reproducible Python script for the current figure."""
    yerr_line = "None" if not spec.yerr_col else repr(spec.yerr_col)
    x_cols = tuple(dict.fromkeys((spec.x_col, *spec.x_cols)))
    analysis_y_col = spec.analysis_y_col or spec.y_col
    y_cols = tuple(dict.fromkeys((spec.y_col, *spec.y_cols, analysis_y_col)))
    manual_expression = (
        manual_function_python_expression(spec.manual_function)
        if spec.fit_model == "Manual function" and spec.graph_type not in SUMMARY_CHARTS
        else "x"
    )
    guide_lines = []
    for kind, value, end, label, color in spec.guides:
        if kind == "curve":
            expression = manual_function_python_expression(value)
            guide_lines.extend([
                "guide_x = np.linspace(float(np.min(x)), float(np.max(x)), 801)",
                f"guide_y = (lambda x: {expression})(guide_x)",
                f"ax.plot(guide_x, np.broadcast_to(guide_y, guide_x.shape), linestyle='--', color={color!r}, label={label!r})",
            ])
        elif kind in ("x", "y"):
            method = "axvline" if kind == "x" else "axhline"
            guide_lines.append(f"ax.{method}({float(value)!r}, color={color!r}, linestyle='--', label={label!r})")
        else:
            method = "axvspan" if kind == "x_band" else "axhspan"
            guide_lines.append(f"ax.{method}({float(value)!r}, {float(end)!r}, color={color!r}, alpha=0.14, label={label!r})")
    guide_source = "\n        ".join(guide_lines)
    if embedded_csv is not None:
        data_loader = f"embedded_csv = {embedded_csv!r}\n        df = pd.read_csv(StringIO(embedded_csv))"
    else:
        suffix = Path(csv_path or "").suffix.lower()
        if suffix == ".xlsx":
            data_loader = f"""table_path = {csv_path!r}
        workbook = pd.read_excel(table_path, sheet_name=None)
        workbook = {{name: frame.dropna(how='all').dropna(axis=1, how='all') for name, frame in workbook.items()}}
        workbook = {{name: frame for name, frame in workbook.items() if not frame.empty}}
        if len(workbook) == 1:
            df = next(iter(workbook.values())).reset_index(drop=True)
        else:
            worksheet_col = 'Worksheet'
            existing_columns = {{str(column) for frame in workbook.values() for column in frame.columns}}
            suffix_number = 2
            while worksheet_col in existing_columns:
                worksheet_col = f'Worksheet {{suffix_number}}'
                suffix_number += 1
            df = pd.concat(
                [frame.assign(**{{worksheet_col: name}}) for name, frame in workbook.items()],
                ignore_index=True,
                sort=False,
            )
            df.insert(0, worksheet_col, df.pop(worksheet_col))"""
        elif suffix in {".tsv", ".tab"}:
            data_loader = f"table_path = {csv_path!r}\n        df = pd.read_csv(table_path, sep='\\t')"
        else:
            data_loader = f"table_path = {csv_path!r}\n        df = pd.read_csv(table_path)"
    prepare = ""
    if recipes:
        from figurecheck.core.processing import python_prelude
        prepare = python_prelude(recipes)
        if analysis_rows is not None:
            prepare += f"df = df.loc[{analysis_rows!r}].copy()"
        prepare = prepare.replace("\n", "\n        ")
    if spec.graph_type in SUMMARY_CHARTS:
        return _chart_script(spec, data_loader, row_labels, prepare)
    additional = {
        (entry.column, entry.group): dict(entry.settings)
        for entry in spec.other_fits or ()
        if entry.column in y_cols and entry.split_by == spec.group_col
        and (entry.column, entry.group) != (analysis_y_col, spec.analysis_group)
    }
    manual_expressions = "\n                    ".join(
        f"if key == {key!r}: return {manual_function_python_expression(values['manual_function'])}"
        for key, values in additional.items() if values.get("fit_model") == "Manual function"
    )
    models = {spec.fit_model, *(o.get("fit_model") for o in additional.values())}
    support = [draw_series_line] if spec.graph_type in ("Line", "Area", "Step") else []
    support.append(fit_legend_width)
    if spec.plot_code:
        support.append(draw_plot_code)
    if spec.graph_type == "Line":
        support.append(line_segments)
    if "Custom regression" in models:
        support.append(custom_solver)
    if "Exponential" in models and not spec.comparison_models:
        support.append(exponential_parameters)
    if spec.show_gradient_bounds:
        support.extend([GradientUncertainty, _linear_fit, gradient_uncertainty])
    if spec.comparison_models:
        support.extend([exponential_parameters, compare_models, plot_comparison])
    if spec.simulate_measurements:
        support.append(propagate_measurements)
    if spec.regression_method == "Orthogonal" or any(o.get("regression_method") == "Orthogonal" for o in additional.values()):
        support.append(orthogonal_line)
    show_bands = (spec.confidence_band or spec.prediction_band) and not spec.force_fit_point
    if show_bands or any(o.get("confidence_band") or o.get("prediction_band") for o in additional.values()):
        support.extend([RegressionReport, summarize, plot_bands])
    helpers = "\n\n".join(getsource(obj).strip() for obj in support).replace("\n", "\n        ")
    gradient_source = ""
    if spec.show_gradient_bounds:
        gradient_source = f"""def gradient_bound_lines(x_values, y_values, y_uncertainties, x_uncertainties=None):
            limits = gradient_uncertainty(x_values, y_values, y_uncertainties,
                                          x_uncertainties=x_uncertainties, **{spec.gradient_options()!r})
            if limits.minimum_gradient is None:
                return None
            endpoints = np.asarray([limits.x_min, limits.x_max])
            return (endpoints, limits.minimum_gradient*endpoints + limits.minimum_intercept,
                    limits.maximum_gradient*endpoints + limits.maximum_intercept,
                    limits.minimum_gradient, limits.maximum_gradient,
                    [list(limits.minimum_missed_indices), list(limits.maximum_missed_indices)], limits.acceptable)"""
    extra_analysis = []
    if spec.comparison_models:
        extra_analysis.append(f"""comparisons = compare_models(x, y, {spec.comparison_models!r}, exponential_parameters)
        plot_comparison(ax, residual_ax, x, comparisons, {COLORS!r}, {spec.compare_show_lines!r}, {spec.compare_show_residuals!r})
        for row in comparisons:
            print(row["label"], "validation RMSE", row.get("rmse", row.get("error")))""")
    if spec.simulate_measurements:
        extra_analysis.append("""samples = propagate_measurements(x, y, x_errors, y_errors)
        print("Slope and intercept, central 95%:", np.percentile(samples, [2.5, 50, 97.5], axis=0))""")
    extra_source = "\n        ".join(extra_analysis)
    return dedent(
        f'''
        from io import StringIO
        import re
        import numpy as np
        import pandas as pd
        import matplotlib.pyplot as plt
        from scipy.interpolate import BSpline
        from scipy.optimize import curve_fit
        from scipy.stats import norm, t
        from dataclasses import dataclass, replace
        import math
        {"import ast" if spec.plot_code else ""}

        {helpers}

        {data_loader}
        {f"df.index = {row_labels!r}" if row_labels is not None else ""}
        {prepare}

        x_col = {spec.x_col!r}
        y_col = {spec.y_col!r}
        analysis_y_col = {analysis_y_col!r}
        analysis_group = {spec.analysis_group!r}
        group_col = {spec.group_col!r}
        group_values = {list(spec.group_values)!r}
        group_label = {spec.group_label!r}
        group_names = {dict(spec.group_names)!r}
        group_merge_rules = {[(label, list(values)) for label, values in spec.group_merge_rules]!r}
        x_calc_op = {spec.x_calc_op!r}
        x_calc_col = {spec.x_calc_col!r}
        y_calc_op = {spec.y_calc_op!r}
        y_calc_col = {spec.y_calc_col!r}
        x_transform = {spec.x_transform!r}
        y_transform = {spec.y_transform!r}
        x_range_min = {spec.x_range_min!r}
        x_range_max = {spec.x_range_max!r}
        y_range_min = {spec.y_range_min!r}
        y_range_max = {spec.y_range_max!r}
        hidden_series = set({list(spec.hidden_series)!r})
        table_highlight_rows = set({list(spec.table_highlight_rows)!r})
        table_highlight_label = {spec.table_highlight_label!r}
        table_highlight_color = {spec.table_highlight_color!r}
        data_label = {spec.data_label.strip() or 'Data'!r}
        show_data_legend = {spec.show_data_legend!r}
        show_legend = {spec.show_legend!r}
        excluded_fit_rows = set({list(spec.excluded_fit_rows)!r})
        excluded_fit_color = {spec.excluded_fit_color!r}
        x_cols = {list(x_cols)!r}
        y_cols = {list(y_cols)!r}
        yerr_col = {yerr_line}
        series_errors = {dict(spec.series_errors)!r}
        upper_errors = {dict(spec.series_upper_errors)!r}
        upper_errors[y_col] = {spec.yerr_upper!r}
        x_error, x_plus = {spec.xerr_col!r}, {spec.xerr_upper!r}
        if yerr_col:
            series_errors[y_col] = yerr_col

        cols = list(dict.fromkeys([x_col] + x_cols + y_cols + [col for col in [x_calc_col, y_calc_col, *series_errors.values(), group_col, x_error, x_plus, *upper_errors.values()] if col]))
        data = df[cols].copy()
        for col in cols:
            if col != group_col:
                data[col] = pd.to_numeric(data[col], errors="coerce")

        column_order = [str(column) for column in df.columns]

        def x_column_for_y(selected_y_col):
            if selected_y_col not in column_order:
                return x_col
            y_position = column_order.index(selected_y_col)
            best_x_col = x_col
            best_position = -1
            for selected_x_col in x_cols:
                if selected_x_col not in column_order:
                    continue
                selected_position = column_order.index(selected_x_col)
                if selected_position < y_position and selected_position > best_position:
                    best_x_col = selected_x_col
                    best_position = selected_position
            return best_x_col

        def apply_transform(values, transform="None"):
            if transform == "sin(x)":
                return np.sin(values)
            if transform == "cos(x)":
                return np.cos(values)
            if transform == "tan(x)":
                return np.tan(values)
            if transform == "ln(x)":
                return np.log(values.where(values > 0))
            if transform == "log10(x)":
                return np.log10(values.where(values > 0))
            if transform == "e^x":
                return np.exp(values)
            if transform == "sqrt(x)":
                return np.sqrt(values.where(values >= 0))
            if transform == "x^2":
                return values**2
            if transform == "1/x":
                return 1 / values.where(values != 0)
            if transform == "abs(x)":
                return values.abs()
            return values

        def axis_values(base_col, op="None", other_col=None, transform="None"):
            values = pd.to_numeric(df[base_col], errors="coerce")
            if op == "None" or not other_col or other_col not in df.columns:
                return apply_transform(values, transform)
            other = pd.to_numeric(df[other_col], errors="coerce")
            if op == "+":
                values = values + other
            elif op == "-":
                values = values - other
            elif op == "*":
                values = values * other
            elif op == "/":
                values = values / other.where(other != 0)
            return apply_transform(values, transform)

        def clean_combined_data(selected_y_col, selected_yerr_col=None):
            selected_x_col = x_column_for_y(selected_y_col)
            if selected_x_col not in data.columns or selected_y_col not in data.columns:
                return pd.DataFrame(columns=["x", "y", "yerr", "x_source", "row_label"])
            combined = pd.DataFrame({{
                "x": axis_values(selected_x_col, x_calc_op, x_calc_col, x_transform),
                "y": axis_values(selected_y_col, y_calc_op, y_calc_col, y_transform),
                "x_source": selected_x_col,
                "row_label": data.index,
            }})
            if group_col and group_col in data.columns:
                group_text = data[group_col].astype("string").fillna("(blank)")
                for rule_label, rule_values in group_merge_rules:
                    if str(rule_label).strip() and rule_values:
                        selected_groups = set(str(value) for value in rule_values)
                        group_text = group_text.map(lambda value, label=str(rule_label).strip(), selected=selected_groups: label if str(value) in selected else str(value))
                if group_values and group_label.strip():
                    selected_groups = set(str(value) for value in group_values)
                    group_text = group_text.map(lambda value: group_label.strip() if str(value) in selected_groups else str(value))
                combined["group"] = group_text
            else:
                combined["group"] = pd.NA
            if selected_yerr_col:
                combined["yerr"] = data[selected_yerr_col]
            else:
                combined["yerr"] = np.nan
            if {spec.graph_type == "Line"!r} and combined["y"].isna().any():
                combined["segment"] = line_segments(combined, "x", "y", "group")
            combined = combined.dropna(subset=["x", "y"])
            if x_range_min is not None:
                combined = combined[combined["x"] >= x_range_min]
            if x_range_max is not None:
                combined = combined[combined["x"] <= x_range_max]
            if y_range_min is not None:
                combined = combined[combined["y"] >= y_range_min]
            if y_range_max is not None:
                combined = combined[combined["y"] <= y_range_max]
            if selected_yerr_col:
                combined = combined[combined["yerr"].isna() | (combined["yerr"] >= 0)]
            return combined.sort_values("x", kind="stable")

        def error_pair(points, low, high):
            if not low:
                return None
            values = data.loc[points.index, [low, high or low]].to_numpy(dtype=float).T
            return np.where(values >= 0, values, np.nan)

        combined_data = clean_combined_data(analysis_y_col, series_errors.get(analysis_y_col))
        if analysis_group is not None and "group" in combined_data.columns:
            combined_data = combined_data[combined_data["group"].astype(str) == analysis_group]
        combined_data = combined_data.loc[~combined_data["row_label"].astype(str).isin(excluded_fit_rows)]
        x = combined_data["x"].to_numpy(dtype=float)
        y = combined_data["y"].to_numpy(dtype=float)
        x_errors = error_pair(combined_data, x_error, x_plus)
        y_errors = error_pair(combined_data, series_errors.get(analysis_y_col), upper_errors.get(analysis_y_col))
        yerr = y_errors[0] if y_errors is not None else None
        data_color = {spec.data_color!r}
        fit_color_override = {spec.fit_color!r}
        outlier_color = {spec.outlier_color!r}
        series_color_map = {dict(spec.series_colors)!r}
        data_colors = {repr({(y, g, s): color for y, g, s, color in spec.data_colors})}
        series_colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#9467bd", "#8c564b", "#17becf"]

        def series_color(series_col, series_index, key=None):
            if key in data_colors:
                return data_colors[key]
            if series_col in series_color_map:
                return series_color_map[series_col]
            if series_index == 0:
                return data_color
            return series_colors[series_index % len(series_colors)]

        analysis_index = y_cols.index(analysis_y_col) if analysis_y_col in y_cols else 0
        fit_color = fit_color_override or series_color(analysis_y_col, analysis_index)

        scale = {spec.scale!r}
        marker_size = 4 * scale
        scatter_size = 28 * scale * scale
        line_width = 1.3 * scale
        fit_line_width = 1.8 * scale
        cap_size = 3 * scale
        dpi = {spec.dpi}

        def linear_trend(x_values, y_values):
            design = np.column_stack([x_values, np.ones_like(x_values)])
            slope, intercept = np.linalg.lstsq(design, y_values, rcond=None)[0]
            fitted = slope * x_values + intercept
            return float(slope), float(intercept), fitted

        def residual_band(x_values, y_values, spread, baseline=None):
            if len(x_values) < 3:
                return None
            if baseline is None:
                slope, intercept, fitted = linear_trend(x_values, y_values)
            else:
                fitted = baseline
            residuals = y_values - fitted
            band = float(np.std(residuals, ddof=1))
            if spread == "95":
                band *= 1.96
            order = np.argsort(x_values)
            x_sorted = x_values[order]
            trend = slope * x_sorted + intercept if baseline is None else baseline[order]
            return x_sorted, trend - band, trend + band

        {gradient_source}

        def xy_outlier_mask(x_values, y_values, method, baseline=None):
            mask = np.zeros(y_values.shape, dtype=bool)
            if len(y_values) < 4:
                return mask
            if method == "Mahalanobis 97.5%":
                xy = np.column_stack([x_values, y_values])
                centered = xy - np.mean(xy, axis=0)
                inverse_covariance = np.linalg.pinv(np.cov(xy, rowvar=False))
                distances_squared = np.einsum("ij,jk,ik->i", centered, inverse_covariance, centered)
                return distances_squared > 7.377758908227871

            if baseline is None:
                _, _, fitted = linear_trend(x_values, y_values)
            else:
                fitted = baseline
            residuals = y_values - fitted
            if method == "Cook's distance":
                n = len(x_values)
                x_centered = x_values - np.mean(x_values)
                leverage = (1.0 / n) + (x_centered**2 / (np.sum(x_centered**2) + 1e-12))
                mse = float(np.sum(residuals**2) / max(n - 2, 1))
                cooks = (residuals**2 / (2 * max(mse, 1e-12))) * (
                    leverage / np.maximum((1 - leverage) ** 2, 1e-12)
                )
                return cooks > (4.0 / n)
            if method == "Residual 3 z-score":
                residual_sd = float(np.std(residuals, ddof=1))
                if residual_sd <= 0:
                    return mask
                return np.abs(residuals / residual_sd) > 3.0

            q1, q3 = np.percentile(residuals, [25, 75])
            iqr = float(q3 - q1)
            if iqr <= 0:
                return mask
            return (residuals < q1 - 1.5 * iqr) | (residuals > q3 + 1.5 * iqr)

        draw_residuals = {bool((spec.show_residuals and spec.fit_model != "None") or (spec.compare_show_residuals and spec.comparison_models))!r}
        fig, axes = plt.subplots(2 if draw_residuals else 1, 1, height_ratios=[3, 1] if draw_residuals else None,
            figsize=({spec.width_px} / dpi, {spec.height_px} / dpi),
            dpi=dpi,
            constrained_layout=True,
        )

        ax, residual_ax = axes if draw_residuals else (axes, None)
        graph_type = {spec.graph_type!r}
        plot_index = 0
        other_options = {additional!r}
        other_series = []
        table_highlight_label_used = False
        for series_index, series_col in enumerate(y_cols):
            series_data = clean_combined_data(series_col, series_errors.get(series_col))
            if group_col and group_col in data.columns:
                grouped = [(str(group), group_data) for group, group_data in series_data.groupby("group", sort=True, dropna=False)]
            else:
                grouped = [(data_label if len(y_cols) == 1 else series_col, series_data)]
            for label, group_data in grouped:
                series_key = (series_col, label if group_col else None)
                current = series_key == (analysis_y_col, analysis_group)
                options = other_options.get(series_key, {{}})
                omit = excluded_fit_rows if current or {spec.other_fits is None!r} else options.get("excluded_fit_rows", ())
                excluded_points = group_data.loc[group_data["row_label"].astype(str).isin(omit)]
                group_data = group_data.loc[~group_data["row_label"].astype(str).isin(omit)]
                series_x = group_data["x"].to_numpy(dtype=float)
                series_y = group_data["y"].to_numpy(dtype=float)
                series_yerr = error_pair(group_data, series_errors.get(series_col), upper_errors.get(series_col))
                series_xerr = error_pair(group_data, x_error, x_plus)
                display_label = f"{{series_col}}: {{label}}" if group_col and len(y_cols) > 1 else label
                color = series_color(display_label, plot_index, (*series_key, group_col))
                plot_index += 1
                if display_label in hidden_series or series_col in hidden_series:
                    continue
                if group_col and label in group_names:
                    display_label = (series_col + ": " if len(y_cols) > 1 else "") + group_names[label]
                if current:
                    fit_color = fit_color_override or color
                elif options.get("fit_model", "None") != "None":
                    other_series.append((series_key, group_data, color, display_label, options))
                legend_label = display_label if show_data_legend else "_nolegend_"
                if show_data_legend and not group_col and series_col == y_col and data_label != "Data":
                    legend_label = data_label
                if not excluded_points.empty:
                    excluded_label = "Excluded from fit" if "Excluded from fit" not in ax.get_legend_handles_labels()[1] else "_nolegend_"
                    ax.scatter(excluded_points["x"], excluded_points["y"], color=excluded_fit_color,
                               marker="x", s=40 * scale**2, label=excluded_label, zorder=5)
                if graph_type in ("Line", "Area", "Step"):
                    draw_series_line(ax, graph_type, series_x, series_y, color, legend_label, scale,
                                     {spec.show_line_markers!r}, {spec.log_y!r}, series_xerr, series_yerr,
                                     group_data.get("segment"))
                elif graph_type == "Error bar" and (series_yerr is not None or series_xerr is not None):
                    ax.errorbar(series_x, series_y, xerr=series_xerr, yerr=series_yerr, fmt="o", color=color, ecolor=color, capsize=cap_size, markersize=marker_size, label=legend_label)
                else:
                    ax.scatter(series_x, series_y, color=color, s=scatter_size, label=legend_label)
                highlighted = group_data[
                    group_data["row_label"].astype(str).isin(table_highlight_rows)
                ]
                if not highlighted.empty:
                    ax.scatter(
                        highlighted["x"].to_numpy(dtype=float),
                        highlighted["y"].to_numpy(dtype=float),
                        marker="D",
                        s=max(scatter_size * 2.2, 64),
                        facecolors=table_highlight_color,
                        edgecolors="#ffffff",
                        linewidths=max(line_width, 1.1),
                        label=table_highlight_label if not table_highlight_label_used else "_nolegend_",
                        zorder=6,
                    )
                    table_highlight_label_used = True

        # Calculate other visible curves first; leave the selected fit in scope for diagnostics.
        for key, points, series_ink, display, options in other_series + [
                ((analysis_y_col, analysis_group), combined_data, fit_color, "", None)]:
            x = points["x"].to_numpy(dtype=float)
            y = points["y"].to_numpy(dtype=float)
            x_errors = error_pair(points, x_error, x_plus)
            y_errors = error_pair(points, series_errors.get(key[0]), upper_errors.get(key[0]))
            yerr = y_errors[0] if y_errors is not None else None
            if options is None:
                fit_color = series_ink
                fit_model = {spec.fit_model!r}
                fit_label = {spec.fit_label.strip()!r}
                force_fit_point = {spec.force_fit_point!r}
                fit_point_x = {spec.fit_point_x!r}
                fit_point_y = {spec.fit_point_y!r}
                force_fit_slope = {bool(spec.force_fit_point and spec.force_fit_slope)!r}
                fit_slope = {spec.fit_slope!r}
                show_fit_point = {spec.show_fit_point!r}
                polynomial_degree = {spec.polynomial_degree}
                boundary_text = {spec.spline_boundaries!r}
                method = {spec.regression_method!r}
                custom_config = {spec.custom_regression!r}
                mean_band, prediction_band = {spec.confidence_band!r}, {spec.prediction_band!r}
            else:
                fit_model = options["fit_model"]
                fit_label = options.get("fit_label") or display + ": " + fit_model
                fit_color = options.get("fit_color") or series_ink
                force_fit_point = options.get("force_fit_point", False)
                fit_point_x, fit_point_y = options.get("fit_point_x", 0), options.get("fit_point_y", 0)
                force_fit_slope = force_fit_point and options.get("force_fit_slope", False)
                fit_slope = options.get("fit_slope", 0)
                show_fit_point = options.get("show_fit_point", True)
                polynomial_degree = options.get("polynomial_degree", 2)
                boundary_text = options.get("spline_boundaries", "")
                method = options.get("regression_method", "Ordinary")
                custom_config = options.get("custom_regression", "")
                mean_band = options.get("confidence_band", False)
                prediction_band = options.get("prediction_band", False)
            draw_bands = (mean_band or prediction_band) and not force_fit_point
            if not len(x):
                if options is not None:
                    continue
                raise ValueError("The selected series has no points in this range.")
            baseline_y = None
            residual_label = "Trend"
            curve_x = np.linspace(float(np.min(x)), float(np.max(x)), max(400, min(1200, len(x) * 30)))
            if force_fit_point:
                curve_x = np.linspace(
                    min(float(np.min(x)), fit_point_x),
                    max(float(np.max(x)), fit_point_x),
                    max(400, min(1200, len(x) * 30)),
                )

            def constrained_lstsq(design, values, constraint_row, constraint_value):
                constraints = np.atleast_2d(np.asarray(constraint_row, dtype=float))
                targets = np.atleast_1d(np.asarray(constraint_value, dtype=float))
                particular, *_ = np.linalg.lstsq(constraints, targets, rcond=None)
                _, singular_values, vh = np.linalg.svd(constraints, full_matrices=True)
                tolerance = np.finfo(float).eps * max(constraints.shape) * singular_values[0]
                rank = int(np.sum(singular_values > tolerance))
                null_basis = vh[rank:].T
                if null_basis.shape[1]:
                    reduced, *_ = np.linalg.lstsq(
                        np.asarray(design) @ null_basis,
                        np.asarray(values) - np.asarray(design) @ particular,
                        rcond=None,
                    )
                    result = particular + null_basis @ reduced
                else:
                    result = particular
                correction, *_ = np.linalg.lstsq(
                    constraints, targets - constraints @ result, rcond=None
                )
                return result + correction

            weighted = method == "Weighted" and fit_model in ("Linear", "Polynomial", "Custom regression")
            if weighted and (yerr is None or np.any(yerr <= 0) or not np.isfinite(yerr).all() or force_fit_point):
                raise ValueError("Weighted fits need positive, known Y uncertainties and no forced point.")
            orthogonal = method == "Orthogonal" and fit_model == "Linear"
            if (weighted or orthogonal) and (y_errors is None or not np.array_equal(y_errors[0], y_errors[1])):
                raise ValueError("Use symmetric Y errors for weighting.")
            weights = 1 / yerr if weighted else None
            if fit_model == "Custom regression":
                solution = custom_solver(x, y, curve_x, custom_config, yerr if weighted else None)
                baseline_y = solution["fitted"]
                params = solution["params"]
                ax.plot(curve_x, solution["curve"], color=fit_color, linewidth=fit_line_width, label=fit_label or solution["expression"])
            elif fit_model == "Linear":
                if orthogonal:
                    if x_errors is None or not np.array_equal(x_errors[0], x_errors[1]) or force_fit_point:
                        raise ValueError("Orthogonal regression requires symmetric X errors and no forced point.")
                    m, b, corrected, effective = orthogonal_line(x, y, x_errors[0], yerr)
                elif force_fit_point:
                    constraint_rows = [[fit_point_x, 1.0]]
                    constraint_values = [fit_point_y]
                    if force_fit_slope:
                        constraint_rows.append([1.0, 0.0])
                        constraint_values.append(fit_slope)
                    m, b = constrained_lstsq(
                        np.column_stack((x, np.ones_like(x))), y,
                        constraint_rows, constraint_values
                    )
                else:
                    m, b = np.polyfit(x, y, 1, w=weights)
                y_fit = m * x + b
                baseline_y = y_fit
                residual_label = "Fit"
                ax.plot(curve_x, m * curve_x + b, color=fit_color, linewidth=fit_line_width, label=fit_label or f"y = {{m:.4g}}x {{'-' if b < 0 else '+'}} {{abs(b):.4g}}")
            elif fit_model == "Polynomial":
                degree = max(2, min(polynomial_degree, len(x) - 1))
                if force_fit_point:
                    center = float((np.min(x) + np.max(x)) / 2)
                    x_scale = float((np.max(x) - np.min(x)) / 2) or 1.0
                    normalized_x = (x - center) / x_scale
                    normalized_point = (fit_point_x - center) / x_scale
                    constraint_rows = [np.vander(np.asarray([normalized_point]), degree + 1)[0]]
                    constraint_values = [fit_point_y]
                    if force_fit_slope:
                        powers = np.arange(degree, -1, -1)
                        constraint_rows.append(np.where(
                            powers > 0,
                            powers * normalized_point ** np.maximum(powers - 1, 0) / x_scale,
                            0.0,
                        ))
                        constraint_values.append(fit_slope)
                    normalized_coeffs = constrained_lstsq(
                        np.vander(normalized_x, degree + 1),
                        y,
                        np.vstack(constraint_rows),
                        np.asarray(constraint_values),
                    )
                    normalized_polynomial = np.polynomial.Polynomial(normalized_coeffs[::-1])
                    x_transform = np.polynomial.Polynomial([-center / x_scale, 1.0 / x_scale])
                    coeffs = np.asarray(normalized_polynomial(x_transform).coef[::-1], dtype=float)
                else:
                    coeffs = np.polyfit(x, y, degree, w=weights)
                y_fit = np.polyval(coeffs, x)
                baseline_y = y_fit
                residual_label = "Fit"
                ax.plot(curve_x, np.polyval(coeffs, curve_x), color=fit_color, linewidth=fit_line_width, label=fit_label or f"Polynomial degree {{degree}}")
            elif fit_model == "Exponential":
                def exponential(x, a, b, c):
                    return a * np.exp(b * x) + c
                params = exponential_parameters(x, y, (fit_point_x, fit_point_y) if force_fit_point else None)
                baseline_y = exponential(x, *params)
                residual_label = "Fit"
                ax.plot(curve_x, exponential(curve_x, *params), color=fit_color, linewidth=fit_line_width, label=fit_label or "Exponential fit")
            elif fit_model == "Logarithmic" and np.all(x > 0):
                def logarithmic(x, a, b):
                    return a * np.log(x) + b
                if force_fit_point:
                    if fit_point_x <= 0:
                        raise ValueError("A logarithmic fit requires a positive required X value")
                    params = constrained_lstsq(
                        np.column_stack((np.log(x), np.ones_like(x))),
                        y,
                        [np.log(fit_point_x), 1.0],
                        fit_point_y,
                    )
                else:
                    params, _ = curve_fit(logarithmic, x, y, p0=(1.0, float(np.mean(y))), maxfev=20000)
                baseline_y = logarithmic(x, *params)
                residual_label = "Fit"
                ax.plot(curve_x, logarithmic(curve_x, *params), color=fit_color, linewidth=fit_line_width, label=fit_label or "Logarithmic fit")
            elif fit_model == "Log-log linear" and np.all(x > 0) and np.all(y > 0):
                log_x = np.log10(x)
                log_y = np.log10(y)
                design = np.column_stack((log_x, np.ones_like(log_x)))
                if force_fit_point:
                    if fit_point_x <= 0 or fit_point_y <= 0:
                        raise ValueError("A log-log linear fit requires positive required X and Y values")
                    m, c = constrained_lstsq(
                        design,
                        log_y,
                        [np.log10(fit_point_x), 1.0],
                        np.log10(fit_point_y),
                    )
                else:
                    m, c = np.linalg.lstsq(design, log_y, rcond=None)[0]
                baseline_y = np.power(10.0, c) * np.power(x, m)
                residual_label = "Fit"
                ax.plot(
                    curve_x,
                    np.power(10.0, c) * np.power(curve_x, m),
                    color=fit_color,
                    linewidth=fit_line_width,
                    label=fit_label or f"log₁₀(y) = {{m:.4g}} log₁₀(x) + {{c:.4g}}",
                )
            elif fit_model == "Power" and np.all(x > 0):
                def power(x, a, b, c):
                    return a * np.power(x, b) + c
                p0 = (float(np.max(y) - np.min(y)) or 1.0, 1.0, float(np.min(y)))
                if force_fit_point:
                    if fit_point_x <= 0:
                        raise ValueError("A power fit requires a positive required X value")
                    def constrained_power(x, a, b):
                        return a * (np.power(x, b) - fit_point_x**b) + fit_point_y
                    fitted, _ = curve_fit(constrained_power, x, y, p0=p0[:2], maxfev=20000)
                    a, b = fitted
                    params = np.asarray([a, b, fit_point_y - a * fit_point_x**b])
                else:
                    params, _ = curve_fit(power, x, y, p0=p0, maxfev=20000)
                baseline_y = power(x, *params)
                residual_label = "Fit"
                ax.plot(curve_x, power(curve_x, *params), color=fit_color, linewidth=fit_line_width, label=fit_label or "Power fit")
            elif fit_model == "Gaussian":
                def gaussian(x, a, mu, sigma, c):
                    sigma = max(abs(float(sigma)), 1e-9)
                    return a * np.exp(-0.5 * ((x - mu) / sigma) ** 2) + c
                p0 = (
                    float(np.max(y) - np.min(y)) or 1.0,
                    float(x[int(np.argmax(y))]),
                    (float(np.max(x) - np.min(x)) or 1.0) / 4,
                    float(np.min(y)),
                )
                if force_fit_point:
                    def constrained_gaussian(x, a, mu, sigma):
                        sigma = max(abs(float(sigma)), 1e-9)
                        profile = np.exp(-0.5 * ((x - mu) / sigma) ** 2)
                        required_profile = np.exp(-0.5 * ((fit_point_x - mu) / sigma) ** 2)
                        return a * (profile - required_profile) + fit_point_y
                    fitted, _ = curve_fit(constrained_gaussian, x, y, p0=p0[:3], maxfev=20000)
                    a, mu, sigma = fitted
                    required_profile = np.exp(-0.5 * ((fit_point_x - mu) / max(abs(float(sigma)), 1e-9)) ** 2)
                    params = np.asarray([a, mu, sigma, fit_point_y - a * required_profile])
                else:
                    params, _ = curve_fit(gaussian, x, y, p0=p0, maxfev=20000)
                baseline_y = gaussian(x, *params)
                residual_label = "Fit"
                ax.plot(curve_x, gaussian(curve_x, *params), color=fit_color, linewidth=fit_line_width, label=fit_label or "Gaussian fit")
            elif fit_model == "Sine":
                def sine(x, a, f, phi, c):
                    return a * np.sin(2 * np.pi * f * x + phi) + c
                p0 = ((float(np.max(y) - np.min(y)) / 2) or 1.0, 1.0 / (float(np.max(x) - np.min(x)) or 1.0), 0.0, float(np.mean(y)))
                if force_fit_point:
                    def constrained_sine(x, a, frequency, phase):
                        profile = np.sin(2 * np.pi * frequency * x + phase)
                        required_profile = np.sin(2 * np.pi * frequency * fit_point_x + phase)
                        return a * (profile - required_profile) + fit_point_y
                    fitted, _ = curve_fit(constrained_sine, x, y, p0=p0[:3], maxfev=20000)
                    a, frequency, phase = fitted
                    offset = fit_point_y - a * np.sin(2 * np.pi * frequency * fit_point_x + phase)
                    params = np.asarray([a, frequency, phase, offset])
                else:
                    params, _ = curve_fit(sine, x, y, p0=p0, maxfev=20000)
                baseline_y = sine(x, *params)
                residual_label = "Fit"
                ax.plot(curve_x, sine(curve_x, *params), color=fit_color, linewidth=fit_line_width, label=fit_label or "Sine fit")
            elif fit_model == "Fourier":
                def fourier_design_matrix(x, terms, origin, span):
                    phase = 2 * np.pi * (x - origin) / span
                    columns = [np.ones_like(x)]
                    for term in range(1, terms + 1):
                        columns.append(np.sin(term * phase))
                        columns.append(np.cos(term * phase))
                    return np.column_stack(columns)
                terms = max(1, min(polynomial_degree, (len(x) - 2) // 2))
                origin = float(np.min(x))
                span = float(np.max(x) - np.min(x)) or 1.0
                design = fourier_design_matrix(x, terms, origin, span)
                if force_fit_point:
                    constraint_rows = [fourier_design_matrix(
                        np.asarray([fit_point_x]), terms, origin, span
                    )[0]]
                    constraint_values = [fit_point_y]
                    if force_fit_slope:
                        omega = 2.0 * np.pi / span
                        phase = omega * (fit_point_x - origin)
                        derivative_row = [0.0]
                        for term in range(1, terms + 1):
                            derivative_row.extend([
                                term * omega * np.cos(term * phase),
                                -term * omega * np.sin(term * phase),
                            ])
                        constraint_rows.append(np.asarray(derivative_row))
                        constraint_values.append(fit_slope)
                    params = constrained_lstsq(
                        design, y, np.vstack(constraint_rows), np.asarray(constraint_values)
                    )
                else:
                    params, *_ = np.linalg.lstsq(design, y, rcond=None)
                baseline_y = design @ params
                residual_label = "Fit"
                ax.plot(curve_x, fourier_design_matrix(curve_x, terms, origin, span) @ params, color=fit_color, linewidth=fit_line_width, label=fit_label or f"Fourier series ({{terms}} terms)")
            elif fit_model == "Cubic spline":
                unique_x, inverse = np.unique(x, return_inverse=True)
                unique_y = np.bincount(inverse, weights=y) / np.bincount(inverse)
                boundary_text = boundary_text.strip()
                if boundary_text:
                    boundaries = [float(value) for value in re.split(r"[,;\\s]+", boundary_text) if value]
                else:
                    segment_count = min(4, max(1, len(unique_x) // 4))
                    positions = np.linspace(0, len(unique_x) - 1, segment_count + 1)
                    boundaries = list(dict.fromkeys(float(unique_x[int(round(position))]) for position in positions))
                start, end = boundaries[0], boundaries[-1]
                selected = (unique_x >= start) & (unique_x <= end)
                x = unique_x[selected]
                y = unique_y[selected]
                interior = list(boundaries[1:-1])
                for region_index, (left, right) in enumerate(zip(boundaries, boundaries[1:])):
                    include_right = region_index == len(boundaries) - 2
                    region_x = x[(x >= left) & ((x <= right) if include_right else (x < right))]
                    support_count = min(4, max(0, (len(region_x) - 2) // 2))
                    if support_count:
                        positions = np.linspace(0, len(region_x) - 1, support_count + 2)[1:-1]
                        interior.extend(float(region_x[int(round(position))]) for position in positions)
                interior = sorted({{value for value in interior if start < value < end}})
                knots = np.asarray([start] * 4 + interior + [end] * 4, dtype=float)
                coefficient_count = len(knots) - 4
                if len(x) < coefficient_count:
                    raise ValueError("Too many spline regions for the available data points")
                basis_coefficients = np.eye(coefficient_count)
                design = np.column_stack([
                    BSpline(knots, basis_coefficients[index], 3)(x)
                    for index in range(coefficient_count)
                ])
                region_indices = np.searchsorted(np.asarray(boundaries[1:-1]), x, side="right")
                region_counts = np.bincount(region_indices, minlength=len(boundaries) - 1)
                weights = 1.0 / np.sqrt(region_counts[region_indices])
                weights /= np.sqrt(float(np.mean(weights ** 2)))
                weighted_design = design * weights[:, np.newaxis]
                weighted_y = y * weights
                if force_fit_point:
                    if not start <= fit_point_x <= end:
                        raise ValueError("The required point must be inside the cubic spline span")
                    constraint_rows = [np.asarray([
                        BSpline(knots, basis_coefficients[index], 3)(fit_point_x)
                        for index in range(coefficient_count)
                    ])]
                    constraint_values = [fit_point_y]
                    if force_fit_slope:
                        constraint_rows.append(np.asarray([
                            BSpline(knots, basis_coefficients[index], 3)(fit_point_x, nu=1)
                            for index in range(coefficient_count)
                        ]))
                        constraint_values.append(fit_slope)
                    coefficients = constrained_lstsq(
                        weighted_design, weighted_y,
                        np.vstack(constraint_rows), np.asarray(constraint_values)
                    )
                else:
                    coefficients, *_ = np.linalg.lstsq(weighted_design, weighted_y, rcond=None)
                spline = BSpline(knots, coefficients, 3)
                baseline_y = spline(x)
                curve_x = np.linspace(start, end, max(400, min(1200, len(x) * 40)))
                residual_label = "Fit"
                ax.plot(curve_x, spline(curve_x), color=fit_color, linewidth=fit_line_width, label=fit_label or f"Cubic B-spline ({{len(boundaries) - 1}} regions)")
            elif fit_model == "Manual function":
                def manual_fitted_y(x):
                    {manual_expressions}
                    return {manual_expression}
                if force_fit_point and not np.isclose(
                    float(np.asarray(manual_fitted_y(np.asarray([fit_point_x])))[0]),
                    fit_point_y,
                    rtol=0.0,
                    atol=1e-9 * max(1.0, abs(fit_point_y)),
                ):
                    raise ValueError("The manual function does not pass through the required point")
                baseline_y = np.broadcast_to(manual_fitted_y(x), x.shape).astype(float)
                residual_label = "Function"
                ax.plot(curve_x, np.broadcast_to(manual_fitted_y(curve_x), curve_x.shape), color=fit_color, linewidth=fit_line_width, label=fit_label or {('y = ' + spec.manual_function.strip())!r})

            if force_fit_point and show_fit_point and baseline_y is not None:
                ax.scatter(
                    [fit_point_x],
                    [fit_point_y],
                    marker="X",
                    s=max(scatter_size * 1.8, 52),
                    color=fit_color,
                    edgecolors="#ffffff",
                    linewidths=max(line_width, 1.0),
                    label=f"Required fit point ({{fit_point_x:.4g}}, {{fit_point_y:.4g}})",
                    zorder=7,
                )
            if draw_bands and baseline_y is not None and fit_model in ("Linear", "Polynomial", "Custom regression"):
                if fit_model == "Custom regression":
                    band_fit = solution
                else:
                    terms = np.array([m, b]) if fit_model == "Linear" else coeffs
                    count = len(terms)
                    band_fit = dict(names=[str(i) for i in range(count)], params=terms,
                                    free=range(count), design=np.vander(corrected if orthogonal else x, count),
                                    grid=np.vander(curve_x, count), curve=np.polyval(terms, curve_x))
                if len(band_fit["params"]) <= 21:
                    report = summarize(y, baseline_y, band_fit, sigma=effective if orthogonal else yerr if weighted else None)
                    plot_bands(ax, curve_x, band_fit["curve"], report.mean_band, report.prediction_band,
                               mean_band, prediction_band)

        if {spec.show_standard_deviation_band!r}:
            band = residual_band(x, y, "sd", baseline_y)
            if band is not None:
                band_x, lower, upper = band
                ax.fill_between(
                    band_x,
                    lower,
                    upper,
                    color="#4c78a8",
                    alpha=0.12,
                    label=f"{{residual_label}} +/- 1 residual SD",
                )

        if {spec.show_standard_error_band!r}:
            band = residual_band(x, y, "95", baseline_y)
            if band is not None:
                band_x, lower, upper = band
                ax.fill_between(
                    band_x,
                    lower,
                    upper,
                    color="#f28e2b",
                    alpha=0.16,
                    label=f"{{residual_label}} +/- visual 95% residual band",
                )

        if {(
            spec.show_gradient_bounds
            and bool(spec.error_for(analysis_y_col))
            and spec.y_transform == "None"
            and spec.y_calc_op == "None"
        )!r} and yerr is not None:
            gradient_lines = gradient_bound_lines(x, y, y_errors, x_errors)
            if gradient_lines is not None:
                gradient_x, minimum_y, maximum_y, minimum_gradient, maximum_gradient, missed, acceptable = gradient_lines
                endpoints_are_valid = (
                    not ({spec.log_x!r} and np.any(gradient_x <= 0))
                    and not ({spec.log_y!r} and (np.any(minimum_y <= 0) or np.any(maximum_y <= 0)))
                )
                if endpoints_are_valid:
                    gradient_width = max(line_width * 1.35, 1.5)
                    ax.plot(
                        gradient_x,
                        minimum_y,
                        color="#7c3aed",
                        linestyle="-.",
                        linewidth=gradient_width,
                        label=f"Minimum gradient (m_min = {{minimum_gradient:.4g}})",
                        zorder=4,
                    )
                    ax.plot(
                        gradient_x,
                        maximum_y,
                        color="#d97706",
                        linestyle="--",
                        linewidth=gradient_width,
                        label=f"Maximum gradient (m_max = {{maximum_gradient:.4g}})",
                        zorder=4,
                    )
                    for indices, color, marker in zip(missed, ["#7c3aed", "#d97706"], ["s", "D"]):
                        if len(indices):
                            ax.scatter(x[indices], y[indices], facecolors="none", edgecolors=color,
                                       marker=marker, s=95, linewidths=1.5, zorder=6,
                                       label="_nolegend_")
                    if not acceptable:
                        ax.text(0.02, 0.02, "Manual limits are not acceptable; uncertainty unavailable.",
                                transform=ax.transAxes, fontsize=9, color="#9a3412")
                else:
                    ax.text(0.02, 0.02, "Gradient limits cross zero; use linear axes to view them.",
                            transform=ax.transAxes, fontsize=9, color="#9a3412")
            else:
                ax.text(0.02, 0.02, "No acceptable automatic gradient limits. Check all included error bars.",
                        transform=ax.transAxes, fontsize=9, color="#9a3412")

        if {spec.highlight_outliers!r}:
            outlier_method = {spec.outlier_method!r}
            outlier_baseline = baseline_y if {spec.outlier_baseline == "Selected fit model"!r} else None
            outlier_baseline_label = "fit" if outlier_baseline is not None else "linear trend"
            outlier_mask = xy_outlier_mask(x, y, outlier_method, outlier_baseline)
            if np.any(outlier_mask):
                ax.scatter(
                    x[outlier_mask],
                    y[outlier_mask],
                    s=max(scatter_size * 2.0, 48),
                    facecolors="none",
                    edgecolors=outlier_color,
                    linewidths=max(line_width * 1.2, 1.2),
                    label=f"Suggested x-y outliers vs {{outlier_baseline_label}} ({{outlier_method}})",
                )

        {guide_source}
        {extra_source}
        if residual_ax is not None:
            if baseline_y is not None and not {bool(spec.compare_show_residuals and spec.comparison_models)!r}:
                residual_ax.scatter(x, y - baseline_y, s=20*scale**2)
            residual_ax.axhline(0, linewidth=1)
            residual_ax.grid(True, alpha=.25)
            residual_ax.set_xlabel({spec.x_label!r})
            residual_ax.set_ylabel("Residual")
            if {spec.log_x!r}:
                residual_ax.set_xscale("log")
            if x_range_min is not None or x_range_max is not None:
                residual_ax.set_xlim(left=x_range_min, right=x_range_max)
        font_size = {spec.font_size} * 72 / 96
        ax.set_title({spec.title!r}, fontsize=font_size + 2)
        ax.set_xlabel("" if draw_residuals else {spec.x_label!r}, fontsize=font_size)
        ax.set_ylabel({spec.y_label!r}, fontsize=font_size)
        ax.tick_params(labelsize=max(font_size - 1, 6))
        ax.grid(True, alpha=0.25)
        if show_legend and ax.get_legend_handles_labels()[0]:
            ax.legend(loc={spec.legend_location!r}, fontsize=max(font_size - 2, 6))
        {"ax.set_xscale('log')" if spec.log_x else ""}
        {"ax.set_yscale('log')" if spec.log_y else ""}
        if x_range_min is not None or x_range_max is not None:
            ax.set_xlim(left=x_range_min, right=x_range_max)
        if y_range_min is not None or y_range_max is not None:
            ax.set_ylim(bottom=y_range_min, top=y_range_max)
        {"ax.invert_yaxis()" if spec.invert_y_axis else ""}
        {f"draw_plot_code(ax, df, combined_data['x'].to_numpy(dtype=float), combined_data['y'].to_numpy(dtype=float), {spec.plot_code!r}, analysis_y_col, show_legend, {spec.legend_location!r})" if spec.plot_code else ""}
        fit_legend_width(fig)
        plt.show()
        '''
    ).strip() + "\n"

def _chart_script(spec, data_loader, row_labels, prepare):
    """Keep bins, grouping, error sizes and rendering identical without importing FigureCheck."""
    from figurecheck.core import charts, data

    functions = (data.apply_axis_transform, data.compute_axis_values, data.apply_group_merge_rules,
                 charts.series_color, charts.Sample, charts.series_keys, charts.chart_samples,
                 charts.bar_positions, charts._ticks, charts._violin, charts.draw_chart, fit_legend_width)
    if spec.plot_code:
        functions += (draw_plot_code,)
    settings = {key: getattr(spec, key) for key in (
        "graph_type", "x_col", "y_col", "y_cols", "group_col", "group_label", "group_values", "group_merge_rules", "group_names",
        "y_transform", "y_calc_col", "y_calc_op", "yerr_col", "yerr_upper", "series_errors", "series_upper_errors",
        "data_label", "data_color", "data_colors", "series_colors", "hidden_series", "histogram_bins",
        "histogram_percent", "x_label", "y_label", "title", "show_legend", "show_data_legend", "legend_location",
        "scale", "font_size", "table_highlight_rows", "table_highlight_color",
    )}
    # The script only uses the Y uncertainty fields.
    settings.update(xerr_col=None, xerr_upper=None)
    header = dedent(f"""
        from __future__ import annotations
        from dataclasses import dataclass
        from io import StringIO
        from types import SimpleNamespace
        import math
        import textwrap
        {"import ast, re" if spec.plot_code else ""}
        import matplotlib.pyplot as plt
        from matplotlib.cbook import boxplot_stats
        from matplotlib.patches import PathPatch
        from matplotlib.ticker import MaxNLocator, PercentFormatter
        import numpy as np
        import pandas as pd

        {data_loader}
        {f"df.index = {row_labels!r}" if row_labels is not None else ""}
        {prepare}

        BAR_CHARTS = {charts.BAR_CHARTS!r}
        STACKED_CHARTS = {charts.STACKED_CHARTS!r}
        HORIZONTAL_BARS = {charts.HORIZONTAL_BARS!r}
        DEFAULT_SERIES_COLORS = {charts.DEFAULT_SERIES_COLORS!r}
        AXIS_OPERATIONS = {data.AXIS_OPERATIONS!r}
        AXIS_TRANSFORMS = {data.AXIS_TRANSFORMS!r}

        class FigureSpec(SimpleNamespace):
    """).lstrip()
    methods = "\n".join(map(getsource, (FigureSpec.error_columns, FigureSpec.error_for, FigureSpec.display_series)))
    run = dedent(f"""
        spec = FigureSpec(**{settings!r})
        samples, edges = chart_samples(df, spec)
        fig, ax = plt.subplots(figsize=({spec.width_px / spec.dpi!r}, {spec.height_px / spec.dpi!r}),
                               dpi={spec.dpi!r}, constrained_layout=True)
        draw_chart(ax, df, spec, samples, edges)
        {f"if samples: draw_plot_code(ax, df, np.arange(len(samples[0].values)), samples[0].values, {spec.plot_code!r}, samples[0].column, spec.show_legend, spec.legend_location)" if spec.plot_code else ""}
        fit_legend_width(fig)
        plt.show()
    """)
    return header + methods + "\n\n" + "\n\n".join(map(getsource, functions)) + "\n" + run
