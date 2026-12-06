# Phase 8.5 — Conversational accuracy refinement

Apply after Phase 8.4. Stop both local servers, back up the project, extract the update at the project root, and replace matching files. Restart using the existing Start Demo System.bat (or Start System.bat for original records). Hard refresh the browser. Keep backend/.env and all JSON data unchanged.

## Changes
- Accept ordinary numbered Markdown list markers and bulleted/bold fact references.
- Keep independent AI commentary while omitting unsupported numeric or technical passages. Known fact references are rendered using the existing server-side labeled fact catalog.
- Include a bounded set of verified financial, recent observed-month, category and stock facts for broad store-performance questions.
- Responses with no usable analysis and unsafe content still fall back safely. No extra provider call or artificial typing delay. Raw provider deltas remain hidden until processing finishes.
- Updated assistant API version and corresponding frontend/startup checks. A separate browser history key prevents older answers from being restored into the new conversation.
- The existing lexical numeric guard is conservative; it does not verify all qualitative claims, associations or spelled-out amounts. A real model may still generate errors. The AI commentary label distinguishes its advice from backend figures.

## Verification
`./.venv/Scripts/python.exe backend/phase8_5_test.py` (10 new tests; mocked provider, synthetic data)
`./.venv/Scripts/python.exe -m unittest backend.phase6_test backend.phase8_assistant_test backend.phase8_2_test backend.phase8_3_test backend.phase8_4_test backend.phase8_5_test` (57 tests, passed in isolated source workspace)

Check http://127.0.0.1:5000/api/assistant/status for assistant_version 8.5.
Ask: Analyze my store's overall performance. What are its strengths and weaknesses?

Live Groq, browser rendering, Windows and full frontend build require local verification.
