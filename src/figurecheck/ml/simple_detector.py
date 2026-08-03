import warnings
import matplotlib.pyplot as plt
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

try:
    from numpy.exceptions import RankWarning
except ImportError:
    from numpy import RankWarning


FEATURE_NAMES = [
    "n_points",
    "n_train",
    "degree",
    "n_parameters",
    "parameters_per_point",
    "train_rmse",
    "val_rmse",
    "ratio",
    "wiggliness",
    "turning_points",
    "max_slope_change",
    "poorly_conditioned",
]


def rmse(y_true, y_pred):
    """Root mean squared error."""
    return float(np.sqrt(np.mean((y_true - y_pred) ** 2)))


def make_dataset(rng):
    """
    Make one synthetic dataset.

    y_clean is the hidden true curve.
    y_noisy is what the fake user would actually give FigureCheck.
    """
    n_points = rng.integers(12, 61)
    x = np.linspace(0, 10, n_points)

    function_type = rng.choice(["linear", "quadratic", "sine", "constant"])

    if function_type == "linear":
        a = rng.uniform(-3, 3)
        b = rng.uniform(-5, 5)
        y_clean = a * x + b

    elif function_type == "quadratic":
        a = rng.uniform(-0.5, 0.5)
        b = rng.uniform(-3, 3)
        c = rng.uniform(-5, 5)
        y_clean = a * x**2 + b * x + c

    elif function_type == "sine":
        amplitude = rng.uniform(1, 5)
        frequency = rng.uniform(0.5, 2.0)
        phase = rng.uniform(0, 2 * np.pi)
        offset = rng.uniform(-3, 3)
        y_clean = amplitude * np.sin(frequency * x + phase) + offset

    else:
        offset = rng.uniform(-5, 5)
        y_clean = np.full_like(x, offset)

    y_range = max(float(np.ptp(y_clean)), 1.0)
    noise_std = rng.uniform(0.03, 0.20) * y_range
    y_noisy = y_clean + rng.normal(0, noise_std, size=n_points)

    return x, y_noisy, y_clean, noise_std, function_type


def fit_polynomial(x_train, y_train, degree):
    """
    Fit a polynomial and record whether NumPy warned us that the fit
    was poorly conditioned.
    """
    poorly_conditioned = False

    with warnings.catch_warnings(record=True) as caught_warnings:
        warnings.simplefilter("always", RankWarning)
        coeffs = np.polyfit(x_train, y_train, deg=degree)

        for warning in caught_warnings:
            if issubclass(warning.category, RankWarning):
                poorly_conditioned = True

    return coeffs, poorly_conditioned


def count_turning_points(x_grid, y_grid):
    """
    Count approximate turning points by looking for sign changes
    in the first derivative.
    """
    slope = np.gradient(y_grid, x_grid)

    tolerance = 1e-8
    slope[np.abs(slope) < tolerance] = 0

    signs = np.sign(slope)
    nonzero_signs = signs[signs != 0]

    if len(nonzero_signs) < 2:
        return 0

    return int(np.sum(nonzero_signs[1:] != nonzero_signs[:-1]))


def curve_shape_features(x, coeffs):
    """
    Compute features from the fitted curve shape, not from the screenshot.
    """
    x_grid = np.linspace(float(np.min(x)), float(np.max(x)), 300)
    y_grid = np.polyval(coeffs, x_grid)

    y_scale = max(float(np.ptp(y_grid)), 1e-9)
    x_scale = max(float(np.ptp(x_grid)), 1e-9)

    slope = np.gradient(y_grid, x_grid)
    second_derivative = np.gradient(slope, x_grid)

    wiggliness = float(np.mean(np.abs(second_derivative)) * x_scale**2 / y_scale)
    max_slope_change = float(np.max(np.abs(second_derivative)) * x_scale**2 / y_scale)
    turning_points = count_turning_points(x_grid, y_grid)

    return wiggliness, turning_points, max_slope_change


def extract_features(x, y, train_indices, val_indices, degree):
    """
    Create one feature vector for one fitted model.

    This prevents the old bug:
    training examples and prediction examples always use the same feature list.
    """
    x_train = x[train_indices]
    y_train = y[train_indices]
    x_val = x[val_indices]
    y_val = y[val_indices]

    coeffs, poorly_conditioned = fit_polynomial(x_train, y_train, degree)

    y_train_pred = np.polyval(coeffs, x_train)
    y_val_pred = np.polyval(coeffs, x_val)

    train_rmse = rmse(y_train, y_train_pred)
    val_rmse = rmse(y_val, y_val_pred)
    ratio = val_rmse / (train_rmse + 1e-9)

    n_points = len(x)
    n_train = len(x_train)
    n_parameters = degree + 1
    parameters_per_point = n_parameters / n_train

    wiggliness, turning_points, max_slope_change = curve_shape_features(x, coeffs)

    features = [
        n_points,
        n_train,
        degree,
        n_parameters,
        parameters_per_point,
        train_rmse,
        val_rmse,
        ratio,
        wiggliness,
        turning_points,
        max_slope_change,
        int(poorly_conditioned),
    ]

    return features, coeffs


