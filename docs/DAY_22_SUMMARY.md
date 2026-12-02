## Features Final — Lag Fix Complete

### What
- Created `src/build_final.py` — clean rebuild from `features_v1_1`
- Reindex to full hourly grid (17,376 rows)
- Recompute `lag_*` and `forecast_lag_*` by TIME (not rows)
- Add `is_gap` column (384 rows)

### Tests
- 12/12 tests pass
- `lag_*` — correct
- `forecast_lag_*` — correct

### CV Results
| Version | MAE | Std |
|---|---|---|
| features.parquet | 103.52 | 19.69 |
| features_fixed | 103.12 | 20.02 |
| features_final | 102.84 | 20.34 |

### Conclusion
- Lag fix is correct engineering (12 tests pass)
- MAE improved by 0.68 MWh — but less than Std (20.34)
- **This is noise, not a real improvement**
- The Up-Ramp bias is NOT caused by lag misalignment
- The problem is elsewhere — likely in the forecast itself

### Next Steps
- Deep Dive on `sql_analysis.py` and `walk_forward_cv.py` (tomorrow)
- Compute model bias on Up-Ramp events (142 events)
- Check `is_big_ramp` definition for leakage