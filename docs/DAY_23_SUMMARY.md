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
- **The model COPIES forecast bias on Up-Ramp** (predicted +755.19 vs actual +743.56)
- **The model PARTIALLY corrects Down-Ramp** (predicted -59.37 vs actual -126.50)