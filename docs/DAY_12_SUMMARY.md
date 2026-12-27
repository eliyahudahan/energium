# Energium — Project Summary

**Status:** ✅ Completed — Deployed Demo (Historical Data)
**Live API:** https://energium-api.fly.dev/
**Swagger UI:** https://energium-api.fly.dev/docs
**Dashboard:** https://energium-gjycdxdjrzifbxjk6jt4zo.streamlit.app/
**LinkedIn Post:** https://lnkd.in/p/dYr6e435
**Repo:** https://github.com/eliyahudahan/energium

---

## 1. Problem
Can ML systematically correct Energinet's official day-ahead wind forecast in Denmark?
The task is not to predict wind from scratch — it is **residual learning**: predict the error (`actual − forecast`) and correct: `forecast + predicted_error`.

## 2. Data & Validation
- **Data:** 17,376 hourly records (2024–2026). 384 empty rows (`is_gap = True`) excluded.
- **GT:** ProductionConsumptionSettlement (verified hourly wind generation, MWh).
- **Baseline:** ForecastDayAhead (Energinet's official D-1 forecast).
- **Splits:** Train (2024-02 → 2025-06) · Validation (2025-07 → 2025-12) · Locked Test (Jan 2026, 743 hours).

## 3. Methodology
- **Model:** LightGBM (20 features: lags, ramps, calendar, official forecast).
- **Validation:** Walk-Forward CV with `gap=168` (conservative guard around `lag_168h`).
- **Leakage fix:** rolling/diff features were computed without `.shift(1)`, leaking the current hour (70–80 MWh fake improvement). Fixed via `actual.shift(1)`.
- **Threshold:** Anomaly threshold `2×MAE` computed on validation (102.46 MWh → 204.92 MWh), not test.

## 4. Results (Locked Test Set — Jan 2026, 743 hours)
| Metric | Value |
|---|---|
| Energinet MAE | 645.24 MWh |
| Persistence t-1 MAE | 119.89 MWh |
| LSTM challenger MAE | 181.33 MWh |
| **LightGBM final MAE** | **102.85 MWh** |
| **Skill vs Energinet** | **84.06% lower error** |
| Anomalies (2×val MAE) | 95 hours |
| Up-Ramp bias (n=242) | +760.23 → +9.77 MWh (MAE 788.42 → 161.92) |
| Ljung-Box on residuals | p < 0.0001 (serial correlation documented; gap=168 protects) |

## 5. Deployment
- **API:** FastAPI (Docker) on Fly.io (`energium-api.fly.dev`), `/` health, `/predict`.
- **Docs:** Swagger UI (`/docs`).
- **Dashboard:** Streamlit Cloud (`dashboard.py`) — ACF/PACF, 4 error cuts, feature importance.
- **CI/CD:** GitHub Actions (`Fly Deploy`) — 6 consecutive green runs (~1 min each).
- **Reproducibility:** `src/build_features.py` (train) → `src/check_mae.py` (verify MAE=102.85).

## 6. Key Limitations
- DK1 only (DK2 out of scope).
- Distribution drift +61% in mean wind generation (train → Jan 2026 test).
- Residual serial correlation remains (Ljung-Box p < 0.0001) — `gap=168` is protective, not a cure.
- Curtailment removed before training (per Jørgensen et al. 2025).
- Deployed as free-tier demo on historical data — not a production system.

## 7. Lessons Learned
1. Leakage can look like success — always verify what features actually use.
2. Locked test set is sacred — Jan 2026 stayed untouched until final eval.
3. Document limitations openly (Ljung-Box, drift, scope) — credibility beats hype.
4. Deployed demo ≠ production — state the distinction clearly.

## 8. References
- Jørgensen, B.S., Møller, J.K., Nystrup, P., Madsen, H. (2025). *Sequential methods for error correction of probabilistic wind power forecasts.* Expert Systems with Applications, 284, 127872. DOI: 10.1016/j.eswa.2025.127872
- Bergmeir, C., Hyndman, R.J., Koo, B. (2018). *A note on the validity of cross-validation for evaluating autoregressive time series prediction.* Computational Statistics & Data Analysis, 120, 70–83.

---
Author: Eliyahu Dahan · GitHub: @eliyahudahan · LinkedIn: eliyahu-dahan-684b22294