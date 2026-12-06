# Phase 8.1 — Demo assistant fix

Apply over Phase 8 and the Phase 8 launcher fix. Stop both servers first and
back up the project. Extract into the existing root and replace matching files.
No launcher, environment, JSON data or dependency changes are included.

- Recognize common informal whole-catalog low-stock requests, including
  "what are the products that is low stocks?"
- Render demo response labels with real paragraph breaks; repair the exact
  historic malformed prefix in browser conversation history.
- Show an explicit demo-mode external AI notice. External AI remains disabled.
- Do not silently answer scoped/negated/compound queries as whole-catalog queries.

Run `./.venv/Scripts/python.exe backend/phase8_assistant_test.py` in Git Bash.
Six new tests, 15 Phase 6 tests and 10 Phase 8 tests passed offline.
JSX and Python syntax checked. Full Flask/Windows/browser verification pending.
The existing phase8_api_test.py has a new demo endpoint regression assertion.

Restart using Start Demo System.bat. Ask the original question again. The
unmodified sample dataset contains Soap (4 units) and Rice (8 units) below
their threshold of 10; actual answers reflect current workspace records.
