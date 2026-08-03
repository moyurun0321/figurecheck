from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class DistributionDiagnostic:
    diagnostic: str
    count_a: int
    count_b: int
    median_a: float | None
    median_b: float | None
    rank_biserial: float | None
    mann_whitney_p: float | None
    mann_whitney_q: float | None
    ks_statistic: float | None
    ks_p: float | None
    ks_q: float | None


@dataclass(frozen=True)
class AdjustedDiagnostic:
    diagnostic: str
    count: int
    standardized_group_coefficient: float | None
    standard_error: float | None
    p_value: float | None
    q_value: float | None
    adjusted_r_squared: float | None
    controls: tuple[str, ...]


@dataclass(frozen=True)
class ClassificationModelResult:
    model_name: str
    features: tuple[str, ...]
    count: int
    positive_rate: float | None
    folds: int
    log_loss: float | None
    brier_score: float | None
    pr_auc: float | None
    roc_auc: float | None
    top_coefficients: tuple[tuple[str, float], ...]


@dataclass(frozen=True)
class ClassificationStudyResult:
    classification_column: str
    group_a: str
    group_b: str
    distributions: tuple[DistributionDiagnostic, ...]
    adjusted: tuple[AdjustedDiagnostic, ...]
    models: tuple[ClassificationModelResult, ...]
    notes: tuple[str, ...]


@dataclass(frozen=True)
class SeriesDistributionResult:
    series_a: str
    series_b: str
    count_a: int
    count_b: int
    mean_a: float | None
    mean_b: float | None
    mean_difference: float | None
    mean_difference_ci_low: float | None
    mean_difference_ci_high: float | None
    hedges_g: float | None
    median_a: float | None
    median_b: float | None
    welch_t_statistic: float | None
    welch_p: float | None
    rank_biserial: float | None
    mann_whitney_u: float | None
    mann_whitney_p: float | None
    ks_statistic: float | None
    ks_p: float | None
    residual_mean_a: float | None
    residual_mean_b: float | None
    residual_mean_difference: float | None
    residual_welch_p: float | None
    residual_mann_whitney_p: float | None
    residual_baseline: str
    paired_count: int
    paired_mean_difference: float | None
    paired_t_statistic: float | None
    paired_p: float | None
    paired_sign_p: float | None
    notes: tuple[str, ...]


def benjamini_hochberg(p_values: list[float | None] | tuple[float | None, ...]) -> tuple[float | None, ...]:
    """Return false-discovery-rate adjusted p-values while preserving missing entries."""
    adjusted: list[float | None] = [None] * len(p_values)
    finite = [(index, float(value)) for index, value in enumerate(p_values) if value is not None and np.isfinite(value)]
    if not finite:
        return tuple(adjusted)

    ordered = sorted(finite, key=lambda item: item[1])
    total = len(ordered)
    running_min = 1.0
    for reverse_rank, (index, p_value) in enumerate(reversed(ordered), start=1):
        rank = total - reverse_rank + 1
        running_min = min(running_min, p_value * total / rank)
        adjusted[index] = float(min(max(running_min, 0.0), 1.0))
    return tuple(adjusted)


