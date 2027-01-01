from __future__ import annotations

from dataclasses import asdict, fields, replace
from datetime import datetime
import html
from io import StringIO
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from figurecheck import __build_timestamp__, __version__
from figurecheck.core.models import BAR_CHARTS, DISTRIBUTIONS, GRAPH_TYPES, SUMMARY_CHARTS
from figurecheck.desktop.appearance import glass_stylesheet, glass_toolbar_stylesheet
from figurecheck.desktop.translations import LANGUAGES, has_translation, translate

from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt, QThread, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QFont, QIcon, QKeySequence, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QAbstractSpinBox,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDockWidget,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHeaderView,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QListView,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSplitter,
    QSplashScreen,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QTextEdit,
    QToolBar,
    QToolButton,
    QStyle,
    QVBoxLayout,
    QWidget,
)

if TYPE_CHECKING:
    import pandas as pd
    from figurecheck.core.inference import AutoFigureResult
    from figurecheck.core.models import FigureSpec, FitResult


np = None
pd = None
FigureCanvas = None
generate_matplotlib_script = None
guess_label = None
load_csv = None
numeric_columns = None
blank_data_table = None
normalize_edited_table = None
evaluate_spreadsheet_formulas = None
axis_validation_messages = None
infer_figure_spec = None
assess_fit_overfitting = None
create_figure = None
fit_curve = None
review_figure = None
describe_xy = None
gradient_uncertainty = None
compare_t_test = None
compare_mann_whitney = None
compare_ks = None
compare_residual_shift = None
compare_paired_t_test = None
detect_xy_outliers = None
run_classification_study_engine = None
compare_series_distributions_engine = None
clean_combined_xy = None
series_x_column_for_y = None
y_series_columns = None
axis_expression_label = None
AXIS_OPERATIONS = None
AXIS_TRANSFORMS = None
COMBINED_ROW_LABEL_COL = None
COMBINED_GROUP_COL = None
COMBINED_X_COL = None
COMBINED_X_SOURCE_COL = None
COMBINED_Y_COL = None
COMBINED_YERR_COL = None
FigureSpec = None


def _load_runtime_dependencies() -> None:
    global np
    global pd
    global FigureCanvas
    global generate_matplotlib_script
    global guess_label
    global load_csv
    global numeric_columns
    global blank_data_table
    global normalize_edited_table
    global evaluate_spreadsheet_formulas
    global axis_validation_messages
    global infer_figure_spec
    global assess_fit_overfitting
    global create_figure
    global fit_curve
    global review_figure
    global describe_xy
    global gradient_uncertainty
    global compare_t_test
    global compare_mann_whitney
    global compare_ks
    global compare_residual_shift
    global compare_paired_t_test
    global detect_xy_outliers
    global run_classification_study_engine
    global compare_series_distributions_engine
    global clean_combined_xy
    global series_x_column_for_y
    global y_series_columns
    global axis_expression_label
    global AXIS_OPERATIONS
    global AXIS_TRANSFORMS
    global COMBINED_ROW_LABEL_COL
    global COMBINED_GROUP_COL
    global COMBINED_X_COL
    global COMBINED_X_SOURCE_COL
    global COMBINED_Y_COL
    global COMBINED_YERR_COL
    global FigureSpec

    if pd is not None:
        return

    import numpy as np_module
    import pandas as pd_module
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

    from figurecheck.core.codegen import generate_matplotlib_script as generate_matplotlib_script_func
    from figurecheck.core.data import COMBINED_ROW_LABEL_COL as COMBINED_ROW_LABEL_COL_value
    from figurecheck.core.data import COMBINED_GROUP_COL as COMBINED_GROUP_COL_value
    from figurecheck.core.data import COMBINED_X_COL as COMBINED_X_COL_value
    from figurecheck.core.data import COMBINED_X_SOURCE_COL as COMBINED_X_SOURCE_COL_value
    from figurecheck.core.data import COMBINED_Y_COL as COMBINED_Y_COL_value
    from figurecheck.core.data import COMBINED_YERR_COL as COMBINED_YERR_COL_value
    from figurecheck.core.data import AXIS_OPERATIONS as AXIS_OPERATIONS_value
    from figurecheck.core.data import AXIS_TRANSFORMS as AXIS_TRANSFORMS_value
    from figurecheck.core.data import axis_expression_label as axis_expression_label_func
    from figurecheck.core.data import axis_validation_messages as axis_validation_messages_func
    from figurecheck.core.data import blank_data_table as blank_data_table_func
    from figurecheck.core.data import guess_label as guess_label_func
    from figurecheck.core.data import clean_combined_xy as clean_combined_xy_func
    from figurecheck.core.data import load_csv as load_csv_func
    from figurecheck.core.data import numeric_columns as numeric_columns_func
    from figurecheck.core.data import normalize_edited_table as normalize_edited_table_func
    from figurecheck.core.data import series_x_column_for_y as series_x_column_for_y_func
    from figurecheck.core.data import y_series_columns as y_series_columns_func
    from figurecheck.core.inference import infer_figure_spec as infer_figure_spec_func
    from figurecheck.core.fitting import fit_curve as fit_curve_func
    from figurecheck.core.formulas import evaluate_spreadsheet_formulas as evaluate_spreadsheet_formulas_func
    from figurecheck.core.models import FigureSpec as FigureSpec_class
    from figurecheck.core.overfitting import assess_fit_overfitting as assess_fit_overfitting_func
    from figurecheck.core.plotting import create_figure as create_figure_func
    from figurecheck.core.reviewer import review_figure as review_figure_func
    from figurecheck.core.statistics import compare_ks as compare_ks_func
    from figurecheck.core.statistics import compare_mann_whitney as compare_mann_whitney_func
    from figurecheck.core.statistics import compare_paired_t_test as compare_paired_t_test_func
    from figurecheck.core.statistics import compare_residual_shift as compare_residual_shift_func
    from figurecheck.core.statistics import compare_t_test as compare_t_test_func
    from figurecheck.core.statistics import describe_xy as describe_xy_func
    from figurecheck.core.statistics import detect_xy_outliers as detect_xy_outliers_func
    from figurecheck.core.statistics import gradient_uncertainty as gradient_uncertainty_func
    from figurecheck.core.classification_study import compare_series_distributions as compare_series_distributions_func
    from figurecheck.core.classification_study import run_classification_study as run_classification_study_func

    np = np_module
    pd = pd_module
    class PreviewCanvas(FigureCanvasQTAgg):
        """Present Agg's completed frame; redraw normally for resize and picking."""

        def __init__(self, figure):
            prepared = figure.canvas.get_renderer()
            super().__init__(figure)
            self._first_frame = prepared

        def draw(self):
            prepared, self._first_frame = self._first_frame, None
            if prepared is not None:
                renderer = self.get_renderer()
                if (renderer.width, renderer.height, renderer.dpi) == (prepared.width, prepared.height, prepared.dpi):
                    self.renderer = renderer
                    np_module.copyto(np_module.asarray(renderer.buffer_rgba()), np_module.asarray(prepared.buffer_rgba()))
                    self.update()
                    return
            super().draw()

    FigureCanvas = PreviewCanvas
    generate_matplotlib_script = generate_matplotlib_script_func
    guess_label = guess_label_func
    load_csv = load_csv_func
    numeric_columns = numeric_columns_func
    blank_data_table = blank_data_table_func
    normalize_edited_table = normalize_edited_table_func
    evaluate_spreadsheet_formulas = evaluate_spreadsheet_formulas_func
    axis_validation_messages = axis_validation_messages_func
    infer_figure_spec = infer_figure_spec_func
    assess_fit_overfitting = assess_fit_overfitting_func
    create_figure = create_figure_func
    fit_curve = fit_curve_func
    review_figure = review_figure_func
    describe_xy = describe_xy_func
    gradient_uncertainty = gradient_uncertainty_func
    compare_t_test = compare_t_test_func
    compare_mann_whitney = compare_mann_whitney_func
    compare_ks = compare_ks_func
    compare_residual_shift = compare_residual_shift_func
    compare_paired_t_test = compare_paired_t_test_func
    detect_xy_outliers = detect_xy_outliers_func
    run_classification_study_engine = run_classification_study_func
    compare_series_distributions_engine = compare_series_distributions_func
    clean_combined_xy = clean_combined_xy_func
    series_x_column_for_y = series_x_column_for_y_func
    y_series_columns = y_series_columns_func
    axis_expression_label = axis_expression_label_func
    AXIS_OPERATIONS = AXIS_OPERATIONS_value
    AXIS_TRANSFORMS = AXIS_TRANSFORMS_value
    COMBINED_ROW_LABEL_COL = COMBINED_ROW_LABEL_COL_value
    COMBINED_GROUP_COL = COMBINED_GROUP_COL_value
    COMBINED_X_COL = COMBINED_X_COL_value
    COMBINED_X_SOURCE_COL = COMBINED_X_SOURCE_COL_value
    COMBINED_Y_COL = COMBINED_Y_COL_value
    COMBINED_YERR_COL = COMBINED_YERR_COL_value
    FigureSpec = FigureSpec_class


APP_STYLESHEET = """
QMainWindow {
    background: #eef3f8;
}
QWidget {
    color: #182230;
    font-size: 10pt;
}
QWidget#ControlsSurface {
    background: #f8fafc;
    border-right: 1px solid #d7e0ea;
}
QTabWidget::pane {
    border: 0;
    background: transparent;
    margin-top: 8px;
}
QTabBar::tab {
    background: transparent;
    color: #526071;
    border: 0;
    border-bottom: 2px solid transparent;
    padding: 9px 12px;
    margin-right: 6px;
}
QTabBar::tab:selected {
    color: #0f5fa8;
    border-bottom-color: #1683d8;
    font-weight: 700;
}
QPushButton {
    background: #ffffff;
    color: #1f2937;
    border: 1px solid #cfd6df;
    border-radius: 4px;
    padding: 8px 10px;
}
QPushButton:hover {
    background: #f0f7ff;
    border-color: #78aee0;
}
QPushButton:pressed {
    background: #e2effc;
}
QFrame#ModeSwitch {
    background: #e5ebf2;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
}
QPushButton#ModeButton {
    background: transparent;
    color: #526071;
    border: 0;
    border-radius: 4px;
    min-height: 24px;
    padding: 4px 9px;
}
QPushButton#ModeButton:hover {
    background: #f3f7fb;
    color: #27445f;
}
QPushButton#ModeButton:checked {
    background: #ffffff;
    color: #0f5fa8;
    font-weight: 700;
}
QPushButton#PrimaryButton {
    background: #1267b3;
    color: #ffffff;
    border-color: #1267b3;
    font-weight: 700;
}
QPushButton#PrimaryButton:hover {
    background: #0e5b9f;
    border-color: #0e5b9f;
}
QPushButton#DangerButton {
    background: #fff7f6;
    color: #a63b32;
    border-color: #e8b8b3;
    font-weight: 700;
}
QPushButton#DangerButton:hover {
    background: #fde9e7;
    border-color: #d88880;
}
QPushButton#DangerButton:disabled {
    background: #edf0f3;
    color: #929aa5;
    border-color: #d7dde5;
}
QPushButton:disabled {
    color: #929aa5;
    background: #edf0f3;
}
QComboBox,
QLineEdit,
QTextEdit {
    background: #ffffff;
    color: #1f2937;
    border: 1px solid #ccd3dc;
    border-radius: 4px;
    padding: 5px 7px;
}
QSpinBox,
QDoubleSpinBox {
    background: #ffffff;
    color: #1f2937;
    border: 1px solid #ccd3dc;
    border-radius: 4px;
    min-height: 28px;
    padding: 5px 42px 5px 7px;
}
QSpinBox:hover,
QDoubleSpinBox:hover {
    border-color: #8ea8c3;
    background: #fbfcfd;
}
QSpinBox:focus,
QDoubleSpinBox:focus {
    border-color: #2f6fb3;
}
QComboBox {
    min-height: 28px;
    padding: 5px 38px 5px 9px;
}
QComboBox:hover {
    border-color: #8ea8c3;
    background: #fbfcfd;
}
QComboBox:focus {
    border-color: #2f6fb3;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 36px;
    border: 0;
    background: transparent;
}
QComboBox::down-arrow {
    image: none;
    width: 0;
    height: 0;
    border: 0;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #b9c6d3;
    border-radius: 4px;
    selection-background-color: #e5f0fb;
    selection-color: #1f2937;
    padding: 4px;
    outline: 0;
}
QComboBox QAbstractItemView::item {
    min-height: 26px;
    padding: 5px 8px;
}
QTextEdit {
    selection-background-color: #cfe4ff;
}
QSplitter::handle:horizontal {
    background: #cfd8e3;
    width: 8px;
    margin: 0 2px;
}
QSplitter::handle:horizontal:hover {
    background: #8ea8c3;
}
QLabel#StatusLabel {
    color: #4b5968;
    padding: 4px 2px;
}
QLabel#BusyLabel {
    background: #e8f2ff;
    border: 1px solid #9ec5f8;
    border-radius: 6px;
    color: #174a7c;
    font-weight: 700;
    padding: 8px 10px;
}
QGroupBox {
    border: 1px solid #d8e0e8;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 8px;
    background: #ffffff;
    font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #344055;
}
QFrame#InspectorCard {
    background: #eef7ff;
    border: 1px solid #b9d8f2;
    border-radius: 6px;
}
QLabel#BrandTitle {
    color: #102a43;
    font-size: 14pt;
    font-weight: 700;
}
QLabel#VersionBadge {
    background: #dceeff;
    color: #0f5fa8;
    border-radius: 6px;
    padding: 3px 7px;
    font-weight: 700;
}
QLabel#RangeSummary {
    color: #0f5fa8;
    font-weight: 700;
}
QToolButton#IconButton {
    background: #ffffff;
    border: 1px solid #c7d4e2;
    border-radius: 6px;
    min-width: 28px;
    min-height: 28px;
}
QToolButton#IconButton:hover {
    background: #e8f3fd;
    border-color: #78aee0;
}
QToolButton#InfoButton {
    background: #1267b3;
    color: #ffffff;
    border: 0;
    border-radius: 10px;
    min-width: 20px;
    max-width: 20px;
    min-height: 20px;
    max-height: 20px;
    font-weight: 700;
    font-style: italic;
}
QToolButton#InfoButton:hover { background: #0e5b9f; }
QToolBar#WorkspaceToolbar {
    background: #f8fafc;
    border: 0;
    border-bottom: 1px solid #d7e0ea;
    spacing: 5px;
    padding: 5px 8px;
}
QToolBar#WorkspaceToolbar QLabel {
    color: #526071;
    font-weight: 700;
    padding-right: 5px;
}
QToolBar#WorkspaceToolbar QToolButton {
    background: transparent;
    color: #344055;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 5px 8px;
}
QToolBar#WorkspaceToolbar QToolButton:hover,
QToolBar#WorkspaceToolbar QToolButton:checked {
    background: #e8f3fd;
    border-color: #9fc5e5;
    color: #0f5fa8;
}
QDockWidget::title {
    background: #eef3f8;
    color: #344055;
    border-bottom: 1px solid #d7e0ea;
    padding: 7px 9px;
    font-weight: 700;
}
QListWidget, QTableWidget {
    background: #ffffff;
    alternate-background-color: #f5f8fb;
    border: 1px solid #d6dee8;
    border-radius: 6px;
    selection-background-color: #dceeff;
    selection-color: #182230;
}
QWidget#SpreadsheetToolbar, QWidget#FormulaToolbar {
    background: #f8fafc;
    border-bottom: 1px solid #d6dee8;
}
QWidget#SpreadsheetToolbar QPushButton {
    min-height: 28px;
    padding: 4px 8px;
}
QLabel#CellReference {
    min-height: 28px;
    background: #eef3f8;
    border: 1px solid #c9d4df;
    color: #344055;
    font-weight: 700;
}
QLabel#TableEditStatus { color: #66788a; padding: 0 5px; }
QLineEdit#FormulaBar {
    min-height: 28px;
    padding: 3px 8px;
    border-radius: 0;
    background: #ffffff;
}
QTableWidget#SpreadsheetTable {
    border: 0;
    border-radius: 0;
    gridline-color: #d9e0e7;
    selection-background-color: #dceeff;
    selection-color: #182230;
}
QTableWidget#SpreadsheetTable QHeaderView::section {
    min-height: 27px;
    padding: 4px 7px;
    background: #eef2f6;
    border: 0;
    border-right: 1px solid #cfd8e2;
    border-bottom: 1px solid #c5d0dc;
    color: #344055;
    font-weight: 700;
}
QTableWidget#SpreadsheetTable QTableCornerButton::section {
    background: #e6ebf1;
    border: 0;
    border-right: 1px solid #c5d0dc;
    border-bottom: 1px solid #c5d0dc;
}
QSlider::groove:horizontal {
    height: 5px;
    background: #d7e1eb;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #4b9ddd;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 16px;
    height: 16px;
    margin: -6px 0;
    background: #ffffff;
    border: 2px solid #1267b3;
    border-radius: 8px;
}
QSlider:disabled::groove:horizontal, QSlider:disabled::sub-page:horizontal {
    background: #e1e6ec;
}
QSlider:disabled::handle:horizontal {
    background: #f3f5f7;
    border-color: #aeb8c4;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #b7c4d2;
    border-radius: 4px;
    min-height: 28px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
"""

DARK_APP_STYLESHEET = """
QMainWindow {
    background: #0f151d;
}
QWidget {
    color: #d9e1ea;
    font-size: 10pt;
}
QWidget#ControlsSurface {
    background: #141c25;
    border-right: 1px solid #2b3949;
}
QTabWidget::pane {
    border: 0;
    background: transparent;
    margin-top: 8px;
}
QTabBar::tab {
    background: transparent;
    color: #9aa8b8;
    border: 0;
    border-bottom: 2px solid transparent;
    padding: 9px 12px;
    margin-right: 6px;
}
QTabBar::tab:selected {
    color: #f3f7fb;
    border-bottom-color: #52a8ee;
    font-weight: 700;
}
QPushButton {
    background: #202832;
    color: #e7edf4;
    border: 1px solid #344153;
    border-radius: 4px;
    padding: 8px 10px;
}
QPushButton:hover {
    background: #263242;
    border-color: #57708d;
}
QPushButton:pressed {
    background: #314052;
}
QFrame#ModeSwitch {
    background: #101720;
    border: 1px solid #344153;
    border-radius: 6px;
}
QPushButton#ModeButton {
    background: transparent;
    color: #9aa8b8;
    border: 0;
    border-radius: 4px;
    min-height: 24px;
    padding: 4px 9px;
}
QPushButton#ModeButton:hover {
    background: #263242;
    color: #e7edf4;
}
QPushButton#ModeButton:checked {
    background: #263748;
    color: #ffffff;
    font-weight: 700;
}
QPushButton#PrimaryButton {
    background: #2385d0;
    color: #ffffff;
    border-color: #2385d0;
    font-weight: 700;
}
QPushButton#PrimaryButton:hover {
    background: #3297e4;
    border-color: #3297e4;
}
QPushButton#DangerButton {
    background: #2a2021;
    color: #ffb4ad;
    border-color: #68413e;
    font-weight: 700;
}
QPushButton#DangerButton:hover {
    background: #3a2728;
    border-color: #a45d57;
}
QPushButton#DangerButton:disabled {
    background: #1b222c;
    color: #6f7b89;
    border-color: #344153;
}
QPushButton:disabled {
    color: #6f7b89;
    background: #1b222c;
}
QComboBox,
QLineEdit,
QTextEdit {
    background: #1d2530;
    color: #edf2f7;
    border: 1px solid #3a4758;
    border-radius: 4px;
    padding: 5px 7px;
}
QSpinBox,
QDoubleSpinBox {
    background: #1d2530;
    color: #edf2f7;
    border: 1px solid #3a4758;
    border-radius: 4px;
    min-height: 28px;
    padding: 5px 42px 5px 7px;
}
QSpinBox:hover,
QDoubleSpinBox:hover,
QComboBox:hover {
    border-color: #6f8dae;
    background: #222c38;
}
QSpinBox:focus,
QDoubleSpinBox:focus,
QComboBox:focus {
    border-color: #6aa7e8;
}
QComboBox {
    min-height: 28px;
    padding: 5px 38px 5px 9px;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 36px;
    border: 0;
    background: transparent;
}
QComboBox::down-arrow {
    image: none;
    width: 0;
    height: 0;
    border: 0;
}
QComboBox QAbstractItemView {
    background: #202832;
    color: #edf2f7;
    border: 1px solid #44546a;
    border-radius: 4px;
    selection-background-color: #2f4f73;
    selection-color: #ffffff;
    padding: 4px;
    outline: 0;
}
QComboBox QAbstractItemView::item {
    min-height: 26px;
    padding: 5px 8px;
}
QTextEdit {
    selection-background-color: #315f90;
}
QSplitter::handle:horizontal {
    background: #344153;
    width: 8px;
    margin: 0 2px;
}
QSplitter::handle:horizontal:hover {
    background: #6aa7e8;
}
QLabel#StatusLabel {
    color: #aeb9c6;
    padding: 4px 2px;
}
QLabel#BusyLabel {
    background: #172b41;
    border: 1px solid #4d87c5;
    border-radius: 6px;
    color: #d7ebff;
    font-weight: 700;
    padding: 8px 10px;
}
QGroupBox {
    border: 1px solid #344153;
    border-radius: 6px;
    margin-top: 10px;
    padding-top: 8px;
    background: #17212b;
    font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #d9e1ea;
}
QFrame#InspectorCard {
    background: #172b3d;
    border: 1px solid #315b79;
    border-radius: 6px;
}
QLabel#BrandTitle {
    color: #f1f6fb;
    font-size: 14pt;
    font-weight: 700;
}
QLabel#VersionBadge {
    background: #193d5c;
    color: #a9d7fb;
    border-radius: 6px;
    padding: 3px 7px;
    font-weight: 700;
}
QLabel#RangeSummary {
    color: #8ecbfa;
    font-weight: 700;
}
QToolButton#IconButton {
    background: #202b37;
    border: 1px solid #3a4b5e;
    border-radius: 6px;
    min-width: 28px;
    min-height: 28px;
}
QToolButton#IconButton:hover {
    background: #263b4e;
    border-color: #5b92bd;
}
QToolButton#InfoButton {
    background: #3297e4;
    color: #ffffff;
    border: 0;
    border-radius: 10px;
    min-width: 20px;
    max-width: 20px;
    min-height: 20px;
    max-height: 20px;
    font-weight: 700;
    font-style: italic;
}
QToolButton#InfoButton:hover { background: #52a8ee; }
QToolBar#WorkspaceToolbar {
    background: #141c25;
    border: 0;
    border-bottom: 1px solid #2b3949;
    spacing: 5px;
    padding: 5px 8px;
}
QToolBar#WorkspaceToolbar QLabel {
    color: #9aa8b8;
    font-weight: 700;
    padding-right: 5px;
}
QToolBar#WorkspaceToolbar QToolButton {
    background: transparent;
    color: #c8d2dd;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 5px 8px;
}
QToolBar#WorkspaceToolbar QToolButton:hover,
QToolBar#WorkspaceToolbar QToolButton:checked {
    background: #263748;
    border-color: #45627e;
    color: #ffffff;
}
QDockWidget::title {
    background: #17212b;
    color: #d9e1ea;
    border-bottom: 1px solid #2b3949;
    padding: 7px 9px;
    font-weight: 700;
}
QListWidget, QTableWidget {
    background: #18222d;
    alternate-background-color: #1d2935;
    border: 1px solid #344354;
    border-radius: 6px;
    selection-background-color: #24547b;
    selection-color: #ffffff;
}
QWidget#SpreadsheetToolbar, QWidget#FormulaToolbar {
    background: #141c25;
    border-bottom: 1px solid #344354;
}
QWidget#SpreadsheetToolbar QPushButton {
    min-height: 28px;
    padding: 4px 8px;
}
QLabel#CellReference {
    min-height: 28px;
    background: #202c38;
    border: 1px solid #3a4a5b;
    color: #d9e1ea;
    font-weight: 700;
}
QLabel#TableEditStatus { color: #9aa8b8; padding: 0 5px; }
QLineEdit#FormulaBar {
    min-height: 28px;
    padding: 3px 8px;
    border-radius: 0;
    background: #18222d;
}
QTableWidget#SpreadsheetTable {
    border: 0;
    border-radius: 0;
    gridline-color: #334150;
    selection-background-color: #24547b;
    selection-color: #ffffff;
}
QTableWidget#SpreadsheetTable QHeaderView::section {
    min-height: 27px;
    padding: 4px 7px;
    background: #202b36;
    border: 0;
    border-right: 1px solid #3a4856;
    border-bottom: 1px solid #3a4856;
    color: #cbd5df;
    font-weight: 700;
}
QTableWidget#SpreadsheetTable QTableCornerButton::section {
    background: #27333f;
    border: 0;
    border-right: 1px solid #3a4856;
    border-bottom: 1px solid #3a4856;
}
QSlider::groove:horizontal {
    height: 5px;
    background: #354354;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #4da5e8;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 16px;
    height: 16px;
    margin: -6px 0;
    background: #e7f2fb;
    border: 2px solid #52a8ee;
    border-radius: 8px;
}
QSlider:disabled::groove:horizontal, QSlider:disabled::sub-page:horizontal {
    background: #2b3541;
}
QSlider:disabled::handle:horizontal {
    background: #35404c;
    border-color: #687584;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #4a5a6c;
    border-radius: 4px;
    min-height: 28px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}
"""

APP_VERSION = __version__
BUILD_TIMESTAMP = __build_timestamp__
INTERNAL_DPI = 100
APP_DEFAULT_SERIES_COLORS = (
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#9467bd",
    "#8c564b",
    "#17becf",
)


def _fit_check_signal_text(assessment) -> tuple[str, str, str]:
    if hasattr(assessment, "summary"):
        return assessment.summary(), assessment.risk, assessment.diagnosis
    reason_text = "; ".join(assessment.reasons[:2]) or "fit complexity looks reasonable"
    reasons_joined = " ".join(assessment.reasons)
    overfit_reason_tokens = (
        "validation error",
        "simpler fit",
        "fewer Fourier",
        "parameter",
        "wiggly",
        "edge holdout",
        "extra curvature",
        "limited benefit",
    )
    underfit_reason_tokens = (
        "more complex fit",
        "both high",
        "misses substantial structure",
        "very simple",
    )
    has_overfit_evidence = assessment.diagnosis == "overfit" or any(
        token in reasons_joined for token in overfit_reason_tokens
    )
    has_underfit_evidence = assessment.diagnosis == "underfit" or any(
        token in reasons_joined for token in underfit_reason_tokens
    )

    if has_overfit_evidence and assessment.score >= 0.25:
        signal_name = "validation overfitting evidence"
        signal_state = "high" if assessment.score >= 0.55 else "moderate"
    elif has_underfit_evidence and assessment.score >= 0.25:
        signal_name = "validation underfitting evidence"
        signal_state = "underfit"
    else:
        signal_name = "validation fit evidence"
        signal_state = "low" if assessment.score < 0.25 else assessment.risk

    notes: list[str] = []
    if has_overfit_evidence and assessment.ml_signal is not None:
        if assessment.ml_signal + 0.30 < assessment.score:
            notes.append(f"ML overfitting signal {assessment.ml_signal:.0%} disagrees with validation diagnostics")
        else:
            notes.append(f"ML overfitting signal {assessment.ml_signal:.0%}")
    elif has_underfit_evidence and assessment.underfit_signal is not None:
        if assessment.underfit_signal + 0.30 < assessment.score:
            notes.append(f"ML underfitting signal {assessment.underfit_signal:.0%} disagrees with validation diagnostics")
        else:
            notes.append(f"ML underfitting signal {assessment.underfit_signal:.0%}")
    elif assessment.ml_signal is not None:
        notes.append(f"ML overfitting signal {assessment.ml_signal:.0%}")

    note_text = f" {'; '.join(notes)}. " if notes else " "
    text = f"Fit check: {signal_name} {assessment.score:.0%}.{note_text}Evidence: {reason_text}."
    history_label = signal_name if not notes else f"{signal_name}; {notes[0]}"
    return text, signal_state, history_label


def _scale_stylesheet(stylesheet: str, scale: float) -> str:
    return (
        stylesheet.replace("font-size: 10pt;", f"font-size: {10 * scale:.1f}pt;")
        .replace("font-size: 14pt;", f"font-size: {14 * scale:.1f}pt;")
        .replace("min-height: 28px;", f"min-height: {max(24, int(28 * scale))}px;")
    )


def _embedded_button_stylesheet(dark: bool, top: bool | None = None) -> str:
    if dark:
        background = "#343e38"
        hover = "#344153"
        pressed = "#20374c"
        border = "#56616c"
    else:
        background = "#f1f4f3"
        hover = "#e8f3fd"
        pressed = "#d5e8f8"
        border = "#c6d1dc"

    radius = ""
    separator = ""
    if top is None:
        radius = "border-top-right-radius: 4px; border-bottom-right-radius: 4px;"
    elif top:
        radius = "border-top-right-radius: 4px;"
        separator = f"border-bottom: 1px solid {border};"
    else:
        radius = "border-bottom-right-radius: 4px;"

    return f"""
        QToolButton {{
            background: {background};
            border: 0;
            border-left: 1px solid {border};
            {separator}
            {radius}
            padding: 0;
        }}
        QToolButton:hover {{
            background: {hover};
        }}
        QToolButton:pressed {{
            background: {pressed};
        }}
        """


def _make_palette(dark: bool) -> QPalette:
    palette = QPalette()

    if dark:
        window = QColor("#191c1c")
        base = QColor("#282e2b")
        alternate = QColor("#232927")
        text = QColor("#f0f4f2")
        disabled = QColor("#6f7b89")
        button = QColor("#2b322f")
        highlight = QColor("#1267b3")
        highlighted_text = QColor("#ffffff")
    else:
        window = QColor("#edf0f0")
        base = QColor("#ffffff")
        alternate = QColor("#f5f7f6")
        text = QColor("#202727")
        disabled = QColor("#929aa5")
        button = QColor("#ffffff")
        highlight = QColor("#1267b3")
        highlighted_text = QColor("#ffffff")

    palette.setColor(QPalette.ColorRole.Window, window)
    palette.setColor(QPalette.ColorRole.WindowText, text)
    palette.setColor(QPalette.ColorRole.Base, base)
    palette.setColor(QPalette.ColorRole.AlternateBase, alternate)
    palette.setColor(QPalette.ColorRole.ToolTipBase, base)
    palette.setColor(QPalette.ColorRole.ToolTipText, text)
    palette.setColor(QPalette.ColorRole.Text, text)
    palette.setColor(QPalette.ColorRole.Button, button)
    palette.setColor(QPalette.ColorRole.ButtonText, text)
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Highlight, highlight)
    palette.setColor(QPalette.ColorRole.HighlightedText, highlighted_text)
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, disabled)
    palette.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, disabled)

    return palette


class ButtonComboBox(QComboBox):
    def __init__(self) -> None:
        super().__init__()
        self._popup_open = False
        self.arrow_button = QToolButton(self)
        self.arrow_button.setArrowType(Qt.ArrowType.DownArrow)
        self.arrow_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.arrow_button.clicked.connect(self.showPopup)
        self.set_dark_mode(False)

    def set_dark_mode(self, dark: bool) -> None:
        self.arrow_button.setStyleSheet(_embedded_button_stylesheet(dark))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self.arrow_button.setGeometry(self.width() - 36, 1, 35, self.height() - 2)

    def showPopup(self) -> None:
        self._popup_open = True
        super().showPopup()

    def hidePopup(self) -> None:
        super().hidePopup()
        self._popup_open = False

    def wheelEvent(self, event) -> None:
        if self._popup_open:
            super().wheelEvent(event)
        else:
            event.ignore()


class ActivePageTabWidget(QTabWidget):
    """Size the tab container from the visible page instead of its tallest page."""

    activePageGeometryChanged = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.currentChanged.connect(self._active_page_changed)

    def _active_page_height(self) -> int:
        page = self.currentWidget()
        page_height = page.sizeHint().height() if page is not None else 0
        return page_height + self.tabBar().sizeHint().height() + 10

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        hint.setHeight(self._active_page_height())
        return hint

    def minimumSizeHint(self) -> QSize:
        return QSize(0, self._active_page_height())

    @Slot(int)
    def _active_page_changed(self, _index: int) -> None:
        self.updateGeometry()
        parent = self.parentWidget()
        if parent is not None:
            layout = parent.layout()
            if layout is not None:
                layout.invalidate()
                layout.activate()
            parent.updateGeometry()
        self.activePageGeometryChanged.emit()


class ContentAwareScrollArea(QScrollArea):
    """Scroll only when the current controls page is taller than the viewport."""

    def __init__(self) -> None:
        super().__init__()
        self._size_sync_scheduled = False
        self._syncing_size = False
        self._size_sync_timer = QTimer(self)
        self._size_sync_timer.setSingleShot(True)
        self._size_sync_timer.timeout.connect(self._sync_widget_size)

    def setWidget(self, widget: QWidget) -> None:
        previous = self.widget()
        if previous is not None:
            previous.removeEventFilter(self)
        super().setWidget(widget)
        widget.installEventFilter(self)
        self.schedule_widget_size_sync()

    def resizeEvent(self, event: object) -> None:
        super().resizeEvent(event)
        self.schedule_widget_size_sync()

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if watched is self.widget() and event.type() == QEvent.Type.LayoutRequest:
            self.schedule_widget_size_sync()
        return super().eventFilter(watched, event)

    @Slot()
    def schedule_widget_size_sync(self) -> None:
        if self._size_sync_scheduled:
            return
        self._size_sync_scheduled = True
        self._size_sync_timer.start(0)

    def _sync_widget_size(self) -> None:
        self._size_sync_scheduled = False
        if self._syncing_size:
            return
        content = self.widget()
        if content is None:
            return
        self._syncing_size = True
        try:
            required_height = content.minimumSizeHint().height()
            target_height = max(self.viewport().height(), required_height)
            target_width = max(0, self.viewport().width())
            target_size = QSize(target_width, target_height)
            if content.size() != target_size:
                content.resize(target_size)
        finally:
            self._syncing_size = False


def _create_stepper_button(parent: QWidget, arrow: Qt.ArrowType, top: bool) -> QToolButton:
    button = QToolButton(parent)
    button.setArrowType(arrow)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setStyleSheet(_embedded_button_stylesheet(False, top))
    return button


class ButtonSpinBox(QSpinBox):
    def __init__(self) -> None:
        super().__init__()
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.up_button = _create_stepper_button(self, Qt.ArrowType.UpArrow, top=True)
        self.down_button = _create_stepper_button(self, Qt.ArrowType.DownArrow, top=False)
        self.up_button.clicked.connect(self.stepUp)
        self.down_button.clicked.connect(self.stepDown)

    def set_dark_mode(self, dark: bool) -> None:
        self.up_button.setStyleSheet(_embedded_button_stylesheet(dark, top=True))
        self.down_button.setStyleSheet(_embedded_button_stylesheet(dark, top=False))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        button_width = 36
        half_height = self.height() // 2
        self.up_button.setGeometry(self.width() - button_width, 1, button_width - 1, half_height - 1)
        self.down_button.setGeometry(
            self.width() - button_width,
            half_height,
            button_width - 1,
            self.height() - half_height - 1,
        )


class ButtonDoubleSpinBox(QDoubleSpinBox):
    def __init__(self) -> None:
        super().__init__()
        self.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.up_button = _create_stepper_button(self, Qt.ArrowType.UpArrow, top=True)
        self.down_button = _create_stepper_button(self, Qt.ArrowType.DownArrow, top=False)
        self.up_button.clicked.connect(self.stepUp)
        self.down_button.clicked.connect(self.stepDown)

    def set_dark_mode(self, dark: bool) -> None:
        self.up_button.setStyleSheet(_embedded_button_stylesheet(dark, top=True))
        self.down_button.setStyleSheet(_embedded_button_stylesheet(dark, top=False))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        button_width = 36
        half_height = self.height() // 2
        self.up_button.setGeometry(self.width() - button_width, 1, button_width - 1, half_height - 1)
        self.down_button.setGeometry(
            self.width() - button_width,
            half_height,
            button_width - 1,
            self.height() - half_height - 1,
        )


class SpreadsheetTableWidget(QTableWidget):
    """Compact table editor with familiar spreadsheet copy, paste, and navigation."""

    rowsAppended = Signal(int)
    structureEdited = Signal()

    @staticmethod
    def _column_name(column: int) -> str:
        name = ""
        value = column + 1
        while value:
            value, remainder = divmod(value - 1, 26)
            name = chr(65 + remainder) + name
        return name

    def _copy_selection(self) -> None:
        indexes = self.selectedIndexes()
        if not indexes:
            return
        rows = range(min(index.row() for index in indexes), max(index.row() for index in indexes) + 1)
        columns = range(
            min(index.column() for index in indexes),
            max(index.column() for index in indexes) + 1,
        )
        selected = {(index.row(), index.column()) for index in indexes}
        text = "\n".join(
            "\t".join(
                self.item(row, column).text()
                if (row, column) in selected and self.item(row, column) is not None
                else ""
                for column in columns
            )
            for row in rows
        )
        QApplication.clipboard().setText(text)

    def _paste_clipboard(self) -> None:
        text = QApplication.clipboard().text()
        if not text:
            return
        matrix = [line.split("\t") for line in text.rstrip("\r\n").splitlines()]
        if not matrix:
            return
        start_row = max(0, self.currentRow())
        start_column = max(0, self.currentColumn())
        required_rows = start_row + len(matrix)
        required_columns = start_column + max(len(row) for row in matrix)

        added_rows = max(0, required_rows - self.rowCount())
        for _ in range(added_rows):
            self.insertRow(self.rowCount())
        if added_rows:
            self.rowsAppended.emit(added_rows)

        for column in range(self.columnCount(), required_columns):
            self.insertColumn(column)
            self.setHorizontalHeaderItem(
                column,
                QTableWidgetItem(f"Column {self._column_name(column)}"),
            )

        for row_offset, values in enumerate(matrix):
            for column_offset, value in enumerate(values):
                row = start_row + row_offset
                column = start_column + column_offset
                item = self.item(row, column)
                if item is None:
                    item = QTableWidgetItem()
                    self.setItem(row, column, item)
                item.setText(value)
        self.setCurrentCell(start_row, start_column)
        self.structureEdited.emit()

    def _clear_selection_values(self) -> None:
        for index in self.selectedIndexes():
            item = self.item(index.row(), index.column())
            if item is None:
                item = QTableWidgetItem()
                self.setItem(index.row(), index.column(), item)
            item.setText("")
        self.structureEdited.emit()

    def keyPressEvent(self, event) -> None:
        if event.matches(QKeySequence.StandardKey.Copy):
            self._copy_selection()
            return
        if event.matches(QKeySequence.StandardKey.Paste):
            self._paste_clipboard()
            return
        if (
            event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace)
            and self.state() != QAbstractItemView.State.EditingState
            and self.selectedIndexes()
        ):
            self._clear_selection_values()
            return
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.state() != QAbstractItemView.State.EditingState:
            next_row = min(self.rowCount() - 1, max(0, self.currentRow() + 1))
            self.setCurrentCell(next_row, max(0, self.currentColumn()))
            return
        super().keyPressEvent(event)


