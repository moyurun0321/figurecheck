"""Append-only calculations shared by the agent preview and the editor commit."""
from __future__ import annotations

from hashlib import sha256
import re

import numpy as np
import pandas as pd

from figurecheck.core.fitting import evaluate_manual_function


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
