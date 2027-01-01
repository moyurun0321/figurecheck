from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Literal, get_args

GraphType = Literal[
    "Scatter", "Line", "Error bar", "Area", "Step",
    "Column", "Bar", "Stacked column", "Stacked bar",
    "Histogram", "Box plot", "Violin plot",
]
GRAPH_TYPES = get_args(GraphType)
STACKED_CHARTS = ("Stacked column", "Stacked bar")
HORIZONTAL_BARS = ("Bar", "Stacked bar")
BAR_CHARTS = ("Column", "Bar", *STACKED_CHARTS)
DISTRIBUTIONS = ("Histogram", "Box plot", "Violin plot")
SUMMARY_CHARTS = BAR_CHARTS + DISTRIBUTIONS
OutlierMethod = Literal[
    "Residual 1.5 IQR",
    "Residual 3 z-score",
    "Mahalanobis 97.5%",
    "Cook's distance",
]
FitModel = Literal[
    "None",
    "Linear",
    "Polynomial",
    "Exponential",
    "Logarithmic",
    "Log-log linear",
    "Power",
    "Gaussian",
    "Sine",
    "Fourier",
    "Cubic spline",
    "Manual function",
    "Custom regression",
]
FIT_MODELS = get_args(FitModel)
Severity = Literal["error", "warning", "info"]
AxisOperation = Literal["None", "+", "-", "*", "/"]
AxisTransform = Literal["None", "sin(x)", "cos(x)", "tan(x)", "ln(x)", "log10(x)", "e^x", "sqrt(x)", "x^2", "1/x", "abs(x)"]
OutlierBaseline = Literal["Linear trend", "Selected fit model"]
LegendLocation = Literal[
    "best",
    "upper right",
    "upper left",
    "lower left",
    "lower right",
    "center right",
    "center left",
    "upper center",
    "lower center",
]


@dataclass(frozen=True)
class SeriesFit:
    column: str
    group: str | None
    split_by: str | None
    settings: tuple[tuple[str, object], ...]

    @property
    def key(self):
        return self.column, self.group, self.split_by


