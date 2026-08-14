# Deploy FigureCheck v1.2.1 to figurecheck.app

FigureCheck is a dynamic Python application. It cannot be published as a folder of static
HTML files. The repository includes a production WSGI entry point, Gunicorn configuration,
Docker image, Render Blueprint, and a `/healthz` endpoint for deployment.

## What the public service contains

- The FigureCheck v1.2.1 web interface and calculations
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
6. Confirm that `/healthz` shows `"status": "ok"` and `"version": "1.2.1"`.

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

The large Windows build should be stored as a GitHub Release asset or another HTTPS download,
not inside the web container. Once the v1.2.1 Windows package is published, add this environment
variable in **Render > Environment**:

```text
FIGURECHECK_WINDOWS_DOWNLOAD_URL=https://your-download-host/FigureCheck-v1.2.1-windows.zip
```

For Google Search Console ownership verification, add only the token from Google's meta tag:

```text
FIGURECHECK_GOOGLE_SITE_VERIFICATION=your-verification-token
```

The web page inserts the matching verification meta tag automatically. Submit
`https://figurecheck.app/sitemap.xml` in Search Console after verification.

The startup-screen button says **Download for Windows (.exe)**. The recommended release asset is
a ZIP containing `FigureCheck.exe` and its required support files because the current reliable
PyInstaller build uses folder mode. Until the variable is configured, the button displays a
polished availability message instead of a broken link.

## 5. Updating the site

With `autoDeployTrigger: commit`, every commit to the connected repository deploys automatically.
Before promoting an update:

```text
pytest
ruff check src tests
```

Visit the temporary Render URL first, test CSV and XLSX uploads, generate a plot, run a fit,
export a figure, and confirm `/healthz`. Then allow the same build to serve the custom domain.
