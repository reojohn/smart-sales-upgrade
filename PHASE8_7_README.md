# SmartSales Phase 8.7 — AI-powered forecast planning

Apply to the working Phase 8.6 project. Stop both servers first; extract this ZIP into the existing project root, replacing matching files. Retain your .env, JSON data folders, and BAT launchers.

## Changes
- Sales Forecasting now has an AI planning card: verified forecast amount, comparison to the latest forecast-input period, inventory watchlist, and concise planning guidance.
- Local guidance loads without calling an external AI. Generate AI insight explicitly requests guidance; Refresh insight explicitly requests a fresh answer. Cached successful responses expire after 10 minutes and are scoped to the provider/model, saved revision, forecast horizon and actual planning context.
- The existing provider configuration and shared request/concurrency limits are reused. Public demo access cannot invoke the new external-AI route. Private workspace use is opt-in via the Generate/Refresh buttons, with a data-sharing notice.
- The server computes figures and outlook; AI suggestions are screened and shown separately. Unusable responses, unavailable providers, and exhausted limits fall back to local guidance. Screening cannot guarantee the quality of every qualitative AI suggestion.
- Manual monthly revenue records remain editable. Transaction-derived completed months used for forecasting appear separately as read-only history. Existing manual precedence, forecasts, and storage are unchanged.
- Philippine peso formatting is explicit (en-PH, two decimal places).
- Startup checks retain assistant version 8.6 and require planning_version 8.7.

## Local verification
1. Restart using Start Demo System.bat (or Start System.bat for original records).
2. Open Sales forecasting. Check the forecast and read-only transaction-derived history. For the unchanged December 2026 demo, first projected revenue was previously PHP 15,984.48, relative to November PHP 15,009.00 (about +6.50%). Values depend on the active saved history and forecasting dependencies.
3. Click Generate AI insight. Confirm AI guidance appears or the local fallback explains the unavailability. Click Refresh insight and switch the forecast horizon. Check that saved data and manual editing still work.
4. Verify /api/assistant/status shows planning_version 8.7.
5. Optional offline tests from Git Bash:
   ./.venv/Scripts/python.exe -m unittest backend.phase8_7_test -v

## Verification and limitations
145 offline backend regression tests passed (including 12 planning tests). React production build passed with existing lint warnings; final minor UI fallback adjustment passed JSX parser validation. Python source syntax passed. Provider requests were mocked. Flask is not installed in the test environment; real HTTP endpoint behavior, live Groq calls, Windows startup, browser interactions and visual responsiveness require local verification. No database migrations, credentials, dependencies or BAT changes are included.
