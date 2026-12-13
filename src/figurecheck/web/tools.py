from __future__ import annotations

from html import escape

from figurecheck import __version__
from figurecheck.web.ui import build_label, page


TOOLS = {
    "scientific-graph-maker": (
        "Free Scientific Graph Maker",
        "Create a scientific graph online from a spreadsheet, CSV, TSV, or Excel file, then add error bars, fits, and publication-ready labels.",
    ),
    "curve-fitting": (
        "Free Curve Fitting Tool",
        "Fit linear, polynomial, Fourier, exponential, power-law, and cubic-spline models without writing code.",
    ),
    "uncertainty-calculator": (
        "Uncertainty Calculator",
        "Calculate percentage uncertainty and max-min gradient uncertainty, then try the result in an editable scientific graph.",
    ),
}


def tool_slugs() -> tuple[str, ...]:
    return tuple(TOOLS)


def _header() -> str:
    return f"""
    <header class="public-header">
      <a class="public-brand" href="/"><img src="/favicon.png?v={escape(__version__, quote=True)}" alt="">FigureCheck</a>
      <nav class="public-actions" aria-label="Main navigation">
        <a class="button compact" href="/tutorial" data-help-chat>Help chat</a>
        <a class="button compact" href="/tools">Free tools</a>
        <a class="button compact" href="/science">Science guides</a>
        <a class="button compact" href="/tutorial">Tutorials</a>
        <a class="button primary compact" href="/app" data-analytics-event="open_app">Open app</a>
      </nav>
    </header>"""


def _footer() -> str:
    return f'<footer class="public-footer">FigureCheck Web {escape(build_label())} &middot; Free scientific plotting tools</footer>'


def _schema(slug: str, title: str, description: str) -> dict[str, object]:
    url = f"https://figurecheck.app/tools/{slug}"
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "name": title,
                "url": url,
                "description": description,
                "applicationCategory": "EducationalApplication",
                "browserRequirements": "Requires JavaScript",
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "FigureCheck", "item": "https://figurecheck.app/"},
                    {"@type": "ListItem", "position": 2, "name": "Free tools", "item": "https://figurecheck.app/tools"},
                    {"@type": "ListItem", "position": 3, "name": title, "item": url},
                ],
            },
        ],
    }


def render_tools_index() -> bytes:
    cards = "".join(
        f'<article class="tool-card"><span class="eyebrow">Free online tool</span><h2>{escape(title)}</h2>'
        f'<p>{escape(description)}</p><a class="button" href="/tools/{escape(slug, quote=True)}">Use this tool</a></article>'
        for slug, (title, description) in TOOLS.items()
    )
    body = f"""
    <main class="public-shell">{_header()}
      <section class="public-hero"><span class="eyebrow">No account required</span>
        <h1>Free scientific graphing and analysis tools</h1>
        <p>Start with one focused task, then continue in FigureCheck with the same practical plotting, fitting, uncertainty, and export workflow.</p>
      </section>
      <section class="tool-grid">{cards}</section>{_footer()}
    </main>"""
    return page(
        "Free Scientific Graphing Tools | FigureCheck",
        body,
        description="Free online scientific graph maker, curve fitting tool, and uncertainty calculator for students and researchers.",
        canonical_path="/tools",
        image_path="/static/examples/scientific-scatter-plot-with-error-bars.png",
        og_type="website",
        structured_data={"@context": "https://schema.org", "@type": "CollectionPage", "name": "FigureCheck free scientific tools", "url": "https://figurecheck.app/tools"},
        lightweight=True,
    ).encode("utf-8")


def _graph_maker() -> str:
    return """
      <div class="public-grid">
        <section class="public-card"><h2>Start a graph</h2><p>Create an editable spreadsheet first, or open a data file in the full FigureCheck workspace.</p>
          <form method="post" action="/new"><input type="hidden" name="workspace_mode" value="Simple"><button class="button primary" type="submit" data-analytics-event="tool_start_blank" data-analytics-label="scientific_graph_maker">Start with a blank table</button></form>
          <p class="note">CSV, TSV, and XLSX files can be opened from the app screen.</p>
        </section>
        <aside class="public-card"><h2>What you can make</h2><ul><li>Scatter and line graphs</li><li>Error bars and uncertainty</li><li>Multiple data series</li><li>High-resolution PNG, JPEG, SVG, PDF, and Python exports</li></ul></aside>
      </div>"""


