# Phase 8.3 — Groq conversational AI
Apply on top of Phase 8.2 and the earlier launcher fix. Stop both servers first.
Extract this archive at project root, replacing matching files. No BAT or data files changed.
Edit backend/.env (do not replace with the example if it contains other credentials):
```
SMARTSALES_AI_PROVIDER=groq
GROQ_API_KEY=YOUR_EXISTING_AEGIS_GROQ_KEY
GROQ_MODEL=openai/gpt-oss-120b
SMARTSALES_AI_EXTERNAL=1
```
Reuse your existing key privately, not from GitHub. The two apps share applicable account quotas.
Alternative model: `openai/gpt-oss-20b`. Optional Mistral: explicitly select `mistral` and set its key/model.
No automatic provider failover (avoids surprise requests/charges).
Public demo continues to block all external AI; real-workspace sharing remains opt-in.
Existing endpoint `/api/mistral` is retained as a legacy route to avoid breaking clients.
No provider SDK dependency: existing requests client is used. GPT-OSS reasoning is not rendered.
Status is configuration readiness, not a live service check.
Run from Git Bash:
```
./.venv/Scripts/python.exe backend/check_ai_provider.py
./.venv/Scripts/python.exe backend/phase8_3_test.py
```
Restart with Start Demo System.bat. Verify `/api/assistant/status` reports version 8.3,
configured=true, external_enabled=true, streaming=true. Try a flexible business question.
Live Groq access, Windows execution, browser behavior and Flask integration require local testing.
LLM answers can be wrong even when grounded; check numbers against the dashboard.