class DataRangeControl(QWidget):
    rangeChanged = Signal(float, float)

    def __init__(self) -> None:
        super().__init__()
        self._minimum = 0.0
        self._maximum = 1.0
        self._updating = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        summary_row = QHBoxLayout()
        summary_row.setContentsMargins(0, 0, 0, 0)
        self.summary_label = QLabel("Full X range")
        self.summary_label.setObjectName("RangeSummary")
        self.reset_button = QToolButton()
        self.reset_button.setObjectName("IconButton")
        self.reset_button.setToolTip("Reset to the full data range")
        self.reset_button.setAutoRaise(False)
        summary_row.addWidget(self.summary_label, 1)
        summary_row.addWidget(self.reset_button)
        layout.addLayout(summary_row)

        self.lower_slider = QSlider(Qt.Orientation.Horizontal)
        self.upper_slider = QSlider(Qt.Orientation.Horizontal)
        for slider in (self.lower_slider, self.upper_slider):
            slider.setRange(0, 1000)
            slider.setTracking(True)
        self.lower_slider.setValue(0)
        self.upper_slider.setValue(1000)

        lower_row = QHBoxLayout()
        lower_row.setContentsMargins(0, 0, 0, 0)
        lower_label = QLabel("From")
        lower_label.setMinimumWidth(36)
        lower_row.addWidget(lower_label)
        lower_row.addWidget(self.lower_slider, 1)
        layout.addLayout(lower_row)

        upper_row = QHBoxLayout()
        upper_row.setContentsMargins(0, 0, 0, 0)
        upper_label = QLabel("To")
        upper_label.setMinimumWidth(36)
        upper_row.addWidget(upper_label)
        upper_row.addWidget(self.upper_slider, 1)
        layout.addLayout(upper_row)

        self.lower_slider.valueChanged.connect(self._lower_changed)
        self.upper_slider.valueChanged.connect(self._upper_changed)
        self.reset_button.clicked.connect(self.reset)
        self.setEnabled(False)

    @staticmethod
    def _format_value(value: float) -> str:
        if value == 0:
            return "0"
        if abs(value) >= 10000 or abs(value) < 0.001:
            return f"{value:.4g}"
        return f"{value:.6g}"

    def set_reset_icon(self, icon: QIcon) -> None:
        self.reset_button.setIcon(icon)

    def set_bounds(
        self,
        minimum: float,
        maximum: float,
        selected_minimum: float | None = None,
        selected_maximum: float | None = None,
    ) -> None:
        if not np.isfinite(minimum) or not np.isfinite(maximum) or maximum <= minimum:
            self.setEnabled(False)
            self.summary_label.setText("X range unavailable")
            return
        self._minimum = float(minimum)
        self._maximum = float(maximum)
        self._updating = True
        self.lower_slider.setValue(self._value_to_position(selected_minimum if selected_minimum is not None else minimum))
        self.upper_slider.setValue(self._value_to_position(selected_maximum if selected_maximum is not None else maximum))
        self._updating = False
        self.setEnabled(True)
        self._update_summary()

    def _position_to_value(self, position: int) -> float:
        return self._minimum + (self._maximum - self._minimum) * position / 1000.0

    def _value_to_position(self, value: float) -> int:
        fraction = (float(value) - self._minimum) / (self._maximum - self._minimum)
        return max(0, min(1000, int(round(fraction * 1000))))

    def selected_bounds(self) -> tuple[float | None, float | None]:
        if not self.isEnabled() or (self.lower_slider.value() == 0 and self.upper_slider.value() == 1000):
            return None, None
        return (
            self._position_to_value(self.lower_slider.value()),
            self._position_to_value(self.upper_slider.value()),
        )

    def reset(self) -> None:
        self._updating = True
        self.lower_slider.setValue(0)
        self.upper_slider.setValue(1000)
        self._updating = False
        self._update_summary()
        self.rangeChanged.emit(self._minimum, self._maximum)

    def _lower_changed(self, value: int) -> None:
        if value >= self.upper_slider.value():
            self.upper_slider.setValue(min(1000, value + 1))
        self._range_changed()

    def _upper_changed(self, value: int) -> None:
        if value <= self.lower_slider.value():
            self.lower_slider.setValue(max(0, value - 1))
        self._range_changed()

    def _range_changed(self) -> None:
        if self._updating:
            return
        self._update_summary()
        lower, upper = self.selected_bounds()
        self.rangeChanged.emit(
            self._minimum if lower is None else lower,
            self._maximum if upper is None else upper,
        )

    def _update_summary(self) -> None:
        lower = self._position_to_value(self.lower_slider.value())
        upper = self._position_to_value(self.upper_slider.value())
        if self.lower_slider.value() == 0 and self.upper_slider.value() == 1000:
            self.summary_label.setText(
                f"Full X range: {self._format_value(self._minimum)} to {self._format_value(self._maximum)}"
            )
        else:
            self.summary_label.setText(f"Showing X: {self._format_value(lower)} to {self._format_value(upper)}")


class FigureUpdateWorker(QObject):
    finished = Signal(int, object, object)
    failed = Signal(int, object)

    def __init__(self, request_id: int, df: object, spec: object) -> None:
        super().__init__()
        self.request_id = request_id
        self.df = df
        self.spec = spec

    def run(self) -> None:
        try:
            from matplotlib.backends.backend_agg import FigureCanvasAgg

            fig, fit = create_figure(self.df, self.spec)
            FigureCanvasAgg(fig).draw()
            self.finished.emit(self.request_id, fig, fit)
        except Exception as exc:
            self.failed.emit(self.request_id, exc)


class FigureExportWorker(QObject):
    finished = Signal(str)
    failed = Signal(object)

    def __init__(
        self,
        df: object,
        spec: object,
        export_path: Path,
        export_format: str,
        dpi: int,
        jpeg_quality: int,
    ) -> None:
        super().__init__()
        self.df = df
        self.spec = spec
        self.export_path = export_path
        self.export_format = export_format
        self.dpi = dpi
        self.jpeg_quality = jpeg_quality

    @Slot()
    def run(self) -> None:
        fig = None
        try:
            fig, _ = create_figure(self.df, self.spec)
            save_kwargs: dict[str, object] = {
                "dpi": self.dpi,
                "format": self.export_format,
            }
            if self.export_format == "jpeg":
                save_kwargs["pil_kwargs"] = {"quality": self.jpeg_quality}
            fig.savefig(self.export_path, **save_kwargs)
            self.finished.emit(str(self.export_path))
        except Exception as exc:
            self.failed.emit(exc)
        finally:
            if fig is not None:
                fig.clear()


def _clean_series_xy(df: object, spec: object, y_col: str, group: str | None, *, for_fit: bool = False) -> object:
    yerr_col = spec.error_for(y_col)
    series_xy = clean_combined_xy(
        df,
        spec.x_col,
        y_col,
        x_cols=spec.x_cols,
        yerr_col=yerr_col,
        group_col=spec.group_col,
        group_values=spec.group_values,
        group_label=spec.group_label,
        group_merge_rules=spec.group_merge_rules,
        x_calc_op=spec.x_calc_op,
        x_calc_col=spec.x_calc_col,
        y_calc_op=spec.y_calc_op,
        y_calc_col=spec.y_calc_col,
        x_transform=spec.x_transform,
        y_transform=spec.y_transform,
    )
    if group is not None and COMBINED_GROUP_COL in series_xy.columns:
        series_xy = series_xy[series_xy[COMBINED_GROUP_COL].astype(str) == group]
    if spec.x_range_min is not None:
        series_xy = series_xy[series_xy[COMBINED_X_COL] >= spec.x_range_min]
    if spec.x_range_max is not None:
        series_xy = series_xy[series_xy[COMBINED_X_COL] <= spec.x_range_max]
    if for_fit:
        series_xy = series_xy.loc[~series_xy[COMBINED_ROW_LABEL_COL].astype(str).isin(spec.excluded_fit_rows)]
    return series_xy


def _series_statistics(df, spec, y_col, group, fit):
    selected_xy = _clean_series_xy(df, spec, y_col, group)
    if selected_xy.empty:
        return selected_xy, None, None, None, "", ""

    x = selected_xy[COMBINED_X_COL].to_numpy(dtype=float)
    y = selected_xy[COMBINED_Y_COL].to_numpy(dtype=float)
    baseline_label = "linear trend"
    baseline_y = None
    training_xy = selected_xy.loc[~selected_xy[COMBINED_ROW_LABEL_COL].astype(str).isin(spec.excluded_fit_rows)]
    analysis_x = training_xy[COMBINED_X_COL].to_numpy(dtype=float)
    analysis_y = training_xy[COMBINED_Y_COL].to_numpy(dtype=float)

    if fit is not None:
        baseline_label = f"{fit.model} fit"
        analysis_x = np.asarray(fit.x_sorted, dtype=float)
        baseline_y = np.asarray(fit.y_fit, dtype=float)
        analysis_y = baseline_y + np.asarray(fit.residuals, dtype=float)

    stats = describe_xy(analysis_x, analysis_y, baseline_y)
    detection_baseline = np.interp(x, fit.curve_x, fit.curve_y) if fit is not None else None
    outliers = detect_xy_outliers(x, y, spec.outlier_method, detection_baseline, spec.outlier_iqr_multiplier)
    gradient, note = MainWindow._gradient_uncertainty_for_selection(training_xy, spec, y_col)
    return selected_xy, stats, outliers, gradient, note, baseline_label


class FigureAnalysisWorker(QObject):
    statistics_ready = Signal(int, object)
    finished = Signal(int, object, object)
    failed = Signal(int, object)

    def __init__(self, request_id: int, df: object, spec: object, analysis_y_col: str, analysis_group: str | None) -> None:
        super().__init__()
        self.request_id = request_id
        self.df = df
        self.spec = spec
        self.analysis_y_col = analysis_y_col
        self.analysis_group = analysis_group
        self.fit = None

    def run(self) -> None:
        try:
            if self.spec.graph_type in SUMMARY_CHARTS:
                from figurecheck.core import chart_summary, charts
                statistics = chart_summary.overview(charts.chart_samples(self.df, self.spec), self.spec, compact=True)
            else:
                statistics = _series_statistics(self.df, self.spec, self.analysis_y_col, self.analysis_group, self.fit)
            self.statistics_ready.emit(self.request_id, statistics)
            assessment = None
            if self.spec.graph_type not in SUMMARY_CHARTS and self.spec.fit_model in {"Polynomial", "Fourier"}:
                selected_xy = _clean_series_xy(self.df, self.spec, self.analysis_y_col, self.analysis_group, for_fit=True)
                if not selected_xy.empty:
                    assessment = assess_fit_overfitting(
                        selected_xy[COMBINED_X_COL].to_numpy(dtype=float),
                        selected_xy[COMBINED_Y_COL].to_numpy(dtype=float),
                        self.spec.fit_model,
                        self.spec.polynomial_degree,
                        constrained=self.spec.force_fit_point,
                        weighted=self.spec.fit_model == "Polynomial" and self.spec.regression_method != "Ordinary",
                    )
            findings = review_figure(self.df, self.spec, fit_assessment=assessment)
            self.finished.emit(self.request_id, findings, assessment)
        except Exception as exc:
            self.failed.emit(self.request_id, exc)


class ClassificationStudyWorker(QObject):
    finished = Signal(object)
    failed = Signal(object)

    def __init__(self, df: object, settings: dict[str, object]) -> None:
        super().__init__()
        self.df = df
        self.settings = settings

    def run(self) -> None:
        try:
            settings = dict(self.settings)
            study_mode = settings.pop("_study_mode", "classification")
            if study_mode == "series":
                result = compare_series_distributions_engine(**settings)
            else:
                result = run_classification_study_engine(self.df, **settings)
            self.finished.emit(result)
        except Exception as exc:
            self.failed.emit(exc)


class RuntimeDependencyWorker(QObject):
    finished = Signal()
    failed = Signal(object)

    @Slot()
    def run(self) -> None:
        try:
            _load_runtime_dependencies()
            self.finished.emit()
        except Exception as exc:
            self.failed.emit(exc)


