"""
Diagnose is_gap vs count_gaps.
- count_gaps: checks diff != 1 hour
- is_gap: flag in features_final.parquet
Goal: explain why count_gaps = 0 but is_gap = 384.
"""

import pandas as pd

FEATURES_PATH = 'data/processed/features_final.parquet'

df = pd.read_parquet(FEATURES_PATH)
df = df.sort_values('HourUTC').reset_index(drop=True)

print("=== BASIC ===")
print(f"rows: {len(df)}")
print(f"is_gap sum: {df['is_gap'].sum()}")
print(f"is_gap dtype: {df['is_gap'].dtype}")
print(f"is_gap unique: {df['is_gap'].unique()}")
print(f"is_gap NaN: {df['is_gap'].isna().sum()}")

print("\n=== TIME DIFFS ===")
diffs = df['HourUTC'].diff()
print(f"diff value counts (top 10):")
print(diffs.value_counts().head(10))
print(f"non-1h diffs: {(diffs != pd.Timedelta(hours=1)).sum() - 1}")  # -1 for first NaN
print(f"zero diffs (duplicates): {(diffs == pd.Timedelta(0)).sum()}")

print("\n=== IS_GAP vs DIFF ===")
df['diff'] = diffs
df['diff_not_1h'] = (diffs != pd.Timedelta(hours=1)) & diffs.notna()
df['diff_gt_1h'] = diffs > pd.Timedelta(hours=1)

print(f"is_gap=1 and diff_not_1h: {((df['is_gap'] == 1) & df['diff_not_1h']).sum()}")
print(f"is_gap=1 and diff_gt_1h: {((df['is_gap'] == 1) & df['diff_gt_1h']).sum()}")
print(f"is_gap=1 and diff==1h: {((df['is_gap'] == 1) & (diffs == pd.Timedelta(hours=1))).sum()}")
print(f"is_gap=0 and diff_not_1h: {((df['is_gap'] == 0) & df['diff_not_1h']).sum()}")

print("\n=== SAMPLE is_gap=1 ROWS ===")
print(df[df['is_gap'] == 1][['HourUTC', 'diff', 'is_gap']].head(20).to_string())

print("\n=== SAMPLE diff_not_1h ROWS ===")
print(df[df['diff_not_1h']][['HourUTC', 'diff', 'is_gap']].head(20).to_string())

print("\n=== IS_GAP=1 BUT DIFF==1h (first 10) ===")
weird = df[(df['is_gap'] == 1) & (diffs == pd.Timedelta(hours=1))]
print(weird[['HourUTC', 'diff', 'is_gap']].head(10).to_string())

print("\n=== CONTEXT AROUND FIRST is_gap=1 ===")
first_idx = df[df['is_gap'] == 1].index[0] if (df['is_gap'] == 1).any() else None
if first_idx is not None:
    print(df.loc[max(0, first_idx-3):first_idx+3, ['HourUTC', 'diff', 'is_gap']].to_string())