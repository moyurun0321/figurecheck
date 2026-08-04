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
          <p><strong>Export Python code</strong> creates a Matplotlib script with the current data and settings. <strong>Export statistics</strong> includes release and source provenance with the calculated results.</p>
          <p class="tutorial-note">Open the downloaded result and inspect it at its final size before submitting or publishing it.</p>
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
