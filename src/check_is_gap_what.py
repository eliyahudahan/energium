"""
What makes is_gap=True different?
Compare columns between is_gap=True and is_gap=False.
"""

import pandas as pd

FEATURES_PATH = 'data/processed/features_final.parquet'

df = pd.read_parquet(FEATURES_PATH)

print("=== COLUMNS ===")
print(df.columns.tolist())

print("\n=== NaN COUNTS: is_gap=True vs False ===")
gap = df[df['is_gap'] == True]
nogap = df[df['is_gap'] == False]

nan_gap = gap.isna().sum()
nan_nogap = nogap.isna().sum()

comparison = pd.DataFrame({
    'nan_is_gap_True': nan_gap,
    'nan_is_gap_False': nan_nogap,
})
comparison['diff'] = comparison['nan_is_gap_True'] - comparison['nan_is_gap_False']
print(comparison[comparison['diff'] != 0].to_string())

print("\n=== SAMPLE is_gap=True ROWS (all columns) ===")
print(gap.head(5).to_string())

print("\n=== SAMPLE is_gap=False ROWS (all columns) ===")
print(nogap.head(5).to_string())

print("\n=== VALUE COUNTS: is_gap=True ===")
for col in df.columns:
    if col == 'is_gap':
        continue
    if df[col].dtype == 'bool' or df[col].nunique() < 10:
        print(f"\n{col}:")
        print(gap[col].value_counts(dropna=False).head(10))

print("\n=== MEAN COMPARISON: is_gap=True vs False ===")
numeric_cols = df.select_dtypes(include='number').columns.tolist()
for col in numeric_cols:
    if col == 'is_gap':
        continue
    m_gap = gap[col].mean()
    m_nogap = nogap[col].mean()
    if pd.notna(m_gap) and pd.notna(m_nogap):
        diff_pct = ((m_gap - m_nogap) / m_nogap * 100) if m_nogap != 0 else float('nan')
        print(f"{col}: gap={m_gap:.2f}, nogap={m_nogap:.2f}, diff={diff_pct:+.1f}%")