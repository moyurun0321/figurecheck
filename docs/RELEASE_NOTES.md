# FigureCheck v0.21.0 Release Notes

Build timestamp: `20260804-160307`

FigureCheck v0.21.0 makes the web data table behave more like a familiar spreadsheet while
protecting work automatically in the current browser and optional cloud account.

## Release highlights

- Spreadsheet changes save to the active FigureCheck session after a short pause, without a manual
  Apply changes step.
- A successful table save triggers the existing browser autosave and optional private cloud
  autosave, so the saved project contains the latest accepted table and formulas.
- Opening the Figure panel commits any final table edit and refreshes the graph automatically.
- Background-save failures appear beside the spreadsheet status in plain language. Formula errors
  leave the previous accepted table unchanged.
- Users can click, Shift-click, or drag to select a rectangular range of visible cells.
- Ctrl+C or Command+C copies a selected range as tab-separated data that can move between
  FigureCheck, Excel, and Google Sheets.
- Pasting a copied FigureCheck formula adjusts relative cell references for the destination.
- A visible blue fill handle repeats a selected value, range, or formula pattern through nearby
  cells, with a preview before the pointer is released.
- Column renames update current selectors before the next background save, preserving the selected
  plotting columns.
- The learning centre adds a dedicated spreadsheet-editing guide and updates its data, formula,
  and saving instructions to match the automatic workflow.

## Boundaries

- Range selection, pasted blocks, and drag-fill operate on the first 250 rows currently shown by
  the web table. Rows outside that preview remain preserved by table updates.
- Formula copying supports FigureCheck's existing relative A1-style references. The formula engine
  intentionally remains smaller and safer than the complete Excel formula language.
- Browser autosave is local to the browser unless the user signs in for private cloud saving.
  Public web sessions are still held in server memory and may expire after a deployment restart.

## Distribution note

The public web application and local source use v0.21.0. The Windows package remains the most
recent separately built desktop artifact until v0.21.0 is rebuilt and signed.
