import pandas as pd
import pytest

from figurecheck.core.data import (
    COMBINED_GROUP_COL,
    COMBINED_X_COL,
    COMBINED_Y_COL,
    axis_validation_messages,
    blank_data_table,
    clean_combined_xy,
    load_table,
    normalize_edited_table,
    numeric_columns,
)


def test_clean_combined_xy_can_calculate_x_and_y_axes():
    df = pd.DataFrame(
        {
            "x": [2, 4, 6],
            "period": [2, 2, 3],
            "signal": [10, 12, 14],
            "background": [1, 2, 4],
        }
    )

    clean = clean_combined_xy(
        df,
        "x",
        "signal",
        x_calc_op="/",
        x_calc_col="period",
        y_calc_op="-",
        y_calc_col="background",
    )

    assert clean[COMBINED_X_COL].tolist() == [1.0, 2.0, 2.0]
    assert clean[COMBINED_Y_COL].tolist() == [9, 10, 10]


def test_clean_combined_xy_can_transform_axis_values():
    df = pd.DataFrame({"x": [1.0, 2.0, 4.0], "y": [0.0, 1.57079632679, 3.14159265359]})

    clean = clean_combined_xy(df, "x", "y", x_transform="ln(x)", y_transform="sin(x)")

    assert [round(value, 6) for value in clean[COMBINED_X_COL].tolist()] == [0.0, 0.693147, 1.386294]
    assert [round(value, 6) for value in clean[COMBINED_Y_COL].tolist()] == [0.0, 1.0, 0.0]


def test_clean_combined_xy_can_apply_multiple_group_merge_rules():
    df = pd.DataFrame(
        {
            "kind": ["Dog", "Cat", "Tomato", "Apple", "Dog"],
            "x": [1, 2, 3, 4, 5],
            "y": [10, 20, 30, 40, 50],
        }
    )

    clean = clean_combined_xy(
        df,
        "x",
        "y",
        group_col="kind",
        group_merge_rules=(
            ("Animals", ("Dog", "Cat")),
            ("Plants", ("Tomato", "Apple")),
        ),
    )

    assert clean[COMBINED_GROUP_COL].tolist() == ["Animals", "Animals", "Plants", "Plants", "Animals"]


def test_axis_validation_reports_division_by_zero():
    df = pd.DataFrame({"x": [1, 2, 3], "denom": [1, 0, 0]})

    messages = axis_validation_messages(df, "x", "/", "denom", "None", "X axis")

    assert messages == ["X axis: 'x / denom' divides by zero in 2 rows. Choose another denominator or edit those cells."]


def test_axis_validation_reports_invalid_log_transform():
    df = pd.DataFrame({"x": [1, 0, -2]})

    messages = axis_validation_messages(df, "x", "None", None, "ln(x)", "X axis")

    assert messages == ["X axis: ln(x) needs positive values; 2 rows are <= 0."]


def test_load_table_falls_back_to_windows_cp932_csv(tmp_path):
    path = tmp_path / "measurements.csv"
    path.write_bytes("name,value\n\u6e2c\u5b9a,1\n".encode("cp932"))

    loaded = load_table(path)

    assert loaded.to_dict(orient="records") == [{"name": "\u6e2c\u5b9a", "value": 1}]


def test_load_table_reads_xlsx_workbook(tmp_path):
    path = tmp_path / "measurements.xlsx"
    expected = pd.DataFrame({"time": [1, 2], "value": [3.5, 4.5]})
    expected.to_excel(path, index=False)

    loaded = load_table(path)

    pd.testing.assert_frame_equal(loaded, expected)


def test_load_table_reads_every_xlsx_worksheet_without_dropping_different_columns(tmp_path):
    path = tmp_path / "multi-sheet.xlsx"
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"x": [1, 2], "rate": [3, 4]}).to_excel(
            writer, sheet_name="pH 2", index=False
        )
        pd.DataFrame({"x": [5], "uncertainty": [0.2]}).to_excel(
            writer, sheet_name="pH 7", index=False
        )

    loaded = load_table(path)

    assert list(loaded.columns) == ["Worksheet", "x", "rate", "uncertainty"]
    assert loaded["Worksheet"].tolist() == ["pH 2", "pH 2", "pH 7"]
    assert loaded["x"].tolist() == [1, 2, 5]
    assert loaded["rate"].iloc[:2].tolist() == [3.0, 4.0]
    assert pd.isna(loaded.loc[2, "rate"])
    assert loaded.loc[2, "uncertainty"] == 0.2


def test_xlsx_worksheet_provenance_avoids_existing_column_name(tmp_path):
    path = tmp_path / "worksheet-column.xlsx"
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"Worksheet": ["original"], "x": [1]}).to_excel(
            writer, sheet_name="One", index=False
        )
        pd.DataFrame({"Worksheet": ["original"], "x": [2]}).to_excel(
            writer, sheet_name="Two", index=False
        )

    loaded = load_table(path)

    assert list(loaded.columns[:2]) == ["Worksheet 2", "Worksheet"]
    assert loaded["Worksheet 2"].tolist() == ["One", "Two"]
    assert loaded["Worksheet"].tolist() == ["original", "original"]


def test_load_table_rejects_legacy_xls_with_conversion_guidance(tmp_path):
    path = tmp_path / "legacy.xls"
    path.write_bytes(b"not-an-excel-workbook")

    with pytest.raises(ValueError, match=r"Save the workbook as \.xlsx"):
        load_table(path)


def test_blank_data_table_is_ready_for_xy_selection_without_fake_values():
    df = blank_data_table()

    assert list(df.columns) == ["X", "Y"]
    assert len(df) == 8
    assert df.isna().all().all()
    assert numeric_columns(df) == ["X", "Y"]


def test_normalize_edited_table_drops_spare_rows_and_recovers_numeric_types():
    draft = pd.DataFrame(
        {
            "X": ["1", "2", "", ""],
            "Y": ["3.5", "4.5", "", ""],
            "Group": ["A", "B", "", ""],
        }
    )

    normalized = normalize_edited_table(draft)

    assert normalized.to_dict(orient="list") == {
        "X": [1.0, 2.0],
        "Y": [3.5, 4.5],
        "Group": ["A", "B"],
    }
    assert numeric_columns(normalized) == ["X", "Y"]


def test_normalize_edited_table_can_keep_visible_spreadsheet_rows():
    draft = pd.DataFrame({"X": ["1", ""], "Y": ["2", ""]})

    normalized = normalize_edited_table(draft, preserve_blank_rows=True)

    assert len(normalized) == 2
    assert normalized.iloc[0].to_dict() == {"X": 1.0, "Y": 2.0}
    assert normalized.iloc[1].isna().all()
