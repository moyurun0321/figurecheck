"""Update approved formulas when the *structure* of a sheet changes."""

from __future__ import annotations

import re

from openpyxl.formula.tokenizer import Token, Tokenizer, TokenizerError

from figurecheck.core.formulas import _cell_position, spreadsheet_column_name
from figurecheck.core.sheet_functions import SpreadsheetFormulaError


def _offset(pair, index, count, removed):
    """A partially deleted range contracts. Never silently point a lost reference at the next cell."""
    if not removed:
        return [x + (count if x >= index else 0) for x in pair]
    lo, hi = min(pair), max(pair)
    if index <= lo and hi < index + count:
        raise SpreadsheetFormulaError("This would delete a cell used by a formula.")
    start = lo if lo < index else max(index, lo - count)
    stop = hi - count if hi >= index + count else min(hi, index - 1)
    return [start] if len(pair) == 1 else ([start, stop] if lo == pair[0] else [stop, start])


def _shift(value, axis, index, count, removed, moving):
    refs = value.upper().split(":")
    if len(refs) == 2 and all(re.fullmatch(r"\$?[A-Z]+", s) for s in refs):
        if axis == "row":
            return value
        positions = [_cell_position(s + "1")[1] for s in refs]
    elif len(refs) == 2 and all(re.fullmatch(r"\$?[1-9]\d*", s) for s in refs):
        if axis == "column":
            return value
        positions = [int(s.lstrip("$")) - 1 for s in refs]
    else:
        positions = [_cell_position(s)[int(axis == "column")] for s in refs]
    adjusted = _offset(positions, index, count, removed)
    tokens = []
    for s, before, after in zip(refs, positions, adjusted, strict=True):
        if moving and re.search(r"\$\d", s):
            after = before
        if after < 0:
            raise SpreadsheetFormulaError("Moving this formula would point outside the table.")
        if axis == "column":
            tokens.append(re.sub(r"[A-Z]+", spreadsheet_column_name(after), s))
        else:
            tokens.append(re.sub(r"[0-9]+", str(after + 1), s))
    return ":".join(tokens)


def adjust(formula, axis, index, count, *, removed=False, moving=False):
    """Insert/delete shifts even $ references. Sorting translates only relative row numbers."""
    if not count:
        return formula
    try:
        parts = Tokenizer(formula).items
        return "=" + "".join(
            _shift(t.value, axis, index, count, removed, moving)
            if t.type == Token.OPERAND and t.subtype == Token.RANGE and t.value.upper() not in {"TRUE", "FALSE"}
            else t.value for t in parts
        )
    except (TokenizerError, IndexError) as exc:
        raise SpreadsheetFormulaError("Check this formula before moving cells.") from exc

def remap_rows(formula, old, new_positions):
    """Keep the same referenced records when rows are hidden or restored."""
    def move(match):
        i = int(match[0]) - 1
        if i >= len(old):
            return str(len(new_positions) + i - len(old) + 1)
        target = new_positions.get(old[i])
        if target is None:
            raise SpreadsheetFormulaError(
                "Another cell uses this reading. Exclude it from the fit instead, or update the formula first."
            )
        return str(target + 1)

    try:
        return "=" + "".join(
            re.sub(r"\d+", move, t.value) if t.type == Token.OPERAND and t.subtype == Token.RANGE else t.value
            for t in Tokenizer(formula).items
        )
    except (TokenizerError, IndexError) as exc:
        raise SpreadsheetFormulaError("Check the formula before moving rows.") from exc
