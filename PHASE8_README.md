# Phase 8 — Access protection and synthetic portfolio demo

Apply over Phase 7.1. Stop both servers and back up the working project, including `.local-data` and `.env`, before replacing files. No data files or credentials are included. Continue to use the verified CRA launcher; Vite migration remains deferred.

## Local startup

- `Start System.bat`: existing private editable local workspace, loopback-only.
- `Start Demo System.bat`: separate editable synthetic workspace in `.demo-data`. The seed contains 36 completed months, eight products, 576 sales, prices, costs and linked stock movements. It is generated on first startup from the current calendar month; never imported into real records.
- Close both servers before switching. Both use ports 3000 and 5000. The demo is visibly marked on every page and in report PDFs/CSV rows. Chat histories are separated by workspace mode. Demo does not send data to Mistral.
- Optional reset: stop both servers, then run `./.venv/Scripts/python.exe backend/reset_demo.py --confirm`. Previous demo is archived in a separate ignored folder, never deleted. Do not run reset while servers are active.

## Deployment configuration (not deployed)

Default non-local mode is `demo`, a read-only synthetic workspace created in a fresh temporary directory. It does not read owner files, including if SMARTSALES_DATA_DIR is set. Visitors can browse, filter, forecast, export reports and use local assistant insights, but writes are rejected server-side. This deliberately avoids shared visitor mutations and unbounded session storage.

Private deployment: set `SMARTSALES_MODE=owner`, `SMARTSALES_OWNER_USER`, `SMARTSALES_OWNER_PASSWORD` (unique long password, minimum 16 chars), and `SMARTSALES_DATA_DIR` (explicit persistent directory containing the owner data). Serve only over HTTPS behind a properly configured reverse proxy. For browser requests behind TLS termination, set `SMARTSALES_CORS_ORIGINS` to the exact HTTPS origin. Owner mode uses HTTP Basic authentication for all routes, not multi-user accounts or a logout feature. Browser credential caching is normal. Do not publish real store data. Do not enable LOCAL_DEV on a public host. Use hosting edge rate limiting and security review before real deployment; rate and concurrency controls are per process, not distributed. Verify storage persistence and backups separately. 

## Verification

`./.venv/Scripts/python.exe backend/phase8_test.py`
`./.venv/Scripts/python.exe backend/phase8_api_test.py demo`
`./.venv/Scripts/python.exe backend/phase8_api_test.py owner`

Run the two integration commands separately; they use temporary data. Check `/api/workspace` through both ports; phase_version 8.0 and mode local or local-demo. Check that all pages and reports load, and that a demo sale does not change local owner records. Public mode deployment and Windows launcher behavior require local verification. Forecast training may take longer on first load; existing caching remains, and product history aggregation now indexes by product. No actual performance benchmark or production load test has been conducted.
