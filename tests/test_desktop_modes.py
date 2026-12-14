import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pandas as pd
from PySide6.QtCore import QThread, Qt
from PySide6.QtWidgets import QApplication, QDockWidget, QListWidgetItem, QMessageBox

import figurecheck.desktop.app as desktop_app
from figurecheck.desktop.app import MainWindow, WorkspaceModeDialog
from figurecheck.desktop.app import RuntimeDependencyWorker
from figurecheck.desktop.translations import LANGUAGES, TRANSLATIONS, translate
from figurecheck.core.models import FigureSpec


def test_extra_y_uncertainty_selector():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    try:
        window._set_loaded_dataframe(pd.DataFrame({"x":[0, 1, 2], "y":[1, 2, 3], "other":[2, 4, 6],
                                                   "dy":[.1]*3, "dother":[.2]*3}), "series.csv")
        window.x_combo.setCurrentText("x")
        window.y_combo.setCurrentText("y")
        window.yerr_combo.setCurrentText("dy")
        window.graph_combo.setCurrentText("Scatter")
        item = window.y_series_list.findItems("other", Qt.MatchFlag.MatchExactly)[0]
        item.setCheckState(Qt.CheckState.Checked)
        window.series_error_combos["other"].setCurrentText("dother")
        spec = window.make_spec()
        assert spec.error_for("y") == "dy"
        assert spec.error_for("other") == "dother"
        assert spec.graph_type == "Error bar"
    finally:
        window.close()
        app.processEvents()


def test_workspace_chooser_returns_selected_mode() -> None:
    app = QApplication.instance() or QApplication([])
    dialog = WorkspaceModeDialog()

    dialog.choose_mode("Pro")

    assert dialog.selected_mode == "Pro"
    assert dialog.result() == dialog.DialogCode.Accepted
    dialog.close()
    app.processEvents()


def test_workspace_chooser_waits_for_background_startup() -> None:
    app = QApplication.instance() or QApplication([])
    dialog = WorkspaceModeDialog(runtime_loading=True)

    dialog.choose_mode("Pro")

    assert dialog.selected_mode == "Pro"
    assert dialog.result() != dialog.DialogCode.Accepted
    assert not dialog.simple_choice_button.isEnabled()
    assert dialog.startup_status_label.text() == "Finishing startup..."

    dialog.runtime_loading_finished()
    app.processEvents()

    assert dialog.result() == dialog.DialogCode.Accepted
    assert dialog.startup_progress.value() == 100
    dialog.close()
    app.processEvents()


def test_runtime_dependencies_can_load_on_background_thread() -> None:
    app = QApplication.instance() or QApplication([])
    thread = QThread()
    worker = RuntimeDependencyWorker()
    failures: list[object] = []
    worker.moveToThread(thread)
    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)
    worker.failed.connect(failures.append)
    worker.failed.connect(thread.quit)

    thread.start()
    deadline = time.monotonic() + 30
    while thread.isRunning() and time.monotonic() < deadline:
        app.processEvents()
        QThread.msleep(10)
    if thread.isRunning():
        thread.quit()
        thread.wait()

    assert not thread.isRunning()
    assert failures == []
    assert desktop_app.pd is not None


def test_workspace_chooser_and_main_window_apply_language() -> None:
    app = QApplication.instance() or QApplication([])
    dialog = WorkspaceModeDialog()
    dialog.language_combo.setCurrentText("日本語")

    assert dialog.title_label.text() == "作業モードを選択"
    assert dialog.simple_choice_button.text().startswith("シンプル")

    window = MainWindow(initial_language="Español")
    assert window.tabs.tabText(window.data_tab_index) == "Datos"
    assert window.open_button.text() == "Abrir archivo de datos"

    window.language_combo.setCurrentText("Deutsch")
    assert window.tabs.tabText(window.settings_tab_index) == "Einstellungen"
    assert window.open_button.text() == "Datendatei öffnen"
    assert window.add_table_selection_button.text() == "Auswahl im Diagramm hervorheben"

    dialog.close()
    window.close()
    app.processEvents()


def test_new_language_packs_are_complete_and_available() -> None:
    new_languages = ("中文（普通话）", "廣東話（粵語）", "हिन्दी")
    reference_keys = set(next(iter(TRANSLATIONS.values())))

    assert all(language in LANGUAGES for language in new_languages)
    for language in new_languages:
        assert set(TRANSLATIONS[language]) == reference_keys
        assert all(TRANSLATIONS[language].values())


