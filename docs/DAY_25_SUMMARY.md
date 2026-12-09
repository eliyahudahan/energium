## Walk-Forward CV with gap=168

| Config | MAE | Std | Wins |
|---|---|---|---|
| Baseline (19) | 103.76 | 19.93 | — |
| Drop forecast_wind_da | 106.91 | 18.88 | 0/12 |
| Drop is_big_ramp | 103.53 | 19.89 | 9/12 |
| Add Seasonality | 103.67 | 19.93 | 5/12 |

### Key findings
- `forecast_wind_da` is critical (0/12 wins without it)
- `is_big_ramp` may harm performance (9/12 wins without it)
- `hour_x_lag24` does not help (5/12 wins)
- gap=168 increased MAE from 102.84 to 103.76 — expected, prevents leakage