from __future__ import annotations

from io import BytesIO
import re

import numpy as np
import pandas as pd
import pytest

from figurecheck import __version__
from figurecheck.core.data import blank_data_table
from figurecheck.core.models import FigureSpec
from figurecheck.web.app import (
    WebSettings,
    _axis_range_limits,
    _comparison_html,
    _comparison_values,
    _query_from_spec,
    _read_table_bytes,
    _render_app_page,
    _render_upload_page,
    _series_choices,
    _settings_from_query,
    _spec_from_query,
    _stats_csv,
    _fit_summary,
    _updated_table_from_query,
)
from figurecheck.web.tutorials import (
    load_example_image,
    render_tutorial_index,
    render_tutorial_page,
    tutorial_image_paths,
    tutorial_practice,
    tutorial_sections,
    tutorial_slugs,
    tutorial_tour_steps,
)


def test_web_reads_csv_bytes():
    df = _read_table_bytes("data.csv", b"x,y\n1,2\n3,4\n")

    assert list(df.columns) == ["x", "y"]
    assert len(df) == 2


def test_web_reads_windows_cp932_csv_bytes():
    payload = "name,value\n\u6e2c\u5b9a,1\n".encode("cp932")

    df = _read_table_bytes("data.csv", payload)

    assert df.to_dict(orient="records") == [{"name": "\u6e2c\u5b9a", "value": 1}]


def test_web_reads_every_xlsx_worksheet():
    payload = BytesIO()
    with pd.ExcelWriter(payload) as writer:
        pd.DataFrame({"x": [1], "y": [2]}).to_excel(writer, sheet_name="Trial A", index=False)
        pd.DataFrame({"x": [3], "y": [4]}).to_excel(writer, sheet_name="Trial B", index=False)

    df = _read_table_bytes("experiments.xlsx", payload.getvalue())

    assert df.to_dict(orient="records") == [
        {"Worksheet": "Trial A", "x": 1, "y": 2},
        {"Worksheet": "Trial B", "x": 3, "y": 4},
    ]


def test_axis_or_series_change_clears_manual_range_before_web_refresh():
    html = _render_app_page(
        "abc",
        pd.DataFrame({"x": [1, 2], "y": [3, 4]}),
        {"x_col": ["x"], "y_col": ["y"]},
        "data.csv",
    ).decode("utf-8")

    assert "select[name='x_col'], select[name='y_col']" in html
    assert 'data-range-auto="true"' in html
    assert "resetAxisRanges();" in html


def test_web_rejects_legacy_xls_with_conversion_guidance():
    with pytest.raises(ValueError, match=r"Save the workbook as \.xlsx"):
        _read_table_bytes("legacy.xls", b"not-an-excel-workbook")


def test_web_query_round_trips_basic_spec():
    df = pd.DataFrame({"x": [0, 1, 2], "y1": [1, 2, 3], "y2": [3, 5, 7], "group": ["A", "B", "A"]})
    query = {
        "x_col": ["x"],
        "y_col": ["y1"],
        "y_cols": ["y2"],
        "analysis_y_col": ["y2"],
        "analysis_group": ["A"],
        "group_col": ["group"],
        "group_values": ["A", "B"],
        "group_label": ["Merged"],
        "group_merge_rules": ["Animals::A||B"],
        "facet_by_group": ["1"],
        "fit_model": ["Linear"],
        "degree": ["3"],
        "spline_boundaries": ["0, 1, 2"],
        "manual_function": ["sin(x)"],
        "force_fit_point": ["1"],
        "fit_point_x": ["0"],
        "fit_point_y": ["1"],
        "force_fit_slope": ["1"],
        "fit_slope": ["0.25"],
        "fit_point_display_present": ["1"],
        "data_label": ["Measurements"],
        "show_residuals": ["1"],
        "x_calc_op": ["/"],
        "x_calc_col": ["y1"],
        "y_calc_op": ["-"],
        "y_calc_col": ["x"],
        "x_transform": ["log10(x)"],
        "y_transform": ["sin(x)"],
        "hidden_series": ["A"],
    }

    spec = _spec_from_query(df, query, "data.csv")

    assert spec.x_col == "x"
    assert spec.y_col == "y1"
    assert spec.y_cols == ("y2",)
    assert spec.analysis_y_col == "y2"
    assert spec.analysis_group == "A"
    assert spec.group_col == "group"
    assert spec.group_values == ("A", "B")
    assert spec.group_label == "Merged"
    assert spec.group_merge_rules == (("Animals", ("A", "B")),)
    assert spec.facet_by_group is True
    assert spec.fit_model == "Linear"
    assert spec.polynomial_degree == 3
    assert spec.spline_boundaries == "0, 1, 2"
    assert spec.manual_function == "sin(x)"
    assert spec.force_fit_point is True
    assert spec.fit_point_x == 0
    assert spec.fit_point_y == 1
    assert spec.force_fit_slope is True
    assert spec.fit_slope == 0.25
    assert spec.show_fit_point is False
    assert spec.data_label == "Measurements"
    assert spec.show_residuals is True
    assert spec.x_calc_op == "/"
    assert spec.x_calc_col == "y1"
    assert spec.y_calc_op == "-"
    assert spec.y_calc_col == "x"
    assert spec.x_transform == "log10(x)"
    assert spec.y_transform == "sin(x)"
    assert spec.hidden_series == ("A",)
    assert "analysis_y_col=y2" in _query_from_spec("abc", spec)
    assert "analysis_group=A" in _query_from_spec("abc", spec)
    assert "group_col=group" in _query_from_spec("abc", spec)
    assert "group_values=A" in _query_from_spec("abc", spec)
    assert "group_label=Merged" in _query_from_spec("abc", spec)
    assert "spline_boundaries=0%2C+1%2C+2" in _query_from_spec("abc", spec)
    assert "manual_function=sin%28x%29" in _query_from_spec("abc", spec)
    assert "force_fit_point=1" in _query_from_spec("abc", spec)
    assert "fit_point_x=0.0" in _query_from_spec("abc", spec)
    assert "fit_point_y=1.0" in _query_from_spec("abc", spec)
    assert "force_fit_slope=1" in _query_from_spec("abc", spec)
    assert "fit_slope=0.25" in _query_from_spec("abc", spec)
    assert "fit_point_display_present=1" in _query_from_spec("abc", spec)
    assert "data_label=Measurements" in _query_from_spec("abc", spec)
    assert "show_fit_point=1" not in _query_from_spec("abc", spec)
    assert "group_merge_rules=Animals%3A%3AA%7C%7CB" in _query_from_spec("abc", spec)
    assert "facet_by_group=1" in _query_from_spec("abc", spec)
    assert "x_calc_op=%2F" in _query_from_spec("abc", spec)
    assert "x_transform=log10%28x%29" in _query_from_spec("abc", spec)
    assert "hidden_series=A" in _query_from_spec("abc", spec)


