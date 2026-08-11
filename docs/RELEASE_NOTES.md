# FigureCheck v1.1.3 Release Notes

Build timestamp: `20260811-085008`

FigureCheck v1.1.3 corrects cubic B-spline fits in short user-defined regions.

## Release highlights

- Balances every user-defined spline region so short intervals are not overwhelmed by longer intervals.
- Adds data-density-aware internal support knots while preserving one twice-differentiable cubic B-spline.
- Copies the exact polynomial pieces created by the fitted B-spline.
- Makes exported Python reproduce the same region-balanced spline as the application.
- Renames spline segment boundaries to spline region boundaries for clearer controls.
- Adds an optional exact slope constraint at a required point for linear, polynomial, Fourier, and cubic B-spline fits.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.1.3. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.1.3 as an executable.