class WorkspaceModeDialog(QDialog):
    def __init__(self, runtime_loading: bool = False) -> None:
        super().__init__()
        self.selected_mode = "Simple"
        self.selected_language = "English"
        self._runtime_state = "loading" if runtime_loading else "ready"
        self._pending_mode: str | None = None
        self.setWindowTitle("Choose a FigureCheck workspace")
        self.setModal(True)
        self.setMinimumSize(600, 360)
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(14)

        self.title_label = QLabel("Choose your workspace")
        self.title_label.setObjectName("ModeDialogTitle")
        self.subtitle_label = QLabel(
            "Start with the essentials or open the complete FigureCheck toolset. "
            "You can change this later in Settings."
        )
        self.subtitle_label.setObjectName("ModeDialogSubtitle")
        self.subtitle_label.setWordWrap(True)
        layout.addWidget(self.title_label)
        layout.addWidget(self.subtitle_label)

        language_row = QHBoxLayout()
        language_row.setContentsMargins(0, 0, 0, 0)
        self.language_label = QLabel("Language")
        self.language_combo = QComboBox()
        self.language_combo.addItems(list(LANGUAGES))
        self.language_combo.setMinimumWidth(180)
        language_row.addWidget(self.language_label)
        language_row.addStretch(1)
        language_row.addWidget(self.language_combo)
        layout.addLayout(language_row)

        self.startup_status_label = QLabel()
        self.startup_status_label.setObjectName("StartupStatus")
        self.startup_progress = QProgressBar()
        self.startup_progress.setObjectName("StartupProgress")
        self.startup_progress.setRange(0, 0)
        self.startup_progress.setTextVisible(False)
        self.startup_progress.setFixedHeight(6)
        self.startup_status_label.setVisible(runtime_loading)
        self.startup_progress.setVisible(runtime_loading)
        layout.addWidget(self.startup_status_label)
        layout.addWidget(self.startup_progress)

        self.simple_choice_button = QPushButton(
            "Simple\nCore plotting and export"
        )
        self.pro_choice_button = QPushButton(
            "Pro\nAll tools and statistics"
        )
        for button in (self.simple_choice_button, self.pro_choice_button):
            button.setObjectName("ModeChoiceButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(76)
            layout.addWidget(button)

        self.simple_choice_button.setDefault(True)
        self.simple_choice_button.clicked.connect(lambda: self.choose_mode("Simple"))
        self.pro_choice_button.clicked.connect(lambda: self.choose_mode("Pro"))
        self.language_combo.currentTextChanged.connect(self.retranslate)
        layout.addStretch(1)

        dark = QApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
        self.setStyleSheet(self._dialog_stylesheet(dark))
        self.retranslate()

    def choose_mode(self, mode: str) -> None:
        self.selected_mode = "Pro" if str(mode).strip().casefold() == "pro" else "Simple"
        self.selected_language = self.language_combo.currentText()
        if self._runtime_state == "ready":
            self.accept()
            return
        if self._runtime_state == "failed":
            return
        self._pending_mode = self.selected_mode
        self.simple_choice_button.setEnabled(False)
        self.pro_choice_button.setEnabled(False)
        self.language_combo.setEnabled(False)
        self._update_startup_status()

    @Slot()
    def runtime_loading_finished(self) -> None:
        self._runtime_state = "ready"
        self.startup_progress.setRange(0, 100)
        self.startup_progress.setValue(100)
        self._update_startup_status()
        if self._pending_mode is not None:
            QTimer.singleShot(0, self.accept)

    @Slot(object)
    def runtime_loading_failed(self, error: object) -> None:
        self._runtime_state = "failed"
        self.startup_progress.setVisible(False)
        self.simple_choice_button.setEnabled(False)
        self.pro_choice_button.setEnabled(False)
        self._update_startup_status()

        message = QMessageBox(self)
        message.setIcon(QMessageBox.Icon.Critical)
        message.setWindowTitle("FigureCheck")
        message.setText(
            translate("FigureCheck could not finish loading.", self.language_combo.currentText())
        )
        message.setInformativeText(
            "Please restart FigureCheck. If the problem continues, repair or reinstall the app."
        )
        message.setDetailedText(str(error))
        message.exec()
        self.reject()

    def _update_startup_status(self) -> None:
        language = self.language_combo.currentText()
        status_text = {
            "loading": "Preparing plotting and analysis tools...",
            "pending": "Finishing startup...",
            "ready": "Ready to open.",
            "failed": "FigureCheck could not finish loading.",
        }.get("pending" if self._pending_mode is not None and self._runtime_state == "loading" else self._runtime_state)
        self.startup_status_label.setText(translate(status_text or "", language))

    def retranslate(self, *_args: object) -> None:
        language = self.language_combo.currentText()
        self.setWindowTitle(translate("Choose a FigureCheck workspace", language))
        self.title_label.setText(translate("Choose your workspace", language))
        self.subtitle_label.setText(
            translate(
                "Start with the essentials or open the complete FigureCheck toolset. "
                "You can change this later in Settings.",
                language,
            )
        )
        self.language_label.setText(translate("Language", language))
        self.simple_choice_button.setText(
            f"{translate('Simple', language)}\n"
            f"{translate('Core plotting and export', language)}"
        )
        self.pro_choice_button.setText(
            f"{translate('Pro', language)}\n"
            f"{translate('All tools and statistics', language)}"
        )
        self._update_startup_status()

    @staticmethod
    def _dialog_stylesheet(dark: bool) -> str:
        return WorkspaceModeDialog._base_dialog_stylesheet(dark) + glass_stylesheet(dark)

    @staticmethod
    def _base_dialog_stylesheet(dark: bool) -> str:
        if dark:
            return """
            QDialog { background: #141c25; color: #e7edf4; }
            QLabel#ModeDialogTitle { color: #f3f7fb; font-size: 18pt; font-weight: 700; }
            QLabel#ModeDialogSubtitle { color: #aeb9c6; font-size: 10pt; }
            QLabel#StartupStatus { color: #aeb9c6; font-size: 9pt; }
            QProgressBar#StartupProgress {
                border: 0; border-radius: 3px; background: #263242;
            }
            QProgressBar#StartupProgress::chunk {
                border-radius: 3px; background: #52a8ee;
            }
            QPushButton#ModeChoiceButton {
                background: #202832; color: #e7edf4; border: 1px solid #3a4758;
                border-radius: 6px; padding: 14px 16px; text-align: left;
                font-size: 11pt; font-weight: 600;
            }
            QPushButton#ModeChoiceButton:hover {
                background: #263748; border-color: #52a8ee;
            }
            QPushButton#ModeChoiceButton:focus { border: 2px solid #52a8ee; }
            QComboBox {
                background: #202832; color: #e7edf4; border: 1px solid #3a4758;
                border-radius: 4px; padding: 7px 10px;
            }
            """
        return """
        QDialog { background: #f8fafc; color: #182230; }
        QLabel#ModeDialogTitle { color: #102a43; font-size: 18pt; font-weight: 700; }
        QLabel#ModeDialogSubtitle { color: #526071; font-size: 10pt; }
        QLabel#StartupStatus { color: #526071; font-size: 9pt; }
        QProgressBar#StartupProgress {
            border: 0; border-radius: 3px; background: #dce5ef;
        }
        QProgressBar#StartupProgress::chunk {
            border-radius: 3px; background: #1683d8;
        }
        QPushButton#ModeChoiceButton {
            background: #ffffff; color: #1f2937; border: 1px solid #cbd5e1;
            border-radius: 6px; padding: 14px 16px; text-align: left;
            font-size: 11pt; font-weight: 600;
        }
        QPushButton#ModeChoiceButton:hover {
            background: #eef7ff; border-color: #1683d8;
        }
        QPushButton#ModeChoiceButton:focus { border: 2px solid #1683d8; }
        QComboBox {
            background: #ffffff; color: #1f2937; border: 1px solid #cbd5e1;
            border-radius: 4px; padding: 7px 10px;
        }
        """


class MainWindow(QMainWindow):
    def __init__(
        self,
        initial_workspace_mode: str = "Simple",
        initial_language: str = "English",
    ) -> None:
        super().__init__()
        _load_runtime_dependencies()
        self.setWindowTitle(f"FigureCheck v{APP_VERSION} ({BUILD_TIMESTAMP})")
        self.resize(1180, 760)

        self.df: pd.DataFrame | None = None
        self.csv_path: str | None = None
        self.current_figure = None
        self.current_fit = None
        self.excluded_fit_rows: set[str] = set()
        self._active_fit_key = None
        self._other_fits = ()
        self.excluded_fit_color = "#d62728"
        self.fit_check_history: list[str] = []
        self._last_fit_history_key: tuple[str, int, str, str, int] | None = None
        self._update_timer = QTimer(self)
        self._update_timer.setSingleShot(True)
        self._update_timer.timeout.connect(self._update_figure_now)
        self._figure_request_id = 0
        self._figure_worker_thread: QThread | None = None
        self._figure_worker: FigureUpdateWorker | None = None
        self._figure_request_specs: dict[int, FigureSpec] = {}
        self._export_worker_thread: QThread | None = None
        self._export_worker: FigureExportWorker | None = None
        self._analysis_worker_thread: QThread | None = None
        self._analysis_worker: FigureAnalysisWorker | None = None
        self._analysis_request_specs: dict[int, FigureSpec] = {}
        self._classification_worker_thread: QThread | None = None
        self._classification_worker: ClassificationStudyWorker | None = None
        self._background_threads: list[QThread] = []
        self._close_when_idle = False
        self.latest_classification_study = None
        self._figure_update_running = False
        self._figure_update_pending = False
        self._busy_depth = 0
        self.workspace_mode = (
            "Pro" if str(initial_workspace_mode).strip().casefold() == "pro" else "Simple"
        )

        self._create_controls()
        if initial_language in LANGUAGES:
            self.language_combo.setCurrentText(initial_language)
        self._build_layout()
        self._connect_controls()
        self.apply_theme()
        self.set_workspace_mode(self.workspace_mode, update_status=False)
        self.apply_language(update_status=False)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.df is not None:
            self.update_figure()
        if self.reference_pixmap is not None:
            self._refresh_reference_preview()

    def _create_controls(self) -> None:
        self.simple_mode_button = QPushButton("Simple")
        self.pro_mode_button = QPushButton("Pro")
        self.mode_button_group = QButtonGroup(self)
        self.mode_button_group.setExclusive(True)
        for button in (self.simple_mode_button, self.pro_mode_button):
            button.setObjectName("ModeButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.mode_button_group.addButton(button)
        self.simple_mode_button.setChecked(self.workspace_mode == "Simple")
        self.pro_mode_button.setChecked(self.workspace_mode == "Pro")
        self.simple_mode_button.setToolTip("Show the essential plotting workflow.")
        self.pro_mode_button.setToolTip("Show every analysis and customization tool.")

        self.mode_switch = QFrame()
        self.mode_switch.setObjectName("ModeSwitch")
        mode_layout = QHBoxLayout(self.mode_switch)
        mode_layout.setContentsMargins(2, 2, 2, 2)
        mode_layout.setSpacing(1)
        mode_layout.addWidget(self.simple_mode_button)
        mode_layout.addWidget(self.pro_mode_button)

        self.open_button = QPushButton("Open data file")
        self.open_button.setObjectName("PrimaryButton")

        self.new_table_button = QPushButton("Start with blank table")

        self.auto_detect_button = QPushButton("Auto-detect graph setup")
        self.auto_detect_button.setEnabled(False)

        self.reference_button = QPushButton("Open reference graph PNG")

        self.export_figure_button = QPushButton("Export figure")
        self.export_figure_button.setObjectName("PrimaryButton")
        self.export_figure_button.setEnabled(False)

        self.export_code_button = QPushButton("Export Python code")
        self.export_code_button.setEnabled(False)

        self.export_stats_button = QPushButton("Export stat data")
        self.export_stats_button.setEnabled(False)

        self.save_project_button = QPushButton("Save settings and data")
        self.save_project_button.setEnabled(False)
        self.import_project_button = QPushButton("Import settings and data")

        self.copy_fit_button = QPushButton("Copy fitted function")
        self.copy_fit_button.setEnabled(False)

        self.remove_outliers_button = QPushButton("Remove checked outliers")
        self.remove_outliers_button.setObjectName("DangerButton")
        self.remove_outliers_button.setEnabled(False)

        self.exclude_fit_button = QPushButton("Exclude checked from fit")
        self.exclude_fit_button.setEnabled(False)
        self.restore_fit_button = QPushButton("Include selected in fit")
        self.restore_all_fit_button = QPushButton("Include all in fit")
        self.excluded_fit_list = QListWidget()
        self.excluded_fit_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.excluded_fit_list.setMaximumHeight(150)

        self.data_range_control = DataRangeControl()
        self.data_range_control.set_reset_icon(self.style().standardIcon(QStyle.StandardPixmap.SP_BrowserReload))

        self.point_info_label = QLabel("Click any point in the figure to inspect its source data.")
        self.point_info_label.setWordWrap(True)
        self.point_info_label.setTextFormat(Qt.TextFormat.RichText)
        self.open_point_row_button = QPushButton("Open row in data table")
        self.open_point_row_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_FileDialogDetailedView))
        self.remove_point_button = QPushButton("Remove data row")
        self.remove_point_button.setObjectName("DangerButton")
        self.remove_point_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
        self.clear_point_button = QToolButton()
        self.clear_point_button.setObjectName("IconButton")
        self.clear_point_button.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogCloseButton))
        self.clear_point_button.setToolTip("Clear point selection")
        for button in (self.open_point_row_button, self.remove_point_button, self.clear_point_button):
            button.setEnabled(False)

        self.add_table_row_button = QPushButton("Add row")
        self.add_table_column_button = QPushButton("Add column")
        self.delete_table_rows_button = QPushButton("Delete selected rows")
        self.delete_table_columns_button = QPushButton("Delete selected columns")
        self.rename_table_column_button = QPushButton("Rename selected column")
        self.update_from_table_button = QPushButton("Update figure from table")
        self.update_from_table_button.setObjectName("PrimaryButton")
        self.update_from_table_button.setEnabled(False)
        self.add_table_selection_button = QPushButton("Highlight selection on graph")
        self.add_table_selection_button.setObjectName("PrimaryButton")
        self.add_table_selection_button.setEnabled(False)
        self.clear_table_selection_button = QPushButton("Clear graph highlight")
        self.clear_table_selection_button.setEnabled(False)
        self.open_table_button = QPushButton("Open data table")
        for button in [
            self.add_table_row_button,
            self.add_table_column_button,
            self.delete_table_rows_button,
            self.delete_table_columns_button,
            self.rename_table_column_button,
            self.open_table_button,
        ]:
            button.setEnabled(False)

        self.x_combo = ButtonComboBox()
        self.y_combo = ButtonComboBox()
        self.yerr_combo = ButtonComboBox()
        self.series_error_combos: dict[str, ButtonComboBox] = {}
        self.group_combo = ButtonComboBox()
        self.group_label_edit = QLineEdit()
        self.group_label_edit.setPlaceholderText("Example: Animals")
        self.group_values_list = QListWidget()
        self.group_values_list.setMaximumHeight(105)
        self.group_values_list.setAlternatingRowColors(True)
        self.group_merge_rules_list = QListWidget()
        self.group_merge_rules_list.setMaximumHeight(95)
        self.group_merge_rules_list.setAlternatingRowColors(True)
        self.add_group_rule_button = QPushButton("Save merge group")
        self.remove_group_rule_button = QPushButton("Remove selected merge group")
        self.x_calc_op_combo = ButtonComboBox()
        self.x_calc_col_combo = ButtonComboBox()
        self.y_calc_op_combo = ButtonComboBox()
        self.y_calc_col_combo = ButtonComboBox()
        self.x_transform_combo = ButtonComboBox()
        self.y_transform_combo = ButtonComboBox()
        self.x_calc_op_combo.addItems(list(AXIS_OPERATIONS or ("None", "+", "-", "*", "/")))
        self.y_calc_op_combo.addItems(list(AXIS_OPERATIONS or ("None", "+", "-", "*", "/")))
        self.x_transform_combo.addItems(list(AXIS_TRANSFORMS or ("None", "sin(x)", "cos(x)", "tan(x)", "ln(x)", "log10(x)", "e^x", "sqrt(x)", "x^2", "1/x", "abs(x)")))
        self.y_transform_combo.addItems(list(AXIS_TRANSFORMS or ("None", "sin(x)", "cos(x)", "tan(x)", "ln(x)", "log10(x)", "e^x", "sqrt(x)", "x^2", "1/x", "abs(x)")))
        self.x_calc_check = QCheckBox("Calculate x from another column")
        self.y_calc_check = QCheckBox("Calculate y from another column")

        self.x_series_list = QListWidget()
        self.x_series_list.setMaximumHeight(120)
        self.x_series_list.setAlternatingRowColors(True)

        self.y_series_list = QListWidget()
        self.y_series_list.setMaximumHeight(130)
        self.y_series_list.setAlternatingRowColors(True)

        self.visible_series_list = QListWidget()
        self.visible_series_list.setMaximumHeight(135)
        self.visible_series_list.setAlternatingRowColors(True)

        self.graph_combo = ButtonComboBox()
        self.graph_combo.addItems(list(GRAPH_TYPES))
        self.histogram_bins = ButtonSpinBox()
        self.histogram_bins.setRange(0, 100)
        self.histogram_bins.setSpecialValueText("Automatic")
        self.histogram_percent = QCheckBox("Show percent instead of count")

        self.fit_combo = ButtonComboBox()
        self.fit_combo.addItems(
            [
                "None",
                "Linear",
                "Polynomial",
                "Exponential",
                "Logarithmic",
                "Log-log linear",
                "Power",
                "Gaussian",
                "Sine",
                "Fourier",
                "Cubic spline",
                "Manual function",
            ]
        )
        self.fit_series_combo = ButtonComboBox()
        self.stats_series_combo = ButtonComboBox()
        self.stats_compare_series_combo = ButtonComboBox()
        self.stats_trend_baseline_combo = ButtonComboBox()
        self.stats_trend_baseline_combo.addItems(["Linear trend", "Selected fit model"])
        self.study_series_a_combo = ButtonComboBox()
        self.study_series_b_combo = ButtonComboBox()
        self.advanced_classification_check = QCheckBox("Enable advanced classification modeling")

        self.classification_col_combo = ButtonComboBox()
        self.classification_group_a_combo = ButtonComboBox()
        self.classification_group_b_combo = ButtonComboBox()
        self.classification_period_combo = ButtonComboBox()
        self.classification_diagnostics_list = QListWidget()
        self.classification_controls_list = QListWidget()
        self.classification_family_a_list = QListWidget()
        self.classification_family_b_list = QListWidget()
        self.classification_family_c_list = QListWidget()
        for list_widget, height in [
            (self.classification_diagnostics_list, 150),
            (self.classification_controls_list, 105),
            (self.classification_family_a_list, 105),
            (self.classification_family_b_list, 105),
            (self.classification_family_c_list, 105),
        ]:
            list_widget.setMaximumHeight(height)
            list_widget.setAlternatingRowColors(True)
        self.classification_select_all_button = QPushButton("Select all diagnostics")
        self.classification_auto_families_button = QPushButton("Suggest feature families")
        self.run_classification_study_button = QPushButton("Run all comparison tests")
        self.run_classification_study_button.setObjectName("PrimaryButton")
        self.run_classification_study_button.setEnabled(False)
        self.swap_study_series_button = QPushButton("Swap A and B")
        self.swap_study_series_button.setToolTip("Exchange the two selected series without changing the graph.")
        self.classification_result_box = QTextEdit()
        self.classification_result_box.setReadOnly(True)
        self.classification_result_box.setMinimumHeight(360)
        self.classification_result_box.setPlaceholderText("Series comparison results will appear here.")
        self.classification_result_hint = QLabel("Results open in the Comparison results view on the right.")
        self.classification_result_hint.setWordWrap(True)

        self.theme_combo = ButtonComboBox()
        self.theme_combo.addItems(["System", "Light", "Dark"])
        self.language_combo = ButtonComboBox()
        self.language_combo.addItems(list(LANGUAGES))
        self.export_format_combo = ButtonComboBox()
        self.export_format_combo.addItems(["PNG", "JPEG", "SVG", "PDF"])

        self.export_dpi_spin = ButtonSpinBox()
        self.export_dpi_spin.setRange(72, 600)
        self.export_dpi_spin.setValue(100)
        self.export_dpi_spin.setSingleStep(25)
        self.export_dpi_spin.setSuffix(" px/25.4 mm")

        self.jpeg_quality_label = QLabel("JPEG quality")
        self.jpeg_quality_spin = ButtonSpinBox()
        self.jpeg_quality_spin.setRange(1, 100)
        self.jpeg_quality_spin.setValue(95)
        self.jpeg_quality_spin.setSuffix("%")

        self.ui_size_spin = ButtonSpinBox()
        self.ui_size_spin.setRange(50, 200)
        self.ui_size_spin.setValue(100)
        self.ui_size_spin.setSingleStep(5)
        self.ui_size_spin.setSuffix("%")

        self.outlier_method_combo = ButtonComboBox()
        self.outlier_method_combo.addItems(
            [
                "Residual 1.5 IQR",
                "Residual 3 z-score",
                "Mahalanobis 97.5%",
                "Cook's distance",
            ]
        )

        self.data_color = "#1f77b4"
        self.series_colors: dict[str, str] = {}
        self.fit_color_overrides: dict[str, str] = {}
        self.outlier_color = "#d62728"
        self.data_color_series_combo = ButtonComboBox()
        self.fit_color_series_combo = ButtonComboBox()
        self.data_color_button = QPushButton()
        self.fit_color_button = QPushButton()
        self.outlier_color_button = QPushButton()
        self._update_color_button(self.data_color_button, "Data color", self.data_color)
        self._update_color_button(self.fit_color_button, "Fit color", self.data_color)
        self._update_color_button(self.outlier_color_button, "Outlier color", self.outlier_color)

        self.settings_back_button = QToolButton()
        self.settings_back_button.setArrowType(Qt.ArrowType.LeftArrow)
        self.settings_back_button.setToolTip("Back")
        self.settings_back_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_back_button.setFixedSize(34, 34)

        self.settings_button = QToolButton()
        self.settings_button.setText("⚙")
        self.settings_button.setToolTip("Open settings")
        self.settings_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_button.setFixedSize(34, 34)
        self.settings_button.setStyleSheet(
            """
            QToolButton {
                background: #ffffff;
                border: 1px solid #cfd6df;
                border-radius: 4px;
                color: #526071;
                font-size: 14pt;
                padding-bottom: 2px;
            }
            QToolButton:hover {
                background: #f3f7fb;
                border-color: #9fb9d6;
            }
            QToolButton:pressed {
                background: #e1ebf5;
            }
            """
        )

        for combo in [
            self.x_combo,
            self.y_combo,
            self.yerr_combo,
            self.group_combo,
            self.x_calc_op_combo,
            self.x_calc_col_combo,
            self.y_calc_op_combo,
            self.y_calc_col_combo,
            self.x_transform_combo,
            self.y_transform_combo,
            self.graph_combo,
            self.fit_combo,
            self.fit_series_combo,
            self.stats_series_combo,
            self.stats_compare_series_combo,
            self.stats_trend_baseline_combo,
            self.study_series_a_combo,
            self.study_series_b_combo,
            self.classification_col_combo,
            self.classification_group_a_combo,
            self.classification_group_b_combo,
            self.classification_period_combo,
            self.data_color_series_combo,
            self.fit_color_series_combo,
            self.theme_combo,
            self.language_combo,
            self.export_format_combo,
            self.outlier_method_combo,
        ]:
            self._configure_combo_box(combo)

        self.degree_spin = ButtonSpinBox()
        self.degree_spin.setRange(1, 999)
        self.degree_spin.setValue(2)
        self.degree_spin.setToolTip("Polynomial degree or Fourier term count. Above 6 is not recommended and high values are limited by available data points.")

        self.fit_label_edit = QLineEdit()
        self.fit_label_edit.setPlaceholderText("Leave blank for automatic equation label")

        self.spline_boundaries_edit = QLineEdit()
        self.spline_boundaries_edit.setPlaceholderText("Example: 0, 5, 10, 20")
        self.spline_boundaries_edit.setToolTip(
            "Enter ordered X boundaries to balance short and long fitting regions; "
            "the first and last values set the fitted span."
        )
        self.manual_function_edit = QLineEdit()
        self.manual_function_edit.setPlaceholderText("Example: sin(x) + 0.5*x")
        self.manual_function_edit.setToolTip(
            "Use x with basic arithmetic, powers, sin, cos, tan, exp, ln/log, log10, sqrt, or abs."
        )
        self.force_fit_point_check = QCheckBox("Require fit to pass through a point")
        self.force_fit_point_check.setToolTip(
            "Constrain the fitted curve to pass exactly through the specified X and Y coordinates."
        )
        self.fit_point_x_spin = ButtonDoubleSpinBox()
        self.fit_point_x_spin.setRange(-1e100, 1e100)
        self.fit_point_x_spin.setDecimals(8)
        self.fit_point_x_spin.setValue(0.0)
        self.fit_point_y_spin = ButtonDoubleSpinBox()
        self.fit_point_y_spin.setRange(-1e100, 1e100)
        self.fit_point_y_spin.setDecimals(8)
        self.fit_point_y_spin.setValue(0.0)
        self.force_fit_slope_check = QCheckBox("Also require a slope at this point")
        self.force_fit_slope_check.setToolTip(
            "Set the exact gradient dy/dx at the required point for linear, polynomial, Fourier, or cubic spline fits."
        )
        self.fit_slope_spin = ButtonDoubleSpinBox()
        self.fit_slope_spin.setRange(-1e100, 1e100)
        self.fit_slope_spin.setDecimals(8)
        self.fit_slope_spin.setValue(0.0)
        self.show_fit_point_check = QCheckBox("Show required point on graph")
        self.show_fit_point_check.setChecked(True)

        self.residuals_check = QCheckBox("Show residuals")
        self.log_x_check = QCheckBox("Log x")
        self.log_y_check = QCheckBox("Log y")
        self.invert_y_check = QCheckBox("Invert y-axis")
        self.facet_by_group_check = QCheckBox("Separate groups into panels")
        self.facet_by_group_check.setToolTip(
            "Creates one independently fitted chart panel for each visible group."
        )
        self.facet_by_group_check.setEnabled(False)
        self.show_sd_band_check = QCheckBox("Show fit/trend +/- 1 residual SD")
        self.show_sem_band_check = QCheckBox("Show visual 95% residual band")
        self.show_gradient_bounds_check = QCheckBox(
            "Show maximum and minimum gradient lines on graph"
        )
        self.show_gradient_bounds_check.setToolTip(
            "Checks every included Y error bar; X uncertainty is not included."
        )
        self.show_gradient_bounds_check.setEnabled(False)
        self.gradient_mode_combo = ButtonComboBox()
        self.gradient_mode_combo.addItems(["Automatic", "Manual"])
        self.gradient_manual_fields = {}
        for key in ("gradient_min_slope", "gradient_min_intercept", "gradient_max_slope", "gradient_max_intercept"):
            spin = ButtonDoubleSpinBox()
            spin.setRange(-1e100, 1e100)
            spin.setDecimals(12)
            spin.setKeyboardTracking(False)
            self.gradient_manual_fields[key] = spin
        self.highlight_outliers_check = QCheckBox("Highlight suggested x-y outliers relative to baseline")
        self.paired_data_check = QCheckBox("Data are intentionally matched")

        self.title_edit = QLineEdit()
        self.x_label_edit = QLineEdit()
        self.y_label_edit = QLineEdit()
        self.data_label_edit = QLineEdit("Data")
        self.data_label_edit.setPlaceholderText("Data")
        self.show_data_legend_check = QCheckBox("Show data in legend")
        self.show_data_legend_check.setChecked(True)
        self.show_data_legend_check.setToolTip("Hide the data legend entry while keeping its points on the graph.")
        self.show_legend_check = QCheckBox("Show legend")
        self.show_legend_check.setChecked(True)

        self.scale_spin = ButtonDoubleSpinBox()
        self.scale_spin.setRange(0.5, 3.0)
        self.scale_spin.setValue(1.0)
        self.scale_spin.setSingleStep(0.1)
        self.scale_spin.setDecimals(1)
        self.scale_spin.setSuffix("x")

        self.font_size_spin = ButtonSpinBox()
        self.font_size_spin.setRange(8, 48)
        self.font_size_spin.setValue(16)
        self.font_size_spin.setSuffix(" px")

        self.width_spin = ButtonSpinBox()
        self.width_spin.setRange(400, 8000)
        self.width_spin.setValue(1600)
        self.width_spin.setSingleStep(100)
        self.width_spin.setSuffix(" px")

        self.height_spin = ButtonSpinBox()
        self.height_spin.setRange(300, 8000)
        self.height_spin.setValue(1000)
        self.height_spin.setSingleStep(100)
        self.height_spin.setSuffix(" px")

        self.review_box = QTextEdit()
        self.review_box.setReadOnly(True)
        self.review_box.setPlaceholderText("Reviewer findings will appear here.")

        self.stats_box = QTextBrowser()
        self.stats_box.setReadOnly(True)
        self.stats_box.setOpenExternalLinks(True)
        self.stats_box.setPlaceholderText("Statistics and suggested outliers will appear here.")

        self.outlier_list = QListWidget()
        self.outlier_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.outlier_list.setMaximumHeight(150)
        self.outlier_list.setAlternatingRowColors(True)

        self.data_table = SpreadsheetTableWidget()
        self.data_table.setObjectName("SpreadsheetTable")
        self.data_table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.data_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.data_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.data_table.setAlternatingRowColors(False)
        self.data_table.setShowGrid(True)
        self.data_table.setWordWrap(False)
        self.data_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.data_table.horizontalHeader().setMinimumSectionSize(72)
        self.data_table.horizontalHeader().setDefaultSectionSize(128)
        self.data_table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)
        self.data_table.verticalHeader().setDefaultSectionSize(27)
        self.data_table.verticalHeader().setMinimumWidth(52)
        self.data_table.horizontalHeader().setSectionsClickable(True)
        self.data_table.verticalHeader().setSectionsClickable(True)

        self.table_cell_reference = QLabel("A1")
        self.table_cell_reference.setObjectName("CellReference")
        self.table_cell_reference.setFixedWidth(58)
        self.table_cell_reference.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table_formula_edit = QLineEdit()
        self.table_formula_edit.setObjectName("FormulaBar")
        self.table_formula_edit.setPlaceholderText("Enter a value or formula, such as =AVERAGE(A1:A5)")
        self.table_formula_edit.setEnabled(False)
        self.table_edit_status = QLabel("Saved")
        self.table_edit_status.setObjectName("TableEditStatus")

        self.reference_label = QLabel("Open a PNG reference graph to compare while rebuilding.")
        self.reference_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.reference_label.setWordWrap(True)

        self.fit_history_box = QTextEdit()
        self.fit_history_box.setReadOnly(True)
        self.fit_history_box.setMaximumHeight(130)
        self.fit_history_box.setPlaceholderText("Fit check history will appear here.")

        self.overfitting_help_label = QLabel(
            "The machine-learning fit check estimates whether a polynomial or Fourier fit is underfitting or overfitting the selected data."
        )
        self.overfitting_help_label.setWordWrap(True)

        self.fit_complexity_note_label = QLabel("Check predictions near both ends of the curve before using a flexible fit.")
        self.fit_complexity_note_label.setObjectName("MutedLabel")
        self.fit_complexity_note_label.setWordWrap(True)
        self.fit_complexity_note_label.setVisible(False)

        self.overfitting_result_label = QLabel("Fit check: open data and choose a polynomial or Fourier fit.")
        self.overfitting_result_label.setWordWrap(True)

        self.fit_summary_label = QLabel()
        self.fit_summary_label.setTextFormat(Qt.TextFormat.RichText)
        self.fit_summary_label.setWordWrap(True)
        self._set_fit_summary(None)

        self.status_label = QLabel("Open a data file to start.")
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)

        self.busy_label = QLabel("Working...")
        self.busy_label.setObjectName("BusyLabel")
        self.busy_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.busy_label.setVisible(False)

        self.busy_bar = QProgressBar()
        self.busy_bar.setRange(0, 0)
        self.busy_bar.setTextVisible(False)
        self.busy_bar.setFixedHeight(6)
        self.busy_bar.setVisible(False)

        self.canvas_container = QWidget()
        self.canvas_layout = QVBoxLayout(self.canvas_container)
        self.canvas_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label = QLabel("No figure yet")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas_layout.addWidget(self.empty_label)

        self.current_spec: FigureSpec | None = None
        self.current_outlier_row_labels: list[object] = []
        self.current_outlier_plot_points: list[dict[str, object]] = []
        self.current_selected_point: dict[str, object] | None = None
        self._point_highlight_artist = None
        self._point_annotation = None
        self._current_canvas = None
        self._table_row_labels: list[object] = []
        self._table_source_row_labels: list[object] = []
        self._table_formulas: dict[tuple[str, str], str] = {}
        self._table_dirty = False
        self._syncing_table_formula = False
        self.table_highlight_row_labels: set[str] = set()
        self.reference_graph_path: str | None = None
        self.reference_pixmap: QPixmap | None = None
        self._is_dark_mode = False
        self._last_visible_tab_index = 0
        self._last_auto_x_label = ""
        self._last_auto_y_label = ""

    @staticmethod
    def _configure_combo_box(combo: QComboBox) -> None:
        combo.setMinimumHeight(34)
        combo.setMaxVisibleItems(10)
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(14)

        view = QListView()
        view.setSpacing(2)
        view.setUniformItemSizes(True)
        combo.setView(view)

    def apply_theme(self) -> None:
        mode = self.theme_combo.currentText() if hasattr(self, "theme_combo") else "System"
        dark = False

        if mode == "Dark":
            dark = True
        elif mode == "System":
            color_scheme = QApplication.styleHints().colorScheme()
            dark = color_scheme == Qt.ColorScheme.Dark

        self._is_dark_mode = dark
        palette = _make_palette(dark)
        QApplication.setPalette(palette)
        self.setPalette(palette)
        ui_scale = self.ui_size_spin.value() / 100 if hasattr(self, "ui_size_spin") else 1.0
        base_style = DARK_APP_STYLESHEET if dark else APP_STYLESHEET
        self.setStyleSheet(_scale_stylesheet(base_style + glass_stylesheet(dark), ui_scale))
        if hasattr(self, "controls_panel"):
            self.controls_panel.setMinimumWidth(max(420, int(430 * ui_scale)))
            self.controls_panel.setMaximumWidth(max(860, int(860 * ui_scale)))

        themed_widgets = [
            self.x_combo,
            self.y_combo,
            self.yerr_combo,
            self.group_combo,
            self.x_calc_op_combo,
            self.x_calc_col_combo,
            self.y_calc_op_combo,
            self.y_calc_col_combo,
            self.graph_combo,
            self.fit_combo,
            self.fit_series_combo,
            self.stats_series_combo,
            self.stats_compare_series_combo,
            self.stats_trend_baseline_combo,
            self.study_series_a_combo,
            self.study_series_b_combo,
            self.classification_col_combo,
            self.classification_group_a_combo,
            self.classification_group_b_combo,
            self.classification_period_combo,
            self.theme_combo,
            self.language_combo,
            self.export_format_combo,
            self.ui_size_spin,
            self.export_dpi_spin,
            self.jpeg_quality_spin,
            self.outlier_method_combo,
            self.degree_spin,
            self.scale_spin,
            self.font_size_spin,
            self.width_spin,
            self.height_spin,
        ]

        for widget in themed_widgets:
            if hasattr(widget, "set_dark_mode"):
                widget.set_dark_mode(dark)

        if hasattr(self, "settings_button"):
            button_size = max(30, int(34 * ui_scale))
            self.settings_button.setFixedSize(button_size, button_size)
            self.settings_button.setStyleSheet(
                self._settings_button_stylesheet(dark).replace("font-size: 14pt;", f"font-size: {14 * ui_scale:.1f}pt;")
            )
        if hasattr(self, "settings_back_button"):
            button_size = max(30, int(34 * ui_scale))
            self.settings_back_button.setFixedSize(button_size, button_size)
            self.settings_back_button.setStyleSheet(
                self._settings_button_stylesheet(dark).replace("font-size: 14pt;", f"font-size: {14 * ui_scale:.1f}pt;")
            )
        if hasattr(self, "fit_summary_label"):
            self._apply_fit_summary_style(self.fit_summary_label.property("qualityState") or "neutral")
        if hasattr(self, "overfitting_result_label"):
            self._apply_overfitting_style(self.overfitting_result_label.property("riskState") or "neutral")
        if hasattr(self, "reference_pixmap") and self.reference_pixmap is not None:
            self._refresh_reference_preview()
        if getattr(self, "latest_classification_study", None) is not None:
            if hasattr(self.latest_classification_study, "series_a"):
                self._render_series_distribution_study(self.latest_classification_study)
            else:
                self._render_classification_study(self.latest_classification_study)

    @staticmethod
    def _settings_button_stylesheet(dark: bool) -> str:
        return glass_toolbar_stylesheet(dark)

    def _apply_fit_summary_style(self, state: str) -> None:
        light = {
            "good": ("#e8f6ee", "#2e7d4f", "#174b31"),
            "warning": ("#fff6df", "#b37a13", "#5f4309"),
            "bad": ("#fdecec", "#c75353", "#6e2424"),
            "neutral": ("#eef3f7", "#cfd8e3", "#3f4d5c"),
        }
        dark = {
            "good": ("#13271e", "#3f9d69", "#bdf0d1"),
            "warning": ("#2a2110", "#d2a13d", "#ffe0a3"),
            "bad": ("#2b1618", "#d76b6b", "#ffc5c5"),
            "neutral": ("#202832", "#344153", "#d9e1ea"),
        }
        background, border, text = (dark if getattr(self, "_is_dark_mode", False) else light).get(
            state,
            (dark if getattr(self, "_is_dark_mode", False) else light)["neutral"],
        )
        self.fit_summary_label.setStyleSheet(
            f"""
            QLabel {{
                background: {background};
                color: {text};
                border: 1px solid {border};
                border-radius: 6px;
                padding: 9px 10px;
                line-height: 135%;
            }}
            """
        )

    def _set_fit_summary(self, fit: FitResult | None) -> None:
        if fit is None:
            if hasattr(self, "copy_fit_button"):
                self.copy_fit_button.setEnabled(False)
            self.fit_summary_label.setProperty("qualityState", "neutral")
            self._apply_fit_summary_style("neutral")
            model = self.fit_combo.currentText() if hasattr(self, "fit_combo") else "None"
            if hasattr(self, "force_fit_point_check") and self.force_fit_point_check.isChecked():
                detail = (
                    "The selected fit could not satisfy the required point. Check the point and model domain; "
                    "logarithmic and power fits need a positive X value, and spline points must be inside its span."
                )
            elif model == "Manual function":
                detail = "The manual function could not be drawn. Check its syntax and selected X range."
            elif model == "Cubic spline":
                detail = "The spline boundaries or available data points do not support this fit."
            else:
                detail = "No fitted line selected."
            self.fit_summary_label.setText(f"<b>Fit quality</b><br>{detail}")
            return

        if hasattr(self, "copy_fit_button"):
            self.copy_fit_button.setEnabled(True)

        r2_text = f"{fit.r_squared:.4f}" if fit.r_squared is not None else "not available"
        pearson_text = f"{fit.pearson_r:.4f}" if fit.pearson_r is not None else "not available"
        abs_r = abs(fit.pearson_r) if fit.pearson_r is not None else None
        r2 = fit.r_squared

        if r2 is not None and abs_r is not None and r2 >= 0.95 and abs_r >= 0.95:
            state = "good"
            guidance = "Strong fit to the selected data."
        elif r2 is not None and abs_r is not None and (r2 < 0.75 or abs_r < 0.75):
            state = "bad"
            guidance = "Weak fit; check for underfitting or the wrong model."
        else:
            state = "warning"
            guidance = "Mixed fit quality; inspect residuals and the plot shape."

        self.fit_summary_label.setProperty("qualityState", state)
        self._apply_fit_summary_style(state)
        self.fit_summary_label.setText(
            "<b>Fit quality</b><br>"
            f"R² = {r2_text} &nbsp; | &nbsp; Pearson r = {pearson_text}<br>"
            f"{guidance}"
        )

    def _fit_function_text(self, fit: FitResult) -> str:
        return fit.copy_text or fit.equation

    def copy_fitted_function(self) -> None:
        if self.current_fit is None:
            QMessageBox.information(self, "No fitted function", "Choose a fit model first.")
            return

        text = self._fit_function_text(self.current_fit)
        QApplication.clipboard().setText(text)
        self.status_label.setText("Copied fitted function.")

    def _apply_overfitting_style(self, state: str) -> None:
        light = {
            "low": ("#e8f6ee", "#2e7d4f", "#174b31"),
            "underfit": ("#fff6df", "#b37a13", "#5f4309"),
            "moderate": ("#fff6df", "#b37a13", "#5f4309"),
            "high": ("#fdecec", "#c75353", "#6e2424"),
            "inconclusive": ("#eef3f7", "#9aa8b8", "#3f4d5c"),
            "neutral": ("transparent", "transparent", "#4b5968"),
        }
        dark = {
            "low": ("#13271e", "#3f9d69", "#bdf0d1"),
            "underfit": ("#2a2110", "#d2a13d", "#ffe0a3"),
            "moderate": ("#2a2110", "#d2a13d", "#ffe0a3"),
            "high": ("#2b1618", "#d76b6b", "#ffc5c5"),
            "inconclusive": ("#202832", "#58677c", "#d9e1ea"),
            "neutral": ("transparent", "transparent", "#aeb9c6"),
        }
        background, border, text = (dark if getattr(self, "_is_dark_mode", False) else light).get(
            state,
            (dark if getattr(self, "_is_dark_mode", False) else light)["neutral"],
        )
        self.overfitting_result_label.setStyleSheet(
            f"""
            QLabel {{
                background: {background};
                color: {text};
                border: 1px solid {border};
                border-radius: 5px;
                padding: 7px 8px;
            }}
            """
        )

    def _set_overfitting_text(self, text: str, state: str = "neutral") -> None:
        self.overfitting_result_label.setProperty("riskState", state)
        self._apply_overfitting_style(state)
        self.overfitting_result_label.setText(text)

    def begin_busy(self, message: str) -> None:
        self._busy_depth = getattr(self, "_busy_depth", 0) + 1
        if hasattr(self, "status_label"):
            self.status_label.setText(message)
        if hasattr(self, "busy_label"):
            self.busy_label.setText(message)
            self.busy_label.setVisible(True)
        if hasattr(self, "busy_bar"):
            self.busy_bar.setVisible(True)
        if self._busy_depth == 1:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()

    def end_busy(self) -> None:
        self._busy_depth = max(0, getattr(self, "_busy_depth", 0) - 1)
        if self._busy_depth > 0:
            return
        if hasattr(self, "busy_label"):
            self.busy_label.setVisible(False)
        if hasattr(self, "busy_bar"):
            self.busy_bar.setVisible(False)
        while QApplication.overrideCursor() is not None:
            QApplication.restoreOverrideCursor()
        QApplication.processEvents()

    def _track_background_thread(self, thread: QThread) -> None:
        self._background_threads.append(thread)
        thread.finished.connect(lambda tracked=thread: self._background_thread_finished(tracked))

    def _background_thread_finished(self, thread: QThread) -> None:
        if thread in self._background_threads:
            self._background_threads.remove(thread)
        if self._close_when_idle and not self._background_threads:
            QTimer.singleShot(0, self.close)

    def closeEvent(self, event: object) -> None:
        self._update_timer.stop()
        active_threads = [thread for thread in self._background_threads if thread.isRunning()]
        if active_threads:
            self._close_when_idle = True
            self.status_label.setText("Finishing background work before closing...")
            self.busy_label.setText("Finishing background work before closing...")
            self.busy_label.setVisible(True)
            self.busy_bar.setVisible(True)
            event.ignore()
            return
        self._close_when_idle = False
        for dock_name in ("data_table_dock", "reference_dock", "study_results_dock"):
            dock = getattr(self, dock_name, None)
            if dock is not None:
                dock.hide()
        event.accept()

    @staticmethod
    def _downloads_dir() -> Path:
        downloads = Path.home() / "Downloads"
        return downloads if downloads.exists() else Path.home()

    def _dialog_start_path(self, filename: str | None = None) -> str:
        base = self._downloads_dir()
        return str(base / filename) if filename else str(base)

    @staticmethod
    def _update_color_button(button: QPushButton, label: str, color: str) -> None:
        button.setText(label)
        button.setStyleSheet(
            f"""
            QPushButton {{
                background: {color};
                color: #ffffff;
                border: 1px solid #1f2937;
                border-radius: 4px;
                padding: 8px 10px;
                font-weight: 600;
            }}
            """
        )

    @staticmethod
    def _color_icon(color: str) -> QIcon:
        pixmap = QPixmap(18, 18)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QColor("#1f2937"))
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(QRect(2, 2, 14, 14), 3, 3)
        painter.end()
        return QIcon(pixmap)

    def _series_default_color(self, series_col: str) -> str:
        series_cols = list(self._visible_plot_series_keys())
        try:
            series_index = series_cols.index(series_col)
        except ValueError:
            series_index = 0
        if series_index == 0:
            return self.data_color
        return APP_DEFAULT_SERIES_COLORS[series_index % len(APP_DEFAULT_SERIES_COLORS)]

    def _series_data_color(self, series_col: str) -> str:
        return self.series_colors.get(series_col, self._series_default_color(series_col))

    def _series_fit_color(self, series_col: str) -> str:
        return self.fit_color_overrides.get(series_col, self._series_data_color(series_col))

    def _current_color_series(self, target: str) -> str:
        combo = self.data_color_series_combo if target == "data" else self.fit_color_series_combo
        data = combo.currentData()
        return str(data) if data else self.y_combo.currentText()

    def update_color_controls(self) -> None:
        if not hasattr(self, "data_color_series_combo"):
            return
        current_data_series = self._current_color_series("data")
        current_fit_series = self._current_color_series("fit")
        data_series_cols = self._visible_plot_series_keys()
        fit_series_cols = data_series_cols
        for combo, current in [
            (self.data_color_series_combo, current_data_series),
            (self.fit_color_series_combo, current_fit_series),
        ]:
            combo.blockSignals(True)
            combo.clear()
            series_cols = data_series_cols if combo is self.data_color_series_combo else fit_series_cols
            for series_col in series_cols:
                color = self._series_data_color(series_col)
                if combo is self.fit_color_series_combo:
                    color = self._series_fit_color(series_col)
                combo.addItem(self._color_icon(color), self._analysis_series_label(series_col), series_col)
            index = combo.findData(current)
            combo.setCurrentIndex(index if index >= 0 else 0)
            combo.blockSignals(False)

        data_series = self._current_color_series("data")
        fit_series = self._current_color_series("fit")
        self._update_color_button(self.data_color_button, f"Change data color: {data_series}", self._series_data_color(data_series))
        fit_label = f"Change fit color: {fit_series}"
        if fit_series not in self.fit_color_overrides:
            fit_label += " (same as data)"
        self._update_color_button(self.fit_color_button, fit_label, self._series_fit_color(fit_series))
        self.populate_visible_series_list()

    def choose_plot_color(self, target: str) -> None:
        if target == "data":
            series_col = self._current_color_series("data")
            current = QColor(self._series_data_color(series_col))
        elif target == "fit":
            series_col = self._current_color_series("fit")
            current = QColor(self._series_fit_color(series_col))
        else:
            current = QColor(self.outlier_color)

        color = QColorDialog.getColor(current, self, f"Choose {target} color")
        if not color.isValid():
            return
        hex_color = color.name()
        if target == "data":
            series_col = self._current_color_series("data")
            self.series_colors[series_col] = hex_color
            if series_col == self.y_combo.currentText():
                self.data_color = hex_color
        elif target == "fit":
            series_col = self._current_color_series("fit")
            self.fit_color_overrides[series_col] = hex_color
        else:
            self.outlier_color = hex_color
            self._update_color_button(self.outlier_color_button, "Outlier color", hex_color)
        self.update_color_controls()
        self.update_figure()

    def _build_layout(self) -> None:
        controls = QWidget()
        controls.setObjectName("ControlsSurface")
        controls_layout = QVBoxLayout(controls)
        controls_layout.setContentsMargins(16, 14, 16, 12)
        controls_layout.setSpacing(10)
        controls_layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)

        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(0, 0, 0, 2)
        brand_row.setSpacing(8)
        brand_label = QLabel("FigureCheck")
        brand_label.setObjectName("BrandTitle")
        version_label = QLabel(f"v{APP_VERSION}")
        version_label.setObjectName("VersionBadge")
        brand_row.addWidget(brand_label)
        brand_row.addWidget(version_label)
        brand_row.addStretch(1)
        brand_row.addWidget(self.settings_button)
        controls_layout.addLayout(brand_row)

        self.tabs = ActivePageTabWidget()
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setElideMode(Qt.TextElideMode.ElideRight)
        self.data_tab = self._build_data_tab()
        self.graph_tab = self._build_graph_tab()
        self.fit_tab = self._build_fit_tab()
        self.stats_tab = self._build_stats_tab()
        self.review_tab = self._build_review_tab()
        self.export_tab = self._build_export_tab()
        self.settings_tab = self._build_settings_tab()
        self.data_tab_index = self.tabs.addTab(self.data_tab, "Data")
        self.graph_tab_index = self.tabs.addTab(self.graph_tab, "Graph")
        self.fit_tab_index = self.tabs.addTab(self.fit_tab, "Fit")
        self.stats_tab_index = self.tabs.addTab(self.stats_tab, "Stats")
        self.review_tab_index = self.tabs.addTab(self.review_tab, "Review")
        self.export_tab_index = self.tabs.addTab(self.export_tab, "Export")
        self.settings_tab_index = self.tabs.addTab(self.settings_tab, "Settings")
        self.tabs.tabBar().setTabVisible(self.settings_tab_index, False)
        self._last_visible_tab_index = self.tabs.currentIndex()
        self.tabs.setMinimumWidth(0)
        self.tabs.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Expanding)
        for index in range(self.tabs.count()):
            page = self.tabs.widget(index)
            page.setMinimumWidth(0)
            page.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

        controls_layout.addWidget(self.tabs, stretch=1)
        controls_layout.addWidget(self.fit_summary_label)
        controls_layout.addWidget(self.busy_label)
        controls_layout.addWidget(self.busy_bar)
        controls_layout.addWidget(self.status_label)

        controls_scroll = ContentAwareScrollArea()
        controls_scroll.setWidgetResizable(False)
        controls_scroll.setFrameShape(QFrame.Shape.NoFrame)
        controls_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        controls_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        controls_scroll.setMinimumWidth(430)
        controls_scroll.setMaximumWidth(860)
        controls_scroll.setWidget(controls)
        self.tabs.activePageGeometryChanged.connect(controls_scroll.schedule_widget_size_sync)
        self.controls_panel = controls_scroll

        self.workspace_window = QMainWindow()
        self.workspace_window.setObjectName("WorkspaceWindow")
        self.workspace_window.setDockNestingEnabled(True)
        self.workspace_window.setDockOptions(
            QMainWindow.DockOption.AnimatedDocks | QMainWindow.DockOption.AllowNestedDocks
        )
        self.workspace_window.setCentralWidget(self.canvas_container)

        self.workspace_toolbar = QToolBar("Panels")
        self.workspace_toolbar.setObjectName("WorkspaceToolbar")
        self.workspace_toolbar.setMovable(False)
        self.workspace_toolbar.setFloatable(False)
        self.workspace_panels_label = QLabel("Panels")
        self.workspace_toolbar.addWidget(self.workspace_panels_label)
        self.workspace_window.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.workspace_toolbar)

        self.data_table_dock = self._build_workspace_dock(
            "Data table",
            self._build_data_table_page(),
            "DataTableDock",
        )
        self.reference_dock = self._build_workspace_dock(
            "Reference graph",
            self.reference_label,
            "ReferenceDock",
        )
        self.study_results_dock = self._build_workspace_dock(
            "Comparison results",
            self.classification_result_box,
            "ComparisonResultsDock",
        )
        self.workspace_window.addDockWidget(
            Qt.DockWidgetArea.BottomDockWidgetArea,
            self.data_table_dock,
        )
        self.workspace_window.addDockWidget(
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.reference_dock,
        )
        self.workspace_window.addDockWidget(
            Qt.DockWidgetArea.RightDockWidgetArea,
            self.study_results_dock,
        )
        self.workspace_window.splitDockWidget(
            self.reference_dock,
            self.study_results_dock,
            Qt.Orientation.Vertical,
        )

        self.data_table_panel_action = self.data_table_dock.toggleViewAction()
        self.reference_panel_action = self.reference_dock.toggleViewAction()
        self.study_results_panel_action = self.study_results_dock.toggleViewAction()
        self.data_table_panel_action.setText("Data table")
        self.reference_panel_action.setText("Reference")
        self.study_results_panel_action.setText("Results")
        self.workspace_toolbar.addAction(self.data_table_panel_action)
        self.workspace_toolbar.addAction(self.reference_panel_action)
        self.workspace_toolbar.addAction(self.study_results_panel_action)
        for dock in (self.data_table_dock, self.reference_dock, self.study_results_dock):
            dock.hide()

        main = QWidget()
        main_layout = QHBoxLayout(main)
        main_layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(controls_scroll)
        splitter.addWidget(self.workspace_window)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([470, 900])
        splitter.setHandleWidth(8)
        self.main_splitter = splitter
        main_layout.addWidget(splitter)
        self.setCentralWidget(main)

    @staticmethod
    def _build_workspace_dock(title: str, widget: QWidget, object_name: str) -> QDockWidget:
        dock = QDockWidget(title)
        dock.setObjectName(object_name)
        dock.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetClosable
            | QDockWidget.DockWidgetFeature.DockWidgetMovable
            | QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        dock.setWidget(widget)
        return dock

    def _show_workspace_panel(self, dock: QDockWidget) -> None:
        dock.show()
        dock.raise_()
        if dock.isFloating():
            dock.activateWindow()

    def _build_data_tab(self) -> QWidget:
        data_tab = QWidget()
        data_layout = QVBoxLayout(data_tab)
        data_layout.setContentsMargins(0, 10, 0, 0)
        data_layout.setSpacing(10)
        data_layout.addWidget(self.open_button)
        data_layout.addWidget(self.new_table_button)
        data_layout.addWidget(self.reference_button)
        data_layout.addWidget(self.auto_detect_button)

        x_group, x_form = self._build_control_section("X")
        x_form.addRow("Column", self.x_combo)
        x_form.addRow("Function", self.x_transform_combo)
        x_form.addRow("", self.x_calc_check)
        self.x_calc_row = self._build_axis_calc_row(self.x_calc_op_combo, self.x_calc_col_combo)
        self.x_calc_label = QLabel("Combine with")
        x_form.addRow(self.x_calc_label, self.x_calc_row)
        self.data_x_group = x_group
        self.data_x_form = x_form
        data_layout.addWidget(x_group)

        y_group, y_form = self._build_control_section("Y")
        y_form.addRow("Column", self.y_combo)
        y_form.addRow("Function", self.y_transform_combo)
        y_form.addRow("", self.y_calc_check)
        self.y_calc_row = self._build_axis_calc_row(self.y_calc_op_combo, self.y_calc_col_combo)
        self.y_calc_label = QLabel("Combine with")
        y_form.addRow(self.y_calc_label, self.y_calc_row)
        y_form.addRow("Error bars", self.yerr_combo)
        self.data_y_group = y_group
        self.data_y_form = y_form
        data_layout.addWidget(y_group)

        self.add_series_button = QPushButton("Add series")
        self.add_series_button.setCheckable(True)
        self.add_series_button.setEnabled(False)
        self.add_series_button.setToolTip("Plot another Y column against the same X axis.")
        self.add_series_button.toggled.connect(self.y_series_list.setVisible)
        self.y_series_list.hide()
        data_layout.addWidget(self.add_series_button)
        data_layout.addWidget(self.y_series_list)
        self.series_error_form = self._build_form_layout()
        data_layout.addLayout(self.series_error_form)

        series_group = QGroupBox("Group series")
        series_layout = QVBoxLayout(series_group)
        series_layout.setContentsMargins(10, 10, 10, 10)
        series_layout.setSpacing(8)
        series_form = self._build_form_layout()
        series_form.addRow("Group by column", self.group_combo)
        series_layout.addLayout(series_form)
        hint = QLabel("Split the same X and Y points by category. For example, grouping by Treatment gives Control and Treated their own colors and fits.")
        hint.setWordWrap(True)
        self.group_series_hint = hint
        series_layout.addWidget(hint)
        self.merge_series_controls = QWidget()
        series_layout.addWidget(self.merge_series_controls)
        merge_layout = QVBoxLayout(self.merge_series_controls)
        merge_layout.setContentsMargins(0, 0, 0, 0)
        merge_form = self._build_form_layout()
        merge_form.addRow("Merge label", self.group_label_edit)
        merge_layout.addLayout(merge_form)
        self.merge_series_controls.hide()
        merge_layout.addWidget(QLabel("Values for this merge group"))
        merge_layout.addWidget(self.group_values_list)
        merge_layout.addWidget(self.add_group_rule_button)
        merge_layout.addWidget(QLabel("Saved merge groups"))
        merge_layout.addWidget(self.group_merge_rules_list)
        merge_layout.addWidget(self.remove_group_rule_button)
        self.extra_x_label = QLabel("Additional x columns")
        series_layout.addWidget(self.extra_x_label)
        series_layout.addWidget(self.x_series_list)
        data_layout.addWidget(series_group)
        self.data_series_group = series_group
        self.update_axis_calc_visibility(update=False)

        data_layout.addWidget(self.open_table_button)
        data_layout.addStretch(1)
        return data_tab

    def _build_form_layout(self) -> QFormLayout:
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)
        return form

    def _build_control_section(self, title: str) -> tuple[QGroupBox, QFormLayout]:
        group = QGroupBox(title)
        layout = QVBoxLayout(group)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        form = self._build_form_layout()
        layout.addLayout(form)
        return group, form

    def _make_info_button(self, title: str, explanation: str) -> QToolButton:
        button = QToolButton()
        button.setObjectName("InfoButton")
        button.setText("i")
        button.setToolTip(f"What does {title} mean?")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda: QMessageBox.information(self, title, explanation))
        return button

    def _study_level_group(self, title: str, explanation: str) -> tuple[QGroupBox, QVBoxLayout]:
        group = QGroupBox()
        layout = QVBoxLayout(group)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        header = QHBoxLayout()
        label = QLabel(title)
        label.setStyleSheet("font-weight: 700;")
        header.addWidget(label)
        header.addStretch(1)
        header.addWidget(self._make_info_button(title, explanation))
        layout.addLayout(header)
        return group, layout

    def _build_axis_calc_row(self, op_combo: QComboBox, column_combo: QComboBox) -> QWidget:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        op_combo.setMinimumContentsLength(5)
        column_combo.setMinimumContentsLength(10)
        layout.addWidget(op_combo, 0)
        layout.addWidget(column_combo, 1)
        return row

    def _build_data_table_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        toolbar_widget = QWidget()
        toolbar_widget.setObjectName("SpreadsheetToolbar")
        toolbar = QHBoxLayout(toolbar_widget)
        toolbar.setContentsMargins(8, 6, 8, 6)
        toolbar.setSpacing(6)
        toolbar.addWidget(self.add_table_row_button)
        toolbar.addWidget(self.add_table_column_button)
        toolbar.addWidget(self.delete_table_rows_button)
        toolbar.addWidget(self.delete_table_columns_button)
        toolbar.addWidget(self.rename_table_column_button)
        toolbar.addSpacing(8)
        toolbar.addWidget(self.add_table_selection_button)
        toolbar.addWidget(self.clear_table_selection_button)
        toolbar.addStretch(1)
        toolbar.addWidget(self.table_edit_status)
        toolbar.addWidget(self.update_from_table_button)

        formula_widget = QWidget()
        formula_widget.setObjectName("FormulaToolbar")
        formula_layout = QHBoxLayout(formula_widget)
        formula_layout.setContentsMargins(8, 4, 8, 4)
        formula_layout.setSpacing(6)
        formula_layout.addWidget(self.table_cell_reference)
        formula_layout.addWidget(self.table_formula_edit, 1)

        layout.addWidget(toolbar_widget)
        layout.addWidget(formula_widget)
        formula_hint = QLabel("Formulas: =A1+B1, =AVERAGE(A1:A5), =SUM(B1:B5), =SQRT(A1)")
        formula_hint.setObjectName("MutedText")
        formula_hint.setWordWrap(True)
        layout.addWidget(formula_hint)
        layout.addWidget(self.data_table, stretch=1)
        return page

    def _build_graph_tab(self) -> QWidget:
        graph_tab = QWidget()
        graph_layout = QVBoxLayout(graph_tab)
        graph_layout.setContentsMargins(0, 10, 0, 0)
        graph_layout.setSpacing(10)

        content_group, content_form = self._build_control_section("Graph")
        self.graph_type_form = content_form
        content_form.addRow("Type", self.graph_combo)
        self.chart_hint = QLabel()
        self.chart_hint.setObjectName("MutedText")
        self.chart_hint.setWordWrap(True)
        content_form.addRow(self.chart_hint)
        content_form.addRow("Intervals (bins)", self.histogram_bins)
        content_form.addRow(self.histogram_percent)
        content_form.addRow("Title", self.title_edit)
        content_form.addRow("X-axis label", self.x_label_edit)
        content_form.addRow("Y-axis label", self.y_label_edit)
        graph_layout.addWidget(content_group)

        legend_group, legend_form = self._build_control_section("Legend")
        legend_form.addRow(self.show_legend_check)
        legend_form.addRow(self.show_data_legend_check)
        legend_form.addRow("Data legend label", self.data_label_edit)
        self.legend_group = legend_group
        graph_layout.addWidget(legend_group)

        range_group = QGroupBox("Visible data range")
        range_layout = QVBoxLayout(range_group)
        range_layout.setContentsMargins(10, 10, 10, 10)
        range_layout.addWidget(self.data_range_control)
        graph_layout.addWidget(range_group)
        self.graph_range_group = range_group

        inspector = QFrame()
        inspector.setObjectName("InspectorCard")
        inspector_layout = QVBoxLayout(inspector)
        inspector_layout.setContentsMargins(11, 10, 11, 10)
        inspector_layout.setSpacing(8)
        inspector_header = QHBoxLayout()
        inspector_title = QLabel("Point inspector")
        inspector_title.setStyleSheet("font-weight: 700;")
        inspector_header.addWidget(inspector_title)
        inspector_header.addStretch(1)
        inspector_header.addWidget(self.clear_point_button)
        inspector_layout.addLayout(inspector_header)
        inspector_layout.addWidget(self.point_info_label)
        point_actions = QHBoxLayout()
        point_actions.setSpacing(8)
        point_actions.addWidget(self.open_point_row_button)
        point_actions.addWidget(self.remove_point_button)
        inspector_layout.addLayout(point_actions)
        graph_layout.addWidget(inspector)
        self.graph_point_inspector = inspector

        canvas_group, canvas_form = self._build_control_section("Canvas")
        canvas_form.addRow("Image width", self.width_spin)
        canvas_form.addRow("Image height", self.height_spin)
        canvas_form.addRow("Font size", self.font_size_spin)
        canvas_form.addRow("Plot size", self.scale_spin)
        graph_layout.addWidget(canvas_group)
        self.graph_canvas_group = canvas_group

        style_group, style_form = self._build_control_section("Series style")
        style_form.addRow("Data series", self.data_color_series_combo)
        style_form.addRow("Fit series", self.fit_color_series_combo)
        style_layout = style_group.layout()
        style_layout.addWidget(self.data_color_button)
        style_layout.addWidget(self.fit_color_button)
        style_layout.addWidget(self.outlier_color_button)
        graph_layout.addWidget(style_group)
        self.graph_style_form = style_form
        self.graph_style_group = style_group

        axes_group = QGroupBox("Axes and visibility")
        axes_layout = QVBoxLayout(axes_group)
        axes_layout.setContentsMargins(10, 10, 10, 10)
        axes_layout.setSpacing(8)
        axes_layout.addWidget(self.log_x_check)
        axes_layout.addWidget(self.log_y_check)
        axes_layout.addWidget(self.invert_y_check)
        axes_layout.addWidget(self.facet_by_group_check)
        self.visible_series_label = QLabel("Visible series")
        axes_layout.addWidget(self.visible_series_label)
        axes_layout.addWidget(self.visible_series_list)
        graph_layout.addWidget(axes_group)
        self.graph_axes_group = axes_group
        graph_layout.addStretch(1)
        return graph_tab

    def _build_fit_tab(self) -> QWidget:
        fit_tab = QWidget()
        fit_layout = QVBoxLayout(fit_tab)
        fit_layout.setContentsMargins(0, 10, 0, 0)
        fit_layout.setSpacing(10)
        fit_form = QFormLayout()
        fit_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        fit_form.setFormAlignment(Qt.AlignmentFlag.AlignTop)
        fit_form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        fit_form.setHorizontalSpacing(18)
        fit_form.setVerticalSpacing(10)
        fit_form.addRow("Series", self.fit_series_combo)
        fit_form.addRow("Fit model", self.fit_combo)
        fit_form.addRow("Degree / terms", self.degree_spin)
        fit_form.addRow("Spline region boundaries", self.spline_boundaries_edit)
        fit_form.addRow("Function y =", self.manual_function_edit)
        fit_form.addRow(self.force_fit_point_check)
        fit_form.addRow("Required X", self.fit_point_x_spin)
        fit_form.addRow("Required Y", self.fit_point_y_spin)
        fit_form.addRow(self.force_fit_slope_check)
        fit_form.addRow("Required slope", self.fit_slope_spin)
        fit_form.addRow(self.show_fit_point_check)
        fit_form.addRow("Fitted line label", self.fit_label_edit)
        fit_layout.addLayout(fit_form)
        self.fit_form = fit_form
        fit_layout.addWidget(self.copy_fit_button)
        fit_layout.addWidget(self.fit_complexity_note_label)
        fit_layout.addWidget(self.residuals_check)
        fit_layout.addWidget(self.overfitting_help_label)
        fit_layout.addWidget(self.overfitting_result_label)
        self.fit_history_label = QLabel("Fit check history")
        fit_layout.addWidget(self.fit_history_label)
        fit_layout.addWidget(self.fit_history_box)
        fit_layout.addStretch(1)
        return fit_tab

    def _build_stats_tab(self) -> QWidget:
        stats_tab = QWidget()
        stats_layout = QVBoxLayout(stats_tab)
        stats_layout.setContentsMargins(0, 10, 0, 0)
        stats_layout.setSpacing(10)

        setup_group, setup_form = self._build_control_section("Analysis setup")
        setup_form.addRow("Series to inspect", self.stats_series_combo)
        setup_form.addRow("Trend for residuals", self.stats_trend_baseline_combo)
        setup_hint = QLabel(
            "Overview and outlier tools use this series. Only series currently visible on the graph are available."
        )
        setup_hint.setWordWrap(True)
        setup_hint.setObjectName("MutedText")
        setup_group.layout().addWidget(setup_hint)
        stats_layout.addWidget(setup_group)
        self.stats_setup_group = setup_group
        self.stats_setup_form = setup_form

        self.stats_mode_tabs = QTabWidget()
        self.stats_mode_tabs.setDocumentMode(True)
        self.stats_mode_tabs.setUsesScrollButtons(True)

        summary_page = QWidget()
        summary_layout = QVBoxLayout(summary_page)
        summary_layout.setContentsMargins(0, 8, 0, 0)
        summary_layout.setSpacing(10)

        overview_intro = QLabel(
            "A quick description of the selected X-Y series, including relationship strength and residual spread."
        )
        overview_intro.setWordWrap(True)
        self.overview_intro = overview_intro
        summary_layout.addWidget(overview_intro)

        gradient_display_group = QGroupBox("Gradient display")
        gradient_display_layout = QVBoxLayout(gradient_display_group)
        gradient_display_layout.setContentsMargins(10, 10, 10, 10)
        gradient_display_layout.setSpacing(6)
        gradient_display_layout.addWidget(self.show_gradient_bounds_check)
        mode_form = QFormLayout()
        mode_form.addRow("Gradient limits", self.gradient_mode_combo)
        gradient_display_layout.addLayout(mode_form)
        self.gradient_manual_widget = QWidget()
        manual_form = QFormLayout(self.gradient_manual_widget)
        manual_form.setContentsMargins(0, 0, 0, 0)
        for key, label in zip(self.gradient_manual_fields, (
            "Minimum slope (m)", "Minimum intercept (c)", "Maximum slope (m)", "Maximum intercept (c)",
        )):
            manual_form.addRow(label, self.gradient_manual_fields[key])
        manual_hint = QLabel("y = mx + c. Squares/diamonds mark bars missed by the minimum/maximum line. Check manual limits by eye.")
        manual_hint.setWordWrap(True)
        manual_form.addRow(manual_hint)
        gradient_display_layout.addWidget(self.gradient_manual_widget)
        self.gradient_manual_widget.hide()
        self.gradient_mode_combo.currentTextChanged.connect(
            lambda mode: self.gradient_manual_widget.setVisible(mode == "Manual")
        )
        gradient_display_hint = QLabel(
            "Available when the selected primary Y series has a valid Y-error column."
        )
        gradient_display_hint.setObjectName("MutedText")
        gradient_display_hint.setWordWrap(True)
        gradient_display_layout.addWidget(gradient_display_hint)
        self.gradient_display_group = gradient_display_group
        summary_layout.addWidget(gradient_display_group)
        summary_layout.addWidget(self.stats_box, stretch=1)

        outlier_page = QWidget()
        outlier_layout = QVBoxLayout(outlier_page)
        outlier_layout.setContentsMargins(0, 8, 0, 0)
        outlier_layout.setSpacing(10)

        method_group, method_form = self._build_control_section("Find unusual points")
        method_form.addRow("Detection method", self.outlier_method_combo)
        method_help = QHBoxLayout()
        method_text = QLabel("Candidates are measured against the selected trend; they are not automatically bad data.")
        method_text.setWordWrap(True)
        method_help.addWidget(method_text, stretch=1)
        method_help.addWidget(
            self._make_info_button(
                "Outlier detection",
                "Residual IQR and z-score methods find points far from the selected trend. Mahalanobis uses joint X-Y distance, and Cook's distance finds points that strongly influence a linear trend.",
            )
        )
        method_group.layout().addLayout(method_help)
        outlier_layout.addWidget(method_group)

        display_group = QGroupBox("Show on graph")
        display_layout = QVBoxLayout(display_group)
        display_layout.setContentsMargins(10, 10, 10, 10)
        display_layout.setSpacing(8)
        display_layout.addWidget(self.highlight_outliers_check)
        display_layout.addWidget(self.show_sd_band_check)
        display_layout.addWidget(self.show_sem_band_check)
        outlier_layout.addWidget(display_group)

        candidates_group = QGroupBox("Suggested points")
        candidates_layout = QVBoxLayout(candidates_group)
        candidates_layout.setContentsMargins(10, 10, 10, 10)
        candidates_layout.setSpacing(8)
        candidate_hint = QLabel("Tick only the rows you want to remove. You can also click a highlighted point on the graph first.")
        candidate_hint.setWordWrap(True)
        candidates_layout.addWidget(candidate_hint)
        candidates_layout.addWidget(self.outlier_list)
        candidates_layout.addWidget(self.exclude_fit_button)
        candidates_layout.addWidget(self.remove_outliers_button)
        outlier_layout.addWidget(candidates_group)
        excluded_group = QGroupBox("Excluded from fit")
        excluded_layout = QVBoxLayout(excluded_group)
        excluded_note = QLabel("These points remain visible as colored crosses and do not contribute to fitting.")
        excluded_note.setWordWrap(True)
        excluded_layout.addWidget(excluded_note)
        excluded_layout.addWidget(self.excluded_fit_list)
        excluded_layout.addWidget(self.restore_fit_button)
        excluded_layout.addWidget(self.restore_all_fit_button)
        outlier_layout.addWidget(excluded_group)
        outlier_layout.addStretch(1)

        study_page = QWidget()
        study_layout = QVBoxLayout(study_page)
        study_layout.setContentsMargins(0, 8, 0, 0)
        study_layout.setSpacing(10)
        study_intro = QLabel(
            "Choose two visible series once. FigureCheck runs every comparison below only on Series A and Series B."
        )
        study_intro.setWordWrap(True)
        study_layout.addWidget(study_intro)

        pair_group, pair_form = self._build_control_section("Choose the two series")
        pair_form.addRow("Series A", self.study_series_a_combo)
        pair_form.addRow("Series B", self.study_series_b_combo)
        pair_layout = pair_group.layout()
        pair_layout.addWidget(self.swap_study_series_button)
        pair_source_hint = QLabel("Hidden graph series are excluded automatically.")
        pair_source_hint.setWordWrap(True)
        pair_layout.addWidget(pair_source_hint)
        pair_help = QHBoxLayout()
        test_summary = QLabel("Runs average, rank, distribution-shape, and X-adjusted comparisons.")
        test_summary.setWordWrap(True)
        pair_help.addWidget(test_summary)
        pair_help.addStretch(1)
        pair_help.addWidget(
            self._make_info_button(
                "Series comparison",
                "Welch compares averages, Mann-Whitney compares rank tendency, KS compares distribution shape, "
                "and the residual test compares the two series after accounting for x. Matched-row tests only make sense "
                "when each point in Series A intentionally corresponds to a point in Series B.",
            )
        )
        pair_layout.addLayout(pair_help)
        study_layout.addWidget(pair_group)

        matched_group = QGroupBox("Matched data (optional)")
        matched_layout = QVBoxLayout(matched_group)
        matched_layout.setContentsMargins(10, 10, 10, 10)
        matched_layout.setSpacing(8)
        matched_layout.addWidget(self.paired_data_check)
        matched_hint = QLabel(
            "Leave this off for independent groups. Turn it on only when each point in A intentionally matches the same row in B."
        )
        matched_hint.setWordWrap(True)
        matched_layout.addWidget(matched_hint)
        study_layout.addWidget(matched_group)
        self.advanced_classification_check.setVisible(False)
        self.classification_advanced_container = QWidget()
        self.classification_advanced_container.setVisible(False)

        study_layout.addWidget(self.run_classification_study_button)
        study_layout.addWidget(self.classification_result_hint)
        study_layout.addStretch(1)

        self.stats_overview_tab_index = self.stats_mode_tabs.addTab(summary_page, "Overview")
        self.stats_outlier_tab_index = self.stats_mode_tabs.addTab(outlier_page, "Outliers")
        self.stats_compare_tab_index = self.stats_mode_tabs.addTab(study_page, "Compare")
        stats_layout.addWidget(self.stats_mode_tabs, stretch=1)
        return stats_tab

    def _build_review_tab(self) -> QWidget:
        review_tab = QWidget()
        review_layout = QVBoxLayout(review_tab)
        review_layout.setContentsMargins(0, 10, 0, 0)
        review_layout.addWidget(QLabel("Figure reviewer"))
        review_layout.addWidget(self.review_box, stretch=1)
        return review_tab

    def _build_export_tab(self) -> QWidget:
        export_tab = QWidget()
        export_layout = QVBoxLayout(export_tab)
        export_layout.setContentsMargins(0, 10, 0, 0)
        export_layout.setSpacing(10)
        export_layout.addWidget(self.export_figure_button)
        export_layout.addWidget(self.export_code_button)
        export_layout.addWidget(self.export_stats_button)
        export_layout.addStretch(1)
        return export_tab

    def _build_settings_tab(self) -> QWidget:
        settings_tab = QWidget()
        settings_layout = QVBoxLayout(settings_tab)
        settings_layout.setContentsMargins(0, 10, 0, 0)
        settings_layout.setSpacing(10)

        settings_layout.addWidget(self.settings_back_button, alignment=Qt.AlignmentFlag.AlignLeft)

        appearance_group, appearance_form = self._build_control_section("Appearance")
        appearance_form.addRow("Workspace mode", self.mode_switch)
        appearance_form.addRow("Theme", self.theme_combo)
        appearance_form.addRow("UI size", self.ui_size_spin)
        settings_layout.addWidget(appearance_group)

        language_group, language_form = self._build_control_section("Language")
        language_form.addRow("Language", self.language_combo)
        settings_layout.addWidget(language_group)

        export_group, export_form = self._build_control_section("Export")
        export_form.addRow("Default image type", self.export_format_combo)
        export_form.addRow("Export resolution", self.export_dpi_spin)
        export_form.addRow(self.jpeg_quality_label, self.jpeg_quality_spin)
        settings_layout.addWidget(export_group)

        project_group = QGroupBox("Project")
        project_layout = QVBoxLayout(project_group)
        project_layout.setContentsMargins(10, 10, 10, 10)
        project_layout.setSpacing(8)
        project_layout.addWidget(self.save_project_button)
        project_layout.addWidget(self.import_project_button)
        settings_layout.addWidget(project_group)

        settings_layout.addStretch(1)
        self.update_export_settings_visibility()
        return settings_tab

    def _connect_controls(self) -> None:
        self.simple_mode_button.clicked.connect(lambda: self.set_workspace_mode("Simple"))
        self.pro_mode_button.clicked.connect(lambda: self.set_workspace_mode("Pro"))
        self.open_button.clicked.connect(self.open_csv)
        self.new_table_button.clicked.connect(self.start_blank_table)
        self.auto_detect_button.clicked.connect(self.apply_auto_detect)
        self.reference_button.clicked.connect(self.open_reference_graph)
        self.export_figure_button.clicked.connect(self.export_figure)
        self.export_code_button.clicked.connect(self.export_code)
        self.export_stats_button.clicked.connect(self.export_stat_data)
        self.save_project_button.clicked.connect(self.save_project)
        self.import_project_button.clicked.connect(self.import_project)
        self.copy_fit_button.clicked.connect(self.copy_fitted_function)
        self.fit_combo.currentTextChanged.connect(self._sync_fit_controls)
        self.force_fit_point_check.toggled.connect(self._sync_fit_controls)
        self.force_fit_slope_check.toggled.connect(self._sync_fit_controls)
        self.remove_outliers_button.clicked.connect(self.remove_suggested_outliers)
        self.exclude_fit_button.clicked.connect(self.exclude_checked_from_fit)
        self.restore_fit_button.clicked.connect(self.restore_selected_to_fit)
        self.restore_all_fit_button.clicked.connect(self.restore_all_to_fit)
        self.add_table_row_button.clicked.connect(self.add_table_row)
        self.add_table_column_button.clicked.connect(self.add_table_column)
        self.delete_table_rows_button.clicked.connect(self.delete_selected_table_rows)
        self.delete_table_columns_button.clicked.connect(self.delete_selected_table_columns)
        self.rename_table_column_button.clicked.connect(self.rename_selected_table_column)
        self.update_from_table_button.clicked.connect(self.update_figure_from_table)
        self.add_table_selection_button.clicked.connect(self.add_table_selection_to_graph)
        self.clear_table_selection_button.clicked.connect(self.clear_table_graph_selection)
        self.open_table_button.clicked.connect(
            lambda: self._show_workspace_panel(self.data_table_dock)
        )
        self.data_color_button.clicked.connect(lambda: self.choose_plot_color("data"))
        self.fit_color_button.clicked.connect(lambda: self.choose_plot_color("fit"))
        self.outlier_color_button.clicked.connect(lambda: self.choose_plot_color("outlier"))
        self.add_group_rule_button.clicked.connect(self.add_group_merge_rule)
        self.remove_group_rule_button.clicked.connect(self.remove_selected_group_merge_rule)
        self.classification_col_combo.currentTextChanged.connect(self.refresh_classification_group_values)
        self.classification_select_all_button.clicked.connect(self.toggle_all_classification_diagnostics)
        self.classification_auto_families_button.clicked.connect(self.suggest_classification_feature_families)
        self.run_classification_study_button.clicked.connect(self.run_classification_study)
        self.swap_study_series_button.clicked.connect(self.swap_study_series)
        self.study_series_a_combo.currentIndexChanged.connect(self.update_study_mode)
        self.study_series_b_combo.currentIndexChanged.connect(self.update_study_mode)
        self.advanced_classification_check.stateChanged.connect(self.update_study_mode)
        self.data_range_control.rangeChanged.connect(self._data_range_changed)
        self.x_combo.currentIndexChanged.connect(self.refresh_data_range)
        self.y_combo.currentIndexChanged.connect(self.refresh_data_range)
        self.open_point_row_button.clicked.connect(self.open_selected_point_row)
        self.remove_point_button.clicked.connect(self.remove_selected_point)
        self.clear_point_button.clicked.connect(self.clear_point_selection)
        self.data_color_series_combo.currentIndexChanged.connect(self.update_color_controls)
        self.fit_color_series_combo.currentIndexChanged.connect(self.update_color_controls)
        self.group_combo.currentIndexChanged.connect(self.refresh_group_values)
        self.group_values_list.itemChanged.connect(self.refresh_grouping_options)
        self.group_label_edit.textChanged.connect(self.refresh_grouping_options)
        self.theme_combo.currentIndexChanged.connect(self.apply_theme)
        self.ui_size_spin.valueChanged.connect(self.apply_theme)
        self.language_combo.currentIndexChanged.connect(self.update_language_setting)
        self.export_format_combo.currentIndexChanged.connect(self.update_export_settings_visibility)
        self.x_calc_check.stateChanged.connect(self.update_axis_calc_visibility)
        self.y_calc_check.stateChanged.connect(self.update_axis_calc_visibility)
        self.outlier_list.itemChanged.connect(self.update_outlier_remove_state)
        self.outlier_list.itemSelectionChanged.connect(self.update_figure)
        self.x_series_list.itemChanged.connect(self.refresh_series_options)
        self.y_series_list.itemChanged.connect(self.refresh_x_and_analysis_options)
        self.visible_series_list.itemChanged.connect(self.refresh_visible_series_options)
        self.fit_series_combo.currentIndexChanged.connect(lambda _index: self.sync_analysis_series("fit"))
        self.stats_series_combo.currentIndexChanged.connect(lambda _index: self.sync_analysis_series("stats"))
        self.data_table.itemChanged.connect(self.apply_table_edit)
        self.data_table.itemSelectionChanged.connect(self.update_table_selection_actions)
        self.data_table.currentCellChanged.connect(self._sync_table_formula_bar)
        self.data_table.horizontalHeader().sectionClicked.connect(self.data_table.selectColumn)
        self.data_table.verticalHeader().sectionClicked.connect(self.data_table.selectRow)
        self.data_table.rowsAppended.connect(self._register_pasted_table_rows)
        self.data_table.structureEdited.connect(
            lambda: self.mark_table_dirty(
                "Pasted or cleared spreadsheet cells. Apply changes to update the figure."
            )
        )
        self.table_formula_edit.editingFinished.connect(self._apply_table_formula_bar)
        self.settings_button.clicked.connect(self.open_settings)
        self.settings_back_button.clicked.connect(self.close_settings)
        self.tabs.currentChanged.connect(self._remember_visible_tab)

        for widget in [
            self.x_combo,
            self.y_combo,
            self.yerr_combo,
            self.group_combo,
            self.group_label_edit,
            self.group_merge_rules_list,
            self.x_transform_combo,
            self.y_transform_combo,
            self.x_calc_op_combo,
            self.x_calc_col_combo,
            self.y_calc_op_combo,
            self.y_calc_col_combo,
            self.x_calc_check,
            self.y_calc_check,
            self.x_transform_combo,
            self.y_transform_combo,
            self.fit_series_combo,
            self.stats_series_combo,
            self.stats_compare_series_combo,
            self.stats_trend_baseline_combo,
            self.graph_combo,
            self.histogram_bins,
            self.histogram_percent,
            self.fit_combo,
            self.outlier_method_combo,
            self.degree_spin,
            self.spline_boundaries_edit,
            self.manual_function_edit,
            self.force_fit_point_check,
            self.fit_point_x_spin,
            self.fit_point_y_spin,
            self.force_fit_slope_check,
            self.fit_slope_spin,
            self.show_fit_point_check,
            self.fit_label_edit,
            self.residuals_check,
            self.log_x_check,
            self.log_y_check,
            self.invert_y_check,
            self.facet_by_group_check,
            self.show_legend_check,
            self.show_data_legend_check,
            self.show_sd_band_check,
            self.show_sem_band_check,
            self.show_gradient_bounds_check,
            self.gradient_mode_combo,
            *self.gradient_manual_fields.values(),
            self.highlight_outliers_check,
            self.paired_data_check,
            self.stats_trend_baseline_combo,
            self.title_edit,
            self.x_label_edit,
            self.y_label_edit,
            self.data_label_edit,
            self.scale_spin,
            self.font_size_spin,
            self.width_spin,
            self.height_spin,
        ]:
            try:
                widget.currentIndexChanged.connect(self.update_figure)
            except AttributeError:
                pass
            try:
                widget.valueChanged.connect(self.update_figure)
            except AttributeError:
                pass
            try:
                widget.stateChanged.connect(self.update_figure)
            except AttributeError:
                pass
            try:
                widget.editingFinished.connect(self.update_figure)
            except AttributeError:
                pass
            try:
                widget.textChanged.connect(self.update_figure)
            except AttributeError:
                pass

        self.graph_combo.currentTextChanged.connect(self._change_chart_type)
        self.histogram_percent.toggled.connect(self.auto_fill_labels)
        self.x_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.y_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.yerr_combo.currentTextChanged.connect(self._select_error_bar_plot)
        self.yerr_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.x_calc_op_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.x_calc_col_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.y_calc_op_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.y_calc_col_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.x_transform_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.y_transform_combo.currentTextChanged.connect(self.auto_fill_labels)
        self.x_combo.currentTextChanged.connect(self.refresh_data_range)
        self.y_combo.currentTextChanged.connect(self.refresh_data_range)
        self.x_calc_op_combo.currentTextChanged.connect(self.refresh_data_range)
        self.x_calc_col_combo.currentTextChanged.connect(self.refresh_data_range)
        self.x_transform_combo.currentTextChanged.connect(self.refresh_data_range)

    def _set_chart_x_options(self, previous: str) -> None:
        if self.df is None:
            return
        kind = self.graph_combo.currentText()
        numeric = numeric_columns(self.df)
        all_names = list(map(str, self.df.columns))
        names = all_names if kind in SUMMARY_CHARTS else numeric
        label = next((c for c in all_names if c not in numeric and c != self.group_combo.currentText()), "")
        chosen = previous
        if kind in BAR_CHARTS and not previous and label:
            chosen = label
        if chosen not in names or (kind not in DISTRIBUTIONS and chosen == self.y_combo.currentText()):
            chosen = next((c for c in names if c != self.y_combo.currentText()), "")
        blocked = self.x_combo.blockSignals(True)
        self.x_combo.clear()
        self.x_combo.addItems(names)
        self._set_combo_text(self.x_combo, chosen)
        self.x_combo.blockSignals(blocked)

    def _change_chart_type(self, kind: str) -> None:
        old = getattr(self, "_last_chart_type", "Scatter")
        if self.df is not None and kind not in SUMMARY_CHARTS and len(numeric_columns(self.df)) < 2:
            blocked = self.graph_combo.blockSignals(True)
            self.graph_combo.setCurrentText(old)
            self.graph_combo.blockSignals(blocked)
            self.status_label.setText("Add a second numeric column for an X-Y plot.")
            return
        previous = self.x_combo.currentText()
        if kind in BAR_CHARTS and old not in BAR_CHARTS and self.df is not None:
            if previous in numeric_columns(self.df):
                previous = ""
        self._set_chart_x_options(previous)
        self._sync_chart_controls()
        self.update_axis_calc_visibility(update=False)
        self.auto_fill_labels()
        self.refresh_data_range()

    def _sync_chart_controls(self) -> None:
        kind = self.graph_combo.currentText()
        self._last_chart_type = kind
        pro = self.workspace_mode == "Pro"
        xy, dist = kind not in SUMMARY_CHARTS, kind in DISTRIBUTIONS
        self.chart_hint.setText({
            "Histogram": "Count measurements in equal intervals. Choose Automatic to select the number of bins.",
            "Box plot": "Compare the middle half of each set of values. The center line marks the median.",
            "Violin plot": "Wider sections show where more measurements cluster. The white dot marks the median.",
            "Area": "Shade the space under a line to emphasize the size of a value.",
            "Step": "Hold each value until the next X reading, as with a change in price.",
            "Stacked column": "Compare totals and their parts. Add a series for each part.",
            "Stacked bar": "Compare totals horizontally. Add a series for each part.",
            "Column": "Each row gets a vertical bar. Choose the category names under Data.",
            "Bar": "Horizontal bars leave room for longer category names.",
        }.get(kind, ""))
        self.chart_hint.setVisible(bool(self.chart_hint.text()))
        self._set_form_row_visible(self.graph_type_form, self.histogram_bins, kind == "Histogram")
        self.histogram_percent.setVisible(kind == "Histogram")
        self.data_x_group.setVisible(not dist)
        self.data_x_group.setTitle("X" if xy else "Category labels")
        self.data_y_group.setTitle("Y" if xy else "Values")
        self._set_form_row_visible(self.data_y_form, self.yerr_combo, not dist)
        for field in self.series_error_combos.values():
            self._set_form_row_visible(self.series_error_form, field, not dist)
        for field in (self.x_transform_combo, self.x_calc_check):
            self._set_form_row_visible(self.data_x_form, field, xy and pro)
        self.group_series_hint.setText(
            "Split the same X and Y points by category, with separate colors and fits." if xy else
            "Choose a category such as Treatment to compare its groups in different colors."
        )
        self.legend_group.setVisible(kind not in ("Box plot", "Violin plot"))
        self._set_form_row_visible(self.graph_style_form, self.fit_color_series_combo, xy and pro)
        self.fit_color_button.setVisible(xy)
        self.fit_summary_label.setVisible(xy)
        self.tabs.tabBar().setTabVisible(self.fit_tab_index, xy)
        for widget in (self.graph_range_group, self.graph_point_inspector, self.outlier_color_button):
            widget.setVisible(xy and pro)
        for widget in (self.stats_setup_group, self.overview_intro, self.gradient_display_group, self.x_series_list,
                       self.extra_x_label, self.log_x_check, self.log_y_check, self.invert_y_check, self.facet_by_group_check):
            widget.setVisible(xy)
        self.stats_mode_tabs.tabBar().setTabVisible(self.stats_outlier_tab_index, xy)
        self.stats_mode_tabs.tabBar().setTabVisible(self.stats_compare_tab_index, xy and pro)
        if not xy or (not pro and self.stats_mode_tabs.currentIndex() == self.stats_compare_tab_index):
            self.stats_mode_tabs.setCurrentIndex(self.stats_overview_tab_index)

    def _select_error_bar_plot(self, uncertainty_column: str) -> None:
        if uncertainty_column and self.graph_combo.currentText() in ("Scatter", "Line"):
            self.graph_combo.setCurrentText("Error bar")

    @staticmethod
    def _set_form_row_visible(form: QFormLayout, field: QWidget, visible: bool) -> None:
        try:
            form.setRowVisible(field, visible)
        except (AttributeError, TypeError):
            field.setVisible(visible)
            label = form.labelForField(field)
            if label is not None:
                label.setVisible(visible)

    def _sync_fit_controls(self, _model: str = "") -> None:
        model = self.fit_combo.currentText()
        self._set_form_row_visible(self.fit_form, self.degree_spin, model in {"Polynomial", "Fourier"})
        self._set_form_row_visible(self.fit_form, self.spline_boundaries_edit, model == "Cubic spline")
        self._set_form_row_visible(self.fit_form, self.manual_function_edit, model == "Manual function")
        constraint_available = model != "None"
        self._set_form_row_visible(self.fit_form, self.force_fit_point_check, constraint_available)
        show_point = constraint_available and self.force_fit_point_check.isChecked()
        self._set_form_row_visible(self.fit_form, self.fit_point_x_spin, show_point)
        self._set_form_row_visible(self.fit_form, self.fit_point_y_spin, show_point)
        slope_available = show_point and model in {"Linear", "Polynomial", "Fourier", "Cubic spline"}
        self._set_form_row_visible(self.fit_form, self.force_fit_slope_check, slope_available)
        self._set_form_row_visible(
            self.fit_form, self.fit_slope_spin, slope_available and self.force_fit_slope_check.isChecked()
        )
        self._set_form_row_visible(self.fit_form, self.show_fit_point_check, show_point)

    def set_workspace_mode(self, mode: str, *, update_status: bool = True) -> None:
        normalized = "Pro" if str(mode).strip().casefold() == "pro" else "Simple"
        self.workspace_mode = normalized
        is_pro = normalized == "Pro"

        self.simple_mode_button.setChecked(not is_pro)
        self.pro_mode_button.setChecked(is_pro)

        self.reference_button.setVisible(is_pro)
        self.data_series_group.setVisible(is_pro)
        self.open_table_button.setVisible(True)
        for form, field in (
            (self.data_x_form, self.x_transform_combo),
            (self.data_x_form, self.x_calc_check),
            (self.data_y_form, self.y_transform_combo),
            (self.data_y_form, self.y_calc_check),
        ):
            self._set_form_row_visible(form, field, is_pro)

        self._sync_chart_controls()
        self._set_form_row_visible(
            self.graph_style_form,
            self.data_color_series_combo,
            is_pro,
        )
        self.visible_series_label.setVisible(is_pro)
        self.visible_series_list.setVisible(is_pro)

        self._set_form_row_visible(self.fit_form, self.fit_series_combo, is_pro or self.fit_series_combo.count() > 1)
        self._set_form_row_visible(self.fit_form, self.fit_label_edit, is_pro)
        self.copy_fit_button.setVisible(True)
        self.fit_history_label.setVisible(is_pro)
        self.fit_history_box.setVisible(is_pro)
        self._sync_fit_controls()

        self._set_form_row_visible(
            self.stats_setup_form,
            self.stats_trend_baseline_combo,
            is_pro,
        )

        self.export_code_button.setVisible(True)
        self.export_stats_button.setVisible(is_pro)

        self.data_table_panel_action.setVisible(True)
        self.reference_panel_action.setVisible(is_pro)
        self.study_results_panel_action.setVisible(is_pro)
        if not is_pro:
            self.reference_dock.hide()
            self.study_results_dock.hide()

        self.update_axis_calc_visibility(update=False)
        if update_status:
            if is_pro:
                self.status_label.setText("Pro mode enabled. All plotting and analysis tools are available.")
            else:
                self.status_label.setText(
                    "Simple mode enabled. Essential plotting, fitting, review, and export tools are shown."
                )

    def update_axis_calc_visibility(self, *_args: object, update: bool = True) -> None:
        is_pro = getattr(self, "workspace_mode", "Simple") == "Pro"
        x_enabled = self.x_calc_check.isChecked() and is_pro and self.graph_combo.currentText() not in SUMMARY_CHARTS
        y_enabled = self.y_calc_check.isChecked() and is_pro if hasattr(self, "y_calc_check") else False
        if hasattr(self, "x_calc_row"):
            self.x_calc_row.setVisible(x_enabled)
        if hasattr(self, "x_calc_label"):
            self.x_calc_label.setVisible(x_enabled)
        if hasattr(self, "y_calc_row"):
            self.y_calc_row.setVisible(y_enabled)
        if hasattr(self, "y_calc_label"):
            self.y_calc_label.setVisible(y_enabled)
        if hasattr(self, "x_calc_op_combo"):
            self.x_calc_op_combo.setEnabled(x_enabled)
            self.x_calc_col_combo.setEnabled(x_enabled)
        if hasattr(self, "y_calc_op_combo"):
            self.y_calc_op_combo.setEnabled(y_enabled)
            self.y_calc_col_combo.setEnabled(y_enabled)
        if x_enabled and self.x_calc_op_combo.currentText() == "None":
            self.x_calc_op_combo.setCurrentText("/")
        if y_enabled and self.y_calc_op_combo.currentText() == "None":
            self.y_calc_op_combo.setCurrentText("-")
        if update:
            self.refresh_data_range()
            self.update_figure()

    def refresh_data_range(
        self,
        *_args: object,
        selected_bounds: tuple[float | None, float | None] | None = None,
    ) -> None:
        if (self.df is None or self.graph_combo.currentText() in SUMMARY_CHARTS
                or not self.x_combo.currentText() or not self.y_combo.currentText()):
            self.data_range_control.setEnabled(False)
            return
        try:
            values: list[float] = []
            y_columns = y_series_columns(
                self.y_combo.currentText(),
                tuple(self._checked_y_series()),
                self._analysis_y_col(),
            )
            for y_col in y_columns:
                if y_col not in self.df.columns:
                    continue
                clean = clean_combined_xy(
                    self.df,
                    self.x_combo.currentText(),
                    y_col,
                    x_cols=tuple(self._checked_x_series()),
                    x_calc_op=self.x_calc_op_combo.currentText() if self.x_calc_check.isChecked() else "None",
                    x_calc_col=(self.x_calc_col_combo.currentText() or None) if self.x_calc_check.isChecked() else None,
                    y_calc_op=self.y_calc_op_combo.currentText() if self.y_calc_check.isChecked() else "None",
                    y_calc_col=(self.y_calc_col_combo.currentText() or None) if self.y_calc_check.isChecked() else None,
                    x_transform=self.x_transform_combo.currentText(),
                    y_transform=self.y_transform_combo.currentText(),
                )
                values.extend(clean[COMBINED_X_COL].astype(float).tolist())
            finite = np.asarray(values, dtype=float)
            finite = finite[np.isfinite(finite)]
            if len(finite) < 2:
                self.data_range_control.setEnabled(False)
                self.data_range_control.summary_label.setText("X range unavailable")
                return
            lower = selected_bounds[0] if selected_bounds else None
            upper = selected_bounds[1] if selected_bounds else None
            self.data_range_control.set_bounds(float(finite.min()), float(finite.max()), lower, upper)
        except Exception:
            self.data_range_control.setEnabled(False)
            self.data_range_control.summary_label.setText("X range unavailable for this selection")

    def _data_range_changed(self, _lower: float, _upper: float) -> None:
        self.clear_point_selection()
        self.update_figure()

    def _remember_visible_tab(self, index: int) -> None:
        if index != self.settings_tab_index and self.tabs.tabBar().isTabVisible(index):
            self._last_visible_tab_index = index

    def open_settings(self) -> None:
        if self.tabs.currentIndex() == self.settings_tab_index:
            self.close_settings()
            return

        current_index = self.tabs.currentIndex()
        if current_index != self.settings_tab_index and self.tabs.tabBar().isTabVisible(current_index):
            self._last_visible_tab_index = current_index

        self.tabs.setCurrentIndex(self.settings_tab_index)

    def close_settings(self) -> None:
        fallback_index = self._last_visible_tab_index
        if not self.tabs.tabBar().isTabVisible(fallback_index):
            fallback_index = 0

        self.tabs.setCurrentIndex(fallback_index)

    def update_language_setting(self) -> None:
        self.apply_language(update_status=True)

    def apply_language(self, *, update_status: bool = False) -> None:
        if not hasattr(self, "language_combo") or not hasattr(self, "tabs"):
            return
        language = self.language_combo.currentText()
        dynamic_widgets = {
            self.status_label,
            self.busy_label,
            self.fit_summary_label,
            self.overfitting_result_label,
            self.stats_box,
            self.review_box,
            self.classification_result_box,
            self.point_info_label,
        }

        for widget in self.findChildren(QWidget):
            if widget in dynamic_widgets:
                continue
            if isinstance(widget, QGroupBox):
                source = widget.property("i18nSourceTitle")
                if source is None and has_translation(widget.title()):
                    source = widget.title()
                    widget.setProperty("i18nSourceTitle", source)
                if source is not None:
                    widget.setTitle(translate(str(source), language))
                continue
            if not isinstance(widget, (QLabel, QPushButton, QCheckBox)):
                continue
            source = widget.property("i18nSourceText")
            if source is None and has_translation(widget.text()):
                source = widget.text()
                widget.setProperty("i18nSourceText", source)
            if source is not None:
                widget.setText(translate(str(source), language))

        top_tabs = (
            (self.data_tab_index, "Data"),
            (self.graph_tab_index, "Graph"),
            (self.fit_tab_index, "Fit"),
            (self.stats_tab_index, "Stats"),
            (self.review_tab_index, "Review"),
            (self.export_tab_index, "Export"),
            (self.settings_tab_index, "Settings"),
        )
        for index, source in top_tabs:
            self.tabs.setTabText(index, translate(source, language))

        self.workspace_panels_label.setText(translate("Panels", language))
        self._update_data_table_dock_title()
        self.reference_dock.setWindowTitle(translate("Reference graph", language))
        self.study_results_dock.setWindowTitle(translate("Comparison results", language))
        self.reference_panel_action.setText(translate("Reference", language))
        self.study_results_panel_action.setText(translate("Results", language))

        stats_tabs = (
            (self.stats_overview_tab_index, "Overview"),
            (self.stats_outlier_tab_index, "Outliers"),
            (self.stats_compare_tab_index, "Compare"),
        )
        for index, source in stats_tabs:
            self.stats_mode_tabs.setTabText(index, translate(source, language))

        self.empty_label.setText(translate("No figure yet", language))
        if self.df is None:
            self.status_label.setText(translate("Open a data file to start.", language))
        elif update_status:
            self.status_label.setText(
                translate("Language changed. Interface text has been updated.", language)
            )

    def update_export_settings_visibility(self) -> None:
        is_jpeg = self.export_format_combo.currentText() == "JPEG"
        self.jpeg_quality_label.setVisible(is_jpeg)
        self.jpeg_quality_spin.setVisible(is_jpeg)

    def _export_format_settings(self) -> tuple[str, str, str]:
        selected = self.export_format_combo.currentText() if hasattr(self, "export_format_combo") else "PNG"
        formats = {
            "PNG": ("png", ".png", "PNG (*.png)"),
            "JPEG": ("jpeg", ".jpg", "JPEG (*.jpg *.jpeg)"),
            "SVG": ("svg", ".svg", "SVG (*.svg)"),
            "PDF": ("pdf", ".pdf", "PDF (*.pdf)"),
        }
        return formats.get(selected, formats["PNG"])

    @staticmethod
    def _checked_study_columns(list_widget: QListWidget) -> tuple[str, ...]:
        values: list[str] = []
        for row in range(list_widget.count()):
            item = list_widget.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                values.append(str(item.data(Qt.ItemDataRole.UserRole)))
        return tuple(values)

    @staticmethod
    def _populate_study_column_list(
        list_widget: QListWidget,
        columns: list[str],
        selected: set[str] | None = None,
    ) -> None:
        selected = selected or set()
        list_widget.blockSignals(True)
        list_widget.clear()
        for column in columns:
            item = QListWidgetItem(column)
            item.setData(Qt.ItemDataRole.UserRole, column)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if column in selected else Qt.CheckState.Unchecked)
            list_widget.addItem(item)
        list_widget.blockSignals(False)

    @staticmethod
    def _column_matches(column: str, keywords: tuple[str, ...]) -> bool:
        lowered = column.lower()
        return any(keyword in lowered for keyword in keywords)

    @staticmethod
    def _looks_like_identifier(column: str) -> bool:
        lowered = column.lower().strip()
        return lowered in {"id", "toi", "tid", "ra", "dec", "index", "row", "name", "number"} or lowered.endswith("_id")

    def populate_classification_study_controls(self) -> None:
        if self.df is None:
            self.run_classification_study_button.setEnabled(False)
            return
        all_columns = [str(column) for column in self.df.columns]
        numeric = numeric_columns(self.df)
        self.classification_col_combo.blockSignals(True)
        self.classification_col_combo.clear()
        self.classification_col_combo.addItems(all_columns)
        classification_candidates = [
            column
            for column in all_columns
            if self._column_matches(column, ("classification", "disposition", "disp", "class", "status", "type", "label"))
        ]
        if not classification_candidates:
            classification_candidates = [
                column
                for column in all_columns
                if 2 <= int(self.df[column].nunique(dropna=True)) <= 20
            ]
        if classification_candidates:
            self.classification_col_combo.setCurrentText(classification_candidates[0])
        self.classification_col_combo.blockSignals(False)

        self.classification_period_combo.blockSignals(True)
        self.classification_period_combo.clear()
        self.classification_period_combo.addItem("", "")
        self.classification_period_combo.addItems(numeric)
        period_candidates = [
            column for column in numeric if self._column_matches(column, ("orbper", "period", "pl_orb"))
        ]
        if period_candidates:
            self.classification_period_combo.setCurrentText(period_candidates[0])
        self.classification_period_combo.blockSignals(False)

        uncertainty_tokens = ("err", "error", "uncert", "sigma", "limit", "lim")
        default_diagnostics = {
            column
            for column in numeric
            if not self._looks_like_identifier(column)
            and not self._column_matches(column, uncertainty_tokens)
        }
        if len(default_diagnostics) > 16:
            preferred = {
                column
                for column in numeric
                if self._column_matches(
                    column,
                    ("duration", "depth", "impact", "radius", "snr", "period", "teff", "logg", "metal", "mass", "var", "noise", "rms"),
                )
                and not self._looks_like_identifier(column)
                and not self._column_matches(column, uncertainty_tokens)
            }
            default_diagnostics = preferred or set(numeric[:16])
        self._populate_study_column_list(
            self.classification_diagnostics_list,
            numeric,
            default_diagnostics,
        )
        self._populate_study_column_list(self.classification_controls_list, numeric)
        self._populate_study_column_list(self.classification_family_a_list, numeric)
        self._populate_study_column_list(self.classification_family_b_list, numeric)
        self._populate_study_column_list(self.classification_family_c_list, numeric)
        self.refresh_classification_group_values()
        self.suggest_classification_feature_families()
        self.update_study_mode()
        self.latest_classification_study = None
        self.classification_result_box.clear()
        self.classification_result_hint.setText("Completed results open in the right-side Study results view.")

    def refresh_classification_group_values(self, *_args: object) -> None:
        if self.df is None:
            return
        classification_col = self.classification_col_combo.currentText()
        if not classification_col or classification_col not in self.df.columns:
            return
        values = [
            str(value) if not pd.isna(value) else "(blank)"
            for value in pd.unique(self.df[classification_col])
        ]
        values = sorted(dict.fromkeys(values), key=str.casefold)
        previous_a = self.classification_group_a_combo.currentText()
        previous_b = self.classification_group_b_combo.currentText()
        for combo in (self.classification_group_a_combo, self.classification_group_b_combo):
            combo.blockSignals(True)
            combo.clear()
            combo.addItems(values)
            combo.blockSignals(False)
        preferred_a = next((value for value in values if value.upper() == "CP"), previous_a)
        preferred_b = next((value for value in values if value.upper() == "FP"), previous_b)
        if preferred_a in values:
            self.classification_group_a_combo.setCurrentText(preferred_a)
        if preferred_b in values:
            self.classification_group_b_combo.setCurrentText(preferred_b)
        elif len(values) > 1:
            self.classification_group_b_combo.setCurrentIndex(1)

    def toggle_all_classification_diagnostics(self) -> None:
        list_widget = self.classification_diagnostics_list
        all_checked = list_widget.count() > 0 and all(
            list_widget.item(row).checkState() == Qt.CheckState.Checked
            for row in range(list_widget.count())
        )
        for row in range(list_widget.count()):
            list_widget.item(row).setCheckState(
                Qt.CheckState.Unchecked if all_checked else Qt.CheckState.Checked
            )
        self.classification_select_all_button.setText(
            "Select all diagnostics" if all_checked else "Clear diagnostics"
        )

    def suggest_classification_feature_families(self) -> None:
        if self.df is None:
            return
        numeric = numeric_columns(self.df)
        geometry_keywords = (
            "duration", "depth", "impact", "period", "orbper", "transit", "snr", "rp_", "pl_rad", "odd", "even", "shape"
        )
        host_keywords = (
            "st_", "stellar", "teff", "logg", "metal", "feh", "mass", "radius", "density", "temperature"
        )
        variability_keywords = (
            "variab", "rms", "scatter", "noise", "rotation", "activity", "cdpp", "flux", "amplitude"
        )
        uncertainty_tokens = ("err", "error", "uncert", "sigma", "limit", "lim")
        eligible = [
            column
            for column in numeric
            if not self._column_matches(column, uncertainty_tokens)
            and not self._looks_like_identifier(column)
        ]
        variability = {column for column in eligible if self._column_matches(column, variability_keywords)}
        host = {
            column
            for column in eligible
            if self._column_matches(column, host_keywords) and column not in variability
        }
        geometry = {
            column
            for column in eligible
            if self._column_matches(column, geometry_keywords) and column not in host and column not in variability
        }
        period_col = self.classification_period_combo.currentText()
        if period_col:
            geometry.add(period_col)
        preferred_controls = [
            column
            for column in numeric
            if column in host
            and self._column_matches(column, ("rad", "radius", "teff", "logg", "metal", "feh", "mass"))
            and column != period_col
        ][:6]
        self._populate_study_column_list(
            self.classification_controls_list,
            numeric,
            set(preferred_controls),
        )
        self._populate_study_column_list(self.classification_family_a_list, numeric, geometry)
        self._populate_study_column_list(self.classification_family_b_list, numeric, host)
        self._populate_study_column_list(self.classification_family_c_list, numeric, variability)

    def update_study_mode(self, *_args: object) -> None:
        if hasattr(self, "classification_advanced_container"):
            self.classification_advanced_container.setVisible(False)
        self.advanced_classification_check.setChecked(False)
        self.run_classification_study_button.setText("Run all comparison tests")
        token_a = str(self.study_series_a_combo.currentData() or "")
        token_b = str(self.study_series_b_combo.currentData() or "")
        can_compare = bool(self.df is not None and token_a and token_b and token_a != token_b)
        self.run_classification_study_button.setEnabled(can_compare and self._classification_worker_thread is None)
        if self.df is not None and not can_compare:
            self.classification_result_hint.setText("Choose two different visible series to continue.")

    def swap_study_series(self) -> None:
        token_a = self.study_series_a_combo.currentData()
        token_b = self.study_series_b_combo.currentData()
        index_a = self.study_series_a_combo.findData(token_b)
        index_b = self.study_series_b_combo.findData(token_a)
        if index_a < 0 or index_b < 0:
            return
        self.study_series_a_combo.blockSignals(True)
        self.study_series_b_combo.blockSignals(True)
        try:
            self.study_series_a_combo.setCurrentIndex(index_a)
            self.study_series_b_combo.setCurrentIndex(index_b)
        finally:
            self.study_series_a_combo.blockSignals(False)
            self.study_series_b_combo.blockSignals(False)
        self.classification_result_hint.setText("Series order swapped. Run the tests to refresh the comparison.")
        self.update_study_mode()

    def run_classification_study(self) -> None:
        if self.df is None or self._classification_worker_thread is not None:
            return
        token_a = str(self.study_series_a_combo.currentData() or "")
        token_b = str(self.study_series_b_combo.currentData() or "")
        if not token_a or not token_b or token_a == token_b:
            QMessageBox.information(self, "Choose two series", "Choose Series A and Series B as two different visible graph series.")
            return
        spec = self.make_spec()
        if spec is None:
            return
        y_a, group_a = self._parse_series_selection(token_a)
        y_b, group_b = self._parse_series_selection(token_b)
        series_a = self._filtered_series_xy(spec, y_a, group_a)
        series_b = self._filtered_series_xy(spec, y_b, group_b)
        baseline_a, baseline_b, baseline_note = self._shared_selected_fit_baseline(spec, series_a, series_b)
        residual_baseline = baseline_note if baseline_a is not None and baseline_b is not None else "shared linear trend"
        paired_a = None
        paired_b = None
        if self.paired_data_check.isChecked():
            matched_a = series_a[[COMBINED_ROW_LABEL_COL, COMBINED_Y_COL]].rename(
                columns={COMBINED_ROW_LABEL_COL: "row_label", COMBINED_Y_COL: "y_a"}
            )
            matched_b = series_b[[COMBINED_ROW_LABEL_COL, COMBINED_Y_COL]].rename(
                columns={COMBINED_ROW_LABEL_COL: "row_label", COMBINED_Y_COL: "y_b"}
            )
            matched = matched_a.merge(matched_b, on="row_label", how="inner")
            paired_a = matched["y_a"].to_numpy(dtype=float)
            paired_b = matched["y_b"].to_numpy(dtype=float)
        settings = {
            "_study_mode": "series",
            "series_a_values": series_a[COMBINED_Y_COL].to_numpy(dtype=float),
            "series_b_values": series_b[COMBINED_Y_COL].to_numpy(dtype=float),
            "series_a": self.study_series_a_combo.currentText(),
            "series_b": self.study_series_b_combo.currentText(),
            "x_a_values": series_a[COMBINED_X_COL].to_numpy(dtype=float),
            "x_b_values": series_b[COMBINED_X_COL].to_numpy(dtype=float),
            "baseline_a_values": baseline_a,
            "baseline_b_values": baseline_b,
            "residual_baseline": residual_baseline,
            "paired_a_values": paired_a,
            "paired_b_values": paired_b,
        }
        working_message = "Comparing Series A and Series B..."
        busy_message = "Comparing selected series..."
        self.run_classification_study_button.setEnabled(False)
        self.classification_result_box.setPlainText(working_message)
        self.classification_result_hint.setText(f"{working_message} This runs in the background.")
        self.begin_busy(busy_message)
        thread = QThread(self)
        self._track_background_thread(thread)
        worker = ClassificationStudyWorker(self.df.copy(), settings)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._finish_classification_study, Qt.ConnectionType.QueuedConnection)
        worker.failed.connect(self._fail_classification_study, Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_classification_worker)
        self._classification_worker_thread = thread
        self._classification_worker = worker
        thread.start()

    def _clear_classification_worker(self) -> None:
        self._classification_worker_thread = None
        self._classification_worker = None
        self.update_study_mode()

    @Slot(object)
    def _finish_classification_study(self, result: object) -> None:
        self.latest_classification_study = result
        if hasattr(result, "series_a") and hasattr(result, "series_b"):
            self._render_series_distribution_study(result)
        else:
            self._render_classification_study(result)
        self._show_workspace_panel(self.study_results_dock)
        self.classification_result_hint.setText("Comparison completed. Results are open on the right and included in Export stat data.")
        self.update_study_mode()
        self.status_label.setText("Distribution study completed.")
        self.end_busy()

    @Slot(object)
    def _fail_classification_study(self, exc: object) -> None:
        error = exc if isinstance(exc, Exception) else Exception(str(exc))
        messages = self._friendly_exception_messages(error)
        self.classification_result_box.setPlainText("Could not complete the distribution study.\n\n" + "\n".join(messages))
        self._show_workspace_panel(self.study_results_dock)
        self.classification_result_hint.setText("The study could not be completed. See the right-side result view for details.")
        self.update_study_mode()
        self.end_busy()

    def _render_series_distribution_study(self, result: object) -> None:
        is_dark = getattr(self, "_is_dark_mode", False)
        text = "#d9e1ea" if is_dark else "#182230"
        muted = "#aeb9c6" if is_dark else "#607082"
        border = "#344153" if is_dark else "#d8e0e8"
        surface = "#17212b" if is_dark else "#ffffff"
        header = "#1f3b55" if is_dark else "#eaf4fd"
        blue_bg = "#173149" if is_dark else "#e8f3fd"
        blue_text = "#8dcbff" if is_dark else "#0e5b9f"
        amber_bg = "#3b301c" if is_dark else "#fff4d8"
        amber_text = "#ffd27a" if is_dark else "#7a5200"

        def fmt(value: object) -> str:
            if value is None:
                return "n/a"
            try:
                return f"{float(value):.5g}" if np.isfinite(float(value)) else "n/a"
            except (TypeError, ValueError):
                return html.escape(str(value))

        def is_significant(value: object) -> bool:
            try:
                return bool(np.isfinite(float(value)) and float(value) < 0.05)
            except (TypeError, ValueError):
                return False

        def p_value(value: object) -> str:
            if value is None:
                return "<span class='pill neutral'>not available</span>"
            state = "evidence" if is_significant(value) else "neutral"
            return f"<span class='pill {state}'>p = {fmt(value)}</span>"

        raw_values = (result.welch_p, result.mann_whitney_p, result.ks_p)
        raw_available = sum(value is not None for value in raw_values)
        raw_signals = sum(is_significant(value) for value in raw_values)
        residual_values = (result.residual_welch_p, result.residual_mann_whitney_p)
        residual_available = sum(value is not None for value in residual_values)
        residual_signals = sum(is_significant(value) for value in residual_values)

        if residual_available == 2 and residual_signals == 2:
            conclusion = "The two series remain different after accounting for x."
            conclusion_detail = "Both X-adjusted residual tests detect a difference at p < 0.05."
            conclusion_state = "evidence"
        elif residual_signals == 1:
            conclusion = "The X-adjusted evidence is mixed."
            conclusion_detail = "One residual test detects a difference and the other does not. Inspect the plot and effect size before drawing a conclusion."
            conclusion_state = "mixed"
        elif raw_signals >= 2:
            conclusion = "The raw y-values differ, but x may explain some of that difference."
            conclusion_detail = (
                "Most raw-value tests detect a difference, while the X-adjusted tests do not."
                if residual_available
                else "Most raw-value tests detect a difference; an X-adjusted result was not available."
            )
            conclusion_state = "mixed"
        elif raw_signals == 1:
            conclusion = "The comparison is mixed."
            conclusion_detail = "Only one raw-value test detects a difference at p < 0.05."
            conclusion_state = "mixed"
        elif raw_available:
            conclusion = "No clear difference was detected between these series."
            conclusion_detail = "None of the available raw-value tests reached p < 0.05. This is not proof that the series are identical."
            conclusion_state = "neutral"
        else:
            conclusion = "There is not enough usable data for a comparison."
            conclusion_detail = "Check that both visible series contain at least two finite y-values."
            conclusion_state = "neutral"

        effect = result.rank_biserial
        if effect is None:
            effect_reading = "Not enough finite values for an effect estimate."
        else:
            magnitude = abs(effect)
            strength = "very small" if magnitude < 0.10 else "small" if magnitude < 0.30 else "moderate" if magnitude < 0.50 else "large"
            higher = result.series_a if effect > 0 else result.series_b
            effect_reading = f"{strength.capitalize()} separation; {html.escape(higher)} tends to have higher values."
        standardized_effect = result.hedges_g
        if standardized_effect is None:
            standardized_effect_reading = "Not available when the pooled spread is zero or data are insufficient."
        else:
            magnitude = abs(standardized_effect)
            strength = "very small" if magnitude < 0.20 else "small" if magnitude < 0.50 else "moderate" if magnitude < 0.80 else "large"
            higher = result.series_a if standardized_effect > 0 else result.series_b
            standardized_effect_reading = f"{strength.capitalize()} standardized mean difference; {html.escape(higher)} is higher."
        welch_reading = "Not enough data for an average comparison."
        if result.welch_p is not None:
            welch_reading = "The average y-values differ." if result.welch_p < 0.05 else "No clear average difference was detected."
        ks_reading = "Not enough data for a distribution-shape comparison."
        if result.ks_p is not None:
            ks_reading = "The overall distributions differ." if result.ks_p < 0.05 else "No clear overall distribution difference was detected."
        residual_reading = "Not enough X-Y data for the residual comparison."
        if result.residual_welch_p is not None:
            residual_reading = (
                "The series differ after accounting for x."
                if result.residual_welch_p < 0.05
                else "No clear average residual difference was detected after accounting for x."
            )
        paired_reading = "Matched-row testing was not run."
        if result.paired_count:
            if result.paired_p is None:
                paired_reading = "Not enough matched rows for a paired p-value."
            else:
                paired_reading = (
                    "Matched points differ consistently at p < 0.05."
                    if result.paired_p < 0.05
                    else "Matched points do not show a clear difference at p < 0.05."
                )
        paired_card = ""
        if result.paired_count:
            paired_card = f"""
            <div class="card"><h3>Matched rows</h3>
              <div class="question">Question: when rows intentionally correspond, is the within-row difference consistent?</div>
              <table>
                <tr><td>Matched rows</td><td class="value">{result.paired_count}</td></tr>
                <tr><td>Mean A - B difference</td><td class="value">{fmt(result.paired_mean_difference)}</td></tr>
                <tr><td>Paired t-test</td><td>{p_value(result.paired_p)}</td></tr>
                <tr><td>Sign test</td><td>{p_value(result.paired_sign_p)}</td></tr>
                <tr><td>Reading</td><td>{paired_reading}</td></tr>
              </table>
            </div>
            """
        notes = "".join(f"<li>{html.escape(note)}</li>" for note in result.notes)
        self.classification_result_box.setHtml(
            f"""
            <style>
              body {{ color: {text}; font-family: Segoe UI, Arial, sans-serif; font-size: 10.5pt; }}
              .hero, .answer, .card {{ border: 1px solid {border}; background: {surface}; padding: 14px; margin-bottom: 12px; border-radius: 6px; }}
              .hero {{ background: {header}; }}
              .answer.evidence {{ background: {blue_bg}; color: {blue_text}; }}
              .answer.mixed {{ background: {amber_bg}; color: {amber_text}; }}
              h2, h3 {{ margin: 0 0 7px 0; }}
              .muted {{ color: {muted}; }}
              .question {{ color: {muted}; margin-bottom: 9px; }}
              table {{ width: 100%; border-collapse: collapse; }}
              th {{ text-align: left; color: {muted}; border-bottom: 1px solid {border}; padding: 7px 5px; }}
              td {{ border-bottom: 1px solid {border}; padding: 8px 5px; vertical-align: top; }}
              td:first-child {{ color: {muted}; width: 38%; }}
              .value {{ font-weight: 700; }}
              .pill {{ display: inline-block; border-radius: 4px; padding: 3px 7px; font-weight: 700; }}
              .pill.evidence {{ background: {blue_bg}; color: {blue_text}; }}
              .pill.neutral {{ background: {header}; color: {text}; }}
            </style>
            <div class="hero">
              <h2>{html.escape(result.series_a)} versus {html.escape(result.series_b)}</h2>
              <div class="muted">Only these two visible X-Y series were included</div>
            </div>
            <div class="answer {conclusion_state}">
              <h2>{html.escape(conclusion)}</h2>
              <div>{html.escape(conclusion_detail)}</div>
            </div>
            <div class="card"><h3>Samples</h3>
              <table><tr><th>Series</th><th>Finite y-values</th><th>Mean</th><th>Median</th></tr>
              <tr><td><b>{html.escape(result.series_a)}</b></td><td>{result.count_a}</td><td>{fmt(result.mean_a)}</td><td>{fmt(result.median_a)}</td></tr>
              <tr><td><b>{html.escape(result.series_b)}</b></td><td>{result.count_b}</td><td>{fmt(result.mean_b)}</td><td>{fmt(result.median_b)}</td></tr></table>
            </div>
            <div class="card"><h3>Average y-values</h3>
              <div class="question">Question: are the two average y-values different? Welch's test does not assume equal variance.</div>
              <table>
                <tr><td>Mean A - B</td><td class="value">{fmt(result.mean_difference)}</td></tr>
                <tr><td>95% confidence interval</td><td>{fmt(result.mean_difference_ci_low)} to {fmt(result.mean_difference_ci_high)}</td></tr>
                <tr><td>Hedges' g</td><td class="value">{fmt(result.hedges_g)}</td></tr>
                <tr><td>Standardized effect</td><td>{standardized_effect_reading}</td></tr>
                <tr><td>Welch t statistic</td><td>{fmt(result.welch_t_statistic)}</td></tr>
                <tr><td>Evidence</td><td>{p_value(result.welch_p)}</td></tr>
                <tr><td>Reading</td><td>{welch_reading}</td></tr>
              </table>
            </div>
            <div class="card"><h3>Typical rank and effect size</h3>
              <div class="question">Question: does one series generally contain higher values, without relying on normal distributions?</div>
              <table>
                <tr><td>Mann-Whitney evidence</td><td>{p_value(result.mann_whitney_p)}</td></tr>
                <tr><td>Rank-biserial effect</td><td class="value">{fmt(effect)}</td></tr>
                <tr><td>Reading</td><td>{effect_reading}</td></tr>
              </table>
            </div>
            <div class="card"><h3>Overall distribution</h3>
              <div class="question">Question: do the series differ anywhere in location, spread, or shape?</div>
              <table>
                <tr><td>KS statistic</td><td class="value">{fmt(result.ks_statistic)}</td></tr>
                <tr><td>Evidence</td><td>{p_value(result.ks_p)}</td></tr>
                <tr><td>Reading</td><td>{ks_reading}</td></tr>
              </table>
            </div>
            <div class="card"><h3>Difference after accounting for x</h3>
              <div class="question">Question: are the series still different after subtracting their shared relationship with x?</div>
              <table>
                <tr><td>Baseline</td><td>{html.escape(str(result.residual_baseline))}</td></tr>
                <tr><td>Mean residual A / B</td><td>{fmt(result.residual_mean_a)} / {fmt(result.residual_mean_b)}</td></tr>
                <tr><td>Mean residual A - B</td><td class="value">{fmt(result.residual_mean_difference)}</td></tr>
                <tr><td>Residual average test</td><td>{p_value(result.residual_welch_p)}</td></tr>
                <tr><td>Residual rank test</td><td>{p_value(result.residual_mann_whitney_p)}</td></tr>
                <tr><td>Reading</td><td>{residual_reading}</td></tr>
              </table>
            </div>
            {paired_card}
            <div class="card"><h3>Read this carefully</h3><ul>{notes}</ul><p class="muted">A small p-value is evidence against a specific no-difference model. It does not measure scientific importance, prove causation, or show that every point differs.</p></div>
            """
        )

    def _render_classification_study(self, result: object) -> None:
        is_dark = getattr(self, "_is_dark_mode", False)
        text = "#d9e1ea" if is_dark else "#182230"
        muted = "#aeb9c6" if is_dark else "#607082"
        border = "#344153" if is_dark else "#d8e0e8"
        surface = "#17212b" if is_dark else "#ffffff"
        header = "#1f3b55" if is_dark else "#eaf4fd"

        def fmt(value: object, digits: int = 4) -> str:
            if value is None:
                return "n/a"
            try:
                if not np.isfinite(float(value)):
                    return "n/a"
                return f"{float(value):.{digits}g}"
            except (TypeError, ValueError):
                return html.escape(str(value))

        def effect_reading(effect: float | None, q_value: float | None) -> str:
            if effect is None:
                return "not enough data"
            magnitude = abs(effect)
            strength = "very small" if magnitude < 0.10 else "small" if magnitude < 0.30 else "moderate" if magnitude < 0.50 else "large"
            direction = result.group_a if effect > 0 else result.group_b
            corrected = "survives correction" if q_value is not None and q_value < 0.05 else "not clear after correction"
            return f"{strength}; {html.escape(direction)} higher; {corrected}"

        distribution_rows = []
        for item in result.distributions:
            distribution_rows.append(
                "<tr>"
                f"<td><b>{html.escape(item.diagnostic)}</b></td>"
                f"<td>{item.count_a} / {item.count_b}</td>"
                f"<td>{fmt(item.median_a)} / {fmt(item.median_b)}</td>"
                f"<td>{fmt(item.rank_biserial)}</td>"
                f"<td>{fmt(item.mann_whitney_q)}</td>"
                f"<td>{fmt(item.ks_q)}</td>"
                f"<td>{effect_reading(item.rank_biserial, item.mann_whitney_q)}</td>"
                "</tr>"
            )

        adjusted_rows = []
        for item in result.adjusted:
            direction = "not estimable"
            if item.standardized_group_coefficient is not None:
                direction = (
                    f"{html.escape(result.group_a)} higher after controls"
                    if item.standardized_group_coefficient > 0
                    else f"{html.escape(result.group_b)} higher after controls"
                )
                if item.q_value is None or item.q_value >= 0.05:
                    direction += "; not clear after correction"
            adjusted_rows.append(
                "<tr>"
                f"<td><b>{html.escape(item.diagnostic)}</b></td>"
                f"<td>{item.count}</td>"
                f"<td>{fmt(item.standardized_group_coefficient)}</td>"
                f"<td>{fmt(item.q_value)}</td>"
                f"<td>{fmt(item.adjusted_r_squared)}</td>"
                f"<td>{html.escape(', '.join(item.controls) or 'classification only')}</td>"
                f"<td>{direction}</td>"
                "</tr>"
            )

        model_rows = []
        previous = None
        for item in result.models:
            change = "first model"
            if previous is not None and item.log_loss is not None and previous.log_loss is not None:
                log_change = previous.log_loss - item.log_loss
                pr_change = None if item.pr_auc is None or previous.pr_auc is None else item.pr_auc - previous.pr_auc
                change = f"Δ log loss {log_change:+.3g}; Δ PR AUC {fmt(pr_change, 3)}"
            coefficients = ", ".join(f"{name} {value:+.2f}" for name, value in item.top_coefficients) or "unavailable"
            model_rows.append(
                "<tr>"
                f"<td><b>{html.escape(item.model_name)}</b><br><span class='muted'>{len(item.features)} features</span></td>"
                f"<td>{item.count} / {item.folds}</td>"
                f"<td>{fmt(item.log_loss)}</td>"
                f"<td>{fmt(item.brier_score)}</td>"
                f"<td>{fmt(item.pr_auc)}<br><span class='muted'>baseline {fmt(item.positive_rate)}</span></td>"
                f"<td>{fmt(item.roc_auc)}</td>"
                f"<td>{change}</td>"
                f"<td>{html.escape(coefficients)}</td>"
                "</tr>"
            )
            previous = item

        notes = "".join(f"<li>{html.escape(note)}</li>" for note in result.notes)
        html_text = f"""
        <style>
            body {{ color: {text}; font-family: Segoe UI, Arial, sans-serif; font-size: 9.5pt; }}
            .hero, .section {{ border: 1px solid {border}; background: {surface}; padding: 10px; margin-bottom: 10px; }}
            .hero {{ background: {header}; }}
            h2, h3 {{ margin: 0 0 6px 0; }}
            .muted {{ color: {muted}; }}
            table {{ width: 100%; border-collapse: collapse; }}
            th {{ text-align: left; color: {muted}; border-bottom: 1px solid {border}; padding: 5px 4px; }}
            td {{ vertical-align: top; border-bottom: 1px solid {border}; padding: 5px 4px; }}
        </style>
        <div class="hero">
          <h2>{html.escape(result.group_a)} versus {html.escape(result.group_b)}</h2>
          <div class="muted">Classification column: {html.escape(result.classification_column)}</div>
        </div>
        <div class="section"><h3>Level 1 · Distribution comparison</h3>
          <table><tr><th>Diagnostic</th><th>n A / B</th><th>Median A / B</th><th>Rank effect</th><th>MW q</th><th>KS q</th><th>Reading</th></tr>
          {''.join(distribution_rows)}</table>
        </div>
        <div class="section"><h3>Level 2 · Confounder-adjusted regression</h3>
          <table><tr><th>Diagnostic</th><th>n</th><th>Class coefficient</th><th>q</th><th>Adjusted R²</th><th>Controls</th><th>Reading</th></tr>
          {''.join(adjusted_rows)}</table>
        </div>
        <div class="section"><h3>Level 3 · Nested regularized logistic models</h3>
          <table><tr><th>Model</th><th>n / folds</th><th>Log loss</th><th>Brier</th><th>PR AUC</th><th>ROC AUC</th><th>Added value</th><th>Largest coefficients</th></tr>
          {''.join(model_rows) or '<tr><td colspan="8">Select Model A features to run classification.</td></tr>'}</table>
        </div>
        <div class="section"><h3>Important interpretation notes</h3><ul>{notes}</ul></div>
        """
        self.classification_result_box.setHtml(html_text)

    def _set_loaded_dataframe(self, df: object, source_path: str | None) -> None:
        cols = numeric_columns(df)
        if not cols:
            raise ValueError("Choose a table with at least one column of numbers.")
        self.df = df
        self._active_fit_key = None
        self._other_fits = ()
        self.fit_color_overrides.clear()
        self._load_fit_controls(FigureSpec("", ""))
        self.csv_path = source_path
        self._table_formulas = {}
        self._sync_series_errors({})
        self.graph_combo.blockSignals(True)
        self._set_combo_text(self.graph_combo, "Histogram" if len(cols) == 1 else "Scatter")
        self.graph_combo.blockSignals(False)
        self._sync_chart_controls()
        self.histogram_bins.setValue(0)
        self.histogram_percent.setChecked(False)

        for combo in [self.x_combo, self.y_combo, self.yerr_combo, self.group_combo, self.x_calc_col_combo, self.y_calc_col_combo]:
            combo.blockSignals(True)
            combo.clear()
        self.group_values_list.blockSignals(True)
        self.group_values_list.clear()
        self.group_merge_rules_list.clear()
        self.group_label_edit.blockSignals(True)
        self.group_label_edit.clear()
        for widget in [self.x_calc_check, self.y_calc_check, self.x_calc_op_combo, self.y_calc_op_combo, self.x_transform_combo, self.y_transform_combo]:
            widget.blockSignals(True)

        self.x_combo.addItems(cols)
        self.y_combo.addItems(cols)
        self.yerr_combo.addItem("")
        self.yerr_combo.addItems(cols)
        self.group_combo.addItem("")
        self.group_combo.addItems([str(column) for column in self.df.columns])
        self.x_calc_col_combo.addItem("")
        self.x_calc_col_combo.addItems(cols)
        self.y_calc_col_combo.addItem("")
        self.y_calc_col_combo.addItems(cols)

        if len(cols) > 1:
            self.y_combo.setCurrentIndex(1)
        self.x_calc_check.setChecked(False)
        self.y_calc_check.setChecked(False)
        self.x_calc_op_combo.setCurrentText("None")
        self.y_calc_op_combo.setCurrentText("None")
        self.x_transform_combo.setCurrentText("None")
        self.y_transform_combo.setCurrentText("None")

        for combo in [self.x_combo, self.y_combo, self.yerr_combo, self.group_combo, self.x_calc_col_combo, self.y_calc_col_combo]:
            combo.blockSignals(False)
        self.group_values_list.blockSignals(False)
        self.group_label_edit.blockSignals(False)
        for widget in [self.x_calc_check, self.y_calc_check, self.x_calc_op_combo, self.y_calc_op_combo, self.x_transform_combo, self.y_transform_combo]:
            widget.blockSignals(False)
        self.update_axis_calc_visibility(update=False)

        self.populate_x_series_list(cols)
        self.populate_y_series_list(cols)
        self.refresh_group_values(update=False)
        self.populate_analysis_series_combos()

        self.auto_detect_button.setEnabled(True)
        self.export_figure_button.setEnabled(True)
        self.export_code_button.setEnabled(True)
        self.export_stats_button.setEnabled(True)
        self.save_project_button.setEnabled(True)
        self._set_table_actions_enabled(True)
        self.current_outlier_row_labels = []
        self.remove_outliers_button.setEnabled(False)
        self.table_highlight_row_labels.clear()
        self.excluded_fit_rows.clear()
        self.excluded_fit_list.clear()
        self.update_table_selection_actions()
        self.fit_check_history.clear()
        self._last_fit_history_key = None
        self._update_fit_history_box()
        self.populate_data_table()
        self.clear_point_selection()
        self.refresh_data_range()
        self.populate_classification_study_controls()

    def _figure_spec_from_payload(self, spec_data: dict[str, object]) -> FigureSpec:
        allowed = {field.name for field in fields(FigureSpec)}
        cleaned = {key: value for key, value in spec_data.items() if key in allowed}
        for key in [
            "x_cols",
            "y_cols",
            "group_values",
            "selected_outlier_rows",
            "excluded_fit_rows",
            "table_highlight_rows",
            "hidden_series",
        ]:
            if key in cleaned:
                cleaned[key] = tuple(str(value) for value in (cleaned[key] or ()))
        if "group_merge_rules" in cleaned:
            cleaned["group_merge_rules"] = tuple(
                (str(label), tuple(str(value) for value in values))
                for label, values in (cleaned["group_merge_rules"] or ())
            )
        if cleaned.get("other_fits") is not None:
            from figurecheck.core import series_fits
            cleaned["other_fits"] = series_fits.parse(json.dumps(cleaned["other_fits"]))
        if "series_errors" in cleaned:
            cleaned["series_errors"] = tuple((str(y), str(err)) for y, err in (cleaned["series_errors"] or ()))
        if "series_colors" in cleaned:
            cleaned["series_colors"] = tuple(
                (str(series), str(color))
                for series, color in (cleaned["series_colors"] or ())
            )
        return FigureSpec(**cleaned)

    def _project_payload(self) -> dict[str, object]:
        spec = self.make_spec()
        if self.df is None or spec is None:
            raise ValueError("Open a data file before saving settings.")
        row_positions = {str(index): position for position, index in enumerate(self.df.index)}
        spec = replace(spec, excluded_fit_rows=tuple(
            str(row_positions[row]) for row in spec.excluded_fit_rows if row in row_positions
        ))
        from figurecheck.core import series_fits
        serialized = asdict(spec)
        entries = json.loads(series_fits.encode(spec.other_fits))
        for _, _, _, settings in entries:
            if "excluded_fit_rows" in settings:
                settings["excluded_fit_rows"] = [str(row_positions[k]) for k in settings["excluded_fit_rows"]
                                                 if k in row_positions]
        serialized["other_fits"] = entries
        return {
            "file_type": "FigureCheck project",
            "schema_version": 2,
            "app_version": APP_VERSION,
            "build_timestamp": BUILD_TIMESTAMP,
            "saved_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "source_path": self.csv_path,
            "data_csv": self.df.to_csv(index=False),
            "table_formulas": [
                {"row": row_positions[row_label], "column": column, "formula": formula}
                for (row_label, column), formula in self._table_formulas.items()
                if row_label in row_positions and column in self.df.columns
            ],
            "spec": serialized,
            "settings": {
                "workspace_mode": self.workspace_mode,
                "theme": self.theme_combo.currentText(),
                "ui_size": self.ui_size_spin.value(),
                "language": self.language_combo.currentText(),
                "export_format": self.export_format_combo.currentText(),
                "export_dpi": self.export_dpi_spin.value(),
                "jpeg_quality": self.jpeg_quality_spin.value(),
                "stats_series": str(self.stats_series_combo.currentData() or ""),
                "stats_compare_series": str(self.stats_compare_series_combo.currentData() or ""),
                "trend_baseline": self.stats_trend_baseline_combo.currentText(),
                "paired_data": self.paired_data_check.isChecked(),
                "classification_study": {
                    "series_a": str(self.study_series_a_combo.currentData() or ""),
                    "series_b": str(self.study_series_b_combo.currentData() or ""),
                    "advanced": self.advanced_classification_check.isChecked(),
                    "classification_col": self.classification_col_combo.currentText(),
                    "group_a": self.classification_group_a_combo.currentText(),
                    "group_b": self.classification_group_b_combo.currentText(),
                    "period_col": self.classification_period_combo.currentText(),
                    "diagnostics": list(self._checked_study_columns(self.classification_diagnostics_list)),
                    "controls": list(self._checked_study_columns(self.classification_controls_list)),
                    "family_a": list(self._checked_study_columns(self.classification_family_a_list)),
                    "family_b": list(self._checked_study_columns(self.classification_family_b_list)),
                    "family_c": list(self._checked_study_columns(self.classification_family_c_list)),
                },
            },
        }

    def _restore_classification_study_settings(self, saved: object) -> None:
        if not isinstance(saved, dict):
            return
        self._restore_analysis_combo_value(self.study_series_a_combo, str(saved.get("series_a", "")))
        self._restore_analysis_combo_value(self.study_series_b_combo, str(saved.get("series_b", "")))
        self.advanced_classification_check.setChecked(bool(saved.get("advanced", False)))
        self._set_combo_text(self.classification_col_combo, str(saved.get("classification_col", "")))
        self.refresh_classification_group_values()
        self._set_combo_text(self.classification_group_a_combo, str(saved.get("group_a", "")))
        self._set_combo_text(self.classification_group_b_combo, str(saved.get("group_b", "")))
        self._set_combo_text(self.classification_period_combo, str(saved.get("period_col", "")))
        mappings = [
            (self.classification_diagnostics_list, "diagnostics"),
            (self.classification_controls_list, "controls"),
            (self.classification_family_a_list, "family_a"),
            (self.classification_family_b_list, "family_b"),
            (self.classification_family_c_list, "family_c"),
        ]
        for list_widget, key in mappings:
            values = tuple(str(value) for value in saved.get(key, ()))
            self._set_checked_list_values(list_widget, values)
        self.update_study_mode()

    def save_project(self) -> None:
        if self.df is None:
            QMessageBox.information(self, "Save settings and data", "Open a data file before saving a FigureCheck project.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save settings and data",
            self._dialog_start_path("figurecheck_project.figurecheck.json"),
            "FigureCheck project (*.figurecheck.json);;JSON (*.json)",
        )
        if not path:
            return
        project_path = Path(path)
        if not project_path.suffix:
            project_path = project_path.with_suffix(".figurecheck.json")

        try:
            payload = self._project_payload()
            project_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            self.status_label.setText(f"Saved settings and data to {project_path}")
        except Exception as exc:
            self._show_user_error("Could not save settings and data.", self._friendly_exception_messages(exc))

    def import_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import settings and data",
            self._dialog_start_path(),
            "FigureCheck project (*.figurecheck.json *.json);;JSON (*.json)",
        )
        if not path:
            return

        try:
            self.begin_busy("Importing settings and data...")
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
            if payload.get("file_type") != "FigureCheck project" or not payload.get("data_csv"):
                raise ValueError("This file is not a valid FigureCheck project.")

            settings = payload.get("settings", {})
            if isinstance(settings, dict):
                self._set_combo_text(self.theme_combo, str(settings.get("theme", "System")))
                self.ui_size_spin.setValue(int(settings.get("ui_size", 100)))
                self._set_combo_text(self.language_combo, str(settings.get("language", "English")))
                self._set_combo_text(self.export_format_combo, str(settings.get("export_format", "PNG")))
                self.export_dpi_spin.setValue(int(settings.get("export_dpi", 100)))
                self.jpeg_quality_spin.setValue(int(settings.get("jpeg_quality", 95)))
                self.update_export_settings_visibility()

            imported_df = pd.read_csv(StringIO(str(payload["data_csv"])))
            source_path = str(payload.get("source_path") or "") or None
            self._set_loaded_dataframe(imported_df, source_path)
            restored_formulas: dict[tuple[str, str], str] = {}
            for saved_formula in payload.get("table_formulas", []) or []:
                if not isinstance(saved_formula, dict):
                    continue
                try:
                    row_position = int(saved_formula.get("row", -1))
                except (TypeError, ValueError):
                    continue
                column = str(saved_formula.get("column", ""))
                formula = str(saved_formula.get("formula", ""))
                if 0 <= row_position < len(self.df) and column in self.df.columns and formula.startswith("="):
                    restored_formulas[(str(self.df.index[row_position]), column)] = formula
            self._table_formulas = restored_formulas
            self.populate_data_table()
            spec = self._figure_spec_from_payload(payload.get("spec", {}))
            self._apply_auto_result(type("ProjectImportResult", (), {"spec": spec})())

            if isinstance(settings, dict):
                self._restore_analysis_combo_value(self.stats_series_combo, str(settings.get("stats_series", "")))
                self._restore_analysis_combo_value(self.stats_compare_series_combo, str(settings.get("stats_compare_series", "")))
                self._set_combo_text(self.stats_trend_baseline_combo, str(settings.get("trend_baseline", "Linear trend")))
                self.paired_data_check.setChecked(bool(settings.get("paired_data", False)))
                self._restore_classification_study_settings(settings.get("classification_study"))

            restored_mode = (
                str(settings.get("workspace_mode", "Pro"))
                if isinstance(settings, dict)
                else "Pro"
            )
            self.set_workspace_mode(restored_mode, update_status=False)

            self.auto_fill_labels()
            self.update_figure()
            self.status_label.setText(f"Imported settings and data from {Path(path).name}.")
        except Exception as exc:
            self._show_user_error("Could not import settings and data.", self._friendly_exception_messages(exc))
        finally:
            self.end_busy()

    def open_csv(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open data file",
            self._dialog_start_path(),
            "Data files (*.csv *.tsv *.tab *.xlsx);;CSV (*.csv);;TSV (*.tsv *.tab);;Excel (*.xlsx)",
        )
        if not path:
            return

        try:
            self.begin_busy("Loading data file...")
            self._set_loaded_dataframe(load_csv(path), path)
        except Exception as exc:
            self._show_user_error("Could not open the data file.", self._friendly_exception_messages(exc))
            return
        finally:
            self.end_busy()

        self.status_label.setText(
            f"Loaded {Path(path).name}: {len(self.df)} rows, {len(self.df.columns)} columns."
        )

        self.apply_auto_detect()

    def start_blank_table(self) -> None:
        self._set_loaded_dataframe(blank_data_table(), None)
        self.title_edit.setText("Y vs X")
        self.x_label_edit.setText("X")
        self.y_label_edit.setText("Y")
        self._last_auto_x_label = "X"
        self._last_auto_y_label = "Y"
        self.auto_detect_button.setEnabled(False)
        self._show_workspace_panel(self.data_table_dock)
        self.status_label.setText(
            "Blank table ready. Enter X and Y values, then click Update figure from table."
        )
        first_item = self.data_table.item(0, 0)
        if first_item is not None:
            self.data_table.setCurrentItem(first_item)

    def populate_y_series_list(self, cols: list[str]) -> None:
        checked = set(self._checked_y_series())
        primary_y = self.y_combo.currentText()
        excluded_x = set() if self.graph_combo.currentText() in DISTRIBUTIONS else set(self._selected_x_columns())
        self.y_series_list.blockSignals(True)
        self.y_series_list.clear()
        for col in cols:
            if col in excluded_x or col == primary_y:
                continue
            item = QListWidgetItem(col)
            item.setData(Qt.ItemDataRole.UserRole, col)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if col in checked else Qt.CheckState.Unchecked)
            self.y_series_list.addItem(item)
        self.y_series_list.blockSignals(False)

    def populate_x_series_list(self, cols: list[str]) -> None:
        checked = set(self._checked_x_series())
        primary_x = self.x_combo.currentText()
        excluded = {primary_x, self.y_combo.currentText(), self.yerr_combo.currentText(), *self._checked_y_series()}
        self.x_series_list.blockSignals(True)
        self.x_series_list.clear()
        for col in cols:
            if col in excluded:
                continue
            item = QListWidgetItem(col)
            item.setData(Qt.ItemDataRole.UserRole, col)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if col in checked else Qt.CheckState.Unchecked)
            self.x_series_list.addItem(item)
        self.x_series_list.blockSignals(False)

    def _selected_x_columns(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys((self.x_combo.currentText(), *self._checked_x_series())))

    def _visible_y_columns(self) -> tuple[str, ...]:
        return y_series_columns(self.y_combo.currentText(), tuple(self._checked_y_series()), self._analysis_y_col())

    def _base_y_columns(self) -> tuple[str, ...]:
        return y_series_columns(self.y_combo.currentText(), tuple(self._checked_y_series()), None)

    def _visible_plot_series_keys(self) -> tuple[str, ...]:
        y_columns = self._visible_y_columns()
        group_col = self.group_combo.currentText() if hasattr(self, "group_combo") else ""
        if self.df is None or not group_col or group_col not in self.df.columns:
            return y_columns
        groups = []
        for value in pd.unique(self.df[group_col]):
            group = str(value) if not pd.isna(value) else "(blank)"
            group = self._merged_group_name(group)
            groups.append(group)
        groups = list(dict.fromkeys(groups))
        groups = [group for group in groups if group]
        if len(y_columns) == 1:
            return tuple(groups)
        return tuple(f"{y_col}: {group}" for y_col in y_columns for group in groups)

    def _visible_analysis_series_options(self) -> list[tuple[str, str]]:
        hidden_series = set(self._hidden_plot_series())
        y_columns = self._base_y_columns()
        group_col = self.group_combo.currentText() if hasattr(self, "group_combo") else ""
        if self.df is None or not group_col or group_col not in self.df.columns:
            return [
                (self._analysis_series_label(series_col), self._series_selection_token(series_col))
                for series_col in y_columns
                if series_col not in hidden_series
            ]

        groups: list[str] = []
        for value in pd.unique(self.df[group_col]):
            group = str(value) if not pd.isna(value) else "(blank)"
            group = self._merged_group_name(group)
            groups.append(group)
        groups = [group for group in dict.fromkeys(groups) if group]

        options: list[tuple[str, str]] = []
        for series_col in y_columns:
            if series_col in hidden_series:
                continue
            for group in groups:
                display_key = group if len(y_columns) == 1 else f"{series_col}: {group}"
                if display_key in hidden_series:
                    continue
                options.append((display_key, self._series_selection_token(series_col, group)))
        return options

    def _hidden_plot_series(self) -> list[str]:
        hidden: list[str] = []
        if not hasattr(self, "visible_series_list"):
            return hidden
        for row in range(self.visible_series_list.count()):
            item = self.visible_series_list.item(row)
            if item.checkState() == Qt.CheckState.Unchecked:
                hidden.append(str(item.data(Qt.ItemDataRole.UserRole)))
        return hidden

    def populate_visible_series_list(self) -> None:
        if not hasattr(self, "visible_series_list"):
            return
        hidden = set(self._hidden_plot_series())
        series_keys = self._visible_plot_series_keys()
        self.visible_series_list.blockSignals(True)
        self.visible_series_list.clear()
        for series_key in series_keys:
            item = QListWidgetItem(series_key)
            item.setData(Qt.ItemDataRole.UserRole, series_key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked if series_key in hidden else Qt.CheckState.Checked)
            self.visible_series_list.addItem(item)
        self.visible_series_list.blockSignals(False)

    def _analysis_y_col(self) -> str:
        y_col, _group = self._analysis_selection("fit")
        return y_col

    def _analysis_series_label(self, y_col: str) -> str:
        if self.df is None:
            return y_col
        x_col = series_x_column_for_y(self.df, self.x_combo.currentText(), y_col, tuple(self._checked_x_series()))
        return f"{y_col} ({x_col})"

    def _analysis_display_key(self, y_col: str, group: str | None = None) -> str:
        if group is None:
            return y_col
        return group if len(self._base_y_columns()) == 1 else f"{y_col}: {group}"

    def _merged_group_name(self, group: str) -> str:
        for label, values in self._effective_group_merge_rules():
            if group in {str(value) for value in values}:
                return label
        return group

    def _series_selection_token(self, y_col: str, group: str | None = None) -> str:
        if group is None:
            return f"col::{y_col}"
        return f"group::{y_col}::{group}"

    def _parse_series_selection(self, token: object) -> tuple[str, str | None]:
        text = str(token or "")
        if text.startswith("group::"):
            _, y_col, group = text.split("::", 2)
            return y_col, group
        if text.startswith("col::"):
            return text.removeprefix("col::"), None
        return text, None

    def _analysis_selection(self, source: str = "fit") -> tuple[str, str | None]:
        combo = self.fit_series_combo if source == "fit" else self.stats_series_combo
        y_col, group = self._parse_series_selection(combo.currentData())
        visible_tokens = {token for _, token in self._visible_analysis_series_options()}
        if y_col in self._base_y_columns() and self._series_selection_token(y_col, group) in visible_tokens:
            return y_col, group
        return self.y_combo.currentText(), None

    def _stats_series_options(self) -> list[tuple[str, str]]:
        options = [
            (self._analysis_series_label(series_col), self._series_selection_token(series_col))
            for series_col in self._base_y_columns()
        ]
        group_col = self.group_combo.currentText() if hasattr(self, "group_combo") else ""
        if self.df is None or not group_col or group_col not in self.df.columns:
            return options

        groups: list[str] = []
        for value in pd.unique(self.df[group_col]):
            group = str(value) if not pd.isna(value) else "(blank)"
            group = self._merged_group_name(group)
            groups.append(group)
        groups = [group for group in dict.fromkeys(groups) if group]
        for series_col in self._base_y_columns():
            for group in groups:
                options.append((f"{series_col}: {group}", self._series_selection_token(series_col, group)))
        return options

    def _filtered_series_xy(self, spec: FigureSpec, y_col: str, group: str | None) -> object:
        return _clean_series_xy(self.df, spec, y_col, group)

    def _shared_selected_fit_baseline(self, spec: FigureSpec, selected_xy: object, compare_xy: object) -> tuple[object | None, object | None, str | None]:
        if self.stats_trend_baseline_combo.currentText() != "Selected fit model":
            return None, None, None
        if spec.fit_model == "None":
            return None, None, "selected fit model unavailable; Fit model is None"

        selected_x = selected_xy[COMBINED_X_COL].to_numpy(dtype=float)
        selected_y = selected_xy[COMBINED_Y_COL].to_numpy(dtype=float)
        compare_x = compare_xy[COMBINED_X_COL].to_numpy(dtype=float)
        compare_y = compare_xy[COMBINED_Y_COL].to_numpy(dtype=float)
        pooled_x = np.concatenate([selected_x, compare_x])
        pooled_y = np.concatenate([selected_y, compare_y])
        shared_fit = fit_curve(
            pooled_x,
            pooled_y,
            spec.fit_model,
            spec.polynomial_degree,
            spec.spline_boundaries,
            spec.manual_function,
            spec.force_fit_point,
            spec.fit_point_x,
            spec.fit_point_y,
            spec.force_fit_slope,
            spec.fit_slope,
        )
        if shared_fit is None:
            return None, None, f"selected {spec.fit_model} fit unavailable; using linear trend"

        order = np.argsort(pooled_x)
        pooled_baseline = np.empty_like(pooled_y, dtype=float)
        pooled_baseline[order] = np.asarray(shared_fit.y_fit, dtype=float)
        split_at = len(selected_x)
        label = f"shared {spec.fit_model} fit"
        if spec.fit_model in {"Polynomial", "Fourier"}:
            label = f"{label} ({spec.polynomial_degree})"
        return pooled_baseline[:split_at], pooled_baseline[split_at:], label

    def _sync_series_errors(self, saved: dict[str, str] | None = None) -> None:
        columns = [self.yerr_combo.itemText(i) for i in range(self.yerr_combo.count())]
        extras = self._checked_y_series()
        key = (tuple(columns), tuple(extras))
        if saved is None and key == getattr(self, "_error_layout_key", None):
            return
        self._error_layout_key = key
        if saved is None:
            saved = {col: combo.currentText() for col, combo in self.series_error_combos.items()}
        while self.series_error_form.rowCount():
            self.series_error_form.removeRow(0)
        self.series_error_combos.clear()
        for col in extras:
            combo = ButtonComboBox()
            combo.addItems([c for c in columns if c != col])
            combo.setCurrentText(saved.get(col, ""))
            combo.currentTextChanged.connect(self._select_error_bar_plot)
            combo.currentTextChanged.connect(self.update_figure)
            self.series_error_form.addRow("Error bars: " + col, combo)
            self.series_error_combos[col] = combo
            self._set_form_row_visible(self.series_error_form, combo, self.graph_combo.currentText() not in DISTRIBUTIONS)

    def _load_fit_controls(self, spec: FigureSpec) -> None:
        # Block individual change notifications: switch all controls before requesting the next render.
        settings = (
            (self.fit_combo, spec.fit_model), (self.degree_spin, spec.polynomial_degree),
            (self.spline_boundaries_edit, spec.spline_boundaries), (self.manual_function_edit, spec.manual_function),
            (self.force_fit_point_check, spec.force_fit_point), (self.fit_point_x_spin, spec.fit_point_x),
            (self.fit_point_y_spin, spec.fit_point_y), (self.force_fit_slope_check, spec.force_fit_slope),
            (self.fit_slope_spin, spec.fit_slope), (self.show_fit_point_check, spec.show_fit_point),
            (self.fit_label_edit, spec.fit_label),
        )
        for widget, value in settings:
            blocked = widget.blockSignals(True)
            try:
                if widget is self.fit_combo:
                    self._set_combo_text(widget, value)
                elif isinstance(value, bool):
                    widget.setChecked(value)
                elif isinstance(value, str):
                    widget.setText(value)
                else:
                    widget.setValue(value)
            finally:
                widget.blockSignals(blocked)
        self.excluded_fit_rows = set(spec.excluded_fit_rows)
        self._sync_fit_controls()

    def _switch_fit_controls(self) -> None:
        if self.df is None or self.fit_combo.signalsBlocked() or self.fit_series_combo.currentData() is None:
            return
        column, group = self._parse_series_selection(self.fit_series_combo.currentData())
        key = (column, group, self.group_combo.currentText() or None)
        previous = self._active_fit_key
        if key == previous:
            return
        self._active_fit_key = key
        if previous is None:
            return
        from figurecheck.core import series_fits
        current = self.make_spec()
        previous_label = self._analysis_display_key(*previous[:2])
        current = replace(current, fit_color=self.fit_color_overrides.get(previous_label, ""))
        switched = series_fits.select(current, column, group, previous)
        self._other_fits = switched.other_fits
        self._load_fit_controls(switched)
        self.current_fit = None
        self.copy_fit_button.setEnabled(False)
        self.refresh_excluded_fit_list()

    def populate_analysis_series_combos(self) -> None:
        self._sync_series_errors()
        current = self.fit_series_combo.currentData() if hasattr(self, "fit_series_combo") else None
        if current is None:
            current = self._series_selection_token(self.y_combo.currentText())
        options = self._visible_analysis_series_options()
        option_tokens = {token for _, token in options}
        if current not in option_tokens and options:
            current = options[0][1]

        self.fit_series_combo.blockSignals(True)
        self.fit_series_combo.clear()
        for label, token in options:
            self.fit_series_combo.addItem(label, token)
        index = self.fit_series_combo.findData(current)
        self.fit_series_combo.setCurrentIndex(index if index >= 0 else 0)
        self.fit_series_combo.blockSignals(False)
        self._set_form_row_visible(self.fit_form, self.fit_series_combo, self.workspace_mode == "Pro" or len(options) > 1)
        self.add_series_button.setEnabled(self.y_series_list.count() > 0)
        self.add_series_button.setToolTip(
            "Plot another Y column against the same X axis." if self.y_series_list.count()
            else "Add a numeric column in the data table first."
        )

        self.stats_series_combo.blockSignals(True)
        self.stats_series_combo.clear()
        for label, token in options:
            self.stats_series_combo.addItem(label, token)
        index = self.stats_series_combo.findData(current)
        self.stats_series_combo.setCurrentIndex(index if index >= 0 else 0)
        self.stats_series_combo.blockSignals(False)
        self._switch_fit_controls()

        if hasattr(self, "stats_compare_series_combo"):
            self.stats_compare_series_combo.blockSignals(True)
            self.stats_compare_series_combo.clear()
            self.stats_compare_series_combo.addItem("None", "")
            for label, token in options:
                self.stats_compare_series_combo.addItem(label, token)
            self.stats_compare_series_combo.setCurrentIndex(0)
            self.stats_compare_series_combo.blockSignals(False)
        self.populate_distribution_study_series(options)
        self.update_color_controls()

    def populate_distribution_study_series(self, options: list[tuple[str, str]]) -> None:
        if not hasattr(self, "study_series_a_combo"):
            return
        previous_a = self.study_series_a_combo.currentData()
        previous_b = self.study_series_b_combo.currentData()
        tokens = [token for _, token in options]
        for combo in (self.study_series_a_combo, self.study_series_b_combo):
            combo.blockSignals(True)
            combo.clear()
            for label, token in options:
                combo.addItem(label, token)
            combo.blockSignals(False)
        if previous_a in tokens:
            self.study_series_a_combo.setCurrentIndex(tokens.index(previous_a))
        elif options:
            self.study_series_a_combo.setCurrentIndex(0)
        if previous_b in tokens and previous_b != self.study_series_a_combo.currentData():
            self.study_series_b_combo.setCurrentIndex(tokens.index(previous_b))
        elif len(options) > 1:
            self.study_series_b_combo.setCurrentIndex(1)
        elif options:
            self.study_series_b_combo.setCurrentIndex(0)
        self.update_study_mode()

    def _checked_group_values(self) -> list[str]:
        values: list[str] = []
        for row in range(self.group_values_list.count()):
            item = self.group_values_list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                values.append(str(item.data(Qt.ItemDataRole.UserRole)))
        return values

    def _group_merge_rules(self) -> tuple[tuple[str, tuple[str, ...]], ...]:
        rules: list[tuple[str, tuple[str, ...]]] = []
        if not hasattr(self, "group_merge_rules_list"):
            return ()
        for row in range(self.group_merge_rules_list.count()):
            item = self.group_merge_rules_list.item(row)
            data = item.data(Qt.ItemDataRole.UserRole)
            if data:
                label, values = data
                rules.append((str(label), tuple(str(value) for value in values)))
        return tuple(rules)

    def _set_group_merge_rules(self, rules: tuple[tuple[str, tuple[str, ...]], ...]) -> None:
        self.group_merge_rules_list.blockSignals(True)
        self.group_merge_rules_list.clear()
        for label, values in rules:
            clean_values = tuple(dict.fromkeys(str(value) for value in values if str(value)))
            clean_label = str(label).strip()
            if not clean_label or not clean_values:
                continue
            item = QListWidgetItem(f"{clean_label}: {', '.join(clean_values)}")
            item.setData(Qt.ItemDataRole.UserRole, (clean_label, clean_values))
            self.group_merge_rules_list.addItem(item)
        self.group_merge_rules_list.blockSignals(False)

    def _effective_group_merge_rules(self) -> tuple[tuple[str, tuple[str, ...]], ...]:
        rules = list(self._group_merge_rules())
        draft_label = self.group_label_edit.text().strip() if hasattr(self, "group_label_edit") else ""
        draft_values = tuple(self._checked_group_values()) if hasattr(self, "group_values_list") else ()
        if draft_label and draft_values:
            rules.append((draft_label, draft_values))
        return tuple(rules)

    def add_group_merge_rule(self) -> None:
        label = self.group_label_edit.text().strip()
        values = tuple(self._checked_group_values())
        if not label or not values:
            QMessageBox.information(self, "Save merge group", "Enter a merge label and check at least one value.")
            return
        rules = [(rule_label, rule_values) for rule_label, rule_values in self._group_merge_rules() if rule_label != label]
        rules.append((label, values))
        self._set_group_merge_rules(tuple(rules))
        self.group_label_edit.clear()
        for row in range(self.group_values_list.count()):
            self.group_values_list.item(row).setCheckState(Qt.CheckState.Unchecked)
        self.refresh_grouping_options()

    def remove_selected_group_merge_rule(self) -> None:
        selected_rows = {self.group_merge_rules_list.row(item) for item in self.group_merge_rules_list.selectedItems()}
        if not selected_rows:
            return
        rules = [
            rule
            for row, rule in enumerate(self._group_merge_rules())
            if row not in selected_rows
        ]
        self._set_group_merge_rules(tuple(rules))
        self.refresh_grouping_options()

    def refresh_group_values(self, *_args: object, update: bool = True) -> None:
        checked = set(self._checked_group_values()) if hasattr(self, "group_values_list") else set()
        group_col = self.group_combo.currentText() if hasattr(self, "group_combo") else ""
        self.group_values_list.blockSignals(True)
        self.group_values_list.clear()
        if self.df is not None and group_col and group_col in self.df.columns:
            values = [
                str(value) if not pd.isna(value) else "(blank)"
                for value in pd.unique(self.df[group_col])
            ]
            for value in sorted(dict.fromkeys(values)):
                item = QListWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, value)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(Qt.CheckState.Checked if value in checked else Qt.CheckState.Unchecked)
                self.group_values_list.addItem(item)
        self.group_values_list.blockSignals(False)
        self.group_values_list.setEnabled(bool(group_col))
        self.group_label_edit.setEnabled(bool(group_col))
        self.merge_series_controls.setVisible(bool(group_col))
        self.facet_by_group_check.setEnabled(bool(group_col))
        if update:
            self.refresh_grouping_options()

    def refresh_grouping_options(self) -> None:
        self.populate_analysis_series_combos()
        self.refresh_data_range()
        self.update_figure()

    def refresh_analysis_series_options(self) -> None:
        self.populate_analysis_series_combos()
        self.update_figure()

    def refresh_series_options(self) -> None:
        if self.df is not None:
            self.populate_y_series_list(numeric_columns(self.df))
        self.refresh_data_range()
        self.refresh_analysis_series_options()

    def refresh_x_and_analysis_options(self) -> None:
        if self.df is not None:
            self.populate_x_series_list(numeric_columns(self.df))
        self.refresh_data_range()
        self.refresh_analysis_series_options()

    def sync_analysis_series(self, source: str) -> None:
        source_combo = self.fit_series_combo if source == "fit" else self.stats_series_combo
        target_combo = self.stats_series_combo if source == "fit" else self.fit_series_combo
        data = source_combo.currentData()
        if data is not None:
            target_combo.blockSignals(True)
            index = target_combo.findData(data)
            if index >= 0:
                target_combo.setCurrentIndex(index)
            target_combo.blockSignals(False)
            self._switch_fit_controls()
        self.refresh_data_range()
        self.update_figure()

    def refresh_visible_series_options(self) -> None:
        self.populate_analysis_series_combos()
        self.refresh_data_range()
        self.update_figure()

    def _checked_x_series(self) -> list[str]:
        columns: list[str] = []
        for row in range(self.x_series_list.count()):
            item = self.x_series_list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                columns.append(str(item.data(Qt.ItemDataRole.UserRole)))
        return columns

    def _checked_y_series(self) -> list[str]:
        columns: list[str] = []
        for row in range(self.y_series_list.count()):
            item = self.y_series_list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                columns.append(str(item.data(Qt.ItemDataRole.UserRole)))
        return columns

    def _set_table_actions_enabled(self, enabled: bool) -> None:
        for button in [
            self.add_table_row_button,
            self.add_table_column_button,
            self.delete_table_rows_button,
            self.delete_table_columns_button,
            self.rename_table_column_button,
            self.open_table_button,
        ]:
            button.setEnabled(enabled)
        self.update_from_table_button.setEnabled(bool(enabled and self._table_dirty))

    def _refresh_column_controls(self) -> None:
        if self.df is None:
            return

        previous_x = self.x_combo.currentText()
        previous_y = self.y_combo.currentText()
        previous_yerr = self.yerr_combo.currentText()
        previous_group = self.group_combo.currentText()
        previous_group_values = set(self._checked_group_values())
        previous_group_label = self.group_label_edit.text()
        previous_x_calc = self.x_calc_col_combo.currentText()
        previous_y_calc = self.y_calc_col_combo.currentText()
        cols = numeric_columns(self.df)

        for combo in [self.x_combo, self.y_combo, self.yerr_combo, self.group_combo, self.x_calc_col_combo, self.y_calc_col_combo]:
            combo.blockSignals(True)
            combo.clear()

        x_options = list(map(str, self.df.columns)) if self.graph_combo.currentText() in BAR_CHARTS else cols
        self.x_combo.addItems(x_options)
        self.y_combo.addItems(cols)
        self.yerr_combo.addItem("")
        self.yerr_combo.addItems(cols)
        self.group_combo.addItem("")
        self.group_combo.addItems([str(column) for column in self.df.columns])
        self.x_calc_col_combo.addItem("")
        self.x_calc_col_combo.addItems(cols)
        self.y_calc_col_combo.addItem("")
        self.y_calc_col_combo.addItems(cols)

        if previous_x in x_options:
            self.x_combo.setCurrentText(previous_x)
        if previous_y in cols:
            self.y_combo.setCurrentText(previous_y)
        elif len(cols) > 1:
            self.y_combo.setCurrentIndex(1)
        if previous_yerr in cols:
            self.yerr_combo.setCurrentText(previous_yerr)
        if previous_group in [str(column) for column in self.df.columns]:
            self.group_combo.setCurrentText(previous_group)
        self.group_label_edit.setText(previous_group_label)
        if previous_x_calc in cols:
            self.x_calc_col_combo.setCurrentText(previous_x_calc)
        if previous_y_calc in cols:
            self.y_calc_col_combo.setCurrentText(previous_y_calc)

        for combo in [self.x_combo, self.y_combo, self.yerr_combo, self.group_combo, self.x_calc_col_combo, self.y_calc_col_combo]:
            combo.blockSignals(False)

        self.populate_x_series_list(cols)
        self.populate_y_series_list(cols)
        self.refresh_group_values(update=False)
        for row in range(self.group_values_list.count()):
            item = self.group_values_list.item(row)
            if str(item.data(Qt.ItemDataRole.UserRole)) in previous_group_values:
                item.setCheckState(Qt.CheckState.Checked)

    def _update_data_table_dock_title(self) -> None:
        if not hasattr(self, "data_table_dock"):
            return
        language = self.language_combo.currentText() if hasattr(self, "language_combo") else "English"
        title = translate("Data table", language)
        dock_title = f"{title} · {len(self.df)}" if self.df is not None else title
        self.data_table_dock.setWindowTitle(dock_title)
        self.data_table_panel_action.setText(title)

    def _selected_table_row_labels(self) -> list[str]:
        selected_rows = sorted({index.row() for index in self.data_table.selectedIndexes()})
        return [
            str(self._table_row_labels[row])
            for row in selected_rows
            if 0 <= row < len(self._table_row_labels)
        ]

    def update_table_selection_actions(self) -> None:
        has_selected_rows = bool(self._selected_table_row_labels()) if self.df is not None else False
        self.add_table_selection_button.setEnabled(has_selected_rows)
        self.clear_table_selection_button.setEnabled(bool(self.table_highlight_row_labels))

    def add_table_selection_to_graph(self) -> None:
        selected_rows = self._selected_table_row_labels()
        if not selected_rows:
            QMessageBox.information(
                self,
                "No table rows selected",
                "Select one or more cells or rows in the data table first.",
            )
            return
        before = len(self.table_highlight_row_labels)
        self.table_highlight_row_labels.update(selected_rows)
        added = len(self.table_highlight_row_labels) - before
        self.clear_table_selection_button.setEnabled(True)
        self.status_label.setText(
            f"Highlighted {added} new row{'s' if added != 1 else ''} on the graph "
            f"({len(self.table_highlight_row_labels)} total)."
        )
        self.update_figure()

    def clear_table_graph_selection(self) -> None:
        if not self.table_highlight_row_labels:
            return
        self.table_highlight_row_labels.clear()
        self.clear_table_selection_button.setEnabled(False)
        self.status_label.setText("Cleared the graph highlight.")
        self.update_figure()

    def _sync_table_formula_bar(
        self,
        row: int,
        column: int,
        _previous_row: int,
        _previous_column: int,
    ) -> None:
        self._syncing_table_formula = True
        try:
            if row < 0 or column < 0:
                self.table_cell_reference.setText("-")
                self.table_formula_edit.clear()
                self.table_formula_edit.setEnabled(False)
                return
            self.table_cell_reference.setText(
                f"{SpreadsheetTableWidget._column_name(column)}{row + 1}"
            )
            item = self.data_table.item(row, column)
            formula = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
            self.table_formula_edit.setText(
                str(formula) if formula else "" if item is None else item.text()
            )
            self.table_formula_edit.setEnabled(True)
        finally:
            self._syncing_table_formula = False

    def _apply_table_formula_bar(self) -> None:
        if self._syncing_table_formula or not self.table_formula_edit.isEnabled():
            return
        row = self.data_table.currentRow()
        column = self.data_table.currentColumn()
        if row < 0 or column < 0:
            return
        item = self.data_table.item(row, column)
        if item is None:
            item = QTableWidgetItem()
            self.data_table.setItem(row, column, item)
        entered = self.table_formula_edit.text().strip()
        current = item.data(Qt.ItemDataRole.UserRole) or item.text()
        if current != entered:
            item.setData(Qt.ItemDataRole.UserRole, entered if entered.startswith("=") else None)
            item.setText(entered)
            self.mark_table_dirty("Edited the selected spreadsheet cell. Apply changes to update the figure.")

    def _next_table_row_label(self) -> int:
        existing_labels = set(str(label) for label in self.df.index) if self.df is not None else set()
        existing_labels.update(str(label) for label in self._table_row_labels)
        new_index = 0
        while str(new_index) in existing_labels:
            new_index += 1
        return new_index

    def _register_pasted_table_rows(self, count: int) -> None:
        for _ in range(max(0, count)):
            new_index = self._next_table_row_label()
            self._table_row_labels.append(new_index)
        self._renumber_table_rows()
        self.mark_table_dirty("Pasted new spreadsheet rows. Apply changes to update the figure.")

    def _renumber_table_rows(self) -> None:
        for row, source_label in enumerate(self._table_row_labels):
            header = QTableWidgetItem(str(row + 1))
            header.setData(Qt.ItemDataRole.UserRole, source_label)
            header.setToolTip(f"Source row: {source_label}")
            self.data_table.setVerticalHeaderItem(row, header)

    def populate_data_table(self) -> None:
        if self.df is None:
            self.data_table.blockSignals(True)
            self.data_table.clear()
            self.data_table.setRowCount(0)
            self.data_table.setColumnCount(0)
            self._table_row_labels = []
            self._table_source_row_labels = []
            self._table_dirty = False
            self.update_from_table_button.setEnabled(False)
            self.table_edit_status.setText("Saved")
            self.table_cell_reference.setText("-")
            self.table_formula_edit.clear()
            self.table_formula_edit.setEnabled(False)
            self.data_table.blockSignals(False)
            self._update_data_table_dock_title()
            self.update_table_selection_actions()
            return

        preview = self.df.head(300)
        self.data_table.blockSignals(True)
        self.data_table.clear()
        self.data_table.setRowCount(len(preview))
        self.data_table.setColumnCount(len(preview.columns))
        for column_number, column in enumerate(preview.columns):
            header = QTableWidgetItem(str(column))
            header.setData(Qt.ItemDataRole.UserRole, column)
            self.data_table.setHorizontalHeaderItem(column_number, header)
        self._table_row_labels = list(preview.index)
        self._table_source_row_labels = list(preview.index)
        for row_number, index in enumerate(preview.index):
            header = QTableWidgetItem(str(row_number + 1))
            header.setData(Qt.ItemDataRole.UserRole, index)
            header.setToolTip(f"Source row: {index}")
            self.data_table.setVerticalHeaderItem(row_number, header)
        for row_number, (_, row) in enumerate(preview.iterrows()):
            source_label = preview.index[row_number]
            for column_number, (column_name, value) in enumerate(row.items()):
                item = QTableWidgetItem("" if pd.isna(value) else str(value))
                formula = self._table_formulas.get((str(source_label), str(column_name)))
                if formula:
                    item.setData(Qt.ItemDataRole.UserRole, formula)
                    item.setToolTip(f"Formula: {formula}\nCalculated value: {item.text()}")
                    font = item.font()
                    font.setItalic(True)
                    item.setFont(font)
                self.data_table.setItem(row_number, column_number, item)
        self.data_table.resizeColumnsToContents()
        for column in range(self.data_table.columnCount()):
            self.data_table.setColumnWidth(
                column,
                min(260, max(96, self.data_table.columnWidth(column))),
            )
        self._update_data_table_dock_title()
        self._table_dirty = False
        self.update_from_table_button.setEnabled(False)
        self.table_edit_status.setText("Saved")
        self.data_table.blockSignals(False)
        if self.data_table.rowCount() and self.data_table.columnCount():
            self.data_table.setCurrentCell(0, 0)
        self.update_table_selection_actions()

    def mark_table_dirty(self, message: str = "Data table edited. Click Update figure from table to apply changes.") -> None:
        if self.df is None:
            return
        self._table_dirty = True
        self.update_from_table_button.setEnabled(True)
        self.table_edit_status.setText("Unsaved edits")
        self.status_label.setText(message)

    def apply_table_edit(self, item: QTableWidgetItem) -> None:
        if self.df is None or item.row() >= len(self._table_row_labels):
            return
        entered = item.text().strip()
        item.setData(Qt.ItemDataRole.UserRole, entered if entered.startswith("=") else None)
        if item.row() == self.data_table.currentRow() and item.column() == self.data_table.currentColumn():
            self._syncing_table_formula = True
            try:
                self.table_formula_edit.setText(
                    str(item.data(Qt.ItemDataRole.UserRole) or item.text())
                )
            finally:
                self._syncing_table_formula = False
        self.mark_table_dirty()

    def _table_column_names(self) -> list[str]:
        names: list[str] = []
        for column in range(self.data_table.columnCount()):
            header = self.data_table.horizontalHeaderItem(column)
            names.append(header.text().strip() if header and header.text().strip() else f"Column {column + 1}")
        return names

    def update_figure_from_table(self) -> None:
        if self.df is None:
            return
        column_names = self._table_column_names()
        if len(set(column_names)) != len(column_names):
            QMessageBox.warning(self, "Duplicate columns", "Column names must be unique before updating the figure.")
            return

        rows: list[list[object]] = []
        for row in range(self.data_table.rowCount()):
            values: list[object] = []
            for column in range(self.data_table.columnCount()):
                item = self.data_table.item(row, column)
                formula = item.data(Qt.ItemDataRole.UserRole) if item is not None else None
                text = str(formula) if formula else "" if item is None else item.text()
                values.append(np.nan if text == "" else text)
            rows.append(values)

        raw_edited = pd.DataFrame(
            rows,
            columns=column_names,
            index=self._table_row_labels[: len(rows)],
        )
        try:
            formula_result = evaluate_spreadsheet_formulas(raw_edited)
        except ValueError as exc:
            QMessageBox.warning(self, "Formula could not be calculated", str(exc))
            self.status_label.setText("Fix the highlighted spreadsheet formula and apply the table again.")
            return
        edited = normalize_edited_table(
            formula_result.values,
            blank_row_count=max(1, len(rows)),
        )
        visible_formulas = {
            (str(raw_edited.index[row]), str(column_names[column])): formula
            for (row, column), formula in formula_result.formulas.items()
            if raw_edited.index[row] in edited.index
        }

        source_rows = {str(label) for label in self._table_source_row_labels}
        untouched = self.df.loc[~self.df.index.map(str).isin(source_rows)].copy()
        source_to_name: dict[str, str] = {}
        if not untouched.empty:
            preserved = pd.DataFrame(index=untouched.index)
            for column, name in enumerate(column_names):
                header = self.data_table.horizontalHeaderItem(column)
                source = header.data(Qt.ItemDataRole.UserRole) if header else None
                source_to_name[str(source)] = name
                preserved[name] = untouched[source] if source in untouched.columns else np.nan
            self.df = pd.concat([edited, preserved], axis=0)
        else:
            self.df = edited
            for column, name in enumerate(column_names):
                header = self.data_table.horizontalHeaderItem(column)
                source = header.data(Qt.ItemDataRole.UserRole) if header else None
                source_to_name[str(source)] = name
        preserved_formulas = {
            (row_label, source_to_name.get(column_name, column_name)): formula
            for (row_label, column_name), formula in self._table_formulas.items()
            if row_label not in source_rows
            and source_to_name.get(column_name, column_name) in self.df.columns
        }
        self._table_formulas = {**preserved_formulas, **visible_formulas}
        available_rows = {str(index) for index in self.df.index}
        self._table_formulas = {
            key: formula
            for key, formula in self._table_formulas.items()
            if key[0] in available_rows and key[1] in self.df.columns
        }
        self.table_highlight_row_labels.intersection_update(available_rows)
        self._table_dirty = False
        self.update_from_table_button.setEnabled(False)
        self._refresh_column_controls()
        self.populate_data_table()
        self._show_workspace_panel(self.data_table_dock)
        numeric = numeric_columns(self.df)
        self.auto_detect_button.setEnabled(bool(numeric))
        if numeric and self.graph_combo.currentText() not in SUMMARY_CHARTS:
            try:
                result = infer_figure_spec(self.df, self.csv_path)
            except ValueError:
                result = None
            if result and result.spec.graph_type in SUMMARY_CHARTS:
                self._apply_auto_result(result)
        self.status_label.setText(
            f"Updated figure from data table: {len(self.df)} row"
            f"{'s' if len(self.df) != 1 else ''}."
        )
        self.update_figure()

    def add_table_row(self) -> None:
        if self.df is None:
            return
        new_index = self._next_table_row_label()
        row = self.data_table.rowCount()
        self.data_table.insertRow(row)
        self._table_row_labels.append(new_index)
        header = QTableWidgetItem(str(row + 1))
        header.setData(Qt.ItemDataRole.UserRole, new_index)
        header.setToolTip(f"Source row: {new_index}")
        self.data_table.setVerticalHeaderItem(row, header)
        for column in range(self.data_table.columnCount()):
            self.data_table.setItem(row, column, QTableWidgetItem(""))
        self._show_workspace_panel(self.data_table_dock)
        self.mark_table_dirty("Added a blank row. Click Update figure from table to apply changes.")

    def add_table_column(self) -> None:
        if self.df is None:
            return
        name, ok = QInputDialog.getText(self, "Add column", "Column name")
        if not ok or not name.strip():
            return
        column = name.strip()
        if column in self._table_column_names():
            QMessageBox.warning(self, "Column exists", "A column with that name already exists.")
            return
        column_index = self.data_table.columnCount()
        self.data_table.insertColumn(column_index)
        self.data_table.setHorizontalHeaderItem(column_index, QTableWidgetItem(column))
        for row in range(self.data_table.rowCount()):
            self.data_table.setItem(row, column_index, QTableWidgetItem(""))
        self._show_workspace_panel(self.data_table_dock)
        self.mark_table_dirty(f"Added column {column}. Click Update figure from table to apply changes.")

    def delete_selected_table_rows(self) -> None:
        if self.df is None:
            return
        rows = sorted({index.row() for index in self.data_table.selectedIndexes()})
        if not rows:
            QMessageBox.information(self, "No rows selected", "Select rows in the data table first.")
            return
        labels = [self._table_row_labels[row] for row in rows if row < len(self._table_row_labels)]
        if not labels:
            return
        for row in reversed(rows):
            self.data_table.removeRow(row)
            if row < len(self._table_row_labels):
                self._table_row_labels.pop(row)
        self._renumber_table_rows()
        self._show_workspace_panel(self.data_table_dock)
        self.mark_table_dirty(
            f"Deleted {len(labels)} selected row{'s' if len(labels) != 1 else ''}. Click Update figure from table to apply changes."
        )

    def delete_selected_table_columns(self) -> None:
        if self.df is None:
            return
        columns = sorted({index.column() for index in self.data_table.selectedIndexes()})
        if not columns:
            QMessageBox.information(self, "No columns selected", "Select cells in the data table first.")
            return
        table_columns = self._table_column_names()
        column_names = [table_columns[column] for column in columns if column < len(table_columns)]
        if not column_names:
            return
        if len(column_names) >= self.data_table.columnCount():
            QMessageBox.warning(self, "Cannot delete all columns", "Keep at least one column in the data table.")
            return
        for column in reversed(columns):
            self.data_table.removeColumn(column)
        self._show_workspace_panel(self.data_table_dock)
        self.mark_table_dirty(
            f"Deleted {len(column_names)} selected column{'s' if len(column_names) != 1 else ''}. Click Update figure from table to apply changes."
        )

    def rename_selected_table_column(self) -> None:
        if self.df is None:
            return
        columns = sorted({index.column() for index in self.data_table.selectedIndexes()})
        if not columns:
            current_column = self.data_table.currentColumn()
            columns = [current_column] if current_column >= 0 else []
        if not columns or columns[0] >= len(self.df.columns):
            QMessageBox.information(self, "No column selected", "Select a cell in the column you want to rename.")
            return

        table_columns = self._table_column_names()
        old_name = table_columns[columns[0]]
        old_header = self.data_table.horizontalHeaderItem(columns[0])
        source_column = old_header.data(Qt.ItemDataRole.UserRole) if old_header else None
        new_name, ok = QInputDialog.getText(self, "Rename column", "Column name", text=old_name)
        if not ok or not new_name.strip() or new_name.strip() == old_name:
            return
        column = new_name.strip()
        if column in table_columns:
            QMessageBox.warning(self, "Column exists", "A column with that name already exists.")
            return
        header = QTableWidgetItem(column)
        header.setData(Qt.ItemDataRole.UserRole, source_column)
        self.data_table.setHorizontalHeaderItem(columns[0], header)
        self._show_workspace_panel(self.data_table_dock)
        self.mark_table_dirty(f"Renamed column {old_name} to {column}. Click Update figure from table to apply changes.")

    def open_reference_graph(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Open reference graph",
            self._dialog_start_path(),
            "Image files (*.png *.jpg *.jpeg *.bmp);;PNG (*.png)",
        )
        if not path:
            return

        pixmap = QPixmap(path)
        if pixmap.isNull():
            QMessageBox.critical(self, "Could not open image", "This image could not be loaded.")
            return

        self.reference_graph_path = path
        self.reference_pixmap = pixmap
        self._refresh_reference_preview()
        self._show_workspace_panel(self.reference_dock)
        self.status_label.setText(f"Loaded reference graph {Path(path).name}.")

    def _refresh_reference_preview(self) -> None:
        if self.reference_pixmap is None:
            return
        target_size = self.reference_label.size()
        if target_size.width() < 80 or target_size.height() < 80:
            return
        scaled = self.reference_pixmap.scaled(
            target_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.reference_label.setPixmap(scaled)
        self.reference_label.setToolTip(self.reference_graph_path or "")

    def apply_auto_detect(self) -> None:
        if self.df is None:
            return

        try:
            self.begin_busy("Auto-detecting graph setup...")
            result = infer_figure_spec(self.df, self.csv_path)
        except Exception as exc:
            messages = self._friendly_exception_messages(exc)
            self.review_box.setPlainText("Auto-detection could not finish.\n\n" + "\n".join(messages))
            self._show_user_error("Could not auto-detect the graph setup.", messages)
            self.auto_fill_labels()
            self.update_figure()
            return
        finally:
            self.end_busy()

        self._apply_auto_result(result)
        self.populate_x_series_list(numeric_columns(self.df))
        self.populate_y_series_list(numeric_columns(self.df))
        self.populate_analysis_series_combos()
        self.update_figure()

        reason_text = "\n".join(f"- {reason}" for reason in result.reasons)

        self.review_box.setPlainText(
            f"Auto-detected graph setup with confidence {result.confidence:.0%}.\n\n"
            f"{reason_text}\n\n"
            "You can override every field manually."
        )

    def _apply_auto_result(self, result: AutoFigureResult) -> None:
        spec = result.spec

        widgets = [
            self.x_combo,
            self.y_combo,
            self.yerr_combo,
            self.group_combo,
            self.group_label_edit,
            self.x_calc_op_combo,
            self.x_calc_col_combo,
            self.y_calc_op_combo,
            self.y_calc_col_combo,
            self.x_transform_combo,
            self.y_transform_combo,
            self.x_calc_check,
            self.y_calc_check,
            self.graph_combo,
            self.histogram_bins,
            self.histogram_percent,
            self.fit_combo,
            self.outlier_method_combo,
            self.degree_spin,
            self.spline_boundaries_edit,
            self.manual_function_edit,
            self.force_fit_point_check,
            self.fit_point_x_spin,
            self.fit_point_y_spin,
            self.force_fit_slope_check,
            self.fit_slope_spin,
            self.show_fit_point_check,
            self.fit_label_edit,
            self.residuals_check,
            self.log_x_check,
            self.log_y_check,
            self.invert_y_check,
            self.show_sd_band_check,
            self.show_sem_band_check,
            self.show_gradient_bounds_check,
            self.gradient_mode_combo,
            *self.gradient_manual_fields.values(),
            self.highlight_outliers_check,
            self.paired_data_check,
            self.title_edit,
            self.x_label_edit,
            self.y_label_edit,
            self.data_label_edit,
            self.show_legend_check,
            self.show_data_legend_check,
            self.scale_spin,
            self.font_size_spin,
            self.width_spin,
            self.height_spin,
        ]

        for widget in widgets:
            widget.blockSignals(True)

        self._set_combo_text(self.graph_combo, spec.graph_type)
        self.histogram_bins.setValue(spec.histogram_bins)
        self.histogram_percent.setChecked(spec.histogram_percent)
        self._set_chart_x_options(spec.x_col)
        self._set_combo_text(self.x_combo, spec.x_col)
        self._set_combo_text(self.y_combo, spec.y_col)
        if self.df is not None:
            cols = numeric_columns(self.df)
            self.populate_x_series_list(cols)
            self.populate_y_series_list(cols)
        self._set_combo_text(self.yerr_combo, spec.yerr_col or "")
        self._set_combo_text(self.group_combo, spec.group_col or "")
        self.group_label_edit.setText(spec.group_label)
        self._set_group_merge_rules(spec.group_merge_rules)
        self.refresh_group_values(update=False)
        selected_group_values = set(spec.group_values)
        for row in range(self.group_values_list.count()):
            item = self.group_values_list.item(row)
            if str(item.data(Qt.ItemDataRole.UserRole)) in selected_group_values:
                item.setCheckState(Qt.CheckState.Checked)
        self._set_checked_list_values(self.x_series_list, spec.x_cols)
        self._set_checked_list_values(self.y_series_list, spec.y_cols)
        self._sync_series_errors(dict(spec.series_errors))
        self.populate_analysis_series_combos()
        self._restore_analysis_combo_value(
            self.fit_series_combo,
            self._series_selection_token(spec.analysis_y_col or spec.y_col, spec.analysis_group),
        )
        self._set_combo_text(self.x_calc_op_combo, spec.x_calc_op)
        self._set_combo_text(self.x_calc_col_combo, spec.x_calc_col or "")
        self._set_combo_text(self.y_calc_op_combo, spec.y_calc_op)
        self._set_combo_text(self.y_calc_col_combo, spec.y_calc_col or "")
        self._set_combo_text(self.x_transform_combo, spec.x_transform)
        self._set_combo_text(self.y_transform_combo, spec.y_transform)
        self.x_calc_check.setChecked(bool(spec.x_calc_col and spec.x_calc_op != "None"))
        self.y_calc_check.setChecked(bool(spec.y_calc_col and spec.y_calc_op != "None"))
        self._load_fit_controls(spec)
        self._set_combo_text(self.stats_trend_baseline_combo, "Linear trend")
        self._set_combo_text(self.outlier_method_combo, spec.outlier_method)
        self.residuals_check.setChecked(spec.show_residuals)
        self.log_x_check.setChecked(spec.log_x)
        self.log_y_check.setChecked(spec.log_y)
        self.invert_y_check.setChecked(spec.invert_y_axis)
        self.facet_by_group_check.setChecked(spec.facet_by_group)
        self.show_sd_band_check.setChecked(spec.show_standard_deviation_band)
        self.show_sem_band_check.setChecked(spec.show_standard_error_band)
        self.show_gradient_bounds_check.setChecked(spec.show_gradient_bounds)
        self.gradient_mode_combo.setCurrentText(spec.gradient_mode)
        self.gradient_manual_widget.setVisible(spec.gradient_mode == "Manual")
        for key, spin in self.gradient_manual_fields.items():
            spin.setValue(getattr(spec, key) or 0.0)
        self.highlight_outliers_check.setChecked(spec.highlight_outliers)
        self.paired_data_check.setChecked(False)

        self.title_edit.setText(spec.title)
        self.x_label_edit.setText(spec.x_label)
        self.y_label_edit.setText(spec.y_label)
        self.data_label_edit.setText(spec.data_label)
        self.excluded_fit_color = spec.excluded_fit_color
        self.refresh_excluded_fit_list()
        self.show_legend_check.setChecked(spec.show_legend)
        self.show_data_legend_check.setChecked(spec.show_data_legend)
        self.scale_spin.setValue(spec.scale)
        self.font_size_spin.setValue(spec.font_size)
        self.width_spin.setValue(spec.width_px)
        self.height_spin.setValue(spec.height_px)
        self.data_color = spec.data_color
        self.outlier_color = spec.outlier_color
        self.series_colors = dict(spec.series_colors)
        self.table_highlight_row_labels = set(spec.table_highlight_rows)
        self.update_table_selection_actions()
        self._active_fit_key = (*self._analysis_selection("fit"), self.group_combo.currentText() or None)
        if spec.other_fits is None:
            from figurecheck.core import series_fits
            legacy = replace(spec, analysis_y_col=self._active_fit_key[0], analysis_group=self._active_fit_key[1])
            options = (self._parse_series_selection(token) for _, token in self._visible_analysis_series_options())
            spec = series_fits.migrate(legacy, options)
        self._other_fits = spec.other_fits or ()
        self.fit_color_overrides = {self._analysis_display_key(item.column, item.group): color
                                    for item in self._other_fits if (color := dict(item.settings).get("fit_color"))}
        if spec.fit_color:
            self.fit_color_overrides[self._analysis_display_key(*self._active_fit_key[:2])] = spec.fit_color
        self.update_color_controls()
        hidden_series = set(spec.hidden_series)
        self.visible_series_list.blockSignals(True)
        for row in range(self.visible_series_list.count()):
            item = self.visible_series_list.item(row)
            if str(item.data(Qt.ItemDataRole.UserRole)) in hidden_series:
                item.setCheckState(Qt.CheckState.Unchecked)
        self.visible_series_list.blockSignals(False)
        self.populate_analysis_series_combos()

        for widget in widgets:
            widget.blockSignals(False)

        self._sync_chart_controls()
        self.update_axis_calc_visibility()
        self.refresh_data_range(selected_bounds=(spec.x_range_min, spec.x_range_max))
        self._last_auto_x_label = self.x_label_edit.text().strip()
        self._last_auto_y_label = self.y_label_edit.text().strip()
        self._last_chart_title = spec.title if spec.graph_type in SUMMARY_CHARTS else ""

    @staticmethod
    def _set_combo_text(combo: QComboBox, text: str) -> None:
        idx = combo.findText(text)

        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _set_checked_list_values(self, list_widget: QListWidget, values: tuple[str, ...]) -> None:
        selected = set(values)
        list_widget.blockSignals(True)
        for row in range(list_widget.count()):
            item = list_widget.item(row)
            value = str(item.data(Qt.ItemDataRole.UserRole))
            item.setCheckState(Qt.CheckState.Checked if value in selected else Qt.CheckState.Unchecked)
        list_widget.blockSignals(False)

    def _restore_analysis_combo_value(self, combo: QComboBox, token: str) -> None:
        index = combo.findData(token)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _auto_x_axis_label(self) -> str:
        if not self.x_combo.currentText():
            return ""
        return axis_expression_label(
            self.x_combo.currentText(),
            self.x_calc_op_combo.currentText() if self.x_calc_check.isChecked() else "None",
            (self.x_calc_col_combo.currentText() or None) if self.x_calc_check.isChecked() else None,
            self.x_transform_combo.currentText(),
        )

    def _auto_y_axis_label(self) -> str:
        if not self.y_combo.currentText():
            return ""
        return axis_expression_label(
            self.y_combo.currentText(),
            self.y_calc_op_combo.currentText() if self.y_calc_check.isChecked() else "None",
            (self.y_calc_col_combo.currentText() or None) if self.y_calc_check.isChecked() else None,
            self.y_transform_combo.currentText(),
        )

    def auto_fill_labels(self) -> None:
        from figurecheck.core.chart_summary import labels

        kind = self.graph_combo.currentText()
        x_label = self._auto_x_axis_label()
        y_label = self._auto_y_axis_label()
        if kind in SUMMARY_CHARTS:
            title, x_label, y_label = labels(kind, self.x_combo.currentText(),
                                             "Values" if self._checked_y_series() else y_label,
                                             self.histogram_percent.isChecked())
        else:
            title = f"{y_label} vs {x_label}"
        current = self.title_edit.text().strip()
        if not current or current in (getattr(self, "_last_chart_title", ""),
                                      f"{self._last_auto_y_label} vs {self._last_auto_x_label}"):
            self.title_edit.setText(title)
        self._last_chart_title = title
        if self.x_label_edit.text().strip() in ("", self._last_auto_x_label):
            self.x_label_edit.setText(x_label)
            self._last_auto_x_label = x_label
        if self.y_label_edit.text().strip() in ("", self._last_auto_y_label):
            self.y_label_edit.setText(y_label)
            self._last_auto_y_label = y_label

        if self.df is not None:
            self.populate_x_series_list(numeric_columns(self.df))
            self.populate_y_series_list(numeric_columns(self.df))
            self.populate_analysis_series_combos()

    def make_spec(self) -> FigureSpec | None:
        if self.df is None:
            return None

        range_minimum, range_maximum = self.data_range_control.selected_bounds()

        return FigureSpec(
            x_col=self.x_combo.currentText(),
            y_col=self.y_combo.currentText(),
            x_cols=tuple(self._checked_x_series()),
            y_cols=tuple(self._checked_y_series()),
            analysis_y_col=self._analysis_y_col(),
            analysis_group=self._analysis_selection("fit")[1],
            group_col=self.group_combo.currentText() or None,
            group_values=tuple(self._checked_group_values()),
            group_label=self.group_label_edit.text(),
            group_merge_rules=self._group_merge_rules(),
            facet_by_group=self.facet_by_group_check.isChecked(),
            x_calc_op=self.x_calc_op_combo.currentText() if self.x_calc_check.isChecked() else "None",
            x_calc_col=(self.x_calc_col_combo.currentText() or None) if self.x_calc_check.isChecked() else None,
            y_calc_op=self.y_calc_op_combo.currentText() if self.y_calc_check.isChecked() else "None",
            y_calc_col=(self.y_calc_col_combo.currentText() or None) if self.y_calc_check.isChecked() else None,
            x_transform=self.x_transform_combo.currentText(),
            y_transform=self.y_transform_combo.currentText(),
            yerr_col=self.yerr_combo.currentText() or None,
            series_errors=tuple((col, combo.currentText()) for col, combo in self.series_error_combos.items()
                                if combo.currentText()),
            graph_type=self.graph_combo.currentText(),
            histogram_bins=self.histogram_bins.value(),
            histogram_percent=self.histogram_percent.isChecked(),
            fit_model=self.fit_combo.currentText(),
            other_fits=tuple(replace(item, settings=tuple({
                **dict(item.settings), "fit_color": self.fit_color_overrides.get(
                    self._analysis_display_key(item.column, item.group), dict(item.settings).get("fit_color", "")
                ),
            }.items())) for item in self._other_fits),
            polynomial_degree=self.degree_spin.value(),
            spline_boundaries=self.spline_boundaries_edit.text(),
            manual_function=self.manual_function_edit.text(),
            force_fit_point=self.force_fit_point_check.isChecked(),
            fit_point_x=self.fit_point_x_spin.value(),
            fit_point_y=self.fit_point_y_spin.value(),
            force_fit_slope=self.force_fit_slope_check.isChecked(),
            fit_slope=self.fit_slope_spin.value(),
            show_fit_point=self.show_fit_point_check.isChecked(),
            fit_label=self.fit_label_edit.text(),
            show_residuals=self.residuals_check.isChecked(),
            title=self.title_edit.text(),
            x_label=self.x_label_edit.text(),
            y_label=self.y_label_edit.text(),
            data_label=self.data_label_edit.text().strip() or "Data",
            show_legend=self.show_legend_check.isChecked(),
            show_data_legend=self.show_data_legend_check.isChecked(),
            dpi=INTERNAL_DPI,
            scale=self.scale_spin.value(),
            font_size=self.font_size_spin.value(),
            width_px=self.width_spin.value(),
            height_px=self.height_spin.value(),
            log_x=self.log_x_check.isChecked(),
            log_y=self.log_y_check.isChecked(),
            invert_y_axis=self.invert_y_check.isChecked(),
            x_range_min=range_minimum,
            x_range_max=range_maximum,
            show_standard_deviation_band=self.show_sd_band_check.isChecked(),
            show_standard_error_band=self.show_sem_band_check.isChecked(),
            show_gradient_bounds=self.show_gradient_bounds_check.isChecked(),
            gradient_mode=self.gradient_mode_combo.currentText(),
            **{key: spin.value() for key, spin in self.gradient_manual_fields.items()},
            highlight_outliers=self.highlight_outliers_check.isChecked(),
            outlier_method=self.outlier_method_combo.currentText(),
            selected_outlier_rows=tuple(self._selected_outlier_row_labels()),
            excluded_fit_rows=tuple(sorted(self.excluded_fit_rows)),
            excluded_fit_color=self.excluded_fit_color,
            table_highlight_rows=tuple(sorted(self.table_highlight_row_labels)),
            data_color=self.data_color,
            fit_color=self.fit_color_overrides.get(self._analysis_display_key(*self._analysis_selection("fit")), ""),
            series_colors=tuple((series_col, self._series_data_color(series_col)) for series_col in self._visible_plot_series_keys()),
            hidden_series=tuple(self._hidden_plot_series()),
            outlier_color=self.outlier_color,
        )

    def _selected_outlier_row_labels(self) -> list[str]:
        labels: list[str] = []
        for item in self.outlier_list.selectedItems():
            row_label = item.data(Qt.ItemDataRole.UserRole)
            if row_label is not None:
                labels.append(str(row_label))
        return labels

    def _checked_outlier_row_labels(self) -> list[object]:
        labels: list[object] = []
        for row in range(self.outlier_list.count()):
            item = self.outlier_list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                labels.append(item.data(Qt.ItemDataRole.UserRole))
        return labels

    def make_preview_spec(self, spec: FigureSpec) -> FigureSpec:
        available_width = max(self.canvas_container.width() - 40, 640)
        available_height = max(self.canvas_container.height() - 40, 420)
        preview_scale = min(
            1.0,
            available_width / spec.width_px,
            available_height / spec.height_px,
        )

        if preview_scale >= 1.0:
            return spec

        return replace(
            spec,
            width_px=max(320, int(spec.width_px * preview_scale)),
            height_px=max(240, int(spec.height_px * preview_scale)),
            font_size=max(8, int(spec.font_size * preview_scale)),
            scale=max(0.25, spec.scale * preview_scale),
        )

    def _axis_validation_messages(self, spec: FigureSpec) -> list[str]:
        if self.df is None:
            return []
        messages: list[str] = []
        if spec.graph_type not in SUMMARY_CHARTS:
            messages.extend(
                axis_validation_messages(
                    self.df,
                    spec.x_col,
                    spec.x_calc_op,
                    spec.x_calc_col,
                    spec.x_transform,
                    "X axis",
                )
            )
        y_columns = tuple(dict.fromkeys((spec.y_col, *spec.y_cols, spec.analysis_y_col or spec.y_col)))
        for y_col in y_columns:
            messages.extend(
                axis_validation_messages(
                    self.df,
                    y_col,
                    spec.y_calc_op,
                    spec.y_calc_col,
                    spec.y_transform,
                    f"Y axis ({y_col})",
                )
            )
        return messages

    def _show_user_error(self, title: str, messages: list[str]) -> None:
        clean_messages = [message for message in messages if message]
        if not clean_messages:
            clean_messages = ["Something went wrong while updating the figure."]
        body = "\n".join(f"- {message}" for message in clean_messages)
        self.review_box.setPlainText(f"{title}\n\n{body}")
        self.status_label.setText(title)
        self._set_fit_summary(None)

    def _friendly_exception_messages(self, exc: Exception) -> list[str]:
        text = str(exc).strip()
        lowered = text.lower()
        if "divide" in lowered and "zero" in lowered:
            return ["A calculation tried to divide by zero. Check the denominator column or choose another operation."]
        if "array must not contain infs or nans" in lowered or "input contains nan" in lowered:
            return ["The selected calculation produced missing or infinite values. Check division, log, square-root, and empty cells."]
        if text:
            return [text]
        return [exc.__class__.__name__]

    def update_figure(self) -> None:
        if self._figure_update_running:
            self._figure_update_pending = True
            return
        if hasattr(self, "_update_timer"):
            self._update_timer.start(220)
            return
        self._update_figure_now()

    def _update_figure_now(self) -> None:
        try:
            if self._figure_update_running:
                self._figure_update_pending = True
                return
            if self.df is None:
                self.update_overfitting_result(None)
                self.update_statistics_result(None)
                self._set_fit_summary(None)
                return

            spec = self.make_spec()

            if spec is None:
                self.update_overfitting_result(None)
                self.update_statistics_result(None)
                self._set_fit_summary(None)
                return

            validation_messages = self._axis_validation_messages(spec)
            if validation_messages:
                self._show_user_error("Please check the selected calculations.", validation_messages)
                return

            preview_spec = self.make_preview_spec(spec)
            self.status_label.setText("Updating figure...")
            self._start_figure_worker(spec, preview_spec)
        except Exception as exc:
            self._figure_update_running = False
            self._show_user_error("Could not create the figure.", self._friendly_exception_messages(exc))

    def _start_figure_worker(self, spec: FigureSpec, preview_spec: FigureSpec) -> None:
        self._figure_request_id += 1
        request_id = self._figure_request_id
        self._figure_update_running = True
        self._figure_update_pending = False

        worker_df = self.df.copy() if self.df is not None else self.df
        thread = QThread(self)
        self._track_background_thread(thread)
        worker = FigureUpdateWorker(request_id, worker_df, preview_spec)
        self._figure_request_specs[request_id] = spec
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._receive_figure_update, Qt.ConnectionType.QueuedConnection)
        worker.failed.connect(self._fail_figure_update, Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_figure_worker)
        self._figure_worker_thread = thread
        self._figure_worker = worker
        thread.start()

    def _clear_figure_worker(self) -> None:
        self._figure_worker_thread = None
        self._figure_worker = None

    @Slot(int, object, object)
    def _receive_figure_update(self, request_id: int, fig: object, fit: object) -> None:
        spec = self._figure_request_specs.pop(request_id, None)
        if spec is None:
            return
        self._finish_figure_update(request_id, spec, fig, fit)

    def _finish_figure_update(self, request_id: int, spec: FigureSpec, fig: object, fit: object) -> None:
        try:
            if request_id != self._figure_request_id or self._figure_update_pending or self._close_when_idle:
                return

            canvas = FigureCanvas(fig)
            self.current_figure = fig
            self.current_fit = fit
            self.current_spec = spec

            while self.canvas_layout.count():
                item = self.canvas_layout.takeAt(0)
                widget = item.widget()

                if widget:
                    widget.deleteLater()

            self.canvas_layout.addWidget(canvas)
            canvas.draw_idle()
            self._current_canvas = canvas
            self._point_highlight_artist = None
            self._point_annotation = None

            self._set_fit_summary(fit)
            if spec.graph_type not in SUMMARY_CHARTS:
                self._connect_canvas_outlier_picker(canvas)
                if self.current_selected_point is not None:
                    self._draw_selected_point_highlight()

            if fit is not None and fit.r_squared is not None:
                pearson_text = (
                    f" | Pearson r = {fit.pearson_r:.4f}"
                    if fit.pearson_r is not None
                    else ""
                )
                self.status_label.setText(f"Fit: {fit.equation} | R² = {fit.r_squared:.4f}{pearson_text}")

            elif fit is not None:
                self.status_label.setText(f"Fit: {fit.equation}")
            else:
                self.status_label.setText("Figure updated.")
            if not self._figure_update_pending:
                QTimer.singleShot(0, lambda rid=request_id, checked_spec=spec: self._run_post_figure_checks(rid, checked_spec))
        finally:
            self._figure_update_running = False
            if self._figure_update_pending and not self._close_when_idle:
                self._figure_update_pending = False
                self.update_figure()

    def _fail_figure_update(self, request_id: int, exc: object) -> None:
        try:
            self._figure_request_specs.pop(request_id, None)
            if request_id == self._figure_request_id and not self._figure_update_pending:
                error = exc if isinstance(exc, Exception) else Exception(str(exc))
                self._show_user_error("Could not create the figure.", self._friendly_exception_messages(error))
        finally:
            self._figure_update_running = False
            if self._figure_update_pending and not self._close_when_idle:
                self._figure_update_pending = False
                self.update_figure()

    def _run_post_figure_checks(self, request_id: int, spec: FigureSpec) -> None:
        if request_id != self._figure_request_id or self.df is None or self._close_when_idle or self._update_timer.isActive():
            return
        self._start_analysis_worker(request_id, spec)

    def _start_analysis_worker(self, request_id: int, spec: FigureSpec) -> None:
        if request_id != self._figure_request_id or self.df is None:
            return
        analysis_y_col, analysis_group = self._analysis_selection("stats")
        worker_df = self.df.copy()
        thread = QThread(self)
        self._track_background_thread(thread)
        worker = FigureAnalysisWorker(request_id, worker_df, spec, analysis_y_col, analysis_group)
        if self.stats_trend_baseline_combo.currentText() == "Selected fit model":
            worker.fit = self.current_fit
        worker.statistics_ready.connect(self._receive_statistics, Qt.ConnectionType.QueuedConnection)
        self._analysis_request_specs[request_id] = spec
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._receive_analysis_update, Qt.ConnectionType.QueuedConnection)
        worker.failed.connect(self._fail_analysis_update, Qt.ConnectionType.QueuedConnection)
        worker.finished.connect(thread.quit)
        worker.failed.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        worker.failed.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._clear_analysis_worker)
        self._analysis_worker_thread = thread
        self._analysis_worker = worker
        thread.start()

    def _clear_analysis_worker(self) -> None:
        self._analysis_worker_thread = None
        self._analysis_worker = None

    @Slot(int, object, object)
    def _receive_analysis_update(self, request_id: int, findings: object, assessment: object) -> None:
        spec = self._analysis_request_specs.pop(request_id, None)
        if spec is None:
            return
        self._finish_analysis_update(request_id, spec, findings, assessment)

    @Slot(int, object)
    def _receive_statistics(self, request_id: int, statistics: object) -> None:
        spec = self._analysis_request_specs.get(request_id)
        if spec and request_id == self._figure_request_id and not self._update_timer.isActive():
            self.update_statistics_result(spec, statistics)

    def _finish_analysis_update(self, request_id: int, spec: FigureSpec, findings: object, assessment: object) -> None:
        if request_id != self._figure_request_id or self._update_timer.isActive():
            return
        self._render_review_findings(findings)
        if spec.graph_type not in SUMMARY_CHARTS:
            self._apply_overfitting_assessment(spec, assessment)

    def _fail_analysis_update(self, request_id: int, exc: object) -> None:
        self._analysis_request_specs.pop(request_id, None)
        if request_id == self._figure_request_id and not self._update_timer.isActive():
            error = exc if isinstance(exc, Exception) else Exception(str(exc))
            self._show_user_error("Could not finish figure checks.", self._friendly_exception_messages(error))

    def update_overfitting_result(self, spec: FigureSpec | None) -> None:
        self.fit_complexity_note_label.setVisible(
            bool(spec is not None and spec.fit_model in {"Polynomial", "Fourier"} and spec.polynomial_degree > 6)
        )

        if self.df is None or spec is None:
            self._set_overfitting_text(
                "Fit check: open data and choose a polynomial or Fourier fit.",
                "neutral",
            )
            return

        if spec.fit_model not in {"Polynomial", "Fourier"}:
            self._set_overfitting_text(
                "Fit check: available when Fit model is Polynomial or Fourier.",
                "neutral",
            )
            return

        analysis_y_col, analysis_group = self._analysis_selection("stats")
        selected_xy = self._filtered_series_xy(spec, analysis_y_col, analysis_group)

        self.status_label.setText("Running fit check...")
        selected_xy = selected_xy.loc[~selected_xy[COMBINED_ROW_LABEL_COL].astype(str).isin(spec.excluded_fit_rows)]
        QApplication.processEvents()
        assessment = assess_fit_overfitting(
            selected_xy[COMBINED_X_COL].to_numpy(dtype=float),
            selected_xy[COMBINED_Y_COL].to_numpy(dtype=float),
            spec.fit_model,
            spec.polynomial_degree,
            constrained=spec.force_fit_point,
            weighted=spec.fit_model == "Polynomial" and spec.regression_method != "Ordinary",
        )
        self._apply_overfitting_assessment(spec, assessment)

    def _apply_overfitting_assessment(self, spec: FigureSpec, assessment: object) -> None:
        self.fit_complexity_note_label.setVisible(
            bool(spec is not None and spec.fit_model in {"Polynomial", "Fourier"} and spec.polynomial_degree > 6)
        )
        if spec.fit_model not in {"Polynomial", "Fourier"}:
            self._set_overfitting_text(
                "Fit check: available when Fit model is Polynomial or Fourier.",
                "neutral",
            )
            return
        if assessment is None:
            self._set_overfitting_text(
                "Fit check: not enough evidence for this fit.",
                "neutral",
            )
            return

        message, signal_state, history_label = _fit_check_signal_text(assessment)
        reason_text = "; ".join(assessment.reasons[:2]) or "fit complexity looks reasonable"
        self._set_overfitting_text(message, signal_state)
        self._record_fit_check(spec, history_label, assessment.score, reason_text)

    def _record_fit_check(self, spec: FigureSpec, label: str, score: float, reason_text: str) -> None:
        analysis_y_col = spec.analysis_y_col or spec.y_col
        key = (spec.fit_model, spec.polynomial_degree, analysis_y_col, label, int(round(score * 100)))
        if key == self._last_fit_history_key:
            return

        self._last_fit_history_key = key
        entry = f"{spec.fit_model} {spec.polynomial_degree} on {analysis_y_col}: {label} ({score:.0%}) - {reason_text}"
        self.fit_check_history.insert(0, entry)
        self.fit_check_history = self.fit_check_history[:10]
        self._update_fit_history_box()

    def _update_fit_history_box(self) -> None:
        if not hasattr(self, "fit_history_box"):
            return
        if not self.fit_check_history:
            self.fit_history_box.setPlainText("No fit checks yet.")
            return
        self.fit_history_box.setPlainText("\n".join(self.fit_check_history))

    @staticmethod
    def _gradient_uncertainty_for_selection(
        selected_xy: "pd.DataFrame",
        spec: FigureSpec,
        analysis_y_col: str,
    ) -> tuple[object | None, str]:
        if not spec.error_for(analysis_y_col):
            return None, "Choose a Y-error column to calculate gradient uncertainty."
        if spec.y_transform != "None" or spec.y_calc_op != "None":
            return None, (
                "Create a propagated uncertainty column before calculating gradient bounds for "
                "a transformed or calculated Y axis."
            )
        if COMBINED_YERR_COL not in selected_xy.columns:
            return None, "No usable Y uncertainties are available for this series."
        result = gradient_uncertainty(
            selected_xy[COMBINED_X_COL].to_numpy(dtype=float),
            selected_xy[COMBINED_Y_COL].to_numpy(dtype=float),
            pd.to_numeric(selected_xy[COMBINED_YERR_COL], errors="coerce").to_numpy(dtype=float),
            **spec.gradient_options(),
        )
        if result.best_gradient is None:
            return None, "At least two uncertain points with different X values are required."
        return result, result.message + " Symmetric Y uncertainty only; X uncertainty is not included."

    def update_statistics_result(self, spec: FigureSpec | None, statistics: object = None) -> None:
        if self.df is None or spec is None:
            self.current_outlier_row_labels = []
            self.current_outlier_plot_points = []
            self.remove_outliers_button.setEnabled(False)
            self.show_gradient_bounds_check.setEnabled(False)
            self.stats_box.setPlainText("Open a data file to calculate statistics.")
            return

        if spec.graph_type in SUMMARY_CHARTS:
            from figurecheck.core import chart_summary, charts

            self.current_outlier_row_labels = []
            self.current_outlier_plot_points = []
            self.remove_outliers_button.setEnabled(False)
            if statistics is None:
                statistics = chart_summary.overview(charts.chart_samples(self.df, spec), spec, compact=True)
            self.stats_box.setHtml(statistics)
            return

        analysis_y_col, analysis_group = self._analysis_selection("stats")
        analysis_label = analysis_y_col if analysis_group is None else f"{analysis_y_col}: {analysis_group}"
        if statistics is None:
            fit = self.current_fit if self.stats_trend_baseline_combo.currentText() == "Selected fit model" else None
            statistics = _series_statistics(self.df, spec, analysis_y_col, analysis_group, fit)
        selected_xy, stats, outliers, gradient, gradient_note, baseline_label = statistics

        if selected_xy.empty:
            self.current_outlier_row_labels = []
            self.current_outlier_plot_points = []
            self.remove_outliers_button.setEnabled(False)
            self.show_gradient_bounds_check.setEnabled(False)
            self.stats_box.setPlainText("No numeric data are available for the selected series.")
            return

        x = selected_xy[COMBINED_X_COL].to_numpy(dtype=float)
        y = selected_xy[COMBINED_Y_COL].to_numpy(dtype=float)
        baseline_label = "linear trend"
        baseline_y = None
        training_xy = selected_xy.loc[~selected_xy[COMBINED_ROW_LABEL_COL].astype(str).isin(spec.excluded_fit_rows)]
        analysis_x = training_xy[COMBINED_X_COL].to_numpy(dtype=float)
        analysis_y = training_xy[COMBINED_Y_COL].to_numpy(dtype=float)
        use_selected_fit = self.stats_trend_baseline_combo.currentText() == "Selected fit model"
        fit = self.current_fit if use_selected_fit and getattr(self, "current_fit", None) is not None else None

        if fit is not None:
            baseline_label = f"{fit.model} fit"
            analysis_x = np.asarray(fit.x_sorted, dtype=float)
            baseline_y = np.asarray(fit.y_fit, dtype=float)
            analysis_y = baseline_y + np.asarray(fit.residuals, dtype=float)

        stats = describe_xy(analysis_x, analysis_y, baseline_y)
        detection_baseline = np.interp(x, fit.curve_x, fit.curve_y) if fit is not None else None
        outliers = detect_xy_outliers(x, y, spec.outlier_method, detection_baseline, spec.outlier_iqr_multiplier)
        self.refresh_excluded_fit_list()

        def fmt(value: float | None) -> str:
            return "n/a" if value is None else f"{value:.6g}"

        def cell(label: str, value: str) -> str:
            return (
                "<tr>"
                f"<td class='label'>{html.escape(label)}</td>"
                f"<td class='value'>{html.escape(value)}</td>"
                "</tr>"
            )

        def card(title: str, rows: list[tuple[str, str]]) -> str:
            body = "".join(cell(label, value) for label, value in rows)
            return f"<div class='card'><h3>{html.escape(title)}</h3><table>{body}</table></div>"

        linear_reference = "n/a"
        if stats.slope is not None and stats.intercept is not None:
            linear_reference = f"y = {fmt(stats.slope)}x + {fmt(stats.intercept)}"

        self.show_gradient_bounds_check.setEnabled(gradient is not None)
        self.show_gradient_bounds_check.setToolTip(gradient_note)
        if gradient is None:
            gradient_rows = [("status", gradient_note)]
        else:
            if spec.gradient_mode == "Automatic":
                for key, seed in (
                    ("gradient_min_slope", gradient.minimum_gradient),
                    ("gradient_min_intercept", gradient.minimum_intercept),
                    ("gradient_max_slope", gradient.maximum_gradient),
                    ("gradient_max_intercept", gradient.maximum_intercept),
                ):
                    if seed is None:
                        seed = gradient.best_intercept if "intercept" in key else gradient.best_gradient
                    spin = self.gradient_manual_fields[key]
                    was_blocked = spin.blockSignals(True)
                    spin.setValue(seed)
                    spin.blockSignals(was_blocked)
            percentage = (
                "n/a"
                if gradient.percentage_uncertainty is None
                else f"{fmt(gradient.percentage_uncertainty)}%"
            )
            gradient_rows = [
                ("points used", str(gradient.count)),
                ("x endpoints", f"{fmt(gradient.x_min)} to {fmt(gradient.x_max)}"),
                ("best gradient", fmt(gradient.best_gradient)),
                ("minimum gradient", fmt(gradient.minimum_gradient)),
                ("maximum gradient", fmt(gradient.maximum_gradient)),
                ("gradient uncertainty", f"+/- {fmt(gradient.absolute_uncertainty)}"),
                ("percentage uncertainty", percentage),
                ("method", gradient_note),
            ]
        gradient_card = card("Gradient uncertainty", gradient_rows) + (
            "<div class='guide-links'><a href='https://figurecheck.app/tutorial/uncertainty-calculations'>"
            "Uncertainty calculation guide</a> &nbsp;|&nbsp; "
            "<a href='https://figurecheck.app/tutorial/ib-gradient-uncertainty'>IB guide</a></div>"
        )

        comparison_card = ""
        distribution_card = ""
        residual_comparison_card = ""
        paired_comparison_card = ""
        # Two-series testing lives in the Compare page. Keep the one-series
        # overview focused and avoid silently selecting a hidden comparison.
        compare_y_col = ""
        compare_group = None
        compare_label = compare_y_col if compare_group is None else f"{compare_y_col}: {compare_group}"
        if compare_y_col and (compare_y_col, compare_group) != (analysis_y_col, analysis_group):
            compare_xy = self._filtered_series_xy(spec, compare_y_col, compare_group)
            selected_y_values = selected_xy[COMBINED_Y_COL].to_numpy(dtype=float)
            compare_y_values = compare_xy[COMBINED_Y_COL].to_numpy(dtype=float)
            comparison = compare_t_test(
                selected_y_values,
                compare_y_values,
            )
            rank_comparison = compare_mann_whitney(selected_y_values, compare_y_values)
            distribution_comparison = compare_ks(selected_y_values, compare_y_values)
            baseline_a, baseline_b, requested_baseline_note = self._shared_selected_fit_baseline(spec, selected_xy, compare_xy)
            residual_comparison = compare_residual_shift(
                selected_xy[COMBINED_X_COL].to_numpy(dtype=float),
                selected_y_values,
                compare_xy[COMBINED_X_COL].to_numpy(dtype=float),
                compare_y_values,
                baseline_a_values=baseline_a,
                baseline_b_values=baseline_b,
                baseline=requested_baseline_note if baseline_a is not None and baseline_b is not None else "shared linear trend",
            )
            interpretation = "not enough data"
            if comparison.p_value is not None:
                interpretation = (
                    "likely different means"
                    if comparison.p_value < 0.05
                    else "no clear mean difference at p < 0.05"
                )
            rank_interpretation = "not enough data"
            if rank_comparison.p_value is not None:
                rank_interpretation = (
                    "one group tends to be higher/lower"
                    if rank_comparison.p_value < 0.05
                    else "no clear rank difference at p < 0.05"
                )
            distribution_interpretation = "not enough data"
            if distribution_comparison.p_value is not None:
                distribution_interpretation = (
                    "overall distributions differ"
                    if distribution_comparison.p_value < 0.05
                    else "no clear distribution difference at p < 0.05"
                )
            residual_interpretation = "not enough data"
            if residual_comparison.residual_welch_p_value is not None:
                residual_interpretation = (
                    "groups differ after accounting for x"
                    if residual_comparison.residual_welch_p_value < 0.05
                    else "no clear trend-adjusted difference at p < 0.05"
                )
            comparison_card = card("Independent group comparison", [
                ("test", comparison.method),
                ("series A", analysis_label),
                ("series B", compare_label),
                ("points A / B", f"{comparison.count_a} / {comparison.count_b}"),
                ("mean A / B", f"{fmt(comparison.mean_a)} / {fmt(comparison.mean_b)}"),
                ("mean difference", fmt(comparison.mean_difference)),
                ("t statistic", fmt(comparison.t_statistic)),
                ("p-value", fmt(comparison.p_value)),
                ("reading", interpretation),
            ])
            distribution_card = card("Nonparametric and distribution tests", [
                ("rank test", rank_comparison.method),
                ("rank statistic", fmt(rank_comparison.statistic)),
                ("rank p-value", fmt(rank_comparison.p_value)),
                ("rank reading", rank_interpretation),
                ("distribution test", distribution_comparison.method),
                ("KS statistic", fmt(distribution_comparison.statistic)),
                ("KS p-value", fmt(distribution_comparison.p_value)),
                ("distribution reading", distribution_interpretation),
            ])
            residual_comparison_card = card("Trend-adjusted comparison", [
                ("baseline", residual_comparison.baseline),
                ("fit baseline note", requested_baseline_note or "linear baseline selected"),
                ("points A / B", f"{residual_comparison.count_a} / {residual_comparison.count_b}"),
                ("mean residual A / B", f"{fmt(residual_comparison.mean_residual_a)} / {fmt(residual_comparison.mean_residual_b)}"),
                ("mean residual difference", fmt(residual_comparison.mean_residual_difference)),
                ("residual Welch p-value", fmt(residual_comparison.residual_welch_p_value)),
                ("residual Mann-Whitney p-value", fmt(residual_comparison.residual_mann_whitney_p_value)),
                ("reading", residual_interpretation),
            ])
            if self.paired_data_check.isChecked():
                matched = selected_xy[
                    [COMBINED_ROW_LABEL_COL, COMBINED_X_COL, COMBINED_Y_COL]
                ].rename(
                    columns={
                        COMBINED_ROW_LABEL_COL: "row_label",
                        COMBINED_X_COL: "x_a",
                        COMBINED_Y_COL: "y_a",
                    }
                )
                compare_matched = compare_xy[
                    [COMBINED_ROW_LABEL_COL, COMBINED_X_COL, COMBINED_Y_COL]
                ].rename(
                    columns={
                        COMBINED_ROW_LABEL_COL: "row_label",
                        COMBINED_X_COL: "x_b",
                        COMBINED_Y_COL: "y_b",
                    }
                )
                matched = matched.merge(compare_matched, on="row_label", how="inner")
                paired_comparison = compare_paired_t_test(
                    matched["y_a"].to_numpy(dtype=float),
                    matched["y_b"].to_numpy(dtype=float),
                )
                paired_interpretation = "not enough matched points"
                if paired_comparison.p_value is not None:
                    paired_interpretation = (
                        "matched points differ consistently"
                        if paired_comparison.p_value < 0.05
                        else "matched points do not show a clear difference at p < 0.05"
                    )
                paired_comparison_card = card("Matched-point test", [
                    ("test", paired_comparison.method),
                    ("matched rows", str(paired_comparison.count)),
                    ("mean point difference", fmt(paired_comparison.mean_difference)),
                    ("mean absolute point difference", fmt(paired_comparison.mean_absolute_difference)),
                    ("difference SD", fmt(paired_comparison.difference_standard_deviation)),
                    ("t statistic", fmt(paired_comparison.t_statistic)),
                    ("paired p-value", fmt(paired_comparison.p_value)),
                    ("sign-test p-value", fmt(paired_comparison.sign_p_value)),
                    ("reading", paired_interpretation),
                ])
        else:
            comparison_card = card("Statistical comparison", [
                ("status", "choose a second series to compare"),
                ("available tests", "Welch, Mann-Whitney, KS, and trend-adjusted residual comparison"),
            ])

        outlier_rows: list[tuple[str, str]] = []
        outlier_row_labels: list[object] = []
        outlier_plot_points: list[dict[str, object]] = []
        had_outlier_items = self.outlier_list.count() > 0
        checked_before = set(str(label) for label in self._checked_outlier_row_labels())
        selected_before = set(self._selected_outlier_row_labels())
        if outliers.indices:
            for position in outliers.indices[:12]:
                row_label = selected_xy.iloc[position][COMBINED_ROW_LABEL_COL]
                x_source = selected_xy.iloc[position][COMBINED_X_SOURCE_COL]
                x_value = selected_xy.iloc[position][COMBINED_X_COL]
                y_value = selected_xy.iloc[position][COMBINED_Y_COL]
                score = outliers.scores[position]
                score_text = "" if pd.isna(score) else f", score={score:.4g}"
                outlier_rows.append((f"row {row_label} ({x_source})", f"x={x_value:.6g}, y={y_value:.6g}{score_text}"))
                outlier_plot_points.append({"row_label": row_label, "x": float(x_value), "y": float(y_value)})
            outlier_row_labels = [selected_xy.iloc[position][COMBINED_ROW_LABEL_COL] for position in outliers.indices]
            if len(outliers.indices) > 12:
                outlier_rows.append(("more", f"{len(outliers.indices) - 12} additional rows"))
        else:
            outlier_rows.append(("result", "none suggested"))

        self.current_outlier_row_labels = outlier_row_labels
        self.current_outlier_plot_points = outlier_plot_points
        self.outlier_list.blockSignals(True)
        self.outlier_list.clear()
        for position in outliers.indices:
            row_label = selected_xy.iloc[position][COMBINED_ROW_LABEL_COL]
            x_source = selected_xy.iloc[position][COMBINED_X_SOURCE_COL]
            x_value = selected_xy.iloc[position][COMBINED_X_COL]
            y_value = selected_xy.iloc[position][COMBINED_Y_COL]
            item = QListWidgetItem(f"row {row_label} ({x_source}): x={x_value:.6g}, y={y_value:.6g}")
            item.setData(Qt.ItemDataRole.UserRole, row_label)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            should_check = (not had_outlier_items) or str(row_label) in checked_before
            item.setCheckState(Qt.CheckState.Checked if should_check else Qt.CheckState.Unchecked)
            self.outlier_list.addItem(item)
            if str(row_label) in selected_before:
                item.setSelected(True)
        self.outlier_list.blockSignals(False)
        self.update_outlier_remove_state()

        state_class = "warn" if outliers.indices else "ok"
        is_dark = getattr(self, "_is_dark_mode", False)
        background = "#111820" if is_dark else "#ffffff"
        card_background = "#17212b" if is_dark else "#f8fafc"
        border = "#344153" if is_dark else "#d8e0e8"
        text = "#d9e1ea" if is_dark else "#1f2937"
        muted = "#aeb9c6" if is_dark else "#607082"
        residual_95 = None if stats.residual_standard_deviation is None else 1.96 * stats.residual_standard_deviation

        html_text = f"""
        <style>
            body {{ background: {background}; color: {text}; font-family: Segoe UI, Arial, sans-serif; font-size: 10pt; }}
            .hero {{ border: 1px solid {border}; border-radius: 6px; padding: 10px; margin-bottom: 10px; background: {card_background}; }}
            .title {{ font-weight: 700; font-size: 12pt; margin-bottom: 4px; }}
            .muted {{ color: {muted}; }}
            .card {{ border: 1px solid {border}; border-radius: 6px; padding: 8px 10px; margin-bottom: 10px; background: {card_background}; }}
            h3 {{ margin: 0 0 6px 0; font-size: 10.5pt; }}
            table {{ width: 100%; border-collapse: collapse; }}
            td {{ padding: 3px 0; vertical-align: top; }}
            td.label {{ color: {muted}; padding-right: 14px; white-space: nowrap; }}
            td.value {{ font-weight: 600; }}
            .badge {{ display: inline-block; border-radius: 4px; padding: 3px 7px; font-weight: 700; }}
            .ok {{ color: #174b31; background: #e8f6ee; }}
            .warn {{ color: #6e2424; background: #fdecec; }}
            .guide-links {{ margin: -4px 0 12px 2px; }}
            a {{ color: #2385d0; }}
        </style>
        <div class="hero">
            <div class="title">Statistical summary</div>
            <div class="muted">Series: <b>{html.escape(analysis_label)}</b>. Residual tools and suggested outliers are measured relative to the <b>{html.escape(baseline_label)}</b>; this does not mean the selected model is the true model.</div>
        </div>
        {card("Relationship", [
            ("paired points", str(stats.count)),
            ("linear reference", linear_reference),
            ("R^2 vs baseline", fmt(stats.r_squared)),
            ("Pearson r", f"{fmt(stats.pearson_r)} (p={fmt(stats.pearson_p_value)})"),
            ("Spearman rho", f"{fmt(stats.spearman_r)} (p={fmt(stats.spearman_p_value)})"),
            ("slope p-value", fmt(stats.slope_p_value)),
        ])}
        {gradient_card}
        {comparison_card}
        {distribution_card}
        {residual_comparison_card}
        {paired_comparison_card}
        {card("Residual spread", [
            ("baseline", baseline_label),
            ("RMSE", fmt(stats.residual_rmse)),
            ("1 residual SD", fmt(stats.residual_standard_deviation)),
            ("visual 95% residual band", fmt(residual_95)),
            ("normality p-value", fmt(stats.residual_shapiro_p_value)),
        ])}
        {card("Column spread", [
            ("x mean / SD", f"{fmt(stats.x_mean)} / {fmt(stats.x_standard_deviation)}"),
            ("y mean / SD", f"{fmt(stats.y_mean)} / {fmt(stats.y_standard_deviation)}"),
        ])}
        <div class="card">
            <h3>Suggested x-y outliers relative to baseline</h3>
            <p><span class="badge {state_class}">{len(outliers.indices)} found by {html.escape(spec.outlier_method)}</span></p>
            <p class="muted">These are candidates relative to the current fit/trend, not automatic rejections.</p>
            <table>{"".join(cell(label, value) for label, value in outlier_rows)}</table>
        </div>
        """

        self.stats_box.setHtml(html_text)

    def _format_export_stat_value(self, value: object) -> str:
        if value is None:
            return "n/a"
        try:
            if pd.isna(value):
                return "n/a"
        except (TypeError, ValueError):
            pass
        if isinstance(value, float):
            return f"{value:.10g}"
        return str(value)

    def _stat_export_rows(self, spec: FigureSpec) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []

        def add(section: str, metric: str, value: object, series: str = "", comparison_series: str = "", note: str = "") -> None:
            rows.append(
                {
                    "section": section,
                    "series": series,
                    "comparison_series": comparison_series,
                    "metric": metric,
                    "value": self._format_export_stat_value(value),
                    "note": note,
                }
            )

        add("provenance", "FigureCheck version", APP_VERSION)
        add("provenance", "build timestamp", BUILD_TIMESTAMP)
        add("provenance", "generated at", datetime.now().astimezone().isoformat(timespec="seconds"))
        add("provenance", "source file", self.csv_path or "embedded or unsaved data")
        add("provenance", "data rows", len(self.df) if self.df is not None else 0)
        add("provenance", "data columns", len(self.df.columns) if self.df is not None else 0)
        add("provenance", "visible x minimum", spec.x_range_min)
        add("provenance", "visible x maximum", spec.x_range_max)

        analysis_y_col, analysis_group = self._analysis_selection("stats")
        analysis_label = analysis_y_col if analysis_group is None else f"{analysis_y_col}: {analysis_group}"
        selected_xy = self._filtered_series_xy(spec, analysis_y_col, analysis_group)

        add("selection", "x column", spec.x_col, analysis_label)
        add("selection", "y series", analysis_label, analysis_label)
        add("selection", "group filter", analysis_group or "all", analysis_label)
        add("selection", "outlier method", spec.outlier_method, analysis_label)
        add("selection", "fit model", spec.fit_model, analysis_label)
        add("selection", "excluded from fit", ", ".join(spec.excluded_fit_rows), analysis_label)
        add("selection", "degree / terms", spec.polynomial_degree, analysis_label)

        if selected_xy.empty:
            add("status", "result", "No numeric data are available for the selected series.", analysis_label)
            return rows

        selected_xy = selected_xy.loc[~selected_xy[COMBINED_ROW_LABEL_COL].astype(str).isin(spec.excluded_fit_rows)]

        x = selected_xy[COMBINED_X_COL].to_numpy(dtype=float)
        y = selected_xy[COMBINED_Y_COL].to_numpy(dtype=float)
        baseline_label = "linear trend"
        baseline_y = None
        analysis_x = x
        analysis_y = y
        use_selected_fit = self.stats_trend_baseline_combo.currentText() == "Selected fit model"
        fit = self.current_fit if use_selected_fit and getattr(self, "current_fit", None) is not None else None

        if fit is not None:
            baseline_label = f"{fit.model} fit"
            analysis_x = np.asarray(fit.x_sorted, dtype=float)
            baseline_y = np.asarray(fit.y_fit, dtype=float)
            analysis_y = baseline_y + np.asarray(fit.residuals, dtype=float)

        stats = describe_xy(analysis_x, analysis_y, baseline_y)
        outliers = detect_xy_outliers(analysis_x, analysis_y, spec.outlier_method, baseline_y)
        residual_95 = None if stats.residual_standard_deviation is None else 1.96 * stats.residual_standard_deviation

        add("relationship", "paired points", stats.count, analysis_label)
        add("relationship", "x mean", stats.x_mean, analysis_label)
        add("relationship", "y mean", stats.y_mean, analysis_label)
        add("relationship", "x standard deviation", stats.x_standard_deviation, analysis_label)
        add("relationship", "y standard deviation", stats.y_standard_deviation, analysis_label)
        add("relationship", "slope", stats.slope, analysis_label)
        add("relationship", "intercept", stats.intercept, analysis_label)
        add("relationship", "slope standard error", stats.slope_standard_error, analysis_label)
        add("relationship", "slope p-value", stats.slope_p_value, analysis_label)
        add("relationship", "R^2 vs baseline", stats.r_squared, analysis_label)
        add("relationship", "Pearson r", stats.pearson_r, analysis_label)
        add("relationship", "Pearson p-value", stats.pearson_p_value, analysis_label)
        add("relationship", "Spearman rho", stats.spearman_r, analysis_label)
        add("relationship", "Spearman p-value", stats.spearman_p_value, analysis_label)
        gradient, gradient_note = self._gradient_uncertainty_for_selection(
            selected_xy,
            spec,
            analysis_y_col,
        )
        add("gradient uncertainty", "method", gradient_note, analysis_label)
        if gradient is not None:
            for metric, value in asdict(gradient).items():
                add("gradient uncertainty", metric, value, analysis_label)
        add("residuals", "baseline", baseline_label, analysis_label, note="Outliers and residual spread are relative to this baseline.")
        add("residuals", "RMSE", stats.residual_rmse, analysis_label)
        add("residuals", "1 residual SD", stats.residual_standard_deviation, analysis_label)
        add("residuals", "1 residual SEM", stats.residual_standard_error, analysis_label)
        add("residuals", "visual 95% residual band", residual_95, analysis_label)
        add("residuals", "normality p-value", stats.residual_shapiro_p_value, analysis_label)

        compare_y_col = ""
        compare_group = None
        compare_label = compare_y_col if compare_group is None else f"{compare_y_col}: {compare_group}"
        if compare_y_col and (compare_y_col, compare_group) != (analysis_y_col, analysis_group):
            compare_xy = self._filtered_series_xy(spec, compare_y_col, compare_group)
            selected_y_values = selected_xy[COMBINED_Y_COL].to_numpy(dtype=float)
            compare_y_values = compare_xy[COMBINED_Y_COL].to_numpy(dtype=float)
            comparison = compare_t_test(selected_y_values, compare_y_values)
            rank_comparison = compare_mann_whitney(selected_y_values, compare_y_values)
            distribution_comparison = compare_ks(selected_y_values, compare_y_values)
            baseline_a, baseline_b, requested_baseline_note = self._shared_selected_fit_baseline(spec, selected_xy, compare_xy)
            residual_comparison = compare_residual_shift(
                selected_xy[COMBINED_X_COL].to_numpy(dtype=float),
                selected_y_values,
                compare_xy[COMBINED_X_COL].to_numpy(dtype=float),
                compare_y_values,
                baseline_a_values=baseline_a,
                baseline_b_values=baseline_b,
                baseline=requested_baseline_note if baseline_a is not None and baseline_b is not None else "shared linear trend",
            )
            for metric, value in asdict(comparison).items():
                add("Welch t-test", metric, value, analysis_label, compare_label)
            for metric, value in asdict(rank_comparison).items():
                add("Mann-Whitney rank test", metric, value, analysis_label, compare_label)
            for metric, value in asdict(distribution_comparison).items():
                add("Kolmogorov-Smirnov distribution test", metric, value, analysis_label, compare_label)
            for metric, value in asdict(residual_comparison).items():
                add("trend-adjusted residual comparison", metric, value, analysis_label, compare_label)

            if self.paired_data_check.isChecked():
                matched = selected_xy[[COMBINED_ROW_LABEL_COL, COMBINED_Y_COL]].rename(
                    columns={COMBINED_ROW_LABEL_COL: "row_label", COMBINED_Y_COL: "y_a"}
                )
                compare_matched = compare_xy[[COMBINED_ROW_LABEL_COL, COMBINED_Y_COL]].rename(
                    columns={COMBINED_ROW_LABEL_COL: "row_label", COMBINED_Y_COL: "y_b"}
                )
                matched = matched.merge(compare_matched, on="row_label", how="inner")
                paired_comparison = compare_paired_t_test(
                    matched["y_a"].to_numpy(dtype=float),
                    matched["y_b"].to_numpy(dtype=float),
                )
                for metric, value in asdict(paired_comparison).items():
                    add("matched-point test", metric, value, analysis_label, compare_label)
        else:
            add("comparison", "status", "No second series selected.", analysis_label)

        add("outliers", "count", len(outliers.indices), analysis_label, note="Suggested outliers are relative to the selected baseline, not automatic rejections.")
        for position in outliers.indices:
            row_label = selected_xy.iloc[position][COMBINED_ROW_LABEL_COL] if position < len(selected_xy) else ""
            x_source = selected_xy.iloc[position][COMBINED_X_SOURCE_COL] if position < len(selected_xy) else ""
            x_value = selected_xy.iloc[position][COMBINED_X_COL] if position < len(selected_xy) else analysis_x[position]
            y_value = selected_xy.iloc[position][COMBINED_Y_COL] if position < len(selected_xy) else analysis_y[position]
            score = outliers.scores[position] if position < len(outliers.scores) else None
            add("outlier", "row label", row_label, analysis_label, note=f"x_source={x_source}")
            add("outlier", f"row {row_label} x", x_value, analysis_label)
            add("outlier", f"row {row_label} y", y_value, analysis_label)
            add("outlier", f"row {row_label} score", score, analysis_label)

        for position, row in selected_xy.iterrows():
            row_label = row[COMBINED_ROW_LABEL_COL]
            add("point", f"row {row_label} x", row[COMBINED_X_COL], analysis_label, note=f"x_source={row[COMBINED_X_SOURCE_COL]}")
            add("point", f"row {row_label} y", row[COMBINED_Y_COL], analysis_label)

        study = self.latest_classification_study
        if study is not None:
            if hasattr(study, "series_a"):
                comparison = f"{study.series_a} vs {study.series_b}"
                for metric, value in asdict(study).items():
                    add("series distribution comparison", metric, value, comparison)
            else:
                comparison = f"{study.group_a} vs {study.group_b}"
                for item in study.distributions:
                    for metric, value in asdict(item).items():
                        add("classification level 1", f"{item.diagnostic}: {metric}", value, comparison)
                for item in study.adjusted:
                    for metric, value in asdict(item).items():
                        add("classification level 2", f"{item.diagnostic}: {metric}", value, comparison)
                for item in study.models:
                    for metric, value in asdict(item).items():
                        add("classification level 3", f"{item.model_name}: {metric}", value, comparison)

        return rows

    def _connect_canvas_outlier_picker(self, canvas: object) -> None:
        if not hasattr(canvas, "mpl_connect"):
            return
        canvas.mpl_connect("pick_event", self._handle_point_pick)

    def _handle_point_pick(self, event: object) -> None:
        artist = getattr(event, "artist", None)
        indices = getattr(event, "ind", None)
        rows = getattr(artist, "_figurecheck_rows", ())
        if artist is None or indices is None or not rows:
            return
        try:
            point_index = int(indices[0])
            if hasattr(artist, "_figurecheck_pick_indices"):
                point_index = int(artist._figurecheck_pick_indices[point_index])
            point = {
                "row_label": rows[point_index],
                "x_source": artist._figurecheck_x_sources[point_index],
                "x": float(artist._figurecheck_x_values[point_index]),
                "y": float(artist._figurecheck_y_values[point_index]),
                "series": str(artist._figurecheck_series),
                "y_column": str(artist._figurecheck_y_column),
            }
        except (IndexError, TypeError, ValueError, AttributeError):
            return
        self._inspect_point(point)

    def _inspect_point(self, point: dict[str, object]) -> None:
        self.current_selected_point = point
        row_label = point["row_label"]
        details: list[str] = []
        if self.df is not None:
            try:
                row = self.df.loc[row_label]
                if isinstance(row, pd.DataFrame):
                    row = row.iloc[0]
                for column, value in row.items():
                    if str(column) in {str(point["x_source"]), str(point["y_column"])}:
                        continue
                    display = "missing" if pd.isna(value) else str(value)
                    details.append(f"<b>{html.escape(str(column))}</b>: {html.escape(display)}")
                    if len(details) >= 4:
                        break
            except (KeyError, TypeError, AttributeError):
                pass

        extra = ""
        if details:
            extra = "<br><span style='color:#66788a'>" + " &nbsp; | &nbsp; ".join(details) + "</span>"
        self.point_info_label.setText(
            f"<b>{html.escape(str(point['series']))}</b><br>"
            f"Row {html.escape(str(row_label))} &nbsp; | &nbsp; "
            f"X = {float(point['x']):.6g} &nbsp; | &nbsp; Y = {float(point['y']):.6g}<br>"
            f"X source: {html.escape(str(point['x_source']))}{extra}"
        )
        for button in (self.open_point_row_button, self.remove_point_button, self.clear_point_button):
            button.setEnabled(True)
        self._select_matching_outlier(row_label)
        self._draw_selected_point_highlight()
        self.status_label.setText(f"Selected row {row_label} in {point['series']}.")

    def _select_matching_outlier(self, row_label: object) -> None:
        target = str(row_label)
        self.outlier_list.blockSignals(True)
        try:
            for row in range(self.outlier_list.count()):
                item = self.outlier_list.item(row)
                item.setSelected(str(item.data(Qt.ItemDataRole.UserRole)) == target)
        finally:
            self.outlier_list.blockSignals(False)

    def _draw_selected_point_highlight(self) -> None:
        if self.current_selected_point is None or self.current_figure is None:
            return
        for artist_name in ("_point_highlight_artist", "_point_annotation"):
            artist = getattr(self, artist_name, None)
            if artist is not None:
                try:
                    artist.remove()
                except (ValueError, AttributeError):
                    pass
                setattr(self, artist_name, None)
        if not self.current_figure.axes:
            return
        axis = self.current_figure.axes[0]
        point = self.current_selected_point
        self._point_highlight_artist = axis.scatter(
            [float(point["x"])],
            [float(point["y"])],
            s=130,
            facecolors="none",
            edgecolors="#f59e0b",
            linewidths=2.2,
            zorder=20,
        )
        self._point_annotation = axis.annotate(
            f"row {point['row_label']}",
            (float(point["x"]), float(point["y"])),
            xytext=(10, 10),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            color="#7c4a03",
            bbox={"boxstyle": "round,pad=0.3", "facecolor": "#fff7df", "edgecolor": "#f59e0b"},
            zorder=21,
        )
        if self._current_canvas is not None:
            self._current_canvas.draw_idle()

    def clear_point_selection(self) -> None:
        for artist_name in ("_point_highlight_artist", "_point_annotation"):
            artist = getattr(self, artist_name, None)
            if artist is not None:
                try:
                    artist.remove()
                except (ValueError, AttributeError):
                    pass
                setattr(self, artist_name, None)
        self.current_selected_point = None
        if hasattr(self, "point_info_label"):
            self.point_info_label.setText("Click any point in the figure to inspect its source data.")
            for button in (self.open_point_row_button, self.remove_point_button, self.clear_point_button):
                button.setEnabled(False)
        if self._current_canvas is not None:
            self._current_canvas.draw_idle()

    def open_selected_point_row(self) -> None:
        if self.current_selected_point is None:
            return
        row_label = self.current_selected_point["row_label"]
        matching_row = next(
            (position for position, label in enumerate(self._table_row_labels) if str(label) == str(row_label)),
            None,
        )
        self._show_workspace_panel(self.data_table_dock)
        if matching_row is None:
            QMessageBox.information(
                self,
                "Row outside table preview",
                "This row is outside the 300-row editor preview. Its values remain visible in the point inspector, and it can still be removed from there.",
            )
            return
        self.data_table.clearSelection()
        self.data_table.selectRow(matching_row)
        item = self.data_table.item(matching_row, 0)
        if item is not None:
            self.data_table.scrollToItem(item, QAbstractItemView.ScrollHint.PositionAtCenter)
            self.data_table.setCurrentItem(item)

    def remove_selected_point(self) -> None:
        if self.df is None or self.current_selected_point is None:
            return
        row_label = self.current_selected_point["row_label"]
        answer = QMessageBox.question(
            self,
            "Remove data row",
            f"Remove row {row_label} from the working data?\n\nThe original data file will not be changed.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        selected_bounds = self.data_range_control.selected_bounds()
        before = len(self.df)
        self.df = self.df.loc[[str(index) != str(row_label) for index in self.df.index]].copy()
        removed = before - len(self.df)
        self.clear_point_selection()
        self.populate_data_table()
        self.refresh_data_range(selected_bounds=selected_bounds)
        self.status_label.setText(f"Removed {removed} data row{'s' if removed != 1 else ''} from the working data.")
        self.update_figure()

    def _handle_canvas_click(self, event: object) -> None:
        if self.df is None or not self.current_outlier_plot_points:
            return
        if getattr(event, "inaxes", None) is None:
            return
        event_x = getattr(event, "x", None)
        event_y = getattr(event, "y", None)
        if event_x is None or event_y is None:
            return

        axis = event.inaxes
        nearest_row = None
        nearest_distance = float("inf")
        for point in self.current_outlier_plot_points:
            try:
                px, py = axis.transData.transform((point["x"], point["y"]))
            except Exception:
                continue
            distance = ((px - event_x) ** 2 + (py - event_y) ** 2) ** 0.5
            if distance < nearest_distance:
                nearest_distance = distance
                nearest_row = point["row_label"]

        if nearest_row is None or nearest_distance > 16:
            return

        self._toggle_outlier_row(nearest_row)

    def _toggle_outlier_row(self, row_label: object) -> None:
        target = str(row_label)
        for row in range(self.outlier_list.count()):
            item = self.outlier_list.item(row)
            if str(item.data(Qt.ItemDataRole.UserRole)) != target:
                continue
            self.outlier_list.blockSignals(True)
            new_state = (
                Qt.CheckState.Unchecked
                if item.checkState() == Qt.CheckState.Checked
                else Qt.CheckState.Checked
            )
            item.setCheckState(new_state)
            item.setSelected(new_state == Qt.CheckState.Checked)
            self.outlier_list.blockSignals(False)
            self.update_outlier_remove_state()
            self.update_figure()
            self.tabs.setCurrentWidget(self.stats_tab)
            self.status_label.setText(f"Selected outlier row {target} from the graph.")
            return

    def update_outlier_remove_state(self) -> None:
        self.remove_outliers_button.setEnabled(bool(self._checked_outlier_row_labels()))
        self.exclude_fit_button.setEnabled(bool(self._checked_outlier_row_labels()))

    def refresh_excluded_fit_list(self) -> None:
        self.excluded_fit_list.clear()
        if self.df is not None:
            for _, row in _clean_series_xy(
                self.df, self.make_spec(), self._analysis_y_col(), self._analysis_selection("fit")[1]
            ).iterrows():
                label = str(row[COMBINED_ROW_LABEL_COL])
                if label in self.excluded_fit_rows:
                    item = QListWidgetItem(f"Row {label}: x={row[COMBINED_X_COL]:.6g}, y={row[COMBINED_Y_COL]:.6g}")
                    item.setData(Qt.ItemDataRole.UserRole, label)
                    self.excluded_fit_list.addItem(item)
        self.restore_all_fit_button.setEnabled(bool(self.excluded_fit_rows))
        self.restore_fit_button.setEnabled(self.excluded_fit_list.count() > 0)

    def exclude_checked_from_fit(self) -> None:
        self.excluded_fit_rows.update(str(row) for row in self._checked_outlier_row_labels())
        self.refresh_excluded_fit_list()
        self.outlier_list.clear()
        self.update_outlier_remove_state()
        self.update_figure()

    def restore_selected_to_fit(self) -> None:
        self.excluded_fit_rows.difference_update(
            str(item.data(Qt.ItemDataRole.UserRole)) for item in self.excluded_fit_list.selectedItems()
        )
        self.refresh_excluded_fit_list()
        self.update_figure()

    def restore_all_to_fit(self) -> None:
        self.excluded_fit_rows.clear()
        self.refresh_excluded_fit_list()
        self.update_figure()

    def remove_suggested_outliers(self) -> None:
        checked_rows = self._checked_outlier_row_labels()
        if self.df is None or not checked_rows:
            QMessageBox.information(self, "No suggested outliers", "There are no currently suggested outliers to remove.")
            return

        count = len(checked_rows)
        answer = QMessageBox.question(
            self,
            "Remove suggested outliers",
            f"Remove {count} suggested outlier row{'s' if count != 1 else ''} from the loaded working data?\n\n"
            "This will not edit the original data file.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        selected_bounds = self.data_range_control.selected_bounds()
        checked_labels = {str(row) for row in checked_rows}
        before = len(self.df)
        self.df = self.df.loc[~self.df.index.map(str).isin(checked_labels)].copy()
        removed = before - len(self.df)
        if removed == 0:
            QMessageBox.information(
                self,
                "Rows already removed",
                "The checked rows are no longer present in the working data.",
            )
            return
        self.current_outlier_row_labels = []
        self.outlier_list.clear()
        self.remove_outliers_button.setEnabled(False)
        self.status_label.setText(f"Removed {removed} suggested outlier row{'s' if removed != 1 else ''} from the working data.")
        self.populate_data_table()
        self.refresh_data_range(selected_bounds=selected_bounds)
        self.update_figure()

    def run_review(self, spec: FigureSpec) -> None:
        if self.df is None:
            return

        findings = review_figure(self.df, spec)
        self._render_review_findings(findings)

    def _render_review_findings(self, findings: object) -> None:
        if not findings:
            self.review_box.setPlainText("No major issues found by the rule-based reviewer.")
            return

        lines: list[str] = []
        icon = {
            "error": "ERROR:",
            "warning": "WARNING:",
            "info": "INFO:",
        }

        for finding in findings:
            lines.append(f"{icon[finding.severity]} {finding.title}")
            lines.append(f"   {finding.detail}")

            if finding.suggested_fix:
                lines.append(f"   Fix: {finding.suggested_fix}")

            lines.append("")

        self.review_box.setPlainText("\n".join(lines).strip())

    def export_figure(self) -> None:
        if self.df is None:
            return
        if self._export_worker_thread is not None:
            self.status_label.setText("A figure export is already running.")
            return

        export_format, extension, file_filter = self._export_format_settings()
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export figure",
            self._dialog_start_path(f"figure{extension}"),
            ";;".join([file_filter, "PNG (*.png)", "JPEG (*.jpg *.jpeg)", "SVG (*.svg)", "PDF (*.pdf)"]),
        )

        if not path:
            return
        export_path = Path(path)
        if not export_path.suffix:
            export_path = export_path.with_suffix(extension)

        spec = self.make_spec()

        if spec is None:
            return

        try:
            self.begin_busy("Exporting figure...")
            self.export_figure_button.setEnabled(False)
            thread = QThread(self)
            self._track_background_thread(thread)
            worker = FigureExportWorker(
                self.df.copy(),
                spec,
                export_path,
                export_format,
                self.export_dpi_spin.value(),
                self.jpeg_quality_spin.value(),
            )
            worker.moveToThread(thread)
            thread.started.connect(worker.run)
            worker.finished.connect(self._finish_figure_export, Qt.ConnectionType.QueuedConnection)
            worker.failed.connect(self._fail_figure_export, Qt.ConnectionType.QueuedConnection)
            worker.finished.connect(thread.quit)
            worker.failed.connect(thread.quit)
            worker.finished.connect(worker.deleteLater)
            worker.failed.connect(worker.deleteLater)
            thread.finished.connect(thread.deleteLater)
            thread.finished.connect(self._clear_figure_export_worker)
            self._export_worker_thread = thread
            self._export_worker = worker
            thread.start()
        except Exception as exc:
            self.export_figure_button.setEnabled(True)
            self.end_busy()
            self._show_user_error("Could not export figure.", self._friendly_exception_messages(exc))

    @Slot(str)
    def _finish_figure_export(self, path: str) -> None:
        self.status_label.setText(f"Saved figure to {path}")
        self.export_figure_button.setEnabled(self.df is not None)
        self.end_busy()

    @Slot(object)
    def _fail_figure_export(self, exc: object) -> None:
        error = exc if isinstance(exc, Exception) else Exception(str(exc))
        self._show_user_error("Could not export figure.", self._friendly_exception_messages(error))
        self.export_figure_button.setEnabled(self.df is not None)
        self.end_busy()

    def _clear_figure_export_worker(self) -> None:
        self._export_worker_thread = None
        self._export_worker = None

    def export_stat_data(self) -> None:
        if self.df is None:
            return

        spec = self.make_spec()
        if spec is None:
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export stat data",
            self._dialog_start_path("figurecheck_statistics.csv"),
            "CSV (*.csv)",
        )
        if not path:
            return
        export_path = Path(path)
        if not export_path.suffix:
            export_path = export_path.with_suffix(".csv")

        try:
            self.begin_busy("Exporting stat data...")
            if spec.graph_type in SUMMARY_CHARTS:
                from figurecheck.core.chart_summary import csv_bytes

                name = Path(self.csv_path).name if self.csv_path else None
                export_path.write_bytes(csv_bytes(self.df, spec, name))
            else:
                rows = self._stat_export_rows(spec)
                pd.DataFrame(rows).to_csv(export_path, index=False)
            self.status_label.setText(f"Saved stat data to {export_path}")
        except Exception as exc:
            self._show_user_error("Could not export stat data.", self._friendly_exception_messages(exc))
        finally:
            self.end_busy()

    def export_code(self) -> None:
        if self.df is None:
            return

        spec = self.make_spec()

        if spec is None:
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Python code",
            self._dialog_start_path("reproduce_figure.py"),
            "Python (*.py)",
        )

        if not path:
            return

        try:
            self.begin_busy("Exporting Python code...")
            embedded_csv = (None if self.csv_path and not spec.excluded_fit_rows and not spec.other_fits
                            and spec.graph_type not in SUMMARY_CHARTS
                            else self.df.to_csv(index=False))
            code = generate_matplotlib_script(
                self.csv_path, spec, embedded_csv=embedded_csv,
                row_labels=self.df.index.map(str).tolist() if embedded_csv is not None else None,
            )
            Path(path).write_text(code, encoding="utf-8")
            self.status_label.setText(f"Saved code to {path}")

        except Exception as exc:
            QMessageBox.critical(self, "Could not export code", str(exc))
        finally:
            self.end_busy()


