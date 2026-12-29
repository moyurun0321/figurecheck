from __future__ import annotations

import ast
import math
import re
from typing import Callable

import numpy as np
from scipy.interpolate import BSpline, PPoly
from scipy.optimize import curve_fit

from figurecheck.core.models import FitModel, FitResult
from figurecheck.core.regression import custom_solver, orthogonal_line, summarize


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


def _format_number(value: float, significant_digits: int = 12) -> str:
    text = f"{float(value):.{significant_digits}g}"
    if "e" not in text.casefold():
        return text
    mantissa, exponent = text.lower().split("e", 1)
    return f"{mantissa}×10{_superscript(int(exponent))}"


def _format_math_sum(terms: list[tuple[float, str]]) -> str:
    pieces: list[str] = []
    for coefficient, variable in terms:
        magnitude = _format_number(abs(float(coefficient)))
        body = f"{magnitude}{variable}" if variable else magnitude
        if not pieces:
            pieces.append(f"-{body}" if coefficient < 0 else body)
        else:
            pieces.append(f" {'−' if coefficient < 0 else '+'} {body}")
    return "".join(pieces) or "0"


def _polynomial_math(coefficients: tuple[float, ...] | np.ndarray, variable: str = "x") -> str:
    degree = len(coefficients) - 1
    terms = [
        (float(coefficient), _format_power(variable, degree - index))
        for index, coefficient in enumerate(coefficients)
    ]
    return f"y = {_format_math_sum(terms)}"


def exponential_parameters(x, y, point=None):
    """Profile out amplitude and offset; search both signs in dimensionless rate units."""
    from scipy.optimize import minimize_scalar

    span = float(np.ptp(x))
    if span <= 0 or np.ptp(y) == 0:
        raise ValueError("An exponential fit needs varying X and Y values.")
    center = float(np.mean(x)) if point is None else point[0]
    z = (x - center) / span
    second = float(y.mean()) if point is None else point[1]
    target = y - second

    def solve(rate):
        with np.errstate(over="ignore", invalid="ignore"):
            # expm1 preserves small x differences when the trend is almost linear.
            basis = np.expm1(rate * z)
            offset = float(basis.mean()) if point is None else 0.
            design = basis - offset
            norm = float(design @ design)
            if not np.isfinite(norm) or norm == 0:
                return np.inf, None
            amp = float(design @ target) / norm
            residual = target - amp * design
            b = rate / span
            params = np.array([amp * np.exp(-b * center), b, second - amp * (1 + offset)])
            if not np.isfinite(params).all() or params[0] == 0:
                return np.inf, None
            return float(residual @ residual), params

    best, params = np.inf, None
    for sign in (-1, 1):
        grid = sign * np.geomspace(1e-5, 128., 34)
        scores = [solve(rate)[0] for rate in grid]
        i = int(np.argmin(scores))
        if not np.isfinite(scores[i]):
            continue
        bounds = sorted((grid[max(i - 1, 0)], grid[min(i + 1, len(grid) - 1)]))
        result = minimize_scalar(lambda rate: solve(rate)[0], bounds=bounds, method="bounded",
                                 options={"xatol": 1e-12})
        score, trial = solve(result.x)
        if result.success and score < best:
            best, params = score, trial
    if params is None or np.any(params[1] * x > 700):
        raise ValueError("Exponential parameters could not be resolved. Rescale the X values.")
    return params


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


def _constrained_lstsq(
    design: np.ndarray,
    values: np.ndarray,
    constraint_row: np.ndarray,
    constraint_value: float | np.ndarray,
) -> np.ndarray:
    """Solve least squares while enforcing one or more exact linear equalities."""
    constraints = np.atleast_2d(np.asarray(constraint_row, dtype=float))
    targets = np.atleast_1d(np.asarray(constraint_value, dtype=float))
    if constraints.shape[0] != len(targets) or not np.all(np.isfinite(constraints)):
        raise ValueError("The required point cannot constrain this fit")
    particular, *_ = np.linalg.lstsq(constraints, targets, rcond=None)
    _, singular_values, vh = np.linalg.svd(constraints, full_matrices=True)
    tolerance = np.finfo(float).eps * max(constraints.shape) * singular_values[0]
    rank = int(np.sum(singular_values > tolerance))
    if rank < constraints.shape[0]:
        raise ValueError("The required point and slope constraints are not independent")
    null_basis = vh[rank:].T
    if null_basis.shape[1]:
        reduced, *_ = np.linalg.lstsq(
            np.asarray(design, dtype=float) @ null_basis,
            np.asarray(values, dtype=float) - np.asarray(design, dtype=float) @ particular,
            rcond=None,
        )
        result = particular + null_basis @ reduced
    else:
        result = particular
    correction, *_ = np.linalg.lstsq(constraints, targets - constraints @ result, rcond=None)
    return result + correction


