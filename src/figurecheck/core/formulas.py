from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import ast
import math
import re
import statistics

import pandas as pd


CELL_PATTERN = re.compile(r"(?<![A-Z0-9_])([A-Z]+[1-9][0-9]*)(?![A-Z0-9_])", re.IGNORECASE)
RANGE_PATTERN = re.compile(
    r"(?<![A-Z0-9_])([A-Z]+[1-9][0-9]*)\s*:\s*([A-Z]+[1-9][0-9]*)(?![A-Z0-9_])",
    re.IGNORECASE,
)
FUNCTIONS = {
    "ABS",
    "AVERAGE",
    "COUNT",
    "LN",
    "LOG10",
    "MAX",
    "MEAN",
    "MEDIAN",
    "MIN",
    "POWER",
    "ROUND",
    "SQRT",
    "SUM",
}


class SpreadsheetFormulaError(ValueError):
    """A formula could not be calculated safely."""


@dataclass(frozen=True)
class FormulaEvaluation:
    values: pd.DataFrame
    formulas: dict[tuple[int, int], str]


def spreadsheet_column_name(column: int) -> str:
    if column < 0:
        raise ValueError("Spreadsheet columns cannot be negative.")
    name = ""
    value = column + 1
    while value:
        value, remainder = divmod(value - 1, 26)
        name = chr(65 + remainder) + name
    return name


def spreadsheet_cell_name(row: int, column: int) -> str:
    return f"{spreadsheet_column_name(column)}{row + 1}"


def _cell_position(reference: str) -> tuple[int, int]:
    match = re.fullmatch(r"([A-Z]+)([1-9][0-9]*)", reference.strip(), re.IGNORECASE)
    if match is None:
        raise SpreadsheetFormulaError(f"'{reference}' is not a valid cell reference.")
    column = 0
    for character in match.group(1).upper():
        column = column * 26 + (ord(character) - 64)
    return int(match.group(2)) - 1, column - 1


def _translated_expression(formula: str) -> str:
    expression = formula[1:].strip()
    if not expression:
        raise SpreadsheetFormulaError("Enter an expression after '='.")
    ranges: list[tuple[str, str]] = []

    def hold_range(match: re.Match[str]) -> str:
        ranges.append((match.group(1).upper(), match.group(2).upper()))
        return f"__FIGURECHECK_RANGE_{len(ranges) - 1}__"

    expression = RANGE_PATTERN.sub(hold_range, expression)
    def reference(match: re.Match[str]) -> str:
        if match.group(1).upper() in FUNCTIONS and expression[match.end():].lstrip().startswith("("):
            return match.group(1)
        return f'CELL("{match.group(1).upper()}")'

    expression = CELL_PATTERN.sub(reference, expression)
    for index, (start, end) in enumerate(ranges):
        expression = expression.replace(
            f"__FIGURECHECK_RANGE_{index}__",
            f'RANGE("{start}", "{end}")',
        )
    return expression.replace("^", "**")


def _flatten_numbers(values: Iterable[object]) -> list[float]:
    numbers: list[float] = []
    for value in values:
        if isinstance(value, list):
            numbers.extend(_flatten_numbers(value))
        elif value is not None:
            numbers.append(float(value))
    return numbers


