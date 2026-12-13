"""Scientific transforms for linked tables. Every transform preserves the source frame."""
from __future__ import annotations

from inspect import getsource

import numpy as np

OPERATIONS = {
    "repeats": "Repeated trials",
    "derivative": "Differentiate",
    "integral": "Cumulative integral",
    "interpolate": "Interpolate",
    "baseline": "Subtract baseline",
    "normalize": "Normalize",
    "periodogram": "Lomb–Scargle periodogram",
    "phase": "Fold by period",
    "bootstrap": "Bootstrap slope and intercept",
}


def calculate(source, recipe):
    """Pure recipe interpreter shared with standalone Python exports. No code strings."""
    import re
    import numpy as np
    import pandas as pd
    from scipy.integrate import cumulative_trapezoid
    from scipy.interpolate import PchipInterpolator
    from scipy.signal import lombscargle

    op, xcol, ycol = recipe["op"], recipe["x"], recipe["y"]
    trials = recipe.get("trials", [])
    if (xcol not in source or ycol not in source or xcol == ycol or not isinstance(trials, list)
            or len(trials) > 64 or any(not isinstance(c, str) or c not in source or c == xcol for c in trials)):
        raise ValueError("Choose different numeric X and Y columns and check the trial columns.")
    if source.columns.has_duplicates:
        raise ValueError("Rename duplicate source columns before processing.")
    frame = source
    if recipe.get("rows"):
        frame = source.loc[source.index.map(str).isin(recipe["rows"])]
        if len(frame) != len(recipe["rows"]):
            raise ValueError("Selected rows changed. Restore the missing rows or set up this analysis again.")
    trial_cols = list(dict.fromkeys([ycol, *trials])) if op == "repeats" else [ycol]
    if len(frame)*len(trial_cols) > 3000000:
        raise ValueError("Narrow the selected rows or use fewer trial columns for this operation.")
    raw = frame[[xcol, *trial_cols]].apply(pd.to_numeric, errors="coerce")
    raw = raw.replace([np.inf, -np.inf], np.nan).dropna(subset=[xcol])
    raw = raw.dropna(how="all", subset=trial_cols).sort_values(xcol, kind="stable")
    n = len(raw)
    if n < 2:
        raise ValueError("This operation needs at least two rows with numeric measurements.")
    x = raw[xcol].to_numpy(dtype=float)
    y = raw[ycol].to_numpy(dtype=float, na_value=np.nan)
    span = float(np.ptp(x))
    notes = [f"{n} source rows used"]
    if n < len(frame):
        notes.append(f"{len(frame)-n} incomplete or nonnumeric rows skipped")
    if op in {"derivative", "integral", "interpolate"} and np.any(np.diff(x) <= 0):
        raise ValueError("Repeated X values make this curve ambiguous. Average repeated trials first.")
    if not span and op in {"bootstrap", "periodogram"}:
        raise ValueError("Choose measurements at different X positions.")

    def number(key, default=None, positive=False):
        value = recipe.get(key, "")
        try:
            value = float(default if value in ("", None) else value)
        except (ValueError, TypeError, OverflowError):
            raise ValueError(f"Enter a numeric value for {key}.") from None
        if not np.isfinite(value) or (positive and value <= 0):
            raise ValueError(f"Use a finite{' positive' if positive else ''} value for {key}.")
        return value

    def count(default, limit=10000):
        value = number("count", default)
        if not (3 <= value <= limit and value.is_integer()):
            raise ValueError(f"Use a whole number from 3 to {limit}.")
        return int(value)

    def result(values, headers):
        # Preserve units in labels while preventing collisions with e.g. a source called "Mean".
        labels = []
        for header in headers:
            candidate = header
            while candidate in labels:
                candidate += " (result)"
            labels.append(candidate)
        # A linked output keeps its column identities even if an upstream column is renamed.
        names = recipe.get("outputs", labels)
        if (not isinstance(names, list) or not all(isinstance(k, str) and k.strip() for k in names)
                or len(set(names)) != len(labels) or len(names) != len(labels)):
            raise ValueError("Invalid result headings.")
        output = pd.DataFrame(dict(zip(names, values)))
        if np.isinf(output.to_numpy(dtype=float, na_value=np.nan)).any():
            raise ValueError("This result exceeds the numerical range. Rescale the measurements.")
        return output, " · ".join(notes)

    if op == "repeats":
        values = raw.melt(id_vars=xcol, value_vars=trial_cols, value_name="__trial_value__",
                          var_name="__trial_name__").dropna(subset=["__trial_value__"])
        grouped = values.groupby(xcol, sort=True)["__trial_value__"].agg(["size", "mean", "std"])
        if grouped["size"].max() < 2:
            raise ValueError("Select additional trial columns, or use repeated X values in one Y column.")
        groups = grouped["size"]
        notes.append(f"{len(grouped)} X groups · {int(groups.sum())} readings · sample SD (n−1)")
        if (groups < 2).any():
            notes.append("Single readings have no SD or SEM")
        mean = "Mean of " + ycol
        if len(trial_cols) > 1:
            units = [re.search(r"\([^()]+\)$", column) for column in trial_cols]
            unit = units[0].group() if units[0] else ""
            mean = "Trial mean" + (" " + unit if unit and all(col.endswith(unit) for col in trial_cols) else "")
        return result((grouped.index, grouped["mean"].values, groups.values,
                       grouped["std"].values, (grouped["std"]/np.sqrt(groups)).values),
                      (xcol, mean, "Count", "SD", "SEM"))
    if op == "derivative":
        if n < 3:
            raise ValueError("At least three distinct X values are needed for the derivative.")
        notes.append("Three-point differences; one-sided at the ends")
        return result((x, np.gradient(y, x, edge_order=2), y), (xcol, f"d({ycol}) / d({xcol})", ycol))
    if op == "integral":
        cumulative = cumulative_trapezoid(y, x, initial=0.)
        notes.append(f"Signed area = {cumulative[-1]:.8g} · trapezoids from X = {x[0]:.7g}")
        return result((x, cumulative, y), (xcol, f"Integral of {ycol} over {xcol}", ycol))
    if op == "interpolate":
        target = recipe.get("target")
        if target:
            if target not in frame:
                raise ValueError("Choose a numeric target X column.")
            grid = pd.to_numeric(frame[target], errors="coerce").dropna().to_numpy(dtype=float)
            grid = np.unique(grid[np.isfinite(grid)])
            if len(grid) < 2 or np.min(grid) < x[0] or np.max(grid) > x[-1]:
                raise ValueError("Use at least two distinct target X positions inside the measured range.")
        else:
            grid = np.linspace(x[0], x[-1], count(101))
        if recipe.get("method") == "pchip":
            interp = PchipInterpolator(x, y, extrapolate=False)(grid)
            notes.append("Shape-preserving piecewise cubic; no extrapolation")
        else:
            interp = np.interp(grid, x, y)
            notes.append("Linear interpolation; no extrapolation")
        return result((grid, interp), (xcol, "Interpolated " + ycol))
    if op == "baseline":
        if recipe.get("method") == "constant":
            offset = number("offset", 0)
        else:
            a, b = number("from", x[0]), number("to", x[0])
            selected = (x >= a) & (x <= b)
            if not selected.any():
                raise ValueError("No readings fall inside the chosen baseline range.")
            offset = float(y[selected].mean())
        notes.append(f"Subtracted {offset:.9g}")
        return result((x, y-offset, y), (xcol, "Corrected " + ycol, ycol))
    if op == "normalize":
        if recipe.get("method") == "zscore":
            offset, scale = y.mean(), y.std(ddof=1)
            notes.append("Centered and divided by sample SD")
        elif recipe.get("method") == "peak":
            offset, scale = 0., np.max(np.abs(y))
            notes.append("Divided by maximum absolute value")
        else:
            offset, scale = y.min(), np.ptp(y)
            notes.append("Min–max scaling to [0, 1]")
        if scale <= 0:
            raise ValueError("The normalization denominator is zero. Choose a varying signal.")
        return result((x, (y-offset)/scale, y), (xcol, "Normalized " + ycol, ycol))
    if op == "phase":
        period = number("period", positive=True)
        epoch = number("epoch", 0)
        phase = np.mod((x-epoch)/period, 1.)
        order = np.argsort(phase, kind="stable")
        notes.append(f"Period = {period:.8g} · epoch = {epoch:.8g} · phase in [0, 1)")
        return result((phase[order], y[order], x[order]), ("Phase", ycol, xcol))
    if op == "periodogram":
        if len(np.unique(x)) < 6 or np.ptp(y) == 0:
            raise ValueError("Use a varying signal with at least six distinct measurement times.")
        lo = number("min_period", 2*np.median(np.diff(np.unique(x))), True)
        hi = number("max_period", span, True)
        samples = count(800, 4000)
        if hi <= lo or samples < 32:
            raise ValueError("The maximum period must exceed the minimum. Use at least 32 frequencies.")
        if n*samples > 15000000:
            raise ValueError("Narrow the observations or reduce the number of frequencies.")
        freq = np.linspace(1./hi, 1./lo, samples)
        # Chunk the frequency grid to bound the size of SciPy's intermediate arrays.
        size = max(1, 200000//n)
        values = [lombscargle(x-x[0], y, 2*np.pi*freq[i:i+size], normalize=True, floating_mean=True)
                  for i in range(0, samples, size)]
        power = np.concatenate(values)
        if not np.all(np.isfinite(power)):
            raise ValueError("These times cannot resolve the chosen frequency grid. Adjust its limits.")
        best = int(np.argmax(power))
        notes.append(f"Peak candidate period = {1./freq[best]:.8g} in X units · floating mean · not a significance test")
        if best in (0, len(freq)-1):
            notes.append("Peak at search boundary")
        return result((freq, power, 1./freq), (f"Frequency (1 / {xcol})", "Normalized power", "Period"))
    if op == "bootstrap":
        draws = count(1000, 10000)
        seed = number("seed", 1741)
        if draws < 100 or not seed.is_integer() or not 0 <= seed <= 4294967295:
            raise ValueError("Use at least 100 draws and a nonnegative 32-bit integer seed.")
        if n < 4 or n*draws > 12000000:
            raise ValueError("Use at least 4 points and at most 12 million rows × draws.")
        rng = np.random.default_rng(int(seed))
        estimates = []
        for i in range(0, draws, 32):
            indices = rng.integers(n, size=(min(draws-i, 32), n))
            a, b = x[indices], y[indices]
            centered = a-a.mean(axis=1, keepdims=True)
            valid = np.ptp(a, axis=1) > 0
            m = np.sum(centered[valid]*b[valid], axis=1)/np.sum(centered[valid]**2, axis=1)
            estimates.extend(zip(m, b[valid].mean(axis=1) - m*a[valid].mean(axis=1)))
        if len(estimates) < .8*draws:
            raise ValueError("Too many resamples have constant X. Use more distinct measurements.")
        slopes, offsets = np.asarray(estimates).T
        notes.append(f"{len(estimates)}/{draws} valid pairs resamples · seed {int(seed)}")
        for name, col in (("Slope", slopes), ("Intercept", offsets)):
            a, b = np.percentile(col, [2.5, 97.5])
            notes.append(f"{name} SD {col.std(ddof=1):.6g} · 95% percentile interval [{a:.6g}, {b:.6g}]")
        return result((slopes, offsets), ("Slope", "Intercept"))
    raise ValueError("Unknown processing method.")


def run(source, recipe):
    try:
        with np.errstate(divide="raise", invalid="raise", over="raise", under="ignore"):
            return calculate(source, recipe)
    except (ArithmeticError, np.linalg.LinAlgError):
        raise ValueError("These measurements cannot be processed on this scale. Check the units and range.") from None


def python_prelude(recipe):
    return getsource(calculate).strip() + f"\n\nrecipes = {recipe!r}\nfor recipe in recipes:\n    df, method_note = calculate(df, recipe)\n    print(method_note)\n"
