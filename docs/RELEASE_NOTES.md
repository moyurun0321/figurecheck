# FigureCheck v0.24.0 Release Notes

Build timestamp: `20260804-191340`

FigureCheck v0.24.0 makes the web workspace and spreadsheet behave more like familiar desktop tools, and makes outlier removal reversible.

## Release highlights

- Replaces the column-name box and **+ Column** action with a blank trailing spreadsheet column.
- Creates that column automatically when its header or cells are used; untouched blank columns are ignored safely.
- Keeps table errors inside the active project instead of returning users to the start screen.
- Keeps existing panes open when a workspace tab is focused or another pane is added.
- Supports up to four panes, with a two-by-two layout when all four are open.
- Makes already-open pane choices visibly unavailable instead of silently doing nothing.
- Adds an adjustable residual-IQR distance from 0.5 to 5 times IQR.
- Adds **Remove all suggested**, reversible removed-row history, **Restore checked**, and **Restore all**.

## Scientific behavior

The IQR setting changes the residual fences around the selected fit or trend. A smaller value flags points closer to the baseline; a larger value is more conservative. Suggested points remain candidates relative to the chosen baseline, not automatically invalid measurements.

## Distribution note

The public web application and local source use v0.24.0. The Windows package remains the most recent separately built desktop artifact until v0.24.0 is rebuilt and signed.
