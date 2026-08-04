# FigureCheck v0.23.0 Release Notes

Build timestamp: `20260804-184509`

FigureCheck v0.23.0 adds multi-pane workspaces, frozen figures, and more automatic uncertainty handling.

## Release highlights

- Replaces the old Panels dropdown with a clear **Add pane** dialog.
- Displays up to three Figure, Data table, Reference, or Results panes together.
- Keeps normal workspace tabs for users who prefer one view at a time.
- Adds per-pane close controls and remembers the pane arrangement during the browser session.
- Adds a right-click Figure menu for freezing the current image, reverting settings to it, or returning to live settings.
- Stores the frozen bitmap so later data and settings changes cannot silently redraw it.
- Automatically changes the graph type to Error bar when an uncertainty column is selected in the web or desktop app.
- Changes the default export resolution to 100 px per 25.4 mm.

## Accessibility and behavior

Adding or closing a Figure-side pane saves pending spreadsheet edits first. Pro-only panes remain
unavailable in Simple mode, and narrow screens keep each pane usable with horizontal workspace scrolling.

## Distribution note

The public web application and local source use v0.23.0. The Windows package remains the most
recent separately built desktop artifact until v0.23.0 is rebuilt and signed.
