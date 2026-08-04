# FigureCheck v1.0.5 Release Notes

Build timestamp: `20260805-084216`

FigureCheck v1.0.5 fixes axis-range zooming and simplifies fit controls.

## Release highlights

- Starts linear and logarithmic axis views at 105% of the selected data extent.
- Gives range sliders a wider domain so users can zoom inward or outward.
- Expands the slider domain again when a user reaches or types beyond its previous edge.
- Applies selected bounds as real Matplotlib view limits in previews, exports, and generated Python code.
- Shows Degree only for Polynomial fits and Terms only for Fourier fits.
- Hides the complexity control immediately for fit models that do not use it.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.0.5. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.0.5 as an executable.