def label_from_hidden_truth(x, y_clean, noise_std, coeffs):
    """
    Make a simulated label using the hidden true function.

    This is better than labeling with ratio > 3 because the model does not
    directly receive this hidden true-curve error as a feature.
    """
    x_grid = np.linspace(float(np.min(x)), float(np.max(x)), 300)
    y_clean_grid = np.interp(x_grid, x, y_clean)
    y_fit_grid = np.polyval(coeffs, x_grid)

    clean_curve_rmse = rmse(y_clean_grid, y_fit_grid)
    clean_curve_max_error = float(np.max(np.abs(y_clean_grid - y_fit_grid)))

    y_range = max(float(np.ptp(y_clean)), 1.0)

    too_wrong_on_average = clean_curve_rmse > max(2.5 * noise_std, 0.20 * y_range)
    too_wrong_somewhere = clean_curve_max_error > max(5.0 * noise_std, 0.50 * y_range)

    return int(too_wrong_on_average or too_wrong_somewhere)


def make_training_table(n_samples=3000, random_state=42):
    rng = np.random.default_rng(random_state)

    X = []
    y = []

    for _ in range(n_samples):
        x, y_noisy, y_clean, noise_std, function_type = make_dataset(rng)

        indices = np.arange(len(x))
        train_indices, val_indices = train_test_split(
            indices,
            test_size=0.25,
            random_state=int(rng.integers(0, 1_000_000)),
        )

        degree = int(rng.integers(0, 11))

        try:
            features, coeffs = extract_features(
                x=x,
                y=y_noisy,
                train_indices=train_indices,
                val_indices=val_indices,
                degree=degree,
            )
        except np.linalg.LinAlgError:
            continue

        label = label_from_hidden_truth(
            x=x,
            y_clean=y_clean,
            noise_std=noise_std,
            coeffs=coeffs,
        )

        X.append(features)
        y.append(label)

    return np.array(X, dtype=float), np.array(y, dtype=int)


def train_detector():
    X, y = make_training_table(n_samples=3000, random_state=42)

    print("Feature count:", X.shape[1])
    print("Feature names:", FEATURE_NAMES)
    print("Class counts:", np.bincount(y))

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42,
        stratify=y,
    )

    model = RandomForestClassifier(
        n_estimators=200,
        random_state=42,
        class_weight="balanced",
    )

    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)

    print()
    print("Accuracy:", accuracy_score(y_test, y_pred))
    print()
    print(classification_report(y_test, y_pred))

    print("Feature importances:")
    for name, importance in sorted(
        zip(FEATURE_NAMES, model.feature_importances_),
        key=lambda item: item[1],
        reverse=True,
    ):
        print(f"{name:25s} {importance:.3f}")

    return model


def predict_one_example(model):
    """
    Test the detector on one intentionally suspicious example.
    Notice that we do not manually type the feature vector anymore.
    """
    rng = np.random.default_rng(123)

    x = np.arange(10)
    y_true = 2 * x + 1
    y_noisy = y_true + rng.normal(0, 1.5, size=len(x))

    train_indices = np.array([5, 0, 7, 2, 9, 4, 3, 6])
    val_indices = np.array([8, 1])
    degree = 8

    features, coeffs = extract_features(
        x=x,
        y=y_noisy,
        train_indices=train_indices,
        val_indices=val_indices,
        degree=degree,
    )

    example = np.array([features], dtype=float)

    prediction = model.predict(example)[0]
    probability = model.predict_proba(example)[0]

    print()
    print("One example prediction")
    print("Features:")
    for name, value in zip(FEATURE_NAMES, features):
        print(f"{name:25s} {value:.4g}")

    print("Predicted class:", prediction)
    print("Probability [not overfit, overfit]:", probability)



def plot_one_example():
    rng = np.random.default_rng(123)

    x = np.arange(10)
    y_true = 2 * x + 1
    y_noisy = y_true + rng.normal(0, 1.5, size=len(x))

    train_indices = np.array([5, 0, 7, 2, 9, 4, 3, 6])
    val_indices = np.array([8, 1])
    degree = 8

    x_train = x[train_indices]
    y_train = y_noisy[train_indices]

    x_val = x[val_indices]
    y_val = y_noisy[val_indices]

    coeffs, poorly_conditioned = fit_polynomial(x_train, y_train, degree)

    x_smooth = np.linspace(np.min(x), np.max(x), 500)
    y_fit_smooth = np.polyval(coeffs, x_smooth)
    y_true_smooth = 2 * x_smooth + 1

    plt.figure(figsize=(8, 5))

    plt.scatter(x_train, y_train, label="Training data")
    plt.scatter(x_val, y_val, label="Validation data")
    plt.plot(x_smooth, y_fit_smooth, label=f"Degree {degree} fit")
    plt.plot(x_smooth, y_true_smooth, linestyle="--", label="Hidden true line")

    plt.xlabel("x")
    plt.ylabel("y")
    plt.title("Visual check of possible overfitting")
    plt.legend()
    plt.grid(True)
    plt.show()

if __name__ == "__main__":
    detector = train_detector()
    predict_one_example(detector)
    plot_one_example()