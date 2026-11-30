"""
Investigate gaps in features.parquet
- Find all gaps by time (not by index)
- Analyze pattern (day, hour, month)
- Check if missing hours exist in raw data
"""

import pandas as pd
from pathlib import Path

FEATURES_PATH = 'data/processed/features.parquet'
RAW_PATH = 'data/raw/'  # ← Need to verify the path


def find_gaps(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values('HourUTC').reset_index(drop=True)
    df['diff'] = df['HourUTC'].diff()
    gaps = df[df['diff'] > pd.Timedelta(hours=1)].copy()
    gaps['start'] = gaps['HourUTC'] - gaps['diff']
    gaps['end'] = gaps['HourUTC']
    gaps['duration'] = gaps['diff'] - pd.Timedelta(hours=1)
    return gaps[['start', 'end', 'duration']].reset_index(drop=True)


def analyze_pattern(gaps: pd.DataFrame) -> pd.DataFrame:
    gaps['day'] = gaps['start'].dt.day_name()
    gaps['hour'] = gaps['start'].dt.hour
    gaps['month'] = gaps['start'].dt.month
    gaps['end_hour'] = gaps['end'].dt.hour
    return gaps


def check_raw(gaps: pd.DataFrame, raw_path: str) -> pd.DataFrame:
    raw_files = list(Path(raw_path).glob('**/*.parquet')) + list(Path(raw_path).glob('**/*.csv') + list(Path(raw_path).glob('**/*.json')))
    if not raw_files:
        print(f"⚠️ No raw files found in {raw_path}")
        return gaps
    
    # Load all raw files
    raw_dfs = []
    for f in raw_files:
        if f.suffix == '.parquet':
            raw_dfs.append(pd.read_parquet(f))
        else:
            raw_dfs.append(pd.read_csv(f))
    raw = pd.concat(raw_dfs, ignore_index=True)
    
    # Locate the time column
    time_col = 'HourUTC' if 'HourUTC' in raw.columns else raw.columns[0]
    raw_times = set(pd.to_datetime(raw[time_col]))
    
    results = []
    for _, gap in gaps.iterrows():
        missing_hours = pd.date_range(gap['start'], gap['end'], freq='h', inclusive='left')
        found = sum(1 for t in missing_hours if t in raw_times)
        results.append({
            'start': gap['start'],
            'end': gap['end'],
            'hours_missing': len(missing_hours),
            'hours_in_raw': found,
            'status': 'IN_RAW' if found == len(missing_hours) else 'NOT_IN_RAW'
        })
    return pd.DataFrame(results)


def main():
    print("=" * 60)
    print("GAP INVESTIGATION — features.parquet")
    print("=" * 60)
    
    df = pd.read_parquet(FEATURES_PATH)
    print(f"\nTotal rows: {len(df)}")
    print(f"Time range: {df['HourUTC'].min()} → {df['HourUTC'].max()}")
    
    gaps = find_gaps(df)
    print(f"\nFound {len(gaps)} gaps:")
    print(gaps.to_string())
    
    gaps = analyze_pattern(gaps)
    print(f"\nPattern analysis:")
    print(gaps[['start', 'end', 'duration', 'day', 'hour']].to_string())
    
    print(f"\nChecking raw data at {RAW_PATH}...")
    raw_check = check_raw(gaps, RAW_PATH)
    print(raw_check.to_string())
    
    # Summary
    if 'status' in raw_check.columns:
        in_raw = (raw_check['status'] == 'IN_RAW').sum()
        not_in_raw = (raw_check['status'] == 'NOT_IN_RAW').sum()
        print(f"\nSUMMARY:")
        print(f"  Gaps in raw data (pipeline issue): {in_raw}")
        print(f"  Gaps NOT in raw data (source issue): {not_in_raw}")
    else:
        print("\n⚠️ Cannot compare to raw — raw data not found.")


if __name__ == '__main__':
    main()