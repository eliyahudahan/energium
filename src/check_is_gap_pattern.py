"""
Where are the is_gap=True rows?
- Are they clustered or scattered?
- Do they correlate with time (month, hour, day)?
- Are they contiguous blocks?
"""

import pandas as pd

FEATURES_PATH = 'data/processed/features_final.parquet'
df = pd.read_parquet(FEATURES_PATH)
df = df.sort_values('HourUTC').reset_index(drop=True)

gap = df[df['is_gap'] == True]

print("=== TOTAL ===")
print(f"is_gap=True: {len(gap)} / {len(df)} ({len(gap)/len(df)*100:.2f}%)")

print("\n=== BY MONTH ===")
print(gap['HourUTC'].dt.to_period('M').value_counts().sort_index().to_string())

print("\n=== BY HOUR ===")
print(gap['HourUTC'].dt.hour.value_counts().sort_index().to_string())

print("\n=== CONTIGUOUS BLOCKS ===")
# Find blocks of consecutive is_gap=True
df['gap_block'] = (df['is_gap'] != df['is_gap'].shift()).cumsum()
blocks = df[df['is_gap'] == True].groupby('gap_block').agg(
    start=('HourUTC', 'min'),
    end=('HourUTC', 'max'),
    n=('HourUTC', 'count')
)
print(f"Total blocks: {len(blocks)}")
print(blocks.to_string())

print("\n=== BLOCK SIZE DISTRIBUTION ===")
print(blocks['n'].value_counts().sort_index().to_string())