"""Constrained, bounded numerical fits and local parameter inference."""
from __future__ import annotations

import math

import numpy as np
from scipy.stats import norm, t

from figurecheck.core.models import RegressionReport


def custom_solver(x, y, curve_x, config, sigma=None):
    """Self-contained so the exact optimizer is also available in Python exports."""
    import ast
    import json
    import re
    import numpy as np
    from scipy.optimize import least_squares

    if len(config) > 4096:
        raise ValueError("The regression settings are too long.")
    try:
        settings = json.loads(config or "{}")
    except (RecursionError, ValueError):
        raise ValueError("Reset the parameter table and enter the equation again.") from None
    if not isinstance(settings, dict) or not isinstance(settings.get("expression", ""), str):
        raise ValueError("Enter a model such as a * (1 - exp(-b*x)) + c.")
    expression = re.sub(r"^y\s*=\s*", "", settings.get("expression", "").strip(), flags=re.I)
    if not expression or len(expression) > 350 or not expression.isascii() or "#" in expression or "\n" in expression:
        raise ValueError("Enter an equation of up to 350 characters using x and named coefficients.")
    functions = {"sin": np.sin, "cos": np.cos, "tan": np.tan, "exp": np.exp,
                 "log": np.log, "ln": np.log, "log10": np.log10, "sqrt": np.sqrt,
                 "abs": np.abs, "tanh": np.tanh, "sinh": np.sinh, "cosh": np.cosh}
    binary = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply,
              ast.Div: np.divide, ast.Pow: np.power}
    try:
        tree = ast.parse(expression.replace("^", "**"), mode="eval")
    except (ValueError, SyntaxError, RecursionError):
        raise ValueError("Use * for multiplication. Check the parentheses, powers and function names.") from None
    if sum(1 for _ in ast.walk(tree)) > 96:
        raise ValueError("Simplify the equation to fewer than 96 elements.")
    names, variables = [], set()

    # Compile only the numeric operations here. No Python evaluation, attributes or indexing.
    def operation(node):
        if isinstance(node, ast.Name):
            key = node.id
            variables.add(key)
            if key == "x":
                return lambda values, p: values
            if key in {"pi", "e"}:
                value = np.pi if key == "pi" else np.e
                return lambda values, p: value
            if key in functions or not re.fullmatch(r"[a-zA-Z][a-zA-Z_0-9]{0,22}", key) or key == "y":
                raise ValueError("Use short coefficient names such as a, tau, or offset. Reserve x for the input.")
            if key not in names:
                names.append(key)
            index = names.index(key)
            return lambda values, p: p[index]
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            try:
                number = float(node.value)
            except OverflowError:
                raise ValueError("Use finite constants.") from None
            if not np.isfinite(number):
                raise ValueError("Use finite constants.")
            return lambda values, p: number
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            sign = 1 if isinstance(node.op, ast.UAdd) else -1
            inner = operation(node.operand)
            return lambda values, p: sign * inner(values, p)
        if isinstance(node, ast.BinOp) and type(node.op) in binary:
            left, right = operation(node.left), operation(node.right)
            op = binary[type(node.op)]
            return lambda values, p: op(left(values, p), right(values, p))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in functions and not node.keywords and len(node.args) == 1):
            inner = operation(node.args[0])
            fn = functions[node.func.id]
            return lambda values, p: fn(inner(values, p))
        raise ValueError("Unsupported expression. Use x, coefficients, numbers, +, -, *, /, ^ and math functions.")

    evaluate = operation(tree.body)
    if "x" not in variables or not 1 <= len(names) <= 10:
        raise ValueError("Include x and 1 to 10 named coefficients. For a fully specified curve use Manual function.")
    parameters = settings.get("parameters", {})
    if not isinstance(parameters, dict):
        raise ValueError("Check the coefficient table.")
    starts, lower, upper, free = [], [], [], []
    for i, name in enumerate(names):
        item = parameters.get(name, {})
        if not isinstance(item, dict) or type(item.get("fixed", False)) is not bool:
            raise ValueError(f"Check the settings for {name}.")

        def numeric(key, default):
            value = item.get(key)
            if value is None or value == "":
                return default
            try:
                v = float(value)
            except (TypeError, ValueError, OverflowError):
                raise ValueError(f"Check {name}: {key} must be a finite number.") from None
            if isinstance(value, bool) or not np.isfinite(v):
                raise ValueError(f"Check {name}: {key} must be a finite number.")
            return v

        start = numeric("start", 1.)
        lo, hi = numeric("min", -np.inf), numeric("max", np.inf)
        fixed = item.get("fixed", False)
        if not lo <= start <= hi or (lo == hi and not fixed):
            raise ValueError(f"Check {name}: the start must lie between its bounds. Use Fix for a known value.")
        starts.append(start)
        if not fixed:
            free.append(i)
            lower.append(lo)
            upper.append(hi)

    if len(x) <= len(free):
        raise ValueError(f"Use more than {len(free)} points or fix a coefficient.")
    if len(x) > 50000:
        raise ValueError("Narrow the range to at most 50,000 points for custom optimization.")
    if sigma is not None and (np.shape(sigma) != x.shape or not np.all(np.isfinite(sigma)) or np.any(sigma <= 0)):
        raise ValueError("Select a positive, finite Y standard uncertainty for every included point.")
    weights = 1. if sigma is None else 1. / sigma
    full = np.asarray(starts, dtype=float)

    def predict(values, p):
        with np.errstate(all="ignore"):
            result = np.broadcast_to(evaluate(values, p), values.shape)
        if not np.isfinite(result).all():
            raise ValueError("The model is undefined in this X range. Check the formula, starts and bounds.")
        return result

    def objective(v):
        full[free] = v
        with np.errstate(all="ignore"):
            residuals = (predict(x, full) - y) * weights
        if not np.isfinite(residuals).all():
            raise ValueError("Recheck the scales of the measurements, uncertainties and parameters.")
        return residuals

    iterations, limited, stop = 0, [], "All coefficients fixed"
    if free:
        try:
            solution = least_squares(objective, full[free], bounds=(lower, upper), x_scale="jac",
                                     ftol=1e-12, xtol=1e-12, gtol=1e-12,
                                     max_nfev=min(800, max(48, 3000000 // (len(x) * len(free)))))
        except (FloatingPointError, OverflowError, np.linalg.LinAlgError):
            raise ValueError("The fit was unstable. Check starting values and scales.") from None
        if not solution.success or not np.isfinite(solution.x).all():
            raise ValueError("The fit did not converge. Try closer starting values or tighter bounds.")
        full[free] = solution.x
        limited = [names[i] for i, active in zip(free, solution.active_mask) if active]
        stop = {1: "Gradient tolerance", 2: "Cost tolerance", 3: "Step tolerance",
                4: "Cost and step tolerance"}.get(solution.status, "Converged")
        iterations = int(solution.nfev)
    baseline = np.asarray(predict(x, full))
    curve = np.asarray(predict(curve_x, full))

    def derivatives(values):
        columns = []
        for i in free:
            delta = np.cbrt(np.finfo(float).eps) * max(abs(full[i]), 1.e-4)
            step = np.zeros_like(full)
            step[i] = delta
            try:
                column = (predict(values, full + step) - predict(values, full - step)) / (2 * delta)
            except ValueError:
                column = np.full(len(values), np.nan)
            columns.append(column)
        return np.column_stack(columns) if columns else np.empty((len(values), 0))

    return dict(params=full, names=names, free=free, fitted=baseline, curve=curve,
                expression=expression, stop=stop, iterations=iterations, limited=limited,
                design=derivatives(x), grid=derivatives(curve_x))


def orthogonal_line(x, y, sx, sy):
    """Profile out the true X positions for a straight line with known independent errors."""
    import numpy as np
    from scipy.optimize import minimize_scalar

    if (sx is None or sy is None or np.shape(sx) != x.shape or np.shape(sy) != x.shape
            or not np.all(np.isfinite(sx)) or not np.all(np.isfinite(sy))
            or np.any(sx <= 0) or np.any(sy <= 0)):
        raise ValueError("Orthogonal regression needs positive, symmetric X and Y standard uncertainties.")
    x0, y0 = np.mean(x), np.mean(y)
    xs, ys = np.std(x), np.std(y)
    if not xs or not ys:
        raise ValueError("Orthogonal regression needs variation in both X and Y.")
    u, v, dx, dy = (x-x0)/xs, (y-y0)/ys, sx/xs, sy/ys

    def objective(theta, coefficients=False):
        a, b = np.sin(theta), np.cos(theta)
        variance = (a * dx)**2 + (b * dy)**2
        d = b*v - a*u
        c = np.average(d, weights=1/variance)
        if coefficients:
            slope = float(a/b * ys/xs)
            return slope, float(y0 + c*ys/b - slope*x0)
        return float(np.sum((d-c)**2 / variance))

    # Parameterizing by angle keeps the search finite for nearly vertical slopes.
    angles = np.linspace(-np.pi/2, np.pi/2, 81)
    costs = np.asarray([objective(value) for value in angles])
    if not np.isfinite(costs).all() or np.ptp(costs) <= 1.e-12 * max(1., np.max(costs)):
        raise ValueError("There is no identifiable line direction for these measurements.")
    local = np.flatnonzero((costs[:-1] <= np.roll(costs[:-1], -1)) &
                           (costs[:-1] <= np.roll(costs[:-1], 1)))
    step = angles[1]-angles[0]
    best = min((minimize_scalar(objective, bounds=(angles[i]-step, angles[i]+step),
                                method="bounded", options={"xatol": 1.e-13}) for i in local[:12]),
               key=lambda result: result.fun)
    if not best.success or abs(np.cos(best.x)) < 1.e-7:
        raise ValueError("The orthogonal solution is near vertical. Try exchanging X and Y.")
    m, c = objective(best.x, True)
    effective = np.hypot(sy, m*sx)
    corrected = x + m*(sx/effective)**2 * (y - (m*x+c))
    return m, c, corrected, effective


def summarize(y, fitted, solution, *, sigma=None, method="Least squares", linear=False):
    """First-order parameter covariance and pointwise, not simultaneous, intervals."""
    names, free = tuple(solution["names"]), tuple(solution["free"])
    params = tuple(float(v) for v in solution["params"])
    n, p = len(y), len(free)
    df = n - p
    residual = np.asarray(y) - fitted
    scaled = residual if sigma is None else residual / sigma
    rss = float(scaled @ scaled)
    rmse = float(np.sqrt(np.mean(residual ** 2)))
    absolute = sigma is not None
    likelihood = None
    if absolute:
        likelihood = rss + 2 * float(np.log(sigma).sum()) + n * math.log(2 * math.pi)
    elif rss > np.finfo(float).eps ** 2 * max(float(y @ y), 1e-300):
        likelihood = n * (math.log(2 * math.pi * rss / n) + 1.)
    k = p + int(not absolute)
    aicc = (likelihood + 2*k + 2*k*(k+1)/(n-k-1)) if likelihood is not None and n > k+1 else None
    bic = likelihood + k * math.log(n) if likelihood is not None else None
    rank, condition = 0, None
    warning = ""
    limits = solution.get("limited", ())
    cov, stderr, intervals, mean_band, prediction, influence = (), (), (), (), (), ()
    spread = None
    design = solution["design"]
    grid = solution["grid"]
    if sigma is not None:
        design = design / sigma[:, None]
    if p and np.isfinite(design).all() and np.isfinite(grid).all():
        # Compare normalized columns so changing units alone does not imply degeneracy.
        scales = np.linalg.norm(design, axis=0)
        scales[scales == 0] = 1.
        u, singular, vt = np.linalg.svd(design / scales, full_matrices=False)
        rank = int((singular > singular[0] * max(n, p) * np.finfo(float).eps).sum())
        if rank == p and singular[-1] > 0:
            condition = float(singular[0] / singular[-1])
    if method == "Orthogonal distance":
        aicc = bic = None
    if limits:
        warning = "Bound reached for " + ", ".join(limits) + ". Ordinary intervals are unreliable."
    elif p and (rank < p or condition is None or condition > 1.e8):
        warning = "The coefficients cannot be distinguished reliably. Fix a parameter or simplify the model."
    elif df <= 0:
        warning = "More independent observations are needed to estimate uncertainty."
    elif p:
        variance = 1. if absolute else rss / df
        spread = float(np.sqrt(rss / df)) if not absolute else None
        critical = float(norm.ppf(.975) if absolute else t.ppf(.975, df))
        basis = (vt.T / singular) / scales[:, None]
        covariance = (basis @ basis.T) * variance
        if np.isfinite(covariance).all():
            cov = tuple(tuple(map(float, row)) for row in covariance)
            stderr = tuple(float(v) for v in np.sqrt(np.maximum(0, np.diag(covariance))))
            intervals = tuple((params[i]-critical*se, params[i]+critical*se) for i, se in zip(free, stderr))
            var_curve = np.maximum(np.einsum("ij,jk,ik->i", grid, covariance, grid), 0)
            mean_band = tuple(map(float, critical * np.sqrt(var_curve)))
            if not absolute:
                prediction = tuple(map(float, critical * np.sqrt(var_curve + variance)))
            if linear and rss > 0:
                h = np.sum(u * u, axis=1)
                denom = p * (rss / df) * (1 - h) ** 2
                cooks = np.divide(scaled ** 2 * h, denom, out=np.full_like(scaled, np.nan), where=denom > 0)
                influence = tuple(float(v) if np.isfinite(v) else None for v in cooks)
        else:
            warning = "The parameter covariance overflowed. Rescale X and Y."
    return RegressionReport(
        method=method, names=names, free=free, estimates=params, stderr=stderr, intervals=intervals,
        covariance=cov, dof=df, rmse=rmse, residual_sd=spread,
        reduced_chi2=rss/df if absolute and df > 0 else None,
        aicc=aicc if not warning else None, bic=bic if not warning else None,
        rank=rank, condition=condition, evaluations=solution.get("iterations", 0),
        stop=solution.get("stop", "Linear least squares"), warning=warning,
        mean_band=mean_band, prediction_band=prediction, cooks=influence,
    )
