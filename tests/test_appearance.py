import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
import pytest
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication

from figurecheck.core.models import FigureSpec
from figurecheck.desktop.app import MainWindow, WorkspaceModeDialog, _scale_stylesheet
from figurecheck.desktop.appearance import glass_stylesheet
from figurecheck.web.app import _render_app_page, _render_upload_page, _spec_from_query
from figurecheck.web.appearance import GLASS_CSS, load_glass_asset
from figurecheck.web.tutorials import render_tutorial_page


def test_glass_materials_cover_workspace_and_public_pages_with_self_hosted_runtime():
    data = pd.DataFrame({"x": [1, 2, 3], "y": [3, 5, 7]})
    pages = (
        _render_app_page("appearance", data, {"x_col": ["x"], "y_col": ["y"]}, "test.csv"),
        _render_upload_page(),
        render_tutorial_page("getting-started"),
    )
    for page in pages:
        html = page.decode() if isinstance(page, bytes) else page
        if '/static/glass/public.css?v=' in html:
            css, mime = load_glass_asset("public.css")
            assert mime.startswith("text/css")
            assert GLASS_CSS in css.decode()
        else:
            assert GLASS_CSS in html
        assert html.count('id=G-G0658477EP') == int('/static/glass/public.css?v=' in html)
        assert html.count('/static/glass/glass.js?v=') == 1
        assert html.count('/static/glass/glass.css?v=') == 1
    for safeguard in ("prefers-reduced-motion", "forced-colors", "@supports not", ":focus-visible"):
        assert safeguard in GLASS_CSS
    assert 'html[data-theme="dark"]' in GLASS_CSS
    assert 'html[data-theme="system"]' in GLASS_CSS
    assert '--accent: #1267b3' in GLASS_CSS
    assert '#246e63' not in GLASS_CSS


def test_large_layout_panels_are_plain_per_the_liquid_glass_screen_guide():
    for selector in ('.controls', '.workspace-toolbar'):
        declarations = GLASS_CSS.split(selector + ' {', 1)[1].split('}', 1)[0]
        assert 'background: var(--surface)' in declarations
        assert 'box-shadow: none' in declarations
        assert 'backdrop-filter' not in declarations


@pytest.mark.parametrize("theme", ["Light", "Dark"])
def test_appearance_does_not_modify_graph_settings(theme):
    data = pd.DataFrame({"x": [1, 2, 3], "y": [3, 5, 7]})
    spec = _spec_from_query(data, {"x_col": ["x"], "y_col": ["y"], "theme": [theme]}, "test.csv")
    assert spec.data_color == FigureSpec(x_col="x", y_col="y").data_color
    assert not spec.excluded_fit_rows
    assert spec.dpi == 100


@pytest.mark.parametrize("theme", ["Light", "Dark"])
def test_native_glass_theme_and_scaled_navigation_remain_usable(theme):
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None
    try:
        window.theme_combo.setCurrentText(theme)
        window.ui_size_spin.setValue(150)
        window.apply_theme()
        window.resize(1400, 950)
        window.show()
        app.processEvents()
        assert _scale_stylesheet(glass_stylesheet(theme == "Dark"), 1.5) in window.styleSheet()
        assert window.tabs.tabBar().usesScrollButtons()
        for index in (window.data_tab_index, window.fit_tab_index, window.stats_tab_index, window.export_tab_index):
            window.tabs.setCurrentIndex(index)
            app.processEvents()
            assert window.tabs.currentWidget().isVisible()
        text = window.palette().color(QPalette.ColorRole.Text)
        base = window.palette().color(QPalette.ColorRole.Base)
        assert (text.lightness() > base.lightness()) == (theme == "Dark")
        assert window.palette().color(QPalette.ColorRole.Highlight).name() == '#1267b3'
        assert "@canvas@" not in window.styleSheet()
        chooser_style = WorkspaceModeDialog._dialog_stylesheet(theme == "Dark")
        assert "QPushButton#ModeChoiceButton" in chooser_style
        assert glass_stylesheet(theme == "Dark") in chooser_style
    finally:
        window.close()
        app.processEvents()
