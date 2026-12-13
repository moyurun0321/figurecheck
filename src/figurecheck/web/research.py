"""Small, server-rendered views of the calculation engine. No duplicate statistics in JS."""
from html import escape

from figurecheck.core.models import RegressionReport


def number(value, digits=6):
    return "n/a" if value is None else f"{value:.{digits}g}"


def controls(spec):
    custom = spec.fit_model == "Custom regression"
    weightable = spec.fit_model in {"Custom regression", "Linear", "Polynomial"}
    return f"""
        <section class="regression-controls" data-regression>
          <input name="custom_regression" type="hidden" value="{escape(spec.custom_regression, quote=True)}">
          <div data-equation-fields{'' if custom else ' hidden'}>
            <label for="regression-expression">Model &nbsp; y =</label>
            <input id="regression-expression" type="text" spellcheck="false" maxlength="350" autocomplete="off">
            <div class="reg-actions">
              <button type="button" data-reg-preset="saturation">Saturation</button>
              <button type="button" data-reg-preset="decay">Decay</button>
              <button type="button" data-reg-preset="logistic">Logistic</button>
            </div>
            <div data-parameters></div>
            <p class="note" data-reg-note>Use * to multiply. Blank bounds are unlimited. Fix holds a coefficient at its starting value.</p>
          </div>
          <div data-weights{'' if weightable else ' hidden'}>
            <div class="field-row"><label for="reg-method">Estimation</label>
            <select id="reg-method" name="regression_method">
              <option value="Ordinary">Ordinary least squares</option>
              <option value="Weighted"{' selected' if spec.regression_method == 'Weighted' else ''}>Weighted by Y uncertainty</option>
            </select></div>
            <p class="note" data-weight-note{' hidden' if spec.regression_method != 'Weighted' else ''}>Uses the Y error column as absolute 1σ in plotted units. Weight = 1/σ².</p>
          </div>
        </section>"""


def coefficient_rows(report: RegressionReport):
    for i, (name, value) in enumerate(zip(report.names, report.estimates)):
        if i not in report.free:
            yield name, value, None, None, None, "Fixed"
        elif report.stderr:
            j = report.free.index(i)
            yield name, value, report.stderr[j], *report.intervals[j], "Estimated"
        else:
            yield name, value, None, None, None, "Estimated"


def metrics(report):
    return [("Residual df", report.dof), ("Training RMSE", report.rmse), ("Residual SD", report.residual_sd),
            ("Reduced χ²", report.reduced_chi2), ("AICc", report.aicc), ("BIC", report.bic)]


def results(fit):
    r = fit.report if fit else None
    if not r:
        return ""
    rows = ""
    for name, value, se, lo, hi, state in coefficient_rows(r):
        interval = "Fixed" if state == "Fixed" else "n/a" if lo is None else f"{lo:.5g} to {hi:.5g}"
        rows += (f"<tr><th>{escape(name)}</th><td>{value:.7g}</td>"
                 f"<td>{number(se, 4)}</td><td>{interval}</td></tr>")
    summary = "".join(f"<dt>{key}</dt><dd>{number(value)}</dd>" for key, value in metrics(r) if value is not None)
    covariance = ""
    if r.covariance:
        names = [escape(r.names[i]) for i in r.free]
        headings = "".join(f"<th>{k}</th>" for k in names)
        content = "".join(f"<tr><th>{name}</th>" + "".join(f"<td>{v:.5g}</td>" for v in row) + "</tr>"
                          for name, row in zip(names, r.covariance))
        covariance = f"""<details><summary>Parameter covariance</summary><div class="table-window" tabindex="0">
          <table><thead><tr><th></th>{headings}</tr></thead><tbody>{content}</tbody></table></div></details>"""
    warning = f'<p class="warning">{escape(r.warning)}</p>' if r.warning else ""
    method = "local linear approximation" if fit.model == "Custom regression" else "linear model"
    error = "known independent Gaussian errors" if r.reduced_chi2 is not None else "independent Gaussian errors with constant variance"
    iterations = f" · {r.evaluations} function evaluations" if r.evaluations else ""
    return f"""<section class="regression-results">
        <h3>Regression results</h3><p class="note">{escape(r.method)} · {escape(r.stop)}{iterations}</p>
        {warning}<div class="table-window" tabindex="0">
        <table aria-label="Parameter estimates"><thead><tr><th>Term</th><th>Estimate</th><th>SE</th><th>95% CI</th></tr></thead>
        <tbody>{rows}</tbody></table></div>
        <dl>{summary}</dl>{covariance}
        <details><summary>How to interpret these values</summary>
        <p>SE is the standard error of a coefficient. Confidence intervals (CI) use a {method} and assume {error}.</p>
        <p>Residual df is the number of observations minus the free coefficients.
        Compare AICc and BIC only for fits to the same response, rows and error model. Lower values indicate a better trade-off between fit and complexity.</p>
        <p>Design rank {r.rank} of {len(r.free)} · Scaled condition number {number(r.condition, 4)}.
        A large value can indicate nearly redundant coefficients. Convergence does not prove that this is the best solution.</p>
        </details></section>"""


def write_regression(writer, fit):
    if not fit or not fit.report:
        return
    r = fit.report
    writer.writerow([])
    writer.writerow(["Model", fit.model])
    writer.writerow(["Estimation", r.method])
    writer.writerow(["Stopping condition", r.stop])
    writer.writerow(["Function evaluations", r.evaluations])
    writer.writerow(["Warning", r.warning])
    writer.writerows(metrics(r))
    writer.writerow(["Term", "Estimate", "SE", "Lower 95%", "Upper 95%", "State"])
    writer.writerows(coefficient_rows(r))
    if r.covariance:
        names = [r.names[i] for i in r.free]
        writer.writerow(["Covariance", *names])
        for name, row in zip(names, r.covariance):
            writer.writerow([name, *row])
