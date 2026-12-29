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


@pytest.mark.parametrize(("formula", "expected"), [
    ("=STDEV.S($A$1:A$4)", 1.2909944487358056),
    ("=STDEV.P(A1:A4)", 1.118033988749895),
    ("=VAR.S(A1:A4)", 5 / 3),
    ("=VAR.P(A1:A4)", 1.25),
    ("=sumproduct(A1:A4,B1:B4)", 3 + 10 + 36),
    ("=AVERAGEIF(C1:C4,\"Test\",A1:A4)", 2),
    ("=SUMIF(A1:A4,\">=\"&A2,B1:B4)", 14),
    ('=COUNTIF(C1:C4,"test")', 2),
    ('=COUNTIF(B1:B4,"<>")', 3),
    ('=IF(A1=1,"A1","B2")', "A1"),
    ('=IF(C1="test",2,0)', 2),
    ("=IF(AND(A2>=2,B2<>0),A2/B2,1/0)", .4),
    ("=IFERROR(SQRT(-1),7)", 7),
    ("=IFERROR(1/0,0)", 0),
    ("=IF(ISBLANK(B3),5,0)", 5),
    ("=COUNTBLANK(B1:B4)", 1),
    ("=COUNTA(C1:C4)", 4),
    ("=SIN(RADIANS(30))", .5),
    ("=COS(PI())", -1),
    ("=ATAN2(1,1)", .7853981633974483),
    ("=LN(EXP(A2))", 2),
    ("=LOG10(100)+LOG(8,2)", 5),
    ("=25%*A4", 1),
    ("=3^2^2", 81),
    ("=2^3^2", 64),
    ("=-2^2", 4),
    ("=2**3", 8),
    ("=5%2", 1),
    ("=MOD(-4,3)", 2),
    ("=ROUND(-2.5,0)", -3),
    ("=ROUND(1.005,2)", 1.01),
    ("=ROUNDUP(-2.41,1)", -2.5),
    ("=ROUNDDOWN(329,-1)", 320),
    ("=SLOPE(B1:B4,A1:A4)", 2),
    ("=INTERCEPT(B1:B4,A1:A4)", 1),
    ("=CORREL(A1:A4,B1:B4)", 1),
    ("=RSQ(B1:B4,A1:A4)", 1),
    ("=FORECAST.LINEAR(10,B1:B4,A1:A4)", 21),
    ("=PERCENTILE.INC(A1:A4,25%)", 1.75),
    ("=QUARTILE.INC(A1:A4,3)", 3.25),
    ("=SMALL(A1:A4,2)", 2),
    ("=PRODUCT(A1:A4)", 24),
    ("=COUNT(B3)", 0),
    ("=SUM(A:A)", 10),
    ("=SUM($A:$B)", 27),
    ("=IF(true,3,1/0)", 3),
    ("=1.5e-3+10%", 0.1015),
    ('=COUNTIF(C1:C4,"T*")', 2),
    ('=SUMIF(C1:C4,"?ontro?",B1:B4)', 14),
    ('=COUNTIFS(A1:A4,">1",C1:C4,"test")', 1),
    ('=SUMIFS(B1:B4,A1:A4,">1",C1:C4,"control")', 14),
    ('=AVERAGEIFS(B1:B4,A1:A4,">1",C1:C4,"control")', 7),
    ('=MINIFS(A1:A4,C1:C4,"test")', 1),
    ('=MAXIFS(A1:A4,C1:C4,"test")', 3),
    ('=XLOOKUP("control",C:C,B:B)', 5),
    ('=XLOOKUP("absent",C1:C4,B1:B4,"missing")', "missing"),
    ('=XLOOKUP("control",C1:C4,B1:B4,"missing",0,-1)', 9),
    ('=XLOOKUP("t*",C1:C4,A1:A4,"missing",2,-1)', 3),
    ('=XLOOKUP(2.2,A1:A4,B1:B4,"not found",-1)', 5),
    ('=XLOOKUP(2.2,A1:A4,C1:C4,"not found",1)', "Test"),
    ('=VLOOKUP(2,A1:C4,3,FALSE)', "Control"),
    ('=VLOOKUP(2.7,A1:C4,2)', 5),
    ('=HLOOKUP(3,A1:C4,2,FALSE)', 5),
    ('=HLOOKUP(2.5,A1:B4,2,TRUE)', 2),
    ('=VLOOKUP("T*",C1:C4,1,0)', "Test"),
    ('=IFERROR(VLOOKUP(55,A1:C4,2,FALSE),"N/A")', "N/A"),
    ('=IF(ISTEXT(C1),LOWER(C1),"missing")', "test"),
    ('=LEN(C2)', 7),
    ('=MID(C1,2,2)', "es"),
    ('=UPPER(LEFT(C2,3))', "CON"),
    ('=RIGHT(C2)', "l"),
    ('=RIGHT(C2,0)', ""),
    ('=TRIM("  Control   Group   ")', "Control Group"),
    ('=TEXTJOIN(" / ",TRUE,B2:B4,"group")', "5 / 9 / group"),
    ('=TEXTJOIN("-",FALSE,B2:B4)', "5--9"),
    ('=CONCAT(A1:A4," ",C2)', "1234 Control"),
    ('=CONCATENATE(C1,"_",A1)', "Test_1"),
    ('=SUBSTITUTE("a_a_a","a","b",2)', "a_b_a"),
    ('=SUBSTITUTE("a_a_a","a","b")', "b_b_b"),
    ('=INDEX(A1:C4,2,3)', "Control"),
    ('=INDEX(B1:B4,MATCH("Co*",C1:C4,0))', 5),
    ('=MATCH(2.9,A1:A4)', 2),
    ('=COLUMNS(A1:B3)+ROWS(A1:B3)', 5),
    ('=IFERROR(1/0,"")', ""),
    ('=IFS(A1<0,1/0,A1=1,"yes",TRUE,"no")', "yes"),
    ('=ISERROR(1/0)', 1),
    ('=ISERROR("ok")', 0),
    ('=SUM(2:3)', 10),
    ('=SUM($2:$2)', 7),
    ('=SUM($A:$B)', 27),
    ('=COLUMN()*10+ROW()', 41),
    ('=COLUMN(B:D)+ROW(2:3)+ROW(A4)+COLUMN(D1)', 12),
    ('=RANK(2,A1:A4)', 3),
    ('=RANK.EQ(2,A1:B4,1)', 2),
    ('=RANK.AVG(3,A1:B4)', 4.5),
    ('=STEYX(B1:B4,A1:A4)', 0),
    ('=STANDARDIZE(A3,1,2)', 1),
    ('=NORM.S.DIST(0,TRUE)', .5),
    ('=NORM.DIST(1,1,2,FALSE)', .1994711402),
    ('=NORM.S.INV(.975)', 1.959963985),
    ('=NORM.INV(.975,3,2)', 6.91992797),
    ('=COVARIANCE.S(B1:B4,A1:A4)', 14/3),
    ('=COVARIANCE.P(B1:B4,A1:A4)', 28/9),
    ('=T.TEST(A1:A2,B1:B2,2,1)', .1256659164),
    ('=T.TEST(A1:A4,A1:A4,2,3)', 1),
    ('=CONFIDENCE.T(.05,2,9)', 1.53733609),
    ('=COUNTIF(C1:C4,"*e*s*")', 2),
    ('=RANDBETWEEN(-3,-3)', -3),
    ('=CHOOSE(2,1/0,"second",D1)', "second"),
    ('=SWITCH(C1,"Control",1,"test",2,1/0)', 2),
    ('=SWITCH(4,1,"yes",2,"no","other")', 'other'),
    ('=FACT(5)', 120), ('=FACT(0)', 1), ('=COMBIN(10,3)', 120), ('=PERMUT(10,3)', 720),
    ('=GCD(64,30,14)', 2), ('=LCM(A1:A4)', 12),
    ('=ISEVEN(-2.4)', 1), ('=ISODD(-2.4)', 0),
    ('=TRUNC(-12.399,2)', -12.39), ('=TRUNC(123,-1)', 120), ('=QUOTIENT(-7,2)', -3),
    ('=XOR(TRUE(),FALSE(),TRUE())', 0), ('=XOR(TRUE(),FALSE())', 1),
    ('=MODE.SNGL(3,4,4,3)', 3), ('=MODE(A1:A4,4)', 4),
    ('=GEOMEAN(3,12)', 6), ('=HARMEAN(2,6)', 3),
    ('=DEVSQ(A1:A4)', 5), ('=AVEDEV(A1:A4)', 1),
])
def test_sheet_function_examples(formula, expected):
    source = pd.DataFrame({"a": [1, 2, 3, 4], "b": [3, 5, None, 9],
                           "c": ["Test", "Control", "Test", "Control"], "d": [formula, "", "", ""]})
    result = evaluate_spreadsheet_formulas(source)
    assert result.values.iat[0, 3] == (expected if isinstance(expected, str) else pytest.approx(expected))
    assert result.formulas[0, 3] == formula
    assert source.iat[0, 3] == formula


