# Model upgrades without a local PC

GitHub Actions runs model-watch.yml on main at 00:17 UTC. A dev push touching the
monitor tests discovery only. Use Actions > FigureCheck model watch > Run workflow
on main for manual checks. Public pricing discovery needs no credentials.

Set MODEL_TEST_KEY under repository Settings > Secrets and variables > Actions.
Use a separate test-project OpenAI key with model read and Responses access.
Never use the production key. Missing access blocks upgrades, not existing chat.
Check Actions failures and enable GitHub email notifications. GitHub may suspend
scheduled runs after 60 days of public repository inactivity; re-enable in Actions.

A stable numeric successor needs all Standard and Fast price cells at or below
the old rates. This does not cap billed costs. Eligible candidates can trigger
paid synthetic probes (CSV, structured graph axes, reasoning, Fast and web citation).
If a probe fails, disable the workflow or remove the test secret before the next
daily run to avoid repeat charges. No probes while dev differs from main.
One candidate per run. Allow Actions to push to dev; never relax main restrictions.

Review the staged selector, image/PDF import, web research and editing on dev.
Promote only after review. To reject, revert the generated commit on dev and
reconcile branches before resuming. The previous ID remains in Git history.
Store account recovery codes outside the development PC. GitHub does not back up
Render secrets, Supabase data, browser-only projects or local untracked files.
