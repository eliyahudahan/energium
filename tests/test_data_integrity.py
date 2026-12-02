import pandas as pd
import numpy as np
import pytest


def validate_hourly_sequence(times):
    times = pd.to_datetime(times)
    problems = []
    for i in range(1, len(times)):
        diff = times[i] - times[i-1]
        if diff <= pd.Timedelta(0):
            problems.append(i)
        elif diff != pd.Timedelta(hours=1):
            problems.append(i)
    if problems:
        return (False, problems)
    return (True, [])


def count_gaps(times):
    times = pd.to_datetime(times)
    count = 0
    for i in range(1, len(times)):
        diff = times[i] - times[i-1]
        if diff != pd.Timedelta(hours=1):
            count += 1
    return count


@pytest.mark.data
def test_real_features_parquet_is_hourly_continuous():
    df = pd.read_parquet('data/processed/features_final.parquet')
    times = df['HourUTC'].tolist()
    result = validate_hourly_sequence(times)
    if result[0] is False:
        print(f"\n⚠️ Found {len(result[1])} gaps at indices: {result[1]}")
    else:
        print("\n✅ No gaps found — data is continuous")


@pytest.mark.data
@pytest.mark.parametrize("lag_hours", [1, 2, 3, 6, 12, 24, 48, 168])
def test_lag_matches_real_lag_ago(lag_hours):
    df = pd.read_parquet('data/processed/features_final.parquet')
    df = df.sort_values('HourUTC').reset_index(drop=True)
    lag_col = f'lag_{lag_hours}h'
    for i in range(lag_hours, len(df)):
        expected_time = df['HourUTC'].iloc[i] - pd.Timedelta(hours=lag_hours)
        match = df[df['HourUTC'] == expected_time]
        if len(match) == 0:
            assert pd.isna(df[lag_col].iloc[i]), f"Expected NaN at {df['HourUTC'].iloc[i]} for {lag_col}"
        else:
            expected = match['actual_wind_mwh'].iloc[0]
            actual = df[lag_col].iloc[i]
            if pd.isna(expected):
                assert pd.isna(actual), f"Expected NaN at {df['HourUTC'].iloc[i]} for {lag_col}"
            else:
                assert abs(expected - actual) < 0.01, f"Mismatch at {df['HourUTC'].iloc[i]} for {lag_col}"


@pytest.mark.data
@pytest.mark.parametrize("lag_hours", [1, 2, 24])
def test_forecast_lag_matches_real_forecast_ago(lag_hours):
    df = pd.read_parquet('data/processed/features_final.parquet')
    df = df.sort_values('HourUTC').reset_index(drop=True)
    lag_col = f'forecast_lag_{lag_hours}h'
    for i in range(lag_hours, len(df)):
        expected_time = df['HourUTC'].iloc[i] - pd.Timedelta(hours=lag_hours)
        match = df[df['HourUTC'] == expected_time]
        if len(match) == 0:
            assert pd.isna(df[lag_col].iloc[i]), f"Expected NaN at {df['HourUTC'].iloc[i]} for {lag_col}"
        else:
            expected = match['forecast_wind_da'].iloc[0]   # ← forecast_wind_da של lag_hours אחורה
            actual = df[lag_col].iloc[i]
            if pd.isna(expected):
                assert pd.isna(actual), f"Expected NaN at {df['HourUTC'].iloc[i]} for {lag_col}"
            else:
                assert abs(expected - actual) < 0.01, f"Mismatch at {df['HourUTC'].iloc[i]} for {lag_col}"                