def evaluate_spreadsheet_formulas(
    df: pd.DataFrame, *, approved: dict[tuple[int, int], str] | None = None,
) -> FormulaEvaluation:
    """Evaluate supported formulas without executing arbitrary Python code."""
    source = df.copy()
    output = df.astype(object).copy()
    formulas = approved if approved is not None else {
        (row, column): value.strip()
        for row in range(source.shape[0])
        for column in range(source.shape[1])
        if isinstance((value := source.iat[row, column]), str) and value.strip().startswith("=")
    }
    cache: dict[tuple[int, int], float | None] = {}
    resolving: list[tuple[int, int]] = []

    def resolve_cell(row: int, column: int, *, range_value: bool = False) -> float | None:
        if row < 0 or column < 0 or row >= source.shape[0] or column >= source.shape[1]:
            reference = spreadsheet_cell_name(max(row, 0), max(column, 0))
            raise SpreadsheetFormulaError(f"Cell reference {reference} is outside the table.")
        key = (row, column)
        if key in cache:
            return cache[key]
        if key in resolving:
            cycle = " -> ".join(spreadsheet_cell_name(*position) for position in [*resolving, key])
            raise SpreadsheetFormulaError(f"Circular formula reference: {cycle}.")

        value = source.iat[row, column]
        if key in formulas:
            resolving.append(key)
            try:
                result = evaluate_formula(formulas[key], key)
            finally:
                resolving.pop()
            cache[key] = result
            return result
        if pd.isna(value) or (isinstance(value, str) and not value.strip()):
            cache[key] = None
            return None
        try:
            result = float(value)
        except (TypeError, ValueError) as exc:
            if range_value:
                return None
            reference = spreadsheet_cell_name(row, column)
            raise SpreadsheetFormulaError(f"Cell {reference} contains text, not a number.") from exc
        if not math.isfinite(result):
            reference = spreadsheet_cell_name(row, column)
            raise SpreadsheetFormulaError(f"Cell {reference} is not a finite number.")
        cache[key] = result
        return result

    def range_values(start: str, end: str) -> list[float | None]:
        start_row, start_column = _cell_position(start)
        end_row, end_column = _cell_position(end)
        row_start, row_end = sorted((start_row, end_row))
        column_start, column_end = sorted((start_column, end_column))
        if row_end >= source.shape[0] or column_end >= source.shape[1]:
            raise SpreadsheetFormulaError(f"Range {start}:{end} extends outside the table.")
        return [
            resolve_cell(row, column, range_value=True)
            for row in range(row_start, row_end + 1)
            for column in range(column_start, column_end + 1)
        ]

    def evaluate_node(node: ast.AST, formula_cell: tuple[int, int]) -> object:
        if isinstance(node, ast.Expression):
            return evaluate_node(node.body, formula_cell)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = float(evaluate_node(node.operand, formula_cell))
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(
            node.op,
            (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod),
        ):
            left = float(evaluate_node(node.left, formula_cell))
            right = float(evaluate_node(node.right, formula_cell))
            try:
                if isinstance(node.op, ast.Add):
                    return left + right
                if isinstance(node.op, ast.Sub):
                    return left - right
                if isinstance(node.op, ast.Mult):
                    return left * right
                if isinstance(node.op, ast.Div):
                    return left / right
                if isinstance(node.op, ast.Pow):
                    return left**right
                return left % right
            except ZeroDivisionError as exc:
                cell_name = spreadsheet_cell_name(*formula_cell)
                raise SpreadsheetFormulaError(f"Formula in {cell_name} divides by zero.") from exc
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            name = node.func.id.upper()
            if node.keywords:
                raise SpreadsheetFormulaError("Formula functions do not accept named arguments.")
            if name == "CELL":
                if len(node.args) != 1 or not isinstance(node.args[0], ast.Constant):
                    raise SpreadsheetFormulaError("Invalid cell reference.")
                row, column = _cell_position(str(node.args[0].value))
                return resolve_cell(row, column) or 0.0
            if name == "RANGE":
                if len(node.args) != 2 or not all(isinstance(argument, ast.Constant) for argument in node.args):
                    raise SpreadsheetFormulaError("Invalid cell range.")
                return range_values(str(node.args[0].value), str(node.args[1].value))
            if name not in FUNCTIONS:
                raise SpreadsheetFormulaError(f"Function {name} is not supported.")
            arguments = [evaluate_node(argument, formula_cell) for argument in node.args]
            numbers = _flatten_numbers(arguments)
            if name == "COUNT":
                return float(len(numbers))
            if name == "SUM":
                return float(sum(numbers))
            if name in {"AVERAGE", "MEAN"}:
                if not numbers:
                    raise SpreadsheetFormulaError(f"{name} needs at least one numeric value.")
                return float(statistics.fmean(numbers))
            if name == "MEDIAN":
                if not numbers:
                    raise SpreadsheetFormulaError("MEDIAN needs at least one numeric value.")
                return float(statistics.median(numbers))
            if name == "MIN":
                if not numbers:
                    raise SpreadsheetFormulaError("MIN needs at least one numeric value.")
                return min(numbers)
            if name == "MAX":
                if not numbers:
                    raise SpreadsheetFormulaError("MAX needs at least one numeric value.")
                return max(numbers)
            if name == "ABS" and len(numbers) == 1:
                return abs(numbers[0])
            if name in {"LN", "LOG10"} and len(numbers) == 1:
                if numbers[0] <= 0:
                    raise SpreadsheetFormulaError(f"{name} needs a positive value.")
                return (math.log if name == "LN" else math.log10)(numbers[0])
            if name == "SQRT" and len(numbers) == 1:
                if numbers[0] < 0:
                    raise SpreadsheetFormulaError("SQRT needs a non-negative value.")
                return math.sqrt(numbers[0])
            if name == "POWER" and len(numbers) == 2:
                return numbers[0] ** numbers[1]
            if name == "ROUND" and len(numbers) in {1, 2}:
                digits = int(numbers[1]) if len(numbers) == 2 else 0
                return round(numbers[0], digits)
            raise SpreadsheetFormulaError(f"{name} received the wrong number of values.")
        raise SpreadsheetFormulaError("Use numbers, cell references, arithmetic, or a supported function.")

    def evaluate_formula(formula: str, formula_cell: tuple[int, int]) -> float:
        try:
            tree = ast.parse(_translated_expression(formula), mode="eval")
            result = float(evaluate_node(tree, formula_cell))
        except SpreadsheetFormulaError:
            raise
        except (SyntaxError, TypeError, ValueError, OverflowError) as exc:
            cell_name = spreadsheet_cell_name(*formula_cell)
            raise SpreadsheetFormulaError(f"Formula in {cell_name} is not valid.") from exc
        if not math.isfinite(result):
            cell_name = spreadsheet_cell_name(*formula_cell)
            raise SpreadsheetFormulaError(f"Formula in {cell_name} did not produce a finite number.")
        return result

    for position, formula in formulas.items():
        output.iat[position[0], position[1]] = evaluate_formula(formula, position)
    return FormulaEvaluation(values=output, formulas=formulas)
