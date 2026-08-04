# FigureCheck v0.25.0 Release Notes

Build timestamp: `20260804-225221`

FigureCheck v0.25.0 is a data-safety release designed to keep user work recoverable across deployments and future file-format changes.

## Release highlights

- Gives every project a stable UUID and stores browser and cloud autosaves separately per project.
- Leaves the old single-autosave record untouched for backward recovery.
- Preserves the prior release's autosave as a visible recovery copy before replacing it.
- Never automatically prunes release-recovery copies or named saves.
- Opens Saved work automatically when a Render deployment has ended the URL's in-memory session.
- Makes named saves commit pending spreadsheet edits and fetch a fresh project package.
- Includes removed-outlier history in saved projects.
- Adds SHA-256 integrity records and rejects corrupted or partially modified packages.
- Continues opening legacy schema-version 1 projects that predate integrity records.
- Adds automated protection against destructive Supabase table migrations.

## Data-safety boundary

Active Render sessions remain temporary. Durable recovery comes from browser IndexedDB and, for signed-in users, row-level-security-protected Supabase saves. Clearing browser storage, deleting an account or save, or provider-wide loss still requires an independent backup.

See `docs/DATA_SAFETY.md` for the release policy and compatibility rules.

## Distribution note

The public web application and local source use v0.25.0. The Windows package remains the most recent separately built desktop artifact until v0.25.0 is rebuilt and signed.