def compare_series_distributions(
    series_a_values: np.ndarray | list[float],
    series_b_values: np.ndarray | list[float],
    series_a: str = "Series A",
    series_b: str = "Series B",
    x_a_values: np.ndarray | list[float] | None = None,
    x_b_values: np.ndarray | list[float] | None = None,
    baseline_a_values: np.ndarray | list[float] | None = None,
    baseline_b_values: np.ndarray | list[float] | None = None,
    residual_baseline: str = "shared linear trend",
    paired_a_values: np.ndarray | list[float] | None = None,
    paired_b_values: np.ndarray | list[float] | None = None,
) -> SeriesDistributionResult:
    """Compare two explicitly selected plotted series without assuming class labels."""
    a = np.asarray(series_a_values, dtype=float)
    b = np.asarray(series_b_values, dtype=float)
    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]
    mean_a = float(np.mean(a)) if len(a) else None
    mean_b = float(np.mean(b)) if len(b) else None
    mean_difference = None if mean_a is None or mean_b is None else float(mean_a - mean_b)
    mean_difference_ci_low = None
    mean_difference_ci_high = None
    hedges_g = None
    median_a = float(np.median(a)) if len(a) else None
    median_b = float(np.median(b)) if len(b) else None
    welch_t = None
    welch_p = None
    statistic = None
    p_value = None
    effect = None
    ks_statistic = None
    ks_p = None
    residual_mean_a = None
    residual_mean_b = None
    residual_mean_difference = None
    residual_welch_p = None
    residual_mann_whitney_p = None
    paired_count = 0
    paired_mean_difference = None
    paired_t = None
    paired_p = None
    paired_sign_p = None
    if len(a) >= 2 and len(b) >= 2:
        try:
            from scipy import stats

            t_result = stats.ttest_ind(a, b, equal_var=False, nan_policy="omit")
            if np.isfinite(t_result.statistic):
                welch_t = float(t_result.statistic)
            if np.isfinite(t_result.pvalue):
                welch_p = float(t_result.pvalue)

            variance_a = float(np.var(a, ddof=1))
            variance_b = float(np.var(b, ddof=1))
            variance_term_a = variance_a / len(a)
            variance_term_b = variance_b / len(b)
            standard_error = float(np.sqrt(variance_term_a + variance_term_b))
            if standard_error > 0 and mean_difference is not None:
                denominator = (variance_term_a**2 / (len(a) - 1)) + (variance_term_b**2 / (len(b) - 1))
                if denominator > 0:
                    degrees_of_freedom = (variance_term_a + variance_term_b) ** 2 / denominator
                    critical = float(stats.t.ppf(0.975, degrees_of_freedom))
                    margin = critical * standard_error
                    mean_difference_ci_low = float(mean_difference - margin)
                    mean_difference_ci_high = float(mean_difference + margin)
            elif mean_difference is not None:
                mean_difference_ci_low = mean_difference
                mean_difference_ci_high = mean_difference

            pooled_degrees_of_freedom = len(a) + len(b) - 2
            if pooled_degrees_of_freedom > 0:
                pooled_variance = (
                    ((len(a) - 1) * variance_a) + ((len(b) - 1) * variance_b)
                ) / pooled_degrees_of_freedom
                if pooled_variance > 0 and mean_difference is not None:
                    cohen_d = mean_difference / float(np.sqrt(pooled_variance))
                    correction = 1.0 - (3.0 / (4.0 * pooled_degrees_of_freedom - 1.0))
                    hedges_g = float(cohen_d * correction)
                elif mean_difference is not None and np.isclose(mean_difference, 0.0):
                    hedges_g = 0.0
            rank_result = stats.mannwhitneyu(a, b, alternative="two-sided", method="auto")
            statistic = float(rank_result.statistic)
            p_value = float(rank_result.pvalue)
            effect = float(2.0 * statistic / (len(a) * len(b)) - 1.0)
            ks_result = stats.ks_2samp(a, b, alternative="two-sided", method="auto")
            ks_statistic = float(ks_result.statistic)
            ks_p = float(ks_result.pvalue)
        except Exception:
            pass

    if x_a_values is not None and x_b_values is not None:
        try:
            from figurecheck.core.statistics import compare_residual_shift

            residual = compare_residual_shift(
                x_a_values,
                series_a_values,
                x_b_values,
                series_b_values,
                baseline_a_values=baseline_a_values,
                baseline_b_values=baseline_b_values,
                baseline=residual_baseline,
            )
            residual_mean_a = residual.mean_residual_a
            residual_mean_b = residual.mean_residual_b
            residual_mean_difference = residual.mean_residual_difference
            residual_welch_p = residual.residual_welch_p_value
            residual_mann_whitney_p = residual.residual_mann_whitney_p_value
            residual_baseline = residual.baseline
        except Exception:
            pass

    if paired_a_values is not None and paired_b_values is not None:
        try:
            from figurecheck.core.statistics import compare_paired_t_test

            paired = compare_paired_t_test(paired_a_values, paired_b_values)
            paired_count = paired.count
            paired_mean_difference = paired.mean_difference
            paired_t = paired.t_statistic
            paired_p = paired.p_value
            paired_sign_p = paired.sign_p_value
        except Exception:
            pass

    return SeriesDistributionResult(
        series_a=series_a,
        series_b=series_b,
        count_a=int(len(a)),
        count_b=int(len(b)),
        mean_a=mean_a,
        mean_b=mean_b,
        mean_difference=mean_difference,
        mean_difference_ci_low=mean_difference_ci_low,
        mean_difference_ci_high=mean_difference_ci_high,
        hedges_g=hedges_g,
        median_a=median_a,
        median_b=median_b,
        welch_t_statistic=welch_t,
        welch_p=welch_p,
        rank_biserial=effect,
        mann_whitney_u=statistic,
        mann_whitney_p=p_value,
        ks_statistic=ks_statistic,
        ks_p=ks_p,
        residual_mean_a=residual_mean_a,
        residual_mean_b=residual_mean_b,
        residual_mean_difference=residual_mean_difference,
        residual_welch_p=residual_welch_p,
        residual_mann_whitney_p=residual_mann_whitney_p,
        residual_baseline=residual_baseline,
        paired_count=paired_count,
        paired_mean_difference=paired_mean_difference,
        paired_t_statistic=paired_t,
        paired_p=paired_p,
        paired_sign_p=paired_sign_p,
        notes=(
            "This report uses only Series A and Series B as selected by the user.",
            "Welch compares average y-values; Mann-Whitney compares rank tendency; KS compares distribution shape.",
            "The trend-adjusted test compares residuals after accounting for x, so it is better for X-Y plots than raw y-only tests.",
            "The 95% confidence interval and Hedges' g describe uncertainty and standardized effect size; practical importance still depends on the scientific context.",
            "The shared trend is estimated from the selected data and is a descriptive baseline, not a claim that the model is true.",
            "Matched-row tests are included only when matched data are enabled and the two series share row labels.",
            "These tests show statistical association in the loaded data, not a causal explanation.",
        )
        + (
            ("At least one series has fewer than 20 finite values, so uncertainty is comparatively high.",)
            if min(len(a), len(b)) < 20
            else ()
        ),
    )


