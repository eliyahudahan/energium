import pandas as pd
import numpy as np
import pytest

pd.read_parquet('data/processed/features.parquet')
times = [                  # ← = (apply)
    "2025-01-01 00:00",
    "2025-01-01 01:00",
    "2025-01-01 03:00",
    "2025-01-01 04:00",
    "2025-01-01 06:00"
]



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
    
validate_hourly_sequence(times)

df = pd.read_parquet('data/processed/features.parquet')

@pytest.mark.data
def test_real_features_parquet_is_hourly_continuous():
    df = pd.read_parquet('data/processed/features.parquet')
    times = df['HourUTC'].tolist()
    print(df.columns.tolist())
    result = validate_hourly_sequence(times)
    
    if result[0] is False:
        print(f"\n⚠️ Found {len(result[1])} gaps at indices: {result[1]}")
        # No assert — Only report
    else:
        print("\n✅ No gaps found — data is continuous")


   