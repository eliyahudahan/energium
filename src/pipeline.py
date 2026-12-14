"""
Energium Pipeline — End-to-End
1. Load features_final.parquet
2. Run Walk-Forward CV (12 months)
3. Assemble corrected = forecast + predicted_error
4. Evaluate overall MAE
5. Evaluate Up-Ramp bias and MAE
6. Evaluate Down-Ramp bias
7. Show feature importance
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
    df = df[~df["is_gap"]]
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

    val_size = max(int(len(X_train) * 0.1), 1000)
    train_end = len(X_train) - val_size - 168

    if train_end <= 0:
        raise ValueError(f"Not enough rows after gap: len={len(X_train)}, val_size={val_size}, gap=168")

    model = lgb.LGBMRegressor(
        n_estimators=500, learning_rate=0.05, num_leaves=31, random_state=42, verbose=-1
    )

    model.fit(
        X_train[:train_end], y_train[:train_end],
        eval_X=X_train[-val_size:], eval_y=y_train[-val_size:],
        eval_metric="mae",
        callbacks=[lgb.early_stopping(50, verbose=False)],
    )

    importance = pd.DataFrame({
        "feature": features,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)

    preds = model.predict(X_test)
    return test_df, preds, importance


def main():
    print("=" * 70)
    print("ENERGIUM PIPELINE — END-TO-END")
    print("=" * 70)

    # 1. Load data
    print("\n[1] Loading data...")
    df = load_and_prepare_data(FEATURES_PATH)
    print(f"    Rows: {len(df)}")
    print(f"    Time range: {df['HourUTC'].min()} → {df['HourUTC'].max()}")
    print(f"    Gaps (is_gap): {df['is_gap'].sum()}")
    print(f"    Up-Ramp events: {len(df[(df['is_big_ramp'] == 1) & (df['ramp_1h'] > 0)])}")

    # 2. Walk-Forward CV
    print("\n[2] Running Walk-Forward CV (12 months)...")
    test_periods = pd.date_range(start="2025-01-01", end="2025-12-01", freq="MS")
    all_results = []
    importance = None

    for test_start in test_periods:
        train_df, test_df = get_monthly_split(df, test_start)
        if len(test_df) == 0 or len(train_df) < 1000:
            continue

        test_df, preds, importance = train_and_predict(train_df, test_df, BASE_FEATURES)
        test_df = test_df.copy()
        test_df["predicted_error"] = preds
        test_df["corrected"] = test_df["forecast_wind_da"] + test_df["predicted_error"]
        all_results.append(test_df)
        print(f"    Fold {test_start.strftime('%Y-%m')}: {len(test_df)} rows, MAE {mean_absolute_error(test_df['error'], preds):.2f}")

    results = pd.concat(all_results, ignore_index=True)

    # 3. Overall evaluation
    print("\n[3] Overall evaluation (all 2025)...")
    mae_model = mean_absolute_error(results["error"], results["predicted_error"])
    mae_forecast = mean_absolute_error(results["actual_wind_mwh"], results["forecast_wind_da"])
    mae_corrected = mean_absolute_error(results["actual_wind_mwh"], results["corrected"])
    print(f"    MAE model (error):      {mae_model:.2f}")
    print(f"    MAE forecast:           {mae_forecast:.2f}")
    print(f"    MAE corrected:          {mae_corrected:.2f}")
    print(f"    Improvement:            {mae_forecast - mae_corrected:.2f} ({(mae_forecast - mae_corrected)/mae_forecast*100:.1f}%)")

    # 4. Up-Ramp evaluation
    print("\n[4] Up-Ramp evaluation...")
    up_ramp = results[(results["is_big_ramp"] == 1) & (results["ramp_1h"] > 0)].copy()
    up_forecast_bias = (up_ramp["actual_wind_mwh"] - up_ramp["forecast_wind_da"]).mean()
    up_predicted_bias = up_ramp["predicted_error"].mean()
    up_corrected_bias = (up_ramp["actual_wind_mwh"] - up_ramp["corrected"]).mean()
    up_mae_before = mean_absolute_error(up_ramp["actual_wind_mwh"], up_ramp["forecast_wind_da"])
    up_mae_after = mean_absolute_error(up_ramp["actual_wind_mwh"], up_ramp["corrected"])
    print(f"    Forecast bias:          {up_forecast_bias:+.2f}")
    print(f"    Model prediction:       {up_predicted_bias:+.2f}")
    print(f"    Corrected bias:         {up_corrected_bias:+.2f}")
    print(f"    MAE before:             {up_mae_before:.2f}")
    print(f"    MAE after:              {up_mae_after:.2f}")
    print(f"    Improvement:            {up_mae_before - up_mae_after:.2f} ({(up_mae_before - up_mae_after)/up_mae_before*100:.1f}%)")

    # 5. Down-Ramp evaluation
    print("\n[5] Down-Ramp evaluation...")
    down_ramp = results[(results["is_big_ramp"] == 1) & (results["ramp_1h"] < 0)].copy()
    down_forecast_bias = (down_ramp["actual_wind_mwh"] - down_ramp["forecast_wind_da"]).mean()
    down_predicted_bias = down_ramp["predicted_error"].mean()
    down_corrected_bias = (down_ramp["actual_wind_mwh"] - down_ramp["corrected"]).mean()
    print(f"    Forecast bias:          {down_forecast_bias:+.2f}")
    print(f"    Model prediction:       {down_predicted_bias:+.2f}")
    print(f"    Corrected bias:         {down_corrected_bias:+.2f}")

    # 6. Feature Importance
    print("\n[6] Feature Importance (last fold):")
    if importance is not None:
        print(importance.head(10).to_string(index=False))

    # 7. Summary
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"| Metric | Forecast | Corrected | Improvement |")
    print(f"|--------|----------|-----------|-------------|")
    print(f"| MAE (all) | {mae_forecast:.2f} | {mae_corrected:.2f} | {mae_forecast - mae_corrected:.2f} ({(mae_forecast - mae_corrected)/mae_forecast*100:.1f}%) |")
    print(f"| Bias (Up-Ramp) | {up_forecast_bias:+.2f} | {up_corrected_bias:+.2f} | {abs(up_forecast_bias) - abs(up_corrected_bias):+.2f} |")
    print(f"| Bias (Down-Ramp) | {down_forecast_bias:+.2f} | {down_corrected_bias:+.2f} | {down_forecast_bias - down_corrected_bias:+.2f} |")
    print("=" * 70)


if __name__ == "__main__":
    main()