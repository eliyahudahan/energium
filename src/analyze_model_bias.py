"""
Analyze model bias on Up-Ramp events.
- Run walk-forward CV
- Save predictions for each fold
- Filter 142 Up-Ramp events
- Compute bias: mean(actual_error - predicted_error)
"""

import pandas as pd
import numpy as np
import lightgbm as lgb
from dateutil.relativedelta import relativedelta

FEATURES_PATH = 'data/processed/features_final.parquet'

# Same features as walk_forward_cv.py
BASE_FEATURES = [
    "forecast_wind_da",
    "lag_1h", "lag_2h", "lag_3h", "lag_6h", "lag_12h", "lag_24h", "lag_48h", "lag_168h",
    "ramp_1h",
    "hour", "day_of_week", "month", "is_weekend",
    "forecast_lag_1h", "forecast_lag_2h", "forecast_lag_24h",
    "is_big_ramp", "is_moderate_ramp", "forecast_wind_1h_lag1",
]


def load_and_prepare_data(filepath: str) -> pd.DataFrame:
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
    """Train LightGBM and return predictions for test set."""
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
        all_results.append(test_df)

    results = pd.concat(all_results, ignore_index=True)

    # Filter Up-Ramp events
    up_ramp = results[(results["is_big_ramp"] == 1) & (results["ramp_1h"] > 0)].copy()
    down_ramp = results[(results["is_big_ramp"] == 1) & (results["ramp_1h"] < 0)].copy()

    print(f"\n=== Up-Ramp Events (n={len(up_ramp)}) ===")
    actual_bias = up_ramp["error"].mean()
    predicted_bias = up_ramp["predicted_error"].mean()
    residual_bias = (up_ramp["error"] - up_ramp["predicted_error"]).mean()

    print(f"Actual error bias (forecast): {actual_bias:.2f}")
    print(f"Predicted error bias (model):  {predicted_bias:.2f}")
    print(f"Residual bias (model missed):  {residual_bias:.2f}")

    print(f"\n=== Down-Ramp Events (n={len(down_ramp)}) ===")
    actual_bias = down_ramp["error"].mean()
    predicted_bias = down_ramp["predicted_error"].mean()
    residual_bias = (down_ramp["error"] - down_ramp["predicted_error"]).mean()

    print(f"Actual error bias (forecast): {actual_bias:.2f}")
    print(f"Predicted error bias (model):  {predicted_bias:.2f}")
    print(f"Residual bias (model missed):  {residual_bias:.2f}")


if __name__ == "__main__":
    main()