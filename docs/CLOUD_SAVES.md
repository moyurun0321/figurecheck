# FigureCheck cloud saves

FigureCheck supports two save locations:

- Browser saves use IndexedDB and work without an account. They remain on that browser until
  its site data is cleared.
- Cloud saves use Supabase Auth and the `figurecheck_projects` table. They are available after
  the same Google account signs in on another device.

## Supabase configuration

Set these environment variables for the web service:

```text
FIGURECHECK_SUPABASE_URL=https://your-project.supabase.co
FIGURECHECK_SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
```

Only a publishable browser key belongs in FigureCheck. Never put a Supabase secret key or
service-role key in the repository, Render's client HTML, or browser storage.

Run `supabase/migrations/20260804_figurecheck_projects.sql` in the Supabase SQL editor. The
migration enables row-level security, denies anonymous database access, and limits every
operation to rows whose `user_id` matches `auth.uid()`.

## Google sign-in

1. In Google Cloud, create an OAuth web client for FigureCheck.
2. Add the callback URL shown by Supabase to the Google client's authorized redirect URIs.
3. In Supabase, open Authentication, Providers, Google and enter the Google client ID and secret.
4. In Supabase URL Configuration, set the site URL to `https://figurecheck.app` and add
   `https://figurecheck.app/auth/callback` plus any required local development callback URLs to
   the redirect allow list. FigureCheck preserves the active project separately and returns to it
   after this stable callback completes.

The browser receives only a normal signed-in user session. Supabase applies row-level security
directly to save-list, save, update, and delete requests.

## Storage behavior

- FigureCheck autosaves locally after a completed graph update.
- Signed-in users also receive a cloud autosave after activity pauses.
- Autosaves use a stable project UUID, so work on one project cannot replace another project's
  autosave.
- On the first save from a newer FigureCheck release, the previous-version autosave is copied to
  a visible recovery record before the current autosave is updated.
- Named saves are written locally and, when signed in, to Supabase.
- Cloud saves are limited to 8 MB each to avoid unexpectedly large browser database writes.
- Browser projects can restore up to the separately configured project-package limit, which is
  64 MB in the production service.
- A project includes the full working table, formulas, removed-outlier history, graph controls,
  preferences, an optional reference PNG, and an integrity record.

Active Render sessions are intentionally temporary. If a deployment ends a session, FigureCheck
recognizes the stale session URL and opens Saved work so the user can restore a browser or cloud
copy. See `docs/DATA_SAFETY.md` for the compatibility and migration rules.