def test_legend_choices_and_fit_exclusions_round_trip_with_legacy_defaults():
    from urllib.parse import parse_qs

    df = pd.DataFrame({"x": [0, 1, 2, 3], "y": [1, 3, 50, 7]})
    legacy = _spec_from_query(df, {"x_col": ["x"], "y_col": ["y"]})
    assert legacy.show_legend and legacy.show_data_legend
    spec = FigureSpec(x_col="x", y_col="y", fit_model="Linear", data_label="Stars",
                      show_legend=False, show_data_legend=False, excluded_fit_rows=("2",))
    restored = _spec_from_query(df, parse_qs(_query_from_spec("abc", spec), keep_blank_values=True))
    assert not restored.show_legend and not restored.show_data_legend
    assert restored.data_label == "Stars"
    assert restored.excluded_fit_rows == ("2",)
    _, fit = _fit_summary(df, restored)
    assert fit.params == pytest.approx((2, 1))
    html = _render_app_page("abc", df, parse_qs(_query_from_spec("abc", spec)), "data.csv").decode()
    assert "Show data in legend" in html
    assert "Exclude checked from fit" in html
    assert "Include all in fit" in html
    assert "Row 2: x = 2, y = 50" in html


def test_web_app_page_renders_plot_link():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 2, 3]})
    spec = FigureSpec(x_col="x", y_col="y")
    query = {"x_col": [spec.x_col], "y_col": [spec.y_col]}

    html = _render_app_page("abc", df, query, "data.csv").decode("utf-8")

    assert "FigureCheck Web" in html
    assert "/plot?" in html
    assert "Export figure" in html


def test_web_graph_tab_offers_group_panels_and_pdf_export():
    df = pd.DataFrame({"x": [1, 2], "y": [3, 4], "pH": ["A", "B"]})
    query = {
        "x_col": ["x"],
        "y_col": ["y"],
        "group_col": ["pH"],
        "facet_by_group": ["1"],
        "workspace_mode": ["Pro"],
        "export_format": ["PDF"],
    }

    html = _render_app_page("abc", df, query, "arrhenius.csv").decode("utf-8")

    assert 'name="facet_by_group" value="1" checked' in html
    assert "Separate groups into panels" in html
    assert "Export figure PDF" in html


def test_google_tag_only_on_public_pages_not_private_workspace():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 2, 3]})
    pages = [
        _render_upload_page().decode("utf-8"),
        _render_app_page("abc", df, {"x_col": ["x"], "y_col": ["y"]}, "data.csv").decode("utf-8"),
        render_tutorial_index().decode("utf-8"),
        render_tutorial_page("getting-started").decode("utf-8"),
    ]

    for i, html in enumerate(pages):
        if i < 2:
            assert "G-G0658477EP" not in html
        else:
            assert "<head>\n<!-- Google tag (gtag.js) -->" in html
            assert html.count("G-G0658477EP") == 2
            assert html.count("https://www.googletagmanager.com/gtag/js") == 1
        assert f'<link rel="icon" type="image/png" sizes="608x608" href="/favicon.png?v={__version__}">' in html
        assert f'<link rel="shortcut icon" type="image/png" href="/favicon.ico?v={__version__}">' in html
        assert f'<link rel="apple-touch-icon" href="/favicon.png?v={__version__}">' in html
        assert re.search(
            rf'<a class="brand-title" href="/"[^>]*>\s*<img class="brand-mark" src="/favicon.png\?v={re.escape(__version__)}"'
            r' alt="" aria-hidden="true">(?:<span>)?FigureCheck(?:</span>)?</a>', html
        )


def test_save_manager_supports_browser_autosave_and_optional_supabase(monkeypatch):
    monkeypatch.setenv("FIGURECHECK_SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test")
    df = pd.DataFrame({"x": [1, 2], "y": [3, 4]})

    startup_html = _render_upload_page().decode("utf-8")
    app_html = _render_app_page(
        "save-session",
        df,
        {"x_col": ["x"], "y_col": ["y"]},
        "data.csv",
    ).decode("utf-8")

    assert 'id="startup-saves-button"' in startup_html
    assert 'id="saves-button"' in app_html
    assert 'id="save-manager"' in app_html
    assert "figurecheck-projects-v1" in app_html
    assert 'AUTO_PREFIX = "autosave:"' in app_html
    assert 'RECOVERY_PREFIX = "recovery:"' in app_html
    assert "preserveLocalBeforeUpgrade" in app_html
    assert "preserveCloudBeforeUpgrade" in app_html
    assert "projectData.project_id" in app_html
    assert "private workspace isn't open in this browser or has expired" in startup_html
    assert "window.figurecheckSaveTableOnly" in app_html
    assert "validateProjectData" in app_html
    assert "signInWithOAuth" in app_html
    assert 'provider: "google"' in app_html
    assert 'AUTH_CALLBACK_PATH = "/auth/callback"' in app_html
    assert "redirectTo: window.location.origin + AUTH_CALLBACK_PATH" in app_html
    assert "skipBrowserRedirect: true" in app_html
    assert "figurecheck-auth-return-url" in app_html
    assert "Signed in successfully. Automatic cloud saving is active." in app_html
    assert ".save-account-row .button[hidden] { display: none !important; }" in app_html
    assert "signInButton.hidden = true;" in app_html
    assert "signOutButton.hidden = false;" in app_html
    assert "/static/glass/cloud.js?v=" in app_html
    assert "cdn.jsdelivr.net" not in app_html
    assert "https://example.supabase.co" in app_html
    assert "sb_publishable_test" in app_html
    assert "sb_secret" not in app_html


def test_save_manager_omits_supabase_sdk_when_cloud_is_not_configured(monkeypatch):
    monkeypatch.delenv("FIGURECHECK_SUPABASE_URL", raising=False)
    monkeypatch.delenv("FIGURECHECK_SUPABASE_PUBLISHABLE_KEY", raising=False)

    html = _render_upload_page().decode("utf-8")

    assert 'id="save-manager"' in html
    assert "/static/glass/cloud.js" not in html
    assert '"publishableKey": ""' in html


