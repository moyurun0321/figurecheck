"""Numeric and logical spreadsheet functions shared by the sheet and its suggestions."""

from __future__ import annotations

from decimal import Decimal, ROUND_DOWN, ROUND_HALF_UP, ROUND_UP, localcontext
import fnmatch
import math
import operator
import random
import re
import statistics

import numpy as np


class SpreadsheetFormulaError(ValueError):
    """A formula could not be calculated safely."""


class CellRange(list):
    """Preserve the rectangular shape for lookups and row-wise conditions."""

    def __init__(self, values, columns):
        super().__init__(values)
        self.shape = len(self) // columns, columns


# Signatures drive both arity checks and the editor's live argument hints.
FUNCTIONS = {
    "SUM": ("number1, [number2, ...]", "Add numbers or a range."),
    "AVERAGE": ("number1, [number2, ...]", "Mean of the numeric values, ignoring blanks."),
    "COUNT": ("value1, [value2, ...]", "Count numeric cells, including zeros."),
    "MIN": ("number1, [number2, ...]", "Smallest numeric value."),
    "MAX": ("number1, [number2, ...]", "Largest numeric value."),
    "MEDIAN": ("number1, [number2, ...]", "Middle of the ordered values."),
    "MODE.SNGL": ("number1, [number2, ...]", "Most frequent number. A tie returns the first one encountered."),
    "GEOMEAN": ("number1, [number2, ...]", "Geometric mean of positive numbers, useful for growth factors."),
    "HARMEAN": ("number1, [number2, ...]", "Harmonic mean of positive numbers, useful for rates over equal distances."),
    "AVEDEV": ("number1, [number2, ...]", "Average absolute distance from the mean."),
    "DEVSQ": ("number1, [number2, ...]", "Sum of the squared distances from the mean."),
    "STDEV.S": ("number1, [number2, ...]", "Sample standard deviation for a set of measurements."),
    "STDEV.P": ("number1, [number2, ...]", "Standard deviation of the whole population."),
    "VAR.S": ("number1, [number2, ...]", "Sample variance, using n minus one."),
    "VAR.P": ("number1, [number2, ...]", "Variance of the whole population."),
    "COUNTA": ("value1, [value2, ...]", "Count cells with numbers or text."),
    "COUNTBLANK": ("range", "Count empty cells in a range."),
    "COUNTIF": ("range, criteria", 'Count cells matching a rule, such as ">5".'),
    "SUMIF": ("range, criteria, [sum_range]", "Add values in rows that match a rule."),
    "AVERAGEIF": ("range, criteria, [average_range]", "Average values in matching rows."),
    "COUNTIFS": ("range1, criteria1, [range2, criteria2, ...]", "Count rows that meet every condition."),
    "SUMIFS": ("sum_range, range1, criteria1, [range2, criteria2, ...]", "Add rows that meet every condition."),
    "AVERAGEIFS": ("average_range, range1, criteria1, [range2, criteria2, ...]", "Average numbers that match all conditions."),
    "MINIFS": ("min_range, range1, criteria1, [range2, criteria2, ...]", "Smallest value matching all conditions."),
    "MAXIFS": ("max_range, range1, criteria1, [range2, criteria2, ...]", "Largest value matching all conditions."),
    "XLOOKUP": ("lookup_value, lookup_array, return_array, [if_not_found], [match_mode], [search_mode]",
                "Find a match and return the corresponding value. Exact by default. Search forward (1) or backward (-1)."),
    "VLOOKUP": ("lookup_value, table_array, col_index_num, [range_lookup]",
                "Look down the first column. Use FALSE for an exact match. Otherwise sort it in ascending order."),
    "HLOOKUP": ("lookup_value, table_array, row_index_num, [range_lookup]",
                "Look across the first row. Use FALSE for an exact match. Otherwise sort it in ascending order."),
    "MATCH": ("lookup_value, lookup_array, [match_type]", "Position of a value. Use 0 for exact, or omit for ascending order."),
    "INDEX": ("array, row_num, [column_num]", "Return a value from a range. The first row and column are 1."),
    "ROW": ("[reference]", "Row number of this cell or the first row of a reference."),
    "COLUMN": ("[reference]", "Column number of this cell or a reference. Column A is 1."),
    "ROWS": ("array", "Number of rows in the range."),
    "COLUMNS": ("array", "Number of columns in the range."),
    "PRODUCT": ("number1, [number2, ...]", "Multiply values together."),
    "SUMSQ": ("number1, [number2, ...]", "Add the squares of the values."),
    "SUMPRODUCT": ("array1, [array2, ...]", "Multiply matching entries and add the products."),
    "LARGE": ("array, k", "The k-th largest value. Use 1 for the maximum."),
    "SMALL": ("array, k", "The k-th smallest value. Use 1 for the minimum."),
    "PERCENTILE.INC": ("array, k", "Percentile, with k between 0 and 1."),
    "QUARTILE.INC": ("array, quart", "Quartile from 0 (minimum) to 4 (maximum)."),
    "RANK.EQ": ("number, ref, [order]", "Position in a list. Ties share the higher rank. Use 1 for smallest first."),
    "RANK.AVG": ("number, ref, [order]", "Rank with ties averaged. Use 1 for smallest first."),
    "STANDARDIZE": ("x, mean, standard_dev", "How many standard deviations a measurement lies above or below the mean."),
    "NORM.DIST": ("x, mean, standard_dev, cumulative", "Normal distribution. TRUE gives probability up to x, FALSE gives density."),
    "NORM.S.DIST": ("z, cumulative", "Standard normal distribution. TRUE for probability up to z, FALSE for density."),
    "NORM.INV": ("probability, mean, standard_dev", "Value at a given cumulative probability in a normal distribution."),
    "NORM.S.INV": ("probability", "Standard normal value at a cumulative probability, such as 0.975."),
    "COVARIANCE.S": ("array1, array2", "How two measurements vary together in a sample."),
    "COVARIANCE.P": ("array1, array2", "Covariance for an entire population."),
    "STEYX": ("known_y, known_x", "Scatter of Y around a fitted straight line. Y goes first."),
    "CONFIDENCE.T": ("alpha, standard_dev, size", "Margin for a mean using Student's t. Use 0.05 for a 95% interval."),
    "T.TEST": ("array1, array2, tails, type", "P-value for comparing means. Tails: 1 or 2. Type: 1 paired, 2 equal variances, 3 Welch."),
    "CORREL": ("array1, array2", "Strength and direction of a straight-line relationship."),
    "PEARSON": ("array1, array2", "Pearson correlation, from -1 to 1."),
    "SLOPE": ("known_y, known_x", "Change in Y per unit of X for a best-fit line. Y goes first."),
    "INTERCEPT": ("known_y, known_x", "Estimated Y at X = 0 for the best-fit line."),
    "RSQ": ("known_y, known_x", "Squared correlation for paired values."),
    "FORECAST.LINEAR": ("x, known_y, known_x", "Predict Y at an X value using a straight line."),
    "ABS": ("number", "Distance from zero."),
    "RAND": ("", "Draw a random decimal from 0 up to, but not including, 1. Recalculate with F9."),
    "RANDBETWEEN": ("bottom, top", "Draw a random whole number, including both ends. Try RANDBETWEEN(1, 6)."),
    "FACT": ("number", "Factorial: multiply the whole numbers from 1 through this number."),
    "COMBIN": ("number, number_chosen", "Count ways to choose items when order does not matter."),
    "PERMUT": ("number, number_chosen", "Count ways to choose items when order matters."),
    "GCD": ("number1, [number2, ...]", "Largest whole number that divides all the numbers evenly."),
    "LCM": ("number1, [number2, ...]", "Smallest common multiple of the numbers."),
    "QUOTIENT": ("numerator, denominator", "Divide and drop the fractional part of the result."),
    "TRUNC": ("number, [num_digits]", "Drop digits without rounding. TRUNC(3.79, 1) returns 3.7."),
    "ISEVEN": ("number", "Check whether the whole-number part is even."),
    "ISODD": ("number", "Check whether the whole-number part is odd."),
    "INT": ("number", "Round down to the nearest integer."),
    "SIGN": ("number", "Return -1, 0 or 1 according to the sign."),
    "MOD": ("number, divisor", "Remainder after division."),
    "ROUND": ("number, [num_digits]", "Round to a number of decimal places."),
    "ROUNDUP": ("number, num_digits", "Round away from zero."),
    "ROUNDDOWN": ("number, num_digits", "Round toward zero."),
    "SQRT": ("number", "Square root of a nonnegative number."),
    "POWER": ("number, power", "Raise a number to a power."),
    "EXP": ("number", "Raise e to a power."),
    "LN": ("number", "Natural logarithm of a positive number."),
    "LOG": ("number, [base]", "Logarithm, using base 10 unless specified."),
    "LOG10": ("number", "Base-10 logarithm of a positive number."),
    "PI": ("", "The number pi."),
    "DEGREES": ("angle", "Convert radians to degrees."),
    "RADIANS": ("angle", "Convert degrees to radians."),
    "SIN": ("number", "Sine of an angle in radians."),
    "COS": ("number", "Cosine of an angle in radians."),
    "TAN": ("number", "Tangent of an angle in radians."),
    "ASIN": ("number", "Inverse sine in radians."),
    "ACOS": ("number", "Inverse cosine in radians."),
    "ATAN": ("number", "Inverse tangent in radians."),
    "ATAN2": ("x, y", "Angle in radians from the positive X axis to (x, y)."),
    "IF": ("test, value_if_true, [value_if_false]", "Choose a result based on a condition."),
    "CHOOSE": ("index_num, value1, [value2, ...]", "Pick a value by position, starting at 1."),
    "SWITCH": ("expression, value1, result1, [value2, result2, ..., default]", "Return the result of the first match, or the optional last value."),
    "XOR": ("logical1, [logical2, ...]", "True if an odd number of conditions are true."),
    "TRUE": ("", "The logical value true."),
    "FALSE": ("", "The logical value false."),
    "IFS": ("test1, value1, [test2, value2, ...]", "Return the value for the first true test. Use TRUE for a final fallback."),
    "ISERROR": ("value", "Test for a calculation error, such as division by zero."),
    "IFERROR": ("value, fallback", "Use a fallback when a calculation fails."),
    "AND": ("logical1, [logical2, ...]", "True if all conditions are true."),
    "OR": ("logical1, [logical2, ...]", "True if any condition is true."),
    "NOT": ("logical", "Reverse a condition."),
    "ISNUMBER": ("value", "True if the value is numeric."),
    "ISBLANK": ("value", "True for an empty cell."),
    "ISTEXT": ("value", "True if the result is text."),
    "LEN": ("text", "Count the characters, including spaces."),
    "LEFT": ("text, [num_chars]", "Take characters from the start of a label. Defaults to one."),
    "RIGHT": ("text, [num_chars]", "Take characters from the end of a label. Defaults to one."),
    "MID": ("text, start_num, num_chars", "Extract characters from a label. The first character is 1."),
    "TRIM": ("text", "Remove extra spaces in a label."),
    "UPPER": ("text", "Convert text to uppercase."),
    "LOWER": ("text", "Convert text to lowercase."),
    "CONCAT": ("text1, [text2, ...]", "Join values without a separator."),
    "CONCATENATE": ("text1, [text2, ...]", "Join individual values. Use CONCAT for ranges."),
    "TEXTJOIN": ("delimiter, ignore_empty, text1, [text2, ...]", "Join values with a separator. TRUE skips blank cells."),
    "SUBSTITUTE": ("text, old_text, new_text, [instance_num]", "Replace all matches or just the specified occurrence."),
}
ALIASES = {
    "RANDOM": "RAND", "MODE": "MODE.SNGL",
    "MEAN": "AVERAGE", "STDEV": "STDEV.S", "STDEVP": "STDEV.P",
    "VAR": "VAR.S", "VARP": "VAR.P", "FORECAST": "FORECAST.LINEAR",
    "QUARTILE": "QUARTILE.INC", "PERCENTILE": "PERCENTILE.INC",
    "RANK": "RANK.EQ", "COVAR": "COVARIANCE.P", "TTEST": "T.TEST",
}
FUNCTIONS.update({alias: FUNCTIONS[target] for alias, target in ALIASES.items()})

