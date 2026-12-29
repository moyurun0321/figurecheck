from __future__ import annotations

from dataclasses import dataclass
import math
import operator
import re

from openpyxl.formula.tokenizer import Token, Tokenizer, TokenizerError
import pandas as pd

from figurecheck.core.sheet_functions import (
    CellRange, SpreadsheetFormulaError, as_text, calculate, check_arity, compare, number,
)


@dataclass(frozen=True)
class FormulaEvaluation:
    values: pd.DataFrame
    formulas: dict[tuple[int, int], str]


class _ReferenceError(SpreadsheetFormulaError):
    """Broken references and circular dependencies cannot be masked by IFERROR."""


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


def _cell_position(reference):
    match = re.fullmatch(r"\$?([A-Z]{1,4})\$?([1-9][0-9]{0,6})", reference.strip(), re.I | re.ASCII)
    if match is None:
        raise _ReferenceError(f"'{reference[:45]}' is not a valid cell reference.")
    column = 0
    for character in match.group(1).upper():
        column = column * 26 + ord(character) - 64
    return int(match.group(2)) - 1, column - 1


# Excel evaluates equal-precedence operators left to right, including powers.
_PRECEDENCE = {"=": 1, "<>": 1, "<": 1, ">": 1, "<=": 1, ">=": 1,
               "&": 2, "+": 3, "-": 3, "*": 4, "/": 4, "mod": 4, "^": 5}
_ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv,
               "^": math.pow, "mod": operator.mod}


class _Expression:
    """Use Excel's token types and a restricted expression tree, never Python eval."""

    def __init__(self, formula):
        if not formula.startswith("=") or len(formula) > 8192:
            raise SpreadsheetFormulaError("Start with = and use at most 8192 characters.")
        items = Tokenizer(formula).items
        if len(items) > 1024:
            raise SpreadsheetFormulaError("This formula is too long. Split it across cells.")
        self.tokens = [t for t in items if t.type != Token.WSPACE]
        self.index = 0

    def peek(self):
        return self.tokens[self.index] if self.index < len(self.tokens) else None

    def expression(self, minimum=0):
        token = self.peek()
        if token is None:
            raise SpreadsheetFormulaError("A value or closing parenthesis is missing.")
        self.index += 1
        if token.type == Token.OP_PRE:
            left = ("sign", token.value, self.expression(7))
        elif token.type == Token.OPERAND:
            if token.subtype == Token.NUMBER:
                left = ("literal", float(token.value))
            elif token.subtype == Token.TEXT:
                left = ("literal", token.value[1:-1].replace('""', '"'))
            elif token.subtype == Token.LOGICAL or (token.subtype == Token.RANGE and token.value.upper() in ("TRUE", "FALSE")):
                left = ("literal", token.value.upper() == "TRUE")
            elif token.subtype == Token.RANGE:
                refs = token.value.upper().split(":")
                if len(refs) > 2:
                    raise _ReferenceError("Select one rectangular range.")
                left = ("reference", *refs)
            else:
                raise _ReferenceError("Check the cell references in this formula.")
        elif token.subtype == Token.OPEN and token.type in (Token.FUNC, Token.PAREN):
            args = []
            if self.peek() is not None and self.peek().subtype != Token.CLOSE:
                args.append(self.expression())
                while self.peek() is not None and self.peek().type == Token.SEP:
                    self.index += 1
                    args.append(self.expression())
            if self.peek() is None or self.peek().subtype != Token.CLOSE:
                raise SpreadsheetFormulaError("Add a closing parenthesis or check the arguments.")
            self.index += 1
            if token.type == Token.PAREN:
                if len(args) != 1:
                    raise SpreadsheetFormulaError("Check the parentheses.")
                left = args[0]
            else:
                name = token.value[:-1].upper()
                check_arity(name, len(args))
                left = ("call", name, args)
        else:
            raise SpreadsheetFormulaError("Use a number, cell address or function here.")

        while (token := self.peek()) is not None:
            op = token.value
            advance = 1
            following = self.tokens[self.index+1] if self.index+1 < len(self.tokens) else None
            if token.type == Token.OP_POST:
                if following and following.type in (Token.OPERAND, Token.FUNC, Token.PAREN) and following.subtype != Token.CLOSE:
                    op = "mod"  # Preserve older FigureCheck formulas like =A1%3.
                elif minimum <= 6:
                    self.index += 1
                    left = ("percent", left)
                    continue
                else:
                    break
            elif token.type != Token.OP_IN:
                break
            elif op == "*" and following and following.value == "*":
                op, advance = "^", 2
            if op not in _PRECEDENCE or _PRECEDENCE[op] < minimum:
                break
            self.index += advance
            left = ("binary", op, left, self.expression(_PRECEDENCE[op]+1))
        return left

    def parse(self):
        result = self.expression()
        if self.peek() is not None:
            raise SpreadsheetFormulaError("Check for an extra value or missing operator.")
        return result