def test_new_languages_update_startup_and_main_navigation() -> None:
    app = QApplication.instance() or QApplication([])
    dialog = WorkspaceModeDialog()
    startup_titles = {
        "中文（普通话）": "选择工作区",
        "廣東話（粵語）": "揀選工作區",
        "हिन्दी": "अपना कार्यक्षेत्र चुनें",
    }

    for language, title in startup_titles.items():
        dialog.language_combo.setCurrentText(language)
        assert dialog.title_label.text() == title
        assert dialog.simple_choice_button.text().startswith(
            translate("Simple", language)
        )

    window = MainWindow(initial_language="中文（普通话）")
    assert window.tabs.tabText(window.data_tab_index) == "数据"
    assert window.open_button.text() == "打开数据文件"

    window.language_combo.setCurrentText("廣東話（粵語）")
    assert window.tabs.tabText(window.settings_tab_index) == "設定"
    assert window.open_button.text() == "開啟數據檔案"

    window.language_combo.setCurrentText("हिन्दी")
    assert window.tabs.tabText(window.stats_tab_index) == "सांख्यिकी"
    assert window.open_button.text() == "डेटा फ़ाइल खोलें"

    dialog.close()
    window.close()
    app.processEvents()


def test_simple_and_pro_modes_control_advanced_ui_visibility() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()

    assert window.workspace_mode == "Simple"
    assert window.simple_mode_button.isChecked()
    assert window.reference_button.isHidden()
    assert window.data_series_group.isHidden()
    assert window.graph_range_group.isHidden()
    assert window.fit_series_combo.isHidden()
    assert not window.export_code_button.isHidden()
    assert window.stats_mode_tabs.tabBar().isTabVisible(window.stats_outlier_tab_index)
    assert not window.open_table_button.isHidden()
    assert window.data_table_panel_action.isVisible()
    assert not window.reference_panel_action.isVisible()

    window.set_workspace_mode("Pro", update_status=False)

    assert window.workspace_mode == "Pro"
    assert window.pro_mode_button.isChecked()
    assert not window.reference_button.isHidden()
    assert not window.data_series_group.isHidden()
    assert not window.graph_range_group.isHidden()
    assert not window.fit_series_combo.isHidden()
    assert not window.export_code_button.isHidden()
    assert window.stats_mode_tabs.tabBar().isTabVisible(window.stats_outlier_tab_index)
    assert window.data_table_panel_action.isVisible()
    assert window.reference_panel_action.isVisible()

    window.close()
    app.processEvents()


def test_left_scrollbar_only_appears_for_tall_active_tabs() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow(initial_workspace_mode="Pro")
    window.resize(1180, 760)
    window.show()
    scrollbar = window.controls_panel.verticalScrollBar()

    window.set_workspace_mode("Simple", update_status=False)
    window.tabs.setCurrentIndex(window.data_tab_index)
    app.processEvents()
    app.processEvents()
    assert scrollbar.maximum() == 0
    assert not scrollbar.isVisible()

    window.set_workspace_mode("Pro", update_status=False)
    window.tabs.setCurrentIndex(window.export_tab_index)
    app.processEvents()
    app.processEvents()
    assert scrollbar.maximum() == 0
    assert not scrollbar.isVisible()

    window.tabs.setCurrentIndex(window.stats_tab_index)
    app.processEvents()
    app.processEvents()
    assert scrollbar.maximum() > 0
    assert scrollbar.isVisible()

    window.close()
    app.processEvents()


def test_add_series_in_simple_mode_and_ignore_superseded_render() -> None:
    from PySide6.QtCore import Qt

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window._set_loaded_dataframe(
        pd.DataFrame({"Time": [1, 2, 3], "A": [4, 5, 6], "B": [7, 8, 9]}), None,
    )
    assert not window.add_series_button.isHidden()
    assert window.y_series_list.isHidden()
    window.add_series_button.click()
    assert not window.y_series_list.isHidden()
    window.y_series_list.item(0).setCheckState(Qt.CheckState.Checked)
    assert len(window.make_spec().y_cols) == 1
    assert not window.fit_series_combo.isHidden()
    previous = window.current_figure
    window._figure_update_running = True
    window.update_figure()
    window._finish_figure_update(window._figure_request_id, window.make_spec(), object(), None)
    assert window.current_figure is previous
    assert window._update_timer.isActive()
    window.close()
    app.processEvents()


