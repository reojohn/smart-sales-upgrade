# SmartSales Phase 6.1 — assistant connection fix
Stop both server windows. Back up the project. Extract this ZIP directly into the existing root (where Start System.bat is), replacing matching files. Start using Start System.bat.
This includes the complete Phase 6 backend and assistant frontend, plus a startup readiness check that verifies assistant_version 6.1 on ports 5000 and 3000. No actual data, .env, or BAT files are replaced. If the launcher no longer uses scripts/wait-local.py, verify both URLs manually.
http://127.0.0.1:5000/api/assistant/status
http://127.0.0.1:3000/api/assistant/status
Both should return assistant_version 6.1; configured can be false. Local insights do not need a Mistral key.
Try "Summarize my sales" and "what are the top 3 products that needs restocking?". The second now recognizes a ranked restock query. It ranks only current-period forecast shortfalls, separately lists threshold-based warnings, and does not invent missing predictions.
Run ./.venv/Scripts/python.exe backend/phase6_test.py and ./.venv/Scripts/python.exe backend/phase6_api_test.py from Git Bash.
15 offline assistant tests passed. JSX syntax and Python syntax checked. Flask, Windows and live browser/API tests not executed here.