def _numeric_group_values(
    df: pd.DataFrame,
    classification_col: str,
    group_a: str,
    group_b: str,
    diagnostic: str,
) -> tuple[np.ndarray, np.ndarray]:
    labels = df[classification_col].astype("string").fillna("(blank)").astype(str)
    values = pd.to_numeric(df[diagnostic], errors="coerce")
    a = values[labels == group_a].to_numpy(dtype=float)
    b = values[labels == group_b].to_numpy(dtype=float)
    return a[np.isfinite(a)], b[np.isfinite(b)]


def _distribution_diagnostic(
    df: pd.DataFrame,
    classification_col: str,
    group_a: str,
    group_b: str,
    diagnostic: str,
) -> DistributionDiagnostic:
    a, b = _numeric_group_values(df, classification_col, group_a, group_b, diagnostic)
    median_a = float(np.median(a)) if len(a) else None
    median_b = float(np.median(b)) if len(b) else None
    if len(a) < 2 or len(b) < 2:
        return DistributionDiagnostic(
            diagnostic, len(a), len(b), median_a, median_b, None, None, None, None, None, None
        )

    mann_whitney_p = None
    rank_biserial = None
    ks_statistic = None
    ks_p = None
    try:
        from scipy import stats

        rank_result = stats.mannwhitneyu(a, b, alternative="two-sided", method="auto")
        rank_biserial = float(2.0 * float(rank_result.statistic) / (len(a) * len(b)) - 1.0)
        mann_whitney_p = float(rank_result.pvalue)
        ks_result = stats.ks_2samp(a, b, alternative="two-sided", method="auto")
        ks_statistic = float(ks_result.statistic)
        ks_p = float(ks_result.pvalue)
    except Exception:
        pass
    return DistributionDiagnostic(
        diagnostic=diagnostic,
        count_a=int(len(a)),
        count_b=int(len(b)),
        median_a=median_a,
        median_b=median_b,
        rank_biserial=rank_biserial,
        mann_whitney_p=mann_whitney_p,
        mann_whitney_q=None,
        ks_statistic=ks_statistic,
        ks_p=ks_p,
        ks_q=None,
    )


