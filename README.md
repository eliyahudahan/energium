# 🌿 Energium — Denmark Wind Generation Forecast Correction

**Status:** ✅ Completed — Live demo deployed (FastAPI + Swagger + Streamlit + CI/CD) + Blog post published
**Portfolio project — live demo deployment (free-tier) on historical data; not a production system.**

**Live API:** https://energium-api.fly.dev/
**Swagger UI:** https://energium-api.fly.dev/docs
**Dashboard:** https://energium-gjycdxdjrzifbxjk6jt4zo.streamlit.app/
**LinkedIn Post:** https://lnkd.in/p/dYr6e435
**CI/CD:** GitHub Actions (`Fly Deploy`) — passing (56 s)

> **Note on day labels:** `docs/DAY_*.md` filenames use **working-session numbering** (milestone order), not consecutive calendar days. Development included breaks; numbers indicate sequence of milestones, not elapsed time. Sections below are grouped by **Phase**.

---

## Problem

Can machine learning systematically improve on Denmark's official day-ahead wind power forecast?

Energinet — Denmark's transmission system operator — publishes an official day-ahead wind power forecast. This project tests whether an ML model can correct that forecast using weather observations available **before** the forecast is issued.

The task is **not** to predict wind generation from scratch. The task is to predict the **error** in Energinet's forecast and correct it.

## Ground Truth

**ProductionConsumptionSettlement** — settlement-based hourly wind generation (MWh).

| Field | Value |
|---|---|
| Source | Energinet Data Service |
| Earliest data | 2020-01-01 |
| Resolution | Hourly |
| Unit | MWh |
| Status | Verified, complete |

Wind is computed from four settlement fields:
`Wind_DK1_MWh = OffshoreWindGe100MW_MWh + OffshoreWindLt100MW_MWh + OnshoreWindGe50kW_MWh + OnshoreWindLt50kW_MWh`

## Baseline

**ForecastDayAhead** — Energinet's official day-ahead wind forecast.

| Field | Value |
|---|---|
| Source | Energinet Data Service (Forecasts_Hour) |
| Earliest data | 2020-01-01 |
| Resolution | Hourly |
| Unit | MWh |

**Forecast origin caveat:** `ForecastDayAhead` is a D-1 forecast (issued ~12–36 hours before the target hour). `actual_wind_mwh` is the realized generation at that hour. `lag_1h` / `ramp_1h` are available at `t-1`. **Model horizon: 1 hour (`t-1` → `t`), given the D-1 forecast.**

## Method

**Residual learning** — the model predicts `error = actual − forecast`, and the final prediction is `forecast + predicted_error`.

Input: [weather features, time features, lag features, official forecast, ramp indicators]
Output: predicted_error
Final: forecast + predicted_error

## Models

| Model | Role |
|---|---|
| LSTM | Challenger |
| **LightGBM** | **Primary — winner** |

Both use the same information set and the same evaluation metrics.

## Results (Test Set — January 2026, untouched)

| Model | MAE (MWh) | Skill vs Energinet |
|---|---|---|
| Energinet forecast | **645.24** | — |
| Persistence t-1 | 119.89 | +81.4% |
| LSTM | 181.33 | +71.9% |
| **LightGBM (final, 20 features, canonical process)** | **102.85** | **+84.06%** 🏆 |

**Winner: LightGBM (MAE = 102.85, Skill = +84.06%).**

**Correction (2026-11-03):** The Energinet MAE on the January 2026 test set is 645.24 MWh, not 637.97 as previously stated. The earlier figure was a computation error (different dataset slice). All Skill scores have been recalculated. The corrected Skill is 84.06%.

**Reproducibility note:** The canonical training script is `src/build_features.py`.
It produces MAE = 102.85. The verifier is `src/check_mae.py` — it loads the saved model and asserts
MAE = 102.85. Earlier exploratory runs with different hyperparameters produced 93.42 and 101.25; these are not the canonical result. The difference is due to `max_depth` (limited to 6 in the older script) and `callbacks` configuration, not feature changes.

