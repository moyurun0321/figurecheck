"""Visible release checks, known limitations and change history."""
from html import escape
import json

from figurecheck.core.validation import published_report
from figurecheck.web.science_guides import _header, _footer
from figurecheck.web.ui import page


CHANGES = (
    ("2.9.1", "Clearer research previews", "See when the AI is calculating from public records. Graph previews identify Python calculations and check for missing lines when you ask for a specific number of series."),
    ("2.9.0", "Calculate graphs from public records", "For web graphs, Sol and Astra can use Python to count and compare records in public spreadsheets. Follow-ups keep the requested years, check for missing groups and show a preview with the sources before you open the editable graph."),
    ("2.8.0", "More room for your graph and smarter sheets", "Hide the top bar, drag the chart editor into a resizable pane, and rename categories without changing your data. Pasted tables recognize headings and update the figure sooner. Try RAND, RANDBETWEEN and more spreadsheet functions, with F9 to recalculate."),
    ("2.7.0", "Five new chart types and flexible views", "Compare parts of a total with stacked columns or bars, show change with area and step charts, or compare distributions with violin plots. On desktop, drag tabs to reorder them, split the view or open a connected window."),
    ("2.6.3", "More complete AI graphs and accurate curves", "Web comparisons recheck missing categories and flag partial results. Function plots separate reciprocal and tangent branches, averages keep shared units, and previews show working time."),
    ("2.6.2", "Follow a web search", "When web access is off, FigureCheck can ask before looking up missing information. See elapsed work time and sites returned during longer searches. Preview column and bar charts with category names from cited data, images and PDFs."),
    ("2.6.1", "Chat beside your graph", "Expand a sidebar or docked chat to full screen and return to your work. Read equations, tables and diagrams in any layout. Web search stays on in this tab until you turn it off. Preview a cited series alongside your existing data, matched by X, then apply or undo it."),
    ("2.6.0", "Research first, graph second", "Read cited findings before reviewing an editable graph. Chat supports equations, diagrams, copyable tables and code. Mathematical plots can use special functions such as zeta and gamma. Public graph research can step up from Luna to Sol Extra High. Fast uses two allowance units per attempt instead of one."),
    ("2.5.7", "Shorter AI limits", "AI usage rolls off after five hours instead of a day. Chat shows how long to wait when a limit is reached."),
    ("2.5.6", "AI request handling", "Busy requests wait briefly. If an automatic Sol upgrade is unavailable, Luna can continue within its allowance. Request limits no longer show unrelated tutorials."),
    ("2.5.5", "Music for the homepage demo", "The 84-second walkthrough now has an original instrumental soundtrack on phones and desktops. Captions and chapter links are unchanged."),
    ("2.5.4", "Research, follow-ups and a new demo", "Queue follow-ups while AI works. Fast keeps your chosen model and effort; complex Luna requests can move to Sol. Web research uses cited evidence, never a built-in graph. Compare approved measurements in a separate step with search disabled. The homepage demo now includes a practice CSV and chapter links."),
    ("2.5.3", "Sign-in and AI graph fixes", "Sign in from the homepage or microphone prompt. Follow progress in chat, open cited graphs in the editor, and use the smoother model slider or lightning button for Luna Fast."),
    ("2.5.2", "AI presets and dark mode", "Choose a model and reasoning level with one slider, review voice sharing before starting a call, and use the new charcoal theme."),
    ("2.5.1", "Full-screen graph builder", "Start an AI graph in full screen. Attach a file with + and choose a model beside the microphone."),
    ("2.5.0", "Voice and model selection", "Choose Luna, Terra, Sol or GPT-6.3 Astra in chat. Start GPT-Live 1.2 with the microphone on the web. Spoken tasks use the chat tools and edit previews."),
    ("2.4.1", "Public usage statistics", 'See active browser counts and server activity on the <a href="/stats">usage page</a>.'),
    ("2.4.0", "More ways to show your data", 'Choose Column or Horizontal bar to compare named measurements, Histogram to count values in intervals, or Box plot to compare groups. Select one numeric column and choose Make chart to start a histogram. Click a bar or a box to inspect it. Stats summarizes the raw values, and the original table stays editable.'),
    ("2.3.1", "Private workspaces and more control over your figures", 'Your project now requires the original browser session. A copied address cannot open a private table. Reopen saved copies from Saves. Ask AI for one graph per measurement in a shared project and review the set before applying. Resize split panes, adjust each series color in Style and match clearly labeled uncertainty, unc, error and err columns to the axes. See <a href="/about#ai-use">how FigureCheck uses AI</a>. The Windows and Mac launchers open the same online editor.'),
    ("2.3.0", "Start with a spreadsheet and learn as you go", 'Try a graph on the homepage or open a blank table. Select cells, then choose Insert &gt; Chart. Double-click a figure to edit it, or keep the sheet beside it with Split view. Name a project independently from its graph and reopen recent work on this device. The <a href="/tutorial">video library</a> now includes 59 short lessons with captions and practice data. Watch a step while you work, from <a href="/tutorial/average-trials">averaging trials</a> to <a href="/tutorial/compare-curve-predictions">comparing curves</a>.'),
    ("2.2.0", "From measurements to an editable graph", 'Start with a file, paste values or type in a blank sheet. Setup now groups each Y series with its graph settings. Style changes appearance; Export includes the final checks. Use <a href="/tutorial/spreadsheet-formulas">formula suggestions</a>, fill, sort and search across table pages. In FigureCheck AI, preview columns or extracted measurements, apply an editable graph and follow up with fits or questions. Review sourced web tables against their references.'),
    ("2.1.0", "Try options before changing a graph", "FigureCheck AI can inspect a table, compare fits and use the results to propose a change. Ask for a specific visible series by name, or keep a separate figure. Check the proposed settings and choose Apply or Cancel. Changes to a graph can be undone."),
    ("2.0.1", "PDFs and uncertainty bars in chat", "Ask for a publication PDF and download it in one step after reviewing it, or add error bars using an existing column. Review graph changes before applying them. Share current table starts checked, with confirmation before sending measurements for analysis."),
    ("2.0.0", "One project, multiple figures", 'Name, duplicate, compare and archive figures. Changes to the shared measurements feed linked analyses. Download a portable <a href="/tutorial/saving-work">.figurecheck project</a> or open a copy without signing in. Version 1 web saves still open. Fit now remembers a different model for each visible series and group. One FigureCheck AI conversation can review a table, propose edits and add another figure. Online AI requires sign-in and permission to read your table.'),
    ("1.19.0", "Linked measurements and analysis history", "Process experimental data, preview each calculation and reopen linked results. Download a dated history. AI proposals need approval; FigureCheck reports the calculated values."),
    ("1.18.0", "Compare models and propagate errors", "Use held-out RMSE, residual overlays, mean and prediction intervals, asymmetric errors on both axes, straight-line orthogonal regression and Monte Carlo propagation."),
    ("1.17.0", "Custom regression", "Fit your own equation with bounded and fixed parameters. Inspect coefficient intervals, covariance and convergence. Export the solver and the fitted statistics."),
    ("1.16.0", "First plots and reproducible checks", "Edit the example, paste a table, explore science labs and inspect a plotted point. The exponential fit now tries both growth and decay on the scale of the measurements."),
    ("1.15.1", "Product demo", "The 28-second demo supports phones, desktop and a transcript."),
    ("1.15.0", "A new home", "The editor moved to /app. The Windows launcher and web editor share an interface."),
    ("1.14.1", "Uncertainty by series", "Each Y series can have its own error column. The spreadsheet asks which series it belongs to."),
    ("1.14.0", "Image tables", "Editable transcription of numeric image tables, plus undo for calculated columns."),
)


