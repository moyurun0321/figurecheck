# FigureCheck v0.16.1 Release Notes

Build timestamp: `20260804-091716`

FigureCheck v0.16.1 repairs outlier-removal and download workflows and upgrades the built-in
data editors to behave more like familiar spreadsheet applications.

## Release highlights

- Web outlier choices no longer trigger an automatic page refresh before removal.
- The web removal action bypasses unrelated graph-field validation and disables itself until
  at least one suggested point is checked.
- Browser exports no longer leave FigureCheck behind a blocking loading overlay. Figure,
  Python-code, and statistics downloads provide non-blocking status feedback.
- Desktop outlier removal now matches source row labels consistently whether imported indices
  are stored as numbers or text.
- Desktop figure export runs in a tracked background thread, keeping the window responsive and
  guaranteeing that the busy state is released on success or failure.

## Spreadsheet editor

- Desktop and web tables now use compact spreadsheet grids with fixed row and column headers.
- A selected-cell reference and formula-style value bar make precise edits easier.
- Desktop supports copying, pasting tabular clipboard data, clearing selected cells, and
  keyboard movement between cells.
- Web supports multi-cell pasting from Excel or Google Sheets, arrow-key and Enter navigation,
  row selection, unsaved-edit status, editable column names, and direct cell editing.
- Explicit apply actions keep expensive figure recalculation separate from ongoing table entry.

## Scientific scope

Removing an outlier changes only FigureCheck's working data and never edits the original file.
Outlier suggestions remain relative to the selected trend or fit and are not proof that a point
is invalid.

## Distribution note

The public web application and local source use v0.16.1. The previously generated Windows
package remains the most recent desktop artifact until v0.16.1 is rebuilt and signed.
