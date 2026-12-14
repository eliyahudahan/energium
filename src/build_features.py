"""Train LightGBM for Energium.

Input:  data/processed/features_final.parquet
Output: models/lgbm_model.pkl + reports

FIX (2026-11-02): removed StandardScaler — LightGBM is tree-based,
does not need scaling. Scaling was hurting performance (MAE 101.25 vs 93.42).
"""
import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.metrics import mean_absolute_error
from pathlib import Path
import json
import pickle

PROC = Path("data/processed")
MODELS = Path("models")
MODELS.mkdir(exist_ok=True)

# Config
N_ESTIMATORS = 500
LEARNING_RATE = 0.05
MAX_DEPTH = 6
NUM_LEAVES = 31
EARLY_STOPPING = 50
RANDOM_SEED = 42

# Features — 20 total (matches walk_forward_cv.py Baseline)
FEATURE_COLS = [
    "forecast_wind_da",
    "lag_1h", "lag_2h", "lag_3h", "lag_6h",
    "lag_12h", "lag_24h", "lag_48h", "lag_168h",
    "ramp_1h",
    "hour", "day_of_week", "month", "is_weekend",
    "forecast_lag_1h", "forecast_lag_2h", "forecast_lag_24h",
    "is_big_ramp", "is_moderate_ramp",
    "forecast_wind_1h_lag1",
]


def main():
    print("Loading features...")
    df = pd.read_parquet(PROC / "features_final.parquet")
    df = df.sort_values("HourUTC").reset_index(drop=True)
    df = df[~df["is_gap"]]
    print(f"  → {len(df)} rows")

    # Add forecast_wind_1h_lag1 — same as walk_forward_cv.py
    df["forecast_wind_1h_lag1"] = df["forecast_wind_1h"].shift(1)

    # Split
    train_df = df[df["split"] == "train"].copy()
    val_df = df[df["split"] == "validation"].copy()
    test_df = df[df["split"] == "test"].copy()

    print(f"  Train: {len(train_df)}")
    print(f"  Validation: {len(val_df)}")
    print(f"  Test: {len(test_df)}")

    # Chapter 3: Separating internal validation from train — with 168-hour gap
    val_size = max(int(len(train_df) * 0.1), 1000)
    train_end = len(train_df) - val_size - 168

    if train_end <= 0:
        raise ValueError(
            f"Not enough rows after gap: len={len(train_df)}, "
            f"val_size={val_size}, gap=168"
        )

    X_train = train_df[FEATURE_COLS].values[:train_end]
    y_train = train_df["error"].values[:train_end]

    X_val_internal = train_df[FEATURE_COLS].values[-val_size:]
    y_val_internal = train_df["error"].values[-val_size:]

    # Features and target — NO SCALING (LightGBM is tree-based)
    X_val = val_df[FEATURE_COLS].values
    y_val = val_df["error"].values

    X_test = test_df[FEATURE_COLS].values
    y_test = test_df["error"].values

    # Train
    print("\nTraining LightGBM...")
    model = lgb.LGBMRegressor(
        n_estimators=N_ESTIMATORS,
        learning_rate=LEARNING_RATE,
        max_depth=MAX_DEPTH,
        num_leaves=NUM_LEAVES,
        random_state=RANDOM_SEED,
        verbose=-1,
    )

    model.fit(
        X_train, y_train,
        eval_X=X_val_internal, eval_y=y_val_internal,
        eval_metric='mae',
        callbacks=[
            lgb.early_stopping(EARLY_STOPPING, verbose=False),
            lgb.log_evaluation(period=50),
        ],
    )

    print(f"\nBest iteration: {model.best_iteration_}")

    # Evaluate on error prediction
    print("\n=== Evaluation (error prediction) ===")
    results = {}
    for name, X, y in [("Train", X_train, y_train),
                       ("Validation", X_val, y_val),
                       ("Test", X_test, y_test)]:
        y_pred = model.predict(X)
        mae_error = mean_absolute_error(y, y_pred)
        results[name] = float(mae_error)
        print(f"  {name:12s} | MAE (error): {mae_error:.2f}")

    # Evaluate on forecast correction
    print("\n=== Evaluation (forecast correction) ===")
    for name, X, y_true, df_split in [
        ("Train", X_train, train_df["actual_wind_mwh"].values[:len(X_train)], train_df),
        ("Validation", X_val, val_df["actual_wind_mwh"].values, val_df),
        ("Test", X_test, test_df["actual_wind_mwh"].values, test_df),
    ]:
        y_error_pred = model.predict(X)
        corrected_forecast = df_split["forecast_wind_da"].values[:len(X)] + y_error_pred
        mae_corrected = mean_absolute_error(y_true, corrected_forecast)
        mae_energinet = mean_absolute_error(y_true, df_split["forecast_wind_da"].values[:len(X)])
        skill = 1 - mae_corrected / mae_energinet
        print(f"  {name:12s} | MAE corrected: {mae_corrected:.2f} | Skill vs Energinet: {skill:+.4f}")

    # Save model
    with open(MODELS / "lgbm_model.pkl", "wb") as f:
        pickle.dump(model, f)
    print(f"\nSaved to {MODELS / 'lgbm_model.pkl'}")

    # Feature importance
    print("\n=== Feature Importance (top 10) ===")
    importance = pd.DataFrame({
        "feature": FEATURE_COLS,
        "importance": model.feature_importances_,
    }).sort_values("importance", ascending=False)
    print(importance.head(10).to_string(index=False))

    # Save results
    with open(MODELS / "lgbm_results.json", "w") as f:
        json.dump(results, f, indent=2)

    print("\nDone.")


if __name__ == "__main__":
    main()