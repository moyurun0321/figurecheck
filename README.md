# FigureCheck v1.17.0

FigureCheck is a no-code desktop scientific plotting app. The goal is not to replace Matplotlib. The goal is to let a student or early researcher build a research-grade Matplotlib figure without writing code, then export both the figure and the reproducible Python script.

Visit [FigureCheck](https://figurecheck.app/) or go straight to the [workspace](https://figurecheck.app/app).
The [portable Windows launcher](https://figurecheck.app/windows) opens that same online
workspace in an Edge or Chrome app window, falling back to your default browser.
It needs an internet connection. The unsigned binary may cause a Windows publisher warning.

## What is included

- Native desktop GUI using PySide6
- Startup workspace chooser for Simple mode or the complete Pro toolset
- Background package loading while the workspace and language chooser is open
- Workspace mode switching from Settings without changing the current graph or data
- Live interface translation in English, Japanese, Spanish, French, German,
  Mandarin, Cantonese, and Hindi
- Matplotlib figure canvas embedded inside the app
- CSV, TSV, and XLSX loading with pandas
- Blank-table project creation without importing a data file
- Full-screen web views on phones, with a touch range picker, pinch zoom,
  and portrait and landscape previews independent of export dimensions
- Spreadsheet-style web data table with automatic growth, block undo/redo, drag-to-fill,
  range charting, formula results, background autosave, and live split-pane previews
- Table row/range selection that can be highlighted on the graph
- Dockable and floating Data table, Reference, and Comparison panels for multi-view work
- Multiple X/Y series, categorical splitting, merged groups, and calculated axes
- Scatter, line, and error-bar plots
- Linear, polynomial, exponential, logarithmic, power, Gaussian, sine, Fourier, and cubic-spline fitting
- Optional exact fit-point constraints, including forcing a curve through the origin
- Optional residual panel
- Per-series fits, residual bands, fit diagnostics, and ML-assisted overfitting checks
- Bivariate statistics, X-adjusted two-series comparisons, effect sizes, and outlier tools
- IB-style maximum/minimum-gradient uncertainty checking all included symmetric Y error bars, with editable manual lines, missed-bar highlights, and explicit infeasibility warnings (Y uncertainty only, not a confidence interval)
- Rule-based figure reviewer with plain-language findings
- PNG, JPEG, SVG, and PDF export
- Grouped small-multiple figures with independently fitted panels
- Rename or hide legend entries, and exclude selected outliers from fits while keeping them visible
- Statistical CSV export with source and build provenance
- Reproducible Python code export
- Light, dark, and system themes with adjustable UI size
- Blue Liquid Glass web interface using the official MIT-licensed WebGL renderer:
  refractive surfaces, spring-driven buttons, draggable tab lenses, morphing selects,
  and animated checkbox/slider optics; native Qt desktop styling keeps the blue palette
- Self-hosted, prebuilt browser assets with reduced-motion and non-WebGL fallbacks;
  Node is required only to rebuild the frontend, not to run the Python app
- Local web companion app
- Automatic browser saves, named projects, and optional private Supabase cloud sync
- Search-friendly web learning centre with guides for data, graph design, uncertainty,
  IB Physics gradient work, logarithmic axes, fitting, outliers, comparisons, and exporting
- Searchable, categorized tutorial navigation with compact topic groups
- Sourced science guides for measurement, uncertainty, experimental design, data analysis,
  and lab-report writing, with worked examples and transparent editorial standards
- One-click tutorial practice sessions with editable examples, automatic guided popups, and lesson-specific tabs
- Crawlable scientific example images with descriptive captions and image-sitemap entries
- Production-ready web entry point and Render deployment configuration
- Automated tests for data, fitting, plotting, review, statistics, ML diagnostics, and web behavior
- Windows PyInstaller build script

## Why this stack

| Layer | Choice | Reason |
|---|---|---|
| GUI | PySide6 | Real desktop app with native windows, menus, dialogs, and packaging path |
| Plot backend | Matplotlib | Scientific plotting standard and good publication export |
| Data | pandas | CSV, TSV, XLSX, and tabular data operations |
| Fitting | NumPy + SciPy | Local regression and curve fitting |
| Packaging | PyInstaller | Practical path to a Windows executable folder |

## Run on Windows

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e .[dev,build]
python -m figurecheck.desktop.app
```

Or use:

```bat
run_dev.bat
```

## Run on macOS or Linux

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e '.[dev,build]'
python -m figurecheck.desktop.app
```

Or use:

```bash
./run_dev.sh
```

## Build the Windows launcher

Run `./scripts/build_web_windows.ps1 -PublishAssets` from PowerShell on Windows.
It compiles the portable launcher, packages the brand icon, and records a SHA-256
checksum in the release manifest. See the [deployment notes](docs/WEB_DEPLOYMENT.md).

## Build the separate offline desktop app

Run this on Windows, not inside WSL:

```bat
build_windows.bat
```

The versioned release folder and shareable archive appear at:

```text
output\FigureCheck-v1.17.0-windows\FigureCheck.exe
output\FigureCheck-v1.17.0-windows.zip
output\FigureCheck-v1.17.0-windows.zip.sha256.txt
```

Use the folder build first. A one-file executable is possible later, but scientific Python dependencies usually behave more reliably in folder mode.

For a rebuild using dependencies that are already installed:

```bat
build_windows.bat -SkipInstall
```

## Try the sample data

Open:

```text
sample_data/light_curve.csv
```

Good first settings:

- x column: `time_days`
- y column: `magnitude`
- y-error column: `mag_uncertainty`
- graph type: `Error bar`
- fit model: `Sine`
- show residuals: on
- invert y-axis: on, because astronomical magnitude is brighter when numerically smaller

## Development commands

```bash
pytest
ruff check src tests
```

## Publish the web app

Help chat is available on the home page, in guides, and from the workspace
question mark. It matches English questions to built-in answers and video
chapters in the browser. No AI API key is needed for built-in help.

To enable optional AI help, set `OPENAI_API_KEY` in the Render web service's
Environment and redeploy. Never commit the key or put it in a browser bundle.
Built-in help handles common controls locally. Graph requests and unmatched
questions go to Luna; Terra is an optional retry. Both accept pasted images,
PDFs, CSV, TSV, XLSX and copied cells. For analysis and edits, OpenAI receives
the question, conversation text, plot settings, current attachment and, by default,
the entire current table (uncheck Use current table to opt out). Oversize tables
and conversations are rejected rather than silently truncated. An attached
spreadsheet replaces the current table as context. The tab keeps both sides of
the conversation across refreshes and graph creation until Clear chat, not raw
attachments. Science searches receive only the question and prior web exchanges.
In Chat and Agent, standalone equations such as `Create a graph of y=x^2 from 0 to 10`
open in a separate editable project in the same tab. FigureCheck evaluates
explicit equations with numeric bounds directly, without a model request.
Follow with `On another series, I want y=100-x^2` to add the second curve on
the same X values. The preview verifies the plotted columns before confirming.
Prompts, responses (including evidence and sources) and the chat transcript
can be copied. Editing a prompt sends a new turn without rewriting history.
Requests to OpenAI use store=false. Plot changes are checked and rendered in
place with session-only undo/redo. New datasets open in the same tab in a
separate project. Process-wide caps: 10 attempts per minute,
200 per rolling day, including at most 30 Terra and Sol attempts combined. These reset at restart,
so also monitor provider billing. Remove the key and redeploy to disable AI.

**Build graph with AI** on the start screen accepts prompts, tables and images.
For a legible numeric table, attach it and ask "make this a graph". Check the
transcription against the source in Data table. Repeated trials are retained,
with an editable mean formula when the graph uses their average. A stated
instrument precision is not automatically treated as the error on a mean.
Each additional Y column has its own Error bars selector under Data > Series.

**Agent Mode** is opt-in under **? > Agent** in an open web workspace with AI
and table sharing enabled. Minimize the chat to a floating icon or dock it with
**Add pane > Chat**. The four shortcuts run fixed FigureCheck tasks and send
their results for explanation. Custom tasks use at most two model calls. Luna
can request a second plan from Sol for harder tasks. An invalid plan or repeated
confirmation request can also trigger that retry instead of an explanation.
The agent cannot run arbitrary code. It can review the active series, change
graph settings, compare two visible independent samples, and prepare downloads.
It can also draw gradient limits from Y uncertainties, add reference lines,
bands and curves, and calculate a new column from an existing one across all
rows. The new column is a snapshot. In the same page session, Agent Undo removes
an untouched calculated column and restores the graph; Redo recreates it. Editing
the sheet invalidates column removal to protect new work. Explicit read-only
questions can use analysis tools but cannot apply edits.
Excluding flagged points from a fit or changing numeric cells requires review.
Cell changes use spreadsheet Undo, not graph Undo. Downloads require a click.

Fit selection compares linear, quadratic, cubic and (where valid) logarithmic
and log-log fits by five-fold RMSE on the original Y scale. Distinct X values
are sorted and assigned to folds in turn, keeping repeated X values together.
It needs six distinct X values. This tests interpolation, not forecasting, and
the lowest error among these candidates does not establish a physical law.

The public web build keeps the FigureCheck v1.17.0 interface and runs behind
Gunicorn in a small Docker container. The ready-to-use files are `Dockerfile`,
`render.yaml`, `requirements-web.txt`, and `deploy/gunicorn.conf.py`.

See [`docs/WEB_DEPLOYMENT.md`](docs/WEB_DEPLOYMENT.md) for the complete Render and
`figurecheck.app` DNS procedure. The Windows button downloads the portable launcher.

Browser autosave needs no account. See [`docs/CLOUD_SAVES.md`](docs/CLOUD_SAVES.md) for the
Supabase row-level-security migration and optional Google sign-in setup used by private
cross-device saves.

The learning centre begins at `https://figurecheck.app/tutorial` and links to focused data,
spreadsheet editing, formulas, graph design, error-bar, logarithmic-axis, fitting, outlier,
statistics, export, publication, and saving guides. Each guide includes a self-hosted video,
four seekable steps, a transcript, and an editable practice dataset. The MP4s, JPEG posters,
and step descriptions live in `src/figurecheck/web/static/lessons/`. The browser does not
need to fetch any MP4s to browse the index. The sitemap lists guide images and videos.

The science learning centre at `https://figurecheck.app/science` adds sourced, worked guides
for measurement uncertainty, experimental design, data analysis, and scientific writing. Its
public pages and example images are included automatically in the sitemap.

The production sitemap is available at `https://figurecheck.app/sitemap.xml`, and
`https://figurecheck.app/robots.txt` advertises it to search engines.

## Current limitations

- Statistical results are descriptive and inferential aids, not proof of causation or a substitute for a domain expert.
- The overfitting detector is advisory and trained largely on synthetic examples; residuals and scientific justification still matter.
- Nonlinear fitting does not yet report parameter confidence intervals or propagate measurement uncertainty through fitted parameters.
- The visual 95% residual band is a descriptive +/- 1.96 residual-SD band, not a formal confidence or prediction interval.
- Legacy `.xls` files are not supported; save them as `.xlsx` first.
- The desktop editor previews the first 300 rows and the web editor previews the first 250 rows
  to keep large datasets responsive; table updates preserve rows outside those previews.
- The web grid grows up to 250 rows and 12,000 editable cells for new blocks.
  Larger files can be imported; rows beyond the preview are preserved.
  Supported formulas cover common arithmetic and summary functions, not the complete Excel formula language.
- The web companion supports spreadsheet-style cell and column editing, but direct point picking
  and saved FigureCheck project archives remain desktop-only interactions.
- Public web sessions are held in memory and expire whenever the web service restarts. Uploaded
  tables are not intentionally persisted by FigureCheck.
- Windows executables must be built on Windows, and public distribution still requires publisher code signing to avoid trust warnings.

## Next feature targets

See `docs/ROADMAP.md`.
