# SmartSales Phase 5 — Midnight Intelligence

Apply after Phase 4 and SmartSales_Startup_Fix. Stop both servers and back up the working project. Extract this ZIP into the folder containing Start System.bat; replace matching files. Do not delete .local-data, .local-backups, .env, .git, or the original JSON records.

## Start
Double-click your existing **Start System.bat**. This keeps the previously working CRA startup path and backend guard; frontend 127.0.0.1:3000, API 127.0.0.1:5000. The main launcher, backend helper, backend source and data are not replaced. The frontend helper remains compatible with the startup fix and supports an optional Vite mode.

## Changes
- Responsive shared sidebar/topbar, persistent theme and compact navigation, dark/light palettes, route-based loading.
- New overview with API-backed revenue, product count, low-stock count, forecast, charts and recent transactions. Hero graphic is illustrative, not a data plot.
- Dedicated inventory, transactions, stock movements, sales forecasting, product forecasting, data entry and appearance settings.
- Existing Phase 4 forms, API calls, historical revenue CSV import, product demand entry, CRUD and forecast model evaluation retained.
- Removed animated GIF backgrounds from active pages; refreshed chatbot with local history, pending/error states, and suggested prompts. Actual Mistral backend remains unchanged; deeper AI upgrades are Phase 6.
- Empty demand chart states rather than displaying invented data. Actual missing values remain unknown.
- Backend and JSON data not included in this update.

## Optional Vite migration
Default CRA retained for reliability because Vite installation/runtime was not testable in this environment. Vite config and root entry are provided. With both servers closed, double-click **Start System - Vite Preview.bat** to install compatible Vite dependencies and run the same launcher using Vite. Requires internet. This changes the local package manifest/lockfile when installing. If it fails, close server windows and use Start System.bat. To build with Vite after installation: `cd frontend` then `npm run build:vite`. Output stays in `frontend/build` for Flask compatibility. Do not deploy yet.

## Verification
- Existing React dependency production build completed successfully (ESLint warnings remain).
- 11 changed JS/JSX/MJS files parsed with Babel and Heroicons imports verified.
- Browser runtime verification could not complete: Chromium navigation to the local test server was blocked by the environment.
- Vite runtime, Windows BAT execution and real frontend/backend integration are pending local testing. No live API requests or real JSON writes were performed.

## Local checks
Open overview, sales forecasting, inventory, transactions, stock movements, product forecasts, AI assistant and settings. Toggle dark/light modes, collapse the sidebar, resize to phone width. Verify add/edit product, sale, restock, demand history and CSV import with appropriate local test records; verify historical data remains intact. If the default launcher fails, check frontend terminal output. Reports and expanded business analytics are scheduled for Phase 7; authentication/demo mode for Phase 8.
