# FigureCheck architecture

The web workspace is the main client. Windows Offline serves it locally.
The original PySide6 desktop app is a separate client of the same scientific core.

## Follow a measurement

1. [Data import](../src/figurecheck/core/data.py) reads the table.
   [Spreadsheet formulas](../src/figurecheck/core/formulas.py) and
   [processing](../src/figurecheck/core/processing.py) derive values from it.
2. [FigureSpec](../src/figurecheck/core/models.py) describes what to plot.
   [Series fits](../src/figurecheck/core/series_fits.py) keep fit choices separate
   for different columns and groups.
3. [Fitting](../src/figurecheck/core/fitting.py) computes the model.
   [Plotting](../src/figurecheck/core/plotting.py) renders the figure with Matplotlib.
   [Code generation](../src/figurecheck/core/codegen.py) writes the Python export.
4. [Validation](../src/figurecheck/core/validation.py) checks numerical results,
   including fits against [reference data](../src/figurecheck/core/references.py).
   Run `python -m figurecheck.core.validation` after installing the project.

## Where changes belong

| Area | Entry point |
| --- | --- |
| Browser controls and interactions | [Frontend source](../frontend/src/) and [build instructions](../frontend/README.md) |
| Server-rendered workspace | [web/ui.py](../src/figurecheck/web/ui.py) |
| HTTP requests and responses | [web/wsgi.py](../src/figurecheck/web/wsgi.py), used by both local preview and Gunicorn |
| Windows Offline | [web/offline.py](../src/figurecheck/web/offline.py) and [packaging notes](OFFLINE.md) |
| Legacy Qt interface | [desktop/app.py](../src/figurecheck/desktop/app.py) |
| Rule-based figure feedback | [core/reviewer.py](../src/figurecheck/core/reviewer.py) |
| Optional AI assistance | [web/help_chat.py](../src/figurecheck/web/help_chat.py) and [web/agent.py](../src/figurecheck/web/agent.py) |

Edit browser source under `frontend/src`, not the generated bundles in
`src/figurecheck/web/static/glass`. The Docker build copies the prebuilt assets.

## State and privacy

[Temporary workspaces](../src/figurecheck/web/private_workspaces.py) are browser-bound
and held in one server process. They are not a backup. [Project files](../src/figurecheck/web/projects.py),
browser saves and [optional cloud saves](CLOUD_SAVES.md) let users reopen work.
See [data safety](DATA_SAFETY.md) before changing saved formats.

Plotting and numerical checks do not require an AI account. For online assistance,
[access checks](../src/figurecheck/web/ai_access.py) and
[usage limits](../src/figurecheck/web/ai_limits.py) run on the server.
See [deployment](WEB_DEPLOYMENT.md) for configuration.
