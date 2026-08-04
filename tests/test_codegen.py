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
