# FigureCheck v0.21.3 Release Notes

Build timestamp: `20260804-171720`

FigureCheck v0.21.3 repairs and clarifies Google sign-in for private cloud saves.

## Release highlights

- Added a stable `/auth/callback` endpoint for Supabase and Google OAuth returns.
- Preserves the user's current FigureCheck project URL before leaving for Google.
- Returns users to that project after authentication instead of leaving them on a temporary page.
- Reopens Saved work after a successful sign-in and confirms that automatic cloud saving is active.
- Shows immediate progress while Google is opening and prevents accidental duplicate sign-in clicks.
- Displays clear, user-facing messages when OAuth is cancelled, misconfigured, or returns without a session.
- Handles a missing Supabase redirect URL as an error instead of silently doing nothing.
- Keeps browser saves available even when cloud sign-in is temporarily unavailable.

## Configuration

Supabase's redirect allow list must include `https://figurecheck.app/auth/callback`. The Google OAuth
client continues to use Supabase's own `/auth/v1/callback` URL as its authorized redirect URI.

## Distribution note

The public web application and local source use v0.21.3. The Windows package remains the most
recent separately built desktop artifact until v0.21.3 is rebuilt and signed.
