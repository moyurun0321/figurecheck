"""Category and distribution charts. The Python exporter reuses these functions."""
from __future__ import annotations

from dataclasses import dataclass
import textwrap

from matplotlib.cbook import boxplot_stats
from matplotlib.figure import Figure
from matplotlib.patches import PathPatch
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np
import pandas as pd

from figurecheck.core.data import apply_group_merge_rules, compute_axis_values
from figurecheck.core.models import BAR_CHARTS, HORIZONTAL_BARS, STACKED_CHARTS, FigureSpec
from figurecheck.core.plot_code import draw_plot_code
from figurecheck.core.legend import fit_legend_width

DEFAULT_SERIES_COLORS = (
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#9467bd",
    "#8c564b",
    "#17becf",
)


def series_color(spec: FigureSpec, column: str, group: str | None, label: str, series_index: int) -> str:
    for y, category, split, color in spec.data_colors:
        if (column, group, spec.group_col) == (y, category, split):
            return color
    configured = dict(spec.series_colors)
    if label in configured:
        return configured[label]
    if series_index == 0:
        return spec.data_color
    return DEFAULT_SERIES_COLORS[series_index % len(DEFAULT_SERIES_COLORS)]


@dataclass
class Sample:
    column: str
    group: str | None
    label: str
    name: str
    color: str
    rows: np.ndarray
    values: np.ndarray
    errors: np.ndarray | None = None
    counts: np.ndarray | None = None
    box: dict | None = None


def series_keys(df, spec):
    columns = tuple(dict.fromkeys((spec.y_col, *spec.y_cols)))
    groups = None
    if spec.group_col and spec.group_col in df:
        groups = apply_group_merge_rules(df[spec.group_col], spec.group_values, spec.group_label, spec.group_merge_rules)
    if len(columns) > 50 or (groups is not None and groups.nunique() > 50):
        raise ValueError("Choose up to 50 series or a column with fewer distinct groups.")
    keys = []
    for col in columns:
        if col not in df:
            continue
        available = [None] if groups is None else sorted(groups[df[col].notna()].unique())
        for group in available:
            label = col if len(columns) > 1 else "Data"
            if group is not None:
                label = f"{col}: {group}" if len(columns) > 1 else group
            keys.append((col, group, label))
    return groups, keys


def chart_samples(df, spec):
    """Each series uses its own finite measurements. Do not filter distributions by another column."""
    groups, keys = series_keys(df, spec)
    if len(keys) > 50:
        raise ValueError("Choose fewer columns or a category with fewer groups (up to 50 series).")
    samples = []
    bars = spec.graph_type in BAR_CHARTS
    for index, (col, group, label) in enumerate(keys):
        if label in spec.hidden_series or col in spec.hidden_series:
            continue
        values = compute_axis_values(df, col, spec.y_calc_op, spec.y_calc_col, spec.y_transform)
        values = values.to_numpy(dtype=float, na_value=np.nan)
        valid = np.isfinite(values)
        if group is not None:
            valid &= (groups == group).to_numpy(dtype=bool)
        rows = np.flatnonzero(valid)
        if not len(rows):
            continue
        if bars and len(rows) > 500:
            raise ValueError("Too many bars. Select up to 500 values in the table or use a histogram.")
        errors = None
        if bars and spec.error_for(col) in df:
            lower = spec.error_for(col)
            upper = spec.error_columns(col)[2] or lower
            errors = np.array([pd.to_numeric(df[c], errors="coerce").to_numpy(dtype=float, na_value=np.nan)[rows]
                               for c in (lower, upper)])
            if (errors < 0).any():
                raise ValueError(f"Use nonnegative error sizes for {col}.")
            errors[:, ~np.isfinite(errors).all(axis=0)] = np.nan
        name = spec.display_series(col, group, label)
        if group is None and len(keys) == 1:
            name = spec.data_label if spec.data_label and spec.data_label != "Data" else col
        color = series_color(spec, col, group, label, index)
        samples.append(Sample(col, group, label, name, color, rows, values[rows], errors))
    edges = None
    if bars and sum(len(sample.rows) for sample in samples) > 500:
        raise ValueError("Choose up to 500 bars in total. Select a smaller table range or fewer series.")
    if samples and spec.graph_type == "Histogram":
        # Sturges is bounded by sample size, even for data with a very long tail.
        pooled = np.concatenate([sample.values for sample in samples])
        bins = max(1, min(100, int(spec.histogram_bins))) if spec.histogram_bins else "sturges"
        with np.errstate(over="ignore", invalid="ignore"):
            edges = np.histogram_bin_edges(pooled, bins=bins)
        if not np.isfinite(edges).all() or not np.all(np.diff(edges) > 0):
            raise ValueError("These values are too close or too far apart for bins. Try changing units.")
        for sample in samples:
            sample.counts = np.histogram(sample.values, bins=edges)[0]
    if spec.graph_type in ("Box plot", "Violin plot"):
        for sample in samples:
            sample.box = boxplot_stats(sample.values, whis=1.5)[0]
    return samples, edges


