from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path

from figurecheck import __build_timestamp__, __version__
from figurecheck.web.ui import build_label, page


@dataclass(frozen=True)
class Tutorial:
    slug: str
    title: str
    eyebrow: str
    lead: str
    content: str
    image_filename: str = ""
    image_alt: str = ""
    image_caption: str = ""


@dataclass(frozen=True)
class TutorialSection:
    slug: str
    title: str
    description: str
    tutorial_slugs: tuple[str, ...]


@dataclass(frozen=True)
class TutorialPractice:
    description: str
    button_label: str
    columns: tuple[str, ...]
    rows: tuple[tuple[object, ...], ...]
    query: tuple[tuple[str, str], ...]
    mode: str = "Simple"


@dataclass(frozen=True)
class TutorialTourStep:
    title: str
    text: str
    selector: str = ""
    control_tab: str = ""
    workspace_tab: str = ""
    stats_tab: str = ""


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
          <p>Without a file, choose <strong>Start with blank table</strong>. Paste blocks copied from Excel or Google Sheets, then add rows or columns as needed. FigureCheck saves table edits in the background and refreshes the graph when you return to Figure.</p>
        </section>
        <section class="tutorial-section">
          <h2>Choose axes and series</h2>
          <p>In the spreadsheet, click a column letter to select it. Select X and one or more Y columns, then choose <strong>Make chart</strong>. The first selected column becomes X and the remaining columns become plotted Y series.</p>
          <p>Use <strong>Shift</strong> for a continuous group of columns or <strong>Ctrl</strong>/<strong>Command</strong> to select columns individually. The same toolbar can assign uncertainty or split the points using a categorical column.</p>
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
        slug="spreadsheet-editing",
        title="Select, copy, and fill spreadsheet data",
        eyebrow="Spreadsheet editing",
        lead=(
            "Work with FigureCheck data as a spreadsheet: select ranges, copy and paste blocks, "
            "drag values or formulas into nearby cells, and let changes save automatically."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Select cells and ranges</h2>
          <ul>
            <li>Click a cell to select it. Its reference, such as A1, appears beside the formula bar.</li>
            <li>Hold <strong>Shift</strong> and click another cell, or drag across cells, to select a rectangular range.</li>
            <li>Click a row number to select that visible row.</li>
          </ul>
          <p class="tutorial-note">A blue outline marks the active cell. The lighter area shows every cell included in the current range.</p>
        </section>
        <section class="tutorial-section">
          <h2>Copy and paste like a spreadsheet</h2>
          <ol>
            <li>Select one cell or a range.</li>
            <li>Use <strong>Ctrl+C</strong> on Windows or <strong>Command+C</strong> on macOS.</li>
            <li>Select the destination cell and paste normally.</li>
          </ol>
          <p>Copied blocks use tab-separated rows, so they can move between FigureCheck, Excel, and Google Sheets. Pasting one value into a selected range fills every cell in that range.</p>
        </section>
        <section class="tutorial-section">
          <h2>Drag to fill values or formulas</h2>
          <p>Select a cell or range, then drag the small blue handle at its lower-right corner. FigureCheck repeats the selected pattern through the highlighted destination.</p>
          <p>Relative formula references move with the copied formula. For example, dragging <strong>=A1*2</strong> down one row produces <strong>=A2*2</strong>. Review the filled cells before interpreting the graph.</p>
        </section>
        <section class="tutorial-section">
          <h2>Automatic saving and graph refresh</h2>
          <p>After you pause typing, the table is saved to the current FigureCheck session in the background. Browser autosave then records the updated project, and signed-in users also receive the normal cloud autosave.</p>
          <p>When you open <strong>Figure</strong>, FigureCheck saves any final edit and refreshes the graph from the latest table. A visible status reports Saving, Saved automatically, or a specific formula problem.</p>
          <p class="tutorial-note tutorial-warning">Automatic saving protects the working copy, but it does not replace good scientific records. Keep the original measurements and document corrections or exclusions.</p>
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
            <li>Pause briefly while FigureCheck saves and calculates the table in the background.</li>
            <li>Open <strong>Figure</strong> when you are ready to refresh the graph. Selecting the cell again reveals its formula in the formula bar.</li>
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
          <p>When a formula is copied or dragged to another cell, relative references move with it. Always inspect the resulting references before using the calculated values scientifically.</p>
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
        slug="scatter-plots-and-error-bars",
        title="Create a scientific scatter plot with error bars",
        eyebrow="Scatter plots and uncertainty",
        lead=(
            "Show the relationship between two measured variables while making the uncertainty "
            "and meaning of every point clear."
        ),
        content="""
        <section class="tutorial-section">
          <h2>When a scatter plot is appropriate</h2>
          <p>Use a scatter plot when every marker represents a paired X and Y observation. Do not connect points unless their order is meaningful, such as measurements collected through time or increasing concentration.</p>
          <p>Choose axis limits that show the data without implying a stronger or weaker relationship. Starting at zero is not required for a scatter plot, but any restricted range should remain visually honest and clearly labeled.</p>
        </section>
        <section class="tutorial-section">
          <h2>Choose the correct uncertainty</h2>
          <ul>
            <li><strong>Standard deviation (SD)</strong> describes the spread of observations.</li>
            <li><strong>Standard error of the mean (SEM)</strong> describes uncertainty in an estimated mean and becomes narrower as sample size increases.</li>
            <li><strong>A confidence interval</strong> gives a range produced by a stated procedure, commonly a 95% interval.</li>
          </ul>
          <p class="tutorial-note tutorial-warning">SD, SEM, and confidence intervals answer different questions. Name the quantity in the caption or legend rather than labeling every one as simply "error."</p>
        </section>
        <section class="tutorial-section">
          <h2>Build it in FigureCheck</h2>
          <ol>
            <li>Select the independent measurement as X and the response as Y.</li>
            <li>Select the column containing Y uncertainty under Error bars.</li>
            <li>Use color groups only when the categories represent a real comparison.</li>
            <li>Export and inspect marker, error-bar, and label visibility at the final size.</li>
          </ol>
        </section>
        """,
        image_filename="scientific-scatter-plot-with-error-bars.png",
        image_alt=(
            "Scientific scatter plot of reaction rate against temperature with vertical "
            "measurement error bars and a linear trend"
        ),
        image_caption=(
            "Example: paired measurements with visible uncertainty, descriptive axis labels, "
            "and a restrained fitted trend."
        ),
    ),
    Tutorial(
        slug="uncertainty-calculations",
        title="Calculate measurement and gradient uncertainty",
        eyebrow="Uncertainty calculations",
        lead=(
            "Choose an uncertainty that matches the measurement process, propagate it through "
            "calculations, and estimate gradient bounds from error bars without overstating precision."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Start with what the uncertainty represents</h2>
          <ul>
            <li><strong>Instrument resolution</strong> limits how finely a device can be read. A justified reading uncertainty may be based on the smallest division, display resolution, or manufacturer specification.</li>
            <li><strong>Repeated measurements</strong> show random variation. Standard deviation describes their spread; uncertainty in a mean answers a different question.</li>
            <li><strong>A fitted parameter uncertainty</strong> describes uncertainty from a model and its assumptions. It is not automatically the same as measurement uncertainty.</li>
          </ul>
          <p>State the source and meaning of every uncertainty. Do not choose an uncertainty solely because it produces attractive error bars.</p>
        </section>
        <section class="tutorial-section">
          <h2>Propagate uncertainty through a calculation</h2>
          <ul>
            <li>For a conservative sum or difference, add the absolute uncertainties.</li>
            <li>For a conservative product or quotient, add relative or percentage uncertainties.</li>
            <li>For a power, multiply the relative uncertainty by the absolute value of the power.</li>
            <li>Root-sum-square propagation can be appropriate for independent random uncertainties, but only when its assumptions match the experiment.</li>
          </ul>
          <p class="tutorial-note">Keep extra digits during calculation. Round the uncertainty sensibly at the end, then round the measured value to the same decimal place.</p>
        </section>
        <section class="tutorial-section">
          <h2>Calculate maximum and minimum gradients</h2>
          <p>For symmetric Y error bars, FigureCheck uses the points at the smallest and largest X values. The steepest line joins the lower edge of the left error bar to the upper edge of the right error bar. The shallowest line uses the opposite edges.</p>
          <p><strong>Gradient uncertainty:</strong> &Delta;m = (m<sub>max</sub> - m<sub>min</sub>) / 2</p>
          <p><strong>Percentage uncertainty:</strong> 100 &times; &Delta;m / |m<sub>best</sub>|</p>
          <p class="tutorial-note tutorial-warning">This endpoint method includes symmetric Y uncertainty only. If X has uncertainty, or Y has been transformed or calculated, propagate those uncertainties first or use a method designed for errors in both axes.</p>
        </section>
        <section class="tutorial-section">
          <h2>Use the result in FigureCheck</h2>
          <ol>
            <li>Select X, Y, and the matching Y-error column in Data.</li>
            <li>Open Stats and choose the visible series to inspect.</li>
            <li>Enable <strong>Show maximum and minimum gradient lines on graph</strong> to display the two limiting lines.</li>
            <li>Read the best, minimum, and maximum gradients and the calculated uncertainty.</li>
            <li>Export stat data to preserve the method note and numerical result.</li>
          </ol>
        </section>
        """,
        image_filename="uncertainty-max-min-gradient.png",
        image_alt=(
            "Scientific graph with vertical error bars and best, maximum, and minimum gradient "
            "lines used to estimate slope uncertainty"
        ),
        image_caption=(
            "The endpoint method estimates a range of gradients consistent with the outer edges "
            "of the first and last Y error bars."
        ),
    ),
    Tutorial(
        slug="ib-gradient-uncertainty",
        title="IB Physics guide to uncertainty and max-min gradients",
        eyebrow="IB Physics uncertainty",
        lead=(
            "Present uncertainty, error bars, maximum and minimum gradients, and a concise worked "
            "result suitable for an IB Physics scientific investigation."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Why this method appears in IB Physics</h2>
          <p>IB describes data analysis and the limitations of scientific methods as core parts of Diploma Programme Physics. An official Physics markscheme also demonstrates a maximum-gradient line drawn through opposite error-bar extremes. This guide turns that graphical method into a repeatable calculation.</p>
          <p class="tutorial-note"><a href="https://www.ibo.org/programmes/diploma-programme/curriculum/sciences/physics/">IB Diploma Programme Physics</a> &middot; <a href="https://www.ibo.org/globalassets/new-structure/university-admission/pdfs/subject-guides-documents/hl-mark-scheme-paper-1b--physics.pdf">Official IB Physics markscheme example</a></p>
        </section>
        <section class="tutorial-section">
          <h2>What your graph should communicate</h2>
          <ul>
            <li>Put the independent variable on X and the dependent variable on Y, with quantity and unit in each axis label.</li>
            <li>Include justified uncertainty for measured quantities and explain whether it comes from resolution, repeated trials, or another source.</li>
            <li>Plot error bars when they are meaningful and visible. Explain any bars that are smaller than the plotted marker.</li>
            <li>Use a line of best fit supported by the expected relationship; do not connect measurements point to point unless their sequence is meaningful.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>IB-style max-min gradient working</h2>
          <ol>
            <li>Calculate the best gradient using two well-separated points on the fitted line, not necessarily two raw data points.</li>
            <li>For the maximum gradient, use a line from the lower end of the left endpoint error bar to the upper end of the right endpoint error bar.</li>
            <li>For the minimum gradient, reverse those error-bar extremes.</li>
            <li>Calculate &Delta;m = (m<sub>max</sub> - m<sub>min</sub>) / 2.</li>
            <li>Report the result as m = m<sub>best</sub> &plusmn; &Delta;m, including units.</li>
          </ol>
          <p class="tutorial-note">FigureCheck performs these endpoint calculations from the selected symmetric Y-error column. Keep one worked substitution in your report so the method is auditable.</p>
        </section>
        <section class="tutorial-section">
          <h2>Write the interpretation, not only the arithmetic</h2>
          <p>Explain whether the gradient range supports the expected value or model, identify the dominant sources of uncertainty, and distinguish random spread from systematic limitations. Discuss how a realistic improvement would reduce the important uncertainty.</p>
          <p class="tutorial-note tutorial-warning">Course guidance and teacher instructions take priority. FigureCheck supports the analysis; it does not award marks or guarantee that a particular presentation satisfies an assessment criterion.</p>
        </section>
        """,
        image_filename="uncertainty-max-min-gradient.png",
        image_alt=(
            "IB Physics uncertainty graph showing error bars with best-fit, maximum-gradient, "
            "and minimum-gradient lines"
        ),
        image_caption=(
            "A clear max-min gradient construction makes the uncertainty calculation visible and "
            "easy to audit in a scientific investigation."
        ),
    ),
    Tutorial(
        slug="logarithmic-axes",
        title="Use logarithmic axes without misleading readers",
        eyebrow="Logarithmic axes",
        lead=(
            "Use a log scale when ratios and orders of magnitude matter, and make the transformed "
            "visual interpretation explicit."
        ),
        content="""
        <section class="tutorial-section">
          <h2>What changes on a log axis</h2>
          <p>Equal distances represent equal ratios rather than equal differences. On a base-10 logarithmic axis, moving from 1 to 10 occupies the same distance as moving from 10 to 100.</p>
          <p>Log axes are useful for exponential relationships, multiplicative processes, and measurements spanning several orders of magnitude.</p>
        </section>
        <section class="tutorial-section">
          <h2>Check the data first</h2>
          <ul>
            <li>A standard logarithmic axis cannot display zero or negative values.</li>
            <li>Do not delete zero values silently to make a log plot work.</li>
            <li>State the log base or use tick labels that visibly show the original values.</li>
            <li>Fit interpretation depends on whether the axis is transformed or the underlying values are transformed.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Linear and logarithmic views answer different questions</h2>
          <p>The same measurements can look compressed on a linear axis and well separated on a logarithmic axis. Select the scale from the scientific mechanism and intended comparison, not from whichever version looks more dramatic.</p>
        </section>
        """,
        image_filename="linear-versus-logarithmic-scale.png",
        image_alt=(
            "Side-by-side scientific plots showing the same exponential data on linear and "
            "base-10 logarithmic y axes"
        ),
        image_caption=(
            "The same data on linear and logarithmic axes. A log axis reveals multiplicative "
            "change without altering the observations."
        ),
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
        slug="choosing-a-curve-fit",
        title="Choose a curve fit and detect overfitting",
        eyebrow="Choosing a fit",
        lead=(
            "Match the model to the scientific question, then use residuals and validation evidence "
            "to distinguish useful structure from an unnecessarily flexible curve."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Choose from the mechanism, not only the score</h2>
          <ul>
            <li><strong>Linear</strong> models a constant rate of change.</li>
            <li><strong>Polynomial</strong> models curvature but high degrees can oscillate between observations.</li>
            <li><strong>Exponential</strong> models a response proportional to its current value.</li>
            <li><strong>Sine and Fourier</strong> models repeatable periodic structure when the sampling covers the cycle adequately.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Look beyond training fit</h2>
          <p>An overfit model can have very small error on the observations used to create it and much larger error on held-out observations. FigureCheck's ML signal combines validation behavior with curve-shape evidence, but its probability remains diagnostic guidance rather than proof.</p>
          <p>Underfitting is different: both training and validation errors remain high because the selected model is too simple to capture important structure.</p>
        </section>
        <section class="tutorial-section">
          <h2>Inspect residuals and stability</h2>
          <p>A useful fit normally leaves residuals without a strong pattern. Repeating curves, changing variance, isolated extremes, or large changes after removing one point deserve investigation.</p>
          <p class="tutorial-note tutorial-warning">A higher degree is not automatically a better scientific model. Prefer the simplest model that is plausible, stable, and supported by validation evidence.</p>
        </section>
        """,
        image_filename="polynomial-overfitting-and-residuals.png",
        image_alt=(
            "Comparison of a stable quadratic fit and an oscillating high-degree polynomial fit "
            "with residual plots"
        ),
        image_caption=(
            "A high-degree polynomial can follow noise and create unstable oscillations even when "
            "its training fit looks excellent."
        ),
    ),
    Tutorial(
        slug="outliers-and-data-cleaning",
        title="Review and remove outliers responsibly",
        eyebrow="Outliers and data cleaning",
        lead=(
            "Identify unusual observations relative to a stated baseline, inspect them individually, "
            "and preserve a defensible record of any exclusion."
        ),
        content="""
        <section class="tutorial-section">
          <h2>An outlier is relative to a model</h2>
          <p>For X-Y data, an unusual point is often defined by its residual from a trend rather than by its Y value alone. A point can be extreme relative to a linear model and reasonable relative to a curved model.</p>
          <p>Because the same observations are used to estimate the baseline, an extreme point can pull the fitted curve toward itself. Compare plausible baselines and inspect influential points rather than treating one automatic label as final.</p>
        </section>
        <section class="tutorial-section">
          <h2>Use FigureCheck's selection workflow</h2>
          <ol>
            <li>Choose the series and baseline in Stats.</li>
            <li>Highlight suggested points and select a marker to inspect its row values.</li>
            <li>Check only the observations you intend to remove.</li>
            <li>Remove them from the working copy and compare the revised result with the original.</li>
          </ol>
        </section>
        <section class="tutorial-section">
          <h2>Reasons that can justify exclusion</h2>
          <p>Examples include a documented instrument failure, impossible transcription, failed quality-control criterion established before analysis, or a measurement outside the method's valid range. Disagreement with the hypothesis is not a sufficient reason.</p>
          <p class="tutorial-note tutorial-warning">Keep the original measurements. Report the rule, affected rows, and analysis with and without exclusions when the decision could change the conclusion.</p>
        </section>
        """,
        image_filename="outlier-relative-to-fitted-trend.png",
        image_alt=(
            "Scatter plot showing an observation outside a 95 percent residual band relative to "
            "a fitted curved trend"
        ),
        image_caption=(
            "Suggested outliers are relative to the chosen baseline. The highlighted observation "
            "is unusual for this fitted trend, not universally invalid."
        ),
    ),
    Tutorial(
        slug="comparing-two-groups",
        title="Compare two independent groups statistically",
        eyebrow="Comparing two groups",
        lead=(
            "Compare two visible series with a test that matches the study design, then report the "
            "effect size and uncertainty alongside the p-value."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Start with the study design</h2>
          <p>Use an independent comparison when observations in Series A are not deliberately matched to observations in Series B. Use a paired method only when each point has a meaningful partner, such as before-and-after measurements from the same subject.</p>
        </section>
        <section class="tutorial-section">
          <h2>What the common tests ask</h2>
          <ul>
            <li><strong>Welch's t-test</strong> assesses a difference in means without assuming equal variances.</li>
            <li><strong>Mann-Whitney U</strong> assesses whether values in one independent group tend to rank higher than values in the other.</li>
            <li><strong>Kolmogorov-Smirnov</strong> detects broader differences between two continuous distributions, including shape and spread.</li>
            <li><strong>Effect sizes</strong> describe the magnitude and direction of the observed difference.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>A p-value is not the result by itself</h2>
          <p>Interpret the sample size, overlap, effect size, uncertainty, and measurement process together. When many variables are tested, use a multiple-comparison correction such as Benjamini-Hochberg and distinguish planned tests from exploratory ones.</p>
          <p class="tutorial-note">A small p-value can accompany a scientifically tiny effect, while an important effect can remain uncertain in a small sample.</p>
        </section>
        """,
        image_filename="two-independent-group-distributions.png",
        image_alt=(
            "Violin and point plots comparing two independent scientific measurement groups with "
            "overlap, medians, and sample sizes"
        ),
        image_caption=(
            "Show individual measurements and distribution overlap rather than reporting only two "
            "means or a p-value."
        ),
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
          <p>FigureCheck stores the latest version of each project separately in this browser after graph-control updates and after spreadsheet edits finish saving. Before a newer FigureCheck release replaces an autosave, the previous release is retained as a recovery copy. Open <strong>Saves</strong> to continue from an autosave or recovery copy.</p>
          <p>The spreadsheet status distinguishes unsaved edits, background saving, and a completed automatic save. Opening Figure also commits any final table edit before the graph refreshes.</p>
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
    Tutorial(
        slug="publication-ready-figures",
        title="Prepare a publication-ready scientific figure",
        eyebrow="Publication-ready figures",
        lead=(
            "Design for the final physical size, verify legibility and accessibility, and export a "
            "format appropriate for the journal, report, poster, or presentation."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Set the destination size first</h2>
          <p>Publisher requirements differ, but a single-column figure is often about 85 mm wide and a double-column figure about 170 mm wide. Confirm the actual instructions before submission.</p>
          <p>At 300 DPI, the pixel width is approximately the width in millimetres divided by 25.4 and multiplied by 300. FigureCheck previews oversized output at a smaller screen scale while preserving the requested export dimensions.</p>
        </section>
        <section class="tutorial-section">
          <h2>Make every element survive reduction</h2>
          <ul>
            <li>Inspect text, marker, line, error-bar, and legend size at the final physical width.</li>
            <li>Use direct labels or a compact legend with meaningful series names.</li>
            <li>Use colorblind-friendly distinctions and do not encode the result by color alone.</li>
            <li>Avoid JPEG when crisp text and lines matter; prefer PDF or SVG when accepted.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>Final scientific checks</h2>
          <ol>
            <li>Verify quantities, units, transformations, uncertainty definitions, and sample sizes.</li>
            <li>Check that axis ranges and omitted observations are defensible.</li>
            <li>Open the exported file independently and inspect it at 100%.</li>
            <li>Keep the generated Python code and statistical export with the analysis record.</li>
          </ol>
        </section>
        """,
    ),
    Tutorial(
        slug="csv-to-scatter-plot",
        title="Create a scatter plot from CSV data online",
        eyebrow="CSV plotting",
        lead=(
            "Turn a CSV, TSV, or Excel table into a labeled scientific scatter plot, then "
            "check the data mapping before exporting the result."
        ),
        image_filename="scientific-scatter-plot-with-error-bars.png",
        image_alt="Scientific scatter plot created from tabular CSV data with labeled axes and uncertainty bars",
        image_caption="A CSV table becomes a scientific graph only after X, Y, units, and uncertainty are assigned deliberately.",
        content="""
        <section class="tutorial-section">
          <h2>Structure the data before plotting</h2>
          <p>Keep one variable per column and one observation per row. Put short, unique column names in the first row. A useful table might contain Time, Temperature, Temperature uncertainty, and Treatment. Avoid merged cells, decorative headings, totals, and notes inside the measurement area.</p>
          <p>CSV stores values as plain text, so check decimal separators, missing-value markers, and units after import. FigureCheck also opens TSV and XLSX files when those formats preserve the table more reliably.</p>
        </section>
        <section class="tutorial-section">
          <h2>Assign X, Y, and uncertainty</h2>
          <ol>
            <li>Open the data file and inspect the spreadsheet preview.</li>
            <li>Choose the independent variable as X and the measured response as Y.</li>
            <li>Select an uncertainty column only when every value has a defined scientific meaning.</li>
            <li>Use a category column to split observations into meaningful series.</li>
          </ol>
          <p>FigureCheck updates the graph without modifying the original file. See <a href="/tutorial/data-and-series">Prepare data and build series</a> for multiple Y columns and grouped data.</p>
        </section>
        <section class="tutorial-section">
          <h2>Check before downloading</h2>
          <ul>
            <li>Confirm that no column was interpreted as the wrong axis.</li>
            <li>Include quantity names and units in both axis labels.</li>
            <li>Inspect missing values and unusually distant points rather than silently deleting them.</li>
            <li>Choose final dimensions before judging text, markers, or legend size.</li>
          </ul>
          <p>Continue with <a href="/tutorial/scatter-plots-and-error-bars">scatter plots and error bars</a> or the <a href="/tutorial/publication-ready-figures">publication-ready figure checklist</a>.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="scatter-plot-vs-line-graph",
        title="Scatter plot or line graph: which should you use?",
        eyebrow="Choosing a graph type",
        lead=(
            "Choose between points and connected lines by asking whether the observations are "
            "independent measurements or an ordered continuous sequence."
        ),
        image_filename="scientific-scatter-plot-with-error-bars.png",
        image_alt="Scientific scatter plot showing separate measured observations without misleading connecting lines",
        image_caption="Separate markers emphasize measured observations; connecting lines imply an ordered path between them.",
        content="""
        <section class="tutorial-section">
          <h2>Use a scatter plot for measured relationships</h2>
          <p>A scatter plot shows each observed X-Y pair without claiming what happened between measurements. It is usually the safest choice for calibration data, correlations, repeated samples, and experiments where X values were tested independently.</p>
          <p>A fitted curve is different from joining the points. A fit expresses a model supported by assumptions; point-to-point lines merely follow the measurement order.</p>
        </section>
        <section class="tutorial-section">
          <h2>Use a line graph for a meaningful sequence</h2>
          <p>Connect points when order itself carries information, such as a time series, a continuously sampled sensor trace, or cumulative progress. Sort the X values first. A line that doubles back because rows are unsorted can suggest behavior that never occurred.</p>
          <p>Do not connect unrelated categories or measurements collected from different subjects merely because they appear in adjacent rows.</p>
        </section>
        <section class="tutorial-section">
          <h2>A practical decision rule</h2>
          <ul>
            <li>If the space between observations is unknown, start with scatter.</li>
            <li>If the path and order are observed or scientifically meaningful, consider a line.</li>
            <li>If you need a model, keep the points visible and add a justified fit.</li>
            <li>If uncertainty differs by observation, use error bars with either appropriate presentation.</li>
          </ul>
          <p>Read <a href="/tutorial/choosing-a-curve-fit">how to choose a curve fit</a> before replacing raw observations with a smooth line.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="scientific-axis-labels-and-units",
        title="How to label scientific graph axes and units",
        eyebrow="Axis labels",
        lead=(
            "Write axis labels that identify the measured quantity, its unit, and any "
            "transformation without forcing the reader to guess."
        ),
        content="""
        <section class="tutorial-section">
          <h2>Name the quantity, not the column</h2>
          <p>Replace internal names such as temp_avg or Column B with the quantity a reader understands. Good labels include <strong>Time (s)</strong>, <strong>Mass (kg)</strong>, and <strong>Absorbance at 600 nm</strong>. Keep the same terminology in the graph, caption, and method.</p>
        </section>
        <section class="tutorial-section">
          <h2>Place units consistently</h2>
          <p>Put units in parentheses or after a slash according to the convention required by your course or journal. Do not attach units to every tick label. Dimensionless quantities should be named clearly rather than given invented units.</p>
          <p>If the plotted value is transformed, state it: <strong>log10 concentration</strong> is not the same axis as concentration displayed on a logarithmic scale. The <a href="/tutorial/logarithmic-axes">logarithmic axes guide</a> explains this distinction.</p>
        </section>
        <section class="tutorial-section">
          <h2>Check labels at the final size</h2>
          <ul>
            <li>Use readable wording instead of unexplained abbreviations.</li>
            <li>Keep significant figures in the data, not in an overlong axis title.</li>
            <li>Make the title describe the relationship rather than repeating Y versus X.</li>
            <li>Verify that labels are not clipped in the exported image.</li>
          </ul>
          <p>Use the <a href="/tutorial/better-graphs">clear scientific graph guide</a> for a complete visual checklist.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="standard-deviation-vs-standard-error",
        title="Standard deviation vs standard error on a graph",
        eyebrow="Uncertainty and spread",
        lead=(
            "Distinguish variation among observations from uncertainty in an estimated mean "
            "before choosing error bars or shaded bands."
        ),
        image_filename="scientific-scatter-plot-with-error-bars.png",
        image_alt="Scientific data points with uncertainty bars illustrating that error-bar meaning must be stated",
        image_caption="The visual shape of an error bar does not reveal whether it represents SD, SEM, confidence limits, or measurement uncertainty.",
        content="""
        <section class="tutorial-section">
          <h2>Standard deviation describes spread</h2>
          <p>Sample standard deviation summarizes how far observations typically vary around their sample mean. It describes the observed distribution, not the precision of one instrument reading and not automatically the uncertainty of every plotted point.</p>
        </section>
        <section class="tutorial-section">
          <h2>Standard error describes an estimate</h2>
          <p>The standard error of the mean estimates how precisely the sample mean represents the population mean under the sampling assumptions. For independent observations it is commonly calculated as SD divided by the square root of the sample size. It becomes narrower as the sample size grows, even when the underlying variation is unchanged.</p>
          <p>A confidence interval is generally more interpretable than showing plus or minus one SEM, but its calculation depends on the design and distributional assumptions.</p>
        </section>
        <section class="tutorial-section">
          <h2>Label the uncertainty honestly</h2>
          <ul>
            <li>State SD, SEM, confidence interval, or measurement uncertainty explicitly.</li>
            <li>Report the sample size and whether observations are independent.</li>
            <li>Do not use SEM to make variable data look artificially consistent.</li>
            <li>For individual measurements, use the uncertainty assigned to each measurement rather than a group SEM.</li>
          </ul>
          <p>See <a href="/tutorial/uncertainty-calculations">measurement and gradient uncertainty</a> for propagation and max-min gradient methods.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="interpreting-r-squared-and-correlation",
        title="How to interpret R-squared and Pearson correlation",
        eyebrow="Fit interpretation",
        lead=(
            "Use R-squared and Pearson correlation as limited summaries, not as proof that a "
            "model is correct or that one variable causes another."
        ),
        image_filename="polynomial-overfitting-and-residuals.png",
        image_alt="Polynomial fit and residual plot demonstrating why high R-squared alone cannot establish a good model",
        image_caption="A high fit score can coexist with systematic residuals or unnecessary model complexity.",
        content="""
        <section class="tutorial-section">
          <h2>What R-squared summarizes</h2>
          <p>R-squared compares the fitted residual variation with the variation around the mean in the selected data. Values closer to one indicate that the fitted predictions account for more of that sample variation. The number does not show whether the model form is scientifically justified, whether errors are independent, or whether predictions generalize.</p>
        </section>
        <section class="tutorial-section">
          <h2>What Pearson r summarizes</h2>
          <p>Pearson correlation measures the direction and strength of a linear association. It is sensitive to outliers and can be near zero for a strong curved relationship. Correlation is symmetric: swapping X and Y does not change r, even though a predictive model may change.</p>
        </section>
        <section class="tutorial-section">
          <h2>Read the graph and residuals together</h2>
          <ul>
            <li>Inspect whether residuals show curves, changing spread, or clusters.</li>
            <li>Compare simpler and more complex models on validation data.</li>
            <li>Report uncertainty and the domain over which the fit was evaluated.</li>
            <li>Never interpret association alone as causation.</li>
          </ul>
          <p>Continue with <a href="/tutorial/how-to-read-residual-plot">how to read a residual plot</a> and <a href="/tutorial/choosing-a-curve-fit">how to choose model complexity</a>.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="how-to-read-residual-plot",
        title="How to read a residual plot for curve fitting",
        eyebrow="Residual plots",
        lead=(
            "Use residual patterns to identify bias, missing curvature, changing variance, and "
            "individual observations that a fit score can hide."
        ),
        image_filename="polynomial-overfitting-and-residuals.png",
        image_alt="Residual plot beneath a polynomial curve fit with positive and negative deviations around zero",
        image_caption="Residuals should be interpreted as deviations relative to a chosen model, not as model-free properties of the data.",
        content="""
        <section class="tutorial-section">
          <h2>Residuals are observed minus predicted</h2>
          <p>A positive residual means the observation lies above the fitted value; a negative residual lies below it. The vertical zero line is therefore the model prediction. Residual size has the same Y unit as the plotted response unless it has been standardized.</p>
        </section>
        <section class="tutorial-section">
          <h2>Patterns that deserve attention</h2>
          <ul>
            <li>A broad curve suggests that the model missed systematic curvature.</li>
            <li>A funnel shape suggests that residual variation changes across X.</li>
            <li>Long runs above or below zero can indicate time dependence or group structure.</li>
            <li>One distant residual may be an unusual observation, but its meaning depends on the fitted baseline.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>A random-looking plot is not sufficient proof</h2>
          <p>Residual plots help falsify inadequate models, but they cannot prove a model is true. Check the experimental mechanism, sample size, uncertainty, validation behavior, and plausible alternatives. A very flexible model can force training residuals near zero while predicting new observations poorly.</p>
          <p>Use <a href="/tutorial/outliers-and-data-cleaning">responsible outlier review</a> and <a href="/tutorial/interpreting-r-squared-and-correlation">R-squared interpretation</a> alongside the residual plot.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="t-test-vs-mann-whitney",
        title="Welch t-test vs Mann-Whitney U test",
        eyebrow="Choosing a statistical test",
        lead=(
            "Choose an independent-group comparison by matching the scientific question and "
            "sampling design, then report effect size alongside the p-value."
        ),
        image_filename="two-independent-group-distributions.png",
        image_alt="Two independent group distributions compared using average, rank, and distribution tests",
        image_caption="Different tests ask different questions; disagreement can be informative rather than an error.",
        content="""
        <section class="tutorial-section">
          <h2>Welch's t-test compares means</h2>
          <p>Welch's independent t-test asks whether two population means differ under independent sampling. It does not require equal group variances and is generally preferable to the equal-variance Student t-test when that equality is not established. Strong skew, tiny samples, or influential outliers can still make a mean comparison unstable.</p>
        </section>
        <section class="tutorial-section">
          <h2>Mann-Whitney compares ranks</h2>
          <p>The Mann-Whitney U test asks whether observations from one group tend to rank higher than observations from the other. It is not automatically a test of medians; a median interpretation needs compatible distribution shapes. Tied values and the sampling design also matter.</p>
        </section>
        <section class="tutorial-section">
          <h2>Use several pieces of evidence</h2>
          <ul>
            <li>Plot both distributions and report group sizes.</li>
            <li>Use Welch when the scientific question concerns average values.</li>
            <li>Use Mann-Whitney when an ordered rank comparison is meaningful.</li>
            <li>Report Hedges' g or a rank effect size, not only statistical significance.</li>
            <li>Do not use a paired test unless observations were intentionally matched.</li>
          </ul>
          <p>FigureCheck runs complementary tests for two selected visible series. See the broader <a href="/tutorial/comparing-two-groups">independent-group comparison guide</a> for KS tests, multiple evidence, and limitations.</p>
        </section>
        """,
    ),
)


LINEAR_PRACTICE_COLUMNS = ("Time (s)", "Measurement", "Uncertainty", "Group")
LINEAR_PRACTICE_ROWS = (
    (1, 2.2, 0.35, "Control"),
    (2, 4.1, 0.30, "Treatment"),
    (3, 5.8, 0.40, "Control"),
    (4, 8.2, 0.35, "Treatment"),
    (5, 10.1, 0.45, "Control"),
    (6, 12.0, 0.40, "Treatment"),
    (7, 14.3, 0.50, "Control"),
    (8, 15.9, 0.45, "Treatment"),
)

CURVE_PRACTICE_COLUMNS = ("Input", "Response", "Uncertainty")
CURVE_PRACTICE_ROWS = (
    (0, 1.1, 0.5),
    (1, 2.0, 0.5),
    (2, 5.2, 0.6),
    (3, 9.8, 0.7),
    (4, 17.1, 0.8),
    (5, 26.2, 0.9),
    (6, 48.0, 1.0),
    (7, 50.1, 1.1),
    (8, 65.0, 1.2),
)

LOG_PRACTICE_COLUMNS = ("Step", "Signal")
LOG_PRACTICE_ROWS = (
    (1, 1.0),
    (2, 3.2),
    (3, 10.0),
    (4, 31.6),
    (5, 100.0),
    (6, 316.2),
    (7, 1000.0),
)

GROUP_PRACTICE_COLUMNS = ("Observation", "Measurement", "Group")
GROUP_PRACTICE_ROWS = (
    (1, 8.1, "Control"),
    (2, 8.6, "Control"),
    (3, 9.0, "Control"),
    (4, 9.3, "Control"),
    (5, 9.8, "Control"),
    (6, 10.1, "Control"),
    (1, 10.0, "Treatment"),
    (2, 10.6, "Treatment"),
    (3, 10.9, "Treatment"),
    (4, 11.3, "Treatment"),
    (5, 11.8, "Treatment"),
    (6, 12.2, "Treatment"),
)


def _practice(
    description: str,
    button_label: str,
    *,
    tab: str,
    workspace: str = "figure",
    mode: str = "Simple",
    dataset: str = "linear",
    extra_query: tuple[tuple[str, str], ...] = (),
) -> TutorialPractice:
    datasets = {
        "linear": (LINEAR_PRACTICE_COLUMNS, LINEAR_PRACTICE_ROWS, "Time (s)", "Measurement"),
        "curve": (CURVE_PRACTICE_COLUMNS, CURVE_PRACTICE_ROWS, "Input", "Response"),
        "log": (LOG_PRACTICE_COLUMNS, LOG_PRACTICE_ROWS, "Step", "Signal"),
        "groups": (GROUP_PRACTICE_COLUMNS, GROUP_PRACTICE_ROWS, "Observation", "Measurement"),
    }
    columns, rows, x_col, y_col = datasets[dataset]
    query = (
        ("workspace", workspace),
        ("active_tab", tab),
        ("x_col", x_col),
        ("y_col", y_col),
        ("title", "Tutorial practice data"),
        ("x_label", x_col),
        ("y_label", y_col),
        *extra_query,
    )
    return TutorialPractice(description, button_label, columns, rows, query, mode)


TUTORIAL_PRACTICES = {
    "getting-started": _practice(
        "Open a ready-made table, choose the axes, and turn it into your first editable figure.",
        "Create a first figure",
        tab="data",
    ),
    "data-and-series": _practice(
        "Open the example spreadsheet, edit values, and split Measurement into Control and Treatment series.",
        "Practice with data and series",
        tab="data",
        workspace="data",
        mode="Pro",
        extra_query=(("group_col", "Group"),),
    ),
    "spreadsheet-editing": _practice(
        "Select a range, copy and paste it, then drag the blue fill handle to extend a pattern.",
        "Practice spreadsheet editing",
        tab="data",
        workspace="data",
    ),
    "spreadsheet-formulas": _practice(
        "Add a calculated column and try formulas such as =AVERAGE(B1:B8) or =B1/C1.",
        "Practice formulas",
        tab="data",
        workspace="data",
    ),
    "better-graphs": _practice(
        "Improve the sample figure's title, labels, colors, dimensions, and visual hierarchy.",
        "Improve an example graph",
        tab="graph",
    ),
    "scatter-plots-and-error-bars": _practice(
        "Compare a scatter plot with an error-bar plot using the supplied uncertainty column.",
        "Build a scatter plot",
        tab="graph",
        extra_query=(("graph_type", "Error bar"), ("yerr_col", "Uncertainty")),
    ),
    "uncertainty-calculations": _practice(
        "Inspect the best, maximum, and minimum gradients calculated from the example Y uncertainties.",
        "Calculate gradient uncertainty",
        tab="stats",
        mode="Pro",
        extra_query=(("graph_type", "Error bar"), ("yerr_col", "Uncertainty"), ("fit_model", "Linear"), ("show_gradient_bounds", "1")),
    ),
    "ib-gradient-uncertainty": _practice(
        "Use the example error bars to rehearse an auditable IB-style max-min gradient calculation.",
        "Try the IB gradient method",
        tab="stats",
        mode="Pro",
        extra_query=(("graph_type", "Error bar"), ("yerr_col", "Uncertainty"), ("fit_model", "Linear")),
    ),
    "logarithmic-axes": _practice(
        "Switch the example Signal axis between linear and logarithmic scales and compare what each view emphasizes.",
        "Compare linear and log axes",
        tab="graph",
        dataset="log",
        extra_query=(("log_y", "1"),),
    ),
    "fits-and-statistics": _practice(
        "Fit the curved example, inspect residuals, and compare the fit-quality evidence with the visible curve.",
        "Explore fits and statistics",
        tab="fit",
        mode="Pro",
        dataset="curve",
        extra_query=(("fit_model", "Polynomial"), ("degree", "2")),
    ),
    "choosing-a-curve-fit": _practice(
        "Compare linear, polynomial, and other models on the same curved data without judging by R squared alone.",
        "Compare curve fits",
        tab="fit",
        mode="Pro",
        dataset="curve",
        extra_query=(("fit_model", "Polynomial"), ("degree", "2"), ("show_residuals", "1")),
    ),
    "outliers-and-data-cleaning": _practice(
        "Inspect the unusual point relative to a quadratic baseline, highlight it, and decide whether removal is defensible.",
        "Review a possible outlier",
        tab="stats",
        mode="Pro",
        dataset="curve",
        extra_query=(("fit_model", "Polynomial"), ("degree", "2"), ("stats_trend", "Selected fit model"), ("highlight_outliers", "1")),
    ),
    "comparing-two-groups": _practice(
        "Run the available independent-group tests on Control and Treatment, then interpret effect size with the p-values.",
        "Compare two groups",
        tab="stats",
        mode="Pro",
        dataset="groups",
        extra_query=(
            ("group_col", "Group"),
            ("study_series_a", '["Measurement","Control"]'),
            ("study_series_b", '["Measurement","Treatment"]'),
        ),
    ),
    "exporting": _practice(
        "Choose a final format and dimensions, then download the figure, Python code, or statistical data.",
        "Practice exporting",
        tab="export",
    ),
    "saving-work": _practice(
        "Change the sample table or graph, then open Saves to create a named browser or cloud project.",
        "Practice saving a project",
        tab="data",
        workspace="data",
    ),
    "publication-ready-figures": _practice(
        "Refine a complete example at its intended output size, then inspect the exported result independently.",
        "Prepare a final figure",
        tab="graph",
        extra_query=(("graph_type", "Error bar"), ("yerr_col", "Uncertainty"), ("fit_model", "Linear")),
    ),
    "csv-to-scatter-plot": _practice(
        "Open a realistic tabular dataset, confirm X and Y, and create a labeled scatter plot.",
        "Plot example CSV data",
        tab="data",
        workspace="data",
    ),
    "scatter-plot-vs-line-graph": _practice(
        "Switch the same ordered measurements between Scatter and Line to inspect what connecting points implies.",
        "Compare scatter and line",
        tab="graph",
    ),
    "scientific-axis-labels-and-units": _practice(
        "Replace generic labels with quantity names and units, then check them at the final figure size.",
        "Practice scientific labels",
        tab="graph",
    ),
    "standard-deviation-vs-standard-error": _practice(
        "Inspect measured uncertainty and residual spread while distinguishing both from uncertainty in a sample mean.",
        "Explore uncertainty displays",
        tab="stats",
        mode="Pro",
        extra_query=(("graph_type", "Error bar"), ("yerr_col", "Uncertainty"), ("fit_model", "Linear")),
    ),
    "interpreting-r-squared-and-correlation": _practice(
        "Fit curved data and compare R squared, Pearson correlation, the plotted shape, and residual evidence.",
        "Interpret fit statistics",
        tab="fit",
        mode="Pro",
        dataset="curve",
        extra_query=(("fit_model", "Polynomial"), ("degree", "2"), ("show_residuals", "1")),
    ),
    "how-to-read-residual-plot": _practice(
        "Show residuals for a quadratic fit and look for curvature, changing spread, and unusual deviations.",
        "Read a residual plot",
        tab="fit",
        mode="Pro",
        dataset="curve",
        extra_query=(("fit_model", "Polynomial"), ("degree", "2"), ("show_residuals", "1")),
    ),
    "t-test-vs-mann-whitney": _practice(
        "Compare Control and Treatment with Welch and Mann-Whitney results, then read both effect sizes.",
        "Compare independent groups",
        tab="stats",
        mode="Pro",
        dataset="groups",
        extra_query=(
            ("group_col", "Group"),
            ("study_series_a", '["Measurement","Control"]'),
            ("study_series_b", '["Measurement","Treatment"]'),
        ),
    ),
}


_CONTROL_TOUR_GUIDANCE = {
    "data": (
        "Set up the data",
        "Choose the X, Y, and uncertainty columns here. These controls decide which measurements appear on the graph.",
    ),
    "graph": (
        "Shape the graph",
        "Use these controls for the plot type, labels, image dimensions, colors, and axis settings. Changes update the preview automatically.",
    ),
    "fit": (
        "Choose a fit",
        "Select a model and its complexity here, then compare the fitted curve with the points and the diagnostic evidence.",
    ),
    "stats": (
        "Inspect the evidence",
        "Choose the series and statistical view here. Treat the results as evidence to interpret, not as automatic scientific conclusions.",
    ),
    "export": (
        "Export reproducible work",
        "Download the finished figure, its Python code, or the statistical results from this section.",
    ),
}

_WORKSPACE_TOUR_GUIDANCE = {
    "figure": (
        "Watch the figure",
        "The preview reflects the current controls. Check the visible pattern, labels, uncertainty, and fit rather than relying on one score alone.",
    ),
    "data": (
        "Work in the spreadsheet",
        "Select and edit cells here. Table changes save automatically, and returning to Figure refreshes the graph.",
    ),
}

_TUTORIAL_FOCUS_STEPS = {
    "getting-started": TutorialTourStep(
        "Choose the axes",
        "Start by confirming which columns belong on X and Y. The ready-made data already gives you a safe example to explore.",
        "select[name='x_col']",
        control_tab="data",
    ),
    "data-and-series": TutorialTourStep(
        "Choose columns from the sheet",
        "Click the Group column letter, then choose Split by. You can select numeric column letters the same way to set X, Y, uncertainty, or additional series.",
        "[data-sheet-column-select='3']",
        workspace_tab="data",
    ),
    "spreadsheet-editing": TutorialTourStep(
        "Select a range",
        "Drag across cells, copy and paste a block, or use the blue fill handle to extend a pattern like a spreadsheet.",
        ".table-wrap",
        workspace_tab="data",
    ),
    "spreadsheet-formulas": TutorialTourStep(
        "Enter a formula",
        "Select a cell and type a formula here, such as =AVERAGE(B1:B8). Press Enter to apply it while keeping the formula editable.",
        "#sheet-formula-input",
        workspace_tab="data",
    ),
    "better-graphs": TutorialTourStep(
        "Write a specific title",
        "Replace the generic title with one that states what is being compared. Then check that both axis labels include useful quantities or units.",
        "input[name='title']",
        control_tab="graph",
    ),
    "scatter-plots-and-error-bars": TutorialTourStep(
        "Compare plot types",
        "Switch between Scatter and Error bar. Keep error bars only when the uncertainty column has a defensible scientific meaning.",
        "select[name='graph_type']",
        control_tab="graph",
    ),
    "uncertainty-calculations": TutorialTourStep(
        "Read the gradient bounds",
        "Compare the best, minimum, and maximum gradients here. The colored limiting lines on the figure use the same endpoint calculation.",
        "#gradient-uncertainty-card",
        control_tab="stats",
        stats_tab="overview",
    ),
    "ib-gradient-uncertainty": TutorialTourStep(
        "Audit the IB calculation",
        "Use these values to show m_max, m_min, and half their difference. Record that this method uses Y uncertainty only.",
        "#gradient-uncertainty-card",
        control_tab="stats",
        stats_tab="overview",
    ),
    "logarithmic-axes": TutorialTourStep(
        "Compare linear and log scales",
        "Turn Log y off and on. A log axis changes how multiplicative patterns are displayed; it does not transform the underlying table.",
        "input[name='log_y']",
        control_tab="graph",
    ),
    "fits-and-statistics": TutorialTourStep(
        "Compare the fitted curve",
        "Change the fit model, then inspect whether the curve follows structure or merely chases individual points.",
        "select[name='fit_model']",
        control_tab="fit",
    ),
    "choosing-a-curve-fit": TutorialTourStep(
        "Change model complexity",
        "Adjust the degree carefully. Use residuals and validation evidence alongside R squared before accepting a more complicated fit.",
        "input[name='degree']",
        control_tab="fit",
    ),
    "outliers-and-data-cleaning": TutorialTourStep(
        "Review suggested points",
        "Open Outliers to inspect candidates relative to the selected baseline. Remove a row only when you can document a scientific reason.",
        ".stats-subpage[data-stats-page='outliers']",
        control_tab="stats",
        stats_tab="outliers",
    ),
    "comparing-two-groups": TutorialTourStep(
        "Compare only the chosen groups",
        "Series A and B are Control and Treatment. Read the effect size with the Welch, Mann-Whitney, and distribution-test results.",
        ".stats-subpage[data-stats-page='compare']",
        control_tab="stats",
        stats_tab="compare",
    ),
    "exporting": TutorialTourStep(
        "Choose an output",
        "Export the figure for presentation, Python code for reproducibility, or statistical data for an auditable record.",
        ".control-page[data-page='export']",
        control_tab="export",
    ),
    "saving-work": TutorialTourStep(
        "Open saved work",
        "Use Saves to name the current project. Browser saves work without an account; signing in adds private cross-device saves.",
        "#saves-button",
    ),
    "publication-ready-figures": TutorialTourStep(
        "Set the final image size",
        "Choose the output dimensions before judging text and marker sizes. The preview may scale down while export keeps the requested size.",
        "input[name='width_px']",
        control_tab="graph",
    ),
    "csv-to-scatter-plot": TutorialTourStep(
        "Confirm the plotted columns",
        "Use the column letters or Data controls to assign X and Y before styling the graph.",
        ".table-wrap",
        workspace_tab="data",
    ),
    "scatter-plot-vs-line-graph": TutorialTourStep(
        "Change only the graph type",
        "Switch between Scatter and Line while keeping the data fixed, then decide whether connecting observations is scientifically meaningful.",
        "select[name='graph_type']",
        control_tab="graph",
    ),
    "scientific-axis-labels-and-units": TutorialTourStep(
        "Write quantities and units",
        "Replace the generic labels with names such as Time (s) and Measurement (unit).",
        "input[name='x_label']",
        control_tab="graph",
    ),
    "standard-deviation-vs-standard-error": TutorialTourStep(
        "Inspect the uncertainty meaning",
        "Compare the supplied point uncertainties with the residual-spread controls; they answer different questions.",
        ".stats-subpage[data-stats-page='outliers']",
        control_tab="stats",
        stats_tab="outliers",
    ),
    "interpreting-r-squared-and-correlation": TutorialTourStep(
        "Read more than one score",
        "Compare R squared and Pearson r with the visible fit and residual pattern before accepting the model.",
        ".fit-card",
        control_tab="fit",
    ),
    "how-to-read-residual-plot": TutorialTourStep(
        "Show the residual panel",
        "Residuals are observed minus predicted. Look for structure around zero rather than judging only their size.",
        "input[name='show_residuals']",
        control_tab="fit",
    ),
    "t-test-vs-mann-whitney": TutorialTourStep(
        "Compare the same two groups",
        "Read Welch as an average comparison and Mann-Whitney as a rank comparison, then inspect both effect sizes.",
        ".stats-subpage[data-stats-page='compare']",
        control_tab="stats",
        stats_tab="compare",
    ),
}


def tutorial_tour_steps(slug: str) -> tuple[TutorialTourStep, ...]:
    practice = TUTORIAL_PRACTICES.get(slug)
    focus = _TUTORIAL_FOCUS_STEPS.get(slug)
    if practice is None or focus is None:
        return ()
    query = dict(practice.query)
    control_tab = query.get("active_tab", "data")
    workspace_tab = query.get("workspace", "figure")
    control_title, control_text = _CONTROL_TOUR_GUIDANCE.get(
        control_tab,
        _CONTROL_TOUR_GUIDANCE["data"],
    )
    workspace_title, workspace_text = _WORKSPACE_TOUR_GUIDANCE.get(
        workspace_tab,
        _WORKSPACE_TOUR_GUIDANCE["figure"],
    )
    return (
        TutorialTourStep(
            "Welcome to the hands-on guide",
            practice.description,
        ),
        TutorialTourStep(
            control_title,
            control_text,
            f".tab-button[data-tab='{control_tab}']",
            control_tab=control_tab,
        ),
        TutorialTourStep(
            workspace_title,
            workspace_text,
            f".workspace-tab[data-workspace-tab='{workspace_tab}']",
            workspace_tab=workspace_tab,
        ),
        focus,
    )


TUTORIAL_SECTIONS = (
    TutorialSection(
        slug="start-here",
        title="Start here",
        description="Build a first graph and understand the main FigureCheck workflow.",
        tutorial_slugs=("getting-started", "csv-to-scatter-plot"),
    ),
    TutorialSection(
        slug="data-spreadsheets",
        title="Data and spreadsheets",
        description="Import, enter, calculate, group, and prepare measurements for plotting.",
        tutorial_slugs=("data-and-series", "spreadsheet-editing", "spreadsheet-formulas"),
    ),
    TutorialSection(
        slug="graph-design-uncertainty",
        title="Graph design and uncertainty",
        description="Choose an honest presentation, show uncertainty, and prepare final figures.",
        tutorial_slugs=(
            "better-graphs",
            "scatter-plot-vs-line-graph",
            "scientific-axis-labels-and-units",
            "scatter-plots-and-error-bars",
            "standard-deviation-vs-standard-error",
            "uncertainty-calculations",
            "ib-gradient-uncertainty",
            "logarithmic-axes",
            "publication-ready-figures",
        ),
    ),
    TutorialSection(
        slug="fits-data-quality",
        title="Fits and data quality",
        description="Choose a model, diagnose overfitting, and review unusual observations.",
        tutorial_slugs=(
            "fits-and-statistics",
            "choosing-a-curve-fit",
            "interpreting-r-squared-and-correlation",
            "how-to-read-residual-plot",
            "outliers-and-data-cleaning",
        ),
    ),
    TutorialSection(
        slug="statistical-comparisons",
        title="Statistical comparisons",
        description="Compare visible groups with tests and effect sizes that match the design.",
        tutorial_slugs=("comparing-two-groups", "t-test-vs-mann-whitney"),
    ),
    TutorialSection(
        slug="export-saving",
        title="Export and saving",
        description="Preserve reproducible outputs and return to saved projects later.",
        tutorial_slugs=("exporting", "saving-work"),
    ),
)


TUTORIAL_SEARCH_JS = """<script>
(function () {
  const input = document.getElementById("tutorial-search");
  const status = document.getElementById("tutorial-search-status");
  const empty = document.getElementById("tutorial-search-empty");
  if (!input || !status || !empty) return;
  const cards = Array.from(document.querySelectorAll("[data-tutorial-card]"));
  const sections = Array.from(document.querySelectorAll("[data-tutorial-section]"));
  function filterTutorials() {
    const query = input.value.trim().toLowerCase();
    let visible = 0;
    cards.forEach(function (card) {
      const matches = !query || String(card.dataset.search || "").includes(query);
      card.hidden = !matches;
      if (matches) visible += 1;
    });
    sections.forEach(function (section) {
      section.hidden = !section.querySelector("[data-tutorial-card]:not([hidden])");
    });
    status.textContent = visible + (visible === 1 ? " tutorial" : " tutorials");
    empty.hidden = visible !== 0;
  }
  input.addEventListener("input", filterTutorials);
})();
</script>"""


def tutorial_slugs() -> tuple[str, ...]:
    return tuple(tutorial.slug for tutorial in TUTORIALS)


def tutorial_sections() -> tuple[TutorialSection, ...]:
    return TUTORIAL_SECTIONS


def tutorial_practice(slug: str) -> TutorialPractice | None:
    return TUTORIAL_PRACTICES.get(slug)


def _tutorial_lookup() -> dict[str, Tutorial]:
    return {tutorial.slug: tutorial for tutorial in TUTORIALS}


def _section_tutorials(section: TutorialSection) -> tuple[Tutorial, ...]:
    tutorials = _tutorial_lookup()
    return tuple(tutorials[slug] for slug in section.tutorial_slugs)


def _related_tutorials(slug: str) -> tuple[Tutorial, ...]:
    for section in TUTORIAL_SECTIONS:
        if slug in section.tutorial_slugs:
            return tuple(
                tutorial
                for tutorial in _section_tutorials(section)
                if tutorial.slug != slug
            )[:4]
    return ()


def _tutorial_navigation(active_slug: str) -> str:
    groups: list[str] = []
    for section in TUTORIAL_SECTIONS:
        items = _section_tutorials(section)
        item_links: list[str] = []
        for item in items:
            active = ' class="active" aria-current="page"' if item.slug == active_slug else ""
            item_links.append(
                f'<a href="/tutorial/{escape(item.slug, quote=True)}"{active}>'
                f"{escape(item.eyebrow)}</a>"
            )
        links = "".join(item_links)
        open_attribute = " open" if active_slug in section.tutorial_slugs else ""
        groups.append(
            f'<details class="tutorial-nav-group"{open_attribute}>'
            f"<summary><span>{escape(section.title)}</span>"
            f'<span class="tutorial-nav-count">{len(items)}</span></summary>'
            f'<div class="tutorial-nav-links">{links}</div></details>'
        )
    return '<a class="tutorial-nav-home" href="/tutorial">All tutorials</a>' + "".join(groups)


def tutorial_image_paths() -> dict[str, str]:
    return {
        tutorial.slug: f"/static/examples/{tutorial.image_filename}"
        for tutorial in TUTORIALS
        if tutorial.image_filename
    }


def load_example_image(filename: str) -> bytes | None:
    allowed = {tutorial.image_filename for tutorial in TUTORIALS if tutorial.image_filename}
    if filename not in allowed or Path(filename).name != filename:
        return None
    path = Path(__file__).with_name("static") / "examples" / filename
    return path.read_bytes() if path.is_file() else None


def render_tutorial_index() -> bytes:
    section_navigation = "".join(
        f'<a href="#section-{escape(section.slug, quote=True)}">{escape(section.title)}</a>'
        for section in TUTORIAL_SECTIONS
    )
    sections: list[str] = []
    for section in TUTORIAL_SECTIONS:
        cards = "".join(
            f'<a class="tutorial-card" data-tutorial-card '
            f'data-search="{escape(f"{section.title} {item.eyebrow} {item.title} {item.lead}".lower(), quote=True)}" '
            f'href="/tutorial/{escape(item.slug, quote=True)}">'
            f'<span class="tutorial-card-kicker">{escape(item.eyebrow)}</span>'
            f"<strong>{escape(item.title)}</strong>"
            f'<span class="tutorial-card-description">{escape(item.lead)}</span></a>'
            for item in _section_tutorials(section)
        )
        sections.append(
            f'<section class="tutorial-hub-section" id="section-{escape(section.slug, quote=True)}" '
            f'data-tutorial-section><div class="tutorial-hub-section-heading">'
            f"<div><h2>{escape(section.title)}</h2><p>{escape(section.description)}</p></div>"
            f'<span class="tutorial-section-count">{len(section.tutorial_slugs)}</span></div>'
            f'<div class="tutorial-hub-grid">{cards}</div></section>'
        )
    sections_html = "".join(sections)
    body = f"""
    <main class="tutorial-page">
      <header class="tutorial-header">
        <div class="tutorial-header-inner">
          <a class="brand-title" href="/" title="Return to FigureCheck home" aria-label="Return to FigureCheck home"><img class="brand-mark" src="/favicon.png?v={escape(__version__, quote=True)}" alt="" aria-hidden="true">FigureCheck</a>
          <span class="version-badge">v{escape(__version__)}</span>
          <div class="tutorial-header-actions"><a class="button compact" href="/">Open app</a></div>
        </div>
      </header>
      <div class="tutorial-layout">
        <nav class="tutorial-nav" aria-label="FigureCheck tutorials">
          <strong>Learning centre</strong>
          <a class="tutorial-nav-home active" aria-current="page" href="/tutorial">All tutorials</a>
          <div class="tutorial-index-nav">{section_navigation}</div>
        </nav>
        <article class="tutorial-content">
          <p class="tutorial-eyebrow">FigureCheck learning centre</p>
          <h1>Scientific plotting tutorials and practical guides</h1>
          <p class="tutorial-lead">Learn how to prepare data, choose an honest graph, fit curves, compare groups, review outliers, and export reproducible scientific figures.</p>
          <div class="tutorial-search" role="search">
            <label for="tutorial-search">Find a tutorial</label>
            <input id="tutorial-search" type="search" placeholder="Search by topic, such as uncertainty or outliers" autocomplete="off">
            <span id="tutorial-search-status" aria-live="polite">{len(TUTORIALS)} tutorials</span>
          </div>
          <p class="tutorial-search-empty" id="tutorial-search-empty" hidden>No tutorials match that search.</p>
          {sections_html}
          <div class="tutorial-next"><span>FigureCheck Web {escape(build_label())}</span><a class="button primary compact" href="/tutorial/getting-started">Start here</a></div>
        </article>
      </div>
    </main>
    {TUTORIAL_SEARCH_JS}
    """
    return page(
        "Scientific Plotting Tutorials | FigureCheck",
        body,
        description=(
            "Free practical tutorials for scientific plotting, error bars, curve fitting, "
            "outlier review, statistical comparisons, and publication-ready figures."
        ),
        canonical_path="/tutorial",
        image_path="/static/examples/scientific-scatter-plot-with-error-bars.png",
        og_type="website",
        structured_data={
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "FigureCheck Scientific Plotting Tutorials",
            "url": "https://figurecheck.app/tutorial",
            "description": (
                "Practical guides for creating, checking, and exporting scientific graphs."
            ),
            "hasPart": [
                {
                    "@type": "CollectionPage",
                    "name": section.title,
                    "url": f"https://figurecheck.app/tutorial#section-{section.slug}",
                }
                for section in TUTORIAL_SECTIONS
            ],
        },
    ).encode("utf-8")


def render_tutorial_page(slug: str) -> bytes | None:
    tutorial = next((item for item in TUTORIALS if item.slug == slug), None)
    if tutorial is None:
        return None

    current_index = TUTORIALS.index(tutorial)
    next_tutorial = TUTORIALS[current_index + 1] if current_index + 1 < len(TUTORIALS) else None
    navigation = _tutorial_navigation(slug)
    next_link = (
        f'<a class="button primary compact" href="/tutorial/{escape(next_tutorial.slug, quote=True)}">'
        f"Next: {escape(next_tutorial.eyebrow)}</a>"
        if next_tutorial is not None
        else '<a class="button primary compact" href="/">Open FigureCheck</a>'
    )
    image_path = tutorial_image_paths().get(tutorial.slug)
    practice = tutorial_practice(tutorial.slug)
    related_tutorials = _related_tutorials(tutorial.slug)
    related_html = ""
    if related_tutorials:
        related_links = "".join(
            '<li><a href="/tutorial/'
            f'{escape(item.slug, quote=True)}">{escape(item.title)}</a>'
            f"<p>{escape(item.lead)}</p></li>"
            for item in related_tutorials
        )
        related_html = f"""
          <aside class="tutorial-related" aria-labelledby="related-guides-title">
            <p class="tutorial-practice-kicker">Keep learning</p>
            <h2 id="related-guides-title">Related guides</h2>
            <ul>{related_links}</ul>
          </aside>
        """
    practice_html = ""
    if practice is not None:
        practice_html = f"""
          <section class="tutorial-practice" aria-labelledby="tutorial-practice-title">
            <div>
              <p class="tutorial-practice-kicker">Hands-on example</p>
              <h2 id="tutorial-practice-title">Try this in FigureCheck</h2>
              <p>{escape(practice.description)}</p>
              <small>Opens a small synthetic dataset with a step-by-step guide in a new editable session.</small>
            </div>
            <form method="post" action="/tutorial/start">
              <input type="hidden" name="slug" value="{escape(tutorial.slug, quote=True)}">
              <button class="button primary" type="submit">{escape(practice.button_label)}</button>
            </form>
          </section>
        """
    figure = ""
    if image_path:
        figure = (
            '<figure class="tutorial-figure">'
            f'<a href="{escape(image_path, quote=True)}">'
            f'<img src="{escape(image_path, quote=True)}" '
            f'alt="{escape(tutorial.image_alt, quote=True)}" width="1200" height="675" '
            'loading="lazy" decoding="async"></a>'
            f"<figcaption>{escape(tutorial.image_caption)}</figcaption>"
            "</figure>"
        )
    canonical_path = f"/tutorial/{tutorial.slug}"
    canonical_url = f"https://figurecheck.app{canonical_path}"
    article_data: dict[str, object] = {
        "@type": "Article",
        "headline": tutorial.title,
        "description": tutorial.lead,
        "url": canonical_url,
        "dateModified": (
            f"{__build_timestamp__[0:4]}-{__build_timestamp__[4:6]}-"
            f"{__build_timestamp__[6:8]}"
        ),
        "author": {
            "@type": "Organization",
            "name": "FigureCheck",
            "url": "https://figurecheck.app/",
        },
    }
    if image_path:
        article_data["image"] = f"https://figurecheck.app{image_path}"
    structured_data: dict[str, object] = {
        "@context": "https://schema.org",
        "@graph": [
            article_data,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "FigureCheck",
                        "item": "https://figurecheck.app/",
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "Tutorials",
                        "item": "https://figurecheck.app/tutorial",
                    },
                    {
                        "@type": "ListItem",
                        "position": 3,
                        "name": tutorial.title,
                        "item": canonical_url,
                    },
                ],
            },
        ],
    }
    body = f"""
    <main class="tutorial-page">
      <header class="tutorial-header">
        <div class="tutorial-header-inner">
          <a class="brand-title" href="/" title="Return to FigureCheck home" aria-label="Return to FigureCheck home"><img class="brand-mark" src="/favicon.png?v={escape(__version__, quote=True)}" alt="" aria-hidden="true">FigureCheck</a>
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
          {practice_html}
          {figure}
          {tutorial.content}
          {related_html}
          <div class="tutorial-next">
            <span>FigureCheck Web {escape(build_label())}</span>
            {next_link}
          </div>
        </article>
      </div>
    </main>
    """
    return page(
        f"{tutorial.title} | FigureCheck",
        body,
        description=tutorial.lead,
        canonical_path=canonical_path,
        image_path=image_path,
        structured_data=structured_data,
    ).encode("utf-8")
