# FigureCheck Roadmap

The [public changelog](https://figurecheck.app/changelog) and
[release checks](https://figurecheck.app/validation) track the current workspace.

- v1.16: first plot, interactive science labs, contextual tools and validation.
- v1.17: custom nonlinear regression and coefficient uncertainty.
- v1.18: compare models, measurement errors on both axes and interval bands.
- v1.19: linked calculations, history and reviewed AI proposals.
- v2.0: named figures, individual fits, portable files and offline Windows.

Release checks include synthetic desktop and phone workflows, exact project
round trips, generated Python and numerical comparisons. Remaining distribution
work: sign and publicly host a tested offline archive. Any future horizontal
scaling must be preceded by moving sessions and usage limits to shared storage.

## Historical roadmap

## v0.1: Starter MVP

Status: included in this repo.

- CSV upload
- No-code column selection
- Scatter, line, and error-bar plots
- Linear, polynomial, exponential, and sine fits
- Residual panel
- Rule-based graph reviewer
- Figure export
- Python code export
- Windows build script

## v0.2: Make it usable for real coursework

- Add a data preview table
- Add axis-limit controls
- Add marker size and line width controls
- Add unit fields separate from labels
- Add caption generator
- Add IB IA / poster / journal style presets
- Add better error messages for failed fits
- Save and load project files as `.figcheck.json`

## v0.3: Strong scientific plotting

- Weighted fitting using y-error columns
- Residual statistics
- Confidence bands
- Reduced chi-square
- Outlier flagging
- Transform tools: normalize, phase-fold, binning
- Multi-series plotting
- Batch export

## v0.4: Astronomy mode

- Light-curve phase folding
- Period input and period search hooks
- Fourier series fitting
- Magnitude-axis defaults
- HADS template workflow
- Export table of amplitude, phase, and residual metrics

## v0.5: AI/ML graph reviewer

Start with LLM explanation, not ML image recognition.

- Convert reviewer findings into natural explanations
- Explain why a graph may be misleading
- Suggest one-click fixes
- Add rubric modes: IB IA, poster, paper, presentation
- Later: inspect exported figure image for visual problems

## Long-term moat

The app should become the thing students use when they can make a graph but cannot tell whether it is scientifically acceptable. The core value is not no-code plotting alone. The core value is no-code plotting plus scientific graph judgment.
