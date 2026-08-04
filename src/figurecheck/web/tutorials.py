from __future__ import annotations

from dataclasses import dataclass
from html import escape

from figurecheck import __version__
from figurecheck.web.ui import build_label, page


@dataclass(frozen=True)
class Tutorial:
    slug: str
    title: str
    eyebrow: str
    lead: str
    content: str


TUTORIALS = (
    Tutorial(
        slug="getting-started",
        title="Create your first scientific figure",
        eyebrow="Getting started",
        lead=(
            "FigureCheck turns a table of measurements into an editable Matplotlib figure, "
            "with fitting, statistical checks, and reproducible exports available when you need them."
        ),
        content="""
        <section class="tutorial-section">
          <h2>The basic workflow</h2>
          <div class="tutorial-steps">
            <div class="tutorial-step"><span class="tutorial-step-number">1</span><strong>Open or enter data</strong>Import CSV, TSV, or XLSX data, or start with the built-in blank spreadsheet.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">2</span><strong>Choose X and Y</strong>Select the columns that belong on each axis. The figure updates as graph controls change.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">3</span><strong>Refine the graph</strong>Set the graph type, title, labels, colors, axis scales, and final image dimensions.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">4</span><strong>Inspect the result</strong>Add a fit, check residuals and statistics, and review any suggested quality issues.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">5</span><strong>Check unusual points</strong>Highlight possible outliers and decide whether they should remain in the working data.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">6</span><strong>Export</strong>Download the figure, reproducible Python code, or statistical results.</div>
          </div>
        </section>
        <section class="tutorial-section">
          <h2>Simple mode and Pro mode</h2>
          <p><strong>Simple mode</strong> keeps the most common plotting, table, outlier, and export tools visible. <strong>Pro mode</strong> adds advanced series controls, fitting diagnostics, and statistical comparisons.</p>
          <p>You can change modes later in Settings without discarding the current table or graph.</p>
        </section>
        <section class="tutorial-section">
          <h2>What FigureCheck does not decide for you</h2>
          <p>FigureCheck helps you inspect evidence; it does not determine which scientific model is true. A high R², an outlier suggestion, or a machine-learning warning must be interpreted in the context of the experiment.</p>
          <p class="tutorial-note tutorial-warning">Removing a point changes only FigureCheck's working copy. Keep the original data and document a scientific reason for every exclusion.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="data-and-series",
        title="Prepare data and build series",
        eyebrow="Data and series",
        lead=(
            "Use the spreadsheet to correct values, combine related measurements, and decide which "
            "observations belong to each visible series."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Open a file or begin from scratch</h2>
          <p>FigureCheck accepts CSV, TSV, TAB, and XLSX files. The first row should contain column names, and each later row should represent one observation.</p>
          <p>Without a file, choose <strong>Start with blank table</strong>. Paste blocks copied from Excel or Google Sheets, add rows or columns, then choose <strong>Apply changes</strong> to update the figure.</p>
        </section>
        <section class="tutorial-section">
          <h2>Choose axes and series</h2>
          <h3>X and Y columns</h3>
          <p>X is normally the independent variable and Y is the measured response. Changing the Y column also updates the suggested Y-axis label.</p>
          <h3>Multiple measurements</h3>
          <p>Add more Y columns when several measurements share an X scale. When later Y columns use a different X column, assign that X column to the corresponding section of the table.</p>
          <h3>Split and merge groups</h3>
          <p>Choose a categorical column to separate one measurement into series such as Control and Treatment. Related category values can be merged under a clearer group name.</p>
        </section>
        <section class="tutorial-section">
          <h2>Highlight and remove rows</h2>
          <p>Check rows in the spreadsheet to highlight their points on the graph. In Stats, suggested outliers can be reviewed individually and removed only after you select them.</p>
          <p class="tutorial-note">Outliers are reported relative to the selected fit or baseline. A point far from one model can be reasonable under another model.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="spreadsheet-formulas",
        title="Calculate values with spreadsheet formulas",
        eyebrow="Spreadsheet formulas",
        lead=(
            "Create calculated values directly in the FigureCheck table with familiar cell "
            "references, arithmetic, ranges, and summary functions."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Enter a formula</h2>
          <ol>
            <li>Select a spreadsheet cell.</li>
            <li>Type a formula beginning with <strong>=</strong> in the cell or formula bar.</li>
            <li>Choose <strong>Apply changes</strong> or <strong>Update figure from table</strong>.</li>
            <li>The cell shows the calculated value; selecting it again reveals the formula in the formula bar.</li>
          </ol>
          <p class="tutorial-note">Cell references use column letters and row numbers. For example, A1 is the first visible cell and C4 is the third column on row four.</p>
        </section>
        <section class="tutorial-section">
          <h2>Common examples</h2>
          <ul>
            <li><strong>=A1+B1</strong> adds two cells. The operators +, -, *, /, %, and ^ are supported.</li>
            <li><strong>=AVERAGE(A1:A10)</strong> calculates the arithmetic mean of a range.</li>
            <li><strong>=SUM(B1:B10)</strong> adds the numeric values in a range.</li>
            <li><strong>=MIN(A1:A10)</strong>, <strong>=MAX(A1:A10)</strong>, and <strong>=MEDIAN(A1:A10)</strong> summarize a range.</li>
            <li><strong>=COUNT(A1:A10)</strong> counts numeric cells and ignores blanks or text.</li>
            <li><strong>=ABS(A1)</strong>, <strong>=SQRT(A1)</strong>, <strong>=POWER(A1, 2)</strong>, and <strong>=ROUND(A1, 2)</strong> perform common calculations.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Formula safety and errors</h2>
          <p>FigureCheck accepts only the documented mathematical operations. Formulas cannot open files, run Python, access the internet, or call arbitrary functions.</p>
          <p>If a formula divides by zero, refers outside the table, or contains a circular reference, FigureCheck keeps the current table and identifies the problem instead of applying partial results.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="better-graphs",
        title="Make a clearer scientific graph",
        eyebrow="Better graphs",
        lead=(
            "A strong graph makes the comparison obvious, represents uncertainty honestly, and "
            "remains readable at the final size."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Start with the scientific question</h2>
          <p>Decide what the reader should compare before choosing colors or fitting a curve. A graph should usually answer one main question rather than display every available variable.</p>
          <ul>
            <li>Use a <strong>scatter plot</strong> to show the relationship between two measured variables.</li>
            <li>Use a <strong>line plot</strong> when observations have a meaningful continuous order, such as time.</li>
            <li>Use <strong>error bars</strong> when each point has measured or estimated uncertainty.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Make labels do real work</h2>
          <ul>
            <li>Use axis labels that name the quantity and unit, such as Temperature (°C).</li>
            <li>Write a short, specific title. Avoid repeating the axis labels as “Y vs X” when the scientific relationship can be named.</li>
            <li>Give series meaningful labels instead of Data 1 or Column B.</li>
            <li>Keep tick labels, legends, and annotations readable at the exported image size.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Represent the evidence honestly</h2>
          <ul>
            <li>Show uncertainty and sample size when they affect interpretation.</li>
            <li>Use logarithmic axes only when multiplicative changes are scientifically meaningful, and label them clearly.</li>
            <li>Do not remove points only because they weaken a trend. Review outliers relative to the model and document exclusions.</li>
            <li>Inspect residuals before accepting a fit. A high R² can coexist with systematic model errors or overfitting.</li>
          </ul>
          <p class="tutorial-note tutorial-warning">A fitted line is a model of the selected data, not proof of the underlying mechanism.</p>
        </section>
        <section class="tutorial-section">
          <h2>Use color and space carefully</h2>
          <p>Use distinct colors to separate meaningful series, but do not rely on color alone. Prefer a restrained palette with strong contrast, avoid crowded legends, and leave enough space around labels and data.</p>
          <p>Before exporting, check the graph in light and dark surroundings and inspect the final PNG, SVG, or PDF at the size where readers will see it.</p>
        </section>
        <section class="tutorial-section">
          <h2>Final checklist</h2>
          <ol>
            <li>Can a reader identify X, Y, units, and groups without guessing?</li>
            <li>Is the chosen graph type appropriate for the measurement and ordering?</li>
            <li>Are uncertainty and excluded data handled transparently?</li>
            <li>Does the fit remain plausible when residuals and validation evidence are considered?</li>
            <li>Are text, markers, and legends readable at final size?</li>
          </ol>
        </section>
        """,
    ),
    Tutorial(
        slug="fits-and-statistics",
        title="Interpret fits and statistical checks",
        eyebrow="Fits and statistics",
        lead=(
            "Fit each visible series independently, inspect validation evidence, and compare groups "
            "without treating a single score as a scientific conclusion."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Fit a selected series</h2>
          <ol>
            <li>Open the Fit tab and select the visible series you want to model.</li>
            <li>Choose a model such as Linear, Polynomial, Exponential, Sine, or Fourier.</li>
            <li>For polynomial or Fourier models, set the degree or number of terms.</li>
            <li>Inspect the curve, residuals, validation signal, and scientific plausibility together.</li>
          </ol>
          <p>Fits remain attached to their own series, so switching series does not combine separated groups or erase completed fits.</p>
        </section>
        <section class="tutorial-section">
          <h2>Read fit quality carefully</h2>
          <ul>
            <li><strong>R²</strong> describes how much variation the fitted curve explains in the selected data. It does not prove the model is correct.</li>
            <li><strong>Pearson r</strong> describes linear association between X and Y. A curved relationship can be strong even when Pearson r is modest.</li>
            <li><strong>Residuals</strong> show what the fit misses. Structured residual patterns often reveal a poor model.</li>
            <li><strong>ML fit signal</strong> estimates underfitting or overfitting from validation behavior. Treat the probability and evidence as guidance, not a verdict.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Compare two series</h2>
          <p>In Stats, choose two visible series. FigureCheck runs distribution and effect-size checks only on those selected series. Use an independent comparison unless observations are intentionally matched pair by pair.</p>
          <p class="tutorial-note tutorial-warning">Statistical significance does not measure practical importance. Report the effect size, uncertainty, sample size, and study design alongside the p-value.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="exporting",
        title="Export a reproducible result",
        eyebrow="Exporting",
        lead=(
            "Set the final dimensions and resolution for the destination, then export the figure "
            "together with the information needed to reproduce or audit it."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Choose an image format</h2>
          <ul>
            <li><strong>PNG</strong> is a reliable default for reports, slides, and online use.</li>
            <li><strong>JPEG</strong> creates smaller files but can soften text and lines.</li>
            <li><strong>SVG</strong> preserves editable vector shapes for compatible design tools.</li>
            <li><strong>PDF</strong> preserves vector output for papers and print workflows.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Preview size versus final size</h2>
          <p>The preview scales down when the screen cannot display the requested image dimensions. Export still uses the original width, height, and resolution settings.</p>
          <p>Set dimensions for the destination first, then adjust the plot size and font size until labels, markers, and legends remain readable.</p>
        </section>
        <section class="tutorial-section">
          <h2>Keep the work reproducible</h2>
          <p><strong>Export Python code</strong> is available in both Simple and Pro mode. It creates a Matplotlib script containing the current data and graph settings, so the figure can be recreated outside FigureCheck.</p>
          <p><strong>Export statistics</strong> includes release and source provenance with the calculated results.</p>
          <p class="tutorial-note">Open the downloaded result and inspect it at its final size before submitting or publishing it.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="saving-work",
        title="Save and reopen your FigureCheck work",
        eyebrow="Saving your work",
        lead=(
            "FigureCheck keeps a recent browser copy automatically and lets you create named "
            "projects, with optional private cloud sync after you sign in."
        ),
        content="""
        <section class="tutorial-section">
          <h2>What a project includes</h2>
          <p>A saved project contains the working data table, spreadsheet formulas, graph and fit controls, display preferences, and an optional reference PNG. Opening it creates a fresh FigureCheck session, so it does not depend on the original server session still being active.</p>
        </section>
        <section class="tutorial-section">
          <h2>Browser autosave</h2>
          <p>After FigureCheck finishes updating a graph, it stores the latest project in this browser. Open <strong>Saves</strong> and choose the browser autosave to continue.</p>
          <p class="tutorial-note">Browser saves do not require an account, but clearing site data or using another browser removes access to them. Create a named save when you reach an important stage.</p>
        </section>
        <section class="tutorial-section">
          <h2>Private cloud saves</h2>
          <ol>
            <li>Open <strong>Saves</strong> and choose <strong>Sign in with Google</strong>.</li>
            <li>Return to the graph and let FigureCheck finish saving.</li>
            <li>Named projects and the latest autosave then appear under <strong>Cloud saves</strong>.</li>
          </ol>
          <p>Sign in with the same Google account on another device to open those projects. Each account can read and change only its own rows in the cloud database.</p>
        </section>
        <section class="tutorial-section">
          <h2>Know the limits</h2>
          <p>Cloud projects are limited to 8 MB each. Larger projects still save in the current browser, and FigureCheck clearly reports when the cloud copy was skipped.</p>
          <p class="tutorial-note tutorial-warning">Autosave protects progress, but it is not a substitute for keeping the original measurements and a documented analysis record.</p>
        </section>
        """,
    ),
)


def tutorial_slugs() -> tuple[str, ...]:
    return tuple(tutorial.slug for tutorial in TUTORIALS)


def render_tutorial_page(slug: str) -> bytes | None:
    tutorial = next((item for item in TUTORIALS if item.slug == slug), None)
    if tutorial is None:
        return None

    current_index = TUTORIALS.index(tutorial)
    next_tutorial = TUTORIALS[current_index + 1] if current_index + 1 < len(TUTORIALS) else None
    navigation_links: list[str] = []
    for item in TUTORIALS:
        active = ' class="active" aria-current="page"' if item.slug == slug else ""
        navigation_links.append(
            f'<a href="/tutorial/{escape(item.slug, quote=True)}"{active}>'
            f"{escape(item.eyebrow)}</a>"
        )
    navigation = "".join(navigation_links)
    next_link = (
        f'<a class="button primary compact" href="/tutorial/{escape(next_tutorial.slug, quote=True)}">'
        f"Next: {escape(next_tutorial.eyebrow)}</a>"
        if next_tutorial is not None
        else '<a class="button primary compact" href="/">Open FigureCheck</a>'
    )
    body = f"""
    <main class="tutorial-page">
      <header class="tutorial-header">
        <div class="tutorial-header-inner">
          <span class="brand-title">FigureCheck</span>
          <span class="version-badge">v{escape(__version__)}</span>
          <div class="tutorial-header-actions">
            <a class="button compact" href="/">Open app</a>
          </div>
        </div>
      </header>
      <div class="tutorial-layout">
        <nav class="tutorial-nav" aria-label="FigureCheck tutorials">
          <strong>Tutorials</strong>
          {navigation}
        </nav>
        <article class="tutorial-content">
          <p class="tutorial-eyebrow">{escape(tutorial.eyebrow)}</p>
          <h1>{escape(tutorial.title)}</h1>
          <p class="tutorial-lead">{escape(tutorial.lead)}</p>
          {tutorial.content}
          <div class="tutorial-next">
            <span>FigureCheck Web {escape(build_label())}</span>
            {next_link}
          </div>
        </article>
      </div>
    </main>
    """
    return page(f"{tutorial.title} | FigureCheck", body).encode("utf-8")
