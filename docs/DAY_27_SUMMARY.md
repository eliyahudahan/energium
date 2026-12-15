# DAY 27 — Dashboard + API Verified End-to-End

**Date:** 2026-12-15

## What changed

- **`api/main.py`** — 20 features (added `forecast_wind_1h_lag1`); verified end-to-end with `curl` — `n_features: 20`, `best_iteration: 297`.
- **`dashboard.py`** — 8 fixes: 20 features, `features_final`, `is_gap` filter, `spike_strength` (was `spike`), MAE 102.85, Skill 84.06%, `width="stretch"` (was `use_container_width`).
- **`check_mae.py`** — added 3 verifications: Validation MAE 102.46, Threshold 204.92, Anomalies 95.

## Verified numbers (2026-12-15)

| Metric | Value | Source |
|---|---|---|
| Test MAE | 102.85 | `check_mae.py` (Difference: 0.0000) |
| Validation MAE | 102.46 | `check_mae.py` |
| Threshold (2×val) | 204.92 | `check_mae.py` |
| Anomalies | 95 | `check_mae.py` |
| Up-Ramp events | 242 | `check_upramp.py` |
| Up-Ramp bias | +760.23 → +9.77 | `check_upramp.py` |
| Up-Ramp MAE | 788.42 → 161.92 (79.5%) | `check_upramp.py` |

## What we learned

- The API now matches the model: 20 features, training-serving skew closed (Dina Bavli).
- The dashboard runs with `width="stretch"` — `use_container_width` will be removed 2025-12-31.
- All numbers verified by `check_mae.py` — not by the trainer.
- `check_mae.py` now verifies validation/threshold/anomalies too.
- README updated: 102.46, 204.92, 95; "better" → "different" for test vs validation MAE.

## Open items

- Fly.io deploy — pending
- Blog post — pending
- `use_container_width` — fixed in dashboard
- README — 3 numbers updated

## Key decisions

- The official number = what `check_mae.py` asserts (102.85).
- Validation MAE (102.46) ≠ Test MAE (102.85) — different sets, not "better".
- `check_upramp.py` — proof file, kept in repo.