# Deploy FigureCheck v1.3.1 to figurecheck.app

FigureCheck is a dynamic Python application. It cannot be published as a folder of static
HTML files. The repository includes a production WSGI entry point, Gunicorn configuration,
Docker image, Render Blueprint, and a `/healthz` endpoint for deployment.

## What the public service contains

- The FigureCheck v1.3.1 web interface and calculations
- File-free project creation through the editable built-in data table
- The Simple/Pro startup screen at `/`
- A Windows download action at `/windows`
- A machine-readable health check at `/healthz`
- A 25 MB request limit with friendly error pages
- Browser security headers and a non-root container user
- One Gunicorn process with four threads so in-memory user sessions remain consistent

Active tables and reference images remain in the service's memory. Browser projects use
IndexedDB, and signed-in cloud projects use a Supabase table protected by row-level security.
Active server sessions still disappear when the service restarts, but saved projects restore
into a fresh session. Autosaves are isolated by stable project UUID, and a prior-version recovery
copy is retained before a new release updates an autosave.

## 1. Put the source in a private GitHub repository

Render needs access to a Git repository. Create a private GitHub repository and upload the
contents of this project directory, including:

```text
Dockerfile
render.yaml
requirements-web.txt
deploy/
src/
```

Do not upload `.venv`, `build`, or `output`. They are excluded from the Docker image and are
not needed by the website.

## 2. Create the Render service

1. Sign in to Render and choose **New > Blueprint**.
2. Connect the private GitHub repository.
3. Select the repository's `render.yaml` file and apply the Blueprint.
4. Wait for the Docker build and deployment to finish.
5. Open the assigned `onrender.com` address.
6. Confirm that `/healthz` shows `"status": "ok"` and `"version": "1.3.1"`.

The included Blueprint starts on Render's free plan so deployment cannot create an unexpected
hosting charge. For a public release, move to an instance that remains awake and has enough
memory for pandas, SciPy, scikit-learn, and Matplotlib after the free deployment has been tested.

## 3. Connect figurecheck.app

The domain currently points to four Squarespace A records. After Render has deployed the app:

1. In the Render service, open **Settings > Custom Domains**.
2. Add `figurecheck.app`. Render also prepares `www.figurecheck.app`.
3. In the DNS manager where the domain was purchased, remove these old root A records:

```text
198.49.23.144
198.185.159.144
198.49.23.145
198.185.159.145
```

4. Add the following records. Replace the CNAME target with the exact Render hostname shown
   in the service dashboard if it differs.

| Type | Host | Value |
|---|---|---|
| A | `@` | `216.24.57.1` |
| CNAME | `www` | `figurecheck.onrender.com` |

5. Remove any root or `www` AAAA records during verification.
6. Return to Render and click **Verify** for the custom domain.
7. Wait for DNS propagation and the automatic HTTPS certificate, then open
   `https://figurecheck.app`.

Do not change DNS until the temporary `onrender.com` address has passed the health check and
the upload/plot workflow has been tested.

## 4. Connect the Windows download

The home page at `/` links to the workspace at `/app`. A small Windows launcher opens
the same workspace with the browser's normal profile and web storage. It does not sync
unsaved browser data between different browsers. Keep the separate offline PySide
distribution out of the web container.

For a launcher release, bump the version and timestamp first, then run
`./scripts/build_web_windows.ps1 -PublishAssets` on Windows with .NET Framework 4.x.
Commit the resulting `static/windows/FigureCheck.exe` and `release.json` together.
Only rebuild when the launcher changes. The workspace checks `/release.json` on
launch from the EXE and periodically while visible. Notices are dismissible; no
forced navigation, binary replacement, or changes to user projects.
The file is unsigned. If signing it in the future, update the hash **after** signing.
Check `/windows` and `/windows.sha256` against that hash after deployment. Leave
`FIGURECHECK_WINDOWS_DOWNLOAD_URL` unset unless mirroring that same file with
a corresponding `.sha256.txt` sidecar on an HTTPS host.

For Google Search Console ownership verification, add only the token from Google's meta tag:

```text
FIGURECHECK_GOOGLE_SITE_VERIFICATION=your-verification-token
```

The web page inserts the matching verification meta tag automatically. Submit
`https://figurecheck.app/sitemap.xml` in Search Console after verification.

## 5. Updating the site

With `autoDeployTrigger: commit`, every commit to the connected repository deploys automatically.
Before promoting an update:

```text
pytest
ruff check src tests
```

Visit the temporary Render URL first, test CSV and XLSX uploads, generate a plot, run a fit,
export a figure, and confirm `/healthz`. Then allow the same build to serve the custom domain.
