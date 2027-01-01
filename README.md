# FigureCheck v27.2.0

Starting in 2027, releases use YY.MAJOR.PATCH. The first release each year
starts at YY.0.0. Major features increment the middle number and reset the
patch to zero. Fixes and small improvements increment the last number.

FigureCheck is a scientific plotting workspace for students and researchers. Start with a table or an editable lab example, fit curves, check assumptions and export a Matplotlib figure or the Python that reproduces it. No code is required.

Visit [FigureCheck](https://figurecheck.app/) or go straight to the [workspace](https://figurecheck.app/app).
The [portable Windows launcher](https://figurecheck.app/windows) opens that same online
workspace in an Edge or Chrome app window, falling back to your default browser.
On [Mac](https://figurecheck.app/mac), use the online workspace directly. On macOS 14 or later,
open it in Safari and choose **File > Add to Dock**. The Windows launcher is unsigned.
The browser workspace is available without installing a launcher.

## Follow the graph

The step counter beside the project name opens a guide specific to the chart. Select a step to go straight to its control and use Next to continue. You can skip optional steps or close the guide without changing the graph.

**View > Code editor** opens **Live code** for the current figure. Change the columns, plot call, fit, labels or style to update the preview. For example, change `ax.scatter(x, y, color='#1f77b4')` to `ax.plot(x, y, color='#1f77b4')` to connect points. **Full Python** shows the standalone Python script for the preview, including the data, for copying or local editing.

To add a drawing without replacing the fit, append a command below `# Custom drawing`:

```python
ax.axhline(np.mean(y), color="red", linestyle="--", label="Mean")
```

Preview changes before applying them. Applied code belongs to one figure and recalculates when the data changes. The editor interprets a limited set of plotting commands, not general Python; see Guide for supported operations. For full Python, export the script and edit it locally. With AI enabled, you can ask it to propose graph code and review both the code and the resulting figure before applying.

## Check the fit

For ordinary polynomial and Fourier fits, the Fit panel compares prediction errors across two rounds of five folds, keeping repeated X values together. It checks endpoints separately. A suggestion names the alternative and how often it predicted better. The original fit stays selected. The result is advisory, not a probability, a test of causation or a forecast.

The classifier uses simulated functions, with separate training, validation and test seeds. Labels compare predictions with the known curve at unseen points, distinguishing error already present on a clean fit from sensitivity to noise. To reproduce the bundled model, run `python scripts/train_overfitting_detector.py --train-samples 18000 --validation-samples 3000 --test-samples 3000 --trees 180 --random-state 2027` in the project environment.

## Try one analysis

Open [the sample light curve](sample_data/light_curve.csv) in the workspace.
Plot `magnitude` against `time_days`, select `mag_uncertainty` for the error bars,
and choose a sine fit. Reverse the vertical axis: smaller magnitudes mean brighter stars.
Turn on residuals to see where the observations differ from the fitted curve.

To reproduce the numerical checks, [install locally](#run-on-windows) and run
`python -m figurecheck.core.validation`. The [validation code](src/figurecheck/core/validation.py)
includes reference regressions and checks the generated Python exports.

**Explore the code:** [Architecture](docs/ARCHITECTURE.md) · [Tests](tests/) ·
[Release history](docs/RELEASE_NOTES.md) · [Data safety](docs/DATA_SAFETY.md)

<details>
<summary>Full feature list</summary>

- Shared web and offline Windows workspace, with a separate legacy PySide6 client
- Setup combines X, Y, extra series and their error bars. Style changes appearance, Fit and Stats analyze the measurements, and Export includes review. Simple mode keeps advanced tools out of the way.
- Named project figures with separate fit settings for every visible series and group
- Portable .figurecheck files, downloadable history, and linked calculations that update with their source
- Custom regression with parameter bounds, fixed values, weighting, validation and interval estimates
- Five-fold model comparison, asymmetric uncertainties, orthogonal line fitting and Monte Carlo propagation
- Built-in local guidance and optional signed-in FigureCheck AI with attachment and edit review
- AI spreadsheet plans select original columns, groups and error bars or add live trial means. Apply an editable graph, then ask about it, change a fit or compare series. Public web search is separate from the private table, and source links travel with research graphs.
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
- Drag workspace tabs to reorder them. Drop a tab near the edge of another view to split the workspace, or drag it away from the strip to open a connected window. The pop-out button does the same thing. Close the window to return.
- Select **Setup > Chart type** to switch views:
  - Use scatter, line or error bars to compare two measurements. Area fills under a line; Step holds each value until the next point.
  - Use a label column and one or more measurements for columns or horizontal bars. Stacked columns and stacked bars show contributions together, with positive and negative values on opposite sides of zero.
  - Select one measurement for a histogram, or compare several with a box plot or violin plot. Wider parts of a violin show where measurements are more concentrated.
- Linear, polynomial, exponential, logarithmic, power, Gaussian, sine, Fourier, and cubic-spline fitting
- Optional exact fit-point constraints, including forcing a curve through the origin
- Optional residual panel
- Per-series fits, residual bands, fit diagnostics, and ML-assisted overfitting checks
- Bivariate statistics, X-adjusted two-series comparisons, effect sizes, and outlier tools
- IB-style minimum/maximum gradient checks, editable limits and explicit warnings when no acceptable line crosses all the included error bars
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
- Editable example on the home page, [lab guides](https://figurecheck.app/science), [numerical checks](https://figurecheck.app/validation) and [release notes](https://figurecheck.app/changelog)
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

</details>

## Why this stack

| Layer | Choice | Reason |
|---|---|---|
| Workspace | Python WSGI, TypeScript and React | Shared browser and Windows Offline interface |
| Legacy client | PySide6 | Original native desktop interface |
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
python -m figurecheck.web.app
```

Open [the local workspace](http://127.0.0.1:8765/app). For the original Qt application use `run_dev.bat` or `python -m figurecheck.desktop.app`.

## Run on macOS or Linux

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e '.[dev,build]'
python -m figurecheck.web.app
```

Open [the local workspace](http://127.0.0.1:8765/app). The legacy Qt client is also available via `bash run_dev.sh`.

## Build the Windows launcher

Run `./scripts/build_web_windows.ps1 -PublishAssets` from PowerShell on Windows.
It compiles the portable launcher, packages the brand icon, and records a SHA-256
checksum in the release manifest. See the [deployment notes](docs/WEB_DEPLOYMENT.md).

## Build the archived Mac launcher (development only)

Run `python scripts/build_web_macos.py --publish-assets` with Go available on PATH and
Pillow installed. This builds a universal macOS application for Apple silicon and Intel,
packages its icon, and checks the executable and archive before publishing the ZIP.
It is not an offline build or an Apple-notarized distribution.

## Build the offline Windows workspace

Use 64-bit Windows with the build dependencies above. From the repository root, run:

~~~powershell
python scripts/build_offline_windows.py --revision 1
# Test the .exe in output/offline-v<version>-<build>-r1/FigureCheck Offline/
python scripts/build_offline_windows.py --revision 1 --archive
~~~

Choose a new revision for each fresh build. Distribute the whole ZIP and SHA-256,
not the executable by itself. See [instructions and privacy](docs/OFFLINE.md).
The separate build_windows.bat script builds the older Qt desktop client.

## Development commands

```bash
python -m pytest
python -m ruff check src tests
python -m figurecheck.core.validation
```

For browser changes, see the [frontend build](frontend/README.md). Run
`pnpm check`, `pnpm test` and `pnpm build` from `frontend/` after installing dependencies.

## Optional AI assistance

The **?** button provides built-in help with no account or API key. On servers configured
for AI, one conversation handles how-to questions, analysis, graph requests and data entry.
A local cell edit such as “set B2 to 3.5” or “append rows (1, 3), (2, 4)” needs no model.
Users see the proposed values and destinations before accepting any edit. Review the source
image or PDF before accepting any transcribed numbers. Chart coordinates are estimates.

Chat supports Markdown tables, LaTeX, code and simple flowcharts. Public graph research
runs separately from graph creation: review cited findings even when the graph is unavailable.
Sol and Astra can use OpenAI Code Interpreter for public graph research. They can calculate
from cited observations or request one or two search-backed public CSV or XLSX files (under
50 MB combined) as OpenAI file inputs. No model code runs on the FigureCheck server. Public
research excludes private attachments and workspace data; comparisons use a separate call.
The app checks the shape, dates and numeric values of calculated output or transcribes a
cited answer. It cannot independently guarantee that the model interpreted the original
records correctly. Inspect the sources and method before relying on values. Function plots
are calculated locally from approved expressions.

Optional AI requires a verified Supabase account. Configure OPENAI_API_KEY on the HTTPS
backend only, never in browser code, desktop packages, project files or Git. Paired
Windows users have a separate short-lived permission for AI only. Both clients share one
server-side usage budget. Each Standard model attempt costs one allowance unit and each
Fast attempt costs two, including retries and follow-up calls. These are not token counts.
Public file calculations reserve an additional model attempt. Hosted tools may incur separate
OpenAI charges for the server operator.
Remote work receives the question and relevant conversation.
Share current table starts checked. Confirm before sending measurements for analysis,
or uncheck it to keep the table out of the request.
Model requests use store=false. This does not imply zero provider retention. The assistant
uses FigureCheck's own calculations for numerical summaries. Suggestions still need review.

See [server access, limits and verification](docs/WEB_DEPLOYMENT.md).

## Interpreting fit comparisons

Fit selection compares linear, quadratic, cubic and (where valid) logarithmic
and log-log fits by five-fold RMSE on the original Y scale. Distinct X values
are sorted and assigned to folds in turn, keeping repeated X values together.
It needs six distinct X values. This tests interpolation, not forecasting, and
the lowest error among these candidates does not establish a physical law.

## Workspace shortcuts

The workspace opens a blank table at full width. Paste values or open a file,
select measurements, then choose **Insert > Chart** or **Make chart**. Double-click
the chart to edit it, or use **Split view** to keep the data visible. The name at
the top is the project name, independent of the figure title and the original file.
**Help > Watch a quick lesson** opens the video player without closing the sheet.

## Publish the web app

The public web build runs behind
Gunicorn in a small Docker container. The ready-to-use files are `Dockerfile`,
`render.yaml`, `requirements-web.txt`, and `deploy/gunicorn.conf.py`.

See [`docs/WEB_DEPLOYMENT.md`](docs/WEB_DEPLOYMENT.md) for the complete Render and
`figurecheck.app` DNS procedure. The Windows button downloads the portable launcher.

Browser autosave needs no account. See [`docs/CLOUD_SAVES.md`](docs/CLOUD_SAVES.md) for the
Supabase row-level-security migration and optional Google sign-in setup used by private
cross-device saves.

The [video library](https://figurecheck.app/tutorial) includes 59 short lessons on data,
spreadsheet editing, formulas, graph design, error bars, logarithmic axes, fitting,
outliers, statistics, exporting and saving work. Each guide includes a self-hosted video,
four seekable steps, captions, a transcript and an editable practice dataset. The MP4s, JPEG posters,
and step descriptions live in `src/figurecheck/web/static/lessons/`. The browser does not
need to fetch any MP4s to browse the index. The sitemap lists guide images and videos.
See [Recording lessons](docs/VIDEOS.md) to refresh just the steps affected by a UI change.

The science learning center at `https://figurecheck.app/science` adds sourced, worked guides
for measurement uncertainty, experimental design, data analysis, and scientific writing. Its
public pages and example images are included automatically in the sitemap.

The production sitemap is available at `https://figurecheck.app/sitemap.xml`, and
`https://figurecheck.app/robots.txt` advertises it to search engines.

## Current limitations

- Statistical results are descriptive and inferential aids, not proof of causation or a substitute for a domain expert.
- The overfitting detector is advisory and trained largely on synthetic examples; residuals and scientific justification still matter.
- Custom nonlinear parameter intervals use a local approximation; strong correlations, boundaries or poor identifiability may make them unreliable. Monte Carlo propagation is for straight-line fits.
- The visual 95% residual band is a descriptive +/- 1.96 residual-SD band, not a formal confidence or prediction interval.
- Legacy `.xls` files are not supported; save them as `.xlsx` first.
- Web and Windows Offline show imported rows in blocks of 250. Enter an address or use Sheet actions > Find in table to jump to other rows. Calculations use the full table. The separate legacy PySide6 editor previews the first 300 rows.
- Paste up to 2,000 rows within the 16,000-cell growth limit. Import larger files. Cut requires a continuous block with all rows loaded so formula references can be updated. Use the sheet menu to sort entire rows, insert rows or columns, or delete unused ones. Structural Undo keeps up to 12 recent steps (8 MB per session); reopen a portable backup for older changes.
  Type `=` and a function prefix, or use the fx list. The editor supports point-and-click ranges, mixed/absolute references (F4), conditional and lookup functions, and descriptive and regression statistics. See [formula examples](https://figurecheck.app/tutorial/spreadsheet-formulas).
  This is a subset of Excel syntax, not an Excel runtime. Workbooks import stored values, not macros or external references. Use text headers: a fully numeric first row is read as measurements.
- Server sessions are temporary. Save a portable copy before clearing browser data. Files contain hidden and removed data, not the AI chat or temporary frozen previews.
- Online AI quotas use shared storage across editions and service restarts. They are not a provider billing cap.
- Windows executables must be built on Windows, and public distribution still requires publisher code signing to avoid trust warnings.

See [release checks and roadmap](docs/ROADMAP.md).