def validation_html():
    data = published_report()
    rows = data["checks"]
    count = sum(r["passed"] for r in rows)
    def number(x):
        return f"{x:.13g}" if x is not None else "Unavailable"
    table = "".join(
        f"<tr><th>{escape(r['case'])}</th><td>{escape(r['quantity'])}</td>"
        f"<td>{number(r['expected'])}</td><td>{number(r['actual'])}</td>"
        f"<td>{r['tolerance']:.3g}</td><td>{'Pass' if r['passed'] else 'Check failed'}</td></tr>"
        for r in rows
    )
    env = " &middot; ".join(f"{k} {escape(v)}" for k, v in data["packages"].items())
    links = " ".join(
        f'<a href="https://www.itl.nist.gov/div898/strd/{kind}/data/LINKS/DATA/{name}.dat">{name}</a>'
        for name, kind in [("Norris", "lls"), ("Pontius", "lls"), ("Misra1a", "nls"), ("BoxBOD", "nls")]
    )
    exported = ("The build ran generated Python files for built-in and custom regression and checked their predictions against FigureCheck at every observed X. It also checked two simultaneous fits (y = 2x + 1 and y = x² − 3x + 2), with one excluded measurement on just the first line."
                if data["exports"] else "This local report omits the separate Python export check. Run the build command below for that test.")
    return f"""<section class="public-hero"><span class="eyebrow">Numerical validation &middot; v{data['version']}</span>
    <h1>{count} of {len(rows)} checks passed</h1>
    <p>These checks compare specific calculations with published reference values or known solutions. They are not certification by NIST or evidence that a particular model suits your experiment.</p>
    <a class="text-link" href="/validation.json">View results as JSON</a></section>
    <div class="report-table" tabindex="0" role="region" aria-label="Numerical checks"><table>
    <thead><tr><th>Example</th><th>Quantity</th><th>Reference</th><th>FigureCheck</th><th>Max absolute error</th><th>Result</th></tr></thead>
    <tbody>{table}</tbody></table></div>
    <div class="article-copy"><h2>What was compared?</h2>
    <p>We use the original observations from the <a href="https://www.nist.gov/itl/sed/statistical-reference-datasets">NIST statistical reference datasets</a>: {links}.
    Norris uses an intercept and slope; Pontius includes a squared term. For Misra1a and BoxBOD the equation is
    a(1 &minus; exp(&minus;bx)), fitted as an exponential through zero. RSS is the sum of squared residuals.</p>
    <p>Pass means the absolute difference is no greater than the stated limit, evaluated before display rounding.
    For these nonzero NIST values the limits are 10<sup>&minus;8</sup> times the reference magnitude for linear and quadratic fits and
    10<sup>&minus;6</sup> for nonlinear fits. {exported}</p>
    <p>For 1, 2, 3 the sample standard deviation is 1 and the standard error is 1/&radic;3.
    The Welch statistic compares those observations with 2, 3, 4 (two-sided, 4 degrees of freedom; reproducible in R with
    <code>t.test(1:3, 2:4)</code>). For y = 2x + 1 at x = 0, 1, 2 with &plusmn;0.2 in Y, the extreme slopes through the bars are 1.8 and 2.2.</p>
    <p>The X and Y check uses rectangles [−0.1, 0.2] × [0.5, 1.25] and [1.8, 2.3] × [4.7, 5.2].
    The orthogonal test uses an exact line y = 3x + 1 with equal standard uncertainties.
    For x = 0 to 9 and Gaussian Y errors of SD 0.2, the analytical slope SD is 0.2/√82.5.
    The simulation check uses 8,000 draws with seed 1741 and allows 3% Monte Carlo variation.</p>
    <p>The <a href="https://www.itl.nist.gov/div898/strd/anova/SiRstv_cv.html">SiRstv reference</a> checks the SciPy
    one-way ANOVA F statistic on <a href="https://www.itl.nist.gov/div898/strd/anova/SiRstvt.dat">five NIST instruments</a>.
    This is an additional library benchmark, not a multi-group test performed on workspace data.</p>
    <p>For two groups 1&ndash;4 and 5&ndash;8, two of the 70 equally likely assignments of ranks are completely separated.
    Both exact two-sided probabilities equal 2/70. Reproduce the multiplicity check with
    <a href="https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html"><code>p.adjust(c(.01, .04, .03, .001), "BH")</code></a>.
    The calculus checks compare derivatives of t² and integrals of 2t on six unevenly spaced times starting at zero.</p>
    <h2>What is not covered?</h2>
    <p>The fit diagnostic compares degrees 2 and 15 on three independently generated noisy lines (28 points, Gaussian noise SD 0.12, seeds 202612&ndash;202614).
    It checks that the combined diagnostic flags the more complex model more strongly. This is not a general accuracy score for the classifier.
    These examples do not establish the accuracy of every fit, uncertainty interval or exported graphic.</p>
    <h2>Reproduce the checks</h2><p>Run <code>python -m figurecheck.core.validation</code> with this release's source and dependencies.
    A failed numerical check stops a production build.</p><p>Build {data['build']}<br>{env}</p></div>"""


