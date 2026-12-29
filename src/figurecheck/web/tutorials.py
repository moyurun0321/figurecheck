from __future__ import annotations

from dataclasses import dataclass
from html import escape
from pathlib import Path

from figurecheck import __build_timestamp__
from figurecheck.web.lessons import LESSONS, MEDIA_PATH, MEDIA_REVISION, duration, video_metadata, video_player
from figurecheck.web.ui import build_label, page, site_header
from figurecheck.web.private_workspaces import script_tag
from figurecheck.web.walkthroughs import PRO_TASKS, TASKS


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
    search_terms: str = ""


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
            <div class="tutorial-step"><span class="tutorial-step-number">2</span><strong>Choose what to plot</strong>In Setup choose what goes across (X) and what goes up (Y). For example, put time on X and distance on Y.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">3</span><strong>Style</strong>Give your graph a title. Put a unit on each axis, like Time (s).</div>
            <div class="tutorial-step"><span class="tutorial-step-number">4</span><strong>Fit, if useful</strong>A fit is a line or curve describing a pattern. A straight line makes sense when Y changes at about the same rate throughout.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">5</span><strong>Stats</strong>Check the spread and look for unusual points. A flagged point is worth investigating, not necessarily wrong.</div>
            <div class="tutorial-step"><span class="tutorial-step-number">6</span><strong>Export</strong>Open Check before exporting and pick a file type. Use Saves for an editable copy.</div>
          </div>
          <p><strong>Data table</strong> shows the measurements. <strong>Figure</strong> shows the graph. On a phone, open <strong>Tools</strong> for the settings. Use <strong>Split view</strong> on a larger screen to keep two views visible.</p>
        </section>
        <section class="tutorial-section">
          <h2>Start with FigureCheck AI</h2>
          <p>If online AI is available, sign in and attach a table. Try “Plot distance against time, showing both trials separately.” Check the axes, units and preview before choosing Apply. You get an editable project, not a screenshot.</p>
          <p>In the same chat, ask “What does the slope mean?” for an explanation, or “Add a straight line to Trial 1” for a change you can review. The measurements stay in Data table. You can still use Setup, Fit or Stats yourself.</p>
          <p>Sending an attachment shares it with OpenAI. Sharing the current table needs confirmation. Check any transcription against the original. You can also open the file directly without using AI.</p>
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
          <p>FigureCheck accepts CSV, TSV, TAB, and XLSX files. Use a name and unit above each column, then one row per observation. A completely numeric first row is treated as data. If your headings are years, add a word, for example “Trial 2024”.</p>
          <p>Without a file, choose <strong>Blank table</strong>. Paste blocks copied from Excel or Google Sheets, then add rows or columns as needed. FigureCheck saves table edits in the background and refreshes the graph when you return to Figure.</p>
        </section>
        <section class="tutorial-section">
          <h2>Choose axes and series</h2>
          <p>In the spreadsheet, click a column letter to select it. Select X and one or more Y columns, then choose <strong>Make chart</strong>. The first selected column becomes X and the remaining columns become plotted Y series.</p>
          <p>Use <strong>Shift</strong> for a continuous group of columns or <strong>Ctrl</strong>/<strong>Command</strong> to select columns individually. The same toolbar can assign uncertainty or split the points using a categorical column.</p>
          <h3>X and Y columns</h3>
          <p>Choose a column for X in Setup, then choose a column for Y. The Y column makes your first series (one set of points). Choose <strong>Add another Y column</strong> for a second set on the same graph. Use the same units. To show measurement uncertainty, choose <strong>Error bars</strong> and match each series to its own column of error sizes.</p>
          <h3>Calculate a value without rewriting the table</h3>
          <p>In Pro, open <strong>Calculate Y from columns</strong>. To plot average speed, choose Distance (m) as Y, Divide as the calculation, and elapsed Time (s) as the second column. For a row with 12 m and 4 s the result is 3 m/s. A zero time cannot be used as a divisor. Update the axis unit in Style.</p>
          <p>The calculation applies to each Y column. A function runs after the calculation. Error bar sizes are not converted automatically. Use a <a href="/tutorial/spreadsheet-formulas">formula in a new column</a> if only one series should change.</p>
          <h3>Split and merge groups</h3>
          <p>Choose a categorical column to separate one measurement into series such as Control and Treatment. Related category values can be merged under a clearer group name.</p>
        </section>
        <section class="tutorial-section">
          <h2>Highlight and remove rows</h2>
          <p>Drag across cells and choose <strong>Highlight</strong> to mark those rows on the figure without hiding the rest. Choose it again on the same selection to remove the highlights.</p>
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
            <li>Click a cell. Its address, such as A1, appears beside the formula bar. Enter a cell or range there, for example B4 or A1:C5, to jump to it.</li>
            <li>Hold <strong>Shift</strong> and click another cell, or drag across cells, to select a rectangular range.</li>
            <li>Click a row number to select that visible row.</li>
          </ul>
          <p class="tutorial-note">A blue outline marks the active cell. The lighter area shows every cell included in the current range.</p>
        </section>
        <section class="tutorial-section">
          <h2>Copy and paste like a spreadsheet</h2>
          <p>Paste a block into one cell. Paste at A1 on a blank sheet to turn headings like Time and Distance above numbers into column names. For a table already pasted with headings in row 1, choose <strong>Sheet actions</strong> (three dots), then <strong>Use first row as headers</strong>. Undo restores that row.</p>
          <p>Choose <strong>Make chart</strong> to plot populated numeric columns, or drag over just the cells to plot. The first column supplies X. Choose <strong>Show all rows</strong> to remove a row filter without changing your data.</p>
          <ol>
            <li>Select one cell or a range.</li>
            <li>Use <strong>Ctrl+C</strong> on Windows or <strong>Command+C</strong> on macOS.</li>
            <li>Select the destination cell and paste normally.</li>
          </ol>
          <p>Within this table, copying a formula adjusts its references. Use <strong>Ctrl+Shift+V</strong> for values only. Cut and paste moves the original cells when the whole table is loaded. Other apps receive the displayed values as tab-separated text. Paste one value into a selected range to fill every cell. Use Undo to reverse a paste.</p>
        </section>
        <section class="tutorial-section">
          <h2>Find a reading or rearrange rows</h2>
          <p>Right-click a cell, row number or column letter, or open <strong>Sheet actions</strong> (three dots). Use <strong>Find in table</strong> to search values and formulas across all rows. Ctrl+F opens it from a cell. In long files, enter B301 in the address box to go directly to that cell.</p>
          <p>For example, sort by time to read measurements in order. The entire row moves together, including its labels and uncertainties. Sorting changes row positions, so check formulas that use a fixed row. <strong>Clear contents</strong> leaves the space in place. <strong>Delete row</strong> closes the gap for all graphs using this table. Save a copy before restructuring a project.</p>
        </section>
        <section class="tutorial-section">
          <h2>Drag to fill values or formulas</h2>
          <p>To fill adjacent cells, drag the small blue handle in the lower-right corner. One number repeats. Two numbers, such as 5 and 10, extend to 15, 20 and so on. Double-click the handle beside a populated column to fill empty cells down. Ctrl+D copies down from the top row; Ctrl+R fills from the left. Select a block, type a formula and press Ctrl+Enter to fill the block.</p>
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
            <li>Choose a blank cell outside the values you want to average.</li>
            <li>Type <strong>=AV</strong> in the cell or formula bar. Use the arrow keys and Tab, or tap <strong>AVERAGE</strong>. Choose <strong>fx</strong> to browse all available functions.</li>
            <li>Drag over the values, or type a range like B1:B8. Close the parenthesis and press Enter. The cell displays the result. Incomplete formulas wait while you type.</li>
            <li>To edit the formula, select the cell again and use the formula bar or press F2. Press Escape to dismiss suggestions, then Escape again to cancel the edit.</li>
          </ol>
          <p class="tutorial-note">Cell references use column letters and row numbers. For example, A1 is the first data cell and C4 is the third column on row four.</p>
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
          <h2>Try a random sample</h2>
          <p>Enter <strong>=RAND()</strong> for a decimal from 0 up to (but not including) 1. To simulate rolling a die, use <strong>=RANDBETWEEN(1,6)</strong> and fill down. Press F9 in the table or choose <strong>Sheet actions → Recalculate formulas</strong> for another draw.</p>
          <p>Editing measurements can change random results. To keep a sample, copy the cells and paste values only with Ctrl+Shift+V. Label simulated values separately from measurements.</p>
          <h2>Formulas for lab data</h2>
          <p>With time in A and three distance measurements in B, C and D, put <strong>=AVERAGE(B1:D1)</strong> in E1. Fill down and plot E against A, with A on the horizontal axis. Blanks are skipped, but a measured zero counts.</p>
          <ul>
            <li><strong>=STDEV.S(B1:D1)</strong> estimates the spread of the three trials, not the uncertainty of the mean.</li>
            <li><strong>=IF(A1=0,"",E1/A1)</strong> leaves a blank instead of dividing by zero.</li>
            <li><strong>=SLOPE(E1:E8,A1:A8)</strong> finds the slope of a straight-line fit. Put Y first, then X.</li>
            <li><strong>=COUNTIF(A1:A8,"&gt;0")</strong> counts positive times.</li>
            <li><strong>=XLOOKUP(2,A1:A8,E1:E8,"Not found")</strong> gives the first mean distance at exactly 2 seconds.</li>
          </ul>
          <p>To keep a calibration factor fixed, use <strong>=B1*$H$1</strong>. When filled down, B1 becomes B2 but $H$1 stays fixed. Press F4 while editing a reference to cycle between fixed and moving rows or columns.</p>
          <p>For a long file, <strong>=SUM(A:A)</strong> includes the entire stored column, even beyond the 250 rows shown at a time. Enter it in a different column. For a quick sum of adjacent numbers, choose an empty cell below them and press Alt+=. Check the suggested range before pressing Enter.</p>
          <p>To compare two independent groups in B and C, <strong>=T.TEST(B1:B8,C1:C8,2,3)</strong> returns a two-sided Welch test p-value. The final 3 allows unequal variances. Use 1 instead only when each row deliberately matches two measurements, such as the same participant before and after. A small p-value does not tell you the size of a difference. For that, compare the means and look at the graph.</p>
          <p>FigureCheck supports a subset of Excel syntax. The <strong>fx</strong> list shows the available functions and their arguments. XLSX imports read stored cell values, not macros or links to external workbooks.</p>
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
          <p>FigureCheck finds the smallest and largest slopes of straight lines that intersect every included Y error bar or X–Y uncertainty rectangle, not just the two endpoint bars. For a negative relationship, the minimum gradient is the more negative slope.</p>
          <p><strong>Gradient uncertainty:</strong> &Delta;m = (m<sub>max</sub> - m<sub>min</sub>) / 2</p>
          <p><strong>Percentage uncertainty:</strong> 100 &times; &Delta;m / |m<sub>best</sub>|</p>
          <p class="tutorial-note tutorial-warning">These are hard graphical limits, not a 95% confidence interval. If no line intersects all included bars, FigureCheck reports that no automatic limits exist. Review your uncertainty estimates and model; do not remove points merely to obtain a result. Propagate uncertainties for transformed data. See <a href="/science/uncertainty-both-axes">X and Y uncertainty</a> for asymmetric errors and measurement propagation.</p>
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
            "Illustration of limiting gradients. FigureCheck checks every included Y error bar "
            "before reporting an automatic uncertainty."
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
            <li>Find the largest acceptable gradient while considering all uncertainty bars, not just the first and last. For negative slopes, the maximum is the less negative value.</li>
            <li>Find the smallest acceptable gradient the same way. Inspect the whole graph rather than requiring both limits to pass through a selected endpoint.</li>
            <li>Calculate &Delta;m = (m<sub>max</sub> - m<sub>min</sub>) / 2.</li>
            <li>Report the result as m = m<sub>best</sub> &plusmn; &Delta;m, including units.</li>
          </ol>
          <p class="tutorial-note">Automatic mode checks every included error bar or X–Y rectangle. Manual mode lets you edit each slope and intercept (y = mx + c); squares and diamonds identify missed bars. Manual lines require your judgement about the limiting acceptable slopes. If any included bar is missed, no valid gradient uncertainty is reported. Explicitly excluded points stay visible but are not used.</p>
          <p><a href="https://www.ibo.org/globalassets/new-structure/university-admission/pdfs/subject-guides/physics-guide.pdf">Official IB Physics guide</a>: the graphical construction considers all uncertainty bars. If no automatic pair exists, check model suitability and uncertainty estimates; there is no arbitrary percentage of points to discard.</p>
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
          <p>A project contains the working table, formulas, removed rows, optional reference PNG, linked calculations, analysis history and saved figure settings. A figure name identifies a view inside a project. Its plot title is separate.</p>
        </section>
        <section class="tutorial-section">
          <h2>Compare two figures without losing either</h2>
          <ol>
            <li>Choose the figure name above the graph. On a phone, tap the three dots in Figure and choose <strong>Project figures</strong>.</li>
            <li>Rename the first view, for example “Raw data.” Choose <strong>Duplicate current</strong>, call the copy “Linear fit,” then change the fit on that copy.</li>
            <li>Choose <strong>Compare</strong> on Raw data to see the two views together. Each remembers its own axes, ranges, fit and exclusions. Changes to their shared data affect both.</li>
          </ol>
          <p>Use <strong>New figure</strong> for fresh settings. To put a figure away, first open a different one and then choose <strong>Archive</strong>. Expand Archived figures and choose Restore to bring it back.</p>
          <p>Data &gt; Process data creates a linked result. Reopen it in Analysis history. Try a <a href="/science/position-velocity-displacement">position, velocity and displacement project</a> to see how changing a measurement affects later calculations.</p>
        </section>
        <section class="tutorial-section">
          <h2>Move a project to another computer</h2>
          <p>Open <strong>Saves</strong> and choose <strong>Download .figurecheck</strong>. Keep a second copy with your original measurements. On another computer choose <strong>Open saved work</strong> and <strong>Open .figurecheck</strong>. No login is required. An imported file gets a separate autosave.</p>
          <p>Project files contain data, not just the graph. They include hidden columns, excluded observations and removed rows. Check the contents before sharing. For the graph alone use Export. If the file fails its integrity check, open an earlier copy rather than editing the checksum.</p>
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
    Tutorial(
        slug="cubic-spline-curve-fitting",
        title="Cubic spline curve fitting: knots, smoothness, and when to use it",
        eyebrow="Cubic spline fitting",
        lead=(
            "Learn how a cubic B-spline fits curved scientific data with connected local "
            "polynomials, how region boundaries affect the result, and when a spline is safer "
            "than one high-degree polynomial."
        ),
        image_filename="cubic-spline-fit-knots-and-residuals.png",
        image_alt="Cubic B-spline curve fitted to scientific data with region boundaries and a residual plot",
        image_caption="A cubic B-spline uses connected local polynomial pieces, so one region can adapt without forcing the same change across the full X range.",
        search_terms="cubic spline fitting smoothing spline B-spline knots interpolation regression smooth curve piecewise polynomial",
        content="""
        <section class="tutorial-section">
          <h2>What is a cubic spline fit?</h2>
          <p>A cubic spline represents one smooth curve using several local cubic polynomial pieces. The locations where the pieces meet are called <strong>knots</strong>. A cubic B-spline is a numerically stable basis for calculating that curve; it is not a sequence of unrelated trend lines.</p>
          <p>FigureCheck keeps the fitted spline continuous through its internal knots, including continuous first and second derivatives. This avoids visible corners while allowing different parts of the X range to have different curvature.</p>
        </section>
        <section class="tutorial-section">
          <h2>When should you use a cubic spline?</h2>
          <ul>
            <li>Use one when the relationship is smooth but no simple physical equation describes the full shape.</li>
            <li>Use one for interpolation or descriptive trend display inside the measured X range.</li>
            <li>Consider one when a global polynomial bends badly at the ends or needs an unjustifiably high degree.</li>
            <li>Do not treat the spline as a physical law merely because it follows the observations closely.</li>
          </ul>
          <p>A spline is usually weak for extrapolation. Outside the measured range, its shape is driven by mathematical continuation rather than new evidence.</p>
        </section>
        <section class="tutorial-section">
          <h2>How to choose spline region boundaries</h2>
          <p>FigureCheck accepts ordered X values as <strong>region boundaries</strong>. The first and last values define the fitted span. Interior values tell the fitter where short and long sections should receive balanced attention; FigureCheck then adds internal B-spline support where the data density requires it.</p>
          <ol>
            <li>Begin with automatic regions or a small number of scientifically meaningful boundaries.</li>
            <li>Add a boundary near a real change in curvature or sampling density, not beside every noisy point.</li>
            <li>Inspect the residual plot and the curve near every boundary.</li>
            <li>Compare with a simpler fit and ask whether the extra flexibility improves validation behavior.</li>
          </ol>
          <p class="tutorial-note tutorial-warning">More knots can reduce training residuals while increasing sensitivity to noise. A close visual fit is not automatically a reliable predictive model.</p>
        </section>
        <section class="tutorial-section">
          <h2>Spline fitting versus polynomial regression</h2>
          <p>A polynomial fit is global: changing one coefficient affects the curve across the entire domain. A spline is local: an additional knot mainly changes nearby behavior. This often makes splines more stable for complicated shapes, but the coefficients are less convenient as one compact scientific equation.</p>
          <p>Use the <a href="/tutorial/polynomial-regression-degree">polynomial degree guide</a> to compare both approaches, then read <a href="/tutorial/how-to-read-residual-plot">how to interpret residuals</a>.</p>
        </section>
        <section class="tutorial-section">
          <h2>How to report a spline responsibly</h2>
          <p>State the spline degree, fitting span, how boundaries or knots were chosen, whether uncertainty weights were used, and whether the purpose was interpolation, smoothing, or prediction. Preserve the generated Python code so another person can reproduce the curve.</p>
          <p>For the underlying implementation, see the official <a href="https://docs.scipy.org/doc/scipy/reference/generated/scipy.interpolate.BSpline.html" rel="noopener noreferrer">SciPy B-spline documentation</a>.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="polynomial-regression-degree",
        title="How to choose a polynomial regression degree",
        eyebrow="Polynomial regression",
        lead=(
            "Compare linear, quadratic, cubic, and higher-degree polynomial fits using scientific "
            "reasoning, residual patterns, and validation evidence instead of R-squared alone."
        ),
        image_filename="polynomial-overfitting-and-residuals.png",
        image_alt="Polynomial regression fits of different degrees compared with scientific data and residuals",
        image_caption="Increasing polynomial degree can improve the training fit while making the curve less stable between or beyond observations.",
        search_terms="polynomial regression degree quadratic cubic quartic best fit trendline overfitting underfitting R squared",
        content="""
        <section class="tutorial-section">
          <h2>What polynomial degree means</h2>
          <p>A degree-one polynomial is linear. Degree two is quadratic and can form one broad turning point. Degree three is cubic and can represent an S-shaped pattern. Higher degrees permit more changes in curvature, but every added term increases model flexibility.</p>
        </section>
        <section class="tutorial-section">
          <h2>Start with the simplest defensible model</h2>
          <ol>
            <li>Fit a line first and inspect the residuals.</li>
            <li>Move to a quadratic only when the data or scientific mechanism supports curvature.</li>
            <li>Compare validation error, not only training R-squared.</li>
            <li>Stop increasing degree when additional terms do not provide stable, interpretable improvement.</li>
          </ol>
          <p>A high-degree polynomial can pass close to every observed point and still oscillate sharply between them. Its extrapolation can become extreme even just outside the measured X range.</p>
        </section>
        <section class="tutorial-section">
          <h2>Signs of underfitting and overfitting</h2>
          <ul>
            <li><strong>Underfitting:</strong> residuals show a broad curve or repeated structure that the model misses.</li>
            <li><strong>Useful added complexity:</strong> residual structure decreases and validation performance improves consistently.</li>
            <li><strong>Overfitting:</strong> training error becomes very small while validation error rises or the curve develops unsupported wiggles.</li>
          </ul>
          <p>FigureCheck's fit check is supporting evidence rather than an automatic verdict. Read the probability with the visible curve, residuals, sample size, and scientific context.</p>
        </section>
        <section class="tutorial-section">
          <h2>Polynomial fit or cubic spline?</h2>
          <p>Use a low-degree polynomial when one compact global equation is meaningful. Consider a <a href="/tutorial/cubic-spline-curve-fitting">cubic spline</a> when the shape changes locally and a high global degree would be unstable. Neither choice establishes causation or proves a mechanism.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="fourier-curve-fitting-periodic-data",
        title="Fourier curve fitting for periodic and repeating data",
        eyebrow="Fourier fitting",
        lead=(
            "Use Fourier series to model repeating scientific signals, choose the number of "
            "terms carefully, and distinguish a genuine period from a flexible fit to noise."
        ),
        image_filename="fourier-periodic-fit-and-residuals.png",
        image_alt="Fourier series curve fitted to repeating periodic measurements with residuals below",
        image_caption="Fourier terms describe repeating components; extra terms should improve unseen-data performance rather than merely chase noise.",
        search_terms="Fourier series fit periodic data sine cosine harmonics frequency repeating signal curve fitting",
        content="""
        <section class="tutorial-section">
          <h2>What does a Fourier fit do?</h2>
          <p>A Fourier series combines sine and cosine waves. The first term captures a broad repeating cycle, while later harmonics can represent sharper or more complicated periodic shapes. FigureCheck fits the coefficients to the selected data over the observed X span.</p>
        </section>
        <section class="tutorial-section">
          <h2>When is Fourier fitting appropriate?</h2>
          <ul>
            <li>Use it when the process genuinely repeats, such as rotation, vibration, seasonal behavior, or a periodic signal.</li>
            <li>Cover enough cycles to distinguish repetition from one isolated rise and fall.</li>
            <li>Check whether sampling times and missing observations could distort the apparent frequency.</li>
            <li>Avoid it for a one-time trend merely because a many-term Fourier curve can follow the points.</li>
          </ul>
        </section>
        <section class="tutorial-section">
          <h2>How many Fourier terms should you use?</h2>
          <p>Start with one term. Add terms only when they remove stable residual structure and improve validation performance. If training RMSE keeps falling while validation RMSE rises, the extra harmonics are fitting noise rather than repeatable signal.</p>
          <p>High-frequency wiggles between measurements, sensitivity to one observation, and unstable predictions are warning signs. Compare the result with the <a href="/tutorial/how-to-read-residual-plot">residual plot guide</a> and FigureCheck's fit-check history.</p>
        </section>
        <section class="tutorial-section">
          <h2>Report the periodic model clearly</h2>
          <p>Report the fitted span, number of terms, implied fundamental period, sampling interval, and validation method. Use <strong>Copy fitted function</strong> to obtain the high-precision sine and cosine expression, including the actual pi symbols used in the model.</p>
        </section>
        """,
    ),
    Tutorial(
        slug="exponential-vs-power-law-fit",
        title="Exponential fit vs power-law fit: how to choose",
        eyebrow="Exponential and power fits",
        lead=(
            "Distinguish exponential growth or decay from a power-law relationship using the "
            "scientific mechanism, transformed plots, residuals, and valid data domains."
        ),
        search_terms="exponential fit power law regression growth decay log log graph nonlinear curve fitting",
        content="""
        <section class="tutorial-section">
          <h2>Exponential and power laws are different models</h2>
          <p>An exponential model has the form <strong>y = ae<sup>bx</sup> + c</strong>: equal increases in X multiply the response by a similar factor after accounting for the offset. A power model has the form <strong>y = ax<sup>b</sup> + c</strong>: scaling X by a factor produces a related scaling of Y.</p>
        </section>
        <section class="tutorial-section">
          <h2>Use transformations as diagnostics</h2>
          <ul>
            <li>An exponential relationship without an offset appears approximately linear when log(Y) is plotted against X.</li>
            <li>A power law without an offset appears approximately linear on a log-log plot.</li>
            <li>An unknown additive offset can break both simple transformation checks.</li>
            <li>Zero and negative values require special care because logarithms are undefined there.</li>
          </ul>
          <p>Do not choose a model solely because a transformed graph looks straight. Transformations change the residual scale and implied error assumptions.</p>
        </section>
        <section class="tutorial-section">
          <h2>Choose using mechanism and residuals</h2>
          <p>Exponential models often describe constant proportional growth or decay over a suitable interval. Power laws commonly describe scale relationships. Fit both only when both are scientifically plausible, then compare residual structure and validation behavior on the original measurement scale.</p>
          <p>Use <a href="/tutorial/logarithmic-axes">logarithmic axes correctly</a> and avoid extrapolating far beyond the observed range.</p>
        </section>
        <section class="tutorial-section">
          <h2>What to report</h2>
          <p>State the equation, parameter estimates, fitted X range, data transformations, offset treatment, residual behavior, and uncertainty. A high R-squared cannot by itself distinguish exponential from power-law behavior.</p>
        </section>
        """,
    ),
)