def test_named_tutorial_pages_explain_the_main_workflows():
    assert tutorial_slugs() == (
        "getting-started",
        "data-and-series",
        "spreadsheet-editing",
        "spreadsheet-formulas",
        "better-graphs",
        "scatter-plots-and-error-bars",
        "uncertainty-calculations",
        "ib-gradient-uncertainty",
        "logarithmic-axes",
        "fits-and-statistics",
        "choosing-a-curve-fit",
        "outliers-and-data-cleaning",
        "comparing-two-groups",
        "exporting",
        "saving-work",
        "publication-ready-figures",
        "csv-to-scatter-plot",
        "scatter-plot-vs-line-graph",
        "scientific-axis-labels-and-units",
        "standard-deviation-vs-standard-error",
        "interpreting-r-squared-and-correlation",
        "how-to-read-residual-plot",
        "t-test-vs-mann-whitney",
        "cubic-spline-curve-fitting",
        "polynomial-regression-degree",
        "fourier-curve-fitting-periodic-data",
        "exponential-vs-power-law-fit",
        "linear-fit-slope",
        "fit-through-origin",
        "set-fit-slope",
        "copy-fit-equation",
        "manual-function",
        "log-log-fit",
        "gaussian-peak",
        "sine-period",
        "logarithmic-fit",
        "fit-each-series",
        "rename-legend",
        "zoom-axis-range",
        "exclude-outlier-fit",
        "missing-fit",
        "pro-axis-functions",
        "pro-combine-columns",
        "pro-multiple-series",
        "pro-group-panels",
        "pro-paired-comparison",
        "pro-export-statistics",
        "pro-residual-trend",
        "pro-fit-label",
        "select-chart-range",
        "average-trials",
        "edit-chart-labels",
        "first-trend-line",
        "inspect-measurements",
        "save-and-reopen",
        "series-error-bars",
        "split-screen",
        "compare-curve-predictions",
        "find-and-sort",
    )
    getting_started = render_tutorial_page("getting-started").decode("utf-8")
    data_tutorial = render_tutorial_page("data-and-series").decode("utf-8")
    spreadsheet_tutorial = render_tutorial_page("spreadsheet-editing").decode("utf-8")
    formula_tutorial = render_tutorial_page("spreadsheet-formulas").decode("utf-8")
    graph_tutorial = render_tutorial_page("better-graphs").decode("utf-8")
    stats_tutorial = render_tutorial_page("fits-and-statistics").decode("utf-8")
    fit_tutorial = render_tutorial_page("choosing-a-curve-fit").decode("utf-8")
    outlier_tutorial = render_tutorial_page("outliers-and-data-cleaning").decode("utf-8")
    comparison_tutorial = render_tutorial_page("comparing-two-groups").decode("utf-8")
    uncertainty_tutorial = render_tutorial_page("uncertainty-calculations").decode("utf-8")
    ib_tutorial = render_tutorial_page("ib-gradient-uncertainty").decode("utf-8")
    export_tutorial = render_tutorial_page("exporting").decode("utf-8")
    saving_tutorial = render_tutorial_page("saving-work").decode("utf-8")
    publication_tutorial = render_tutorial_page("publication-ready-figures").decode("utf-8")
    csv_tutorial = render_tutorial_page("csv-to-scatter-plot").decode("utf-8")
    graph_type_tutorial = render_tutorial_page("scatter-plot-vs-line-graph").decode("utf-8")
    labels_tutorial = render_tutorial_page("scientific-axis-labels-and-units").decode("utf-8")
    spread_tutorial = render_tutorial_page("standard-deviation-vs-standard-error").decode("utf-8")
    fit_scores_tutorial = render_tutorial_page("interpreting-r-squared-and-correlation").decode("utf-8")
    residual_tutorial = render_tutorial_page("how-to-read-residual-plot").decode("utf-8")
    test_choice_tutorial = render_tutorial_page("t-test-vs-mann-whitney").decode("utf-8")
    spline_tutorial = render_tutorial_page("cubic-spline-curve-fitting").decode("utf-8")
    polynomial_tutorial = render_tutorial_page("polynomial-regression-degree").decode("utf-8")
    fourier_tutorial = render_tutorial_page("fourier-curve-fitting-periodic-data").decode("utf-8")
    growth_tutorial = render_tutorial_page("exponential-vs-power-law-fit").decode("utf-8")

    assert "Create your first scientific figure" in getting_started
    assert "Blank table" in data_tutorial
    assert "drag the small blue handle" in spreadsheet_tutorial
    assert "Saved automatically" in spreadsheet_tutorial
    assert "=AVERAGE(A1:A10)" in formula_tutorial
    assert "Final checklist" in graph_tutorial
    assert "ML fit signal" in stats_tutorial
    assert "training and validation errors" in fit_tutorial
    assert "relative to a model" in outlier_tutorial
    assert "Welch's t-test" in comparison_tutorial
    assert "Gradient uncertainty" in uncertainty_tutorial
    assert "m<sub>max</sub>" in uncertainty_tutorial
    assert "IB-style max-min gradient working" in ib_tutorial
    assert "Official IB Physics markscheme example" in ib_tutorial
    assert "Export Python code" in export_tutorial
    assert "Browser autosave" in saving_tutorial
    assert "private cloud sync" in saving_tutorial
    assert "Final scientific checks" in publication_tutorial
    assert "Assign X, Y, and uncertainty" in csv_tutorial
    assert "Use a line graph for a meaningful sequence" in graph_type_tutorial
    assert "Name the quantity, not the column" in labels_tutorial
    assert "Standard error describes an estimate" in spread_tutorial
    assert "What Pearson r summarizes" in fit_scores_tutorial
    assert "Patterns that deserve attention" in residual_tutorial
    assert "Mann-Whitney compares ranks" in test_choice_tutorial
    assert "What is a cubic spline fit?" in spline_tutorial
    assert "continuous first and second derivatives" in spline_tutorial
    assert '"keywords":"cubic spline fitting smoothing spline B-spline' in spline_tutorial
    assert "Signs of underfitting and overfitting" in polynomial_tutorial
    assert "How many Fourier terms should you use?" in fourier_tutorial
    assert "Exponential and power laws are different models" in growth_tutorial
    assert render_tutorial_page("not-a-tutorial") is None


def test_tutorial_hub_and_images_are_crawlable_and_descriptive():
    index_html = render_tutorial_index().decode("utf-8")
    paths = tutorial_image_paths()

    assert '<link rel="canonical" href="https://figurecheck.app/tutorial">' in index_html
    assert '"@type":"CollectionPage"' in index_html
    assert '"hasPart"' in index_html
    assert '<meta property="og:type" content="website">' in index_html
    for slug in tutorial_slugs():
        assert f'href="/tutorial/{slug}"' in index_html

    for slug, image_path in paths.items():
        html = render_tutorial_page(slug).decode("utf-8")
        filename = image_path.rsplit("/", 1)[-1]
        assert f'<img src="{image_path}"' in html
        assert f'<img src="{image_path}" alt=""' not in html
        assert 'width="1200" height="675"' in html
        assert '<meta name="robots" content="index,follow,max-image-preview:large">' in html
        assert f'"image":"https://figurecheck.app{image_path}"' in html
        payload = load_example_image(filename)
        assert payload is not None and payload.startswith(b"\x89PNG\r\n\x1a\n")

    assert load_example_image("../scientific-scatter-plot-with-error-bars.png") is None


def test_tutorial_pages_have_breadcrumb_metadata_and_contextual_related_links():
    for slug in tutorial_slugs():
        html = render_tutorial_page(slug).decode("utf-8")

        assert '"@type":"Article"' in html
        assert '"@type":"BreadcrumbList"' in html
        assert '<aside class="tutorial-related"' in html
        assert "Related guides" in html
        assert html.count('<li><a href="/tutorial/') >= 1


def test_every_tutorial_has_a_tailored_editable_practice_session():
    for slug in tutorial_slugs():
        html = render_tutorial_page(slug).decode("utf-8")
        practice = tutorial_practice(slug)

        assert practice is not None
        assert "Try this in FigureCheck" in html
        assert '<form method="post" action="/tutorial/start">' in html
        assert f'name="slug" value="{slug}"' in html
        assert practice.button_label in html
        assert len(practice.columns) >= 2
        assert len(practice.rows) >= 6
        steps = tutorial_tour_steps(slug)
        assert len(steps) == 4
        assert steps[0].selector == ""
        assert steps[-1].selector
        assert steps[-1].text != practice.description

    assert tutorial_practice("not-a-tutorial") is None
    assert tutorial_tour_steps("not-a-tutorial") == ()