## Final Feature Set (20 features)

`forecast_wind_da`, `lag_1h`, `lag_2h`, `lag_3h`, `lag_6h`, `lag_12h`, `lag_24h`, `lag_48h`, `lag_168h`, `ramp_1h`, `hour`, `day_of_week`, `month`, `is_weekend`, `forecast_lag_1h`, `forecast_lag_2h`, `forecast_lag_24h`, `is_big_ramp`, `is_moderate_ramp`, `forecast_wind_1h_lag1`.

**Definitions:**
- `is_big_ramp = (|ramp_1h| > 500)` — extreme wind change.
- `is_moderate_ramp = (0 < ramp_1h ≤ 200)` — moderate upward wind change.

## Live API & Deployment (Fly.io)

- **Host:** `energium-api` — region `fra` (Frankfurt).
- **Endpoints:**
  - `GET /` — health check: `{"status":"ok","model":"LightGBM","n_features":20,"best_iteration":297,"note":"no bias correction — see README for validation MAE"}`
  - `POST /predict` — returns `original_forecast`, `predicted_error`, `corrected_forecast`, `bias_applied`
  - `GET /docs` — Swagger UI (OAS 3.1)
- **Verified live:** `POST /predict` returns e.g. `corrected_forecast: 2504.25` on test payload.
- **Deploy config (`fly.toml`):**
  - `dockerfile = 'api/Dockerfile'`
  - `internal_port = 8000`
  - `auto_stop_machines = 'off'`
  - `min_machines_running = 1`
- **Scale:** 1 machine (`fly scale count 1`) — free-tier quota.
- **Docker image:** 183 MB deployed (920 MB full local build, 215 MB compressed).
- **Base:** `python:3.12-slim` + `libgomp1`.
- **`.dockerignore`:** excludes `venv/` (3.2 GB), `data/`, `notebooks/`, `docs/`, `tests/` — build context 3.3 GB → 786 KB.
- **CI/CD:** GitHub Actions (`Fly Deploy`) — uses secret `FLY_API_TOKEN`; latest run 56 s, success.

## Live Dashboard (Streamlit Cloud)

- **URL:** https://energium-gjycdxdjrzifbxjk6jt4zo.streamlit.app/
- **File:** `dashboard.py`
- **Runtime:** Python 3.12 (explicitly set on Streamlit Cloud — 3.14 caused dependency failures).
- **Requirements:** `requirements.txt` (root) = lightweight (8 packages: streamlit, pandas, plotly, statsmodels, matplotlib, pyarrow, lightgbm, scikit-learn). Heavy dev deps moved to `requirements-dev.txt`. **API uses `api/requirements.txt` — unaffected.**
- **Content:** 3 questions, MAE comparison, anomalies, ACF/PACF, daily MAE, 4 cuts, feature importance.

## Error Analysis & Insights

**By hour:** The model misses most around 22:00 (MAE = 156 MWh). This likely reflects transitional or low-wind hours.

**By day:** Friday shows the highest MAE (109 MWh), but caution is needed — January has only ~4 of each weekday.

**By production:** MAE rises with production — from 55 MWh at low output to 118 MWh at high output. The model misses more when wind is strong.

**By ramp:** The hypothesis that the model struggles during ramp events was tested. `is_big_ramp` has only 5 hours in the test set — too few for a reliable conclusion. Using the continuous `ramp_1h` (743 hours), MAE does not rise with ramp intensity. The model is stable across ramp levels.

**By region:** All data is DK1. DK2 is out of scope. This is a documented limitation.

## ACF Analysis (Full Series vs Test)

| Lag | Full series (n=16,992) | Test only (n=743) |
|---|---|---|
| 1 | 0.108 | 0.219 |
| 2 | 0.054 | 0.130 |
| 3 | — | 0.107 |
| 24 | 0.062 | — |
| 48 | 0.048 | — |
| 168 | 0.018 | — |

