# FigureCheck v1.1.0 Release Notes

Build timestamp: `20260810-193447`

FigureCheck v1.1.0 expands fitting tools and corrects the rendering of continuous fitted curves.

## Release highlights

- Adds least-squares cubic splines with user-defined X segment boundaries and automatic defaults.
- Adds safe manual functions of X using arithmetic, powers, common functions, pi, and e.
- Draws polynomial, Fourier, and nonlinear models on dense curves instead of joining sparse fitted points.
- Restores Copy fitted function in Simple mode and copies executable formulas with 12-significant-digit coefficients.
- Shows only the controls relevant to the selected fit model.
- Waits for Enter or focus loss before applying text and number field edits in the web app.
- Preserves spline/manual settings in local projects, browser autosaves, and cloud saves.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.1.0. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.1.0 as an executable.
