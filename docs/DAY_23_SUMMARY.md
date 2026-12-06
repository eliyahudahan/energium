## Ablation Test Results (06.12.2026)

| Config | MAE | Std | Wins |
|---|---|---|---|
| Baseline (19) | 102.84 | 20.34 | — |
| Drop forecast_wind_da | 106.40 | 19.21 | 0/12 |
| Drop is_big_ramp | 102.69 | 19.92 | 6/12 |
| Add Seasonality | 102.63 | 19.93 | 5/12 |

### Conclusions
- **forecast_wind_da is CRITICAL**: without it, MAE jumps from 102.84 to 106.40 (0/12 wins)
- **is_big_ramp does NOT help**: dropping it gives 102.69 (6/12 wins) — but 0.15 is noise
- **hour_x_lag24 does NOT help**: 102.63 (5/12 wins) — 0.21 is noise

## Model Bias Analysis — FINAL (06.12.2026)

### 4 Numbers on 242 Up-Ramp Events (2025)
| # | Metric | Value |
|---|---|---|
| 1 | mean(actual - forecast) | +743.56 |
| 2 | mean(predicted_error) | +755.19 |
| 3 | mean(actual - corrected) | -11.63 |
| 4 | MAE before | 771.48 |
| 4 | MAE after | 207.68 |
| 4 | Improvement | 563.79 (73.1%) |

### CORRECT Interpretation
- **The model CORRECTS the bias** — from 743.56 to 11.63 (98% reduction)
- **MAE drops 73%** — from 771.48 to 207.68
- **What remains** is variance (per-hour error), not bias
- **Root cause:** Features do not signal ramp magnitude in advance

## Feature Importance Findings (06.12.2026)

| Rank | Feature | Importance |
|---|---|---|
| 1 | lag_1h | 1134 |
| 2 | forecast_wind_da | 915 |
| 3 | forecast_lag_1h | 778 |
| 4 | ramp_1h | 538 |
| 5 | hour | 455 |
| 18 | is_big_ramp | NOT in top 10 |

### Key Insight
The model REACTS to `lag_1h` (previous production), not PREDICTS Up-Ramp.
This explains why the correction is general (73.9%) and not specific to Up-Ramp (73.1%).
`is_big_ramp` is a dead feature — candidate for removal.

## Pipeline (pipeline.py)

Full end-to-end:
1. Load features_final.parquet
2. Walk-Forward CV (12 months)
3. Assemble corrected = forecast + predicted_error
4. Evaluate overall MAE
5. Evaluate Up-Ramp bias and MAE
6. Evaluate Down-Ramp bias
7. Show feature importance