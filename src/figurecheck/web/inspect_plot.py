"""Resolve a click against actual Matplotlib transforms, including nonlinear and inverted axes."""
import math

from matplotlib.backends.backend_agg import FigureCanvasAgg
import numpy as np

from figurecheck.core.plotting import create_figure


def _distance(ax, xs, ys, target):
    points = ax.transData.transform(np.column_stack((xs, ys)))
    distances = np.linalg.norm(points - target, axis=1)
    visible = (points[:, 0] >= ax.bbox.x0 - 1) & (points[:, 0] <= ax.bbox.x1 + 1)
    visible &= (points[:, 1] >= ax.bbox.y0 - 1) & (points[:, 1] <= ax.bbox.y1 + 1)
    distances[~visible] = np.inf
    i = int(np.argmin(distances))
    return distances[i], i


def _row_position(fig, key):
    """Find a visible source row in the rendered preview, in normalized image coordinates."""
    for ax in fig.axes:
        for artist in ax.get_children():
            if not artist.get_visible():
                continue
            for i, row in enumerate(getattr(artist, "_figurecheck_rows", ())):
                if str(row) != key:
                    continue
                x, y = artist._figurecheck_x_values[i], artist._figurecheck_y_values[i]
                px, py = ax.transData.transform((x, y))
                if ax.bbox.contains(px, py):
                    width, height = fig.bbox.size
                    return {"kind": "location", "u": float(px / width), "v": float(1 - py / height)}
    return {"kind": "empty"}


def inspect(df, spec, u, v, radius, *, locate=None):
    if not (0 <= u <= 1 and 0 <= v <= 1 and 0 < radius <= 0.15):
        raise ValueError("Click inside the plot.")
    fig, _ = create_figure(df, spec)
    try:
        FigureCanvasAgg(fig).draw()
        if locate is not None:
            return _row_position(fig, locate)
        w, h = fig.bbox.size
        target = np.array([w * u, h * (1-v)])
        reach = radius * w
        nearest, curve, axis = None, None, None
        for ax in fig.axes:
            box = ax.bbox
            if box.x0 <= target[0] <= box.x1 and box.y0 - .12*h <= target[1] <= box.y0 + 4:
                axis = "x"
            if box.y0 <= target[1] <= box.y1 and box.x0 - .16*w <= target[0] <= box.x0 + 4:
                axis = "y"
            if not box.contains(*target):
                continue
            readings = [patch._figurecheck_reading for patch in ax.patches
                        if getattr(patch, "_figurecheck_reading", None) and patch.contains_point(target)]
            if readings:
                if len(readings) == 1:
                    return readings[0]
                return {"kind": "bin", "title": "Overlapping series",
                        "detail": "\n\n".join(r["title"] + ": " + r["detail"] for r in readings)}
            fitted = {}
            for line in ax.lines:
                if getattr(line, "_figurecheck_reading", None) and line.get_window_extent().padded(5).contains(*target):
                    return line._figurecheck_reading
                meta = getattr(line, "_figurecheck_fit", None)
                if meta:
                    name, fit = meta
                    fitted[name] = fit
                    distance, _ = _distance(ax, fit.curve_x, fit.curve_y, target)
                    if distance <= reach and (not curve or distance < curve[0]):
                        curve = (distance, {"kind": "fit", "title": name + " · " + fit.model,
                                            "detail": fit.copy_text or fit.equation,
                                            "params": list(fit.params)})
            for artist in ax.get_children():
                rows = getattr(artist, "_figurecheck_rows", ())
                if not rows or not artist.get_visible():
                    continue
                xs, ys = artist._figurecheck_x_values, artist._figurecheck_y_values
                distance, i = _distance(ax, xs, ys, target)
                if distance > reach or (nearest and distance >= nearest[0]):
                    continue
                x, y, name = xs[i], ys[i], artist._figurecheck_series
                key = str(rows[i])
                excluded = key in spec.excluded_fit_rows
                info = {"kind": "point", "key": key, "series": name, "excluded": excluded,
                        "x": x, "y": y, "xColumn": artist._figurecheck_x_sources[i],
                        "yColumn": artist._figurecheck_y_column}
                for field, errors in zip(("xUncertainty", "uncertainty"), getattr(artist, "_figurecheck_errors", ())):
                    if errors is not None and all(math.isfinite(value) for value in errors[:, i]):
                        low, high = map(float, errors[:, i])
                        info[field] = low if low == high else [low, high]
                if name in fitted and not excluded:
                    fit = fitted[name]
                    j = np.searchsorted(fit.x_sorted, x)
                    if j < len(fit.x_sorted) and fit.x_sorted[j] == x:
                        info["residual"] = y - fit.y_fit[j]
                nearest = (distance, info)
        if nearest:
            return nearest[1]
        if curve:
            return curve[1]
        return {"kind": "axis", "axis": axis} if axis else {"kind": "empty"}
    finally:
        fig.clear()
