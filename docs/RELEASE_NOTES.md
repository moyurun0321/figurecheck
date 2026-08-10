# FigureCheck v1.1.1 Release Notes

Build timestamp: `20260810-212335`

FigureCheck v1.1.1 adds exact required-point constraints to fitted curves.

## Release highlights

- Adds an optional compact control for requiring a fit to pass through an exact X/Y coordinate.
- Supports common origin constraints by entering X = 0 and Y = 0.
- Applies exact equality-constrained least squares to linear, polynomial, logarithmic, Fourier, and cubic-spline models.
- Uses constrained parameterizations for exponential, power, Gaussian, and sine models.
- Checks manual functions against the required point without silently changing the entered expression.
- Preserves the constraint in local projects, browser/cloud saves, separately fitted series, review calculations, and exported Python.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.1.1. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.1.1 as an executable.
