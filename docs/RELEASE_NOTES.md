# FigureCheck v1.1.2 Release Notes

Build timestamp: `20260810-221411`

FigureCheck v1.1.2 improves legend naming, required-point display, and copied functions.

## Release highlights

- Adds an editable primary data legend label instead of fixing it to `Data`.
- Adds an independent option to hide the required-fit-point marker without removing its mathematical constraint.
- Copies fitted functions as high-precision mathematical equations instead of NumPy program wrappers.
- Uses proper powers, scientific notation, and pi symbols in copied functions.
- Copies Fourier fits as theta-based equations and cubic splines as piecewise polynomial equations.
- Preserves legend and marker-display preferences in local projects, browser/cloud saves, and exported Python.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.1.2. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.1.2 as an executable.
