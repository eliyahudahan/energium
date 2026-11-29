# DAY_20_SUMMARY — 29.11.2026

## What Was Done
- ✅ Wrote `validate_hourly_sequence` from memory (no AI)
- ✅ Fixed 6 syntax bugs (indentation, `elif`, `Timedelta` comparison)
- ✅ Added `test_real_features_parquet_is_hourly_continuous` with `@pytest.mark.data`
- ✅ Created `pytest.ini` to register `data` marker
- ✅ Verified `HourUTC` dtype is `datetime64[us]`
- ✅ Committed & pushed to GitHub (2 commits)

## 🚨 Feature Leakage Found — lag_24h

### What
- 9 gaps in features.parquet (1-3 days each)
- `lag_24h` is computed on ROW offset (24 rows back), not TIME offset (24h back)
- At gap indices, `lag_24h` does NOT represent 24h ago — it represents 1-3 days ago

### Evidence
- Index 1559: expected 2024-04-14 22:00, no row exists
- Index 2663: expected 2024-06-01 22:00, no row exists
- Index 6672: expected 2024-11-16 23:00, no row exists
- Index 9072: expected 2025-02-26 23:00, no row exists
- Index 10055: expected 2025-04-09 22:00, no row exists
- Index 13439: expected 2025-08-29 22:00, no row exists
- Index 13991: expected 2025-09-23 22:00, no row exists
- Index 15072: expected 2025-11-08 23:00, no row exists
- Index 15360: expected 2025-11-23 23:00, no row exists

### Impact
- Model learns incorrect relationship at gap indices
- May contribute to Up-Ramp under-prediction
- Affects lag_24h, lag_48h, lag_168h, mean_24h, std_24h

### Next Steps
- Investigate in walk_forward_cv.py how lags are computed
- Decide: fix computation OR drop gap rows
- Do NOT interpolate (would contaminate data)

## Tomorrow (Monday 30.11)
- Deep Dive on api/main.py + Dockerfile
- Docker build + run locally
- Test /predict with valid and invalid input