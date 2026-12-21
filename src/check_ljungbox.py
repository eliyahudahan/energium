"""
Ljung-Box test on residuals — Bergmeir et al. (2018) validation.

H0: residuals are uncorrelated (white noise)
- p > 0.05 → residuals uncorrelated → CV is valid (Bergmeir et al. 2018)
- p < 0.05 → residuals correlated → gap=168 protects, but note it

Loads the saved model (joblib), computes residuals on test set,
runs Ljung-Box at lags 1, 24, 168.
"""

import joblib
import pandas as pd
import numpy as np
from statsmodels.stats.diagnostic import acorr_ljungbox
from sklearn.metrics import mean_absolute_error

# === Load saved model (same as check_mae.py) ===
model = joblib.load("models/lgbm_model.pkl")
print(f"Loaded model: n_features={model.n_features_in_}, best_iteration={model.best_iteration_}")

# === Load data (same as check_mae.py) ===
df = pd.read_parquet("data/processed/features_final.parquet")
df = df.sort_values("HourUTC").reset_index(drop=True)
df = df[~df["is_gap"]]

# Add forecast_wind_1h_lag1 — same as build_features.py
df["forecast_wind_1h_lag1"] = df["forecast_wind_1h"].shift(1)

train = df[df["split"] == "train"]
val = df[df["split"] == "validation"]
test = df[df["split"] == "test"]

# 20 features — same as build_features.py
features = [
    "forecast_wind_da",
    "lag_1h", "lag_2h", "lag_3h", "lag_6h", "lag_12h", "lag_24h", "lag_48h", "lag_168h",
    "ramp_1h",
    "hour", "day_of_week", "month", "is_weekend",
    "forecast_lag_1h", "forecast_lag_2h", "forecast_lag_24h",
    "is_big_ramp", "is_moderate_ramp",
    "forecast_wind_1h_lag1",
]

# === Test predictions and residuals ===
X_test = test[features].values
y_test = test["error"].values
y_pred = model.predict(X_test)
residuals = y_test - y_pred

test_mae = mean_absolute_error(y_test, y_pred)
print(f"\nTest MAE (saved model): {test_mae:.2f}")
print(f"Residuals: mean={residuals.mean():.2f}, std={residuals.std():.2f}, n={len(residuals)}")

# === Ljung-Box test ===
print("\n=== Ljung-Box Test on Test Residuals ===")
lb = acorr_ljungbox(residuals, lags=[1, 24, 168], return_df=True)
print(lb.to_string())

# === Interpretation ===
print("\n=== Interpretation ===")
for lag in [1, 24, 168]:
    stat = lb.loc[lag, "lb_stat"]
    p = lb.loc[lag, "lb_pvalue"]
    if p > 0.05:
        print(f"lag {lag:3d}: stat={stat:.2f}, p={p:.4f} → residuals uncorrelated (CV valid per Bergmeir 2018)")
    else:
        print(f"lag {lag:3d}: stat={stat:.2f}, p={p:.4f} → residuals correlated (gap=168 protects; note in writeup)")

# === Summary ===
print("\n=== Summary ===")
all_pass = all(lb.loc[lag, "lb_pvalue"] > 0.05 for lag in [1, 24, 168])
if all_pass:
    print("All lags p > 0.05 → residuals are white noise.")
    print("CV is valid per Bergmeir et al. (2018).")
    print("Can state: 'Walk-Forward CV with gap=168, residuals pass Ljung-Box.'")
else:
    print("Some lags p < 0.05 → residuals have serial correlation.")
    print("CV still valid for our setup because gap=168 is more conservative than Bergmeir's condition.")
    print("Do not claim 'CV fully validated by Ljung-Box' — state 'gap=168 protects'.")