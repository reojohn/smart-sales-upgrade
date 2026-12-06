# SmartSales Phase 4 — Core system functionality and business logic

## Apply
Stop both local server windows. Back up the project (especially `.local-data`, `.local-backups`, `.git` and `.env` files) outside the working folder. Extract this update into the existing working Phase 3 project and replace the listed source files only. Double-click the existing Start System.bat. Do not push/deploy yet. No new dependencies or BAT files are required.

## What's new
- Dated sale ledger, separate stock movements, and atomic updates to inventory and legacy product sales totals. Monetary values in the ledger are stored as integer centavos.
- Dashboard > Business operations: date-filtered revenue, sold units, known-cost gross profit/margin, transaction and movement history, searchable product catalog, category and low-stock filters, product detail editor, and validated monthly revenue CSV import.
- Product catalog supports SKU, category, optional unit cost/selling price, and a per-product low-stock threshold (default 5). Unknown cost stays unknown; known-cost margin excludes transactions with unknown cost. Old products receive stable derived SKUs without inventing prices.
- Home > Product Sold: select a product or type its name; catalog selling price can prefill, price may be overridden, optional sale date and actual cost. Blank date uses backend local date. A backdated sale STILL reduces current stock, and historical cost is unknown unless supplied explicitly. Blank stock for an existing product retains stock; new product defaults to zero.
- Product Predictions: searchable SKU/category, low-stock labels, forecast gap (ceil predicted units minus stock, minimum zero; excludes lead time and safety stock), transaction-derived monthly demand alongside manual history.
- Dashboard manual monthly updates include revision checks to reject stale edits; reload after another change.
- CSV import requires exact `month,sales` headers, unique completed YYYY-MM periods, nonnegative whole-peso totals; no overwriting of manual months. Invalid batch does not commit. Import refreshes dashboard, so save pending manual edits first.
- Existing files/IDs/manual history stay intact. Additive `transactions.json` and `stock_movements.json` collections are stored INSIDE the existing authoritative `smartsales_state.json`, not separate files. Schema 1 remains backward readable by this release; do not downgrade code without restoring a pre-upgrade backup.
- Sales history before Phase 4 has no verified transaction details. No historical dates, cost, quantities or movements are fabricated. Deleted products disappear from catalog but their ledger records remain.
- Forecasts use recorded transaction totals/units for past calendar months without a manual total; manual totals are authoritative when overlapping. Current/future dated months excluded, missing months not inferred to be zero. Recorded transaction totals may not represent complete business coverage. Undated legacy revenue is excluded when dated history is available; assign actual years in manual table if known. Today's sales show in ledger immediately, not in forecast history until the month is completed. No ML algorithm changed.
- Legacy product `last_sales` is still maintained for compatibility, not used as units or included in ledger-based revenue analytics.

## Local verification
From project root in Git Bash:
```
./.venv/Scripts/python.exe backend/phase4_test.py
./.venv/Scripts/python.exe backend/phase2_test.py
./.venv/Scripts/python.exe backend/phase3_test.py
./.venv/Scripts/python.exe backend/phase4_api_test.py
./.venv/Scripts/python.exe backend/phase3_api_test.py
```
All tests use isolated temporary data. 16 Phase 4, 12 Phase 2 and 14 Phase 3 tests passed in the build environment. Four changed JSX files parsed successfully. Flask is not installed in the build environment; Flask integration, Windows startup, browser interaction and full production build remain to be verified locally.

Manual check: create test product with stock 20; edit SKU/category/cost 50/selling price 80 in Dashboard > Business operations; record 3 units sold via Home; Dashboard should show that sale's revenue 240 and gross profit 90, and stock 17. Restock 5, stock becomes 22. Use dates/filter; restart to verify persistence. Existing totals may include other transactions; use a temporary backed-up local data copy if you do not want test records in your actual local dataset.

## Boundaries
JSON remains a single-host file store. No auth, full audit system, automated forecasting completeness verification, transaction reversal/refund or multi-item checkout, formal PDF reporting, CSV transaction import, or new UI design in this phase. These are not claimed as implemented. Existing live Render and GitHub are untouched.