def test_tutorial_practice_app_includes_replayable_guided_popups():
    practice = tutorial_practice("uncertainty-calculations")
    assert practice is not None
    df = pd.DataFrame.from_records(practice.rows, columns=practice.columns)
    query: dict[str, list[str]] = {}
    for key, value in practice.query:
        query.setdefault(key, []).append(value)
    query["workspace_mode"] = [practice.mode]
    html = _render_app_page(
        "guided-session",
        df,
        query,
        "FigureCheck tutorial - uncertainty-calculations",
        {"tutorial_slug": "uncertainty-calculations"},
    ).decode("utf-8")

    assert 'id="tutorial-guide-button"' in html
    assert 'id="tutorial-tour" hidden' in html
    assert 'role="dialog" aria-modal="true"' in html
    assert '"slug":"uncertainty-calculations"' in html
    assert '"selector":"#gradient-uncertainty-card"' in html
    assert "figurecheck-tour-seen:" in html
    assert 'id="tutorial-tour-next"' in html
    assert 'id="tutorial-tour-back"' in html
    assert 'id="tutorial-tour-skip"' in html


def test_regular_app_does_not_show_tutorial_tour_controls():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 6]})
    html = _render_app_page("regular", df, {"x_col": ["x"], "y_col": ["y"]}, "data.csv").decode("utf-8")

    assert 'id="tutorial-guide-button"' not in html
    assert 'id="tutorial-tour-data"' not in html


def test_tutorials_are_grouped_once_into_clear_sections():
    sections = tutorial_sections()
    assigned_slugs = tuple(slug for section in sections for slug in section.tutorial_slugs)

    assert tuple(section.title for section in sections) == (
        "Start here",
        "Fit a specific model",
        "Pro workflows",
        "Data and spreadsheets",
        "Graph design and uncertainty",
        "Fits and data quality",
        "Statistical comparisons",
        "Export and saving",
    )
    assert len(assigned_slugs) == len(set(assigned_slugs))
    assert set(assigned_slugs) == set(tutorial_slugs())
    fit_section = next(section for section in sections if section.slug == "fits-data-quality")
    assert "cubic-spline-curve-fitting" in fit_section.tutorial_slugs
    assert "fourier-curve-fitting-periodic-data" in fit_section.tutorial_slugs


def test_tutorial_hub_has_search_and_separate_topic_bands():
    html = render_tutorial_index().decode("utf-8")

    assert '<a class="brand-title" href="/"' in html
    assert 'id="tutorial-search" type="search"' in html
    assert "Search by topic, such as uncertainty or outliers" in html
    assert html.count('<section class="tutorial-hub-section"') == 8
    assert html.count('data-tutorial-card ') == len(tutorial_slugs())
    assert 'id="section-graph-design-uncertainty"' in html
    assert "filterTutorials" in html
    assert "No tutorials match that search." in html
    assert "smoothing spline" in html
    assert "power law" in html


def test_tutorial_page_only_expands_its_current_topic_section():
    html = render_tutorial_page("uncertainty-calculations").decode("utf-8")

    assert '<a class="brand-title" href="/"' in html
    assert html.count('<details class="tutorial-nav-group"') == 8
    assert html.count('<details class="tutorial-nav-group" open>') == 1
    assert (
        '<details class="tutorial-nav-group" open><summary><span>'
        "Graph design and uncertainty"
    ) in html
    assert 'href="/tutorial/uncertainty-calculations" class="active"' in html


def test_system_theme_uses_browser_preference_and_saved_override():
    from figurecheck.web.appearance import load_glass_asset

    html = render_tutorial_index().decode("utf-8")

    assert 'data-theme="system"' in html
    assert '/static/glass/public.css?v=' in html
    assert "prefers-color-scheme: dark" in load_glass_asset("public.css")[0].decode()
    assert "figurecheck-preferences" in html
    assert 'if (theme === "light" || theme === "dark")' in html


def test_web_stats_calculates_endpoint_gradient_uncertainty_and_exports_it():
    df = pd.DataFrame(
        {
            "x": [0, 1, 2, 3],
            "y": [1, 3, 5, 7],
            "dy": [0.2, 0.2, 0.2, 0.2],
        }
    )
    query = {
        "x_col": ["x"],
        "y_col": ["y"],
        "yerr_col": ["dy"],
        "active_tab": ["stats"],
        "show_gradient_bounds": ["1"],
    }
    html = _render_app_page("gradient", df, query, "data.csv").decode("utf-8")
    spec = _spec_from_query(df, query, "data.csv")
    exported = _stats_csv(df, "data.csv", spec, _settings_from_query(query)).decode("utf-8-sig")

    assert "Gradient uncertainty" in html
    assert "Best gradient" in html
    assert "Minimum gradient" in html
    assert "Maximum gradient" in html
    assert "Show maximum and minimum gradient lines on graph" in html
    assert 'name="show_gradient_bounds" value="1" checked' in html
    assert spec.show_gradient_bounds
    assert "show_gradient_bounds=1" in _query_from_spec("gradient", spec)
    assert "+/- 0.1333" in html
    assert "6.667%" in html
    assert 'href="/tutorial/uncertainty-calculations"' in html
    assert "gradient_best_gradient," in exported
    assert "gradient_minimum_gradient," in exported
    assert "gradient_maximum_gradient," in exported
    assert "gradient_absolute_uncertainty," in exported
    assert "gradient_percentage_uncertainty," in exported


def test_web_gradient_uncertainty_requires_propagation_for_transformed_y():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 8], "dy": [0.1, 0.2, 0.4]})
    html = _render_app_page(
        "transformed-gradient",
        df,
        {"x_col": ["x"], "y_col": ["y"], "yerr_col": ["dy"], "y_transform": ["ln(x)"]},
        "data.csv",
    ).decode("utf-8")

    assert "Create a propagated uncertainty column" in html
    assert 'name="show_gradient_bounds" value="1" disabled' in html


def test_web_manual_gradient_controls_roundtrip_and_infeasibility():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [0, 3, 2], "dy": [.1] * 3})
    query = {"x_col": ["x"], "y_col": ["y"], "yerr_col": ["dy"],
             "active_tab": ["stats"], "workspace_mode": ["Simple"], "show_gradient_bounds": ["1"]}
    auto = _render_app_page("gradient-manual", df, query, "data.csv").decode()
    assert "No straight line intersects every included" in auto
    assert 'name="gradient_mode"' in auto
    query.update({"gradient_mode": ["Manual"], "gradient_min_slope": ["1"],
                  "gradient_min_intercept": ["0"], "gradient_max_slope": ["1.1"],
                  "gradient_max_intercept": ["0"]})
    html = _render_app_page("gradient-manual", df, query, "data.csv").decode()
    spec = _spec_from_query(df, query, "data.csv")
    assert 'name="gradient_min_slope" step="any" value="1"' in html
    assert "minimum 1, maximum 2" in html
    from urllib.parse import parse_qs
    restored = _spec_from_query(df, parse_qs(_query_from_spec("gradient-manual", spec)), "data.csv")
    assert restored.gradient_options() == spec.gradient_options()
    exported = _stats_csv(df, "data.csv", spec, _settings_from_query(query)).decode("utf-8-sig")
    assert "gradient_acceptable,False" in exported
    import csv
    from io import StringIO
    rows = list(csv.reader(StringIO(exported)))
    assert ["gradient_minimum_missed_indices", "(1,)"] in rows


