"""Conservative column pairing for absolute, symmetric measurement errors."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import asdict, dataclass
import re
import unicodedata

import numpy as np
import pandas as pd


# Match tokens, not substrings in ordinary names such as "current", "uncorrected" or "function".
_MARKER = r"err(?:ors?)?|unc(?:ert(?:aint(?:y|ies))?)?|sigma|sd|sem|std(?:dev)?|stdev|standard (?:error|deviation)"
_ERROR = re.compile(rf"\b(?:{_MARKER})\b")
_AXIS = re.compile(rf"\b(?:([xy])(?:{_MARKER})|(?:{_MARKER})([xy]))\b")
_RELATIVE = re.compile(r"\b(?:relative|rel|fractional|percent(?:age)?|pct|upper|lower|plus|minus)\b")
_UNIT = re.compile(r"(?:\(([^()]+)\)|\[([^\[\]]+)\]|\s+/\s*(.+))\s*$")


def _words(text: str) -> str:
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)
    text = text.casefold().replace("±", " sigma ").replace("σ", " sigma ")
    return " ".join(re.findall(r"[^\W_]+", text))


def _parse(column: str) -> tuple[str, str, bool]:
    text = unicodedata.normalize("NFKC", column).strip()
    unit = ""
    # A unit may also be the last token in machine-generated names such as flux_mJy.
    match = _UNIT.search(text)
    suffix_unit = re.search(r"_(mJy|Jy|Hz|kHz|MHz|ms|s|days?|km|cm|mm|m|kg|g|mV|V|K|Pa|kPa|mol|nm|deg)$", text)
    if not match and suffix_unit:
        unit = suffix_unit[1]
        text = text[:suffix_unit.start()]
    if match:
        suffix = next((s.strip() for s in match.groups() if s), "")
        if not _ERROR.search(_words(suffix)):
            unit = re.sub(r"\s+", "", suffix)
            text = text[:match.start()]
    words = _AXIS.sub(lambda m: (m[1] or m[2]) + " err", _words(text))
    if not _ERROR.search(words):
        return words, unit, False
    # "Error in height", "height_err" and "uncertainty of the height" describe the same quantity.
    base = _ERROR.sub(" ", words)
    base = re.sub(r"^\s*(?:(?:of|in|for|on)\s+)?(?:the\s+)?", "", base)
    base = " ".join(re.sub(r"\b(?:absolute|bars?)\b", "", base).split())
    return base, unit, True


@dataclass(frozen=True)
class ErrorHints:
    columns: list[str]
    matches: dict[str, str]
    x: str = ""
    y: str = ""
    generic: str = ""

    def payload(self) -> dict:
        return asdict(self)

    def for_axes(self, x: str, ys: tuple[str, ...]) -> dict[str, str]:
        """Generic 'Error' applies to one Y only; never share sizes across unrelated series."""
        fallback = self.generic if len(ys) == 1 else ""
        axes = (x, *ys)
        result = {}
        for i, col in enumerate(axes):
            alias = self.x if i == 0 else (self.y or fallback) if i == 1 else ""
            error = self.matches.get(col, alias)
            if error and error not in axes:
                result[col] = error
        return result


def error_hints(df: pd.DataFrame, numeric: list[str]) -> ErrorHints:
    """Match names independently of column order. Never guess between competing sizes."""
    headers = {name: _parse(name) for name in numeric}
    errors = [name for name, (_, _, is_error) in headers.items() if is_error]
    names: dict[str, list[str]] = defaultdict(list)
    for col, (base, _, is_error) in headers.items():
        if not is_error:
            names[base].append(col)

    pairs: dict[str, list[str]] = defaultdict(list)
    aliases: dict[str, list[str]] = defaultdict(list)
    for col in errors:
        name, unit, _ = headers[col]
        if "%" in col or _RELATIVE.search(_words(col)):
            continue
        values = df[col].dropna()
        sizes = pd.to_numeric(values, errors="coerce")
        if not len(sizes) or not np.isfinite(sizes).all() or (sizes < 0).any():
            continue
        targets = names.get(name, [])
        if unit and not name:
            targets = [c for c, (_, u, err) in headers.items() if not err and u == unit]
        if targets:
            compatible = [c for c in targets if not unit or not headers[c][1] or headers[c][1] == unit]
            if len(compatible) == 1:
                pairs[compatible[0]].append(col)
        elif name in ("", "x", "y") and not unit:
            aliases[name].append(col)
        elif not name and unit and not any(u for _, u, err in headers.values() if not err):
            aliases[""].append(col)

    def unique(key):
        candidates = aliases.get(key, [])
        return candidates[0] if len(candidates) == 1 else ""

    return ErrorHints(errors, {k: v[0] if len(v) == 1 else "" for k, v in pairs.items()},
                      unique("x"), unique("y"), unique(""))
