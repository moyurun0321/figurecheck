"""Public entrance. These examples use the same observations and fitter as the workspace."""
from functools import lru_cache
from html import escape
import json
from urllib.parse import parse_qs

from figurecheck import __version__
from figurecheck.core.fitting import fit_curve
from figurecheck.web import help_chat
from figurecheck.web.lessons import COVER, MEDIA_PATH, PORTRAIT, PROMO, promo_metadata
from figurecheck.web.releases import offline_release, windows_release
from figurecheck.web.tutorials import tutorial_practice
from figurecheck.web.ui import page


def is_home(query: dict) -> bool:
    # Previous releases put project links and sign-in redirects at /.
    return not query.keys() & {"sid", "code", "error", "workspace_mode", "theme", "language"}


def example_settings(slug: str) -> dict:
    settings = dict(tutorial_practice(slug).query)
    # The Fourier lesson deliberately starts underfit. This example spans two cycles.
    if settings.get("fit_model") == "Fourier":
        settings["degree"] = "2"
    settings.pop("show_residuals", None)
    return settings


@lru_cache(maxsize=1)
def examples() -> list[dict]:
    plots = []
    for slug, label in (
        ("fourier-curve-fitting-periodic-data", "Wave"),
        ("gaussian-peak", "Peak"),
        ("linear-fit-slope", "Linear"),
    ):
        practice = tutorial_practice(slug)
        settings = example_settings(slug)
        xs, ys = zip(*(row[:2] for row in practice.rows))
        fit = fit_curve(xs, ys, settings["fit_model"], int(settings.get("degree", 2)))
        plots.append({
            "slug": slug, "label": label, "x": settings["x_col"], "y": settings["y_col"],
            "points": list(zip(xs, ys)), "curve": [round(y, 5) for y in fit.curve_y], "score": fit.r_squared,
        })
    return plots


def values(slug, edits):
    plot = next((p for p in examples() if p["slug"] == slug), None)
    if not plot or len(edits) > 4096:
        raise ValueError("Unknown example.")
    try:
        inputs = json.loads(edits)
    except (ValueError, RecursionError):
        raise ValueError("Check your example values.") from None
    if (not isinstance(inputs, list) or len(inputs) != len(plot["points"])
            or not all(type(v) in (int, float) and -1e6 <= v <= 1e6 for v in inputs)):
        raise ValueError("Check your example values.")
    return inputs


def preview(body):
    try:
        fields = parse_qs(body.decode(), max_num_fields=4) if len(body) <= 8192 else {}
        slug = fields.get("slug", [""])[0]
        ys = values(slug, fields.get("example_y", [""])[0])
        settings = example_settings(slug)
        fit = fit_curve([r[0] for r in tutorial_practice(slug).rows], ys, settings["fit_model"], int(settings.get("degree", 2)))
        if fit and fit.r_squared is not None:
            return json.dumps({"curve": fit.curve_y, "score": fit.r_squared}, allow_nan=False).encode()
    except (ValueError, ArithmeticError, RecursionError):
        pass
    return b'{"error":"No fit for these values. Adjust the point or reset."}'