def _walkthrough(slug: str) -> Tutorial:
    task = TASKS[slug]
    lesson = LESSONS[slug]
    steps = "".join(
        f'<li><strong>{escape(step["name"])}.</strong> {escape(step["text"])}</li>'
        for step in lesson["steps"]
    )
    mode = "Pro" if slug in PRO_TASKS else "Simple"
    location = "Data table" if task.workspace == "data" else {"data": "Setup", "graph": "Style"}.get(task.tab, task.tab.title())
    return Tutorial(
        slug, lesson["title"], task.topic, task.intro,
        f"""<section class="tutorial-section">
          <h2>Where to start: {mode} &gt; {location}</h2>
          <ol>{steps}</ol>
          <h2>How it works</h2><p>{escape(task.explanation)}</p>
          <h2>Check your result</h2><p>{escape(task.check)}</p>
        </section>""",
        search_terms=f"{mode} {task.tab} {task.settings.get('fit_model', '')}",
    )


TUTORIALS += tuple(_walkthrough(slug) for slug in TASKS)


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

PERIODIC_PRACTICE_COLUMNS = ("Time (s)", "Signal", "Uncertainty")
PERIODIC_PRACTICE_ROWS = (
    (0.0, 2.10, 0.18),
    (0.5, 2.86, 0.18),
    (1.0, 3.18, 0.20),
    (1.5, 2.72, 0.18),
    (2.0, 1.92, 0.20),
    (2.5, 1.26, 0.18),
    (3.0, 1.04, 0.20),
    (3.5, 1.44, 0.18),
    (4.0, 2.16, 0.20),
    (4.5, 2.92, 0.18),
    (5.0, 3.12, 0.20),
    (5.5, 2.66, 0.18),
    (6.0, 1.88, 0.20),
    (6.5, 1.20, 0.18),
    (7.0, 1.08, 0.20),
    (7.5, 1.50, 0.18),
    (8.0, 2.12, 0.20),
)