@dataclass(frozen=True)
class FigureSpec:
    x_col: str
    y_col: str
    x_cols: tuple[str, ...] = ()
    y_cols: tuple[str, ...] = ()
    analysis_y_col: str | None = None
    analysis_group: str | None = None
    group_col: str | None = None
    group_values: tuple[str, ...] = ()
    group_label: str = ""
    group_merge_rules: tuple[tuple[str, tuple[str, ...]], ...] = ()
    facet_by_group: bool = False
    x_calc_op: AxisOperation = "None"
    x_calc_col: str | None = None
    y_calc_op: AxisOperation = "None"
    y_calc_col: str | None = None
    x_transform: AxisTransform = "None"
    y_transform: AxisTransform = "None"
    yerr_col: str | None = None
    graph_type: GraphType = "Scatter"
    fit_model: FitModel = "None"
    polynomial_degree: int = 2
    spline_boundaries: str = ""
    manual_function: str = ""
    force_fit_point: bool = False
    fit_point_x: float = 0.0
    fit_point_y: float = 0.0
    force_fit_slope: bool = False
    fit_slope: float = 0.0
    show_fit_point: bool = True
    fit_label: str = ""
    data_label: str = "Data"
    show_data_legend: bool = True
    show_line_markers: bool = True
    show_legend: bool = True
    show_residuals: bool = False
    title: str = ""
    x_label: str = ""
    y_label: str = ""
    dpi: int = 100
    scale: float = 1.0
    font_size: int = 16
    width_px: int = 1600
    height_px: int = 1000
    log_x: bool = False
    log_y: bool = False
    invert_y_axis: bool = False
    x_range_min: float | None = None
    x_range_max: float | None = None
    y_range_min: float | None = None
    y_range_max: float | None = None
    legend_location: LegendLocation = "best"
    show_standard_deviation_band: bool = False
    show_standard_error_band: bool = False
    show_gradient_bounds: bool = False
    gradient_mode: Literal["Automatic", "Manual"] = "Automatic"
    gradient_min_slope: float | None = None
    gradient_min_intercept: float | None = None
    gradient_max_slope: float | None = None
    gradient_max_intercept: float | None = None
    highlight_outliers: bool = False
    outlier_method: OutlierMethod = "Residual 1.5 IQR"
    outlier_baseline: OutlierBaseline = "Selected fit model"
    outlier_iqr_multiplier: float = 1.5
    selected_outlier_rows: tuple[str, ...] = ()
    excluded_fit_rows: tuple[str, ...] = ()
    excluded_fit_color: str = "#d62728"
    table_highlight_rows: tuple[str, ...] = ()
    table_highlight_label: str = "Table selection"
    table_highlight_color: str = "#7c3aed"
    data_color: str = "#1f77b4"
    fit_color: str = ""
    series_colors: tuple[tuple[str, str], ...] = ()
    # Stable overrides survive renaming the legend, toggling visibility and adding/removing other series.
    data_colors: tuple[tuple[str, str | None, str | None, str], ...] = ()
    hidden_series: tuple[str, ...] = ()
    outlier_color: str = "#d62728"
    selected_outlier_color: str = "#ff9f1c"
    # (kind, expression or lower bound, upper bound, label, color)
    guides: tuple[tuple[str, str, str, str, str], ...] = ()
    plot_code: str = ""
    series_errors: tuple[tuple[str, str], ...] = ()
    custom_regression: str = ""
    regression_method: str = "Ordinary"
    xerr_col: str | None = None
    xerr_upper: str | None = None
    yerr_upper: str | None = None
    series_upper_errors: tuple[tuple[str, str], ...] = ()
    confidence_band: bool = False
    prediction_band: bool = False
    comparison_models: tuple[str, ...] = ()
    compare_show_lines: bool = False
    compare_show_residuals: bool = False
    simulate_measurements: bool = False
    # None preserves the shared-model semantics of legacy figures. An empty tuple
    # means the selected series is the only one with an editable fit.
    other_fits: tuple[SeriesFit, ...] | None = None
    histogram_bins: int = 0  # 0 selects the count from the data.
    histogram_percent: bool = False
    # Display names never change the keys used for fits, colors, or visibility.
    group_names: tuple[tuple[str, str], ...] = ()

    def display_series(self, column, group, fallback):
        name = dict(self.group_names).get(group)
        if not name:
            return fallback
        return f"{column}: {name}" if self.y_cols else name

    def for_series(self, column: str, group: str | None) -> FigureSpec:
        if self.other_fits is None or (
            column == (self.analysis_y_col or self.y_col) and group == self.analysis_group
        ):
            return self
        config = next((item for item in self.other_fits
                       if item.key == (column, group, self.group_col)), None)
        options = dict(config.settings) if config else {
            "fit_model": "None", "excluded_fit_rows": (), "fit_color": "", "fit_label": "",
            "force_fit_point": False, "regression_method": "Ordinary", "custom_regression": "",
            "confidence_band": False, "prediction_band": False,
        }
        return replace(self, analysis_y_col=column, analysis_group=group, **options)

    def error_columns(self, y_col):
        upper = self.yerr_upper if y_col == self.y_col else dict(self.series_upper_errors).get(y_col)
        return self.xerr_col, self.xerr_upper if self.xerr_col else None, upper if self.error_for(y_col) else None

    def error_for(self, y_col: str) -> str | None:
        return self.yerr_col if y_col == self.y_col else dict(self.series_errors).get(y_col)

    def gradient_options(self) -> dict:
        return {
            "manual": self.gradient_mode == "Manual",
            "minimum_slope": self.gradient_min_slope,
            "minimum_intercept": self.gradient_min_intercept,
            "maximum_slope": self.gradient_max_slope,
            "maximum_intercept": self.gradient_max_intercept,
        }


@dataclass(frozen=True)
class RegressionReport:
    method: str
    names: tuple[str, ...]
    free: tuple[int, ...]
    estimates: tuple[float, ...]
    stderr: tuple[float, ...]
    intervals: tuple[tuple[float, float], ...]
    covariance: tuple[tuple[float, ...], ...]
    dof: int
    rmse: float
    residual_sd: float | None
    reduced_chi2: float | None
    aicc: float | None
    bic: float | None
    rank: int
    condition: float | None
    evaluations: int
    stop: str
    warning: str
    mean_band: tuple[float, ...]
    prediction_band: tuple[float, ...]
    cooks: tuple[float | None, ...]


@dataclass(frozen=True)
class FitResult:
    model: FitModel
    params: tuple[float, ...]
    x_sorted: list[float]
    y_fit: list[float]
    residuals: list[float]
    r_squared: float | None
    pearson_r: float | None
    equation: str
    curve_x: list[float]
    curve_y: list[float]
    copy_text: str = ""
    report: RegressionReport | None = None


@dataclass(frozen=True)
class ReviewFinding:
    severity: Severity
    title: str
    detail: str
    suggested_fix: str | None = None
