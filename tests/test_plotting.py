import numpy as np
import pandas as pd
import pytest

from figurecheck.core.models import FigureSpec
from figurecheck.core.plotting import create_figure


@pytest.mark.parametrize("width, other_fits", [(1600, None), (650, ()), (1000, ())])
def test_high_degree_legend_does_not_displace_the_plot(width, other_fits):
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    x = np.arange(30) / 2
    df = pd.DataFrame({"x": x, "y": 4 + x * 2.5 + np.sin(4 * x)})
    spec = FigureSpec(x_col="x", y_col="y", fit_model="Polynomial", polynomial_degree=15,
                      width_px=width, dpi=100, other_fits=other_fits, data_label="W" * 180)
    fig, fit = create_figure(df, spec)
    FigureCanvasAgg(fig).draw()
    ax = fig.axes[0]
    legend = ax.get_legend()
    assert "Polynomial degree 15" in [t.get_text() for t in legend.get_texts()]
    assert len(fit.equation) > 100 and len(fit.copy_text) > 100
    assert ax.bbox.width > .8 * fig.bbox.width
    assert legend.get_window_extent().width < ax.bbox.width * .75
    assert ax.bbox.contains(*legend.get_window_extent().get_points()[0])


def test_custom_fit_label_is_used_in_legend():
    df = pd.DataFrame({"x": [0, 1, 2, 3], "y": [1, 3, 5, 7]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Linear",
        fit_label="My fitted line",
    )

    fig, fit = create_figure(df, spec)

    assert fit is not None
    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "My fitted line" in labels


def test_primary_data_legend_label_is_customizable():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 2, 4]})

    fig, _ = create_figure(df, FigureSpec(x_col="x", y_col="y", data_label="Measurements"))

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Measurements" in labels
    assert "Data" not in labels


@pytest.mark.parametrize("graph_type", ["Scatter", "Line", "Error bar"])
def test_data_legend_entry_can_be_hidden_without_hiding_data_or_fit(graph_type):
    df = pd.DataFrame({"x": [0, 1, 2, 3], "y": [1, 3, 5, 7], "dy": [0.1] * 4})
    fig, fit = create_figure(df, FigureSpec(
        x_col="x", y_col="y", yerr_col="dy", graph_type=graph_type,
        fit_model="Linear", show_data_legend=False,
    ))
    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Data" not in labels
    assert fit.equation in labels
    points = [artist for artist in fig.axes[0].get_children() if hasattr(artist, "_figurecheck_rows")]
    assert len(points) == 1
    assert len(points[0]._figurecheck_rows) == 4
    assert points[0]._figurecheck_series == "Data"


def test_hiding_the_whole_legend_preserves_points_and_fit():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 3, 5]})
    fig, fit = create_figure(df, FigureSpec(x_col="x", y_col="y", fit_model="Linear", show_legend=False))
    assert fig.axes[0].get_legend() is None
    assert fit is not None
    assert len(fig.axes[0].collections[0].get_offsets()) == 3
    assert fig.axes[0].lines


@pytest.mark.parametrize("graph_type", ["Scatter", "Line", "Error bar"])
def test_excluded_points_remain_visible_but_do_not_change_fit(graph_type):
    df = pd.DataFrame({"x": [0, 1, 2, 3, 4], "y": [1, 3, 50, 7, 9], "dy": [0.1] * 5}, index=[10, 11, 12, 13, 14])
    original = df.copy(deep=True)
    fig, fit = create_figure(df, FigureSpec(
        x_col="x", y_col="y", yerr_col="dy", graph_type=graph_type,
        fit_model="Linear", excluded_fit_rows=("12",), show_residuals=True,
    ))
    assert fit.params == pytest.approx((2, 1))
    assert fit.r_squared == pytest.approx(1)
    assert len(fit.residuals) == 4
    artists = [artist for artist in fig.axes[0].get_children() if hasattr(artist, "_figurecheck_rows")]
    assert sum(len(artist._figurecheck_rows) for artist in artists) == 5
    excluded = next(artist for artist in artists if artist._figurecheck_rows == (12,))
    assert excluded._figurecheck_x_values == (2.0,)
    assert excluded._figurecheck_y_values == (50.0,)
    assert excluded.get_label() == "Excluded from fit" or graph_type == "Error bar"
    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Excluded from fit" in labels
    pd.testing.assert_frame_equal(df, original)


