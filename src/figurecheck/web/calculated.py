"""Append-only calculations shared by the agent preview and the editor commit."""
from __future__ import annotations

from hashlib import sha256
import re

import numpy as np
import pandas as pd

from figurecheck.core.fitting import evaluate_manual_function


def match_observations(frame: pd.DataFrame, request: dict) -> tuple[pd.DataFrame, str]:
    """Join one public series by X, never by row order. Repeat the checks at commit."""
    from figurecheck.web.image_table import category_label

    if not isinstance(request, dict) or request.keys() != {"source", "name", "observations"}:
        raise ValueError("Choose one series and its matching X column.")
    source, name, pairs = request["source"], request["name"], request["observations"]
    if (not isinstance(source, str) or source not in frame or not isinstance(name, str)
            or not name.isprintable() or not 1 <= len(name) <= 80 or name != name.strip()
            or name.startswith(("=", "+", "-", "@"))):
        raise ValueError("Use an existing X column and a short, plain series name.")
    if name.casefold() in {str(col).casefold() for col in frame}:
        raise ValueError("That column already exists. Choose a different series name.")
    if not isinstance(pairs, list) or not 2 <= len(pairs) <= 250:
        raise ValueError("A series must have 2 to 250 observations.")
    by_x = {}
    named = isinstance(pairs[0], list) and bool(pairs[0]) and isinstance(pairs[0][0], str)
    for pair in pairs:
        if (not isinstance(pair, list) or len(pair) != 2 or
                not (category_label(pair[0]) if named else
                     type(pair[0]) in (float, int) and abs(pair[0]) <= 2**53 - 1)
                or type(pair[1]) not in (float, int)
                or not abs(pair[1]) <= (2**53 - 1 if type(pair[1]) is int else 1e100)):
            raise ValueError("Use matching X values and numeric measurements.")
        if pair[0] in by_x:
            raise ValueError("The source has more than one measurement for the same X value.")
        by_x[pair[0]] = pair[1]
    x = frame[source] if named else pd.to_numeric(frame[source], errors="coerce")
    if x.isna().any() or not x.is_unique or len(x) != len(by_x) or not x.isin(list(by_x)).all():
        raise ValueError("Each X value needs one matching observation. Check for missing or repeated values.")
    updated = frame.copy(deep=False)
    updated[name] = x.map(by_x)
    digest = sha256(pd.util.hash_pandas_object(frame).values.tobytes())
    # The browser serializes 12.0 as 12. Compare the actual numeric pairs on both trips.
    digest.update(repr((tuple(frame), source, name)).encode())
    if named:
        digest.update(repr(sorted((key, float(value)) for key, value in by_x.items())).encode())
    else:
        digest.update(np.asarray(sorted(by_x.items()), dtype="<f8").tobytes())
    return updated, digest.hexdigest()


def derive(frame: pd.DataFrame, request: dict) -> tuple[pd.DataFrame, str]:
    if not isinstance(request, dict) or request.keys() != {"source", "name", "expression"}:
        raise ValueError("Specify a source, new column name and expression.")
    source, name, expression = (request[key] for key in ("source", "name", "expression"))
    if not all(isinstance(v, str) and v.strip() == v and v and v.isprintable() for v in request.values()):
        raise ValueError("Use nonempty names and an expression.")
    if source not in frame.columns or len(name) > 80 or name.startswith(("=", "+", "-", "@")):
        raise ValueError("Use an existing source column and a short, plain new column name.")
    if name.casefold() in {str(col).casefold() for col in frame.columns}:
        raise ValueError("That column already exists. Plot the existing column or choose a new name.")
    if len(expression) > 120 or not re.search(r"\bx\b", expression):
        raise ValueError("Use x for the source values in a formula of up to 120 characters.")
    x = pd.to_numeric(frame[source], errors="coerce").to_numpy(dtype=float, na_value=np.nan)
    valid = np.isfinite(x)
    if not valid.any():
        raise ValueError("The source column has no numeric values.")
    y = np.full_like(x, np.nan)
    try:
        y[valid] = evaluate_manual_function(expression, x[valid])
    except (ArithmeticError, SyntaxError, TypeError, RecursionError, ValueError) as exc:
        raise ValueError("The formula must be defined for every numeric source value.") from exc
    if np.any(np.abs(y[valid]) > 1e100):
        raise ValueError("Calculated values exceed the plotting range.")
    updated = frame.copy(deep=False)
    updated[name] = y
    digest = sha256(pd.util.hash_pandas_object(frame[source]).values.tobytes())
    digest.update(repr(tuple(frame.columns)).encode())
    return updated, digest.hexdigest()
