"""
Analysis queries for Energium project.
- Run on features_final.parquet (corrected lags, is_gap)
- error = actual_wind_mwh - forecast_wind_da (defined in build_features.py)
"""

import duckdb
import pandas as pd
FEATURES_PATH = 'data/processed/features_final.parquet'

# 1. Monthly error by ramp flag
query_monthly = f"""
SELECT 
    MONTH(HourUTC) AS month,
    is_big_ramp,
    COUNT(*) AS total_hours,
    ROUND(AVG(ABS(error)), 2) AS mae,
    ROUND(AVG(error), 2) AS bias
FROM '{FEATURES_PATH}'
WHERE YEAR(HourUTC) = 2025
GROUP BY MONTH(HourUTC), is_big_ramp
ORDER BY month ASC, is_big_ramp ASC;
"""

result_monthly = duckdb.sql(query_monthly).df()
print("--- Monthly Error by Wind Ramp (2025) ---")
print(result_monthly.to_string(index=False))

# 2. Hourly error and bias
query_hour = f"""
SELECT 
    HOUR(HourUTC) AS hour,
    COUNT(*) AS total_hours,
    ROUND(AVG(ABS(error)), 2) AS mae,
    ROUND(AVG(error), 2) AS bias
FROM '{FEATURES_PATH}'
WHERE YEAR(HourUTC) = 2025
GROUP BY HOUR(HourUTC)
ORDER BY mae DESC;
"""

result_hour = duckdb.sql(query_hour).df()
print("\n--- Hourly Forecast Error & Bias (2025) ---")
print(result_hour.to_string(index=False))

# 3. Error by ramp direction
query_ramp = f"""
SELECT 
    CASE 
        WHEN ramp_1h > 0 THEN 'Sharp Rise (Up-Ramp)'
        WHEN ramp_1h < 0 THEN 'Sharp Drop (Down-Ramp)'
        ELSE 'Flat'
    END AS ramp_direction,
    COUNT(*) AS total_hours,
    ROUND(AVG(ABS(error)), 2) AS mae,
    ROUND(AVG(error), 2) AS bias
FROM '{FEATURES_PATH}'
WHERE YEAR(HourUTC) = 2025 AND is_big_ramp = 1
GROUP BY ramp_direction
ORDER BY mae DESC;
"""

result_ramp = duckdb.sql(query_ramp).df()
print("\n--- Forecast Error by Ramp Direction (2025) ---")
print(result_ramp.to_string(index=False))



def count_gaps(times):
    times = pd.to_datetime(times)
    count = 0
    for i in range(1, len(times)):
        diff = times[i] - times[i-1]
        if diff != pd.Timedelta(hours=1):
            count += 1
    return count

df = pd.read_parquet(FEATURES_PATH)
times = df['HourUTC'].tolist()
print(count_gaps(times))