**Interpretation:** The residual ACF is **weak** across all lags. Lag-24 = 0.062 (daily seasonality) and lag-168 = 0.018 (weekly seasonality) are statistically significant given the large sample, but **practically small** (≈6% and ≈2% of variance). This does **not** justify a full seasonal model — at most, a single `hour × lag_24` interaction feature.

**Critical:** The test ACF lag-1 (0.219) is **2× the full-series value** (0.108). January 2026 is not representative of the full period — it has stronger short-term correlation. This explains why test MAE (102.85) differs from validation MAE (102.46). Any seasonal feature must be validated on walk-forward CV, not on the test set alone.

## Ljung-Box Test (Test Residuals)

| Lag | LB statistic | p-value |
|---|---|---|
| 1 | 56.73 | < 0.0001 |
| 24 | 328.03 | < 0.0001 |
| 168 | 504.95 | < 0.0001 |

**Interpretation:** Ljung-Box rejects white noise at all tested lags — residuals show serial correlation (magnitudes weak but statistically significant given n=743). Per Bergmeir et al. (2018), standard k-fold CV would not be valid in this situation; this project uses **Walk-Forward CV with `gap=168`**, which is a more conservative setup and protects against leakage. We therefore report **“gap=168 protects”** — not “CV validated by Ljung-Box.”

## Threshold Selection (Validation vs Test)

The anomaly threshold (`2 × MAE`) is computed on **validation** (2025-07 to 2025-12), not on test.
- Validation MAE: **102.46 MWh** → Threshold: **204.92 MWh** → **95 anomalies** in the test set.
- Using the test set to compute the threshold would yield 96 anomalies — this is threshold leakage (selecting a threshold on the same data you measure). The validation-based threshold (82) is the honest number.

## Distribution Drift (Train → January 2026 Test)

KS test between train (`2024-02` to `2025-06`) and test (`January 2026`) highlights significant wind generation drift and seasonal variation:

| Feature | KS (vs All Train) | KS (vs Train Jan) | p-value | Train mean | Test mean | Change |
|---|---|---|---|---|---|---|
| `lag_1h` | 0.298 | 0.171 | < 0.001 | 1612 MWh | 2602 MWh | +61% |
| `forecast_wind_da` | 0.294 | 0.177 | < 0.001 | 1373 MWh | 2003 MWh | +46% |
| `lag_24h` | 0.283 | 0.136 | < 0.001 | 1614 MWh | 2534 MWh | +57% |
| `lag_168h` | 0.186 | 0.092 | 0.003 | 1629 MWh | 2211 MWh | +36% |

**Interpretation:** January 2026 showed a 61.4% increase in mean wind generation over the training average. Comparing against historical January data cuts the KS statistic by ~43%, indicating that winter seasonality accounts for part of the shift, while structural capacity or higher wind regimes explain the rest. Test MAE remained resilient at **102.85 MWh**.

**Implication:** Model performance may degrade during persistent high-wind regimes due to the lower-wind training set. This is tracked automatically via `src/check_mae.py`.

## Leakage Fix (Critical)

During development, we found and fixed data leakage in rolling and ramp features. The original features used `.rolling()` and `.diff()` **without** `.shift(1)`, which included the current hour (the target).

**Impact:** 70–80 MWh of fake improvement.

| Model | Before fix (leakage) | After fix (correct) | Δ |
|---|---|---|---|
| LSTM | 103.79 | 181.33 | +77.54 |
| LightGBM | 29.68 | 100.21 | +70.53 |

**Fix:** `actual.shift(1)` before rolling/diff.

**Post-fix rolling check:** Rolling features (`mean_3h`, `std_3h`, `mean_6h`, `std_6h`, `mean_24h`, `std_24h`) were re-evaluated after the fix. Adding them changed MAE from 94.06 to 93.94 — a difference of 0.12 MWh, within noise. They were **removed** from the final feature set due to unclear semantics (computed on raw vs. cleaned data) and negligible contribution.