def test_group_panel_fit_respects_exclusions_and_legend_settings():
    df = pd.DataFrame({"x": [0, 1, 2, 3] * 2, "y": [1, 3, 5, 40, 2, 5, 8, 11], "group": ["A"] * 4 + ["B"] * 4})
    spec = FigureSpec(x_col="x", y_col="y", group_col="group", facet_by_group=True,
                      analysis_group="A", fit_model="Linear", excluded_fit_rows=("3",), show_legend=False)
    fig, fit = create_figure(df, spec)
    assert fit.params == pytest.approx((2, 1))
    assert all(axis.get_legend() is None for axis in fig.axes)
    excluded = next(artist for artist in fig.axes[0].get_children() if getattr(artist, "_figurecheck_rows", None) == (3,))
    assert excluded._figurecheck_series == "A"


def test_required_fit_point_is_visible_and_extends_curve_to_origin():
    df = pd.DataFrame({"x": [2, 3, 4, 5], "y": [5.1, 7.0, 9.2, 10.8]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Linear",
        force_fit_point=True,
        fit_point_x=0.0,
        fit_point_y=0.0,
    )

    fig, fit = create_figure(df, spec)

    assert fit is not None
    assert fit.curve_x[0] == 0.0
    assert fit.curve_y[0] == pytest.approx(0.0, abs=1e-12)
    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Required fit point (0, 0)" in labels


def test_required_fit_point_marker_can_be_hidden_without_removing_constraint():
    df = pd.DataFrame({"x": [1, 2, 3, 4], "y": [2.1, 3.9, 6.2, 7.8]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Linear",
        force_fit_point=True,
        fit_point_x=0,
        fit_point_y=0,
        show_fit_point=False,
    )

    fig, fit = create_figure(df, spec)

    assert fit is not None
    assert fit.curve_y[0] == pytest.approx(0.0, abs=1e-12)
    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert not any(label.startswith("Required fit point") for label in labels)


def test_statistics_overlays_are_added_to_plot():
    df = pd.DataFrame({"x": [0, 1, 2, 3, 4, 5, 6], "y": [10, 11, 12, 40, 14, 15, 16]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        show_standard_deviation_band=True,
        show_standard_error_band=True,
        highlight_outliers=True,
        outlier_method="Residual 1.5 IQR",
    )

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Trend +/- 1 residual SD" in labels
    assert "Trend +/- visual 95% residual band" in labels
    assert "Suggested x-y outliers vs linear trend (Residual 1.5 IQR)" in labels


def test_gradient_bounds_are_drawn_from_reported_error_bar_endpoints():
    df = pd.DataFrame(
        {
            "x": [0, 1, 2, 3],
            "y": [1, 3, 5, 7],
            "dy": [0.2, 0.2, 0.2, 0.2],
        }
    )
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        yerr_col="dy",
        graph_type="Error bar",
        show_gradient_bounds=True,
    )

    fig, _ = create_figure(df, spec)

    minimum_line = next(
        line for line in fig.axes[0].lines if line.get_label().startswith("Minimum gradient")
    )
    maximum_line = next(
        line for line in fig.axes[0].lines if line.get_label().startswith("Maximum gradient")
    )
    np.testing.assert_allclose(minimum_line.get_xdata(), [0, 3])
    np.testing.assert_allclose(minimum_line.get_ydata(), [1.2, 6.8])
    np.testing.assert_allclose(maximum_line.get_ydata(), [0.8, 7.2])
    assert minimum_line.get_color() == "#7c3aed"
    assert maximum_line.get_color() == "#d97706"


def test_gradient_bounds_skip_nonpositive_endpoints_on_log_y_axis():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [0.1, 1.0, 2.0], "dy": [0.2, 0.1, 0.1]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        yerr_col="dy",
        log_y=True,
        show_gradient_bounds=True,
    )

    fig, _ = create_figure(df, spec)

    labels = [line.get_label() for line in fig.axes[0].lines]
    assert not any(label.startswith(("Minimum gradient", "Maximum gradient")) for label in labels)


def test_infeasible_gradients_show_warning_until_explicitly_excluded():
    from dataclasses import replace

    df = pd.DataFrame({"x": [0, 1, 2], "y": [0, 3, 2], "dy": [.1] * 3})
    spec = FigureSpec(x_col="x", y_col="y", yerr_col="dy", show_gradient_bounds=True)
    fig, _ = create_figure(df, spec)
    assert any("No acceptable automatic" in text.get_text() for text in fig.axes[0].texts)
    assert not any(line.get_label().startswith("Minimum gradient") for line in fig.axes[0].lines)
    revised, _ = create_figure(df, replace(spec, excluded_fit_rows=("1",)))
    assert any(line.get_label().startswith("Minimum gradient") for line in revised.axes[0].lines)
    assert len(df) == 3


def test_manual_gradient_highlights_each_lines_missed_bars():
    from matplotlib.collections import PathCollection

    df = pd.DataFrame({"x": [0, 1, 2], "y": [0, 3, 2], "dy": [.1] * 3})
    spec = FigureSpec(x_col="x", y_col="y", yerr_col="dy", show_gradient_bounds=True,
                      gradient_mode="Manual", gradient_min_slope=1, gradient_min_intercept=0,
                      gradient_max_slope=1.1, gradient_max_intercept=0)
    fig, _ = create_figure(df, spec)
    markers = [item for item in fig.axes[0].collections
               if isinstance(item, PathCollection) and item.get_label() == "_nolegend_"]
    np.testing.assert_allclose(markers[0].get_offsets(), [[1, 3]])
    np.testing.assert_allclose(markers[1].get_offsets(), [[1, 3], [2, 2]])
    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert not any("Bars missed" in label for label in labels)
    assert any(label.startswith("Minimum gradient") for label in labels)
    assert any(label.startswith("Maximum gradient") for label in labels)
    assert any("uncertainty unavailable" in text.get_text() for text in fig.axes[0].texts)


def test_statistics_overlays_follow_curved_fit():
    df = pd.DataFrame({"x": [0, 1, 2, 3, 4, 5, 6], "y": [1, 2, 5, 10, 17, 26, 37]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Polynomial",
        polynomial_degree=2,
        show_standard_deviation_band=True,
        show_standard_error_band=True,
    )

    fig, fit = create_figure(df, spec)

    assert fit is not None
    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Fit +/- 1 residual SD" in labels
    assert "Fit +/- visual 95% residual band" in labels


def test_selected_outlier_rows_are_highlighted():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 4, 9]})
    spec = FigureSpec(x_col="x", y_col="y", selected_outlier_rows=("1",))

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Selected outlier" in labels


