# SmartSales Phase 8.2 — Conversational AI
Apply over Phase 8.1 plus the Phase 8 launcher fix. Stop both server terminals and back up your project first. Extract this ZIP into the project root, replacing matching files. No new dependencies or BAT files.

## Configuration
Keep your existing `backend/.env` (never share or commit it). If needed, create it locally:
```
MISTRAL_API_KEY=YOUR_NEW_API_KEY
MISTRAL_MODEL=mistral-large-latest
SMARTSALES_AI_EXTERNAL=1
```
Use a valid rotated API key. Local demo automatically selects AI conversation when configured; regular workspace requires checking Enable AI conversation to consent to sending questions, recent messages and bounded business summaries to the external provider. Local insights are available without a key or when AI is turned off. Public demo always stays local-only, even with a configured key. The key remains server-side. Synthetic demo questions may consume API credits locally.

## Changes
- Mistral-first when enabled, including previously recognized local questions.
- Real provider streaming via Chat Completions SSE, forwarded as newline-delimited JSON over the existing endpoint. No simulated delay. JSON responses remain available for older API clients.
- Up to eight recent conversation messages; bounded current ledger summaries, monthly/category totals, product stock and forecast shortfalls. Coverage is explicit; no raw transactions or write tools.
- Local calculation fallback for supported questions when the provider fails or is busy. Incomplete streams are replaced by fallback, not stored as complete AI answers.
- Assistant version 8.2; updated readiness checks. Public demo cannot call provider. Process-local limits: ten calls/minute, two concurrent calls. Output capped; provider responses can still contain errors.
- Owner-facing UI uses generic AI labels and preserves demo provenance.
- Source-only patch. No real records, `.env`, or startup BAT files included.

## Verification
Open http://127.0.0.1:5000/api/assistant/status after restart. Expect assistant_version 8.2, streaming true, configured true and external_enabled true for local demo with valid configuration (configured only checks presence, not validity). Then use Start Demo System.bat and ask flexible questions, including follow-ups. AI-generated answers are labeled separately from verified local responses.
Run offline tests:
```
./.venv/Scripts/python.exe backend/phase8_2_test.py
```
Run Flask integration tests locally:
```
./.venv/Scripts/python.exe backend/phase8_2_api_test.py local-demo
./.venv/Scripts/python.exe backend/phase8_2_api_test.py demo
```
94 offline backend tests passed with mocked provider, including 11 new tests. React production build passed before the final checkbox-display-only adjustment; JSX syntax validated after adjustment. Flask unavailable in build environment; Windows, live API credentials, actual network streaming and browser interactions remain unverified. No paid requests made. Public deployment unchanged. No guarantee of exact numerical LLM answers; rely on displayed verified data sources. No arbitrary database querying or tool calling; bounded summary only.
