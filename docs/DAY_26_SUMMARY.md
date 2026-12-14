# DAY 26 — Leakage Fix + Canonical Model Verified

**Date:** 2026-12-14

## What changed

- **`build_features.py`** — canonical trainer. Uses `features_final.parquet` (17,376 rows), filters `is_gap` (384 rows), adds `forecast_wind_1h_lag1`, and applies `gap=168` between train and validation.
- **`check_mae.py`** — converted from trainer to verifier. Loads `lgbm_model.pkl`, does not train. Asserts MAE matches `lgbm_results.json`.
- **`pipeline.py`** — added `is_gap` filter and `gap=168` to match `build_features.py`.

## Canonical number

**Test MAE = 102.85 MWh** (verified by `check_mae.py` — difference 0.0000).

- Old model (19 features, no gap): 97.29 → **invalid** (leakage)
- Canonical model (20 features, gap=168): **102.85** → **shipped**
- Skill vs Energinet: **+84.06%**

## Leakage discovery

- **`gap=168`** — prevents `lag_168h` from leaking across train/validation split
- **`features_final.parquet`** — 384 gaps marked with `is_gap`, excluded from training
- **`forecast_wind_1h_lag1`** — added to match `walk_forward_cv.py` Baseline (20 features)

## What we learned

- The old 97.29 was **leakage**. Without gap, `lag_168h` "saw" the validation set.
- The real MAE is **102.85** — verified by the verifier, not the trainer.
- `forecast_wind_1h_lag1` (importance 361) — weak but not harmful. Kept.
- `lag_1h` remains the strongest feature (1,272–1,331).
- Pipeline CV confirms: **395.90 → 103.83 (73.8% improvement)** on all 2025.
- Up-Ramp bias: **+743.56 → -9.97 (98% reduction)** — the model corrects, not copies.

## Key decisions

- **No two trainers.** `build_features.py` trains. `check_mae.py` verifies. `pipeline.py` validates methodology.
- **Official number = what `check_mae.py` asserts**, not what `build_features.py` prints.
- **Dina Bavli (advisor H):** same code for features in train and serve (training-serving skew); continuous monitoring; seasonal retraining.

## Open items

- `pipeline.py` — final verification with 20 features (done — 103.83)
- README.md — updated: 102.85, 20 features, `build_features.py` canonical
- Fly.io deploy — pending
- Blog post — pending