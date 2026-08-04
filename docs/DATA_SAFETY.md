# FigureCheck data-safety policy

FigureCheck treats user measurements and saved projects as irreplaceable input. Releases must preserve existing data by default.

## Storage guarantees

- Browser autosaves use a stable project ID, so separate projects cannot overwrite one another.
- Named saves are immutable new records unless the user explicitly deletes them.
- Before an autosave from an older FigureCheck version is replaced, its previous contents are copied to a visible recovery save.
- Browser recovery copies use IndexedDB. Signed-in recovery copies use the user's row-level-security-protected Supabase records.
- Project packages include the active table, formulas, removed-outlier history, controls, reference image, and an SHA-256 integrity record.
- Existing schema-version 1 project files without an integrity record remain supported.
- A Render restart can end an active in-memory session, but the start page detects the expired session URL and opens Saved work for recovery.

## Release rules

1. Never add `DROP TABLE`, `TRUNCATE`, or an unconditional `DELETE FROM` statement to a production migration.
2. Database changes must be additive first. Backfill and validate before removing compatibility code.
3. Old project schemas must remain readable. New fields need safe defaults.
4. A new save must be validated and committed before an older recovery copy can be pruned.
5. Never prune recovery copies or named saves automatically. Deletion requires an explicit user action.
6. Test restoration after deleting the original in-memory session before publishing.

## Limits

Browser data can still be removed when a user clears site storage, uses private browsing, or loses the device. Cross-device durability requires signing in so Supabase cloud autosave is active. No application can guarantee recovery from account deletion, deliberate save deletion, provider-wide loss, or storage corruption without an independent backup.
