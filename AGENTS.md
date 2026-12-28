# FigureCheck releases

Work on dev. Test each update, then push the tested commit to the dev branch
of moyurun0321/figurecheck for automatic Render staging. Verify the staging
health check and share the preview with the user.

Only promote the reviewed commit to main and tag a release after explicit
user confirmation for that update. Never merge new, unreviewed commits into
a promotion. Verify https://figurecheck.app/healthz after shipping.

Keep production credentials and customer data out of staging. Use synthetic
test data and separate development services.
