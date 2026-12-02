"""
Add is_gap column to features_fixed.parquet
- 384 rows were created by reindex (NaN in PriceArea)
- Mark them as is_gap=True
- Assert there are exactly 384
"""

import pandas as pd

def add_is_gap(df: pd.DataFrame) -> pd.DataFrame:
    df['is_gap'] = df['PriceArea'].isna()
    return df

def main():
    print("Loading features_fixed.parquet...")
    df = pd.read_parquet('data/processed/features_fixed.parquet')
    print(f"Total rows: {len(df)}")
    
    df = add_is_gap(df)
    gap_count = df['is_gap'].sum()
    print(f"Gap rows: {gap_count}")
    
    assert gap_count == 384, f"Expected 384 gaps, got {gap_count}"
    print("✅ Assert passed: 384 gaps")
    
    df.to_parquet('data/processed/features_fixed.parquet', index=False)
    print("Saved.")

if __name__ == '__main__':
    main()