def test_table_rows_can_be_added_to_graph_and_panels_can_show_together() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow(initial_workspace_mode="Pro")
    window._set_loaded_dataframe(
        pd.DataFrame({"x": [1, 2, 3], "y": [4, 5, 6]}),
        None,
    )
    window.data_table.selectRow(1)

    window.add_table_selection_to_graph()

    assert window.table_highlight_row_labels == {"1"}
    assert window.make_spec().table_highlight_rows == ("1",)

    window.show()
    window._show_workspace_panel(window.data_table_dock)
    window._show_workspace_panel(window.reference_dock)
    app.processEvents()

    assert window.canvas_container.isVisible()
    assert window.data_table_dock.isVisible()
    assert window.reference_dock.isVisible()
    assert (
        window.data_table_dock.features()
        & QDockWidget.DockWidgetFeature.DockWidgetFloatable
    )

    window.data_table_dock.setFloating(True)
    app.processEvents()
    window.close()
    app.processEvents()
    assert not window.data_table_dock.isVisible()


def test_blank_table_can_start_without_a_file_and_build_a_figure_dataset() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None

    window.start_blank_table()

    assert window.csv_path is None
    assert list(window.df.columns) == ["X", "Y"]
    assert window.data_table.rowCount() == 8
    assert window.open_table_button.isEnabled()
    assert not window.auto_detect_button.isEnabled()

    for row, values in enumerate(((1, 4), (2, 5), (3, 6))):
        for column, value in enumerate(values):
            window.data_table.item(row, column).setText(str(value))
    window.update_figure_from_table()

    assert window.df.to_dict(orient="list") == {
        "X": [1.0, 2.0, 3.0],
        "Y": [4.0, 5.0, 6.0],
    }
    assert window.auto_detect_button.isEnabled()

    window.close()
    app.processEvents()


def test_desktop_stats_reports_and_exports_gradient_uncertainty() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None
    window._set_loaded_dataframe(
        pd.DataFrame(
            {
                "x": [0, 1, 2, 3],
                "y": [1, 3, 5, 7],
                "dy": [0.2, 0.2, 0.2, 0.2],
            }
        ),
        None,
    )
    window.x_combo.setCurrentText("x")
    window.y_combo.setCurrentText("y")
    window.yerr_combo.setCurrentText("dy")
    assert window.graph_combo.currentText() == "Error bar"
    assert window.export_dpi_spin.value() == 100
    window.populate_analysis_series_combos()
    spec = window.make_spec()

    window.update_statistics_result(spec)
    summary = window.stats_box.toPlainText()
    exported = window._stat_export_rows(spec)

    assert "Gradient uncertainty" in summary
    assert "best gradient" in summary
    assert "+/- 0.133333" in summary
    gradient_metrics = {
        row["metric"]: row["value"]
        for row in exported
        if row["section"] == "gradient uncertainty"
    }
    assert "best_gradient" in gradient_metrics
    assert "minimum_gradient" in gradient_metrics
    assert "maximum_gradient" in gradient_metrics
    assert "absolute_uncertainty" in gradient_metrics
    assert window.show_gradient_bounds_check.isEnabled()
    window.show_gradient_bounds_check.setChecked(True)
    assert window.make_spec().show_gradient_bounds

    window.gradient_mode_combo.setCurrentText("Manual")
    assert not window.gradient_manual_widget.isHidden()
    assert abs(window.gradient_manual_fields["gradient_min_slope"].value() - (5.6 / 3)) < 1e-10
    window.gradient_manual_fields["gradient_min_intercept"].setValue(10)
    window.update_statistics_result(window.make_spec())
    assert "miss included error bars" in window.stats_box.toPlainText()
    assert window.make_spec().gradient_min_intercept == 10

    window.close()
    app.processEvents()


def test_spreadsheet_table_pastes_cell_ranges_and_tracks_unsaved_edits() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None
    window.start_blank_table()
    window.data_table.setCurrentCell(0, 0)
    QApplication.clipboard().setText("1\t10\n2\t20\n3\t30")

    window.data_table._paste_clipboard()

    assert window.data_table.item(2, 1).text() == "30"
    assert window.table_cell_reference.text() == "A1"
    assert window.table_edit_status.text() == "Unsaved edits"
    assert window.update_from_table_button.isEnabled()

    window.update_figure_from_table()

    assert window.df.to_dict(orient="list") == {
        "X": [1.0, 2.0, 3.0],
        "Y": [10.0, 20.0, 30.0],
    }
    window.close()
    app.processEvents()