def _constraint_text(x_value: float, y_value: float) -> str:
    return f"passes through ({x_value:.4g}, {y_value:.4g})"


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


def _manual_samples(expression: str, x_values: np.ndarray) -> tuple[ast.Expression, np.ndarray]:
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
    return tree, result


def evaluate_manual_function(expression: str, x_values: np.ndarray) -> np.ndarray:
    """Fits and spreadsheet calculations must be defined at every input."""
    _, result = _manual_samples(expression, x_values)
    if not np.all(np.isfinite(result)):
        raise ValueError("The function is undefined for part of the selected X range")
    return result


def sample_function_branches(expression: str, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Split a theoretical line at isolated holes and poles, including poles between samples."""
    tree, y = _manual_samples(expression, x)
    valid = np.isfinite(y)
    cuts = ~valid[1:] | ~valid[:-1]
    # Also inspect divisors: joining points on opposite sides would draw a false vertical line.
    with np.errstate(all="ignore"):
        for node in ast.walk(tree):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                divisor = _evaluate_manual_node(node.right, x)
            elif (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow)
                  and isinstance(node.right, ast.UnaryOp) and isinstance(node.right.op, ast.USub)):
                divisor = _evaluate_manual_node(node.left, x)
            elif isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "tan":
                divisor = np.cos(_evaluate_manual_node(node.args[0], x))
                valid &= np.abs(divisor) > 1e-14
            else:
                continue
            signs = np.signbit(np.broadcast_to(divisor, x.shape))
            cuts |= signs[1:] != signs[:-1]
    if not valid.any() or np.any(~valid[1:] & ~valid[:-1]):
        raise ValueError("Part of the selected interval has no real values")
    indices = np.flatnonzero(valid)
    breaks = (np.diff(indices) > 1) | cuts[indices[:-1]]
    parts = np.r_[1, 1 + np.cumsum(breaks)]
    if parts[-1] > 20 or np.min(np.bincount(parts)[1:]) < 2:
        raise ValueError("Use a smaller interval to show each branch accurately")
    groups = np.zeros(x.shape, dtype=int)
    groups[valid] = parts
    return y, groups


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


def _adaptive_spline_knots(x: np.ndarray, boundaries: list[float]) -> np.ndarray:
    """Add local support without letting long user regions dominate short ones."""
    interior = list(boundaries[1:-1])
    for index, (left, right) in enumerate(zip(boundaries, boundaries[1:])):
        include_right = index == len(boundaries) - 2
        region_x = x[(x >= left) & ((x <= right) if include_right else (x < right))]
        support_count = min(4, max(0, (len(region_x) - 2) // 2))
        if support_count:
            positions = np.linspace(0, len(region_x) - 1, support_count + 2)[1:-1]
            interior.extend(float(region_x[int(round(position))]) for position in positions)
    unique_interior = sorted({value for value in interior if boundaries[0] < value < boundaries[-1]})
    return np.asarray([boundaries[0]] * 4 + unique_interior + [boundaries[-1]] * 4, dtype=float)


def _balanced_spline_weights(x: np.ndarray, boundaries: list[float]) -> np.ndarray:
    region_indices = np.searchsorted(np.asarray(boundaries[1:-1]), x, side="right")
    region_counts = np.bincount(region_indices, minlength=len(boundaries) - 1)
    weights = 1.0 / np.sqrt(region_counts[region_indices])
    return weights / np.sqrt(float(np.mean(weights**2)))


def _fit_cubic_spline(
    x: np.ndarray,
    y: np.ndarray,
    boundary_text: str,
    required_point: tuple[float, float] | None = None,
    required_slope: float | None = None,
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
    knots = _adaptive_spline_knots(fit_x, boundaries)
    coefficient_count = len(knots) - 4
    if len(fit_x) < coefficient_count:
        raise ValueError("Too many spline segments for the available data points")
    basis_coefficients = np.eye(coefficient_count)
    design = np.column_stack(
        [BSpline(knots, basis_coefficients[index], 3)(fit_x) for index in range(coefficient_count)]
    )
    weights = _balanced_spline_weights(fit_x, boundaries)
    weighted_design = design * weights[:, np.newaxis]
    weighted_y = fit_y * weights
    if required_point is not None:
        required_x, required_y = required_point
        if required_x < start or required_x > end:
            raise ValueError("The required point must be inside the cubic spline span")
        constraint_rows = [np.asarray(
            [BSpline(knots, basis_coefficients[index], 3)(required_x) for index in range(coefficient_count)],
            dtype=float,
        )]
        constraint_values = [required_y]
        if required_slope is not None:
            constraint_rows.append(np.asarray([
                BSpline(knots, basis_coefficients[index], 3)(required_x, nu=1)
                for index in range(coefficient_count)
            ], dtype=float))
            constraint_values.append(required_slope)
        coefficients = _constrained_lstsq(
            weighted_design, weighted_y, np.vstack(constraint_rows), np.asarray(constraint_values)
        )
    else:
        coefficients, *_ = np.linalg.lstsq(weighted_design, weighted_y, rcond=None)
    spline = BSpline(knots, coefficients, 3)
    return fit_x, fit_y, spline, boundaries


def fit_series(clean, spec, *, strict=True):
    """Use the exact plotted rows, in the same order, for the fit and its weights."""
    from figurecheck.core.data import COMBINED_X_COL, COMBINED_Y_COL, error_arrays

    try:
        sigma, sx = None, None
        if spec.regression_method != "Ordinary" and spec.fit_model in {"Custom regression", "Linear", "Polynomial"}:
            ux, uy = error_arrays(clean)
            if uy is None or not np.array_equal(uy[0], uy[1]):
                raise ValueError("Choose positive, symmetric Y standard uncertainties for this fit.")
            sigma = uy[0]
            if spec.regression_method == "Orthogonal":
                if spec.fit_model != "Linear":
                    raise ValueError("Orthogonal distance is available for a linear fit.")
                if ux is None or not np.array_equal(ux[0], ux[1]):
                    raise ValueError("Choose positive, symmetric X standard uncertainties for an orthogonal fit.")
                sx = ux[0]
        return fit_curve(
            clean[COMBINED_X_COL].to_numpy(dtype=float), clean[COMBINED_Y_COL].to_numpy(dtype=float),
            spec.fit_model, spec.polynomial_degree, spec.spline_boundaries, spec.manual_function,
            spec.force_fit_point, spec.fit_point_x, spec.fit_point_y, spec.force_fit_slope, spec.fit_slope,
            config=spec.custom_regression, sigma=sigma, sx=sx, diagnostics=True,
        )
    except (ValueError, ArithmeticError, np.linalg.LinAlgError):
        if strict:
            raise
        return None


def fit_curve(
    x_values: list[float] | np.ndarray,
    y_values: list[float] | np.ndarray,
    model: FitModel,
    polynomial_degree: int = 2,
    spline_boundaries: str = "",
    manual_function: str = "",
    force_point: bool = False,
    fit_point_x: float = 0.0,
    fit_point_y: float = 0.0,
    force_slope: bool = False,
    fit_slope: float = 0.0,
    *,
    config: str = "",
    sigma: np.ndarray | None = None,
    sx: np.ndarray | None = None,
    diagnostics: bool = False,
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

    order = np.argsort(x, kind="stable")
    report = None
    if sigma is not None:
        sigma = np.asarray(sigma, dtype=float)[finite][order]
        if not np.all(np.isfinite(sigma)) or not np.all(sigma > 0):
            raise ValueError("Select a positive Y standard uncertainty for every included point.")
        if force_point:
            raise ValueError("Turn off the required point before using uncertainty weighting.")
    x = x[order]
    y = y[order]
    curve_x = np.linspace(float(x[0]), float(x[-1]), max(400, min(1200, len(x) * 30)))
    curve_y: np.ndarray
    copy_text = ""
    required_point = None
    required_slope = None
    if force_point:
        if not np.isfinite(fit_point_x) or not np.isfinite(fit_point_y):
            return None
        required_point = (float(fit_point_x), float(fit_point_y))
        if force_slope:
            if model not in {"Linear", "Polynomial", "Fourier", "Cubic spline"} or not np.isfinite(fit_slope):
                return None
            required_slope = float(fit_slope)
        curve_x = np.linspace(
            min(float(x[0]), required_point[0]),
            max(float(x[-1]), required_point[0]),
            max(400, min(1200, len(x) * 30)),
        )

    if model == "Linear":
        if len(x) < 2:
            return None
        if sx is not None:
            sx = np.asarray(sx, dtype=float)[finite][order]
            m, b, corrected, effective = orthogonal_line(x, y, sx, sigma)
            report = summarize(y, m*x+b, {
                "names": ["m", "c"], "params": (m, b), "free": (0, 1),
                "design": np.vander(corrected, 2), "grid": np.vander(curve_x, 2),
                "stop": "Profiled X adjustments",
            }, sigma=effective, method="Orthogonal distance")
        elif required_point is None:
            m, b = np.polyfit(x, y, 1, w=None if sigma is None else 1 / sigma)
        else:
            required_x, required_y = required_point
            design = np.column_stack((x, np.ones_like(x)))
            rows = [np.asarray([required_x, 1.0])]
            targets = [required_y]
            if required_slope is not None:
                rows.append(np.asarray([1.0, 0.0]))
                targets.append(required_slope)
            m, b = _constrained_lstsq(design, y, np.vstack(rows), np.asarray(targets))
        y_fit = m * x + b
        curve_y = m * curve_x + b
        equation = f"y = {m:.4g}x + {b:.4g}"
        params = (float(m), float(b))

    elif model == "Polynomial":
        degree = max(2, min(int(polynomial_degree), len(x) - 1))
        if required_point is None:
            coeffs = np.polyfit(x, y, degree, w=None if sigma is None else 1 / sigma)
        else:
            required_x, required_y = required_point
            center = float((np.min(x) + np.max(x)) / 2)
            x_scale = float((np.max(x) - np.min(x)) / 2) or 1.0
            normalized_x = (x - center) / x_scale
            normalized_required_x = (required_x - center) / x_scale
            constraint_rows = [np.vander(np.asarray([normalized_required_x]), degree + 1)[0]]
            constraint_values = [required_y]
            if required_slope is not None:
                powers = np.arange(degree, -1, -1)
                constraint_rows.append(
                    np.where(powers > 0, powers * normalized_required_x ** np.maximum(powers - 1, 0) / x_scale, 0.0)
                )
                constraint_values.append(required_slope)
            normalized_coeffs = _constrained_lstsq(
                np.vander(normalized_x, degree + 1), y,
                np.vstack(constraint_rows), np.asarray(constraint_values)
            )
            normalized_polynomial = np.polynomial.Polynomial(normalized_coeffs[::-1])
            x_transform = np.polynomial.Polynomial([-center / x_scale, 1.0 / x_scale])
            coeffs = np.asarray(normalized_polynomial(x_transform).coef[::-1], dtype=float)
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
        try:
            params_arr = exponential_parameters(x, y, required_point)
        except (RuntimeError, ValueError, FloatingPointError):
            return None
        y_fit = _exponential(x, *params_arr)
        curve_y = _exponential(curve_x, *params_arr)
        a, b, c = params_arr
        equation = f"y = {a:.4g}e^({b:.4g}x) + {c:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Logarithmic":
        if len(x) < 3 or np.any(x <= 0) or (required_point is not None and required_point[0] <= 0):
            return None
        try:
            if required_point is None:
                params_arr, _ = _safe_curve_fit(_logarithmic, x, y, p0=(1.0, float(np.mean(y))))
            else:
                required_x, required_y = required_point
                design = np.column_stack((np.log(x), np.ones_like(x)))
                params_arr = _constrained_lstsq(
                    design, y, np.asarray([np.log(required_x), 1.0]), required_y
                )
        except (RuntimeError, ValueError, FloatingPointError):
            return None
        y_fit = _logarithmic(x, *params_arr)
        curve_y = _logarithmic(curve_x, *params_arr)
        a, b = params_arr
        equation = f"y = {a:.4g} ln(x) + {b:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Log-log linear":
        if (
            len(x) < 3
            or np.any(x <= 0)
            or np.any(y <= 0)
            or (
                required_point is not None
                and (required_point[0] <= 0 or required_point[1] <= 0)
            )
        ):
            return None
        log_x = np.log10(x)
        log_y = np.log10(y)
        design = np.column_stack((log_x, np.ones_like(log_x)))
        try:
            if required_point is None:
                m, c = np.linalg.lstsq(design, log_y, rcond=None)[0]
            else:
                required_x, required_y = required_point
                m, c = _constrained_lstsq(
                    design,
                    log_y,
                    np.asarray([np.log10(required_x), 1.0]),
                    np.log10(required_y),
                )
        except np.linalg.LinAlgError:
            return None
        y_fit = np.power(10.0, c) * np.power(x, m)
        curve_y = np.power(10.0, c) * np.power(curve_x, m)
        equation = f"log₁₀(y) = {m:.4g} log₁₀(x) + {c:.4g}"
        params = (float(m), float(c))

    elif model == "Power":
        if len(x) < 4 or np.any(x <= 0) or (required_point is not None and required_point[0] <= 0):
            return None
        amplitude_guess = float(np.max(y) - np.min(y)) or 1.0
        p0 = (amplitude_guess, 1.0, float(np.min(y)))
        try:
            if required_point is None:
                params_arr, _ = _safe_curve_fit(_power, x, y, p0=p0)
            else:
                required_x, required_y = required_point

                def constrained_power(values: np.ndarray, a: float, b: float) -> np.ndarray:
                    return a * (np.power(values, b) - required_x**b) + required_y

                fitted, _ = _safe_curve_fit(constrained_power, x, y, p0=p0[:2])
                a, b = fitted
                params_arr = np.asarray([a, b, required_y - a * required_x**b])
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
            if required_point is None:
                params_arr, _ = _safe_curve_fit(_gaussian, x, y, p0=p0)
            else:
                required_x, required_y = required_point

                def constrained_gaussian(
                    values: np.ndarray, a: float, mu: float, sigma: float
                ) -> np.ndarray:
                    sigma = max(abs(float(sigma)), 1e-9)
                    profile = np.exp(-0.5 * ((values - mu) / sigma) ** 2)
                    required_profile = np.exp(-0.5 * ((required_x - mu) / sigma) ** 2)
                    return a * (profile - required_profile) + required_y

                fitted, _ = _safe_curve_fit(constrained_gaussian, x, y, p0=p0[:3])
                a, mu, sigma = fitted
                required_profile = np.exp(-0.5 * ((required_x - mu) / max(abs(float(sigma)), 1e-9)) ** 2)
                params_arr = np.asarray([a, mu, sigma, required_y - a * required_profile])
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
            if required_point is None:
                params_arr, _ = _safe_curve_fit(_sine, x, y, p0=p0)
            else:
                required_x, required_y = required_point

                def constrained_sine(
                    values: np.ndarray, a: float, frequency: float, phase: float
                ) -> np.ndarray:
                    profile = np.sin(2 * np.pi * frequency * values + phase)
                    required_profile = np.sin(2 * np.pi * frequency * required_x + phase)
                    return a * (profile - required_profile) + required_y

                fitted, _ = _safe_curve_fit(constrained_sine, x, y, p0=p0[:3])
                a, f, phi = fitted
                c = required_y - a * np.sin(2 * np.pi * f * required_x + phi)
                params_arr = np.asarray([a, f, phi, c])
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
            if required_point is None:
                params_arr, *_ = np.linalg.lstsq(design, y, rcond=None)
            else:
                required_x, required_y = required_point
                constraint_rows = [_fourier_design_matrix(
                    np.asarray([required_x]), terms, x_origin, x_span
                )[0]]
                constraint_values = [required_y]
                if required_slope is not None:
                    omega = 2.0 * np.pi / x_span
                    phase = omega * (required_x - x_origin)
                    derivative_row = [0.0]
                    for term in range(1, terms + 1):
                        derivative_row.extend([
                            term * omega * np.cos(term * phase),
                            -term * omega * np.sin(term * phase),
                        ])
                    constraint_rows.append(np.asarray(derivative_row))
                    constraint_values.append(required_slope)
                params_arr = _constrained_lstsq(
                    design, y, np.vstack(constraint_rows), np.asarray(constraint_values)
                )
        except np.linalg.LinAlgError:
            return None
        y_fit = design @ params_arr
        curve_y = _fourier_design_matrix(curve_x, terms, x_origin, x_span) @ params_arr
        equation = f"y = Fourier series ({terms} term{'s' if terms != 1 else ''})"
        params = tuple(float(v) for v in params_arr)

    elif model == "Cubic spline":
        try:
            x, y, spline, boundaries = _fit_cubic_spline(
                x, y, spline_boundaries, required_point, required_slope
            )
        except (ValueError, np.linalg.LinAlgError):
            return None
        y_fit = np.asarray(spline(x), dtype=float)
        curve_x = np.linspace(boundaries[0], boundaries[-1], max(400, min(1200, len(x) * 40)))
        curve_y = np.asarray(spline(curve_x), dtype=float)
        region_count = len(boundaries) - 1
        support_breaks = sorted({float(value) for value in spline.t if boundaries[0] <= value <= boundaries[-1]})
        piece_count = len(support_breaks) - 1
        equation = (
            f"y = cubic B-spline ({region_count} region{'s' if region_count != 1 else ''}, "
            f"{piece_count} polynomial piece{'s' if piece_count != 1 else ''}; "
            f"x = {boundaries[0]:.4g} to {boundaries[-1]:.4g})"
        )
        params = tuple(float(value) for value in spline.c)
        piecewise = PPoly.from_spline(spline)
        pieces: list[str] = []
        for left, right in zip(support_breaks, support_breaks[1:]):
            interval_index = int(np.searchsorted(piecewise.x, left, side="right") - 1)
            interval_index = max(0, min(interval_index, piecewise.c.shape[1] - 1))
            local_variable = f"(x − {_format_number(left)})"
            local_equation = _polynomial_math(piecewise.c[:, interval_index], local_variable)
            pieces.append(
                f"{local_equation}    for {_format_number(left)} ≤ x ≤ {_format_number(right)}"
            )
        copy_text = "\n".join(pieces)

    elif model == "Custom regression":
        if force_point:
            raise ValueError("Use a fixed parameter to constrain a custom regression.")
        solution = custom_solver(x, y, curve_x, config, sigma)
        y_fit, curve_y = solution["fitted"], solution["curve"]
        params = tuple(map(float, solution["params"]))
        report = summarize(y, y_fit, solution, sigma=sigma,
                           method="Weighted nonlinear" if sigma is not None else "Nonlinear least squares")
        labels = dict(zip(report.names, params))
        def expanded(digits):
            return "y = " + re.sub(
                r"\b[a-zA-Z][a-zA-Z_0-9]*\b",
                lambda m: f"({labels[m[0]]:.{digits}g})" if m[0] in labels else m[0],
                solution["expression"],
            )
        equation = expanded(4)
        copy_text = expanded(14)

    elif model == "Manual function":
        expression = _manual_expression_text(manual_function)
        try:
            y_fit = evaluate_manual_function(expression, x)
            curve_y = evaluate_manual_function(expression, curve_x)
            if required_point is not None:
                required_value = float(evaluate_manual_function(expression, np.asarray([required_point[0]]))[0])
                tolerance = 1e-9 * max(1.0, abs(required_point[1]))
                if not math.isclose(required_value, required_point[1], rel_tol=0.0, abs_tol=tolerance):
                    return None
        except (SyntaxError, TypeError, ValueError, OverflowError):
            return None
        equation = f"y = {expression}"
        params = ()
        display_expression = expression.replace("np.pi", "π").replace("numpy.pi", "π")
        display_expression = re.sub(r"\bpi\b", "π", display_expression).replace("**", "^")
        copy_text = f"y = {display_expression}"

    else:
        return None

    if model != "Manual function":
        equation = equation.replace(" + -", " − ").replace(" - -", " + ")
    if required_point is not None:
        equation = f"{equation}; {_constraint_text(*required_point)}"
        if required_slope is not None:
            equation = f"{equation}; slope = {required_slope:.4g} there"

    if not copy_text:
        if model == "Linear":
            copy_text = _polynomial_math(params)
        elif model == "Polynomial":
            copy_text = _polynomial_math(params)
        elif model == "Exponential":
            a, b, c = params
            copy_text = (
                f"y = {_format_number(a)}e^({_format_number(b)}x) "
                f"{'−' if c < 0 else '+'} {_format_number(abs(c))}"
            )
        elif model == "Logarithmic":
            a, b = params
            copy_text = (
                f"y = {_format_number(a)}ln(x) "
                f"{'−' if b < 0 else '+'} {_format_number(abs(b))}"
            )
        elif model == "Log-log linear":
            m, c = params
            copy_text = (
                f"log₁₀(y) = {_format_number(m)}log₁₀(x) "
                f"{'−' if c < 0 else '+'} {_format_number(abs(c))}\n"
                f"y = {_format_number(10.0**c)}x^({_format_number(m)})"
            )
        elif model == "Power":
            a, b, c = params
            copy_text = (
                f"y = {_format_number(a)}x^({_format_number(b)}) "
                f"{'−' if c < 0 else '+'} {_format_number(abs(c))}"
            )
        elif model == "Gaussian":
            a, mu, sigma, c = params
            copy_text = (
                f"y = {_format_number(a)}e^(-0.5((x − {_format_number(mu)})/"
                f"{_format_number(abs(sigma))})²) "
                f"{'−' if c < 0 else '+'} {_format_number(abs(c))}"
            )
        elif model == "Sine":
            a, frequency, phase, c = params
            phase_sign = "−" if phase < 0 else "+"
            copy_text = (
                f"y = {_format_number(a)}sin(2π({_format_number(frequency)})x "
                f"{phase_sign} {_format_number(abs(phase))}) "
                f"{'−' if c < 0 else '+'} {_format_number(abs(c))}"
            )
        elif model == "Fourier":
            x_origin = float(np.min(x))
            x_span = float(np.max(x) - np.min(x)) or 1.0
            terms = max(0, (len(params) - 1) // 2)
            math_terms: list[tuple[float, str]] = [(params[0], "")]
            for term in range(1, terms + 1):
                angle = "θ" if term == 1 else f"{term}θ"
                math_terms.append((params[2 * term - 1], f"sin({angle})"))
                math_terms.append((params[2 * term], f"cos({angle})"))
            copy_text = (
                f"θ = 2π(x − {_format_number(x_origin)})/{_format_number(x_span)}\n"
                f"y = {_format_math_sum(math_terms)}"
            )
        else:
            copy_text = equation

    if diagnostics and report is None and model in {"Linear", "Polynomial"} and required_point is None and len(params) <= 21:
        names = ["m", "c"] if model == "Linear" else [f"x^{i}" if i else "constant" for i in reversed(range(len(params)))]
        report = summarize(y, y_fit, {
            "names": names, "params": params, "free": list(range(len(params))),
            "design": np.vander(x, len(params)), "grid": np.vander(curve_x, len(params)),
        }, sigma=sigma, method="Weighted least squares" if sigma is not None else "Ordinary least squares", linear=True)

    return FitResult(
        report=report,
        model=model,
        params=params,
        x_sorted=[float(v) for v in x],
        y_fit=[float(v) for v in y_fit],
        residuals=[float(v) for v in (y - y_fit)],
        r_squared=_r_squared(
            np.log10(y) if model == "Log-log linear" else y,
            np.log10(y_fit) if model == "Log-log linear" else y_fit,
        ),
        pearson_r=_pearson_r(
            np.log10(y) if model == "Log-log linear" else y,
            np.log10(y_fit) if model == "Log-log linear" else y_fit,
        ),
        equation=equation,
        curve_x=[float(v) for v in curve_x],
        curve_y=[float(v) for v in curve_y],
        copy_text=copy_text,
    )
