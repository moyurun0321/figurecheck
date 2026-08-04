# FigureCheck v1.0.2 Release Notes

Build timestamp: `20260805-000823`

FigureCheck v1.0.2 fixes independent freeze behavior in multi-Figure workspaces.

## Release highlights

- Freezing a Figure pane now affects only that pane.
- Newly added Figure panes always start live and follow the current graph settings.
- Existing frozen panes remain frozen when another Figure pane is added.
- The shared Figure toolbar indicates when any pane is frozen and directs users to the relevant pane header.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.0.2. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.0.2 as an executable.