def render() -> bytes:
    plots = examples()
    choices = "".join(
        f'<button type="button" data-example="{i}" aria-pressed="{"true" if not i else "false"}">{p["label"]}</button>'
        for i, p in enumerate(plots)
    )
    ai = (
        '<a class="home-ai" href="/app?build=ai"><span data-phone-icon="sparkles"></span>Build graph with AI</a>'
        if help_chat.enabled() else ""
    )
    version = windows_release()["version"]
    offline = offline_release()
    local_download = f"""
      <section class="home-windows" id="offline">
        <div><h2>Work offline on Windows</h2>
        <p>Extract the ZIP and open FigureCheck Offline.exe. Use a .figurecheck file to move projects between devices.
        Plots, calculations and lessons work offline. AI is optional and requires internet and sign-in.</p>
        <p>64-bit Windows &middot; Unsigned &middot; SHA-256: <code>{offline["sha256"]}</code></p></div>
        <a class="home-primary" href="{escape(offline['url'], quote=True)}" data-analytics-event="download_offline">
          <span data-phone-icon="download"></span>Download offline ZIP</a>
      </section>
    """ if offline else ""
    body = f"""
    <link rel="stylesheet" href="/static/glass/home.css?v={__version__}">
    <header class="site-head">
      <a class="site-name" href="/"><img src="/favicon.png?v={__version__}" alt="">FigureCheck</a>
      <nav id="site-links" aria-label="Main">
        <a href="/tutorial">Tutorials</a><a href="/tools">Free tools</a>
        <a href="/science">Science guides</a><a href="/about">About</a>
      </nav>
      <a href="/app" class="home-open">Open app <span data-phone-icon="arrow"></span></a>
      <button type="button" aria-label="Navigation" aria-expanded="false" aria-controls="site-links" data-phone-icon="menu"></button>
    </header>
    <main class="home">
      <section class="home-hero" aria-label="Scientific graph maker">
        <div class="hero-copy">
          <h1>Scientific graphs,<br><em>made simple.</em></h1>
          <p>Plot your data, fit curves, and check uncertainty. <br>Export a figure ready for your lab report.</p>
          <div class="hero-actions">
            <a href="/app" class="home-primary" data-analytics-event="open_app">Start graphing <span data-phone-icon="arrow"></span></a>
            <a href="/windows" class="home-download" data-analytics-event="download_windows" title="Download for Windows (.exe)">
              <span data-phone-icon="download"></span>Download for Windows</a>
          </div>
          <div class="home-shortcuts">
            {ai}
            <a href="{MEDIA_PATH}{PROMO}" id="watch-demo" aria-haspopup="dialog" aria-controls="demo"
               data-analytics-event="watch_promo"><span data-phone-icon="play"></span>Watch demo <small>0:28</small></a>
          </div>
        </div>
        <dialog id="demo" aria-labelledby="demo-title">
          <header><h2 id="demo-title">FigureCheck in 28 seconds</h2>
            <button type="button" aria-label="Close video" data-phone-icon="close" autofocus></button>
          </header>
          <video aria-labelledby="demo-title" controls preload="none" playsinline data-poster="{MEDIA_PATH}{COVER}">
            <source media="(max-width: 640px) and (orientation: portrait)" src="{MEDIA_PATH}{PORTRAIT}" type="video/mp4">
            <source src="{MEDIA_PATH}{PROMO}" type="video/mp4">
          </video>
          <p hidden>Playback unavailable. <a href="{MEDIA_PATH}{PROMO}">Open the video directly</a></p>
          <details><summary>Video transcript</summary>
            <p>One point falls 2.07 m below the fitted curve. How would you spot it?</p>
            <p>Paste your data, choose X and Y, and make a chart. Fit a curve without code.
            The residual plot shows the point 2.07 m below the curve at 1.6 seconds.</p>
            <p>On a phone, pinch to zoom in. Export the plot as PDF, PNG or SVG, or export the Python code.</p>
          </details>
        </dialog>
        <figure class="home-plot">
          <div class="plot-area">
            <canvas id="live-example" tabindex="0" aria-describedby="example-value"></canvas>
            <output id="example-value" aria-live="polite"></output>
          </div>
          <figcaption>
            <div role="group" aria-label="Example dataset">{choices}</div>
            <button type="button" id="edit-example" aria-expanded="false" aria-controls="example-editor">Edit points</button>
            <form action="/tutorial/start" method="post" id="example-open">
              <input type="hidden" name="example_y" id="example-y">
              <input type="hidden" name="example" value="1">
              <input id="example-slug" type="hidden" name="slug" value="{plots[0]['slug']}">
              <button type="submit">Open this example <span data-phone-icon="open"></span></button>
            </form>
          </figcaption>
          <div id="example-editor" hidden>
            <label><span id="axis-name"></span><select id="example-point"></select></label>
            <label><span id="response-name"></span><input type="number" step="any" min="-1000000" max="1000000" id="example-value-input"></label>
            <button id="reset-example" type="button">Reset</button>
            <output id="example-score" aria-live="polite"></output>
          </div>
        </figure>
      </section>
      <section class="home-learn home-labs">
        <div><h2>Explore a science lab</h2><a href="/science">All science guides <span data-phone-icon="arrow"></span></a></div>
        <div class="home-guides">
          <a href="/science/pendulum-gravity"><img src="/static/examples/lab-pendulum-gravity.png" alt="" loading="lazy">
            <strong>Measure gravity</strong><span>Ten swings, a stopwatch and a straight line.</span></a>
          <a href="/science/arrhenius-activation-energy"><img src="/static/examples/lab-arrhenius-activation-energy.png" alt="" loading="lazy">
            <strong>Find activation energy</strong><span>Turn a negative slope into a result in kJ/mol.</span></a>
          <a href="/science/cepheid-period-luminosity"><img src="/static/examples/lab-cepheid-period-luminosity.png" alt="" loading="lazy">
            <strong>Read the stars</strong><span>Why do brighter Cepheids have smaller magnitudes?</span></a>
        </div>
      </section>
      <section class="home-learn">
        <div><h2>From data to a figure</h2><a href="/tutorial">View tutorials <span data-phone-icon="arrow"></span></a></div>
        <div class="home-guides">
          <a href="/tutorial/csv-to-scatter-plot"><img src="/static/lessons/csv-to-scatter-plot.jpg" alt="" loading="lazy">
            <strong>Plot your first dataset</strong><span>Start with a spreadsheet or a blank table.</span></a>
          <a href="/tutorial/choosing-a-curve-fit"><img src="/static/lessons/choosing-a-curve-fit.jpg" alt="" loading="lazy">
            <strong>Find a curve that fits</strong><span>Compare models and look for patterns in the residuals.</span></a>
          <a href="/tutorial/ib-gradient-uncertainty"><img src="/static/lessons/ib-gradient-uncertainty.jpg" alt="" loading="lazy">
            <strong>Show uncertainty</strong><span>Use error bars to estimate a range of plausible slopes.</span></a>
        </div>
      </section>
      <section class="home-windows" id="windows">
        <div><h2>FigureCheck for Windows</h2>
        <p>Launch the same online workspace in a dedicated Edge or Chrome window. An internet connection is required.</p>
        <p>Portable .exe &middot; v{version} &middot; Unsigned, so Windows may show a publisher warning.
        <a href="/windows.sha256">SHA-256 checksum</a></p></div>
        <a class="home-primary" href="/windows"><span data-phone-icon="download"></span>Download for Windows (.exe)</a>
      </section>
      {local_download}
    </main>
    <footer class="site-foot"><strong>FigureCheck</strong><a href="/app">Open app</a>
      <a href="/science">Read science guides</a><a href="/tutorial" data-help-chat>Help chat</a><a href="/validation">Validation</a>
      <a href="/changelog">Changelog</a><a href="/about">About</a></footer>
    <script type="application/json" id="example-data">{json.dumps(plots, separators=(',', ':'))}</script>
    <script defer src="/static/glass/home.js?v={__version__}"></script>
    """
    return page(
        "FigureCheck | Free Scientific Graph Maker and Curve Fitting Tool", body,
        canonical_path="/", og_type="website", lightweight=True,
        image_path="/static/examples/scientific-scatter-plot-with-error-bars.png",
        description="Make scientific graphs online or on Windows. Plot spreadsheets, fit curves, add error bars and export publication-ready figures with FigureCheck.",
        structured_data={"@context": "https://schema.org", "@type": "WebSite",
                         "name": "FigureCheck", "url": "https://figurecheck.app/",
                         "video": promo_metadata()},
    ).encode("utf-8")