## Top Features (LightGBM, final)

| Rank | Feature | Importance |
|---|---|---|
| 1 | lag_1h | 1,272 |
| 2 | forecast_wind_da | 1,117 |
| 3 | forecast_lag_1h | 797 |
| 4 | ramp_1h | 732 |
| 5 | lag_168h | 507 |
| 10 | forecast_wind_1h_lag1 | 361 |
| 18 | is_big_ramp | NOT in top 10 |

**Note:** `is_big_ramp` ranks 18/20 — very low gain importance. In walk-forward CV (see below), removing it slightly degraded performance (mean MAE 103.52 → 103.59). **Decision: keep it.** Removing a feature that is not harming the model adds noise, not signal.

## Up-Ramp Verification (2026-12-15)

Verified on `features_final.parquet` with `is_gap == 0`:

| Metric | Value |
|---|---|
| Up-Ramp events | **242** |
| Forecast bias | **+760.23 MWh** |
| MAE before | **788.42 MWh** |
| MAE after | **161.92 MWh** |
| Improvement | **626.50 MWh (79.5%)** |
| Corrected bias | **+9.77 MWh** |

**Script:** `src/check_upramp.py` — proof file, kept in repo.

## EDA Findings (notebooks/01_eda.ipynb)

- **No missing values, no duplicates.** The dataset is clean.
- **Wind distribution is right-skewed** (mean 1671 > median 1435). MAE is the appropriate metric.
- **Energinet has a positive bias of +255 MWh.** The official forecast under-predicts wind. The model's job is to learn and correct this bias.
- **Offshore vs Onshore:** Offshore forecast alone (1115.90 MAE) and onshore alone (830.20 MAE) are far worse than the combined forecast (397.05 MAE). The residual model (102.85) is 4x better than the combined baseline.
- **Curtailment:** 0 hours in the dataset. The column exists but is empty — not used as a feature.
- **Temporal split:** train (2024-02 to 2025-06), validation (2025-07 to 2025-12), test (2026-01). No overlap, no temporal leakage.

## Metrics

**Primary:** MAE, Skill Score vs Energinet (`1 − MAE_model / MAE_Energinet`)
**Secondary:** RMSE, Bias / Mean Error, nMAE
**Statistical (Day 9):** Diebold–Mariano test vs Energinet baseline

## Data Sources

| Source | Dataset | License |
|---|---|---|
| Energinet Data Service | ProductionConsumptionSettlement, Forecasts_Hour, ElectricityProdex5MinRealtime | CC0 |
| DMI Open Data | metObs observations | CC BY 4.0 |

## Scope

- **Region:** DK1 (Jutland + Fyn). **DK2: deferred** — no DK2 rows in current dataset.
- **Training period:** 2024-01 → 2025-06
- **Validation period:** 2025-07 → 2025-12
- **Test period:** January 2026 — locked, one-shot

## Leakage Controls

| Control | Implementation |
|---|---|
| Test set locked | January 2026 — never touched until Day 8 |
| Forecast origin | ForecastDayAhead value used as-is; timestamp documented as caveat |
| DMI features | Only lagged observations (t-1h, t-2h, ...) |
| Settlement GT | Never mixed with realtime for training |
| Curtailment | Filtered before training (countertrade > 1700 MW, spot price < 0, 4h padding) |
| Rolling features | Computed on `shift(1)` only; removed from final set (see Leakage Fix) |
| Anomaly threshold | Computed on validation, not test (see Threshold Selection) |
| Train/serve parity | Shared feature logic; 20 features; verified by checks |

## Literature Prior

Jørgensen, B.S., Møller, J.K., Nystrup, P., Madsen, H. (2025). *Sequential methods for error correction of probabilistic wind power forecasts.* Expert Systems with Applications, Vol. 284, Article 127872.
DOI: 10.1016/j.eswa.2025.127872

