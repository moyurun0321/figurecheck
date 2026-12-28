# FigureCheck releases

Test each update before pushing to moyurun0321/figurecheck. Render deploys
dev to dev.figurecheck.app and main to figurecheck.app.

Bug fixes have standing approval to ship to dev and main together. If dev
contains unapproved changes, apply just the fix to main and test both
revisions. Never promote unrelated changes with a fix.

For features or mixed updates, push to dev first and share the preview.
Only promote the reviewed revision to main after explicit user confirmation.
Tag releases only when approved. Verify /healthz and the affected workflow
on each site after deployment.

Keep production credentials and customer data out of staging. Use synthetic
test data and separate development services.