def test_table_selected_rows_are_added_as_highlighted_graph_layer():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 4, 9]})
    spec = FigureSpec(x_col="x", y_col="y", table_highlight_rows=("0", "2"))

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Table selection" in labels
    selection_artist = next(
        collection
        for collection in fig.axes[0].collections
        if collection.get_label() == "Table selection"
    )
    assert selection_artist.get_offsets().shape[0] == 2


def test_multiple_y_columns_are_plotted():
    df = pd.DataFrame({"x": [0, 1, 2], "y1": [1, 2, 3], "y2": [3, 2, 1]})
    spec = FigureSpec(x_col="x", y_col="y1", y_cols=("y2",))

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "y1" in labels
    assert "y2" in labels


def test_hidden_series_are_not_plotted():
    df = pd.DataFrame({"x": [0, 1, 2], "y1": [1, 2, 3], "y2": [3, 2, 1]})
    spec = FigureSpec(x_col="x", y_col="y1", y_cols=("y2",), hidden_series=("y2",))

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "y1" in labels
    assert "y2" not in labels


def test_category_column_splits_one_xy_series_into_colored_groups():
    df = pd.DataFrame(
        {
            "Type": ["Dog", "Cat", "Dog", "Cat"],
            "Weight": [10, 4, 14, 5],
            "Height": [50, 25, 60, 30],
        }
    )
    spec = FigureSpec(x_col="Weight", y_col="Height", group_col="Type")

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert labels == ["Cat", "Dog"]
    assert len(fig.axes[0].collections) == 2