Bergmeir, C., Hyndman, R.J., Koo, B. (2018). *A note on the validity of cross-validation for evaluating autoregressive time series prediction.* Computational Statistics & Data Analysis.

**Relevance:** Peer-reviewed, Denmark-specific, LSTM-based forecast correction. Achieved up to 40% MAE improvement.

**Difference from this project:** Jørgensen uses 51 ECMWF ensembles; this project uses a single official forecast from Energinet. Jørgensen provides precedent for LSTM-based correction — not a direct replication.

**Acknowledgments:** Grateful to Dr. Jørgensen for his response to my questions and for making the `nabqr` package open source.

## Documentation

The development log is organized **by phases** (what a reviewer looks for) and maps to the original **working-session day files** in `docs/`.

### Phase 1 — Data & EDA
| File | Content | Status |
|---|---|---|
| docs/DAY_1_FEASIBILITY.md | Feasibility Gate — data sources verified | ✅ |
| docs/DAY_2_PIPELINE.md | Data pipeline (`merged.parquet`) | ✅ |
| docs/DAY_3B_FEATURES.md | Feature engineering (`features.parquet` — 16,992 rows) | ✅ |
| notebooks/01_eda.ipynb | EDA — 10 data checks | ✅ |

### Phase 2 — Modeling
| File | Content | Status |
|---|---|---|
| docs/DAY_4_BASELINES.md | Baseline models | ✅ |
| docs/DAY_5_LSTM.md | LSTM training (MAE 181.33) | ✅ |
| docs/DAY_6_LIGHTGBM.md | LightGBM training + leakage fix | ✅ |
| docs/DAY_7_DECISION.md | Model decision — LightGBM wins | ✅ |

### Phase 3 — Evaluation & Robustness
| File | Content | Status |
|---|---|---|
| docs/DAY_8_FINAL_EVAL.md | Final test evaluation (MAE 102.85) | ✅ |
| docs/DAY_9_ROBUSTNESS.md | Robustness + error analysis + DM test + drift | ✅ |
| src/check_upramp.py | Up-Ramp verification — 242 events | ✅ |
| src/check_ljungbox.py | Ljung-Box — p < 0.0001 at lags 1/24/168 | ✅ |
| src/check_is_gap.py | `is_gap` diagnosis — 384 empty rows | ✅ |
| src/sql_analysis.py | Error analysis by month / hour / ramp | ✅ |

### Phase 4 — Production (API + Docker)
| File | Content | Status |
|---|---|---|
| api/main.py | FastAPI — `/` health, `/predict` | ✅ |
| api/Dockerfile | Docker — `python:3.12-slim` + `libgomp1` | ✅ |
| api/requirements.txt | API dependencies only | ✅ |
| src/pipeline.py | End-to-end pipeline verification | ✅ |
| src/check_mae.py | Verifier — asserts MAE = 102.85 | ✅ |

### Phase 5 — Deployment & CI/CD
| File | Content | Status |
|---|---|---|
| fly.toml | Fly.io config — `auto_stop = 'off'`, `min_machines_running = 1` | ✅ |
| .github/workflows/deploy.yml | GitHub Actions — `Fly Deploy` (56 s, passing) | ✅ |
| .dockerignore | Build context 3.3 GB → 786 KB | ✅ |
| docs/DAY_28_29_SUMMARY.md | Deploy + CI/CD + Streamlit live summary | ✅ |

### Phase 6 — Dashboard (Streamlit)
| File | Content | Status |
|---|---|---|
| dashboard.py | Streamlit — ACF/PACF, cuts, feature importance | ✅ |
| requirements.txt | Lightweight — 8 packages (Streamlit Cloud) | ✅ |
| requirements-dev.txt | Full dev env (heavy) | ✅ |

### Summary & Publication
| File / Link | Content | Status |
|---|---|---|
| docs/DAY_12_SUMMARY.md | Project summary | ✅ |
| LinkedIn post | Project announcement — https://lnkd.in/p/dYr6e435 | ✅ |

