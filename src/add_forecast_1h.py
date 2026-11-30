"""
Add forecast_wind_1h feature to features.parquet
- Load Forecast1Hour from forecast_*.json
- Sum Onshore + Offshore
- Merge to features.parquet
- Check for leakage
"""

import json
import pandas as pd
from pathlib import Path

RAW_DIR = 'data/raw/energinet'
FEATURES_PATH = 'data/processed/features.parquet'
OUTPUT_PATH = 'data/processed/features_v1_1.parquet'


def load_forecast_1h(path: str) -> pd.DataFrame:
    with open(path) as f:
        data = json.load(f)
    records = data['records']
    rows = []
    for r in records:
        if r['ForecastType'] in ('Onshore Wind', 'Offshore Wind'):
            rows.append({
                'HourUTC': pd.to_datetime(r['HourUTC']),
                'ForecastType': r['ForecastType'],
                'forecast_1h': r['Forecast1Hour'],
                'timestamp_utc': pd.to_datetime(r['TimestampUTC']),
            })
    return pd.DataFrame(rows)


def sum_wind_1h(df: pd.DataFrame) -> pd.DataFrame:
    pivot = df.pivot_table(
        index='HourUTC',
        columns='ForecastType',
        values='forecast_1h',
        aggfunc='sum'
    ).reset_index()
    pivot['forecast_wind_1h'] = pivot['Onshore Wind'].fillna(0) + pivot['Offshore Wind'].fillna(0)
    return pivot[['HourUTC', 'forecast_wind_1h']]


def check_leakage(df: pd.DataFrame) -> pd.DataFrame:
    # timestamp_utc should be checked before HourUTC
    # but pivot_table lost timestamp_utc
    # should be checked before pivot
    pass


def main():
    # Load all forecast files
    all_forecasts = []
    for f in Path(RAW_DIR).glob('forecast_*.json'):
        print(f"Loading {f}")
        df = load_forecast_1h(f)
        all_forecasts.append(df)
    
    forecast = pd.concat(all_forecasts, ignore_index=True)
    print(f"Total forecast rows: {len(forecast)}")
    
    # Leakage check before the pivot
    leakage = forecast[forecast['timestamp_utc'] >= forecast['HourUTC']]
    print(f"Leakage rows: {len(leakage)} / {len(forecast)}")
    
    # Summary
    forecast_wind = sum_wind_1h(forecast)
    print(f"Forecast wind rows: {len(forecast_wind)}")
    
    # Merge
    features = pd.read_parquet(FEATURES_PATH)
    merged = features.merge(forecast_wind, on='HourUTC', how='left')
    print(f"Rows: {len(merged)}")
    print(f"NaN in forecast_wind_1h: {merged['forecast_wind_1h'].isna().sum()}")
    
    # Save
    merged.to_parquet(OUTPUT_PATH, index=False)
    print(f"Saved to {OUTPUT_PATH}")


if __name__ == '__main__':
    main()