def test_web_matches_desktop_shell_and_updates_automatically():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 2, 3]})

    html = _render_app_page("abc", df, {"x_col": ["x"], "y_col": ["y"]}, "data.csv").decode("utf-8")

    assert '<a class="brand-title" href="/"' in html
    assert 'id="settings-button"' in html
    assert 'class="app-shell"' in html
    assert 'class="controls"' in html
    assert 'class="workspace"' in html
    assert 'data-tab="data"' in html
    assert 'data-tab="stats"' in html
    assert 'data-workspace-tab="data"' in html
    assert 'id="workspace-add-pane"' in html
    assert 'id="workspace-pane-dialog"' in html
    assert 'id="workspace-pane-grid"' in html
    assert 'data-add-workspace-pane="figure"' in html
    assert 'data-add-workspace-pane="data"' in html
    assert 'data-add-workspace-pane="reference"' in html
    assert 'data-add-workspace-pane="results"' in html
    assert 'data-close-workspace-pane="figure"' in html
    assert "figurecheck-open-workspace-panes" in html
    assert '"figurecheck-open-workspace-panes:" + workspaceSessionId' in html
    assert "Up to four panes can be open at once" in html
    assert "Your open panes will stay in place" in html
    assert 'grid.classList.toggle("four-panes", unique.length === 4)' in html
    assert "renderWorkspacePanes(openWorkspacePanes, matchingPane, true)" in html
    assert "window.figurecheckCommitTable(name, true)" in html
    assert 'id="workspace-panel-menu"' not in html
    assert 'id="figure-context-menu"' in html
    assert 'data-figure-action="freeze"' in html
    assert 'data-figure-action="revert"' in html
    assert 'data-figure-action="follow"' in html
    assert "figurecheck-frozen-figure:" in html
    assert "data-live-src=" in html
    assert 'data-workspace-page="figure-2"' in html
    assert 'data-workspace-page="figure-3"' in html
    assert 'data-workspace-page="figure-4"' in html
    assert "freezeFigurePane(paneName)" in html
    assert 'sessionStorage.removeItem(frozenFigureKey(paneName));' in html
    assert 'if (workspacePaneKind(paneName) === "figure") syncFrozenFigure(paneName);' in html
    assert 'paneName.startsWith("figure-") && !(await freezeFigurePane' not in html
    assert 'openWorkspacePanes.includes("figure")' in html
    assert 'target.matches("select[name=\'yerr_col\'], select[name=\'xerr_col\'], select[data-error-series]")' in html
    assert 'assignControl(graphType, "Error bar")' in html
    assert 'graphType && form.dataset.chartLayout === "xy"' in html
    assert "scheduleSubmit" in html
    assert ">Update figure</button>" not in html


def test_web_split_groups_are_separate_visible_analysis_series():
    df = pd.DataFrame(
        {
            "x": [0, 1, 2, 3],
            "y": [2, 3, 7, 8],
            "kind": ["FP", "FP", "Planets", "Planets"],
        }
    )
    spec = _spec_from_query(
        df,
        {
            "settings_present": ["1"],
            "x_col": ["x"],
            "y_col": ["y"],
            "group_col": ["kind"],
            "fit_model": ["Linear"],
        },
        "data.csv",
    )

    choices = _series_choices(df, spec)

    assert [choice.label for choice in choices] == ["FP", "Planets"]
    assert {choice.group for choice in choices} == {"FP", "Planets"}
    html = _render_app_page(
        "abc",
        df,
        {
            "settings_present": ["1"],
            "workspace_mode": ["Pro"],
            "x_col": ["x"],
            "y_col": ["y"],
            "group_col": ["kind"],
            "fit_model": ["Linear"],
        },
        "data.csv",
    ).decode("utf-8")
    assert html.count(">FP</option>") >= 3
    assert html.count(">Planets</option>") >= 3


def test_web_hidden_series_are_removed_from_fit_and_stats_choices():
    df = pd.DataFrame({"x": [0, 1, 2, 3], "y": [2, 3, 7, 8], "kind": ["A", "A", "B", "B"]})
    spec = _spec_from_query(
        df,
        {
            "settings_present": ["1"],
            "x_col": ["x"],
            "y_col": ["y"],
            "group_col": ["kind"],
            "hidden_series": ["B"],
        },
        "data.csv",
    )

    assert [choice.label for choice in _series_choices(df, spec)] == ["A"]


def test_web_settings_include_modes_theme_language_and_export():
    assert _settings_from_query({}).export_dpi == 100
    settings = _settings_from_query(
        {
            "workspace_mode": ["Pro"],
            "theme": ["Dark"],
            "language": ["English"],
            "ui_scale": ["130"],
            "export_format": ["SVG"],
            "export_dpi": ["450"],
        }
    )

    assert settings.workspace_mode == "Pro"
    assert settings.theme == "Dark"
    assert settings.ui_scale == 130
    assert settings.export_format == "SVG"
    assert settings.export_dpi == 450

    upload_html = _render_upload_page(mode="Pro", theme="Dark").decode("utf-8")
    assert "Choose your workspace" in upload_html
    assert 'value="Pro" checked' in upload_html
    assert 'data-theme="dark"' in upload_html


def test_web_blank_table_page_is_editable_without_a_csv():
    df = blank_data_table()
    upload_html = _render_upload_page().decode("utf-8")
    app_html = _render_app_page("blank", df, {"workspace": ["data"]}, "Untitled table").decode("utf-8")

    assert 'formaction="/new"' in upload_html
    assert "Start with blank table" in upload_html
    assert "data-table-name='table_column'" in app_html
    assert "data-table-name='table_cell'" in app_html
    assert "Saved automatically" in app_html
    assert "data-fill-handle" in app_html
    assert 'fetch("/table/autosave"' in app_html
    assert "const tableSaveDelay = 2000" in app_html
    assert "lastTableEditAt = Date.now()" in app_html
    assert "idleFor < tableSaveDelay" in app_html
    assert "saveController.abort()" not in app_html
    assert 'saveState.textContent = "Waiting for pause..."' in app_html
    assert "savedRevision < editRevision ? saveTableNow(options) : true" in app_html
    assert "scheduleTableSave(180)" not in app_html
    assert "shiftFormula" in app_html
    assert "sheet-cell-in-range" in app_html
    assert "figurecheckCommitTable" in app_html
    assert "figurecheck-project-changed" in app_html
    assert "data-sheet-cell" in app_html
    assert "sheet-formula-input" in app_html
    assert "Editable data spreadsheet" in app_html
    assert "aria-label='Row 1, X'" in app_html
    assert "data-mark-rows" in app_html
    assert "aria-label='Row 0, X'" not in app_html
    assert "class='sheet-highlight-header'" not in app_html
    assert "data-select-all" in app_html
    assert ">Graph</th>" not in app_html
    assert "data-sheet-column-select='0'" in app_html
    assert "data-sheet-column-select='1'" in app_html
    assert "<span class='sheet-column-role'>X</span>" in app_html
    assert "<span class='sheet-column-role'>Y</span>" in app_html
    assert "id='sheet-column-actions'" in app_html
    assert "data-sheet-role='chart'" in app_html
    assert "data-sheet-role='series'" in app_html
    assert "data-sheet-role='uncertainty'" in app_html
    assert "data-sheet-role='group'" in app_html
    assert "applyColumnRole" in app_html
    assert "Updating graph from selected columns" in app_html
    assert 'fetch("/refresh"' in app_html
    assert 'await image.decode()' in app_html
    assert 'window.location.assign(form.action' not in app_html
    assert app_html.count("formnovalidate") == 5
    assert "value='add_column'" not in app_html
    assert "class='new-column-input'" not in app_html
    assert "data-sheet-new-column" in app_html
    assert "data-icon='column'" in app_html
    assert 'id="active-workspace" value="data"' in app_html


