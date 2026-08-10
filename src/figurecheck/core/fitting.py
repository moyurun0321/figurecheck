from __future__ import annotations

import ast
import math
import re
from typing import Callable

import numpy as np
from scipy.interpolate import BSpline, make_lsq_spline
from scipy.optimize import curve_fit

from figurecheck.core.models import FitModel, FitResult


def _r_squared(y: np.ndarray, y_fit: np.ndarray) -> float | None:
    ss_res = float(np.sum((y - y_fit) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    if math.isclose(ss_tot, 0.0):
        return None
    return 1.0 - ss_res / ss_tot


def _pearson_r(y: np.ndarray, y_fit: np.ndarray) -> float | None:
    if len(y) < 2 or math.isclose(float(np.std(y)), 0.0) or math.isclose(float(np.std(y_fit)), 0.0):
        return None
    return float(np.corrcoef(y, y_fit)[0, 1])


def _superscript(value: int | str) -> str:
    table = str.maketrans("0123456789-.", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻·")
    return str(value).translate(table)


def _format_power(term: str, power: int) -> str:
    if power == 0:
        return ""
    if power == 1:
        return term
    return f"{term}{_superscript(power)}"


def _exponential(x: np.ndarray, a: float, b: float, c: float) -> np.ndarray:
    return a * np.exp(b * x) + c


def _logarithmic(x: np.ndarray, a: float, b: float) -> np.ndarray:
    return a * np.log(x) + b


def _power(x: np.ndarray, a: float, b: float, c: float) -> np.ndarray:
    return a * np.power(x, b) + c


def _gaussian(x: np.ndarray, a: float, mu: float, sigma: float, c: float) -> np.ndarray:
    sigma = max(abs(float(sigma)), 1e-9)
    return a * np.exp(-0.5 * ((x - mu) / sigma) ** 2) + c


def _sine(x: np.ndarray, a: float, f: float, phi: float, c: float) -> np.ndarray:
    return a * np.sin(2 * np.pi * f * x + phi) + c


def _fourier_design_matrix(
    x: np.ndarray,
    terms: int,
    x_origin: float | None = None,
    span: float | None = None,
) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    origin = float(np.min(x)) if x_origin is None else float(x_origin)
    period = (float(np.max(x) - np.min(x)) or 1.0) if span is None else float(span)
    phase = 2 * np.pi * (x - origin) / period
    columns = [np.ones_like(x)]

    for term in range(1, terms + 1):
        columns.append(np.sin(term * phase))
        columns.append(np.cos(term * phase))

    return np.column_stack(columns)


def _safe_curve_fit(
    func: Callable[..., np.ndarray],
    x: np.ndarray,
    y: np.ndarray,
    p0: tuple[float, ...],
    maxfev: int = 20000,
) -> tuple[np.ndarray, np.ndarray]:
    params, covariance = curve_fit(func, x, y, p0=p0, maxfev=maxfev)
    return params, covariance


_MANUAL_FUNCTIONS: dict[str, Callable[[np.ndarray], np.ndarray]] = {
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "exp": np.exp,
    "log": np.log,
    "ln": np.log,
    "log10": np.log10,
    "sqrt": np.sqrt,
    "abs": np.abs,
}


def _manual_expression_text(expression: str) -> str:
    cleaned = expression.strip()
    if cleaned.lower().startswith("y="):
        cleaned = cleaned[2:].strip()
    return cleaned


def _evaluate_manual_node(node: ast.AST, x: np.ndarray) -> np.ndarray | float:
    if isinstance(node, ast.Expression):
        return _evaluate_manual_node(node.body, x)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return x
        if node.id == "pi":
            return float(np.pi)
        if node.id == "e":
            return float(np.e)
        raise ValueError(f"Unknown name: {node.id}")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = _evaluate_manual_node(node.operand, x)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp):
        left = _evaluate_manual_node(node.left, x)
        right = _evaluate_manual_node(node.right, x)
        operations: dict[type[ast.operator], Callable[[object, object], object]] = {
            ast.Add: lambda a, b: a + b,
            ast.Sub: lambda a, b: a - b,
            ast.Mult: lambda a, b: a * b,
            ast.Div: lambda a, b: a / b,
            ast.Pow: lambda a, b: a**b,
            ast.Mod: lambda a, b: a % b,
        }
        operation = operations.get(type(node.op))
        if operation is None:
            raise ValueError("Unsupported operator")
        return operation(left, right)  # type: ignore[return-value]
    if isinstance(node, ast.Call) and len(node.args) == 1 and not node.keywords:
        function_name = ""
        if isinstance(node.func, ast.Name):
            function_name = node.func.id
        elif (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in {"np", "numpy"}
        ):
            function_name = node.func.attr
        function = _MANUAL_FUNCTIONS.get(function_name)
        if function is None:
            raise ValueError(f"Unsupported function: {function_name or 'unknown'}")
        return function(_evaluate_manual_node(node.args[0], x))
    raise ValueError("Unsupported expression")


def evaluate_manual_function(expression: str, x_values: np.ndarray) -> np.ndarray:
    """Evaluate a restricted numeric expression without exposing Python execution."""
    cleaned = _manual_expression_text(expression)
    if not cleaned:
        raise ValueError("Enter a function of x")
    tree = ast.parse(cleaned.replace("^", "**"), mode="eval")
    x = np.asarray(x_values, dtype=float)
    with np.errstate(all="ignore"):
        result = np.asarray(_evaluate_manual_node(tree, x), dtype=float)
    if result.ndim == 0:
        result = np.full_like(x, float(result))
    else:
        result = np.broadcast_to(result, x.shape).astype(float, copy=False)
    if not np.all(np.isfinite(result)):
        raise ValueError("The function is undefined for part of the selected X range")
    return result


def manual_function_python_expression(expression: str) -> str:
    """Return an equivalent NumPy expression after validating the restricted syntax."""
    cleaned = _manual_expression_text(expression).replace("^", "**")
    if not cleaned:
        raise ValueError("Enter a function of x")
    tree = ast.parse(cleaned, mode="eval")
    allowed_nodes = (
        ast.Expression,
        ast.Constant,
        ast.Name,
        ast.Load,
        ast.UnaryOp,
        ast.UAdd,
        ast.USub,
        ast.BinOp,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.Pow,
        ast.Mod,
        ast.Call,
        ast.Attribute,
    )
    for node in ast.walk(tree):
        if not isinstance(node, allowed_nodes):
            raise ValueError("Unsupported expression")
        if isinstance(node, ast.Name) and node.id not in {
            "x",
            "pi",
            "e",
            "np",
            "numpy",
            *_MANUAL_FUNCTIONS,
        }:
            raise ValueError(f"Unknown name: {node.id}")
        if isinstance(node, ast.Call):
            if len(node.args) != 1 or node.keywords:
                raise ValueError("Functions must receive exactly one value")
            if isinstance(node.func, ast.Name):
                name = node.func.id
            elif (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in {"np", "numpy"}
            ):
                name = node.func.attr
            else:
                raise ValueError("Unsupported function")
            if name not in _MANUAL_FUNCTIONS:
                raise ValueError(f"Unsupported function: {name}")

    class NumpyNames(ast.NodeTransformer):
        def visit_Name(self, node: ast.Name) -> ast.AST:
            if node.id in _MANUAL_FUNCTIONS:
                function_name = "log" if node.id == "ln" else node.id
                return ast.copy_location(
                    ast.Attribute(value=ast.Name(id="np", ctx=ast.Load()), attr=function_name, ctx=node.ctx),
                    node,
                )
            if node.id in {"pi", "e"}:
                return ast.copy_location(
                    ast.Attribute(value=ast.Name(id="np", ctx=ast.Load()), attr=node.id, ctx=node.ctx),
                    node,
                )
            if node.id == "numpy":
                return ast.copy_location(ast.Name(id="np", ctx=node.ctx), node)
            return node

    transformed = NumpyNames().visit(tree)
    ast.fix_missing_locations(transformed)
    return ast.unparse(transformed.body)


def _parsed_spline_boundaries(text: str) -> list[float]:
    if not text.strip():
        return []
    try:
        values = [float(value) for value in re.split(r"[,;\s]+", text.strip()) if value]
    except ValueError as exc:
        raise ValueError("Spline boundaries must be numbers separated by commas") from exc
    if len(values) < 2:
        raise ValueError("Enter at least the start and end X values")
    if not all(np.isfinite(values)) or any(right <= left for left, right in zip(values, values[1:])):
        raise ValueError("Spline boundaries must be finite and strictly increasing")
    return values


def _default_spline_boundaries(x: np.ndarray) -> list[float]:
    segment_count = min(4, max(1, len(x) // 4))
    positions = np.linspace(0, len(x) - 1, segment_count + 1)
    boundaries = [float(x[int(round(position))]) for position in positions]
    return list(dict.fromkeys(boundaries))


def _fit_cubic_spline(
    x: np.ndarray,
    y: np.ndarray,
    boundary_text: str,
) -> tuple[np.ndarray, np.ndarray, BSpline, list[float]]:
    unique_x, inverse = np.unique(x, return_inverse=True)
    if len(unique_x) < 4:
        raise ValueError("A cubic spline needs at least four distinct X values")
    sums = np.bincount(inverse, weights=y)
    counts = np.bincount(inverse)
    unique_y = sums / counts

    boundaries = _parsed_spline_boundaries(boundary_text) or _default_spline_boundaries(unique_x)
    start, end = boundaries[0], boundaries[-1]
    if start < unique_x[0] or end > unique_x[-1]:
        raise ValueError("Spline start and end must be inside the selected X data range")
    selected = (unique_x >= start) & (unique_x <= end)
    fit_x = unique_x[selected]
    fit_y = unique_y[selected]
    interior = [value for value in boundaries[1:-1] if start < value < end]
    if len(fit_x) < len(interior) + 4:
        raise ValueError("Too many spline segments for the available data points")
    knots = np.asarray([start] * 4 + interior + [end] * 4, dtype=float)
    spline = make_lsq_spline(fit_x, fit_y, knots, k=3)
    return fit_x, fit_y, spline, boundaries


def fit_curve(
    x_values: list[float] | np.ndarray,
    y_values: list[float] | np.ndarray,
    model: FitModel,
    polynomial_degree: int = 2,
    spline_boundaries: str = "",
    manual_function: str = "",
) -> FitResult | None:
    """Fit the selected model and return sorted fitted values and residuals."""
    if model == "None":
        return None

    x = np.asarray(x_values, dtype=float)
    y = np.asarray(y_values, dtype=float)
    finite = np.isfinite(x) & np.isfinite(y)
    x = x[finite]
    y = y[finite]

    if len(x) < 3:
        return None

    order = np.argsort(x)
    x = x[order]
    y = y[order]
    curve_x = np.linspace(float(x[0]), float(x[-1]), max(400, min(1200, len(x) * 30)))
    curve_y: np.ndarray
    copy_text = ""

    if model == "Linear":
        if len(x) < 2:
            return None
        m, b = np.polyfit(x, y, 1)
        y_fit = m * x + b
        curve_y = m * curve_x + b
        equation = f"y = {m:.4g}x + {b:.4g}"
        params = (float(m), float(b))

    elif model == "Polynomial":
        degree = max(2, min(int(polynomial_degree), len(x) - 1))
        coeffs = np.polyfit(x, y, degree)
        y_fit = np.polyval(coeffs, x)
        curve_y = np.polyval(coeffs, curve_x)
        terms = []
        for i, coeff in enumerate(coeffs):
            power = degree - i
            if power == 0:
                terms.append(f"{coeff:.3g}")
            elif power == 1:
                terms.append(f"{coeff:.3g}x")
            else:
                terms.append(f"{coeff:.3g}{_format_power('x', power)}")
        equation = "y = " + " + ".join(terms)
        params = tuple(float(v) for v in coeffs)

    elif model == "Exponential":
        if len(x) < 4:
            return None
        amplitude_guess = float(np.max(y) - np.min(y)) or 1.0
        p0 = (amplitude_guess, 0.1, float(np.min(y)))
        try:
            params_arr, _ = _safe_curve_fit(_exponential, x, y, p0=p0)
        except (RuntimeError, ValueError, FloatingPointError):
            return None
        y_fit = _exponential(x, *params_arr)
        curve_y = _exponential(curve_x, *params_arr)
        a, b, c = params_arr
        equation = f"y = {a:.4g}e^({b:.4g}x) + {c:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Logarithmic":
        if len(x) < 3 or np.any(x <= 0):
            return None
        try:
            params_arr, _ = _safe_curve_fit(_logarithmic, x, y, p0=(1.0, float(np.mean(y))))
        except (RuntimeError, ValueError, FloatingPointError):
            return None
        y_fit = _logarithmic(x, *params_arr)
        curve_y = _logarithmic(curve_x, *params_arr)
        a, b = params_arr
        equation = f"y = {a:.4g} ln(x) + {b:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Power":
        if len(x) < 4 or np.any(x <= 0):
            return None
        amplitude_guess = float(np.max(y) - np.min(y)) or 1.0
        p0 = (amplitude_guess, 1.0, float(np.min(y)))
        try:
            params_arr, _ = _safe_curve_fit(_power, x, y, p0=p0)
        except (RuntimeError, ValueError, FloatingPointError):
            return None
        y_fit = _power(x, *params_arr)
        curve_y = _power(curve_x, *params_arr)
        a, b, c = params_arr
        equation = f"y = {a:.4g}x^({b:.4g}) + {c:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Gaussian":
        if len(x) < 5:
            return None
        amplitude_guess = float(np.max(y) - np.min(y)) or 1.0
        mu_guess = float(x[int(np.argmax(y))])
        sigma_guess = (float(np.max(x) - np.min(x)) or 1.0) / 4
        p0 = (amplitude_guess, mu_guess, sigma_guess, float(np.min(y)))
        try:
            params_arr, _ = _safe_curve_fit(_gaussian, x, y, p0=p0)
        except (RuntimeError, ValueError, FloatingPointError):
            return None
        y_fit = _gaussian(x, *params_arr)
        curve_y = _gaussian(curve_x, *params_arr)
        a, mu, sigma, c = params_arr
        equation = f"y = {a:.4g}e^(-0.5((x - {mu:.4g})/{abs(sigma):.4g})²) + {c:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Sine":
        if len(x) < 5:
            return None
        amplitude_guess = float((np.max(y) - np.min(y)) / 2) or 1.0
        offset_guess = float(np.mean(y))
        span = float(np.max(x) - np.min(x)) or 1.0
        frequency_guess = 1.0 / span
        p0 = (amplitude_guess, frequency_guess, 0.0, offset_guess)
        try:
            params_arr, _ = _safe_curve_fit(_sine, x, y, p0=p0)
        except (RuntimeError, ValueError, FloatingPointError):
            return None
        y_fit = _sine(x, *params_arr)
        curve_y = _sine(curve_x, *params_arr)
        a, f, phi, c = params_arr
        equation = f"y = {a:.4g} sin(2π·{f:.4g}x + {phi:.4g}) + {c:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Fourier":
        if len(x) < 5:
            return None
        terms = max(1, min(int(polynomial_degree), (len(x) - 2) // 2))
        x_origin = float(np.min(x))
        x_span = float(np.max(x) - np.min(x)) or 1.0
        design = _fourier_design_matrix(x, terms, x_origin, x_span)
        try:
            params_arr, *_ = np.linalg.lstsq(design, y, rcond=None)
        except np.linalg.LinAlgError:
            return None
        y_fit = design @ params_arr
        curve_y = _fourier_design_matrix(curve_x, terms, x_origin, x_span) @ params_arr
        equation = f"y = Fourier series ({terms} term{'s' if terms != 1 else ''})"
        params = tuple(float(v) for v in params_arr)

    elif model == "Cubic spline":
        try:
            x, y, spline, boundaries = _fit_cubic_spline(x, y, spline_boundaries)
        except (ValueError, np.linalg.LinAlgError):
            return None
        y_fit = np.asarray(spline(x), dtype=float)
        curve_x = np.linspace(boundaries[0], boundaries[-1], max(400, min(1200, len(x) * 40)))
        curve_y = np.asarray(spline(curve_x), dtype=float)
        segment_count = len(boundaries) - 1
        equation = (
            f"y = cubic spline ({segment_count} segment{'s' if segment_count != 1 else ''}; "
            f"x = {boundaries[0]:.4g} to {boundaries[-1]:.4g})"
        )
        params = tuple(float(value) for value in spline.c)
        copy_text = (
            "import numpy as np\n"
            "from scipy.interpolate import BSpline\n\n"
            f"knots = np.array({spline.t.tolist()!r}, dtype=float)\n"
            f"coefficients = np.array({spline.c.tolist()!r}, dtype=float)\n\n"
            "def fitted_y(x):\n"
            f"    return BSpline(knots, coefficients, {spline.k})(np.asarray(x, dtype=float))\n"
        )

    elif model == "Manual function":
        expression = _manual_expression_text(manual_function)
        try:
            y_fit = evaluate_manual_function(expression, x)
            curve_y = evaluate_manual_function(expression, curve_x)
        except (SyntaxError, TypeError, ValueError, OverflowError):
            return None
        equation = f"y = {expression}"
        params = ()
        python_expression = expression.replace("^", "**")
        copy_text = (
            "import numpy as np\n\n"
            "sin, cos, tan = np.sin, np.cos, np.tan\n"
            "exp, log, ln, log10 = np.exp, np.log, np.log, np.log10\n"
            "sqrt, abs, pi, e = np.sqrt, np.abs, np.pi, np.e\n\n"
            "def fitted_y(x):\n"
            "    x = np.asarray(x, dtype=float)\n"
            f"    return {python_expression}\n"
        )

    else:
        return None

    if not copy_text:
        if model == "Linear":
            m, b = params
            expression = f"({m:.12g}) * x + ({b:.12g})"
        elif model == "Polynomial":
            coefficients = [float(f"{value:.12g}") for value in params]
            copy_text = (
                "import numpy as np\n\n"
                f"coefficients = np.array({coefficients!r}, dtype=float)\n\n"
                "def fitted_y(x):\n"
                "    return np.polyval(coefficients, np.asarray(x, dtype=float))\n"
            )
            expression = ""
        elif model == "Exponential":
            a, b, c = params
            expression = f"({a:.12g}) * np.exp(({b:.12g}) * x) + ({c:.12g})"
        elif model == "Logarithmic":
            a, b = params
            expression = f"({a:.12g}) * np.log(x) + ({b:.12g})"
        elif model == "Power":
            a, b, c = params
            expression = f"({a:.12g}) * np.power(x, ({b:.12g})) + ({c:.12g})"
        elif model == "Gaussian":
            a, mu, sigma, c = params
            expression = (
                f"({a:.12g}) * np.exp(-0.5 * ((x - ({mu:.12g})) / "
                f"({abs(sigma):.12g})) ** 2) + ({c:.12g})"
            )
        elif model == "Sine":
            a, frequency, phase, c = params
            expression = (
                f"({a:.12g}) * np.sin(2 * np.pi * ({frequency:.12g}) * x + "
                f"({phase:.12g})) + ({c:.12g})"
            )
        elif model == "Fourier":
            x_origin = float(np.min(x))
            x_span = float(np.max(x) - np.min(x)) or 1.0
            terms = max(0, (len(params) - 1) // 2)
            parts = [f"({params[0]:.12g})"]
            for term in range(1, terms + 1):
                parts.append(f"({params[2 * term - 1]:.12g}) * np.sin({term} * theta)")
                parts.append(f"({params[2 * term]:.12g}) * np.cos({term} * theta)")
            copy_text = (
                "import numpy as np\n\n"
                "def fitted_y(x):\n"
                "    x = np.asarray(x, dtype=float)\n"
                f"    theta = 2 * np.pi * (x - ({x_origin:.12g})) / ({x_span:.12g})\n"
                f"    return {' + '.join(parts)}\n"
            )
            expression = ""
        else:
            expression = ""

        if expression:
            copy_text = (
                "import numpy as np\n\n"
                "def fitted_y(x):\n"
                "    x = np.asarray(x, dtype=float)\n"
                f"    return {expression}\n"
            )

    return FitResult(
        model=model,
        params=params,
        x_sorted=[float(v) for v in x],
        y_fit=[float(v) for v in y_fit],
        residuals=[float(v) for v in (y - y_fit)],
        r_squared=_r_squared(y, y_fit),
        pearson_r=_pearson_r(y, y_fit),
        equation=equation,
        curve_x=[float(v) for v in curve_x],
        curve_y=[float(v) for v in curve_y],
        copy_text=copy_text,
    )
