# SmartSales Phase 7.1 — Owner-focused reporting fix

Apply over Phase 7 + Phase 6.1 startup fixes, with both servers stopped.
Back up the working project first. Extract into the directory containing Start System.bat,
allow replacements, then start using the existing launcher. No dependency changes.

The reporting route was present in the original Phase 7 source, but a 404 from
all three reporting views indicates the running backend does not expose the expected
endpoint (the actual local cause needs verification). This package refreshes app.py
and analytics.py and verifies reporting version 7.1 through both the backend and
frontend proxy before opening the browser. Existing JSON data and launcher scripts
are not replaced (only scripts/wait-local.py is updated).

Store-owner navigation no longer includes Model Performance. The old route redirects
to Sales forecasting. Six report types remain; technical evaluation reports and
model rankings/metrics are removed from the normal dashboard and report views.
Forecast readiness and limitations remain visible. Forecast calculations and
internal evaluation data remain available for developer testing; UI hiding is not
an authorization boundary.

Verify:
- http://127.0.0.1:5000/api/health has reporting_version 7.1
- http://127.0.0.1:5000/api/analytics?scope=business returns reporting_version 7.1
- http://127.0.0.1:3000/api/analytics?scope=business returns the same schema
- Business Analytics and Reports load; PDF and CSV download.
- Run ./.venv/Scripts/python.exe backend/phase7_api_test.py in Git Bash.

Testing: 10 analytics unit tests, JSX parsing, report-spec checks and mocked
readiness version checks passed. Flask/Windows and browser interaction were not
available for end-to-end testing in this environment.