_UNARY = {
    "ABS": abs, "INT": math.floor, "SQRT": math.sqrt, "LN": math.log, "LOG10": math.log10,
    "EXP": math.exp, "RADIANS": math.radians, "DEGREES": math.degrees,
    "SIN": math.sin, "COS": math.cos, "TAN": math.tan, "ASIN": math.asin, "ACOS": math.acos,
    "ATAN": math.atan, "SIGN": lambda n: (n > 0) - (n < 0),
}
_STATISTICS = {
    "AVERAGE": statistics.fmean, "MEDIAN": statistics.median, "VAR.S": statistics.variance,
    "VAR.P": statistics.pvariance, "STDEV.S": statistics.stdev, "STDEV.P": statistics.pstdev,
}
_COMPARISONS = {"=": operator.eq, "<>": operator.ne, ">": operator.gt,
                "<": operator.lt, ">=": operator.ge, "<=": operator.le}


def check_arity(name, count):
    if name not in FUNCTIONS:
        raise SpreadsheetFormulaError(f"Function {name} is not supported.")
    signature = FUNCTIONS[name][0]
    required = len([s for s in signature.partition("[")[0].split(",") if s.strip()])
    limit = 255 if "..." in signature else len(signature.split(",")) if signature else 0
    if not required <= count <= limit:
        raise SpreadsheetFormulaError(f"Check the arguments: {name}({signature}).")