def _bring_window_to_front(window: QMainWindow) -> None:
    window.setWindowState((window.windowState() & ~Qt.WindowState.WindowMinimized) | Qt.WindowState.WindowActive)
    window.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
    window.show()
    window.raise_()
    window.activateWindow()
    QApplication.processEvents()

    def release_topmost() -> None:
        window.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, False)
        window.show()
        window.raise_()
        window.activateWindow()

    QTimer.singleShot(700, release_topmost)


def _splash_pixmap(message: str, progress: int) -> QPixmap:
    pixmap = QPixmap(460, 180)
    pixmap.fill(QColor("#151a21"))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QColor("#d9e1ea"))
    title_font = QFont("Segoe UI", 15)
    title_font.setBold(True)
    painter.setFont(title_font)
    painter.drawText(QRect(0, 36, 460, 34), Qt.AlignmentFlag.AlignCenter, f"FigureCheck v{APP_VERSION}")
    painter.setFont(QFont("Segoe UI", 10))
    painter.setPen(QColor("#aeb9c6"))
    painter.drawText(QRect(0, 76, 460, 28), Qt.AlignmentFlag.AlignCenter, message)

    bar_rect = QRect(70, 124, 320, 10)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#263242"))
    painter.drawRoundedRect(bar_rect, 5, 5)
    fill_width = max(12, int(bar_rect.width() * max(0, min(progress, 100)) / 100))
    painter.setBrush(QColor("#6aa7e8"))
    painter.drawRoundedRect(QRect(bar_rect.x(), bar_rect.y(), fill_width, bar_rect.height()), 5, 5)
    painter.end()
    return pixmap