def _curve_fitting() -> str:
    return """
      <div class="public-grid">
        <section class="public-card"><h2>Try curve fitting with example data</h2><p>Open a guided dataset, compare models, inspect residuals, and copy the fitted equation.</p>
          <form method="post" action="/tutorial/start"><input type="hidden" name="slug" value="choosing-a-curve-fit"><button class="button primary" type="submit" data-analytics-event="tool_try_example" data-analytics-label="curve_fitting">Open curve fitting example</button></form>
        </section>
        <aside class="public-card"><h2>Choose a model honestly</h2><p>A high R-squared value alone does not prove that a model is appropriate. Compare residual patterns, validation behavior, model complexity, and the scientific meaning of the equation.</p><a href="/tutorial/choosing-a-curve-fit">Read the model selection guide</a></aside>
      </div>"""


def _uncertainty_calculator() -> str:
    return """
      <div class="public-grid">
        <section class="public-card"><h2>Percentage uncertainty</h2>
          <label class="field">Measured value<input id="unc-value" type="number" step="any" inputmode="decimal"></label>
          <label class="field">Absolute uncertainty<input id="unc-absolute" type="number" step="any" min="0" inputmode="decimal"></label>
          <button class="button primary" id="unc-calculate" type="button" data-analytics-event="calculator_use" data-analytics-label="percentage_uncertainty">Calculate</button>
          <p class="result" id="unc-result" aria-live="polite">Enter a measured value and its absolute uncertainty.</p>
        </section>
        <section class="public-card"><h2>Max-min gradient uncertainty</h2>
          <label class="field">Maximum gradient<input id="gradient-max" type="number" step="any" inputmode="decimal"></label>
          <label class="field">Minimum gradient<input id="gradient-min" type="number" step="any" inputmode="decimal"></label>
          <button class="button primary" id="gradient-calculate" type="button" data-analytics-event="calculator_use" data-analytics-label="gradient_uncertainty">Calculate</button>
          <p class="result" id="gradient-result" aria-live="polite">Gradient uncertainty is half the difference between the maximum and minimum acceptable gradients.</p>
        </section>
      </div>
      <section class="tutorial-cta"><div><strong>Plot uncertainty in FigureCheck</strong><p class="note">Use a guided dataset to add uncertainty columns and error bars.</p></div><form method="post" action="/tutorial/start"><input type="hidden" name="slug" value="uncertainty-calculations"><button class="button" type="submit" data-analytics-event="tool_try_example" data-analytics-label="uncertainty">Try the example</button></form></section>
      <script>
      (function(){
        function number(id){return Number(document.getElementById(id).value)}
        document.getElementById('unc-calculate').addEventListener('click',function(){var value=number('unc-value'),unc=Math.abs(number('unc-absolute')),out=document.getElementById('unc-result');out.textContent=!Number.isFinite(value)||!Number.isFinite(unc)?'Enter two valid numbers.':value===0?'Percentage uncertainty is undefined when the measured value is zero.':'Percentage uncertainty: '+(100*unc/Math.abs(value)).toPrecision(4)+'%';});
        document.getElementById('gradient-calculate').addEventListener('click',function(){var high=number('gradient-max'),low=number('gradient-min'),out=document.getElementById('gradient-result');if(!Number.isFinite(high)||!Number.isFinite(low)){out.textContent='Enter two valid gradients.';return}var best=(high+low)/2,unc=Math.abs(high-low)/2;out.textContent='Best gradient: '+best.toPrecision(6)+'; uncertainty: +/- '+unc.toPrecision(6)+(best===0?'.':' ('+(100*unc/Math.abs(best)).toPrecision(4)+'%).');});
      })();
      </script>"""


def render_tool_page(slug: str) -> bytes | None:
    item = TOOLS.get(slug)
    if item is None:
        return None
    title, description = item
    content = {"scientific-graph-maker": _graph_maker, "curve-fitting": _curve_fitting, "uncertainty-calculator": _uncertainty_calculator}[slug]()
    body = f"""
    <main class="public-shell">{_header()}<div class="breadcrumbs"><a href="/tools">Free tools</a> / {escape(title)}</div>
      <section class="public-hero"><span class="eyebrow">Free online scientific tool</span><h1>{escape(title)}</h1><p>{escape(description)}</p></section>
      {content}{_footer()}
    </main>"""
    return page(
        f"{title} Online | FigureCheck",
        body,
        description=description,
        canonical_path=f"/tools/{slug}",
        image_path="/static/examples/scientific-scatter-plot-with-error-bars.png",
        structured_data=_schema(slug, title, description),
        lightweight=True,
    ).encode("utf-8")