def test_grouped_series_get_separate_fit_lines():
    df = pd.DataFrame(
        {
            "Type": ["FP", "FP", "FP", "Planet", "Planet", "Planet"],
            "x": [1, 2, 3, 1, 2, 3],
            "y": [2, 4, 6, 4, 7, 10],
        }
    )
    spec = FigureSpec(x_col="x", y_col="y", group_col="Type", fit_model="Linear")

    fig, fit = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    fit_lines = [line for line in fig.axes[0].lines if line.get_label().endswith(" fit")]
    group_colors = {
        label: collection.get_facecolors()[0]
        for label, collection in zip(labels[:2], fig.axes[0].collections, strict=False)
    }
    assert fit is not None
    assert "FP fit" in labels
    assert "Planet fit" in labels
    assert len(fit_lines) == 2
    assert fit_lines[0].get_color() == "#1f77b4"
    assert fit_lines[1].get_color() == "#ff7f0e"
    assert len(group_colors) == 2


def test_selected_group_fit_summary_uses_only_that_group():
    df = pd.DataFrame(
        {
            "Type": ["FP", "FP", "FP", "Planet", "Planet", "Planet"],
            "x": [1, 2, 3, 1, 2, 3],
            "y": [2, 4, 6, 10, 10, 10],
        }
    )
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        group_col="Type",
        analysis_group="Planet",
        fit_model="Linear",
    )

    fig, fit = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert fit is not None
    assert len(fit.residuals) == 3
    assert abs(fit.params[0]) < 1e-10
    assert "FP fit" in labels
    assert "Planet fit" in labels


def test_grouped_data_can_render_as_independently_fitted_panels():
    df = pd.DataFrame(
        {
            "pH": ["0.20"] * 4 + ["2.13"] * 4 + ["2.37"] * 4,
            "inverse_temperature": [1, 2, 3, 4] * 3,
            "log_rate": [1, 3, 5, 7, 4, 5, 6, 7, 8, 6, 4, 2],
            "uncertainty": [0.2] * 12,
        }
    )
    spec = FigureSpec(
        x_col="inverse_temperature",
        y_col="log_rate",
        yerr_col="uncertainty",
        graph_type="Error bar",
        group_col="pH",
        facet_by_group=True,
        fit_model="Linear",
        show_gradient_bounds=True,
        title="Arrhenius plots with maximum and minimum gradients",
        x_label="1/T (K⁻¹)",
        y_label="log₁₀ k_app",
    )

    fig, fit = create_figure(df, spec)

    visible_axes = [axis for axis in fig.axes if axis.get_visible()]
    assert fit is not None
    assert len(visible_axes) == 3
    assert [axis.get_title() for axis in visible_axes] == [
        "pH = 0.20",
        "pH = 2.13",
        "pH = 2.37",
    ]
    assert fig._suptitle is not None
    assert fig._suptitle.get_text() == "Arrhenius plots with maximum and minimum gradients"
    for axis in visible_axes:
        labels = [text.get_text() for text in axis.get_legend().get_texts()]
        assert "Data" in labels
        assert "Best fit" in labels
        assert "Minimum gradient" in labels
        assert "Maximum gradient" in labels
        assert any(text.get_text().startswith("R² =") for text in axis.texts)


