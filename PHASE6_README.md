# SmartSales Phase 6 — AI Business Assistant Modernization

Apply over Phase 5.1 (Premium UI) and the working Startup Fix. Stop servers, back up the project including hidden data folders, then extract this update at the root. No new dependencies; continue using Start System.bat. The frontend is still CRA by default; Vite remains optional.

## Local insights
Six quick questions use read-only calculations from a single database snapshot. No provider call or API key is needed. They cover all-date recorded transaction totals, known-cost gross profit, low stock, next recorded-period revenue forecast, forecast shortfalls for the current calendar month only, and top products by recorded units. Missing costs and histories remain unknown. No writes or invented accuracy. Only supported exact question variants are routed to local calculations; other queries are not silently interpreted as whole-workspace requests.

## Optional Mistral
Existing backend/.env remains untouched. To enable external analysis locally, set MISTRAL_API_KEY to a newly rotated key; optionally set MISTRAL_MODEL (default mistral-large-latest). SMARTSALES_AI_EXTERNAL=0 disables it; it defaults to enabled in SMARTSALES_LOCAL_DEV=1, disabled elsewhere. Do not enable it on a public deployment before Phase 8 access controls. Open AI assistant and enable Allow external AI to consent per page visit. For open-ended requests this sends the question, up to eight recent conversation messages, and limited aggregate workspace context (including selected product names) to Mistral. Do not share confidential data without authorization. No raw ledger rows or API keys are included in prompt context. Prior local messages can contain business details. AI-generated answers are labeled and may still be inaccurate. No external call for exact local questions.

Uses native Mistral chat completions API with timeouts, bounded input and output, no redirect following, and a process-local global budget of 10 calls/minute and 2 in-flight external calls. Not distributed rate limiting or authentication. The browser keeps up to 60 messages; Clear chat removes its local history only. Stop cancels the browser request, not necessarily a provider call already started. No streaming in this phase; no transaction mutation tools. Local date filtering, arbitrary product-specific questions and full multi-turn offline analysis are not implemented.

## Testing
From Git Bash in project root:
```
./.venv/Scripts/python.exe backend/phase6_test.py
./.venv/Scripts/python.exe backend/phase6_api_test.py
```
Tests use temporary files and mocked provider responses; do not contact Mistral. Check suggested questions, blank data, unknown costs, external opt-in, follow-up context, light/dark mode, and clear/copy. Real Mistral and Windows/browser runtime verification remain local tasks. If external AI is disabled, check backend/.env and startup flags; do not paste your key into chat.

Files replaced: backend/app.py (based on Startup Fix), frontend/src/pages/Chatbot.jsx.
Files added: backend/assistant.py, backend/phase6_test.py, backend/phase6_api_test.py, frontend/src/pages/assistant.css, PHASE6_README.md.