@pytest.mark.parametrize("formula", [
    "=ISERROR(A1)", "=IFS(TRUE,1,TRUE)", "=NORM.INV(0,1,2)", "=STANDARDIZE(1,0,0)", "=SUM(1:2)",
    "=T.TEST(B1:B2,C1,2,1)", "=T.TEST(B1:B2,C1:C2,3,2)", "=COLUMN(3)", "=SLOPE(B1:B2,C1:C2)/0",
    "=IFERROR(A1,0)", "=WEBSERVICE(\"x\")", "=1+__import__('os')", "=A1.__class__",
    "=STDEV.S(B1)", "=2+)", "=SUM(B1:B2", "=LOG10(0)", "=Sheet2!B1",
    "=SUMIFS(B1:B2,B1:B2,1,B1:B2)", "=SUMPRODUCT(B1:C1,B1:B2)", "=INDEX(B1:B2,3)",
    "=VLOOKUP(2,B1:C2,3,0)", "=HLOOKUP(2,B1:C2,0)", "=LEFT(B1,-1)", "=MID(B1,0,1)",
    '=SUBSTITUTE("a","a","b",0)', '=TEXTJOIN(",",0,B1:C2,REPT("abc",9000))',
    "=COUNTIFS(B1:B2,1,B1:C1,3)", "=XLOOKUP(1,B1:B2,C1)", "=XLOOKUP(1,B1:B2,C1:C2,0,5)",
    "=SLOPE(B1:B2,C1)", "=SUMPRODUCT(B1:B2,C1)", "=SUM($A:$A)", "=A99999999999",
    "=1e300^9", "=2^2^2^2^2^2^2^2^2^2^2^2", "=IF(1,1,invalid())",
    "=RAND(2)", "=RANDBETWEEN(2,1)", "=RANDBETWEEN(1.3,4)", "=RANDBETWEEN(1,1e100)",
    "=CHOOSE(0,1,2)", "=SWITCH(1,2,3)", "=GEOMEAN(0,1)", "=HARMEAN(-1,1)", "=MODE(1,2,3)",
    "=FACT(-1)", "=FACT(1e200)", "=PERMUT(12,13)", "=COMBIN(1e90,1e80)", "=GCD(-2,4)", "=LCM(1e50,3)",
])
def test_incomplete_unsafe_or_misleading_formulas_fail_without_editing(formula):
    original = pd.DataFrame([[formula, 3, 4], [0, 4, 6]])
    with pytest.raises(SpreadsheetFormulaError):
        evaluate_spreadsheet_formulas(original)
    assert original.iloc[0, 0] == formula