def number(value):
    if value is None:
        return 0.0
    if isinstance(value, list):
        raise SpreadsheetFormulaError("Use a single cell here, or put the range inside a function.")
    if isinstance(value, str):
        raise SpreadsheetFormulaError("Use a number instead of text here.")
    return float(value)


def as_text(value):
    if isinstance(value, list):
        raise SpreadsheetFormulaError("Use a single value for text.")
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)


def _list(value):
    return value if isinstance(value, list) else [value]


def _numeric(values):
    return [float(v) for v in values if type(v) in (int, float)]


def compare(op, left, right):
    if isinstance(left, list) or isinstance(right, list):
        raise SpreadsheetFormulaError("Compare one value at a time. Try COUNTIF for a range.")
    if left is None:
        left = "" if isinstance(right, str) else 0
    if right is None:
        right = "" if isinstance(left, str) else 0
    if isinstance(left, str) and isinstance(right, str):
        left, right = left.casefold(), right.casefold()
    elif isinstance(left, str) or isinstance(right, str):
        left, right = isinstance(left, str), isinstance(right, str)
    return _COMPARISONS[op](left, right)


def _pattern(target):
    # Use the standard wildcard compiler, quoting bracket classes and Excel's ~ escapes.
    if len(target) > 255:
        raise SpreadsheetFormulaError("Shorten the matching condition to 255 characters.")
    literals = {"[": "[[]", "~*": "[*]", "~?": "[?]", "~~": "~"}
    pattern = "".join(literals.get(s, s) for s in re.findall(r"~[*?~]|.", target, re.S))
    return re.compile(fnmatch.translate(pattern), re.I).fullmatch