def changelog_html():
    entries = "".join(f"<section><h2>v{v} &middot; {title}</h2><p>{description}</p></section>"
                      for v, title, description in CHANGES)
    return f"""<section class="public-hero"><span class="eyebrow">FigureCheck releases</span><h1>What's changed</h1>
    <p>Recent improvements to FigureCheck on the web and Windows.</p></section>
    <div class="article-copy">{entries}<section id="known-issues"><h2>Known limitations</h2>
    <ul><li>The Windows and Mac launchers need internet access. The separate Windows offline edition runs locally, with optional online AI. Downloads are not publisher-signed. The Mac launcher is not Apple-notarized.</li>
    <li>AI can make mistakes. Review values and destinations before applying edits. Online usage limits are shared between web and Windows and persist across server restarts.</li>
    <li>Temporary server sessions end after two hours of inactivity, after 24 hours, or when the service restarts. Reopen a saved copy from Saves. Save locally before changing browser profiles. Unsaved edits cannot be recovered by a server restart.</li>
    <li>Project files contain hidden columns and removed rows. Browser chat and temporary frozen previews are not part of a project.</li>
    <li>Linked tables are recalculated from the original. Periodogram peaks are candidates, not significance tests. Bootstrap intervals assume independent rows.</li>
    <li>Image transcription may misread digits or units. Compare the table with the original before fitting.</li>
    <li>High-degree polynomials and extrapolation can be unstable outside the observed range.</li></ul>
    <a href="/validation">Check the numerical results</a></section></div>"""