def bar_positions(df, spec, samples):
    """Pair matching occurrences across groups, but never aggregate repeated source rows."""
    used = set(int(i) for sample in samples for i in sample.rows)
    groups, _ = series_keys(df, spec)
    ticks, slots, positions, occurrences = [], {}, {}, {}
    for i in sorted(used):
        value = df[spec.x_col].iloc[i] if spec.x_col in df and spec.x_col != spec.y_col else None
        name = str(value).strip() if pd.notna(value) else ""
        name = name or f"Row {i+1}"
        key = (name, groups.iloc[i] if groups is not None else None)
        occurrences[key] = occurrences.get(key, 0) + 1
        category = (name, occurrences[key])
        if category not in slots:
            slots[category] = len(ticks)
            ticks.append(name)
        positions[i] = slots[category]
    return ticks, positions


def _ticks(ax, labels, horizontal=False):
    width, height = ax.figure.get_size_inches()
    max_chars = max(map(len, labels), default=1)
    rotate = not horizontal and (max_chars > 10 or len(labels) > width * 1.2)
    limit = max(2, int(height * 2.2 if horizontal else width * (2.1 if rotate else 1.25)))
    every = max(1, int(np.ceil(len(labels) / limit)))
    at = np.arange(0, len(labels), every)
    max_chars = min(40, max(12, int((width if horizontal else height) * 3.5)))
    names = [textwrap.shorten(labels[i], width=max_chars, placeholder="…") if len(labels[i]) > max_chars
             else labels[i] for i in at]
    names = [name if name != "…" else labels[i][:max_chars-1] + "…" for i, name in zip(at, names)]
    if horizontal:
        ax.set_yticks(at, names)
        ax.invert_yaxis()
    else:
        ax.set_xticks(at, names, rotation=40 if rotate else 0, ha="right" if rotate else "center")


def draw_series_line(ax, kind, x, y, color, label, scale, markers, log_y, xerr, yerr, segments=None):
    """Draw a numeric series without changing the values used for fits and inspection."""
    if kind == "Area":
        # Zero is not a possible baseline on a logarithmic axis.
        floor = np.min(y[y > 0]) if log_y and np.any(y > 0) else 0
        ax.fill_between(x, floor, y, color=color, alpha=.24, linewidth=0, zorder=1)
    if kind != "Line" and (xerr is not None or yerr is not None):
        ax.errorbar(x, y, xerr=xerr, yerr=yerr, fmt="none", ecolor=color, capsize=3 * scale,
                    elinewidth=scale, zorder=2)
    if kind == "Line" and segments is not None:
        breaks = np.flatnonzero(np.diff(np.asarray(segments))) + 1
        x = np.insert(x, breaks, np.nan)
        y = np.insert(y, breaks, np.nan)
    return ax.plot(x, y, drawstyle="steps-post" if kind == "Step" else "default",
                   marker="o" if markers or len(x) == 1 else None, color=color, linewidth=1.3 * scale,
                   markersize=4 * scale, label=label)[0]


def _violin(ax, j, sample, scale):
    values = sample.values
    box = sample.box
    if np.min(values) == np.max(values):
        return ax.plot([j - .22, j + .22], [box["med"]] * 2, color=sample.color,
                       linewidth=3 * scale, solid_capstyle="round")[0]
    # Use Matplotlib's density estimate, with the same selectable outline as the other charts.
    body = ax.violinplot([values], positions=[j], widths=.8, showextrema=False)["bodies"][0]
    outline = body.get_paths()[0]
    body.remove()
    patch = ax.add_patch(PathPatch(outline, facecolor=sample.color, edgecolor=sample.color, alpha=.72))
    ax.vlines(j, box["q1"], box["q3"], color="#172a43", linewidth=4 * scale)
    ax.plot(j, box["med"], marker="o", markersize=5 * scale, color="white",
            markeredgecolor="#172a43", zorder=3)
    return patch