GROWTH_PRACTICE_COLUMNS = ("Input", "Exponential response", "Power response")
GROWTH_PRACTICE_ROWS = (
    (1, 1.35, 1.50),
    (2, 1.82, 3.95),
    (3, 2.46, 7.25),
    (4, 3.32, 11.30),
    (5, 4.48, 16.00),
    (6, 6.05, 21.30),
    (7, 8.17, 27.15),
    (8, 11.02, 33.55),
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
        "peak": (("Position", "Intensity"), tuple(enumerate(
            (1.02, 1.22, 2.25, 4.53, 6.05, 4.49, 2.27, 1.18, 1.03)
        )), "Position", "Intensity"),
        "wave": (PERIODIC_PRACTICE_COLUMNS, PERIODIC_PRACTICE_ROWS[:9], "Time (s)", "Signal"),
        "logcurve": (("Input", "Output"), tuple(enumerate(
            (1.01, 2.38, 3.22, 3.78, 4.2, 4.58, 4.90, 5.16), 1
        )), "Input", "Output"),
        "trials": (("Time (s)", "Trial 1 (m)", "Trial 2 (m)", "Trial 3 (m)"), (
            (1, 1, 2, 3), (2, 4, 5, 3), (3, 6, 5, 7), (4, 7, 9, 8),
            (5, 9, 10, 10), (6, 11, 14, 12), (7, 14, 15, 14), (8, 15, 16, 16),
        ), "Time (s)", "Trial 1 (m)"),
        "errors": (("Time (s)", "Trial A", "Trial B", "Error A", "Error B"), (
            (1, 2.2, 4.1, .35, .5), (2, 4.0, 6.1, .3, .6), (3, 5.8, 8.3, .4, .75),
            (4, 8.1, 10.6, .35, .6), (5, 10.1, 13.2, .45, .8), (6, 12.2, 15, .5, .9),
            (7, 14.1, 16.6, .6, .9), (8, 15.8, 18.7, .55, .85),
        ), "Time (s)", "Trial A"),
        "matched": (("Sample", "Before", "After"), (
            (1, 7.0, 7.4), (2, 8.4, 8.6), (3, 6.2, 6.3), (4, 7.7, 8.3),
            (5, 8.1, 8.0), (6, 6.9, 7.1), (7, 7.8, 8.3), (8, 7.5, 7.8),
        ), "Sample", "Before"),
        "linear": (LINEAR_PRACTICE_COLUMNS, LINEAR_PRACTICE_ROWS, "Time (s)", "Measurement"),
        "curve": (CURVE_PRACTICE_COLUMNS, CURVE_PRACTICE_ROWS, "Input", "Response"),
        "log": (LOG_PRACTICE_COLUMNS, LOG_PRACTICE_ROWS, "Step", "Signal"),
        "groups": (GROUP_PRACTICE_COLUMNS, GROUP_PRACTICE_ROWS, "Observation", "Measurement"),
        "periodic": (PERIODIC_PRACTICE_COLUMNS, PERIODIC_PRACTICE_ROWS, "Time (s)", "Signal"),
        "growth": (GROWTH_PRACTICE_COLUMNS, GROWTH_PRACTICE_ROWS, "Input", "Exponential response"),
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
        tab="data",
        extra_query=(("graph_type", "Scatter"), ("yerr_col", "")),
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
        "Duplicate a figure, change the copy, then save the whole project as a .figurecheck file.",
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
    "cubic-spline-curve-fitting": _practice(
        "Fit one smooth cubic B-spline, adjust its X-region boundaries, and inspect the residuals before accepting the extra flexibility.",
        "Try cubic spline fitting",
        tab="fit",
        mode="Pro",
        dataset="curve",
        extra_query=(
            ("fit_model", "Cubic spline"),
            ("spline_boundaries", "0, 2, 5, 8"),
            ("show_residuals", "1"),
        ),
    ),
    "polynomial-regression-degree": _practice(
        "Compare quadratic, cubic, and higher-degree polynomials on the same data while watching residuals and the fit check.",
        "Compare polynomial degrees",
        tab="fit",
        mode="Pro",
        dataset="curve",
        extra_query=(("fit_model", "Polynomial"), ("degree", "2"), ("show_residuals", "1")),
    ),
    "fourier-curve-fitting-periodic-data": _practice(
        "Fit a repeating signal with one Fourier term, then add terms only when residual and validation evidence support them.",
        "Fit periodic example data",
        tab="fit",
        mode="Pro",
        dataset="periodic",
        extra_query=(("fit_model", "Fourier"), ("degree", "1"), ("show_residuals", "1")),
    ),
    "exponential-vs-power-law-fit": _practice(
        "Fit the exponential response, then switch Y to the power response and compare Exponential and Power models on the original scale.",
        "Compare exponential and power fits",
        tab="fit",
        mode="Pro",
        dataset="growth",
        extra_query=(("fit_model", "Exponential"), ("show_residuals", "1")),
    ),
}


