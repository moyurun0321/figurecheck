import numpy as np
import pytest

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
    assert "x²" in fit.copy_text
    assert "import numpy" not in fit.copy_text


def test_linear_fit_can_be_forced_through_origin():
    x = np.asarray([1.0, 2.0, 3.0, 4.0])
    y = np.asarray([2.2, 3.9, 6.1, 7.8])

    fit = fit_curve(x, y, "Linear", force_point=True, fit_point_x=0.0, fit_point_y=0.0)

    assert fit is not None
    assert np.polyval(fit.params, 0.0) == pytest.approx(0.0, abs=1e-12)
    assert "passes through (0, 0)" in fit.equation


def test_polynomial_fit_can_be_forced_through_arbitrary_point():
    x = np.linspace(-3, 3, 15)
    y = x**2 + 0.4 * x + 2

    fit = fit_curve(x, y, "Polynomial", polynomial_degree=4, force_point=True, fit_point_x=0, fit_point_y=1)

    assert fit is not None
    assert np.polyval(fit.params, 0.0) == pytest.approx(1.0, abs=1e-10)


def test_fourier_and_spline_constraints_are_exact():
    x = np.linspace(0, 10, 30)
    y = np.sin(x) + 0.1 * x

    fourier = fit_curve(x, y, "Fourier", polynomial_degree=3, force_point=True, fit_point_x=0.0, fit_point_y=2.0)
    spline = fit_curve(
        x,
        y,
        "Cubic spline",
        spline_boundaries="0, 3, 7, 10",
        force_point=True,
        fit_point_x=5.0,
        fit_point_y=1.5,
    )

    assert fourier is not None
    assert fourier.curve_y[0] == pytest.approx(2.0, abs=1e-10)
    assert spline is not None
    assert np.interp(5.0, spline.curve_x, spline.curve_y) == pytest.approx(1.5, abs=2e-4)


def test_manual_function_constraint_must_already_be_satisfied():
    x = np.linspace(0, 4, 10)
    y = 2 * x + 1

    assert fit_curve(
        x, y, "Manual function", manual_function="2*x + 1", force_point=True, fit_point_x=0, fit_point_y=1
    ) is not None
    assert fit_curve(
        x, y, "Manual function", manual_function="2*x + 1", force_point=True, fit_point_x=0, fit_point_y=0
    ) is None


def test_manual_function_is_evaluated_safely_and_drawn_smoothly():
    x = np.linspace(0, 2 * np.pi, 12)
    y = np.sin(x) + 0.5 * x

    fit = fit_curve(x, y, "Manual function", manual_function="sin(x) + 0.5*x")

    assert fit is not None
    assert fit.r_squared is not None and fit.r_squared > 0.999999
    assert len(fit.curve_x) >= 400
    assert fit.copy_text == "y = sin(x) + 0.5*x"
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
    assert "3 regions" in fit.equation
    assert "for 2 ≤ x" in fit.copy_text
    assert "x ≤ 5" in fit.copy_text
    assert "import" not in fit.copy_text


def test_cubic_spline_gives_short_regions_local_support():
    x = np.arange(0.0, 149.0)
    y = 10.0 + 0.2 * x
    local = (x >= 50) & (x <= 57)
    y[local] -= 4.0 * np.sin(np.pi * (x[local] - 50.0) / 7.0)

    fit = fit_curve(x, y, "Cubic spline", spline_boundaries="0, 5, 50, 58, 135, 142, 148")

    assert fit is not None
    predicted = np.interp(x[local], fit.curve_x, fit.curve_y)
    assert np.sqrt(np.mean((predicted - y[local]) ** 2)) < 0.8


def test_cubic_spline_remains_twice_differentiable_at_support_knots():
    from figurecheck.core.fitting import _fit_cubic_spline

    x = np.arange(0.0, 149.0)
    y = np.sin(x / 12.0) + 0.02 * x
    _, _, spline, _ = _fit_cubic_spline(x, y, "0, 5, 50, 58, 135, 142, 148")

    for knot in sorted(set(spline.t[4:-4])):
        epsilon = 1e-7 * max(1.0, abs(float(knot)))
        assert spline(knot - epsilon, nu=1) == pytest.approx(spline(knot + epsilon, nu=1), abs=1e-5)
        assert spline(knot - epsilon, nu=2) == pytest.approx(spline(knot + epsilon, nu=2), abs=1e-5)


@pytest.mark.parametrize("model,degree", [("Linear", 2), ("Polynomial", 4), ("Fourier", 3), ("Cubic spline", 2)])
def test_required_fit_point_can_also_require_slope(model, degree):
    x = np.linspace(0, 10, 40)
    y = np.sin(x) + 0.2 * x
    fit = fit_curve(
        x,
        y,
        model,
        polynomial_degree=degree,
        spline_boundaries="0, 3, 7, 10",
        force_point=True,
        fit_point_x=5.0,
        fit_point_y=2.0,
        force_slope=True,
        fit_slope=-0.25,
    )

    assert fit is not None
    center = np.interp(5.0, fit.curve_x, fit.curve_y)
    step = 1e-3
    left = np.interp(5.0 - step, fit.curve_x, fit.curve_y)
    right = np.interp(5.0 + step, fit.curve_x, fit.curve_y)
    assert center == pytest.approx(2.0, abs=2e-4)
    assert (right - left) / (2 * step) == pytest.approx(-0.25, abs=0.03)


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
    assert fit_curve(x, 4 * x**1.75, "Log-log linear") is not None
    assert fit_curve(x, 3 * x**1.5 + 2, "Power") is not None
    assert fit_curve(x, 5 * np.exp(-0.5 * ((x - 4) / 1.2) ** 2) + 1, "Gaussian") is not None


def test_log_log_linear_fit_recovers_power_relation_and_copy_text():
    x = np.geomspace(0.1, 100.0, 40)
    y = 2.5 * x**1.75

    fit = fit_curve(x, y, "Log-log linear")

    assert fit is not None
    assert fit.params[0] == pytest.approx(1.75, abs=1e-12)
    assert fit.params[1] == pytest.approx(np.log10(2.5), abs=1e-12)
    assert fit.r_squared == pytest.approx(1.0, abs=1e-12)
    assert "log₁₀(y)" in fit.equation
    assert "log₁₀(y)" in fit.copy_text
    assert "y = 2.5x^(1.75)" in fit.copy_text


def test_log_log_linear_fit_requires_positive_values():
    assert fit_curve([0, 1, 2], [1, 2, 3], "Log-log linear") is None
    assert fit_curve([1, 2, 3], [-1, 2, 3], "Log-log linear") is None