def activity_html():
    from datetime import datetime, timezone
    from figurecheck.web.private_workspaces import workspaces

    recent, users, opened, exports, started = workspaces.activity()
    now = datetime.now(timezone.utc)
    return f"""<section class="public-hero"><span class="eyebrow">FigureCheck activity</span>
    <h1>Usage statistics</h1>
    <p>Updated {now:%d %b %Y at %H:%M UTC} &middot; <a href="/stats">Refresh</a></p></section>
    <section class="activity"><h2>Active users</h2>
    <p>Estimated from distinct browser sessions with recent workspace activity.</p>
    <dl><div><dt>Last 15 minutes</dt><dd>{recent:,}</dd></div>
    <div><dt>Last 2 hours</dt><dd>{users:,}</dd></div></dl>
    <h2>Workspace activity</h2><p>Since this server started on {started:%d %b %Y at %H:%M UTC}.</p>
    <dl><div><dt>Workspaces opened</dt><dd>{opened:,}</dd></div>
    <div><dt>Figure exports served</dt><dd>{exports:,}</dd></div></dl>
    <details open><summary>What counts?</summary>
    <p>Guests and signed-in users count alike. Several projects in one browser session count once.
    Different devices can count separately. These are not registered account totals.</p>
    <p>New tables, imports, examples and reopened saves can each create a workspace.
    Exports count PNG, JPEG, SVG and PDF responses, not previews or app downloads.
    Counts cover this server only and reset when it restarts. Offline work is not included.</p></details></section>"""


def document(path):
    if path == "/validation.json":
        return json.dumps(published_report(), allow_nan=False).encode(), "application/json; charset=utf-8"
    path = path.rstrip("/")
    title, inner = (("Usage statistics", activity_html) if path == "/stats" else
                    ("Numerical validation", validation_html) if path == "/validation" else
                    ("Changelog and known issues", changelog_html))
    return page(f"{title} | FigureCheck", f'<main class="public-shell">{_header()}{inner()}{_footer()}</main>',
                canonical_path=path, description=title + " for the FigureCheck scientific graphing workspace.",
                lightweight=True).encode(), "text/html; charset=utf-8"
