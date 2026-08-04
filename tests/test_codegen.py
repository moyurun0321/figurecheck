from figurecheck.core.codegen import generate_matplotlib_script
from figurecheck.core.models import FigureSpec


def test_codegen_uses_excel_loader_and_preserves_table_selection() -> None:
    spec = FigureSpec(x_col="x", y_col="y", table_highlight_rows=("2", "4"))

    script = generate_matplotlib_script("measurements.xlsx", spec)

    assert "pd.read_excel(table_path)" in script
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