def test_spreadsheet_formulas_calculate_and_remain_editable() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None
    window.start_blank_table()

    window.data_table.item(0, 0).setText("2")
    window.data_table.item(0, 1).setText("=A1*3")
    window.update_figure_from_table()

    assert window.df.iloc[0].to_dict() == {"X": 2.0, "Y": 6.0}
    formula_item = window.data_table.item(0, 1)
    assert formula_item.text() == "6.0"
    assert formula_item.data(Qt.ItemDataRole.UserRole) == "=A1*3"
    window.data_table.setCurrentCell(0, 1)
    app.processEvents()
    assert window.table_formula_edit.text() == "=A1*3"

    window.close()
    app.processEvents()


def test_spreadsheet_formula_error_does_not_replace_current_data(monkeypatch) -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None
    window.start_blank_table()
    original = window.df.copy()
    messages: list[tuple[str, str]] = []
    monkeypatch.setattr(
        QMessageBox,
        "warning",
        lambda _parent, title, message: messages.append((title, message)),
    )
    window.data_table.item(0, 0).setText("=1/0")

    window.update_figure_from_table()

    pd.testing.assert_frame_equal(window.df, original)
    assert messages
    assert messages[0][0] == "Formula could not be calculated"
    assert "zero" in messages[0][1].lower()
    assert window.update_from_table_button.isEnabled()

    window.close()
    app.processEvents()


def test_remove_checked_outlier_matches_numeric_source_index(monkeypatch) -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None
    window._set_loaded_dataframe(
        pd.DataFrame({"x": [1, 2, 3], "y": [2, 50, 6]}, index=[10, 11, 12]),
        None,
    )
    item = QListWidgetItem("row 11")
    item.setData(Qt.ItemDataRole.UserRole, "11")
    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
    item.setCheckState(Qt.CheckState.Checked)
    window.outlier_list.clear()
    window.outlier_list.addItem(item)
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Yes,
    )

    window.remove_suggested_outliers()

    assert list(window.df.index) == [10, 12]
    window.close()
    app.processEvents()


def test_figure_export_worker_writes_the_requested_image(tmp_path) -> None:
    desktop_app._load_runtime_dependencies()
    output = tmp_path / "figure.png"
    worker = desktop_app.FigureExportWorker(
        pd.DataFrame({"x": [1, 2, 3], "y": [2, 4, 8]}),
        FigureSpec(x_col="x", y_col="y"),
        output,
        "png",
        120,
        95,
    )
    errors: list[object] = []
    worker.failed.connect(errors.append)

    worker.run()

    assert not errors
    assert output.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_desktop_legend_and_reversible_fit_exclusions():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.update_figure = lambda: None
    window._set_loaded_dataframe(
        pd.DataFrame({"x": [0, 1, 2, 3], "y": [1, 3, 50, 7]}, index=[10, 11, 12, 13]), None
    )
    window.x_combo.setCurrentText("x")
    window.y_combo.setCurrentText("y")
    window.data_label_edit.setText("Stars")
    window.show_data_legend_check.setChecked(False)
    window.show_legend_check.setChecked(False)
    point = QListWidgetItem("row 12")
    point.setData(Qt.ItemDataRole.UserRole, "12")
    point.setCheckState(Qt.CheckState.Checked)
    window.outlier_list.addItem(point)
    window.exclude_checked_from_fit()
    spec = window.make_spec()
    assert spec.data_label == "Stars"
    assert not spec.show_legend and not spec.show_data_legend
    assert spec.excluded_fit_rows == ("12",)
    assert len(window.df) == 4
    assert "x=2, y=50" in window.excluded_fit_list.item(0).text()
    assert window._project_payload()["spec"]["excluded_fit_rows"] == ("2",)
    window.restore_all_to_fit()
    assert not window.make_spec().excluded_fit_rows
    assert len(window.df) == 4
    window._update_timer.stop()
    window.close()
    app.processEvents()