def test_web_spreadsheet_headers_show_all_graph_column_roles():
    df = pd.DataFrame(
        {
            "time": [1.0, 2.0],
            "value": [3.0, 4.0],
            "second": [5.0, 6.0],
            "uncertainty": [0.1, 0.2],
            "group": ["A", "B"],
        }
    )
    html = _render_app_page(
        "roles",
        df,
        {
            "x_col": ["time"],
            "y_col": ["value"],
            "y_cols": ["second"],
            "yerr_col": ["uncertainty"],
            "group_col": ["group"],
            "workspace": ["data"],
        },
        "roles.csv",
    ).decode("utf-8")

    assert html.count("<span class='sheet-column-role'>Y</span>") == 2
    assert "<span class='sheet-column-role'>Uncertainty</span>" in html
    assert "<span class='sheet-column-role'>Group</span>" in html


def test_web_outlier_removal_and_download_controls_do_not_auto_refresh_or_block():
    df = pd.DataFrame(
        {
            "x": list(range(10)),
            "y": [0, 1, 2, 3, 4, 5, 6, 7, 8, 100],
        }
    )

    app_html = _render_app_page(
        "controls",
        df,
        {"x_col": ["x"], "y_col": ["y"], "active_tab": ["stats"]},
        "data.csv",
    ).decode("utf-8")

    assert "data-no-auto='true' data-outlier-choice" in app_html
    assert 'id="remove-outliers-button"' in app_html
    assert 'id="remove-all-outliers-button"' in app_html
    assert 'name="outlier_iqr_multiplier"' in app_html
    assert "Removed outliers" in app_html
    assert "Restore all" not in app_html
    assert 'formaction="/remove" formmethod="post" formnovalidate' in app_html
    assert app_html.count("data-download-name=") == 3
    assert f"figurecheck-v{__version__}-figure.png" in app_html
    assert f"figurecheck-v{__version__}-plot.py" in app_html
    assert "text/html" in app_html
    assert "Could not export" in app_html
    assert "Preparing figure export" not in app_html


def test_web_suggested_points_show_coordinates_and_share_the_fit_baseline():
    x = list(range(30))
    y = [value**2 for value in x]
    y[15] += 400
    df = pd.DataFrame({"x": x, "y": y}, index=range(100, 130))

    session = {"table_formulas": {}}
    html = _render_app_page(
        "coordinate-outliers",
        df,
        {
            "x_col": ["x"],
            "y_col": ["y"],
            "fit_model": ["Polynomial"],
            "degree": ["2"],
            "stats_trend": ["Selected fit model"],
            "highlight_outliers": ["1"],
            "active_tab": ["stats"],
        },
        "data.csv",
        session,
    ).decode("utf-8")

    assert "Row 115" in html
    assert "x = 15" in html
    assert "y = 625" in html
    assert session["suggested_outlier_rows"]
    assert "name='suggested_outlier_rows'" not in html


def test_web_simple_mode_has_dual_log_aware_x_and_y_ranges_and_legend_position():
    df = pd.DataFrame({"x": [1.0, 10.0, 100.0], "y": [2.0, 20.0, 200.0]})

    html = _render_app_page(
        "simple-ranges",
        df,
        {
            "x_col": ["x"],
            "y_col": ["y"],
            "workspace_mode": ["Simple"],
            "log_x": ["1"],
            "log_y": ["1"],
            "legend_location": ["lower left"],
            "active_tab": ["graph"],
        },
        "data.csv",
    ).decode("utf-8")

    assert html.count('<div class="axis-range" data-axis-range') == 2
    assert 'data-range-axis="x"' in html
    assert 'data-range-axis="y"' in html
    assert html.count('data-range-log="true"') == 2
    assert 'name="x_range_min"' in html
    assert 'name="x_range_max"' in html
    assert 'name="y_range_min"' in html
    assert 'name="y_range_max"' in html
    assert 'name="legend_location"' in html
    assert "Automatic (best fit)" in html
    assert "setupAxisRanges" in html


def test_axis_ranges_start_padded_and_allow_linear_and_logarithmic_zoom_out():
    linear = _axis_range_limits(100.0, 200.0, False)
    logarithmic = _axis_range_limits(1.0, 100.0, True)
    expanded_log = _axis_range_limits(1.0, 100.0, True, 0.01, 10000.0)

    assert linear.automatic and logarithmic.automatic
    assert not expanded_log.automatic
    assert _axis_range_limits(0, 1, False, -0.025, 1.025).automatic
    assert _axis_range_limits(
        1, 100, True, float(f"{logarithmic.view_min:.12g}"), float(f"{logarithmic.view_max:.12g}")
    ).automatic
    assert not _axis_range_limits(0, 1, False, 0.2, 0.8).automatic
    assert linear.view_min == pytest.approx(97.5)
    assert linear.view_max == pytest.approx(202.5)
    assert linear.domain_min < linear.view_min
    assert linear.domain_max > linear.view_max
    assert logarithmic.view_min == pytest.approx(10**-0.05)
    assert logarithmic.view_max == pytest.approx(10**2.05)
    assert logarithmic.domain_min == pytest.approx(0.1)
    assert logarithmic.domain_max == pytest.approx(1000.0)
    assert expanded_log.view_min == pytest.approx(0.01)
    assert expanded_log.view_max == pytest.approx(10000.0)
    assert expanded_log.domain_min < expanded_log.view_min
    assert expanded_log.domain_max > expanded_log.view_max


