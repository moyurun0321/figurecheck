# FigureCheck v0.26.0 Release Notes

Build timestamp: `20260804-233403`

FigureCheck v0.26.0 improves graph inspection and comparison while retaining the non-destructive project recovery guarantees introduced in v0.25.0.

## Release highlights

- Uses the same selected baseline for plotted outlier markers and the Suggested points list.
- Labels every suggested point with its source row and exact X/Y coordinates.
- Removes stale checked-outlier state when a method or baseline no longer suggests that row.
- Adds compact dual-handle X and Y range selectors to both Simple and Pro modes.
- Keeps manual lower and upper numeric inputs synchronized with each range slider.
- Maps slider movement logarithmically whenever the corresponding axis is logarithmic.
- Adds configurable legend placement and preserves it in exported Python code.
- Applies both X and Y visible ranges consistently to plotted data, fits, statistics, and generated code.
- Allows up to four Figure panes in the modular workspace.
- Automatically freezes each additional Figure pane as an independent snapshot for side-by-side comparison.
- Keeps each frozen Figure pane's image and settings separate through page updates.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v0.26.0. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v0.26.0 as an executable.
