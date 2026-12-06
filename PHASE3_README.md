# SmartSales Phase 3 — Forecasting
Apply over the working Phase 2 project, after stopping both servers and backing up the entire folder including `.local-data` and `.local-backups`. Replace only files in this ZIP. No BAT, environment, seed, or live data files are included. Restart with Start System.bat.

## Changes
- `/api/dashboard?horizon=1|3|6` is the canonical forecasting API. `months`, `sales` and `records` retain saved table order; `forecast.history` contains chronological actuals with nulls for missing periods. `prediction` is the selected next-period value. Legacy model-specific keys return a value only when that specific model is selected.
- Date strings YYYY-MM are preferred. Legacy month names are interpreted as one calendar cycle with unknown year, explicitly labeled. Mixed date formats, duplicates, and invalid months prevent forecasting until corrected. Missing months are not zero; model fitting uses the most recent contiguous segment (maximum 120 observations).
- Naive, three-month moving average, linear regression, exponential smoothing, ARIMA, Holt-Winters and SARIMA are implemented. Eligibility depends on available history and successful fits. Models are compared on common rolling one-step selection folds by MAE; with 12+ contiguous months, later holdout observations are separated (3 or 8 depending on length). Short series may return unscored naive baseline or selection-only metrics. Failed candidates are excluded. One-step metrics do not establish multi-step accuracy. The optional observed holdout residual range is descriptive, not a calibrated probability interval. XGBoost deferred until enough suitable features/data exist.
- Product predictions use optional `demand_history` on existing product records (no schema-version bump; old records remain valid). Click a product and enter actual completed monthly units sold. At least two consecutive months needed for a provisional naive forecast. More data needed for comparisons. Legacy `last_sales` is preserved and not interpreted as unit demand. Selling and restocking still use the Phase 2 logic; monthly units are entered separately until Phase 4 provides dated transaction history. Explicit replacement confirmation required for existing demand months. Stock and demand history are distinct.
- Dashboard accuracy replaced by MAE, RMSE, WAPE, MASE; undefined metrics shown as N/A. Actual/forecast charts separated. Dashboard table edits are not used until Update; changing horizon reloads saved records. Original UI theme retained.
- Synthetic 36-month CSV in examples/ is a standalone example, NOT imported or inserted into the original JSON state. The CSV is illustrative and not real performance evidence; general CSV import remains planned.
- No external API calls from forecast code. Cache keyed by monthly observations/horizon (process-local, bounded).
- Known limits: no full browser build or Flask integration execution here; run the tests below on your Windows machine. Seasonal model convergence varies with data. Existing bulk-edit concurrency limitations remain Phase 4. Existing AI, authentication and deployment are unchanged.

## Local checks (Git Bash in project root)
```
./.venv/Scripts/python.exe backend/phase3_test.py
./.venv/Scripts/python.exe backend/phase2_test.py
./.venv/Scripts/python.exe backend/phase3_api_test.py
```
All tests use temporary data or generated arrays. The Flask test requires your installed backend dependencies. Verify Dashboard and Products in browser. Original data in the supplied archive contained 7 months with May missing and no years, hence an unscored naive baseline from the latest three consecutive months. Your local records may differ.
