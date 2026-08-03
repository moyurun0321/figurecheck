from __future__ import annotations

import math
from typing import Callable

import numpy as np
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


def _fourier_design_matrix(x: np.ndarray, terms: int) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    span = float(np.max(x) - np.min(x)) or 1.0
    phase = 2 * np.pi * (x - float(np.min(x))) / span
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


def fit_curve(
    x_values: list[float] | np.ndarray,
    y_values: list[float] | np.ndarray,
    model: FitModel,
    polynomial_degree: int = 2,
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

    if model == "Linear":
        if len(x) < 2:
            return None
        m, b = np.polyfit(x, y, 1)
        y_fit = m * x + b
        equation = f"y = {m:.4g}x + {b:.4g}"
        params = (float(m), float(b))

    elif model == "Polynomial":
        degree = max(2, min(int(polynomial_degree), len(x) - 1))
        coeffs = np.polyfit(x, y, degree)
        y_fit = np.polyval(coeffs, x)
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
        a, f, phi, c = params_arr
        equation = f"y = {a:.4g} sin(2π·{f:.4g}x + {phi:.4g}) + {c:.4g}"
        params = tuple(float(v) for v in params_arr)

    elif model == "Fourier":
        if len(x) < 5:
            return None
        terms = max(1, min(int(polynomial_degree), (len(x) - 2) // 2))
        design = _fourier_design_matrix(x, terms)
        try:
            params_arr, *_ = np.linalg.lstsq(design, y, rcond=None)
        except np.linalg.LinAlgError:
            return None
        y_fit = design @ params_arr
        equation = f"y = Fourier series ({terms} term{'s' if terms != 1 else ''})"
        params = tuple(float(v) for v in params_arr)

    else:
        return None

    return FitResult(
        model=model,
        params=params,
        x_sorted=[float(v) for v in x],
        y_fit=[float(v) for v in y_fit],
        residuals=[float(v) for v in (y - y_fit)],
        r_squared=_r_squared(y, y_fit),
        pearson_r=_pearson_r(y, y_fit),
        equation=equation,
    )
