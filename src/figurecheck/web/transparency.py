"""Visible release checks, known limitations and change history."""
from html import escape
import json

from figurecheck import __build_timestamp__, __version__
from figurecheck.core.validation import published_report
from figurecheck.web.changes import CHANGES, Change
from figurecheck.web.science_guides import _header, _footer
from figurecheck.web.ui import page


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


_CHANGE_LINKS = {
    "1.3.0": (("/science", "Science guides"),),
    "1.16.0": (("/validation", "Numerical checks"),),
    "2.0.0": (("/tutorial/saving-work", "Saving a project"),),
    "2.2.0": (("/tutorial/spreadsheet-formulas", "Spreadsheet formulas"),),
    "2.3.0": (
        ("/tutorial", "Video library"),
        ("/tutorial/average-trials", "Averaging trials"),
        ("/tutorial/compare-curve-predictions", "Comparing curves"),
    ),
    "2.3.1": (("/about#ai-use", "How FigureCheck uses AI"),),
    "2.4.1": (("/stats", "Usage statistics"),),
}


def _change_entry(change: Change) -> str:
    version = escape(change.version)
    date = (f'<time datetime="{change.date}">{change.date}</time>'
            if change.date else "Early prototype")
    links = " · ".join(f'<a href="{url}">{label}</a>'
                       for url, label in _CHANGE_LINKS.get(version, ()))
    return f"""<article id="v{version}" data-series="{version.split('.')[0]}">
      <div class="change-meta"><a href="#v{version}">v{version}</a><small>{date}</small></div>
      <div><h2>{escape(change.title)}</h2>
        <dl>
          <dt>Problem</dt><dd>{escape(change.problem)}</dd>
          <dt>Approach</dt><dd>{escape(change.approach)}</dd>
          <dt>Result</dt><dd>{escape(change.result)}</dd>
        </dl>{f'<p class="change-links">{links}</p>' if links else ''}
      </div>
    </article>"""


def changelog_html():
    entries = "".join(map(_change_entry, CHANGES))
    latest = escape(CHANGES[-1].version)
    series = dict.fromkeys(change.version.split(".")[0] for change in CHANGES)
    options = "".join(f'<option value="{major}">v{major}.x</option>' for major in series)
    return f"""<link rel="stylesheet" href="/static/glass/changelog.css?v={__version__}">
    <script defer src="/static/glass/changelog.js?v={__version__}&amp;build={__build_timestamp__}"></script>
    <div class="changelog" id="changelog">
      <div class="change-intro">
        <h1>Changelog</h1>
        <nav aria-label="Changelog shortcuts"><a href="#known-issues">Known limitations</a>
          <a href="#v{latest}" id="latest-change">Latest update · v{latest} ↓</a></nav>
      </div>
      <p>How FigureCheck grew from a desktop CSV plotter into a scientific graphing workspace.</p>
      <details class="change-notes"><summary>How v0.1 and v0.2 were reconstructed</summary>
        <p>v0.1 and v0.2 are retrospective labels for the prototype and the first tabbed layout.
        Version stamps began at v0.3.0. The timeline skips undocumented builds.
        Dates refer to development builds, which may precede public release.</p>
      </details>
      <form role="search" aria-label="Filter changelog" hidden>
        <input type="search" aria-label="Search changes" placeholder="Search versions, features or fixes">
        <select aria-label="Release series"><option value="">All versions</option>{options}</select>
        <select aria-label="Sort order"><option value="oldest">Oldest first</option>
          <option value="newest">Newest first</option></select>
        <output aria-live="polite">{len(CHANGES)} entries</output>
      </form>
      <div id="change-empty" hidden>No matching changes. <button type="button">Clear filters</button></div>
      <div id="change-entries">{entries}</div>
      <a href="#changelog">Back to top ↑</a>
      <div class="article-copy"><section id="known-issues"><h2>Known limitations</h2>
    <ul><li>The Windows and Mac launchers need internet access. The separate Windows offline edition runs locally, with optional online AI. Downloads are not publisher-signed. The Mac launcher is not Apple-notarized.</li>
    <li>AI can make mistakes. Review values and destinations before applying edits. Online usage limits are shared between web and Windows and persist across server restarts.</li>
    <li>Temporary server sessions end after two hours of inactivity, after 24 hours, or when the service restarts. Reopen a saved copy from Saves. Save locally before changing browser profiles. Unsaved edits cannot be recovered by a server restart.</li>
    <li>Project files contain hidden columns and removed rows. Browser chat and temporary frozen previews are not part of a project.</li>
    <li>Linked tables are recalculated from the original. Periodogram peaks are candidates, not significance tests. Bootstrap intervals assume independent rows.</li>
    <li>Image transcription may misread digits or units. Compare the table with the original before fitting.</li>
    <li>High-degree polynomials and extrapolation can be unstable outside the observed range.</li></ul>
    <a href="/validation">Check the numerical results</a></section></div></div>"""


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
