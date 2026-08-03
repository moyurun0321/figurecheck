import numpy as np
from sklearn.model_selection import train_test_split

rng = np.random.default_rng(42)

x = np.arange(10)
y_true = 2 * x + 1
y_noisy = y_true + rng.normal(0, 2.0, size=len(x))


x_train, x_val, y_train, y_val = train_test_split(
    x,
    y_noisy,
    test_size=0.2,
    random_state=42,
)

print("Training x:", x_train)
print("Validation x:", x_val)

coeffs_1 = np.polyfit(x_train, y_train, deg=1)
model_1 = np.poly1d(coeffs_1)

print("Degree 1 coefficients:", coeffs_1)

y_train_pred_1 = model_1(x_train)
y_val_pred_1 = model_1(x_val)

print("Training predictions:", y_train_pred_1)
print("Validation predictions:", y_val_pred_1)

def rmse(actual, predicted):
    return np.sqrt(np.mean((actual - predicted) ** 2))


train_rmse_1 = rmse(y_train, y_train_pred_1)
val_rmse_1 = rmse(y_val, y_val_pred_1)

print("Degree 1 training RMSE:", train_rmse_1)
print("Degree 1 validation RMSE:", val_rmse_1)
print("Degree 1 validation/training ratio:", val_rmse_1 / train_rmse_1)

coeffs_8 = np.polyfit(x_train, y_train, deg=8)
model_8 = np.poly1d(coeffs_8)

y_train_pred_8 = model_8(x_train)
y_val_pred_8 = model_8(x_val)

train_rmse_8 = rmse(y_train, y_train_pred_8)
val_rmse_8 = rmse(y_val, y_val_pred_8)

print("Degree 8 model:")
print(model_8)
print("Degree 8 training RMSE:", train_rmse_8)
print("Degree 8 validation RMSE:", val_rmse_8)
print("Degree 8 validation/training ratio:", val_rmse_8 / train_rmse_8)

def overfitting_risk(train_rmse, val_rmse, degree, n_train):
    ratio = val_rmse / max(train_rmse, 1e-9)


    if ratio > 3:
        return "HIGH", "Validation error is much larger than training error."

    if ratio > 2:
        return "MEDIUM", "Validation error is noticeably larger than training error."

    return "LOW", "Training and validation errors are reasonably similar."

risk_1, reason_1 = overfitting_risk(train_rmse_1, val_rmse_1, 1, len(x_train))
risk_8, reason_8 = overfitting_risk(train_rmse_8, val_rmse_8, 8, len(x_train))

print("Degree 1 overfitting risk:", risk_1, "-", reason_1)
print("Degree 8 overfitting risk:", risk_8, "-", reason_8)