# FigureCheck v0.15.6 Release Notes

Build timestamp: `20260803-223710`

FigureCheck v0.15.6 brings the local web companion onto the same release metadata,
workspace structure, and design language as the desktop application.

The same v0.15.6 build now also includes production web deployment files for
`figurecheck.app`; this deployment-only work does not change the release version or build stamp.

## Release highlights

- Matching FigureCheck branding, left-side control tabs, right-side workspace, and settings gear.
- Simple and Pro workspace selection with switching from Settings.
- System, light, and dark themes plus adjustable interface size.
- Automatic, debounced figure updates with a visible working state.
- Desktop-style X, Y, Series, Graph, Fit, Stats, Review, Export, and Settings sections.
- Split graph groups remain distinct in Fit and Stats; hidden series are excluded from analysis.
- Separate fitted lines for each visible plotted series.
- Fit quality, ML-assisted polynomial/Fourier checks, bivariate summaries, outlier suggestions,
  and two-visible-series comparisons.
- Data-table row highlighting, removable suggested outliers, and reference PNG viewing.
- PNG, JPEG, SVG, PDF, Python-code, and provenance-bearing statistical CSV exports.
- Responsive desktop and narrow-screen layouts with content-aware scrolling.
- Production WSGI entry point, container health check, upload limit, security headers,
  Render Blueprint, and configurable Windows download action on the startup screen.

## Scientific scope

FigureCheck is an analysis aid, not an automated scientific authority. Fit checks,
outlier suggestions, and statistical tests must be interpreted with the data-collection
method and relevant domain knowledge. The visual 95% residual band is descriptive,
not a formal confidence or prediction interval.

## Distribution note

The generated Windows v0.15.5 release candidate remains the most recent packaged
desktop artifact until v0.15.6 is rebuilt and signed. The web application runs locally
with `python -m figurecheck.web.app` and does not require a separate executable.