## Status

### Phase 1 — Data & EDA ✅
- ✅ Day 1: Feasibility Gate passed
- ✅ Day 2: Pipeline (`merged.parquet`)
- ✅ Day 3b: Features (`features.parquet` — 16,992 rows)
- ✅ EDA: `notebooks/01_eda.ipynb` — 10 data checks

### Phase 2 — Modeling ✅
- ✅ Day 4: Baselines
- ✅ Day 5: LSTM (MAE 181.33)
- ✅ Day 6: LightGBM (MAE 100.21) + Leakage fix
- ✅ Day 7: Decision — LightGBM wins

### Phase 3 — Evaluation & Robustness ✅
- ✅ Day 8: Final Test Eval (MAE 102.85)
- ✅ Day 9: Robustness + Error Analysis + DM test + Drift analysis
- ✅ Day 13: Leakage fix — gap=168 + features_final + 20 features (MAE 97.29 → 102.85)
- ✅ Day 14: Up-Ramp verification — 242 events, bias +760.23 → +9.77 (`check_upramp.py`)
- ✅ Ljung-Box — p < 0.0001 at lags 1/24/168 (serial correlation; `gap=168` protects)
- ✅ `is_gap` — 384 empty rows (9 blocks of 24–72h) — excluded

### Phase 4 — Production (API + Docker) ✅
- ✅ Day 10: Dashboard (Streamlit, local) — graphs, ACF, cuts, threshold on val
- ✅ Day 11: Production (FastAPI) — bias correction removed after validation
- ✅ Day 11b: Docker build + run verified (energium-api, 920 MB full local build)
- ✅ Day 12: Pipeline verification (`src/pipeline.py`) — end-to-end

### Phase 5 — Deployment & CI/CD ✅
- ✅ Day 28: Fly.io deployment — LIVE (`https://energium-api.fly.dev/`)
- ✅ Day 28: `/predict` verified live (corrected_forecast 2504.25)
- ✅ Day 28: `.dockerignore` — build context 3.3 GB → 786 KB
- ✅ Day 28: `is_gap` diagnosis — 384 empty rows
- ✅ Day 28: Ljung-Box — p < 0.0001
- ✅ Day 28: `summarize_gaps` utility (7 keys)
- ✅ Day 29: `fly.toml` — `auto_stop = 'off'`, `min_machines_running = 1`
- ✅ Day 29: `fly scale count 1` — 1 machine
- ✅ Day 29: GitHub Actions CI/CD — passing (56 s)
- ✅ Day 29: `FLY_API_TOKEN` secret configured
- ✅ Day 29: Swagger UI verified in browser

### Phase 6 — Dashboard (Streamlit Cloud) ✅
- ✅ Day 29: `features_final.parquet` + `lgbm_model.pkl` added to GitHub
- ✅ Day 29: `requirements.txt` lightweight; heavy deps → `requirements-dev.txt`
- ✅ Day 29: Streamlit Cloud — LIVE (`https://energium-gjycdxdjrzifbxjk6jt4zo.streamlit.app/`)
- ✅ Day 29: Streamlit Python 3.12 (fixed from 3.14)
- ✅ Day 12b: Blog post — published: https://lnkd.in/p/dYr6e435

## Limitations

