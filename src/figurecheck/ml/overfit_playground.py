"""Early polynomial overfitting experiment, separate from the production detector."""

import numpy as np
from sklearn.model_selection import train_test_split


def rmse(actual, predicted):
    return np.sqrt(np.mean((actual - predicted) ** 2))


def overfitting_risk(train_rmse, val_rmse, degree, n_train):
    """Original heuristic; degree and sample size are retained for compatibility."""
    ratio = val_rmse / max(train_rmse, 1e-9)
    if ratio > 3:
        return "HIGH", "Validation error is much larger than training error."
    if ratio > 2:
        return "MEDIUM", "Validation error is noticeably larger than training error."
    return "LOW", "Training and validation errors are reasonably similar."


def main():
    rng = np.random.default_rng(42)
    x = np.arange(10)
    y = 2 * x + 1 + rng.normal(0, 2.0, size=len(x))
    x_train, x_val, y_train, y_val = train_test_split(x, y, test_size=0.2, random_state=42)

    # A degree-eight fit deliberately has more coefficients than training points.
    for degree in (1, 8):
        model = np.poly1d(np.polyfit(x_train, y_train, deg=degree))
        train_error = rmse(y_train, model(x_train))
        val_error = rmse(y_val, model(x_val))
        risk, reason = overfitting_risk(train_error, val_error, degree, len(x_train))
        print(f"Degree {degree}: training RMSE {train_error:.4g}, validation RMSE {val_error:.4g}")
        print(f"Overfitting risk: {risk} - {reason}")


if __name__ == "__main__":
    main()