@pytest.mark.parametrize(
    ("fit_model", "field_fragment", "label"),
    [
        ("Linear", 'data-fourier-label="Terms" hidden', "Polynomial degree"),
        ("Polynomial", 'data-fourier-label="Terms"><div', "Polynomial degree"),
        ("Fourier", 'data-fourier-label="Terms"><div', "Terms"),
    ],
)
def test_fit_complexity_control_only_appears_for_models_that_use_it(
    fit_model: str,
    field_fragment: str,
    label: str,
):
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0], "y": [2.0, 4.0, 6.0]})

    html = _render_app_page(
        f"fit-{fit_model}",
        df,
        {"x_col": ["x"], "y_col": ["y"], "fit_model": [fit_model], "active_tab": ["fit"]},
        "data.csv",
    ).decode("utf-8")

    assert field_fragment in html
    assert f"data-fit-complexity-label>{label}</label>" in html
    assert "syncFitComplexityControl" in html
    assert "select[name='fit_model']" in html


@pytest.mark.parametrize(
    ("fit_model", "visible_control", "hidden_control"),
    [
        ("Cubic spline", "data-spline-options>", "data-manual-function-options hidden"),
        ("Manual function", "data-manual-function-options>", "data-spline-options hidden"),
        ("Linear", "data-spline-options hidden", "data-manual-function-options hidden"),
    ],
)
def test_fit_model_specific_inputs_only_appear_when_relevant(
    fit_model: str,
    visible_control: str,
    hidden_control: str,
):
    df = pd.DataFrame({"x": np.linspace(0, 10, 12), "y": np.linspace(1, 5, 12)})

    html = _render_app_page(
        f"fit-options-{fit_model}",
        df,
        {"x_col": ["x"], "y_col": ["y"], "fit_model": [fit_model], "active_tab": ["fit"]},
        "data.csv",
    ).decode("utf-8")

    assert visible_control in html
    assert hidden_control in html
    assert 'name="spline_boundaries"' in html
    assert 'name="manual_function"' in html
    assert 'class="button" type="button" data-copy-fit=' in html
    assert 'class="button pro-only" type="button" data-copy-fit=' not in html


def test_required_fit_point_controls_are_compact_and_render_constrained_fit():
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0, 4.0], "y": [2.2, 3.9, 6.1, 7.8]})

    html = _render_app_page(
        "required-fit-point",
        df,
        {
            "x_col": ["x"],
            "y_col": ["y"],
            "fit_model": ["Linear"],
            "force_fit_point": ["1"],
            "fit_point_x": ["0"],
            "fit_point_y": ["0"],
            "force_fit_slope": ["1"],
            "fit_slope": ["1.5"],
            "active_tab": ["fit"],
        },
        "data.csv",
    ).decode("utf-8")

    assert 'name="force_fit_point" value="1" checked' in html
    assert 'data-fit-point-options>' in html
    assert 'name="fit_point_x" value="0"' in html
    assert 'name="fit_point_y" value="0"' in html
    assert 'name="force_fit_slope" value="1" checked' in html
    assert 'name="fit_slope" value="1.5"' in html
    assert 'name="show_fit_point" value="1" checked' in html
    assert "force_fit_point=1" in html


def test_web_graph_exposes_custom_data_legend_label():
    df = pd.DataFrame({"x": [0, 1, 2], "y": [1, 2, 4]})

    html = _render_app_page(
        "custom-data-label",
        df,
        {"x_col": ["x"], "y_col": ["y"], "data_label": ["Measurements"], "active_tab": ["graph"]},
        "data.csv",
    ).decode("utf-8")

    assert 'name="data_label" value="Measurements"' in html
    assert "Measurements" in html


def test_web_text_inputs_wait_for_change_before_updating_figure():
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0], "y": [2.0, 4.0, 6.0]})

    html = _render_app_page(
        "deferred-text-update",
        df,
        {"x_col": ["x"], "y_col": ["y"], "active_tab": ["fit"]},
        "data.csv",
    ).decode("utf-8")

    assert 'handle.addEventListener("change"' in html
    assert 'target.dataset.noAuto !== "true"' in html
    assert "input[type='text'], input[type='number'], input[type='range']" not in html
    assert 'event.key === "Enter"' in html
    assert "target.matches(\"input[type='text'], input[type='number']\")" in html


def test_web_table_update_converts_entered_values_and_preserves_unshown_rows():
    df = pd.DataFrame({"X": range(5), "Y": range(1000, 1005)})
    cells: list[str] = []
    for row in range(3):
        cells.extend([str(row), "9999" if row == 0 else str(1000 + row)])
    query = {
        "table_column": ["X", "Y"],
        "table_row_position": [str(row) for row in range(3)],
        "table_cell": cells,
        "table_action": ["apply"],
    }

    updated, rename_map, formulas = _updated_table_from_query(df, query)

    assert rename_map == {}
    assert formulas == {}
    assert len(updated) == 5
    assert updated.loc[0, "Y"] == 9999
    assert updated.loc[4, "Y"] == 1004


def test_web_table_formulas_calculate_and_remain_editable():
    df = blank_data_table().head(2)
    query = {
        "table_column": ["X", "Y"],
        "table_row_position": ["0", "1"],
        "table_cell": ["2", "10", "4", "=AVERAGE(A1:A2)"],
        "table_action": ["apply"],
    }

    updated, rename_map, formulas = _updated_table_from_query(df, query)

    assert rename_map == {}
    assert updated.to_dict(orient="list") == {"X": [2.0, 4.0], "Y": [10.0, 3.0]}
    assert formulas == {("1", "Y"): "=AVERAGE(A1:A2)"}

    html = _render_app_page(
        "formula-session",
        updated,
        {"x_col": ["X"], "y_col": ["Y"], "active_tab": ["data"]},
        "Untitled spreadsheet",
        session={"table_formulas": formulas},
    ).decode("utf-8")
    assert "data-cell-formula='=AVERAGE(A1:A2)'" in html
    assert "placeholder='Value or formula, e.g. =AVERAGE(A1:A5)'" in html
    assert "data-formula-functions=" in html
    assert "STDEV.S" in html and "FORECAST.LINEAR" in html


def test_web_spreadsheet_ignores_an_unused_trailing_column():
    df = pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]})
    query = {
        "table_column": ["X", "Y", ""],
        "table_row_position": ["0", "1"],
        "table_cell": ["1", "3", "", "2", "4", ""],
        "table_action": ["apply"],
    }

    updated, rename_map, formulas = _updated_table_from_query(df, query)

    assert list(updated.columns) == ["X", "Y"]
    assert rename_map == {}
    assert formulas == {}


def test_web_spreadsheet_creates_a_trailing_column_from_cells_or_header():
    df = pd.DataFrame({"X": [1.0, 2.0], "Y": [3.0, 4.0]})
    cell_query = {
        "table_column": ["X", "Y", ""],
        "table_row_position": ["0", "1"],
        "table_cell": ["1", "3", "5", "2", "4", "6"],
        "table_action": ["apply"],
    }

    from_cells, _, _ = _updated_table_from_query(df, cell_query)
    assert from_cells["Column C"].tolist() == [5.0, 6.0]

    header_query = {
        "table_column": ["X", "Y", "Temperature"],
        "table_row_position": ["0", "1"],
        "table_cell": ["1", "3", "", "2", "4", ""],
        "table_action": ["apply"],
    }
    from_header, _, _ = _updated_table_from_query(df, header_query, preserve_blank_rows=True)
    assert list(from_header.columns) == ["X", "Y", "Temperature"]
    assert from_header["Temperature"].isna().all()


