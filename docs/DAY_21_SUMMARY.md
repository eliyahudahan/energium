# DAY_21_SUMMARY — 30.11.2026

## What Was Done

### 1. Gap Investigation
- Created `src/investigate_gaps.py` — finds gaps by time (not index)
- Found 9 gaps in `features.parquet` (1-3 days each)
- Pattern: 4/9 on Friday, 5/9 start at 21:00 — **process issue, not weather**
- Compared `merged.parquet` (17,256 rows) vs `features.parquet` (16,992 rows)
- **264 rows disappeared** between merged → features (lags + dropna + merge)

### 2. Raw Data Investigation
- `data/raw/energinet/` contains JSON files (not parquet/csv)
- `settlement_2024.json` — 8,040 records (Feb-Dec 2024)
- `settlement_2024_01.json` — 744 records (Jan 2024, no overlap)
- `forecast_2024.json` — 26,190 records (3 energy types × 5 horizons)

### 3. Key Discovery: 5 Forecast Horizons Exist
- `ForecastDayAhead` — used in `features.parquet`
- `ForecastIntraday` — NOT used
- `Forecast5Hour` — NOT used
- `Forecast1Hour` — NOT used
- `ForecastCurrent` — NOT used

### 4. Experiment v1.1: Add `forecast_wind_1h`
- Created `src/add_forecast_1h.py` — merges `Forecast1Hour` to features
- Created `features_v1_1.parquet` (16,992 rows, 0 NaN)
- **Leakage check:** 30,111 / 36,269 rows have `TimestampUTC >= HourUTC` — **LEAKAGE**
- `Forecast1Hour` is created AFTER the hour starts — cannot predict same hour

### 5. Experiment Results

| Config | MAE | Note |
|---|---|---|
| Baseline (19) with `forecast_wind_1h` | 101.61 | **LEAKAGE** — not real |
| Baseline (19) with `forecast_wind_1h_lag1` | 103.18 | **No improvement** |
| Drop is_big_ramp | 103.33 | No improvement |
| Add Seasonality | 102.94 | Small improvement (noise) |

**Conclusion:** The 1.91 MAE improvement was **leakage**. `forecast_wind_1h_lag1` does not add value. Revert to baseline.

## Key Findings

### Feature Misalignment (formerly "Leakage")
- `lag_24h` computed on ROW offset, not TIME offset
- At gap indices, `lag_24h` is NOT 24h ago — it's 1-3 days ago
- **Impact:** Model learns incorrect relationship at gap indices
- **Status:** Fixed in `features_fixed.parquet` (reindex + time-based lags)

### Gaps — Root Cause Investigation Needed
- 9 gaps — all start at 21:00/22:00
- 4/9 on Friday
- **Hypothesis:** Merge/dropna issue in pipeline
- **Next step:** Compare to raw `settlement` data to see if hours exist

### Forecast Horizons — 5 Exist, 1 Used
- `ForecastDayAhead` — used
- `Forecast1Hour`, `Forecast5Hour`, `ForecastIntraday`, `ForecastCurrent` — NOT used
- **But:** `Forecast1Hour` has leakage (TimestampUTC after HourUTC)
- **Potential:** `ForecastCurrent` — needs availability check

## Lag Fix Experiment

### What
- Created `src/fix_lags.py` — reindex to full hourly grid (17,376 rows)
- Recompute lags by TIME (shift on full grid) — not by row offset
- Result: `features_fixed.parquet`

### Result
- Before fix: MAE 103.18 (lag by rows)
- After fix:  MAE 103.12 (lag by time)
- Difference: 0.06 MWh — **noise**

### Conclusion
- Lag misalignment was NOT the main issue
- 9 gaps (1-3 days each) were too small to affect 17,000 rows
- Fix is still correct engineering — keep `features_fixed.parquet`
- But do NOT expect MAE improvement from this fix alone

### What This Means
- The Up-Ramp bias is NOT caused by lag misalignment
- The problem is elsewhere — likely in the forecast itself (`DayAhead` underpredicts)
- Next: Deep Dive on `api/main.py` + `Dockerfile` (Tuesday)

## Decisions Made
- ❌ Do NOT use `forecast_wind_1h` (leakage)
- ❌ Do NOT use `forecast_wind_1h_lag1` (no value)
- ✅ Keep baseline (19 features)
- ✅ Keep `features_fixed.parquet` (correct engineering)
- ⏳ Pending: gap root cause + `api/main.py` deep dive

## Commits
- `src/investigate_gaps.py` — gap investigation
- `src/add_forecast_1h.py` — forecast 1h experiment
- `src/fix_lags.py` — reindex + time-based lags
- `features_v1_1.parquet` — experiment data
- `features_fixed.parquet` — fixed lags

## Tomorrow (Tuesday 01.12)
- Deep Dive on `api/main.py` + `Dockerfile`
- Docker build + run locally
- Test `/predict` with valid and invalid input