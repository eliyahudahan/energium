# DAY 28–29 Summary — Deploy, CI/CD, Streamlit Live

**Dates:** 21–22 December 2026
**Stage:** Stage 1 — Energium (closing)

---

## Day 28 (21.12.2026) — Deploy Live

### What was done
- **Fly.io deploy** — first live deploy. App: `energium-api`. Region: `fra`. Image: 183MB.
- **Live API:** `https://energium-api.fly.dev/`
  - `GET /` — health check: `{"status":"ok","model":"LightGBM","n_features":20,"best_iteration":297}`
  - `POST /predict` — returns `original_forecast`, `predicted_error`, `corrected_forecast`, `bias_applied`
  - `GET /docs` — Swagger UI (OAS 3.1)
- **`/predict` verified live** — `corrected_forecast: 2504.25` on test payload.
- **`fly.toml`** — created. `dockerfile = 'api/Dockerfile'`, `internal_port = 8000`.
- **`.dockerignore`** — excludes `venv/` (3.2GB), `data/`, `notebooks/`, `docs/`, `tests/`. Build context: 3.3GB → 786KB.
- **Ljung-Box on test residuals** — `p = 0.0000` at lags 1, 24, 168. Residuals are correlated. Per Bergmeir et al. (2018): standard k-fold CV is not valid; Walk-Forward + `gap=168` is more conservative and protects.
- **`is_gap` diagnosis** — 384 rows (2.21%), all columns NaN. 9 contiguous blocks of 24–72h (full days). `count_gaps` = 0 (diff = 1h everywhere) — not a contradiction: `is_gap` ≠ "time gap", it's "empty row".
- **`summarize_gaps(times)`** — built. 7 keys: `n_gaps`, `total_missing_hours`, `gap_sizes_hours`, `n_small_gaps`, `small_gap_sizes_minutes`, `n_duplicates`, `n_zero_diffs`.

### Key findings
- **`is_gap` = "empty row"** — not a time gap. `count_gaps` = 0 is correct — the hourly grid is complete.
- **CV validity** — Ljung-Box rejects white noise (`p = 0.0000`). We do not claim "CV validated by Ljung-Box"; we state "gap=168 protects". Documented.

---

## Day 29 (22.12.2026) — CI/CD, Auto-Stop, Streamlit

### What was done
- **`fly.toml` fixed** — `auto_stop_machines = 'off'`, `min_machines_running = 1`. Machines no longer sleep.
- **`fly scale count 1`** — 1 machine instead of 2 (free tier quota).
- **`fly machine start`** — manually started both machines; verified `STATE: started`.
- **GitHub Actions** — `.github/workflows/deploy.yml` (`Fly Deploy`).
  - First run failed: `FLY_API_TOKEN` invalid. Fixed: new token (`fly tokens create deploy -x 999999h`), updated GitHub Secret.
  - Second run: **Success** — 56s.
- **GitHub Secrets** — `FLY_API_TOKEN` set.
- **`features_final.parquet` (3.7MB)** + **`lgbm_model.pkl` (766KB)** — force-added to GitHub (`git add -f`) for Streamlit Cloud.
- **`requirements-streamlit.txt`** — lightweight (8 packages: streamlit, pandas, plotly, statsmodels, matplotlib, pyarrow, lightgbm, scikit-learn).
- **`requirements.txt`** (root) — replaced with the lightweight version. Heavy version moved to `requirements-dev.txt`.
  - API unaffected — uses `api/requirements.txt`.
- **Streamlit Cloud** — deployed `dashboard.py`.
  - Python version: `3.14` → `3.12` (fixed — 3.14 caused tensorflow install failure).
  - Live: `https://energium-gjycdxdjrzifbxjk6jt4zo.streamlit.app/`
  - Displays: 3 questions, MAE comparison (102.85 vs 645.24), anomalies (95), ACF/PACF, daily MAE, 4 cuts, feature importance.

### Key findings
- **`requirements.txt` vs `api/requirements.txt`** — separate files. API uses `api/requirements.txt` (Docker). Streamlit uses root `requirements.txt`.
- **Python 3.14 on Streamlit Cloud** — breaks pinned packages. Fixed to 3.12.
- **CI/CD with Fly** — `FLY_API_TOKEN` must be valid; token validation errors fail fast (6s).
- **`auto_stop = 'off'`** — prevents future sleep, does not wake stopped machines. `fly machine start` needed once.

---

## Status — Stage 1 (Energium)

| Item | Status |
|---|---|
| Model (LightGBM, 20 features) | ✅ MAE 102.85, Skill 84.06% |
| API (FastAPI + Docker) | ✅ `https://energium-api.fly.dev/` |
| Swagger UI | ✅ `/docs` |
| CI/CD | ✅ GitHub Actions (56s) |
| Dashboard (Streamlit) | ✅ `https://energium-gjycdxdjrzifbxjk6jt4zo.streamlit.app/` |
| README | ⏳ update with live links |
| Dina Bavli message | ⏳ pending |
| GitHub Profile | ⏳ pending |
| Blog post | ⏳ pending |

---

## Links
- **API:** https://energium-api.fly.dev/
- **Swagger:** https://energium-api.fly.dev/docs
- **Dashboard:** https://energium-gjycdxdjrzifbxjk6jt4zo.streamlit.app/
- **Repo:** https://github.com/eliyahudahan/energium

---

## Next (Stage 2 — Deviative)
- Synthetic data generator + anomaly engine + API + Docker + CI + Deploy + MLflow + Evidently.