def _adjusted_diagnostic(
    df: pd.DataFrame,
    classification_col: str,
    group_a: str,
    group_b: str,
    diagnostic: str,
    period_col: str | None,
    control_cols: tuple[str, ...],
) -> AdjustedDiagnostic:
    labels = df[classification_col].astype("string").fillna("(blank)").astype(str)
    selected = labels.isin([group_a, group_b])
    y = pd.to_numeric(df[diagnostic], errors="coerce").where(selected).to_numpy(dtype=float)
    group_indicator = (labels == group_a).astype(float).where(selected).to_numpy(dtype=float)

    predictor_names: list[str] = []
    predictors: list[np.ndarray] = []
    if period_col and period_col in df.columns:
        period = pd.to_numeric(df[period_col], errors="coerce").to_numpy(dtype=float)
        period = np.where(period > 0, np.log10(period), np.nan)
        predictors.append(period)
        predictor_names.append(f"log10({period_col})")
    for column in control_cols:
        if column in df.columns and column != diagnostic and column != period_col:
            predictors.append(pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float))
            predictor_names.append(column)

    arrays = [y, group_indicator, *predictors]
    finite = np.logical_and.reduce([np.isfinite(values) for values in arrays])
    y = y[finite]
    group_indicator = group_indicator[finite]
    predictors = [values[finite] for values in predictors]
    controls = tuple(predictor_names)
    if len(y) < max(10, len(predictors) + 4) or len(np.unique(group_indicator)) < 2:
        return AdjustedDiagnostic(diagnostic, len(y), None, None, None, None, None, controls)

    y_sd = float(np.std(y, ddof=1))
    if not np.isfinite(y_sd) or y_sd <= 0:
        return AdjustedDiagnostic(diagnostic, len(y), None, None, None, None, None, controls)
    standardized_y = (y - float(np.mean(y))) / y_sd

    standardized_predictors: list[np.ndarray] = []
    retained_controls: list[str] = []
    for name, values in zip(predictor_names, predictors, strict=False):
        sd = float(np.std(values, ddof=1))
        if np.isfinite(sd) and sd > 0:
            standardized_predictors.append((values - float(np.mean(values))) / sd)
            retained_controls.append(name)

    design = np.column_stack(
        [np.ones(len(standardized_y)), group_indicator, *standardized_predictors]
    )
    parameter_count = design.shape[1]
    degrees_of_freedom = len(standardized_y) - parameter_count
    if degrees_of_freedom <= 0 or np.linalg.matrix_rank(design) < parameter_count:
        return AdjustedDiagnostic(
            diagnostic, len(y), None, None, None, None, None, tuple(retained_controls)
        )

    beta = np.linalg.pinv(design) @ standardized_y
    residuals = standardized_y - design @ beta
    residual_sum = float(np.sum(residuals**2))
    covariance = (residual_sum / degrees_of_freedom) * np.linalg.pinv(design.T @ design)
    standard_error = float(np.sqrt(max(covariance[1, 1], 0.0)))
    coefficient = float(beta[1])
    p_value = None
    if standard_error > 0:
        try:
            from scipy import stats

            p_value = float(2.0 * stats.t.sf(abs(coefficient / standard_error), degrees_of_freedom))
        except Exception:
            p_value = None
    total_sum = float(np.sum((standardized_y - np.mean(standardized_y)) ** 2))
    r_squared = None if total_sum <= 0 else 1.0 - residual_sum / total_sum
    adjusted_r_squared = None
    if r_squared is not None:
        adjusted_r_squared = 1.0 - (1.0 - r_squared) * (len(y) - 1) / degrees_of_freedom
    return AdjustedDiagnostic(
        diagnostic=diagnostic,
        count=int(len(y)),
        standardized_group_coefficient=coefficient,
        standard_error=standard_error,
        p_value=p_value,
        q_value=None,
        adjusted_r_squared=None if adjusted_r_squared is None else float(adjusted_r_squared),
        controls=tuple(retained_controls),
    )


