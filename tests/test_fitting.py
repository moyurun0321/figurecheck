import numpy as np

from figurecheck.core.fitting import fit_curve


def test_linear_fit_recovers_simple_line():
    x = np.array([0, 1, 2, 3, 4], dtype=float)
    y = 2 * x + 1
    fit = fit_curve(x, y, "Linear")
    assert fit is not None
    assert abs(fit.params[0] - 2) < 1e-10
    assert abs(fit.params[1] - 1) < 1e-10
    assert fit.r_squared is not None
    assert fit.r_squared > 0.999999


def test_polynomial_fit_returns_degree_three_params():
    x = np.linspace(-2, 2, 9)
    y = x**2 + 2 * x + 3
    fit = fit_curve(x, y, "Polynomial", polynomial_degree=2)
    assert fit is not None
    assert len(fit.params) == 3
    assert fit.r_squared is not None
    assert fit.r_squared > 0.999999
    assert len(fit.curve_x) >= 400
    assert len(fit.curve_y) == len(fit.curve_x)


def test_polynomial_copy_keeps_reproducible_precision():
    x = np.linspace(-2, 2, 13)
    y = 1.234567890123 * x**2 - 0.765432109876 * x + 4.56789012345

    fit = fit_curve(x, y, "Polynomial", polynomial_degree=2)

    assert fit is not None
    assert "1.23456789012" in fit.copy_text
    assert "np.polyval" in fit.copy_text


def test_manual_function_is_evaluated_safely_and_drawn_smoothly():
    x = np.linspace(0, 2 * np.pi, 12)
    y = np.sin(x) + 0.5 * x

    fit = fit_curve(x, y, "Manual function", manual_function="sin(x) + 0.5*x")

    assert fit is not None
    assert fit.r_squared is not None and fit.r_squared > 0.999999
    assert len(fit.curve_x) >= 400
    assert "def fitted_y" in fit.copy_text
    assert fit_curve(x, y, "Manual function", manual_function="__import__('os').system('dir')") is None


def test_cubic_spline_uses_user_segment_boundaries():
    x = np.linspace(0, 12, 25)
    y = np.sin(x / 2) + x / 5

    fit = fit_curve(x, y, "Cubic spline", spline_boundaries="2, 5, 8, 10")

    assert fit is not None
    assert fit.x_sorted[0] >= 2
    assert fit.x_sorted[-1] <= 10
    assert fit.curve_x[0] == 2
    assert fit.curve_x[-1] == 10
    assert "3 segments" in fit.equation
    assert "BSpline" in fit.copy_text


def test_polynomial_fit_allows_degree_above_ten():
    x = np.linspace(-1, 1, 18)
    y = x**4 - 0.5 * x**2 + 2

    fit = fit_curve(x, y, "Polynomial", polynomial_degree=12)

    assert fit is not None
    assert len(fit.params) == 13


def test_polynomial_fit_allows_degree_above_previous_cap():
    x = np.linspace(-1, 1, 35)
    y = x**4 - 0.5 * x**2 + 2

    fit = fit_curve(x, y, "Polynomial", polynomial_degree=30)

    assert fit is not None
    assert len(fit.params) == 31


def test_fit_reports_pearson_correlation():
    x = np.linspace(0, 5, 20)
    y = 3 * x + 2

    fit = fit_curve(x, y, "Linear")

    assert fit is not None
    assert fit.pearson_r is not None
    assert fit.pearson_r > 0.999999


def test_fourier_fit_recovers_simple_wave():
    x = np.linspace(0, 10, 80)
    y = 2 + np.sin(2 * np.pi * (x - np.min(x)) / (np.max(x) - np.min(x)))

    fit = fit_curve(x, y, "Fourier", polynomial_degree=1)

    assert fit is not None
    assert fit.r_squared is not None
    assert fit.r_squared > 0.999999


def test_fourier_fit_allows_terms_above_previous_cap():
    x = np.linspace(0, 10, 80)
    y = 2 + np.sin(2 * np.pi * (x - np.min(x)) / (np.max(x) - np.min(x)))

    fit = fit_curve(x, y, "Fourier", polynomial_degree=30)

    assert fit is not None
    assert len(fit.params) == 61


def test_added_fit_models_return_results_for_valid_data():
    x = np.linspace(1, 8, 30)

    assert fit_curve(x, 2 * np.log(x) + 1, "Logarithmic") is not None
    assert fit_curve(x, 3 * x**1.5 + 2, "Power") is not None
    assert fit_curve(x, 5 * np.exp(-0.5 * ((x - 4) / 1.2) ** 2) + 1, "Gaussian") is not None