def test_hidden_grouped_series_are_not_plotted_or_fitted():
    df = pd.DataFrame(
        {
            "Type": ["FP", "FP", "FP", "Planet", "Planet", "Planet"],
            "x": [1, 2, 3, 1, 2, 3],
            "y": [2, 4, 6, 4, 7, 10],
        }
    )
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        group_col="Type",
        fit_model="Linear",
        hidden_series=("Planet",),
    )

    fig, _fit = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "FP" in labels
    assert "FP fit" in labels
    assert "Planet" not in labels
    assert "Planet fit" not in labels


def test_visible_x_range_filters_points_and_fit():
    df = pd.DataFrame({"x": [0, 1, 2, 3, 4, 5], "y": [0, 1, 4, 9, 16, 25]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Linear",
        x_range_min=1.5,
        x_range_max=4.2,
    )

    fig, fit = create_figure(df, spec)

    offsets = fig.axes[0].collections[0].get_offsets()
    assert offsets[:, 0].tolist() == [2.0, 3.0, 4.0]
    assert fit is not None
    assert fit.x_sorted == [2.0, 3.0, 4.0]
    assert fig.axes[0].get_xlim() == pytest.approx((1.5, 4.2))


def test_visible_y_range_filters_points_and_fit():
    df = pd.DataFrame({"x": [0, 1, 2, 3, 4], "y": [0, 2, 4, 6, 8]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Linear",
        y_range_min=1.5,
        y_range_max=6.2,
    )

    fig, fit = create_figure(df, spec)

    offsets = fig.axes[0].collections[0].get_offsets()
    assert offsets[:, 1].tolist() == [2.0, 4.0, 6.0]
    assert fit is not None
    assert fit.x_sorted == [1.0, 2.0, 3.0]
    assert fig.axes[0].get_ylim() == pytest.approx((1.5, 6.2))


def test_legend_location_is_configurable():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 6]})

    fig, _ = create_figure(df, FigureSpec(x_col="x", y_col="y", legend_location="lower left"))

    assert fig.axes[0].get_legend()._loc == 3


def test_outlier_overlay_uses_the_selected_fit_baseline():
    x = np.arange(30, dtype=float)
    y = x**2
    y[15] += 400
    df = pd.DataFrame({"x": x, "y": y})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Polynomial",
        polynomial_degree=2,
        highlight_outliers=True,
        outlier_baseline="Selected fit model",
    )

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert "Suggested x-y outliers vs fit (Residual 1.5 IQR)" in labels


def test_polynomial_fit_line_uses_dense_curve_instead_of_straight_segments():
    x = np.linspace(0, 10, 12)
    y = 0.01 * (x - 5) ** 4 + 2
    df = pd.DataFrame({"x": x, "y": y})

    fig, fit = create_figure(
        df,
        FigureSpec(x_col="x", y_col="y", fit_model="Polynomial", polynomial_degree=4),
    )

    assert fit is not None
    fit_line = next(line for line in fig.axes[0].lines if len(line.get_xdata()) >= 400)
    assert len(fit_line.get_xdata()) >= 400


def test_plotted_points_keep_source_metadata_for_canvas_inspection():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [4, 5, 6]}, index=["a", "b", "c"])
    spec = FigureSpec(x_col="x", y_col="y")

    fig, _ = create_figure(df, spec)

    artist = fig.axes[0].collections[0]
    assert artist._figurecheck_rows == ("a", "b", "c")
    assert artist._figurecheck_x_sources == ("x", "x", "x")
    assert artist._figurecheck_series == "Data"
    assert artist._figurecheck_y_column == "y"


def test_selected_category_values_can_be_merged_under_custom_label():
    df = pd.DataFrame(
        {
            "status": ["APC", "CP", "FP", "APC"],
            "x": [1, 2, 3, 4],
            "y": [10, 20, 30, 40],
        }
    )
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        group_col="status",
        group_values=("APC", "CP"),
        group_label="Candidates",
    )

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert labels == ["Candidates", "FP"]
    assert len(fig.axes[0].collections) == 2