def _classification_model(
    df: pd.DataFrame,
    classification_col: str,
    group_a: str,
    group_b: str,
    model_name: str,
    features: tuple[str, ...],
) -> ClassificationModelResult:
    labels = df[classification_col].astype("string").fillna("(blank)").astype(str)
    selected = labels.isin([group_a, group_b])
    target = (labels[selected] == group_a).astype(int).to_numpy()
    candidate = df.loc[selected, list(features)].apply(pd.to_numeric, errors="coerce")
    candidate = candidate.replace([np.inf, -np.inf], np.nan)
    usable = [
        column
        for column in candidate.columns
        if candidate[column].notna().sum() >= 3 and float(candidate[column].std(skipna=True) or 0.0) > 0
    ]
    if len(target) < 20 or len(np.unique(target)) < 2 or not usable:
        return ClassificationModelResult(model_name, tuple(usable), len(target), None, 0, None, None, None, None, ())

    class_counts = np.bincount(target, minlength=2)
    folds = int(min(5, class_counts.min()))
    if folds < 2:
        return ClassificationModelResult(
            model_name, tuple(usable), len(target), float(np.mean(target)), folds, None, None, None, None, ()
        )

    try:
        from sklearn.impute import SimpleImputer
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
        from sklearn.model_selection import StratifiedKFold, cross_val_predict
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler

        pipeline = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("model", LogisticRegression(C=1.0, solver="liblinear", max_iter=2000)),
            ]
        )
        splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=42)
        probabilities = cross_val_predict(
            pipeline,
            candidate[usable],
            target,
            cv=splitter,
            method="predict_proba",
        )[:, 1]
        pipeline.fit(candidate[usable], target)
        coefficients = pipeline.named_steps["model"].coef_[0]
        top_coefficients = tuple(
            sorted(
                ((column, float(value)) for column, value in zip(usable, coefficients, strict=False)),
                key=lambda item: abs(item[1]),
                reverse=True,
            )[:6]
        )
        return ClassificationModelResult(
            model_name=model_name,
            features=tuple(usable),
            count=int(len(target)),
            positive_rate=float(np.mean(target)),
            folds=folds,
            log_loss=float(log_loss(target, probabilities, labels=[0, 1])),
            brier_score=float(brier_score_loss(target, probabilities)),
            pr_auc=float(average_precision_score(target, probabilities)),
            roc_auc=float(roc_auc_score(target, probabilities)),
            top_coefficients=top_coefficients,
        )
    except Exception:
        return ClassificationModelResult(
            model_name,
            tuple(usable),
            len(target),
            float(np.mean(target)),
            folds,
            None,
            None,
            None,
            None,
            (),
        )


def run_classification_study(
    df: pd.DataFrame,
    classification_col: str,
    group_a: str,
    group_b: str,
    diagnostics: tuple[str, ...],
    period_col: str | None = None,
    control_cols: tuple[str, ...] = (),
    family_a: tuple[str, ...] = (),
    family_b: tuple[str, ...] = (),
    family_c: tuple[str, ...] = (),
) -> ClassificationStudyResult:
    if classification_col not in df.columns:
        raise ValueError("Choose a valid classification column.")
    if not group_a or not group_b or group_a == group_b:
        raise ValueError("Choose two different classification values, such as CP and FP.")

    numeric_diagnostics = tuple(
        column for column in dict.fromkeys(diagnostics) if column in df.columns
    )
    if not numeric_diagnostics:
        raise ValueError("Select at least one numeric diagnostic.")

    distributions = [
        _distribution_diagnostic(df, classification_col, group_a, group_b, diagnostic)
        for diagnostic in numeric_diagnostics
    ]
    mw_q = benjamini_hochberg([result.mann_whitney_p for result in distributions])
    ks_q = benjamini_hochberg([result.ks_p for result in distributions])
    distributions = [
        replace(result, mann_whitney_q=mw_q[index], ks_q=ks_q[index])
        for index, result in enumerate(distributions)
    ]

    adjusted = [
        _adjusted_diagnostic(
            df,
            classification_col,
            group_a,
            group_b,
            diagnostic,
            period_col,
            tuple(dict.fromkeys(control_cols)),
        )
        for diagnostic in numeric_diagnostics
    ]
    adjusted_q = benjamini_hochberg([result.p_value for result in adjusted])
    adjusted = [replace(result, q_value=adjusted_q[index]) for index, result in enumerate(adjusted)]

    model_features = [
        ("Model A: transit geometry", tuple(dict.fromkeys(family_a))),
        ("Model B: + host-star properties", tuple(dict.fromkeys((*family_a, *family_b)))),
        ("Model C: + variability", tuple(dict.fromkeys((*family_a, *family_b, *family_c)))),
    ]
    models = tuple(
        _classification_model(df, classification_col, group_a, group_b, name, features)
        for name, features in model_features
        if features
    )

    notes = [
        "Benjamini-Hochberg correction is applied separately to Mann-Whitney, KS, and adjusted-regression p-values.",
        f"Positive rank effects and regression coefficients mean {group_a} tends higher than {group_b}.",
        "Classification scores use shuffled stratified held-out folds; coefficients are fitted on standardized features.",
        "These are associations in the loaded sample, not proof that a feature causes the classification.",
    ]
    if not period_col:
        notes.append("No period column was selected, so Level 2 does not adjust for orbital period.")
    return ClassificationStudyResult(
        classification_column=classification_col,
        group_a=group_a,
        group_b=group_b,
        distributions=tuple(distributions),
        adjusted=tuple(adjusted),
        models=models,
        notes=tuple(notes),
    )
