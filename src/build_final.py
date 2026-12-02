"""
Build final features file — clean rebuild from scratch.
1. Load features_v1_1 (original, before reindex)
2. Reindex to full hourly grid
3. Recompute ALL lags (lag_* and forecast_lag_*) by time
4. Add is_gap column
5. Save to features_final.parquet
"""

import pandas as pd

INPUT_PATH = 'data/processed/features_v1_1.parquet'
OUTPUT_PATH = 'data/processed/features_final.parquet'


def build_final(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values('HourUTC').reset_index(drop=True)

    # 1. Reindex to full hourly grid
    full_range = pd.date_range(
        start=df['HourUTC'].min(),
        end=df['HourUTC'].max(),
        freq='h'
    )
    df = df.set_index('HourUTC').reindex(full_range).reset_index()
    df = df.rename(columns={'index': 'HourUTC'})

    # 2. Add is_gap (before recomputing lags, so we don't lose it)
    df['is_gap'] = df['PriceArea'].isna()

    # 3. Recompute lags by time
    for lag_h in [1, 2, 3, 6, 12, 24, 48, 168]:
        df[f'lag_{lag_h}h'] = df['actual_wind_mwh'].shift(lag_h)

    for lag_h in [1, 2, 24]:
        df[f'forecast_lag_{lag_h}h'] = df['forecast_wind_da'].shift(lag_h)

    return df


def main():
    print("Loading features_v1_1.parquet...")
    df = pd.read_parquet(INPUT_PATH)
    print(f"Original rows: {len(df)}")

    df_final = build_final(df)
    print(f"After reindex: {len(df_final)}")
    print(f"Gap rows: {df_final['is_gap'].sum()}")
    print(f"NaN in lag_24h: {df_final['lag_24h'].isna().sum()}")
    print(f"NaN in forecast_lag_1h: {df_final['forecast_lag_1h'].isna().sum()}")

    # Sanity check
    assert df_final['is_gap'].sum() == 384, f"Expected 384 gaps, got {df_final['is_gap'].sum()}"

    df_final.to_parquet(OUTPUT_PATH, index=False)
    print(f"Saved to {OUTPUT_PATH}")


if __name__ == '__main__':
    main()