def _update_splash(splash: QSplashScreen, message: str, progress: int) -> None:
    splash.setPixmap(_splash_pixmap(message, progress))
    QApplication.processEvents()


def main() -> None:
    app = QApplication(sys.argv)
    splash = QSplashScreen(_splash_pixmap("Starting app...", 12))
    splash.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
    splash.show()
    splash.raise_()
    splash.activateWindow()
    app.processEvents()

    _update_splash(splash, "Opening workspace chooser...", 28)
    mode_dialog = WorkspaceModeDialog(runtime_loading=True)
    runtime_thread = QThread()
    runtime_worker = RuntimeDependencyWorker()
    runtime_worker.moveToThread(runtime_thread)
    runtime_thread.started.connect(runtime_worker.run)
    runtime_worker.finished.connect(mode_dialog.runtime_loading_finished)
    runtime_worker.failed.connect(mode_dialog.runtime_loading_failed)
    runtime_worker.finished.connect(runtime_thread.quit)
    runtime_worker.failed.connect(runtime_thread.quit)
    runtime_worker.finished.connect(runtime_worker.deleteLater)
    runtime_worker.failed.connect(runtime_worker.deleteLater)
    mode_dialog.show()
    mode_dialog.raise_()
    mode_dialog.activateWindow()
    app.processEvents()
    splash.finish(mode_dialog)
    runtime_thread.start()
    dialog_result = mode_dialog.exec()
    if runtime_thread.isRunning():
        runtime_thread.quit()
        runtime_thread.wait()
    if dialog_result != QDialog.DialogCode.Accepted:
        return

    selected_mode = mode_dialog.selected_mode
    selected_language = mode_dialog.selected_language
    splash = QSplashScreen(_splash_pixmap(f"Opening {selected_mode} workspace...", 88))
    splash.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, True)
    splash.show()
    splash.raise_()
    splash.activateWindow()
    app.processEvents()

    window = MainWindow(
        initial_workspace_mode=selected_mode,
        initial_language=selected_language,
    )
    _update_splash(splash, "Ready.", 100)
    _bring_window_to_front(window)
    splash.finish(window)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
