# FigureCheck v0.21.2 Release Notes

Build timestamp: `20260804-170300`

FigureCheck v0.21.2 makes the web spreadsheet and workspace layout easier to understand and control.

## Release highlights

- Renamed the spreadsheet's **Graph** checkbox column to **Highlight** so its purpose is explicit.
- Reworded the spreadsheet guidance to distinguish cell selection from highlighting rows on the figure.
- Added translations for the new Highlight and Panels wording in every supported interface language.
- Added a compact **Panels** menu for showing or hiding Figure, Data table, Reference, and Results.
- Panel visibility is remembered in the browser across sessions.
- **Show all panels** restores the complete layout at any time.
- FigureCheck keeps at least one panel visible and moves to another visible panel when the current one is hidden.
- Pending spreadsheet edits are saved before the Data table panel closes and the figure refreshes.
- Simple mode exposes Figure and Data table controls; Pro mode also exposes Reference and Results.

## Boundaries

- Panel layout preferences are stored in the current browser and do not change a saved project's scientific data.
- The web workspace displays one selected panel at a time; the panel menu controls which panel tabs are available.

## Distribution note

The public web application and local source use v0.21.2. The Windows package remains the most
recent separately built desktop artifact until v0.21.2 is rebuilt and signed.