- **Distribution drift (2024-2025 → 2026):** Mean wind generation shifted +61.4% between training and test. See Distribution Drift section above.
- **Curtailment is removed from training data (intentional).** Per Jørgensen et al. (2025), curtailment hours are filtered out before training because they reflect operator decisions, not wind availability. The model therefore cannot predict curtailment — this is by design, not a data quality issue. `src/apply_curtailment_filter.py` documents the exact filter. Predicting curtailment would require a separate model and a separate dataset.
- **DK2 out of scope.** All data is DK1. No DK2 rows present in current dataset.
- **ForecastIntraday** is null during night hours — not used.
- **Realtime data** may contain uncorrected errors — used only for validation, never as GT.
- **DMI provides observations, not forecasts** — only lagged features are used.
- **Installed wind capacity has drifted** over the training period — normalized metrics (nMAE) are reported.
- **Extreme ramp (>500 MWh/h)** is too rare in test (n=1) to draw conclusions.
- **Rolling features** were evaluated but excluded due to unclear semantics and negligible contribution.
- **ACF seasonality is weak** (lag-24 = 0.062, lag-168 = 0.018). A seasonal model is not justified by the ACF alone — candidate for walk-forward test.
- **Residual serial correlation (Ljung-Box p < 0.0001 at lags 1/24/168).** Magnitudes are weak but statistically significant (n=743). `gap=168` and walk-forward CV are used as conservative protection; we do not claim full CV validation.
- **`auto_stop_machines = 'off'` does not wake stopped machines** — machines were started manually once after config change; CI/CD redeploys keep them running.
- **Free-tier deployment constraints:** 1 machine (`fly scale count 1`), no high-availability; cold start may occur on platform maintenance.

## Data Integrity Findings

- `features_final.parquet`: 17,376 rows (after reindex to full hourly grid)
- 384 rows marked with `is_gap = True` — excluded from training and evaluation.
- **Clarification:** `is_gap` marks **empty rows** (all feature/target columns NaN), **not missing timestamps**. The hourly grid is complete: `count_gaps` = 0 (`diff` = 1 h for all 17,375 consecutive rows; zero duplicates). The 384 empty rows appear in 9 contiguous blocks of 24–72 h (full days). 2.21% of rows.
- `summarize_gaps(times)` — utility added for gap diagnostics; returns 7 keys (`n_gaps`, `total_missing_hours`, `gap_sizes_hours`, `n_small_gaps`, `small_gap_sizes_minutes`, `n_duplicates`, `n_zero_diffs`).
- `HourUTC` dtype: `datetime64[us]` ✅
- `lag_*` and `forecast_lag_*` computed by TIME (not rows) — verified by 12 tests
- Action: Documented as Known Limitation (no interpolation)

## Attribution

Baseline compared against Energinet's official ForecastDayAhead field. Data source: Energinet (Danish TSO).

## Key decisions

### Why LightGBM?
Gradient boosting handles tabular time-series data with mixed feature types (lags, ramps, calendar). It's fast, robust to outliers, and doesn't require feature scaling. Neural nets were unnecessary for this tabular task.

### Why residual learning?
The model predicts the *error* of Energinet's forecast, not the wind itself. This is easier: the model learns the bias of an existing forecast, not the physics of wind.

### Why 2×MAE as anomaly threshold?
A simple, interpretable rule. Hours where the corrected error exceeds twice the typical error are flagged as anomalies. The threshold is computed on **validation**, not test — to avoid threshold leakage.

### Why no map?
The data contains a single price area (DK1) and no coordinates. A map would show one point — no geographic insight. A daily bar chart serves the same purpose.

### Why MAE and not RMSE?
Wind distribution is right-skewed (mean 1671 > median 1435). RMSE penalizes large errors disproportionately. MAE is robust to outliers and easier to interpret (average MWh error).

### Why was the bias correction layer removed? (2026-11-15)
The model was tested for signed bias across forecast ranges on validation. Result:

| Forecast range | n | Signed bias |
|---|---|---|
| 0–1000 | 1543 | +8.58 |
| 1000–2000 | 1629 | +5.80 |
| 2000–3000 | 859 | −7.70 |
| 3000–5000 | 217 | **+0.27** |

The model is **already unbiased** at high wind (+0.27 MWh). The previous `BIAS_CORRECTION = 71.89` was learned on Energinet's bias, not the model's — it added a **−71.62 MWh** bias in the 3000–5000 range. The layer was removed. Health check now reports `mae: 102.46` (validation), not the historical `92.10`.