def test_random_draws_are_independent_and_cached_per_referenced_cell(monkeypatch):
    draws = iter([.3, .8, .1, .7])
    monkeypatch.setattr("figurecheck.core.sheet_functions.random.random", lambda: next(draws))
    def upper(low, high):
        assert (low, high) == (-2, 6)
        return high
    monkeypatch.setattr("figurecheck.core.sheet_functions.random.randint", upper)
    source = pd.DataFrame([["=B1+B1", "=Rand()", "=RANDOM()", "=RAND()-RAND()"],
                           [-2, 6, "=RANDBETWEEN(A2,B2)", "=IF(0,RAND(),C2)"]])
    result = evaluate_spreadsheet_formulas(source)
    assert list(result.values.iloc[0]) == pytest.approx([.6, .3, .8, -.6])
    assert list(result.values.iloc[1]) == [-2, 6, 6, 6]


def test_catalog_matches_every_enabled_function():
    from figurecheck.core.sheet_functions import FUNCTIONS, check_arity

    for name, (signature, description) in FUNCTIONS.items():
        assert description and name.isupper()
        required = [p.strip() for p in signature.split(",") if p.strip() and "[" not in p and "..." not in p]
        check_arity(name, len(required))


def test_sorted_lookup_rejects_unsorted_input_and_oversize_text():
    with pytest.raises(SpreadsheetFormulaError, match="Sort"):
        evaluate_spreadsheet_formulas(pd.DataFrame([[3, 8, "=VLOOKUP(2,A1:B2,2)"], [1, 4, ""]]))
    for formula in ('=SUBSTITUTE(B1,"x",B1)', '=CONCAT(B1:B3)', '=TEXTJOIN(B1,0,B1:B3)'):
        with pytest.raises(SpreadsheetFormulaError, match="too long"):
            evaluate_spreadsheet_formulas(pd.DataFrame([[formula, "x"*2050], ["","y"*2050], ["","z"]]))