_CONTROL_TOUR_GUIDANCE = {
    "data": (
        "Setup chooses what to plot",
        "Pick one column for the horizontal axis (X) and another for the vertical axis (Y). Add a second Y column to compare two sets of readings.",
    ),
    "graph": (
        "Style changes the look",
        "Give your graph a title, label the axes and choose colors. Your measurements stay the same.",
    ),
    "fit": (
        "Fit adds a line or curve",
        "Choose Linear for a straight trend. Look for places where the points consistently sit above or below the line.",
    ),
    "stats": (
        "Stats helps you check the data",
        "Choose which set of points to study. Start with Overview for a summary or open Outliers to look for unusual readings.",
    ),
    "export": (
        "Export makes a copy to share",
        "Choose a picture or PDF for a report. To edit the graph later, use Saves to download a project file.",
    ),
}

_WORKSPACE_TOUR_GUIDANCE = {
    "figure": (
        "See your graph in Figure",
        "Each dot is a pair of measurements. Select a dot to check its values or find the row it came from.",
    ),
    "data": (
        "Edit the numbers in Data table",
        "Each row is one observation. When you change a value here, the graph in Figure updates too.",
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
        "Click the Group column letter, then choose Group by column. You can select numeric column letters the same way to set X, Y, uncertainty, or additional series.",
        "[data-sheet-column-select='3']",
        workspace_tab="data",
    ),
    "spreadsheet-editing": TutorialTourStep(
        "Select a range",
        "Start at A1. Select down to A3, then drag the blue corner to continue the sequence.",
        "[data-sheet-row='0'][data-sheet-column='0']",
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
        "Add uncertainty",
        "Choose Uncertainty for Y error. The bars show the size of the uncertainty on each measurement.",
        "#yerr",
        control_tab="data",
    ),
    "uncertainty-calculations": TutorialTourStep(
        "Read the gradient bounds",
        "Compare the best, minimum, and maximum gradients here. Automatic limits check every included Y error bar. Manual mode lets you adjust each line and highlights bars it misses.",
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
        "Open Saves for named projects or Download .figurecheck. Figures keeps different views of your measurements together.",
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
        "A is time (X) and B is the measurement (Y). Select a column letter to change what it plots.",
        "[data-sheet-column-select='1']",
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
    "cubic-spline-curve-fitting": TutorialTourStep(
        "Set the fitting regions",
        "The boundaries balance short and long X regions. Start with a few meaningful values, then inspect the curve and residuals near each boundary.",
        "input[name='spline_boundaries']",
        control_tab="fit",
    ),
    "polynomial-regression-degree": TutorialTourStep(
        "Increase degree cautiously",
        "Move from degree 2 upward one step at a time. Keep extra terms only when residual structure and validation evidence improve.",
        "input[name='degree']",
        control_tab="fit",
    ),
    "fourier-curve-fitting-periodic-data": TutorialTourStep(
        "Choose the number of Fourier terms",
        "Begin with one repeating component. Extra harmonics should improve validation, not merely reduce error on these points.",
        "input[name='degree']",
        control_tab="fit",
    ),
    "exponential-vs-power-law-fit": TutorialTourStep(
        "Compare model forms",
        "Switch between Exponential and Power while keeping the same response selected, then compare the original-scale residual patterns.",
        "select[name='fit_model']",
        control_tab="fit",
    ),
}


for _slug, _task in TASKS.items():
    _lesson = LESSONS[_slug]
    TUTORIAL_PRACTICES[_slug] = _practice(
        _task.intro, "Try: " + _lesson["title"], tab=_task.tab, dataset=_task.dataset,
        mode="Pro" if _slug in PRO_TASKS else "Simple", workspace=_task.workspace,
        extra_query=tuple({"title": _lesson["title"], "graph_type": "Scatter", "yerr_col": "", **_task.settings}.items()),
    )
    _TUTORIAL_FOCUS_STEPS[_slug] = TutorialTourStep(
        _lesson["title"], _task.prompt or _lesson["steps"][1]["text"], _task.selector,
        control_tab=_task.tab, stats_tab=_task.stats_tab, workspace_tab=_task.workspace,
    )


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
            "Try it with sample data",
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
        description="Start with a blank table or file, then choose the points, labels and fit.",
        tutorial_slugs=("getting-started", "csv-to-scatter-plot", "select-chart-range",
                        "first-trend-line", "edit-chart-labels", "split-screen"),
    ),
    TutorialSection(
        slug="fit-recipes",
        title="Fit a specific model",
        description="Choose a curve, set constraints, and troubleshoot missing fits.",
        tutorial_slugs=tuple(
            slug for slug, task in TASKS.items()
            if task.tab == "fit" and slug not in PRO_TASKS and slug != "first-trend-line"
        ),
    ),
    TutorialSection(
        slug="pro-workflows",
        title="Pro workflows",
        description="Calculate columns, fit groups, compare samples and export results.",
        tutorial_slugs=PRO_TASKS,
    ),
    TutorialSection(
        slug="data-spreadsheets",
        title="Data and spreadsheets",
        description="Import, enter, calculate, group, and prepare measurements for plotting.",
        tutorial_slugs=("average-trials", "find-and-sort", "spreadsheet-formulas", "data-and-series", "spreadsheet-editing"),
    ),
    TutorialSection(
        slug="graph-design-uncertainty",
        title="Graph design and uncertainty",
        description="Choose an honest presentation, show uncertainty, and prepare final figures.",
        tutorial_slugs=(
            "series-error-bars",
            "better-graphs",
            "rename-legend",
            "zoom-axis-range",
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
            "inspect-measurements",
            "fits-and-statistics",
            "choosing-a-curve-fit",
            "interpreting-r-squared-and-correlation",
            "how-to-read-residual-plot",
            "outliers-and-data-cleaning",
            "exclude-outlier-fit",
            "cubic-spline-curve-fitting",
            "polynomial-regression-degree",
            "fourier-curve-fitting-periodic-data",
            "exponential-vs-power-law-fit",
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
        tutorial_slugs=("save-and-reopen", "exporting", "saving-work"),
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
  for (const card of cards) {
    const topic = card.closest("section").querySelector("h2").textContent;
    const title = card.querySelector(".lesson-guide").textContent;
    const video = card.querySelector(".lesson-poster");
    video.dataset.lesson = video.pathname.split("/").pop();
    card.dataset.search = [topic, title, card.dataset.search, video.dataset.lesson, "video"].join(" ").toLowerCase();
  }
  const topics = [...document.querySelectorAll("[data-topic]")];
  const reset = document.getElementById("tutorial-reset");
  const more = document.getElementById("tutorial-more");
  function filterTutorials() {
    const words = input.value.toLowerCase().split(/[^a-z0-9]+/).filter(Boolean);
    const active = sections.find(group => "#" + group.id === location.hash);
    const all = location.hash === "#all";
    const first = !active && !all && !words.length;
    const group = first ? sections[0] : active;
    let visible = 0;
    for (const section of sections) {
      let count = 0;
      for (const card of section.querySelectorAll("[data-tutorial-card]")) {
        card.hidden = !words.every(word => card.dataset.search.includes(word));
        if (!card.hidden) count++;
      }
      section.hidden = !count || (group && section !== group);
      if (!section.hidden) visible += count;
      section.querySelector(".tutorial-section-count").textContent = count;
    }
    for (const link of topics) {
      const selected = link.hash === (group ? "#"+group.id : "#all");
      if (selected) link.setAttribute("aria-current", "true");
      else link.removeAttribute("aria-current");
    }
    status.textContent = visible + (visible === 1 ? " tutorial" : " tutorials");
    empty.hidden = visible !== 0;
    reset.hidden = !input.value;
    more.hidden = !group || !!words.length;
  }
  function select(hash, push) {
    const url = new URL(location.href);
    url.hash = hash;
    url.searchParams.delete("q");
    history[push ? "pushState" : "replaceState"](null,"",url);
    filterTutorials();
  }
  for (const link of [...topics, more]) link.addEventListener("click", e => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    input.value = "";
    select(link.hash,true);
    if (link === more || document.querySelector(".tutorial-layout").getBoundingClientRect().top < 0) {
      document.querySelector(".tutorial-layout").scrollIntoView({block:"start"});
    }
    document.querySelector(".library-filters [aria-current]")?.scrollIntoView({block:"nearest",inline:"nearest"});
  });
  input.addEventListener("input", () => select("",false));
  reset.addEventListener("click", () => {input.value=""; select("",false); input.focus();});
  function restore() {
    input.value = new URLSearchParams(location.search).get("q") || "";
    filterTutorials();
  }
  window.addEventListener("popstate",restore);
  window.addEventListener("hashchange",restore);
  restore();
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
    from figurecheck.web.labs import EXPERIMENTS, PRACTICE
    allowed = {tutorial.image_filename for tutorial in TUTORIALS if tutorial.image_filename}
    allowed.update(lab.image for lab in EXPERIMENTS)
    allowed.update(f"process-{slug}.png" for slug in PRACTICE)
    if filename not in allowed or Path(filename).name != filename:
        return None
    path = Path(__file__).with_name("static") / "examples" / filename
    return path.read_bytes() if path.is_file() else None


def _tutorial_card(item: Tutorial) -> str:
    slug = escape(item.slug, quote=True)
    url = f"/tutorial/{slug}"
    title = escape(LESSONS[item.slug]["title"])
    # Keep the index small. The complete description and transcript live on the guide.
    search = escape(f"{item.search_terms} {item.title}".lower(), quote=True)
    return (
        f'<div class="tutorial-card" data-tutorial-card data-search="{search}">'
        f'<a class="lesson-poster" href="{url}#watch" aria-label="Watch {title}">'
        f'<img loading="lazy" width="960" height="540" alt="" src="{MEDIA_PATH}{slug}.jpg?v={MEDIA_REVISION}">'
        f'<span>0:{duration(item.slug):02d}</span></a>'
        f'<a class="lesson-guide" href="{url}"><strong>{title}</strong></a>'
        f'<div class="pick-actions"><form method="post" action="/tutorial/start">'
        f'<button value="{slug}" name="slug" aria-label="Try {title}">Try example</button>'
        f'</form><a href="{url}">Read guide</a></div></div>'
    )


def render_tutorial_index() -> bytes:
    section_navigation = "".join(
        f'<a href="#section-{escape(section.slug, quote=True)}" data-topic>{escape(section.title)}</a>'
        for section in TUTORIAL_SECTIONS
    )
    sections: list[str] = []
    for section in TUTORIAL_SECTIONS:
        cards = "".join(_tutorial_card(item) for item in _section_tutorials(section))
        sections.append(
            f'<section class="tutorial-hub-section" id="section-{escape(section.slug, quote=True)}" '
            f'data-tutorial-section><div class="tutorial-hub-section-heading">'
            f"<div><h2>{escape(section.title)}</h2><p>{escape(section.description)}</p></div>"
            f'<span class="tutorial-section-count">{len(section.tutorial_slugs)}</span></div>'
            f'<div class="tutorial-hub-grid">{cards}</div></section>'
        )
    sections_html = "".join(sections)
    body = f"""
    <main class="tutorial-page tutorial-library">
      {site_header("tutorial")}
      <div class="library-intro">
        <div><h1>Video tutorials</h1>
          <p>Watch a 28-second lesson. Try the same data in a new graph.</p></div>
        <div class="library-finder" role="search">
          <label for="tutorial-search" data-phone-icon="search" aria-label="Find a tutorial"></label>
          <input id="tutorial-search" type="search" placeholder="Search videos and guides" autocomplete="off"
                 title="Search by topic, such as uncertainty or outliers" aria-label="Find a tutorial">
          <button id="tutorial-reset" type="button" aria-label="Clear search" data-phone-icon="close" hidden></button>
        </div>
      </div>
      <div class="tutorial-layout">
        <nav class="tutorial-nav library-filters" aria-label="Tutorial topics">
          <strong>Topics</strong>
          {section_navigation}
          <a href="#all" data-topic>All {len(TUTORIALS)} videos</a>
        </nav>
        <article class="tutorial-content">
          <span id="tutorial-search-status" class="accessible-count" aria-live="polite">{len(TUTORIALS)} tutorials</span>
          <p class="tutorial-search-empty" id="tutorial-search-empty" hidden>No tutorials match that search. Try “curve” or “error bars”.</p>
          {sections_html}
          <a href="#all" id="tutorial-more" hidden>Browse all {len(TUTORIALS)} videos <span data-phone-icon="arrow"></span></a>
        </article>
      </div>
    </main>
    {TUTORIAL_SEARCH_JS.replace("<script>", script_tag())}
    """
    return page(
        "Scientific plotting tutorials and practical guides | FigureCheck",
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
        lightweight=True,
    ).encode("utf-8")


def render_tutorial_page(slug: str) -> bytes | None:
    tutorial = next((item for item in TUTORIALS if item.slug == slug), None)
    if tutorial is None:
        return None

    section = next(group for group in TUTORIAL_SECTIONS if slug in group.tutorial_slugs)
    sequence = _section_tutorials(section)
    current_index = sequence.index(tutorial)
    next_tutorial = sequence[current_index + 1] if current_index + 1 < len(sequence) else None
    navigation = _tutorial_navigation(slug)
    next_link = (
        f'<a class="button primary compact" href="/tutorial/{escape(next_tutorial.slug, quote=True)}">'
        f"Next: {escape(next_tutorial.eyebrow)}</a>"
        if next_tutorial is not None
        else '<a class="button primary compact" href="/app">Open FigureCheck</a>'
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
              <small>Practice with sample data in a separate project.</small>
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
        "keywords": tutorial.search_terms or tutorial.eyebrow,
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
    if slug in LESSONS:
        article_data["video"] = video_metadata(slug)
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
      {site_header("tutorial")}
      <div class="tutorial-layout">
        <nav class="tutorial-nav" aria-label="FigureCheck tutorials">
          <strong>Tutorials</strong>
          {navigation}
        </nav>
        <article class="tutorial-content">
          <div class="tutorial-crumbs"><a href="/tutorial">Video tutorials</a><span data-phone-icon="next"></span>
            <a href="/tutorial#section-{escape(section.slug)}">{escape(section.title)}</a></div>
          <h1>{escape(tutorial.title)}</h1>
          <p class="tutorial-lead">{escape(tutorial.lead)}</p>
          {video_player(slug)}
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
        lightweight=True,
    ).encode("utf-8")
