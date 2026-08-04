# FigureCheck v0.16.2 Release Notes

Build timestamp: `20260804-095728`

FigureCheck v0.16.2 adds privacy-conscious Google Analytics integration and a structured,
beginner-friendly web tutorial area.

## Release highlights

- The Google tag `G-G0658477EP` is inserted exactly once by the shared HTML page renderer, so
  it is present on the startup screen, working app, friendly error pages, and tutorials without
  duplicate tags.
- Production and local-web Content Security Policy headers permit only the Google Tag Manager
  script and the Google Analytics collection endpoints required by the supplied tag.
- The startup screen now offers a visible **View tutorial** action before users import data.
- A compact tutorial button remains available in the working app header.

## Tutorial routes

- `/tutorial/getting-started` explains the complete FigureCheck workflow and Simple versus Pro mode.
- `/tutorial/data-and-series` covers supported files, the spreadsheet, axes, groups, highlights,
  and scientifically cautious outlier removal.
- `/tutorial/fits-and-statistics` explains per-series fits, residuals, R², Pearson correlation,
  ML fit signals, and two-series comparisons.
- `/tutorial/exporting` explains output formats, preview versus final size, Python-code export,
  and statistical provenance.

## Scientific scope

The tutorials explicitly distinguish statistical and machine-learning evidence from scientific
conclusions. They remind users that outliers are model-relative and that exclusions should be
documented while preserving the original data.

## Distribution note

The public web application and local source use v0.16.2. The Windows package remains the most
recent separately built desktop artifact until v0.16.2 is rebuilt and signed.