### Why keep `is_big_ramp` despite low importance?
Walk-forward CV (see below) tested removing it: mean MAE went from 103.52 (baseline) to 103.59 (without `is_big_ramp`). Removing it slightly **degraded** performance. A feature with low gain importance can still provide a small stabilizing effect. **Decision: keep it.** "If it ain't broke, don't fix it."

## Experiments (including failures)

| Experiment | MAE (test) | What we learned |
|---|---|---|
| Baseline: no correction | 645.24 | Energinet's raw forecast |
| **Canonical model (build_features.py, 20 features, gap=168)** | **102.85** | **Shipped** |
| Old model (19 features, no gap) | 97.29 | ⚠️ Leakage — invalid |
| max_depth=6 | 101.44 | Constrained model performed worse |
| Optuna-tuned (optimize.py) | 97.95 | Hyperparameter tuning didn't beat the simple config |
| Bias correction (+71.89) | 92.10 (historical) | ⚠️ **Invalid** — measured on test with threshold leakage. Corrected measurement: 101.98 (negligible vs 102.14). Removed. |

The canonical pipeline (`build_features.py`) was chosen for its simplicity and stability, not the lowest single run.

### Walk-Forward Cross-Validation (Jan–Dec 2025, 12 folds)
To validate whether adding/removing features improves generalization across time, we ran a walk-forward CV on 2025. Train on all data prior to the test month; test on the following month.

| Configuration | Mean MAE | Std | Wins vs Baseline |
|---|---|---|---|
| **Baseline (19 features)** | **103.52** | 19.69 | — |
| Drop `is_big_ramp` (18 features) | 103.59 | 19.86 | 4 / 12 |
| Add Seasonality (`hour × lag_24`) | 103.57 | 19.65 | 5 / 12 |

**Result:** The canonical 19-feature model remains the best. Removing `is_big_ramp` and adding seasonality both degraded performance by ~0.05–0.07 MWh on average and won on only 4–5 out of 12 months.

**Decision:** Keep the canonical 19-feature model. The weak ACF seasonality (lag-24 = 0.062) is not strong enough to justify a new feature. `is_big_ramp` stays — removing it adds noise, even though its gain importance is low.

### Pipeline Verification (2026-12-06)

Full end-to-end pipeline (`src/pipeline.py`) confirms:
- **MAE (all 2025)**: 395.90 (forecast) → 103.83 (corrected) — **73.8% improvement**
- **Bias (Up-Ramp)**: +760.23 (forecast) → +9.77 (corrected) — **98.7% reduction**
- **Feature importance**: `lag_1h` (1272), `forecast_wind_da` (1117), `is_big_ramp` NOT in top 10

**Key insight:** The model REACTS via `lag_1h` — it does not PREDICT Up-Ramp in advance. The correction is general (73.8%), not specific to Up-Ramp (79.5%).

### Docker Verification (2026-11-16)
The API was containerized and verified end-to-end.

- **Image size:** 920MB (215MB compressed).
- **Base:** `python:3.12-slim` + `libgomp1` (required by LightGBM).
- **Build:** `docker build -t energium-api -f api/Dockerfile .`
- **Run:** `docker run -p 8000:8000 energium-api`
- **Health check:** `curl http://localhost:8000/` returns `{"status":"ok","model":"LightGBM","n_features":20,"best_iteration":297,...}`.
- **Result:** The API runs inside Docker with the canonical 20-feature model. Ready for deployment.

## Reproducibility

```bash
git clone https://github.com/eliyahudahan/energium.git
cd energium
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt   # full dev env (heavy); API uses api/requirements.txt
# Data is not committed. See docs/DAY_2_PIPELINE.md for download instructions.
# Run the canonical training script:
python src/build_features.py
# Verify:
python src/check_mae.py
Author
Eliyahu Dahan · GitHub: @eliyahudahan · LinkedIn: eliyahu-dahan-684b22294