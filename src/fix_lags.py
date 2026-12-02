"""
Fix lag misalignment in features.parquet
- Reindex to full hourly grid
- Recompute lags by TIME (not by row offset)
- Save to features_fixed.parquet
"""

import pandas as pd

FEATURES_PATH = 'data/processed/features_fixed.parquet'
OUTPUT_PATH = 'data/processed/features_fixed_v2.parquet'


def fix_lags(df: pd.DataFrame) -> pd.DataFrame:
    """Reindex to full hourly grid and recompute lags by time."""
    df = df.sort_values('HourUTC').reset_index(drop=True)

    # 1. Reindex to full hourly grid
    full_range = pd.date_range(
        start=df['HourUTC'].min(),
        end=df['HourUTC'].max(),
        freq='h'
    )
    df = df.set_index('HourUTC').reindex(full_range).reset_index()
    df = df.rename(columns={'index': 'HourUTC'})

    # 2. Recompute lags by time
    for lag_h in [1, 2, 3, 6, 12, 24, 48, 168]:
        df[f'lag_{lag_h}h'] = df['actual_wind_mwh'].shift(lag_h)

    for lag_h in [1, 2, 24]:
        df[f'forecast_lag_{lag_h}h'] = df['forecast_wind_da'].shift(lag_h)

    return df


def main():
    print("Loading features...")
    df = pd.read_parquet(FEATURES_PATH)
    print(f"Original rows: {len(df)}")

    print("Fixing lags...")
    df_fixed = fix_lags(df)
    print(f"After reindex: {len(df_fixed)}")
    print(f"NaN in lag_24h: {df_fixed['lag_24h'].isna().sum()}")
    print(f"NaN in forecast_lag_1h: {df_fixed['forecast_lag_1h'].isna().sum()}")

    print(f"Saving to {OUTPUT_PATH}...")
    df_fixed.to_parquet(OUTPUT_PATH, index=False)
    print("Done.")


if __name__ == '__main__':
    main()