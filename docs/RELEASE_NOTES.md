# FigureCheck v0.16.0 Release Notes

Build timestamp: `20260804-020907`

FigureCheck v0.16.0 lets users begin a plotting project without preparing a CSV first. The
desktop app, local web companion, and public `figurecheck.app` release now share the same
blank-table creation workflow.

## Release highlights

- A new **Start with blank table** action creates an untitled X/Y workspace with no invented data.
- The desktop opens its built-in table immediately, where rows and columns can be entered,
  added, renamed, or removed before updating the figure.
- The web data table now supports direct cell editing, editable column names, adding rows,
  adding columns, and an explicit **Apply table changes** action.
- Empty draft columns remain selectable as X and Y, while completed numeric entries are
  converted safely before plotting.
- Desktop edits preserve source rows beyond the 300-row editor preview; web edits preserve
  rows beyond the 250-row browser preview.
- Blank-table creation respects the selected Simple/Pro mode, language, and theme.
- The desktop left-panel resize timer is now owned by its Qt widget, preventing a delayed
  callback from running after the panel has closed.

## Scientific scope

FigureCheck does not populate a blank table with sample measurements. Users remain responsible
for the meaning, units, and quality of values they enter. Fit checks, outlier suggestions, and
statistical tests remain advisory and require scientific context.

## Distribution note

The generated Windows v0.15.5 release candidate remains the most recent packaged desktop
artifact until v0.16.0 is rebuilt and signed. The web application runs locally with
`python -m figurecheck.web.app` and is deployed from the same v0.16.0 source.
