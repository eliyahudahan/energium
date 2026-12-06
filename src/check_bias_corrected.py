"""
Check if model CORRECTS forecast bias on Up-Ramp.
4 numbers:
1. mean(actual - forecast)      — forecast bias
2. mean(predicted_error)        — model prediction
3. mean(actual - corrected)     — corrected bias
4. MAE before vs after          — improvement
"""

import pandas as pd
import numpy as np
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error
from dateutil.relativedelta import relativedelta

FEATURES_PATH = 'data/processed/features_final.parquet'

BASE_FEATURES = [
    "forecast_wind_da",
    "lag_1h", "lag_2h", "lag_3h", "lag_6h", "lag_12h", "lag_24h", "lag_48h", "lag_168h",
    "ramp_1h",
    "hour", "day_of_week", "month", "is_weekend",
    "forecast_lag_1h", "forecast_lag_2h", "forecast_lag_24h",
    "is_big_ramp", "is_moderate_ramp", "forecast_wind_1h_lag1",
]


def load_and_prepare_data(filepath):
    df = pd.read_parquet(filepath)
    df["HourUTC"] = pd.to_datetime(df["HourUTC"])
    df = df.sort_values("HourUTC").reset_index(drop=True)
    df["hour_x_lag24"] = df["hour"] * df["lag_24h"]
    df["forecast_wind_1h_lag1"] = df["forecast_wind_1h"].shift(1)
    return df


def get_monthly_split(df, test_start):
    test_end = test_start + relativedelta(months=1)
    train_df = df[df["HourUTC"] < test_start]
    test_df = df[(df["HourUTC"] >= test_start) & (df["HourUTC"] < test_end)]
    return train_df, test_df


def train_and_predict(train_df, test_df, features):
    train_df = train_df.dropna(subset=["error"])
    test_df = test_df.dropna(subset=["error"])

    X_train, y_train = train_df[features].values, train_df["error"].values
    X_test = test_df[features].values

    model = lgb.LGBMRegressor(
        n_estimators=500, learning_rate=0.05, num_leaves=31, random_state=42, verbose=-1
    )

    val_size = int(len(X_train) * 0.1)
    model.fit(
        X_train[:-val_size],
        y_train[:-val_size],
        eval_X=X_train[-val_size:],
        eval_y=y_train[-val_size:],
        eval_metric="mae",
        callbacks=[lgb.early_stopping(50, verbose=False)],
    )

    preds = model.predict(X_test)
    return test_df, preds


def main():
    print("Loading data...")
    df = load_and_prepare_data(FEATURES_PATH)

    test_periods = pd.date_range(start="2025-01-01", end="2025-12-01", freq="MS")
    all_results = []

    for test_start in test_periods:
        train_df, test_df = get_monthly_split(df, test_start)
        if len(test_df) == 0 or len(train_df) < 1000:
            continue

        test_df, preds = train_and_predict(train_df, test_df, BASE_FEATURES)
        test_df = test_df.copy()
        test_df["predicted_error"] = preds
        test_df["corrected"] = test_df["forecast_wind_da"] + test_df["predicted_error"]
        all_results.append(test_df)

    results = pd.concat(all_results, ignore_index=True)

    # Filter Up-Ramp
    up_ramp = results[(results["is_big_ramp"] == 1) & (results["ramp_1h"] > 0)].copy()
    print(f"\n=== Up-Ramp Events (n={len(up_ramp)}) ===\n")

    # 1. Forecast bias
    forecast_bias = (up_ramp["actual_wind_mwh"] - up_ramp["forecast_wind_da"]).mean()
    print(f"1. mean(actual - forecast)  = {forecast_bias:+.2f} MWh  (forecast bias)")

    # 2. Model prediction
    pred_bias = up_ramp["predicted_error"].mean()
    print(f"2. mean(predicted_error)    = {pred_bias:+.2f} MWh  (model prediction)")

    # 3. Corrected bias
    corrected_bias = (up_ramp["actual_wind_mwh"] - up_ramp["corrected"]).mean()
    print(f"3. mean(actual - corrected) = {corrected_bias:+.2f} MWh  (corrected bias)")

    # 4. MAE before vs after
    mae_before = mean_absolute_error(up_ramp["actual_wind_mwh"], up_ramp["forecast_wind_da"])
    mae_after = mean_absolute_error(up_ramp["actual_wind_mwh"], up_ramp["corrected"])
    print(f"4. MAE before = {mae_before:.2f} MWh")
    print(f"   MAE after  = {mae_after:.2f} MWh")
    print(f"   Improvement = {mae_before - mae_after:.2f} MWh ({(mae_before - mae_after)/mae_before*100:.1f}%)")


if __name__ == "__main__":
    main()