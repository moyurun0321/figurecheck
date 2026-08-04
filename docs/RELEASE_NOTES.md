# FigureCheck v0.21.6 Release Notes

Build timestamp: `20260804-180855`

FigureCheck v0.21.6 is an account-state hotfix for Google sign-in.

## Release highlights

- Hides **Sign in with Google** as soon as Supabase confirms an authenticated session.
- Shows **Sign out** in the same account-action position.
- Displays the signed-in account email and confirms that automatic cloud saving is active.
- Prevents the shared button display style from overriding the authentication controls' hidden state.
- Keeps local browser saves available after sign-out.

## Accessibility and behavior

The Saves dialog now presents one unambiguous authentication action at a time. Existing cloud
storage, account isolation, and browser autosave behavior are unchanged.

## Distribution note

The public web application and local source use v0.21.6. The Windows package remains the most
recent separately built desktop artifact until v0.21.6 is rebuilt and signed.
