# SmartSales Phase 7 — Business Analytics, Reports & Exports

Apply only to a working Phase 6.1 system (Phase 5.1 Premium UI + Phase 6 assistant fix).
Stop both servers, back up the project (including .local-data, .local-backups, .env and .git), then extract the update into the root containing Start System.bat. Replace the listed files. Restart via the existing Start System.bat. Open http://127.0.0.1:3000/. No dependencies, launchers or JSON migrations required.

## Modules
- /analytics: date-filtered recorded sales, known-cost profit and margin, units, categories, product rankings including archived products, observed MoM and YoY comparisons, annual totals, current inventory snapshot.
- /model-performance: selected model, status, chronological validation type, measured metrics, common-fold comparison and model readiness; 1/3/6-month forecast horizon. Metrics remain one-step errors.
- /reports: seven report types with a preview, client-generated PDF, and one CSV download per detail table. PDF uses saved revision, UTC timestamp, repeated headers, page numbers, charts where applicable, coverage notes, and paginated tables. CSV preserves Unicode, escapes quotes, and neutralizes formula-like text. PDF uses standard Latin fonts and replaces unsupported characters with '?'.
- Existing Generate Report buttons route to the report center instead of window.print. Dashboard prompts before discarding unsaved changes.

## Backend
GET /api/analytics?scope=business|forecast|product&start=YYYY-MM-DD&end=YYYY-MM-DD&horizon=1|3|6.
The endpoint reads one consistent storage revision. Date filters apply to transaction and movement summaries, not current inventory or forecasts. The endpoint never writes records. Local Flask redirects the new frontend routes to port 3000.
No authentication changes: keep this version local; public deployment and demo isolation belong to Phase 8. Large ledger exports and model calculations have not been load tested.

## Data interpretation
Legacy monthly totals are not added to transaction totals. Partial recorded months/years are not asserted to represent complete business activity. Missing comparison periods are unavailable, not zero. Known-cost profit and margins exclude unknown-cost transactions. No invented inventory turnover. Current stock valuation uses known acquisition costs only. Forecasts use existing algorithms and data; no automatic synthetic seed. Product forecasts can refer to different periods. Existing empty states are expected until actual history is recorded.

## Tests
From Git Bash, project root:
  ./.venv/Scripts/python.exe backend/phase7_test.py
  ./.venv/Scripts/python.exe backend/phase7_api_test.py
Regression: phase2_test.py, phase3_test.py, phase4_test.py, phase6_test.py (run individually).
Test scripts use temporary data. No live Render or Mistral calls.

Verified here: 10 Phase 7 tests; 57 previous phase tests (12 + 14 + 16 + 15). Seven sample PDF types generated and visually inspected with disposable records; CSV escaping/formula protection checked. React production build with existing dependencies passed (legacy lint warnings remain). Flask unavailable here, so the supplied API integration test and Windows/browser interaction need local verification. Vite remains optional and unverified.

## Files
backend/app.py, analytics.py, phase7_test.py, phase7_api_test.py
frontend/src/App.jsx, pages/Insights.jsx, pages/insights.css, pages/Dashboard.jsx, pages/ProductPredictions.jsx, lib/reportData.js, lib/reportPdf.js
PHASE7_README.md

The existing JSON storage, forecasting engine, assistant logic, chat UI, API credentials, premium global stylesheet, Git files, and BAT launchers are untouched.
