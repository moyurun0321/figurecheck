from figurecheck.core.codegen import generate_matplotlib_script
from figurecheck.core.models import FigureSpec


def test_generated_script_preserves_exclusions_and_legend_choices(monkeypatch):
    import matplotlib.pyplot as plt
    import pytest

    monkeypatch.setattr(plt, "show", lambda: None)
    spec = FigureSpec(x_col="x", y_col="y", fit_model="Linear", data_label="Stars",
                      excluded_fit_rows=("12",), show_data_legend=False, show_legend=True)
    source = generate_matplotlib_script(None, spec, embedded_csv="x,y\n0,1\n1,3\n2,50\n3,7\n4,9\n",
                                        row_labels=["10", "11", "12", "13", "14"])
    namespace = {}
    try:
        exec(compile(source, "exported.py", "exec"), namespace)
        assert namespace["m"] == pytest.approx(2)
        assert namespace["b"] == pytest.approx(1)
        labels = [text.get_text() for text in namespace["ax"].get_legend().get_texts()]
        assert "Stars" not in labels
        assert "Excluded from fit" in labels
        assert namespace["df"].loc["12", "y"] == 50
    finally:
        if "fig" in namespace:
            plt.close(namespace["fig"])


def test_codegen_uses_excel_loader_and_preserves_table_selection() -> None:
    spec = FigureSpec(x_col="x", y_col="y", table_highlight_rows=("2", "4"))

    script = generate_matplotlib_script("measurements.xlsx", spec)

    assert "pd.read_excel(table_path, sheet_name=None)" in script
    assert "worksheet_col = 'Worksheet'" in script
    assert "table_highlight_rows = set(['2', '4'])" in script
    assert 'label=table_highlight_label if not table_highlight_label_used else "_nolegend_"' in script
    compile(script, "generated_figure.py", "exec")


def test_codegen_preserves_gradient_bound_overlay() -> None:
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        yerr_col="dy",
        show_gradient_bounds=True,
    )

    script = generate_matplotlib_script("measurements.csv", spec)

    assert "def gradient_bound_lines" in script
    assert "Minimum gradient (m_min =" in script
    assert "Maximum gradient (m_max =" in script
    compile(script, "generated_figure.py", "exec")


def test_generated_gradient_algorithm_matches_core_and_manual_checks(monkeypatch):
    import matplotlib.pyplot as plt
    import numpy as np
    import pytest
    from dataclasses import replace
    from figurecheck.core.statistics import gradient_uncertainty

    monkeypatch.setattr(plt, "show", lambda: None)
    spec = FigureSpec(x_col="x", y_col="y", yerr_col="dy", show_gradient_bounds=True)
    for current in (spec, replace(spec, gradient_mode="Manual", gradient_min_slope=1,
                                  gradient_max_slope=1.1, gradient_min_intercept=0, gradient_max_intercept=0)):
        namespace = {}
        source = generate_matplotlib_script(None, current, embedded_csv="x,y,dy\n0,0,1\n1,2,.05\n2,2,1\n")
        try:
            exec(compile(source, "exported.py", "exec"), namespace)
            legend = namespace["ax"].get_legend()
            assert not any("Bars missed" in text.get_text() for text in legend.get_texts())
            for y in ([0, 2, 2], [0, 3, 2]):
                x = np.array([0., 1., 2.])
                errors = np.array([1., .05, 1.]) if y[1] == 2 else np.array([.1] * 3)
                core = gradient_uncertainty(x, y, errors, **current.gradient_options())
                exported = namespace["gradient_bound_lines"](x, np.array(y), errors)
                if core.minimum_gradient is None:
                    assert exported is None
                else:
                    assert exported[3] == pytest.approx(core.minimum_gradient)
                    assert exported[4] == pytest.approx(core.maximum_gradient)
                    assert tuple(exported[5][0]) == core.minimum_missed_indices
                    assert bool(exported[6]) == core.acceptable
        finally:
            if "fig" in namespace:
                plt.close(namespace["fig"])


def test_codegen_preserves_y_range_legend_and_outlier_baseline() -> None:
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        y_range_min=2.0,
        y_range_max=8.0,
        legend_location="lower right",
        highlight_outliers=True,
        outlier_baseline="Linear trend",
    )

    script = generate_matplotlib_script("measurements.csv", spec)

    assert "y_range_min = 2.0" in script
    assert "y_range_max = 8.0" in script
    assert "ax.set_ylim(bottom=y_range_min, top=y_range_max)" in script
    assert "outlier_baseline = baseline_y if False else None" in script
    assert "ax.legend(loc='lower right'" in script
    compile(script, "generated_figure.py", "exec")


def test_codegen_draws_dense_polynomial_curve() -> None:
    script = generate_matplotlib_script(
        "measurements.csv",
        FigureSpec(x_col="x", y_col="y", fit_model="Polynomial", polynomial_degree=4),
    )

    assert "curve_x = np.linspace" in script
    assert "np.polyval(coeffs, curve_x)" in script
    compile(script, "generated_figure.py", "exec")


def test_codegen_preserves_required_fit_point() -> None:
    script = generate_matplotlib_script(
        "measurements.csv",
        FigureSpec(
            x_col="x",
            y_col="y",
            fit_model="Polynomial",
            polynomial_degree=4,
            force_fit_point=True,
            fit_point_x=0.0,
            fit_point_y=1.0,
            force_fit_slope=True,
            fit_slope=0.25,
            show_fit_point=False,
            data_label="Measurements",
        ),
    )

    assert "force_fit_point = True" in script
    assert "fit_point_x = 0.0" in script
    assert "fit_point_y = 1.0" in script
    assert "force_fit_slope = True" in script
    assert "fit_slope = 0.25" in script
    assert "show_fit_point = False" in script
    assert "data_label = 'Measurements'" in script
    assert "def constrained_lstsq" in script
    compile(script, "generated_constrained_fit.py", "exec")


def test_codegen_supports_spline_and_safe_manual_functions() -> None:
    spline_script = generate_matplotlib_script(
        "measurements.csv",
        FigureSpec(
            x_col="x",
            y_col="y",
            fit_model="Cubic spline",
            spline_boundaries="0, 5, 10",
        ),
    )
    manual_script = generate_matplotlib_script(
        "measurements.csv",
        FigureSpec(
            x_col="x",
            y_col="y",
            fit_model="Manual function",
            manual_function="sin(x) + 0.5*x",
        ),
    )

    assert "weighted_design" in spline_script
    assert "support_count" in spline_script
    assert "boundary_text = '0, 5, 10'" in spline_script
    assert "return np.sin(x) + 0.5 * x" in manual_script
    compile(spline_script, "generated_spline.py", "exec")
    compile(manual_script, "generated_manual.py", "exec")


def test_codegen_supports_log_log_linear_fit() -> None:
    script = generate_matplotlib_script(
        "measurements.csv",
        FigureSpec(x_col="x", y_col="y", fit_model="Log-log linear"),
    )

    assert 'fit_model == "Log-log linear"' in script
    assert "log_x = np.log10(x)" in script
    assert "np.power(10.0, c) * np.power(curve_x, m)" in script
    compile(script, "generated_log_log_fit.py", "exec")
