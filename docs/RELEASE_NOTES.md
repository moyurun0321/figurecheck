# FigureCheck v0.18.0 Release Notes

Build timestamp: `20260804-114958`

FigureCheck v0.18.0 adds resilient browser autosave, named projects, and optional private
cross-device cloud saves.

## Release highlights

- FigureCheck automatically stores the latest completed web project in IndexedDB without
  requiring an account.
- Users can create, open, and delete named browser saves from the new **Saves** manager.
- A project preserves the full working table, spreadsheet formulas, graph controls, preferences,
  and an optional reference PNG, then restores them into a fresh server session.
- Optional Google sign-in uses Supabase Auth for private cross-device autosaves and named saves.
- Supabase row-level security restricts every project read and write to the signed-in owner.
- Cloud failures never discard a successful browser save, and projects over the 8 MB cloud limit
  remain available locally with a clear explanation.
- A new saving tutorial explains autosave, named projects, privacy, restoration, and limits.

## Distribution note

The public web application and local source use v0.18.0. The Windows package remains the most
recent separately built desktop artifact until v0.18.0 is rebuilt and signed.
