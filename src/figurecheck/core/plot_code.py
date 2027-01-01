"""A small plotting language shared by the editor, reviewed AI edits and Python exports."""

import ast
import math
import re

import numpy as np
import pandas as pd


def draw_plot_code(ax, df, x, y, source, series, legend=True, location="best"):
    """Interpret only numeric expressions and explicit drawing operations. Never run Python source."""
    if not source:
        return
    if not isinstance(source, str) or len(source) > 6000 or source.count("\n") > 119:
        raise ValueError("Keep graph code within 120 lines and 6,000 characters.")
    if any(c not in "\n\t" and not c.isprintable() for c in source):
        raise ValueError("Remove invisible control characters from the graph code.")
    try:
        tree = ast.parse(source)
    except (ValueError, SyntaxError, RecursionError, OverflowError) as exc:
        raise ValueError(f"Line {getattr(exc, 'lineno', None) or 1}: check the brackets, quotes and syntax.") from None
    if len(tree.body) > 32 or sum(1 for _ in ast.walk(tree)) > 600:
        raise ValueError("Simplify the graph code. Use at most 32 commands.")

    # Only numbers, 1D numeric vectors and fixed, small drawing options cross this boundary.
    env = {"x": x, "y": y}
    functions = {
        "mean": np.mean, "median": np.median, "min": np.min, "max": np.max, "std": np.std,
        "sin": np.sin, "cos": np.cos, "tan": np.tan, "sqrt": np.sqrt, "log": np.log,
        "log10": np.log10, "exp": np.exp, "abs": np.abs, "cumsum": np.cumsum, "sort": np.sort,
        "argmax": np.argmax, "argmin": np.argmin, "diff": np.diff,
    }
    ops = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide, ast.Pow: np.power}
    budget = 2_000_000

    def scalar(value, low=-1e50, high=1e50):
        if not np.isscalar(value) or not low <= value <= high:
            raise ValueError(f"Use a number between {low:g} and {high:g}.")
        return float(value)

    def integer(value, low, high):
        n = scalar(value, low, high)
        if not n.is_integer():
            raise ValueError("Use a whole number.")
        return int(n)

    def number(node):
        nonlocal budget
        value = expression(node)
        budget -= np.size(value)
        if budget < 0:
            raise ValueError("Reduce the number of rows or calculations.")
        if np.any(np.isinf(value)) or not np.any(np.isfinite(value)) or np.nanmax(np.abs(value)) > 1e50:
            raise ValueError("Check the column, range and calculation for invalid numbers.")
        return value

    def expression(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return scalar(node.value)
        if isinstance(node, ast.Name) and node.id in env:
            return env[node.id]
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "np":
            if node.attr in ("pi", "e"):
                return math.pi if node.attr == "pi" else math.e
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name):
            name = node.value.id
            if name == "df" and isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                key = node.slice.value
                if key not in df.columns:
                    raise ValueError("Choose a column that exists in this table.")
                return pd.to_numeric(df[key], errors="coerce").to_numpy(dtype=float, na_value=np.nan)
            if name in env and np.ndim(env[name]) == 1:
                n = len(env[name])
                return env[name][integer(number(node.slice), -n, n - 1)]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            return (-1 if isinstance(node.op, ast.USub) else 1) * number(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in ops:
            return ops[type(node.op)](number(node.left), number(node.right))
        if isinstance(node, ast.Call) and not node.keywords:
            fn = node.func
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "np":
                if fn.attr in functions and len(node.args) == 1:
                    return functions[fn.attr](number(node.args[0]))
                if fn.attr == "linspace" and len(node.args) == 3:
                    a, b, count = map(number, node.args)
                    return np.linspace(scalar(a), scalar(b), integer(count, 2, 10000))
                if fn.attr == "percentile" and len(node.args) == 2:
                    return np.percentile(number(node.args[0]), scalar(number(node.args[1]), 0, 100))
        raise ValueError('Use x, y, df["Column"], numbers or a supported np function.')

    axes = {"ax": ax}
    line = "color alpha label linewidth linestyle"
    fill = "color alpha label"
    commands = {
        "plot": (2, line + " marker markersize"), "step": (2, line + " where"),
        "scatter": (2, fill + " marker s c cmap"), "hexbin": (2, "gridsize mincnt cmap alpha"),
        "bar": (2, fill + " width"), "barh": (2, fill + " height"),
        "hist": (1, fill + " bins density"), "fill_between": (3, fill),
        "vlines": (3, line), "hlines": (3, line),
        "axvline": (1, line), "axhline": (1, line), "axhspan": (2, fill), "axvspan": (2, fill),
        "text": (3, "color fontsize ha va rotation"), "grid": (1, "alpha color linestyle linewidth axis"),
        "set_title": (1, "color fontsize"), "set_xlabel": (1, "color fontsize"),
        "set_ylabel": (1, "color fontsize"), "set_facecolor": (1, ""),
        "set_xlim": (2, ""), "set_ylim": (2, ""), "legend": (0, "loc fontsize"),
        "clear": (0, ""),
    }
    choices = {
        "linestyle": ("-", "--", ":", "-."), "marker": ("o", "x", "+", "s", "^", "v", "D", "*", ".", "p"),
        "where": ("pre", "mid", "post"), "axis": ("both", "x", "y"),
        "ha": ("left", "right", "center"), "va": ("top", "bottom", "center", "baseline"),
        "cmap": ("viridis", "plasma", "inferno", "magma", "cividis", "Blues", "coolwarm", "turbo", "RdBu"),
        "loc": ("best", "upper right", "upper left", "lower right", "lower left", "center", "center right",
                "center left", "upper center", "lower center"),
    }
    bounds = {"alpha": (0, 1), "linewidth": (.1, 12), "fontsize": (5, 48), "markersize": (1, 24),
              "rotation": (-360, 360), "width": (.001, 1e12), "height": (.001, 1e12)}

    def option(key, node):
        value = node.value if isinstance(node, ast.Constant) else None
        if key in ("label", "text", "color", *choices):
            if not isinstance(value, str) or not value.isprintable() or len(value) > 160:
                raise ValueError(f"Use short quoted text for {key}.")
            if key in ("text", "label") and "$" in value and value.count("$") > 1:
                raise ValueError("Use plain text for graph labels.")
            if key == "color" and not re.fullmatch(r"#[0-9a-fA-F]{6}|[a-zA-Z]{1,24}|C[0-9]", value):
                raise ValueError("Use a named color or a hex color like #1769db.")
            if key in choices and value not in choices[key]:
                raise ValueError(f"Choose {key} from: " + ", ".join(choices[key]))
            return value
        if key in ("grid", "density"):
            if type(value) is not bool:
                raise ValueError("Use True or False.")
            return value
        value = number(node)
        if key in bounds:
            return scalar(value, *bounds[key])
        if key in ("gridsize", "mincnt", "bins"):
            return integer(value, 2 if key == "gridsize" else 1, 100)
        if key == "s" and (np.nanmin(value) < 0 or np.nanmax(value) > 2500):
            raise ValueError("Use point sizes from 0 to 2500.")
        return value

    cleared = drawn = False
    labeled = set()
    legends = {}
    count = 0
    remaining_bars = 2000
    for stmt in tree.body:
        try:
            with np.errstate(all="ignore"):
                if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name):
                    name = stmt.targets[0].id
                    if name == "right" and ast.unparse(stmt.value) == "ax.twinx()" and "right" not in axes:
                        axes["right"] = ax.twinx()
                    elif name not in ("ax", "right", "df", "np", "x", "y") and re.fullmatch(r"[A-Za-z]\w{0,39}", name):
                        env[name] = number(stmt.value)
                    else:
                        raise ValueError("Use a new variable name or right = ax.twinx().")
                    continue
                call = stmt.value if isinstance(stmt, ast.Expr) else None
                if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                        and isinstance(call.func.value, ast.Name) and call.func.value.id in axes
                        and call.func.attr in commands):
                    raise ValueError("Use a supported ax command or assign a numeric expression.")
                target, method = axes[call.func.value.id], call.func.attr
                arity, allowed = commands[method]
                if len(call.args) != arity:
                    raise ValueError(f"{method} needs {arity} positional arguments.")
                kwargs = {}
                for item in call.keywords:
                    if item.arg not in allowed.split() or item.arg in kwargs:
                        raise ValueError(f"Check the options for {method}: {allowed or 'no keywords'}.")
                    kwargs[item.arg] = option(item.arg, item.value)
                types = {"text": ("scalar", "scalar", "text"), "grid": ("grid",), "set_facecolor": ("color",),
                         "set_xlabel": ("text",), "set_ylabel": ("text",), "set_title": ("text",)}
                keys = types.get(method, ["scalar" if method.startswith(("ax", "set_")) else "data"] * arity)
                args = [scalar(number(n)) if k == "scalar" else option(k, n) for k, n in zip(keys, call.args)]
                if method == "clear":
                    if target != ax or count or len(axes) > 1:
                        raise ValueError("Use ax.clear() only as the first drawing command.")
                    cleared = True
                count += 1
                if method == "legend":
                    legends[target] = kwargs
                    continue
                if method in ("bar", "barh", "hlines", "vlines"):
                    remaining_bars -= max(map(np.size, args))
                    if remaining_bars < 0:
                        raise ValueError("Use at most 2,000 custom bars or line segments in total.")
                if method in ("set_xlim", "set_ylim") and args[0] == args[1]:
                    raise ValueError("Choose different minimum and maximum values.")
                if method == "text":
                    kwargs["clip_on"] = True
                # The method and all arguments have been checked against the lists above.
                artist = getattr(target, method)(*args, **kwargs)
                if "label" in kwargs:
                    labeled.add(target)
                if "data" in keys and target == ax:
                    drawn = True
                    if cleared:
                        if method == "hist":
                            artist = artist[2]
                        mark = artist[0] if isinstance(artist, (tuple, list)) else artist
                        mark._figurecheck_y_column = series
        except (ValueError, TypeError, KeyError, IndexError, ArithmeticError, RecursionError) as exc:
            raise ValueError(f"Line {stmt.lineno}: {str(exc)[:170]}") from None
    if cleared and not drawn:
        raise ValueError("After ax.clear(), draw your data with ax.plot, ax.scatter or another chart command.")
    for target in set(legends) | (labeled if legend else set()):
        if target.get_legend_handles_labels()[0]:
            target.legend(**legends.get(target, {"loc": location if target == ax else "upper left"}))