def test_multiple_category_merge_rules_create_multiple_grouped_series():
    df = pd.DataFrame(
        {
            "Type": ["Dog", "Cat", "Tomato", "Apple", "Dog"],
            "Weight": [10, 4, 2, 1, 14],
            "Height": [50, 25, 8, 6, 60],
        }
    )
    spec = FigureSpec(
        x_col="Weight",
        y_col="Height",
        group_col="Type",
        group_merge_rules=(
            ("Animals", ("Dog", "Cat")),
            ("Plants", ("Tomato", "Apple")),
        ),
    )

    fig, _ = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert labels == ["Animals", "Plants"]
    assert len(fig.axes[0].collections) == 2


def test_multiple_x_columns_own_following_y_series_on_one_axis():
    df = pd.DataFrame(
        {
            "x": [0, 1, 2],
            "y1": [1, 2, 3],
            "y2": [4, 5, 6],
            "x2": [10, 11, 12],
            "y3": [7, 8, 9],
        }
    )
    spec = FigureSpec(
        x_col="x",
        y_col="y1",
        x_cols=("x2",),
        y_cols=("y2", "y3"),
        analysis_y_col="y3",
        fit_model="Linear",
    )

    fig, fit = create_figure(df, spec)

    labels = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    y1_offsets = fig.axes[0].collections[0].get_offsets()
    y2_offsets = fig.axes[0].collections[1].get_offsets()
    y3_offsets = fig.axes[0].collections[2].get_offsets()
    assert fit is not None
    assert len(fit.residuals) == 3
    assert labels[:3] == ["y1", "y2", "y3"]
    assert max(y1_offsets[:, 0]) == 2
    assert max(y2_offsets[:, 0]) == 2
    assert min(y3_offsets[:, 0]) == 10
    assert max(fit.x_sorted) == 12
    assert "y1 fit" in labels
    assert "y2 fit" in labels


def test_calculated_axis_values_are_plotted():
    df = pd.DataFrame({"x": [2, 4, 8], "scale": [2, 2, 4], "y": [3, 6, 9], "offset": [1, 2, 3]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        x_calc_op="/",
        x_calc_col="scale",
        y_calc_op="-",
        y_calc_col="offset",
    )

    fig, _ = create_figure(df, spec)

    offsets = fig.axes[0].collections[0].get_offsets()
    assert offsets[:, 0].tolist() == [1.0, 2.0, 2.0]
    assert offsets[:, 1].tolist() == [2.0, 4.0, 6.0]


def test_custom_data_and_fit_colors_are_used():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 3, 5]})
    spec = FigureSpec(
        x_col="x",
        y_col="y",
        fit_model="Linear",
        data_color="#123456",
        fit_color="#654321",
    )

    fig, fit = create_figure(df, spec)

    assert fit is not None
    collection_color = fig.axes[0].collections[0].get_facecolors()[0]
    fit_line = [line for line in fig.axes[0].lines if line.get_label() != "Data"][0]
    assert tuple(round(value, 3) for value in collection_color[:3]) == (0.071, 0.204, 0.337)
    assert fit_line.get_color() == "#654321"


def test_fit_color_defaults_to_selected_series_color():
    df = pd.DataFrame({"x": [0, 1, 2], "y1": [1, 2, 3], "y2": [3, 5, 7]})
    spec = FigureSpec(
        x_col="x",
        y_col="y1",
        y_cols=("y2",),
        analysis_y_col="y2",
        fit_model="Linear",
        series_colors=(("y1", "#123456"), ("y2", "#abcdef")),
    )

    fig, fit = create_figure(df, spec)

    assert fit is not None
    fit_line = [line for line in fig.axes[0].lines if line.get_label().startswith("y = ")][0]
    assert fit_line.get_color() == "#abcdef"
