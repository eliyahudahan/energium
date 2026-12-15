"""Check MAE — verifier. Loads the saved model. Does NOT train."""
import joblib
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import mean_absolute_error

# === Load saved model ===
model = joblib.load("models/lgbm_model.pkl")
print(f"Loaded model: n_features={model.n_features_in_}, best_iteration={model.best_iteration_}")

# === Load data ===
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

X_test = test[features].values
y_test = test["error"].values

# === Test MAE — from the saved model ===
y_pred = model.predict(X_test)
mae = mean_absolute_error(y_test, y_pred)
print(f"\nTest MAE (saved model): {mae:.2f}")

# === Overfitting check ===
print(f"Train MAE: {mean_absolute_error(train['error'].values, model.predict(train[features].values)):.2f}")
print(f"Val MAE:   {mean_absolute_error(val['error'].values, model.predict(val[features].values)):.2f}")

# === Leakage checks ===
same_cols = sorted(train[features].columns) == sorted(test[features].columns)
lag_consistency = (train["lag_1h"] == train["actual_wind_mwh"].shift(1)).mean()
ramp_expected = train["actual_wind_mwh"].shift(1).diff(1)
ramp_consistency = (train["ramp_1h"] == ramp_expected).mean()
target_in_features = "actual_wind_mwh" in features

print(f"\nFeature sets identical: {same_cols}")
print(f"lag_1h consistency:  {lag_consistency:.4f}")
print(f"ramp_1h consistency: {ramp_consistency:.4f}")
print(f"Target 'actual_wind_mwh' in features: {target_in_features}")

assert same_cols, "Leakage check failed: feature mismatch between train and test!"
assert lag_consistency > 0.999, f"Leakage check failed in lag_1h: {lag_consistency:.4f}"
assert ramp_consistency > 0.999, f"Leakage check failed in ramp_1h: {ramp_consistency:.4f}"
assert not target_in_features, "Leakage check failed: target found in features!"

# === Drift checks ===
print("\n=== Distribution Drift Checks (KS-Test) ===")
drift_features = ["lag_1h", "forecast_wind_da", "lag_24h", "lag_168h"]
train_jan = train[train["month"] == 1]

for col in drift_features:
    ks_all, p_all = ks_2samp(train[col].dropna(), test[col].dropna())
    ks_jan, p_jan = ks_2samp(train_jan[col].dropna(), test[col].dropna())
    print(
        f"{col:18s} | vs All Train: KS={ks_all:.3f} (p={p_all:.4f}) "
        f"| vs Train Jan: KS={ks_jan:.3f} (p={p_jan:.4f})"
    )

# === Assert: saved model matches build_features.py ===
print("\n=== Saved Model Artifact Check ===")
assert model.n_features_in_ == len(features), "Saved model feature count mismatch!"
print(f"n_features: {model.n_features_in_} — matches {len(features)} ✓")

# === Assert: MAE matches lgbm_results.json ===
import json
with open("models/lgbm_results.json") as f:
    saved_results = json.load(f)

saved_test_mae = saved_results["Test"]
diff = abs(mae - saved_test_mae)
print(f"\nSaved Test MAE: {saved_test_mae:.2f}")
print(f"Verified Test MAE: {mae:.2f}")
print(f"Difference: {diff:.4f}")
assert diff < 0.01, f"MAE mismatch: saved={saved_test_mae}, verified={mae}"

print("\n✓ All checks passed. The saved model is verified.")

# === Validation MAE ===
val_pred = model.predict(val[features].values)
val_corrected = val["forecast_wind_da"].values + val_pred
val_mae = mean_absolute_error(val["actual_wind_mwh"].values, val_corrected)
print(f"Validation MAE: {val_mae:.2f}")  # 102.46?

# === Threshold ===
threshold = 2 * val_mae
print(f"Threshold: {threshold:.2f}")  # 204.9?

# === Anomalies ===
test_pred = model.predict(test[features].values)
test_corrected = test["forecast_wind_da"].values + test_pred
test_error = test["actual_wind_mwh"].values - test_corrected
anomalies = (abs(test_error) > threshold).sum()
print(f"Anomalies: {anomalies}")  # 95?