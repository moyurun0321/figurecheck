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
- Cloud storage allows 8 MiB per project, up to 200 saves and 100 MiB per account,
  including recovery copies. The database measures the serialized JSON, so a file near
  the limit may require a local copy. The database never deletes projects to make space.
  Over-limit projects can still be read, renamed or reduced.
- Browser projects can restore up to the separately configured project-package limit, which is
  64 MB in the production service.
- A project includes the full working table, formulas, removed-outlier history, graph controls,
  preferences, an optional reference PNG, and an integrity record.

Active Render sessions are intentionally temporary. If a deployment ends a session, FigureCheck
recognizes the stale session URL and opens Saved work so the user can restore a browser or cloud
copy. See `docs/DATA_SAFETY.md` for the compatibility and migration rules.

## Database upgrades

Apply the dated migrations in order. Check the live schema and migration history before
running a script: do not replay changes already installed via the dashboard. Back up and
verify restoration on an isolated database first. The storage migration removes only
TRUNCATE, REFERENCES and TRIGGER from the signed-in role and adds a transactional quota
check. Confirm RLS, four owner-only policies (including both update checks), no anonymous
access, and signed-in CRUD. Never inspect the contents of a user's saves for these checks.

For shared online AI, provision a separate non-admin, non-BYPASSRLS login
`figurecheck_usage` with inheritance, securely set its password and apply the allowance
migration. Its only app role should be `figurecheck_limiter`. Test that it can call
`figurecheck_private.claim_ai_allowance`, cannot read projects or accounts, and browser
roles cannot access the private schema. Keep the private schema out of the Data API.
Attempts contain only SHA-256 buckets and timestamps; entries expire from the rolling
window after 24 hours and are removed by subsequent checks. Never use a database owner
or service-role credential for accounting. See [deployment](WEB_DEPLOYMENT.md).
