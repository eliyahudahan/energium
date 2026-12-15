"""Verify Up-Ramp metrics on features_final.parquet.

Proof file — kept in repo. Documents the verified numbers.
"""
import pandas as pd
from sklearn.metrics import mean_absolute_error

df = pd.read_parquet("data/processed/features_final.parquet")
df = df[~df["is_gap"]]

# Up-Ramp: is_big_ramp == 1 and ramp_1h > 0
up_ramp = df[(df["is_big_ramp"] == 1) & (df["ramp_1h"] > 0)]

print("=== Up-Ramp Verification ===")
print(f"Up-Ramp events: {len(up_ramp)}")
print(f"Forecast bias: {(up_ramp['actual_wind_mwh'] - up_ramp['forecast_wind_da']).mean():+.2f}")

# MAE before correction
mae_before = mean_absolute_error(up_ramp["actual_wind_mwh"], up_ramp["forecast_wind_da"])

# MAE after correction — need the model
import joblib
model = joblib.load("models/lgbm_model.pkl")

FEATURES = [
    "forecast_wind_da",
    "lag_1h", "lag_2h", "lag_3h", "lag_6h", "lag_12h", "lag_24h", "lag_48h", "lag_168h",
    "ramp_1h",
    "hour", "day_of_week", "month", "is_weekend",
    "forecast_lag_1h", "forecast_lag_2h", "forecast_lag_24h",
    "is_big_ramp", "is_moderate_ramp",
    "forecast_wind_1h_lag1",
]

# Add forecast_wind_1h_lag1 if needed
if "forecast_wind_1h_lag1" not in df.columns:
    df = df.sort_values("HourUTC").reset_index(drop=True)
    df["forecast_wind_1h_lag1"] = df["forecast_wind_1h"].shift(1)
    up_ramp = df[(df["is_big_ramp"] == 1) & (df["ramp_1h"] > 0)]

X_up = up_ramp[FEATURES].values
predicted_error = model.predict(X_up)
corrected = up_ramp["forecast_wind_da"].values + predicted_error

mae_after = mean_absolute_error(up_ramp["actual_wind_mwh"], corrected)
corrected_bias = (up_ramp["actual_wind_mwh"] - corrected).mean()

print(f"MAE before: {mae_before:.2f}")
print(f"MAE after:  {mae_after:.2f}")
print(f"Improvement: {mae_before - mae_after:.2f} ({(mae_before - mae_after)/mae_before*100:.1f}%)")
print(f"Corrected bias: {corrected_bias:+.2f}")

# Drift check
train = df[df["split"] == "train"]
test = df[df["split"] == "test"]
drift = (test["lag_1h"].mean() / train["lag_1h"].mean() - 1) * 100
print(f"\n=== Drift Check ===")
print(f"lag_1h drift: {drift:.1f}%")