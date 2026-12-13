"""Small, server-rendered views of the calculation engine. No duplicate statistics in JS."""
from html import escape

from figurecheck.core.models import RegressionReport
from figurecheck.core.comparison import COLORS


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
              <option value="Orthogonal"{' selected' if spec.regression_method == 'Orthogonal' else ''}>Orthogonal (linear, X + Y)</option>
            </select></div>
            <p class="note" data-weight-note{' hidden' if spec.regression_method != 'Weighted' else ''}>Uses the Y error column as absolute 1σ in plotted units. Weight = 1/σ².</p>
            <p class="note" data-ortho-note hidden>Linear only. Uses independent symmetric 1σ errors on both axes. Residuals on the plot are vertical.</p>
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
    method = "local linear approximation" if fit.model == "Custom regression" or r.method == "Orthogonal distance" else "linear model"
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


def toggle(name, label, checked, value="1"):
    return (f'<label class="check-row"><input type="checkbox" name="{name}" value="{value}"'
            f'{" checked" if checked else ""}><span>{label}</span></label>')


def model_tools(spec, table):
    from figurecheck.core.comparison import CANDIDATES
    choices = "".join(toggle("comparison_models", label, label in spec.comparison_models, label) for label in CANDIDATES)
    return f"""<div class="model-tools">
      <details data-band-options{' open' if spec.confidence_band or spec.prediction_band else ''}>
        <summary>Interval bands</summary>
        {toggle("confidence_band", "95% confidence band for the mean", spec.confidence_band)}
        {toggle("prediction_band", "95% prediction band for an observation", spec.prediction_band)}
        <p class="note">Pointwise intervals for linear, polynomial and custom fits. Prediction requires constant unknown noise. <a href="/science/confidence-vs-prediction" target="_blank" rel="noopener">Which band?</a></p>
      </details>
      <details class="pro-only" data-compare-panel{' open' if spec.comparison_models else ''}>
        <summary>Compare models</summary>
        <p class="note"><a href="/science/validation-rmse" target="_blank" rel="noopener">How to compare fits</a> · Five folds, grouped by X. Compares unconstrained, unweighted models on the selected series and range, without changing your fitted line.</p>
        <div class="candidate-grid">{choices}</div>
        {toggle("compare_show_lines", "Overlay candidate curves", spec.compare_show_lines)}
        {toggle("compare_show_residuals", "Compare residuals below the plot", spec.compare_show_residuals)}
        <div data-part="model-table">{table}</div>
        <button type="button" data-open-workspace="results" class="button">Open results</button>
      </details></div>"""


def model_table(rows, spec):
    if not rows:
        return '<p class="note">Select the models to test.</p>'
    data, notes = "", []
    good = [r for r in rows if "error" not in r]
    for i, row in enumerate(rows):
        label = escape(row["label"])
        if "error" in row:
            notes.append(f"{label}: {escape(row['error'])}")
            continue
        cells = "".join(f"<td>{number(row[key], 5)}</td>" for key in ("rmse", "train", "r2", "aicc", "bic"))
        data += f'<tr><th style="border-left:3px solid {COLORS[i]}">{label}</th>{cells}</tr>'
    if spec.facet_by_group:
        notes.append("Overlays are available on a single panel. The table uses the selected group.")
    if any(row["label"] == "Log-log" for row in rows):
        notes.append("Log-log fits optimize log Y. Information criteria on that scale are not compared here.")
    summary = ""
    if good:
        best = min(good, key=lambda r: r["rmse"])
        n = len(best["residual"])
        summary = f"<p>{n} points · Lowest validation RMSE: <strong>{escape(best['label'])}</strong></p>" if len(good)>1 else f"<p>{n} points</p>"
        summary += f"""<div class="table-window" tabindex="0"><table aria-label="Model comparison"><thead>
        <tr><th>Model</th><th>Validation RMSE</th><th>Train RMSE</th><th>R²</th><th>AICc</th><th>BIC</th></tr>
        </thead><tbody>{data}</tbody></table></div>
        <p class="note">Errors are in plotted Y units. Folds cycle through sorted X values, not future dates. Validation used for selection is not an independent final test.</p>"""
    return summary + "".join(f'<p class="note">{note}</p>' for note in notes)


def simulation_table(simulation):
    if simulation is None:
        return ""
    if isinstance(simulation, str):
        return f'<p class="warning">{escape(simulation)}</p>'
    data = "".join(f"<tr><th>{term}</th><td>{sd:.5g}</td><td>{median:.5g}</td><td>{lo:.5g} to {hi:.5g}</td></tr>"
                   for term, sd, lo, median, hi in simulation)
    return f"""<div class="table-window" tabindex="0"><table aria-label="Monte Carlo results"><thead>
        <tr><th>Term</th><th>SD</th><th>Median</th><th>Central 95%</th></tr></thead><tbody>{data}</tbody></table></div>
        <p class="note">1,000 simulated measurements · seed 1741. Independent Gaussian draws use the lower or upper 1σ magnitude according to sign. These percentiles reflect measurement noise, not model error or systematic bias.</p>"""


def influence_table(fit, clean):
    if not fit or not fit.report or not fit.report.cooks:
        return ""
    values = sorted(((d, i) for i, d in enumerate(fit.report.cooks) if d is not None), reverse=True)
    if not values:
        return ""
    from figurecheck.core.data import COMBINED_Y_COL
    rows = "".join(f"<tr><td>{fit.x_sorted[i]:.6g}</td><td>{clean[COMBINED_Y_COL].iloc[i]:.6g}</td><td>{d:.5g}</td></tr>"
                   for d, i in values[:5])
    return f"""<details class="influence"><summary>Influential points · Cook’s distance</summary>
        <p class="note">Largest changes in the fitted model when omitting one observation. Examine leverage and context before considering exclusion.</p>
        <div class="table-window"><table><thead><tr><th>X</th><th>Y</th><th>Cook’s D</th></tr></thead><tbody>{rows}</tbody></table></div></details>"""


def write_study(writer, rows, simulation):
    if rows:
        writer.writerow([])
        writer.writerow(["Ordinary unconstrained comparison", "Five folds grouped by distinct X"])
        writer.writerow(["Model", "Training RMSE", "Validation RMSE", "R2", "AICc", "BIC", "Notes"])
        for row in rows:
            writer.writerow([row.get(field) for field in ("label", "train", "rmse", "r2", "aicc", "bic", "error")])
    if simulation is not None:
        writer.writerow([])
        writer.writerow(["Monte Carlo OLS", "1000 draws", "Seed", 1741])
        if isinstance(simulation, str):
            writer.writerow([simulation])
        else:
            writer.writerow(["Parameter", "SD", "2.5%", "50%", "97.5%"])
            writer.writerows(simulation)
