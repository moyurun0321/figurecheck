from __future__ import annotations

import pandas as pd
import pytest

from figurecheck.core.formulas import SpreadsheetFormulaError, evaluate_spreadsheet_formulas


def test_formulas_support_cell_arithmetic_ranges_and_dependencies() -> None:
    table = pd.DataFrame(
        [
            [2, 4, "=A1+B1"],
            [3, 8, "=C1*2"],
            [5, 12, "=AVERAGE(A1:B3)"],
        ],
        columns=["A", "B", "C"],
    )

    result = evaluate_spreadsheet_formulas(table)

    assert result.values["C"].tolist() == [6.0, 12.0, 17 / 3]
    assert result.formulas == {
        (0, 2): "=A1+B1",
        (1, 2): "=C1*2",
        (2, 2): "=AVERAGE(A1:B3)",
    }


def test_formulas_support_common_summary_and_math_functions() -> None:
    table = pd.DataFrame(
        [
            [1, "=SUM(A1:A3)", "=MIN(A1:A3)", "=MAX(A1:A3)"],
            [2, "=MEDIAN(A1:A3)", "=COUNT(A1:A3)", "=SQRT(9)"],
            [9, "=ROUND(10/3, 2)", "=ABS(-4)", "=POWER(2, 3)"],
        ]
    )

    result = evaluate_spreadsheet_formulas(table).values

    assert result.iloc[0, 1:].tolist() == [12.0, 1.0, 9.0]
    assert result.iloc[1, 1:].tolist() == [2.0, 3.0, 3.0]
    assert result.iloc[2, 1:].tolist() == [3.33, 4.0, 8.0]


def test_blank_cell_references_are_zero_and_range_functions_ignore_text() -> None:
    table = pd.DataFrame([[1, "label", "=A2+5"], [None, 3, "=AVERAGE(A1:B2)"]])

    result = evaluate_spreadsheet_formulas(table).values

    assert result.iloc[0, 2] == 5.0
    assert result.iloc[1, 2] == 2.0


@pytest.mark.parametrize(
    ("formula", "message"),
    [
        ("=1/0", "divides by zero"),
        ("=A1", "Circular formula reference"),
        ("=A99", "outside the table"),
        ("=IMPORT('file')", "not supported"),
    ],
)
def test_formula_errors_are_clear_and_safe(formula: str, message: str) -> None:
    table = pd.DataFrame([[formula]])

    with pytest.raises(SpreadsheetFormulaError, match=message):
        evaluate_spreadsheet_formulas(table)
