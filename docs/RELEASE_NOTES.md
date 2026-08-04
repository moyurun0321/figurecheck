# FigureCheck v1.0.3 Release Notes

Build timestamp: `20260805-001639`

FigureCheck v1.0.3 restores the FigureCheck favicon across the public website.

## Release highlights

- Adds the supplied FigureCheck mark as a packaged web asset.
- Declares standard, shortcut, and Apple touch icons on every generated page.
- Serves both `/favicon.png` and the conventional `/favicon.ico` fallback.
- Versions favicon URLs to bypass stale browser caches after releases.

## Data safety

Every project continues to use separate browser and cloud autosaves, preserved pre-update recovery copies, SHA-256 integrity checks, backward-compatible schema restoration, and non-destructive database migration guards. See `docs/DATA_SAFETY.md` for the full policy and limitations.

## Distribution note

The public web application and local source use v1.0.3. The Windows desktop package remains a separate artifact and must be rebuilt and signed before distributing v1.0.3 as an executable.
