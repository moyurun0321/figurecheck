# Architecture

FigureCheck is split into GUI code and core logic so the product can grow without becoming a single messy file.

## Package layout

```text
src/figurecheck/
  core/
    data.py       CSV loading, numeric-column detection, label helpers
    fitting.py    Linear, polynomial, exponential, and sine fits
    plotting.py   Matplotlib figure creation
    reviewer.py   Rule-based graph-quality checks
    codegen.py    Reproducible Python script generation
    models.py     Dataclasses shared across modules
  desktop/
    app.py        PySide6 desktop GUI
```

## Design principle

The GUI should stay dumb. It should collect user choices and pass a `FigureSpec` into the core modules.

The important object is:

```python
FigureSpec(
    x_col="time_days",
    y_col="magnitude",
    yerr_col="mag_uncertainty",
    graph_type="Error bar",
    fit_model="Sine",
    show_residuals=True,
)
```

That makes the app easier to test because the reviewer, fitting, plotting, and code export can be tested without opening a GUI window.

## Future AI layer

The AI layer should not replace the reviewer at first. It should explain reviewer findings.

Recommended pipeline:

1. Rule-based reviewer detects specific issues.
2. Optional AI explanation layer rewrites findings in a clearer way.
3. Later, a computer-vision figure checker can inspect exported images directly.

This is better than starting with ML because formatting checks need precision and predictability.