def test_fit_and_stats_share_the_selection_but_not_other_groups_models():
    import json
    from types import SimpleNamespace

    app = QApplication.instance() or QApplication([])
    window = MainWindow(initial_workspace_mode="Pro")
    window.update_figure = lambda: None
    try:
        source = pd.DataFrame({"Time": list(range(6))*2, "Reading":[1,3,5,7,9,11,0,1,4,9,16,25],
                               "Group":["Control"]*6+["Sample"]*6}, index=range(20,32))
        window._set_loaded_dataframe(source, None)
        window.group_combo.setCurrentText("Group")
        assert window.fit_series_combo.count() == 2
        window.fit_combo.setCurrentText("Linear")
        window.fit_label_edit.setText("Reference")
        window.excluded_fit_rows.add("22")
        window.stats_series_combo.setCurrentIndex(1)
        assert window.fit_series_combo.currentIndex() == 1
        assert window.fit_combo.currentText() == "None" and not window.excluded_fit_rows
        window.fit_combo.setCurrentText("Polynomial")
        window.degree_spin.setValue(2)
        spec = window.make_spec()
        assert spec.analysis_group == "Sample"
        assert spec.for_series("Reading","Control").fit_label == "Reference"
        assert spec.for_series("Reading","Control").excluded_fit_rows == ("22",)
        assert window.fit_color_series_combo.count() == 2
        payload = json.loads(json.dumps(window._project_payload()))
        restored = window._figure_spec_from_payload(payload["spec"])
        window._set_loaded_dataframe(source.reset_index(drop=True), None)
        window._apply_auto_result(SimpleNamespace(spec=restored))
        assert window.fit_combo.currentText() == "Polynomial"
        window.fit_series_combo.setCurrentIndex(0)
        assert window.fit_combo.currentText() == "Linear"
        assert window.fit_label_edit.text() == "Reference"
        assert window.excluded_fit_rows == {"2"}
        assert window.make_spec().for_series("Reading","Sample").fit_model == "Polynomial"
        window.fit_combo.setCurrentText("None")
        window.fit_series_combo.setCurrentIndex(1)
        assert window.fit_combo.currentText() == "Polynomial"
        assert window.make_spec().for_series("Reading","Control").fit_model == "None"
    finally:
        window.close()
        app.processEvents()


def test_desktop_distribution_and_category_workflows(monkeypatch, tmp_path):
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    messages = []
    monkeypatch.setattr(window, "_show_user_error", lambda *args: messages.append(args))
    try:
        data = pd.DataFrame({"Mass":[2., 3., 5., 6., 7.]})
        window._set_loaded_dataframe(data, "samples.csv")
        window.apply_auto_detect()
        assert window.graph_combo.currentText() == "Histogram"
        assert not window.histogram_bins.isHidden() and window.data_x_group.isHidden()
        assert not window.tabs.tabBar().isTabVisible(window.fit_tab_index)
        window.histogram_bins.setValue(4)
        window.histogram_percent.setChecked(True)
        spec = window.make_spec()
        assert spec.histogram_bins == 4 and spec.histogram_percent and spec.y_label == "Percent"
        window.update_statistics_result(spec)
        assert "Median: 5" in window.stats_box.toPlainText()
        window.graph_combo.setCurrentText("Box plot")
        assert window.histogram_bins.isHidden() and window.legend_group.isHidden()
        window.graph_combo.setCurrentText("Line")
        assert window.graph_combo.currentText() == "Box plot"
        pd.testing.assert_frame_equal(data, window.df)

        data = pd.DataFrame({"Room":["S","N","W"], "Mass":[1,3,2], "Mass err":[.2,.3,.1]})
        window._set_loaded_dataframe(data, "rooms.csv")
        window.apply_auto_detect()
        assert window.graph_combo.currentText() == "Column"
        assert window.x_combo.currentText() == "Room"
        assert window.yerr_combo.currentText() == "Mass err"
        window.graph_combo.setCurrentText("Bar")
        spec = window.make_spec()
        assert spec.x_label == "Mass" and spec.y_label == "Room"
        assert not window._axis_validation_messages(spec)
        dest = tmp_path / "categories.csv"
        monkeypatch.setattr(desktop_app.QFileDialog, "getSaveFileName", lambda *args: (str(dest), "CSV"))
        window.export_stat_data()
        assert "Chart,Bar" in dest.read_text(encoding="utf-8-sig")
        window._set_loaded_dataframe(pd.DataFrame({"x":[1,2,3],"y":[2,4,6]}), "xy.csv")
        window.apply_auto_detect()
        assert window.tabs.tabBar().isTabVisible(window.fit_tab_index)
        assert not messages
    finally:
        window._update_timer.stop()
        window.close()
        app.processEvents()
