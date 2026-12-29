"""Labels and descriptive statistics for category and distribution plots."""
from __future__ import annotations

import csv
from html import escape
from io import StringIO

import numpy as np

from figurecheck import __build_timestamp__, __version__
from figurecheck.core.charts import chart_samples
from figurecheck.core.models import BAR_CHARTS, DISTRIBUTIONS, HORIZONTAL_BARS, STACKED_CHARTS


def layout(kind):
    if kind in BAR_CHARTS:
        return "bars"
    return "distribution" if kind in DISTRIBUTIONS else "xy"


def labels(kind, x, y, percent=False):
    if kind == "Histogram":
        return f"Distribution of {y}", y, "Percent" if percent else "Count"
    if kind in ("Box plot", "Violin plot"):
        return f"Distribution of {y}", "", y
    if kind in BAR_CHARTS:
        if x == y:
            x = "Row"
        return f"{y} by {x}", *((y, x) if kind in HORIZONTAL_BARS else (x, y))
    return None


def _metrics(sample):
    values = sample.values
    low, q1, median, q3, high = np.percentile(values, [0, 25, 50, 75, 100])
    return {"Count": len(values), "Mean": np.mean(values), "Median": median,
            "Minimum": low, "Maximum": high, "Lower quartile": q1, "Upper quartile": q3,
            "Sample SD": np.std(values, ddof=1) if len(values) > 1 else None}


def overview(prepared, spec, *, compact=False):
    samples, edges = prepared
    if not samples:
        return '<p class="note">Choose a visible series with numeric measurements.</p>'
    summary = []
    if edges is not None:
        summary.append(f"<p><b>{len(edges)-1} equal intervals</b> from {edges[0]:.6g} to {edges[-1]:.6g}.</p>"
                       '<p class="note">Each bar counts values in one interval. The final interval includes '
                       'the upper endpoint. Percentages use the total for each series.</p>')
    elif spec.graph_type == "Violin plot":
        summary.append('<p class="note">Wider sections show where more readings cluster. The white dot is '
                       'the median and the dark line spans the middle half. A flat line means all readings match. '
                       'The shape is an estimate, not a count.</p>')
    elif spec.graph_type in STACKED_CHARTS:
        summary.append('<p class="note">Each color is one part of a category. Positive and negative values '
                       'stack separately from zero. Error bars refer to individual parts, not the total.</p>')
    elif spec.graph_type == "Box plot":
        summary.append('<p class="note">The line marks the median. The box covers the middle half of the values. '
                       'Whiskers reach the furthest values within 1.5 box lengths of either end. '
                       'Dots beyond them still count.</p>')
    else:
        summary.append('<p class="note">Each bar represents one measurement. Repeated names are kept separate.</p>')
    for sample in samples:
        metrics = "".join(
            (f"<div><b>{label}:</b> {value:.6g}</div>" if compact else
             f'<div class="metric"><b>{label}</b><span>{value:.6g}</span></div>')
            for label, value in _metrics(sample).items() if value is not None
        )
        summary.append(f'<h3>{escape(sample.name)}</h3><div class="metric-grid">{metrics}</div>')
    summary.append('<p class="note">Blank or nonnumeric readings are skipped. The median is the middle '
                   'value. Sample SD measures spread around the mean.</p>')
    return "".join(summary)


def _text(name):
    return "'" + name if name.lstrip().startswith(("=", "+", "-", "@")) else name


def csv_bytes(df, spec, filename=None):
    samples, edges = chart_samples(df, spec)
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["FigureCheck version", __version__])
    writer.writerow(["Build timestamp", __build_timestamp__])
    writer.writerow(["Source file", _text(filename or "Uploaded data")])
    writer.writerow(["Rows", len(df)])
    writer.writerow(["Chart", spec.graph_type])
    for sample in samples:
        writer.writerow([])
        writer.writerow(["Series", _text(sample.name)])
        writer.writerow(["Source column", _text(sample.column)])
        writer.writerows(_metrics(sample).items())
        if edges is not None:
            writer.writerow(["Lower (included)", "Upper", "Upper included", "Count", "Percent"])
            for i, count in enumerate(sample.counts):
                writer.writerow([edges[i], edges[i+1], i == len(sample.counts)-1,
                                 count, count * 100 / len(sample.values)])
        elif spec.graph_type == "Box plot" and sample.box is not None:
            writer.writerows([["Lower whisker", sample.box["whislo"]], ["Upper whisker", sample.box["whishi"]],
                              ["Outside whiskers", len(sample.box["fliers"])]])
    return output.getvalue().encode("utf-8-sig")