def test_web_legacy_blank_add_column_action_is_safe():
    df = pd.DataFrame({"X": [1.0], "Y": [2.0]})
    query = {
        "table_column": ["X", "Y"],
        "table_row_position": ["0"],
        "table_cell": ["1", "2"],
        "table_action": ["add_column"],
        "new_column": [""],
    }

    updated, _, _ = _updated_table_from_query(df, query, preserve_blank_rows=True)

    assert list(updated.columns) == ["X", "Y", "Column C"]


def test_web_removed_outliers_section_lists_reversible_rows():
    df = pd.DataFrame({"x": [1.0, 2.0], "y": [3.0, 40.0]}, index=[10, 11])
    session = {
        "removed_outliers": df.loc[[11]].copy(),
        "table_formulas": {},
    }

    html = _render_app_page(
        "restore-rows",
        df.loc[[10]],
        {"x_col": ["x"], "y_col": ["y"], "active_tab": ["stats"]},
        "data.csv",
        session,
    ).decode("utf-8")

    assert "Row 11" in html
    assert "y=40.0" in html
    assert "id='restore-outliers-button'" in html
    assert "Restore all" in html


def test_python_export_is_available_in_simple_mode():
    df = pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 8]})

    html = _render_app_page(
        "simple-export",
        df,
        {"x_col": ["x"], "y_col": ["y"], "workspace_mode": ["Simple"]},
        "data.csv",
    ).decode("utf-8")

    python_link = html[html.index('href="/code?') : html.index("Export Python code")]
    assert "pro-only" not in python_link
    assert f'download="figurecheck-v{__version__}-plot.py"' in python_link


def test_comparisons_only_use_chosen_series_and_export_adjustments():
    import csv
    from io import StringIO

    df = pd.DataFrame({"x": range(6), "a": [5, 4, 7, 5, 4, 9], "b": range(6),
                       "c": [8, 10, 9, 12, 7, 6]})
    spec = FigureSpec(x_col="x", y_col="a", y_cols=("b", "c"))
    choices = _series_choices(df, spec)
    settings = WebSettings(study_series_a=choices[2].token, study_series_b=choices[0].token)
    metrics, tests = _comparison_values(df, spec, choices, settings)
    assert dict(metrics)["Mean A − B"] == pytest.approx((df.c - df.a).mean())
    assert len(tests) == 4
    assert all(p <= q <= 1 for _, _, p, _, q in tests if p is not None)
    exported = list(csv.reader(StringIO(_stats_csv(df, "file.csv", spec, settings).decode("utf-8-sig"))))
    assert ["A", "c"] in exported and ["B", "a"] in exported
    ranks = next(row for row in exported if row and row[0] == "Ranks")
    assert float(ranks[3]) == pytest.approx(tests[1][4])
    assert "BH q" in _comparison_html(df, spec, choices, settings)
    assert "different visible" in _comparison_html(df, spec, choices[:2], settings)


def test_paired_comparison_is_row_matched_and_invariant_to_units():
    from scipy.stats import ttest_rel

    df = pd.DataFrame({"x": range(6), "a": [8, 9, np.nan, 6, 1, 2], "b": [3, 8, 1, np.nan, 4, 1]})
    spec = FigureSpec(x_col="x", y_col="a", y_cols=("b",))
    settings = WebSettings(paired_data=True)
    reference = ttest_rel(df.dropna().a, df.dropna().b)
    for scale in (1, 1e-16):
        frame = df * scale
        choices = _series_choices(frame, spec)
        metrics, tests = _comparison_values(frame, spec, choices, settings)
        assert dict(metrics)["Matched rows"] == 4
        assert len(tests) == 2 and tests[0][2] == pytest.approx(reference.pvalue)
        assert "Welch" not in _comparison_html(frame, spec, choices, settings)
    constant = df.assign(b=df.a + 1)
    assert "identical" in _comparison_html(constant, spec, choices, settings)


def test_grouped_series_are_not_paired_by_position():
    df = pd.DataFrame({"x": range(6), "y": [5, 4, 7, 5, 4, 9], "group": ["A", "B"] * 3})
    spec = FigureSpec(x_col="x", y_col="y", group_col="group")
    choices = _series_choices(df, spec)
    assert "share source rows" in _comparison_html(df, spec, choices, WebSettings(paired_data=True))
    assert "Independent observations" in _comparison_html(df, spec, choices, WebSettings())

def test_whole_column_formulas_include_imported_rows_beyond_editor():
    original = pd.DataFrame({"time": range(300), "value": [1.] * 300})
    original.at[299, "value"] = 5.
    updated, _, formulas = _updated_table_from_query(original, {
        "table_column": ["time", "value", "summary"],
        "table_row_position": ["0", "1", "2", "3"],
        "table_cell": ["0", "2", "=SUM(B:B)", "1", "1", "=B300", "2", "1", "=COUNT(B:B)", "3", "1", "=ISBLANK(G20)"],
    })
    assert updated["summary"].head(4).tolist() == [305., 5., 300., 1.]
    assert len(formulas) == 4 and len(updated) == 300
    assert original.iloc[0, 1] == 1 and original.iloc[-1, 1] == 5
    assert updated.iloc[-1, 1] == 5


@pytest.mark.parametrize("first", ["0,0", "1.5,1.5", "-4.3,2.2e-3"])
def test_import_keeps_first_numeric_pair_even_when_repeated(first):
    plain = f"{first}\n2,5\n4,8\n"
    csv = _read_table_bytes("raw.csv", plain.encode())
    tsv = _read_table_bytes("raw.tsv", plain.replace(",", "\t").encode())
    assert csv.equals(tsv) and csv.shape == (3, 2)
    assert csv.iloc[0].tolist() == list(map(float, first.split(",")))
    assert list(csv.columns) == ["Column A", "Column B"]


def test_import_keeps_first_pair_on_each_sheet():
    payload = BytesIO()
    with pd.ExcelWriter(payload) as writer:
        pd.DataFrame([[0, 0], [1, 2]]).to_excel(writer, sheet_name="A", index=False, header=False)
        pd.DataFrame([[3, 4], [5, 6]]).to_excel(writer, sheet_name="B", index=False, header=False)
    frame = _read_table_bytes("raw.xlsx", payload.getvalue())
    assert frame.values.tolist() == [["A", 0, 0], ["A", 1, 2], ["B", 3, 4], ["B", 5, 6]]


def test_paste_with_group_name_at_the_front_uses_distinct_numeric_axes():
    incoming = {"x_col": ["Group"], "y_col": ["Time"]}
    table = pd.DataFrame({"Group": ["A", "B"], "Time": [1, 2], "Distance": [2, 4]})
    spec = _spec_from_query(table, incoming)
    assert (spec.x_col, spec.y_col) == ("Time", "Distance")
    partial = table[["Group", "Time"]]
    html = _render_app_page("partial", partial, incoming, "unfinished.csv").decode()
    assert "data-sheet-cell" in html and 'data-has-points="0"' in html