def evaluate_spreadsheet_formulas(
    df: pd.DataFrame, *, approved: dict[tuple[int, int], str] | None = None,
    original: pd.DataFrame | None = None, visible: tuple[int, int] = (0, 0),
) -> FormulaEvaluation:
    """Evaluate only approved expressions and preserve the original sheet on errors."""
    output = df.astype(object).copy()
    formulas = approved if approved is not None else {
        (row, column): value.strip()
        for row in range(df.shape[0])
        for column in range(df.shape[1])
        if isinstance((value := df.iat[row, column]), str) and value.strip().startswith("=")
    }
    for position, value in formula_values(df, formulas, original=original, visible=visible).items():
        output.iat[position] = value
    return FormulaEvaluation(values=output, formulas=formulas)


def formula_values(
    df: pd.DataFrame, formulas: dict[tuple[int, int], str], *,
    original: pd.DataFrame | None = None, visible: tuple[int, int] = (0, 0),
) -> dict[tuple[int, int], object]:
    """Recalculate approved cells without converting an entire large frame to objects."""
    # Legacy forms submit a prefix of a large file. References outside that prefix must
    # see the original rows, never a truncated sum and never newly executed source text.
    row_count = max(len(df), len(original) if original is not None else 0)
    rows, cols = max(visible[0], row_count), max(visible[1], df.shape[1])
    cache = {}
    resolving = []
    # Bound repeated range work even when most operands are already in the cell cache.
    remaining = 2_000_000

    def resolve(row, column):
        if row >= rows or column >= cols:
            raise _ReferenceError(f"Cell reference {spreadsheet_cell_name(row, column)} is outside the table.")
        key = (row, column)
        if key in cache:
            return cache[key]
        if key in resolving:
            cycle = " -> ".join(spreadsheet_cell_name(*p) for p in [*resolving, key])
            raise _ReferenceError(f"Circular formula reference: {cycle}.")
        if key in formulas:
            resolving.append(key)
            try:
                result = evaluate(_Expression(formulas[key]).parse())
                if isinstance(result, list):
                    raise SpreadsheetFormulaError("Put the range inside a function, such as SUM.")
                if result is None:
                    result = 0.0
                elif isinstance(result, bool):
                    result = float(result)
                elif isinstance(result, str):
                    if len(result) > 4096:
                        raise SpreadsheetFormulaError("The text result is too long.")
                elif not math.isfinite(result):
                    raise SpreadsheetFormulaError("The result is not finite.")
            finally:
                resolving.pop()
        else:
            source = df if row < len(df) else original
            if source is None or row >= len(source) or column >= source.shape[1]:
                return None
            value = source.iat[key]
            if pd.isna(value) or (isinstance(value, str) and not value.strip()):
                result = None
            else:
                try:
                    result = float(value)
                except (TypeError, ValueError):
                    result = str(value)
                else:
                    if not math.isfinite(result):
                        raise SpreadsheetFormulaError(f"Cell {spreadsheet_cell_name(*key)} is not finite.")
        cache[key] = result
        return result

    def evaluate(node):
        nonlocal remaining
        kind = node[0]
        if kind == "literal":
            return node[1]
        if kind == "reference":
            if len(node) == 2:
                return resolve(*_cell_position(node[1]))
            if all(re.fullmatch(r"\$?[A-Z]{1,4}", col) for col in node[1:]):
                start = _cell_position(node[1] + "1")
                end = _cell_position(node[2] + str(row_count))
            elif all(re.fullmatch(r"\$?[1-9]\d{0,6}", row) for row in node[1:]):
                start = (int(node[1].lstrip("$")) - 1, 0)
                end = (int(node[2].lstrip("$")) - 1, df.shape[1] - 1)
            else:
                start = _cell_position(node[1])
                end = _cell_position(node[2])
            top, bottom = sorted((start[0], end[0]))
            left, right = sorted((start[1], end[1]))
            if bottom >= rows or right >= cols:
                raise _ReferenceError(f"Range {node[1]}:{node[2]} extends outside the table.")
            remaining -= (bottom-top+1)*(right-left+1)
            if remaining < 0:
                raise _ReferenceError("Too many range calculations. Use smaller ranges.")
            return CellRange((resolve(r, c) for r in range(top, bottom+1) for c in range(left, right+1)), right-left+1)
        if kind == "sign":
            return (-1 if node[1] == "-" else 1) * number(evaluate(node[2]))
        if kind == "percent":
            return number(evaluate(node[1])) / 100
        if kind == "binary":
            op = node[1]
            a, b = evaluate(node[2]), evaluate(node[3])
            if op == "&":
                result = as_text(a) + as_text(b)
                if len(result) > 4096:
                    raise SpreadsheetFormulaError("The text result is too long.")
                return result
            if op in _ARITHMETIC:
                return _ARITHMETIC[op](number(a), number(b))
            return compare(op, a, b)
        _, name, args = node
        if name in ("ROW", "COLUMN"):
            index = int(name == "COLUMN")
            if not args:
                return resolving[-1][index] + 1
            if args[0][0] != "reference":
                raise SpreadsheetFormulaError(f"{name} needs a cell or range, or no argument.")
            refs = args[0][1:]
            if len(refs) == 2 and all(re.fullmatch(r"\$?[A-Z]+", ref) for ref in refs):
                refs = [ref + "1" for ref in refs]
            elif len(refs) == 2 and all(re.fullmatch(r"\$?[1-9]\d*", ref) for ref in refs):
                refs = ["A" + ref for ref in refs]
            return min(_cell_position(ref)[index] for ref in refs) + 1
        if name == "CHOOSE":
            choice = int(number(evaluate(args[0])))
            if not 1 <= choice < len(args):
                raise SpreadsheetFormulaError("Choose a position from 1 through the number of choices.")
            return evaluate(args[choice])
        if name == "SWITCH":
            subject = evaluate(args[0])
            for candidate, result in zip(args[1::2], args[2::2]):
                if compare("=", subject, evaluate(candidate)):
                    return evaluate(result)
            if len(args) % 2 == 0:
                return evaluate(args[-1])
            raise SpreadsheetFormulaError("No SWITCH value matched. Add a default result at the end.")
        if name == "IFS":
            if len(args) % 2:
                raise SpreadsheetFormulaError("Pair each test in IFS with its result.")
            for test, result in zip(args[::2], args[1::2]):
                if number(evaluate(test)):
                    return evaluate(result)
            raise SpreadsheetFormulaError("No IFS condition was true. Add TRUE and a fallback value at the end.")
        if name == "IF":
            if number(evaluate(args[0])):
                return evaluate(args[1])
            return evaluate(args[2]) if len(args) == 3 else False
        if name in ("IFERROR", "ISERROR"):
            try:
                value = evaluate(args[0])
            except _ReferenceError:
                raise
            except (ArithmeticError, ValueError):
                return True if name == "ISERROR" else evaluate(args[1])
            return False if name == "ISERROR" else value
        return calculate(name, [evaluate(argument) for argument in args])

    results = {}
    for position in formulas:
        name = spreadsheet_cell_name(*position)
        try:
            results[position] = resolve(*position)
        except ZeroDivisionError as exc:
            raise SpreadsheetFormulaError(f"Formula in {name} divides by zero.") from exc
        except SpreadsheetFormulaError as exc:
            raise SpreadsheetFormulaError(f"{name}: {exc}") from exc
        except (IndexError, TokenizerError, TypeError, ValueError, ArithmeticError, RecursionError) as exc:
            raise SpreadsheetFormulaError(f"Check the formula in {name} and the values it uses.") from exc
    return results