def draw_chart(ax, df, spec, samples, edges):
    """Render exactly the measurements used by the summary, inspector and exported script."""
    horizontal = spec.graph_type in HORIZONTAL_BARS
    size = max(6, spec.font_size * .75)
    legend = spec.show_legend and spec.show_data_legend
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(True, axis="x" if horizontal else "y", color="#c9d3df", alpha=.52, linewidth=.8)
    ax.tick_params(labelsize=max(6, size - 1))
    ax.set_title(spec.title, fontsize=size + 2, pad=12)
    ax.set_xlabel(spec.x_label, fontsize=size, labelpad=7)
    ax.set_ylabel(spec.y_label, fontsize=size, labelpad=7)
    if not samples:
        return
    if spec.graph_type in BAR_CHARTS:
        ticks, positions = bar_positions(df, spec, samples)
        stacked = spec.graph_type in STACKED_CHARTS
        width = .8 if stacked else .8 / len(samples)
        # Each category grows in both directions from zero. Missing cells add no segment.
        totals = np.zeros((2, len(ticks)))
        draw = ax.barh if horizontal else ax.bar
        for j, sample in enumerate(samples):
            slots = np.array([positions[i] for i in sample.rows])
            coords = slots if stacked else slots + (j - (len(samples) - 1) / 2) * width
            error = {"xerr" if horizontal else "yerr": sample.errors} if sample.errors is not None else {}
            if stacked:
                sides = (sample.values < 0).astype(int)
                error["left" if horizontal else "bottom"] = totals[sides, slots]
                totals[sides, slots] += sample.values
                if not np.isfinite(totals).all():
                    raise ValueError("These values are too large to stack. Try changing units.")
            bars = draw(coords, sample.values, width * .94, color=sample.color, label=sample.name,
                        error_kw={"elinewidth": 1.1 * spec.scale, "capsize": 3 * spec.scale, "ecolor": "#253143"}, **error)
            for i, (patch, row) in enumerate(zip(bars, sample.rows)):
                key = str(df.index[row])
                patch._figurecheck_y_column = sample.column
                detail = f"{ticks[positions[row]]}: {sample.values[i]:.10g}"
                if sample.errors is not None and np.isfinite(sample.errors[0, i]):
                    detail += f"  (−{sample.errors[0, i]:.6g}, +{sample.errors[1, i]:.6g})"
                if stacked and len(samples) > 1:
                    detail += f"\nStack to this segment: {totals[sides[i], slots[i]]:.10g}"
                patch._figurecheck_reading = {"kind": "bar", "title": sample.name, "detail": detail, "key": key}
                if key in spec.table_highlight_rows:
                    patch.set_edgecolor(spec.table_highlight_color)
                    patch.set_linewidth(2.5)
        _ticks(ax, ticks, horizontal)
        if len(ticks) == 1:
            (ax.set_ylim if horizontal else ax.set_xlim)(*((1.1, -1.1) if horizontal else (-1.1, 1.1)))
        (ax.axvline if horizontal else ax.axhline)(0, color="#626d7c", linewidth=.85)
    elif spec.graph_type == "Histogram":
        for sample in samples:
            heights = sample.counts
            if spec.histogram_percent:
                heights = heights * (100 / len(sample.values))
            bars = ax.bar(edges[:-1], heights, np.diff(edges), align="edge", color=sample.color,
                          alpha=.86 if len(samples) == 1 else .48, edgecolor="white" if len(samples) == 1 else sample.color,
                          linewidth=max(.6, spec.scale), label=sample.name)
            for i, patch in enumerate(bars):
                patch._figurecheck_y_column = sample.column
                right = "≤" if i == len(heights) - 1 else "<"
                count = sample.counts[i]
                patch._figurecheck_reading = {
                    "kind": "bin", "title": sample.name,
                    "detail": f"{edges[i]:.8g} ≤ value {right} {edges[i+1]:.8g}\n"
                              f"{count} of {len(sample.values)} measurements ({100 * count / len(sample.values):.3g}%)",
                }
        ax.set_xlim(float(edges[0]), float(edges[-1]))
        ax.set_ylim(bottom=0)
        if spec.histogram_percent:
            ax.yaxis.set_major_formatter(PercentFormatter(xmax=100))
        else:
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    else:
        for j, sample in enumerate(samples):
            box = sample.box
            if spec.graph_type == "Violin plot":
                patch = _violin(ax, j, sample, spec.scale)
            else:
                drawing = ax.bxp([box], positions=[j], widths=.55, patch_artist=True, manage_ticks=False,
                                 boxprops={"facecolor": sample.color, "alpha": .8},
                                 flierprops={"marker": "o", "markeredgecolor": sample.color, "markersize": 4},
                                 medianprops={"color": "#172a43", "linewidth": 2 * spec.scale})
                patch = drawing["boxes"][0]
            patch._figurecheck_y_column = sample.column
            patch._figurecheck_reading = {
                "kind": "violin" if spec.graph_type == "Violin plot" else "box", "title": sample.name,
                "detail": f"Median: {box['med']:.8g}\nMiddle 50%: {box['q1']:.8g} to {box['q3']:.8g}\n"
                          f"{len(sample.values)} measurements",
            }
        _ticks(ax, [s.name for s in samples])
        padding = 1.2 if len(samples) == 1 else .65
        ax.set_xlim(-padding, len(samples) - 1 + padding)
    if legend and spec.graph_type not in ("Box plot", "Violin plot"):
        ax.legend(loc=spec.legend_location, fontsize=max(6, size - 2), framealpha=.95)


def create_chart(df: pd.DataFrame, spec: FigureSpec, prepared=None):
    samples, edges = prepared if prepared is not None else chart_samples(df, spec)
    fig = Figure(figsize=(spec.width_px / spec.dpi, spec.height_px / spec.dpi), dpi=spec.dpi, constrained_layout=True)
    ax = fig.subplots()
    draw_chart(ax, df, spec, samples, edges)
    if spec.plot_code and samples:
        sample = samples[0]
        draw_plot_code(ax, df, np.arange(len(sample.values)), sample.values, spec.plot_code,
                       sample.column, spec.show_legend, spec.legend_location)
    fit_legend_width(fig)
    return fig