def _criterion(criterion):
    if isinstance(criterion, list):
        raise SpreadsheetFormulaError("Choose one condition for each range.")
    op = "="
    if isinstance(criterion, str):
        match = re.match(r"^(<=|>=|<>|=|<|>)", criterion)
        if match:
            op, criterion = match[0], criterion[match.end():]
        if re.fullmatch(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?", criterion):
            criterion = float(criterion)
        elif op in ("=", "<>") and any(c in criterion for c in "*?~"):
            match_text = _pattern(criterion)
            return lambda v: bool(isinstance(v, str) and match_text(v)) == (op == "=")

    def matches(cell):
        if type(criterion) in (int, float) and type(cell) not in (int, float):
            return op == "<>" and cell is not None
        return compare(op, cell, criterion)

    return matches


def _shape(arg):
    return getattr(arg, "shape", (1, 1))


def _conditional(name, args):
    if name in ("COUNTIF", "SUMIF", "AVERAGEIF"):
        values = args[2] if len(args) > 2 else args[0]
        pairs = args[:2]
    else:
        values = args[0]
        pairs = args if name == "COUNTIFS" else args[1:]
    if len(pairs) % 2:
        raise SpreadsheetFormulaError("Each condition needs a range followed by a rule.")
    tests = []
    for cells, rule in zip(pairs[::2], pairs[1::2]):
        if _shape(cells) != _shape(values):
            raise SpreadsheetFormulaError("Use matching ranges of the same size.")
        tests.append((_list(cells), _criterion(rule)))
    selected = [value for i, value in enumerate(_list(values)) if all(test(cells[i]) for cells, test in tests)]
    if name.startswith("COUNT"):
        return len(selected)
    numbers = _numeric(selected)
    if name.startswith("SUM"):
        return math.fsum(numbers)
    if name in ("MINIFS", "MAXIFS"):
        return (min if name == "MINIFS" else max)(numbers, default=0)
    if not numbers:
        raise SpreadsheetFormulaError("No numeric values match the condition.")
    return statistics.fmean(numbers)


def _lookup(name, args):
    if name in ("VLOOKUP", "HLOOKUP"):
        target, table, index = args[:3]
        rows, cols = _shape(table)
        vertical = name == "VLOOKUP"
        end = cols if vertical else rows
        position = number(index)
        if not position.is_integer() or not 1 <= position <= end:
            raise SpreadsheetFormulaError(f"Choose a position from 1 to {end} inside the lookup table.")
        approximate = len(args) == 3 or bool(number(args[3]))
        keys = _list(table)[::cols] if vertical else _list(table)[:cols]
        match = _lookup("MATCH", [target, CellRange(keys, 1), int(approximate)]) - 1
        row, col = (match, int(position)-1) if vertical else (int(position)-1, match)
        return _list(table)[row*cols + col]

    if name == "INDEX":
        rows, cols = _shape(args[0])
        row, col = number(args[1]), number(args[2]) if len(args) == 3 else 1.0
        if len(args) == 2 and rows == 1:
            row, col = 1.0, row
        if not (row.is_integer() and col.is_integer() and 1 <= row <= rows and 1 <= col <= cols):
            raise SpreadsheetFormulaError("Choose a row and column inside the range. The first is 1.")
        return _list(args[0])[(int(row) - 1) * cols + int(col) - 1]

    target, keys = args[:2]
    if isinstance(target, list) or min(_shape(keys)) > 1:
        raise SpreadsheetFormulaError("Look up one value in a single row or column.")
    if name == "MATCH":
        kind = number(args[2]) if len(args) == 3 else 1
        if kind not in (-1, 0, 1):
            raise SpreadsheetFormulaError("Use 0 for an exact MATCH or 1 or -1 for sorted data.")
        mode = -kind
        direction = 1
    else:
        if _shape(keys) != _shape(args[2]):
            raise SpreadsheetFormulaError("The lookup and return ranges must have the same size.")
        mode = number(args[4]) if len(args) > 4 else 0
        direction = number(args[5]) if len(args) > 5 else 1
        if mode not in (-1, 0, 1, 2) or direction not in (-1, 1):
            raise SpreadsheetFormulaError("Use a match mode of 0, -1, 1 or 2 and a search direction of 1 or -1.")
    wild = mode == 2 or (name == "MATCH" and mode == 0)
    pattern = _pattern(target) if wild and isinstance(target, str) else None
    values = _list(keys)
    if name == "MATCH" and mode != 0 and any(compare(">" if mode == -1 else "<", v, w)
                                               for v, w in zip(values, values[1:])):
        raise SpreadsheetFormulaError("Sort the lookup range or use MATCH with 0 for an exact match.")
    best = None
    for i in (range(len(values)) if direction == 1 else reversed(range(len(values)))):
        value = values[i]
        equal = (isinstance(value, str) and pattern(value)) if pattern else compare("=", value, target)
        if equal:
            best = i
            if name != "MATCH" or mode == 0:
                break
        elif mode in (-1, 1) and value is not None and isinstance(value, str) == isinstance(target, str):
            if compare("<" if mode == -1 else ">", value, target) and (
                    best is None or compare(">" if mode == -1 else "<", value, values[best])):
                best = i
    if best is not None:
        return best + 1 if name == "MATCH" else _list(args[2])[best]
    if name == "XLOOKUP" and len(args) >= 4:
        return args[3]
    raise SpreadsheetFormulaError("No matching value was found.")


def _pairs(name, args):
    left, right = map(_list, args[-2:])
    if len(left) != len(right):
        raise SpreadsheetFormulaError("Use the same number of cells for both ranges.")
    pairs = [(a, b) for a, b in zip(left, right) if type(a) in (int, float) and type(b) in (int, float)]
    if name == "COVARIANCE.P" and len(pairs) == 1:
        return 0
    if len(pairs) < 2:
        raise SpreadsheetFormulaError("Select at least two complete pairs of numbers.")
    y, x = zip(*pairs)
    if name in ("COVARIANCE.S", "COVARIANCE.P"):
        sample = statistics.covariance(x, y)
        return sample if name.endswith(".S") else sample * (len(x)-1) / len(x)
    if name in ("CORREL", "PEARSON", "RSQ"):
        if min(y) == max(y) or min(x) == max(x):
            raise SpreadsheetFormulaError("Correlation needs variation in both columns.")
        r = statistics.correlation(x, y)
        return r * r if name == "RSQ" else r
    if min(x) == max(x):
        raise SpreadsheetFormulaError("The X values must not all be the same.")
    fit = statistics.linear_regression(x, y)
    if name == "STEYX":
        if len(x) < 3:
            raise SpreadsheetFormulaError("STEYX needs three or more complete pairs.")
        sse = math.fsum((b - (fit.intercept + fit.slope * a)) ** 2 for a, b in zip(x, y))
        return math.sqrt(sse / (len(x) - 2))
    if name == "FORECAST.LINEAR":
        return fit.intercept + fit.slope * number(args[0])
    return fit.slope if name == "SLOPE" else fit.intercept


def _round(name, args):
    value = Decimal(str(number(args[0])))
    digits = int(number(args[1])) if len(args) == 2 else 0
    if abs(digits) > 308:
        raise SpreadsheetFormulaError("Choose a realistic number of decimal places.")
    method = {"ROUND": ROUND_HALF_UP, "ROUNDUP": ROUND_UP, "ROUNDDOWN": ROUND_DOWN, "TRUNC": ROUND_DOWN}[name]
    with localcontext() as context:
        context.prec = 640
        return float(value.quantize(Decimal(1).scaleb(-digits), rounding=method))


def _join(name, args):
    separated = name == "TEXTJOIN"
    delimiter = as_text(args[0]) if separated else ""
    skip = separated and number(args[1])
    parts = []
    length = 0
    for item in args[2:] if separated else args:
        for value in _list(item) if name != "CONCATENATE" else [item]:
            text = as_text(value)
            if skip and not text:
                continue
            length += len(text) + (len(delimiter) if parts else 0)
            if length > 4096:
                raise SpreadsheetFormulaError("The text result is too long.")
            if text or delimiter:
                parts.append(text)
    return delimiter.join(parts)


def _substitute(args):
    text, old, new = map(as_text, args[:3])
    if not old:
        return text
    if len(args) == 3:
        if len(text) + text.count(old) * (len(new) - len(old)) > 4096:
            raise SpreadsheetFormulaError("The text result is too long.")
        return text.replace(old, new)
    instance = int(number(args[3]))
    if instance < 1:
        raise SpreadsheetFormulaError("Choose a positive occurrence number, starting at 1.")
    pos = 0
    for _ in range(instance):
        start = text.find(old, pos)
        if start < 0:
            return text
        pos = start + len(old)
    return text[:start] + new + text[pos:]


def _normal(name, args):
    standard = name.startswith("NORM.S.")
    x = number(args[0])
    mu, sigma = (0., 1.) if standard else (number(args[1]), number(args[2]))
    if sigma <= 0:
        raise SpreadsheetFormulaError("Use a standard deviation greater than zero.")
    if name == "STANDARDIZE":
        return (x-mu) / sigma
    dist = statistics.NormalDist(mu, sigma)
    if name.endswith("INV"):
        if not 0 < x < 1:
            raise SpreadsheetFormulaError("Use a probability strictly between 0 and 1.")
        return dist.inv_cdf(x)
    return dist.cdf(x) if number(args[-1]) else dist.pdf(x)


def _student(name, args):
    from scipy import stats

    if name == "CONFIDENCE.T":
        alpha, sd, size = map(number, args)
        size = int(size)
        if not 0 < alpha < 1 or sd <= 0 or size < 2:
            raise SpreadsheetFormulaError("Use alpha between 0 and 1, a positive standard deviation and at least two values.")
        return float(stats.t.isf(alpha / 2, size - 1)) * sd / math.sqrt(size)
    tails, kind = (int(number(arg)) for arg in args[2:])
    if tails not in (1, 2) or kind not in (1, 2, 3):
        raise SpreadsheetFormulaError("Choose 1 or 2 tails and test type 1, 2 or 3.")
    a, b = map(_list, args[:2])
    if kind == 1:
        if len(a) != len(b) or len(_numeric(a)) != len(a) or len(_numeric(b)) != len(b):
            raise SpreadsheetFormulaError("For paired data, select equal ranges with both measurements in every pair.")
        a, b = [x-y for x, y in zip(a, b)], None
    else:
        a, b = _numeric(a), _numeric(b)
    if len(a) < 2 or (b is not None and len(b) < 2):
        raise SpreadsheetFormulaError("T.TEST needs at least two values per sample.")
    if min(a) == max(a) and (b is None or min(b) == max(b)):
        raise SpreadsheetFormulaError("No variation to estimate a standard error.")
    result = stats.ttest_1samp(a, 0) if b is None else stats.ttest_ind(a, b, equal_var=kind == 2)
    return float(result.pvalue) * tails / 2


def _count_choices(name, args):
    n = int(number(args[0]))
    k = n if name == "FACT" else int(number(args[1]))
    if not 0 <= k <= n or (name == "PERMUT" and not n):
        raise SpreadsheetFormulaError("Use nonnegative counts and choose no more items than are available.")
    # Bound the integer work before computing factorials of user-supplied numbers.
    if (min(k, n-k) > 1024 if name == "COMBIN" else k > 170):
        raise SpreadsheetFormulaError("The result is too large for a spreadsheet number.")
    return float(math.comb(n, k) if name == "COMBIN" else math.perm(n, k))


def calculate(name, args):
    """Arguments are already resolved, except for lazy tests and position functions."""
    name = ALIASES.get(name, name)
    if name in _UNARY:
        return _UNARY[name](number(args[0]))
    if name == "PI":
        return math.pi
    if name == "RAND":
        return random.random()
    if name == "RANDBETWEEN":
        bottom, top = map(number, args)
        if not all(n.is_integer() and abs(n) < 2**53 for n in (bottom, top)) or bottom > top:
            raise SpreadsheetFormulaError("Use two whole numbers, with the smaller number first.")
        return random.randint(int(bottom), int(top))
    if name in ("FACT", "COMBIN", "PERMUT"):
        return _count_choices(name, args)
    if name in ("TRUE", "FALSE"):
        return name == "TRUE"
    if name in ("ISEVEN", "ISODD"):
        return int(number(args[0])) % 2 == (name == "ISODD")
    if name == "QUOTIENT":
        return math.trunc(number(args[0]) / number(args[1]))
    if name in ("ROUND", "ROUNDUP", "ROUNDDOWN", "TRUNC"):
        return _round(name, args)
    if name == "LOG":
        return math.log(number(args[0]), number(args[1]) if len(args) == 2 else 10)
    if name == "POWER":
        return math.pow(*map(number, args))
    if name == "MOD":
        return number(args[0]) % number(args[1])
    if name == "ATAN2":
        x, y = map(number, args)
        if x == y == 0:
            raise SpreadsheetFormulaError("The origin has no defined direction.")
        return math.atan2(y, x)
    if name in ("COUNTIF", "SUMIF", "AVERAGEIF", "COUNTIFS", "SUMIFS", "AVERAGEIFS", "MINIFS", "MAXIFS"):
        return _conditional(name, args)
    if name in ("XLOOKUP", "VLOOKUP", "HLOOKUP", "MATCH", "INDEX"):
        return _lookup(name, args)
    if name in ("ROWS", "COLUMNS"):
        return _shape(args[0])[0 if name == "ROWS" else 1]
    if name in ("RANK.EQ", "RANK.AVG"):
        x = number(args[0])
        values = _numeric(_list(args[1]))
        if x not in values:
            raise SpreadsheetFormulaError("The number to rank must be in the range.")
        ascending = len(args) > 2 and number(args[2])
        rank = 1 + sum((v < x if ascending else v > x) for v in values)
        return rank if name == "RANK.EQ" else rank + (values.count(x) - 1) / 2
    if name in ("T.TEST", "CONFIDENCE.T"):
        return _student(name, args)
    if name == "STANDARDIZE" or name.startswith("NORM."):
        return _normal(name, args)
    if name in ("CORREL", "PEARSON", "SLOPE", "INTERCEPT", "RSQ", "FORECAST.LINEAR",
                "COVARIANCE.P", "COVARIANCE.S", "STEYX"):
        return _pairs(name, args)
    if name == "ISTEXT":
        return isinstance(args[0], str)
    if name in ("LEN", "UPPER", "LOWER", "TRIM"):
        text = as_text(args[0])
        if name == "LEN":
            return len(text)
        if name == "TRIM":
            return re.sub(" +", " ", text.strip(" "))
        return text.upper() if name == "UPPER" else text.lower()
    if name in ("LEFT", "RIGHT", "MID"):
        text = as_text(args[0])
        count = int(number(args[-1])) if len(args) > 1 else 1
        start = int(number(args[1])) - 1 if name == "MID" else 0
        if count < 0 or start < 0:
            raise SpreadsheetFormulaError("Start at position 1 or later and use a nonnegative length.")
        if name == "RIGHT":
            return text[-count:] if count else ""
        return text[start:start+count]
    if name in ("CONCAT", "CONCATENATE", "TEXTJOIN"):
        return _join(name, args)
    if name == "SUBSTITUTE":
        return _substitute(args)
    if name == "ISNUMBER":
        return type(args[0]) in (int, float)
    if name == "ISBLANK":
        return args[0] is None
    if name == "NOT":
        return not number(args[0])
    if name == "SUMPRODUCT":
        arrays = [_list(arg) for arg in args]
        if len({_shape(arg) for arg in args}) != 1:
            raise SpreadsheetFormulaError("Use ranges of the same size for SUMPRODUCT.")
        return math.fsum(math.prod(v if type(v) in (int, float) else 0 for v in row) for row in zip(*arrays))
    if name in ("LARGE", "SMALL", "PERCENTILE.INC", "QUARTILE.INC"):
        values = _numeric(_list(args[0]))
        k = number(args[1])
        if name in ("LARGE", "SMALL"):
            if not k.is_integer() or not 1 <= k <= len(values):
                raise SpreadsheetFormulaError("Choose a whole-number position within the range.")
            return sorted(values, reverse=name == "LARGE")[int(k) - 1]
        if name == "QUARTILE.INC":
            if not k.is_integer():
                raise SpreadsheetFormulaError("Choose a whole-number quartile from 0 to 4.")
            k /= 4
        if not values or not 0 <= k <= 1:
            raise SpreadsheetFormulaError("Check the position and choose a range with numbers.")
        return float(np.quantile(values, k))
    values = [v for arg in args for v in _list(arg)]
    if name == "COUNTA":
        return sum(v is not None for v in values)
    if name == "COUNTBLANK":
        return sum(v is None or v == "" for v in values)
    if name in ("AND", "OR", "XOR"):
        logical = [v for v in values if isinstance(v, (bool, int, float))]
        if not logical:
            raise SpreadsheetFormulaError("Use at least one logical test.")
        if name == "XOR":
            return bool(sum(map(bool, logical)) % 2)
        return (all if name == "AND" else any)(logical)
    numbers = _numeric(values)
    if name == "COUNT":
        return len(numbers)
    if name == "SUM":
        return math.fsum(numbers)
    if name == "SUMSQ":
        return math.fsum(v*v for v in numbers)
    if name == "PRODUCT":
        return math.prod(numbers) if numbers else 0
    if name in ("MIN", "MAX"):
        return (min if name == "MIN" else max)(numbers, default=0)
    if name in ("GEOMEAN", "HARMEAN"):
        if not numbers or min(numbers) <= 0:
            raise SpreadsheetFormulaError(f"{name} needs positive numbers.")
        return (statistics.geometric_mean if name == "GEOMEAN" else statistics.harmonic_mean)(numbers)
    if name in ("AVEDEV", "DEVSQ"):
        if not numbers:
            raise SpreadsheetFormulaError(f"{name} needs numeric measurements.")
        mean = statistics.fmean(numbers)
        if name == "AVEDEV":
            return statistics.fmean(abs(x-mean) for x in numbers)
        return math.fsum((x-mean)**2 for x in numbers)
    if name == "MODE.SNGL":
        if len(set(numbers)) == len(numbers):
            raise SpreadsheetFormulaError("No number is repeated in this range.")
        return statistics.mode(numbers)
    if name in ("GCD", "LCM"):
        if not numbers or min(numbers) < 0 or max(numbers) >= 2**53:
            raise SpreadsheetFormulaError(f"{name} needs nonnegative numbers below 2^53.")
        result = 0 if name == "GCD" else 1
        combine = math.gcd if name == "GCD" else math.lcm
        for x in numbers:
            result = combine(result, int(x))
            if result >= 2**53:
                raise SpreadsheetFormulaError("The multiple is too large to represent exactly.")
        return result
    if name in _STATISTICS:
        if len(numbers) < (2 if name.endswith(".S") else 1):
            raise SpreadsheetFormulaError(f"{name} needs more numeric measurements.")
        return _STATISTICS[name](numbers)
    raise SpreadsheetFormulaError(f"Function {name} is not supported.")
