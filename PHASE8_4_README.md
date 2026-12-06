# SmartSales Phase 8.4 — AI accuracy and data grounding

Apply on top of Phase 8.3 (Groq update). Stop both servers, back up the project, extract into its root and replace matching files. Restart with your existing Start Demo System.bat or Start System.bat. No new dependencies, no changes to BAT files, credentials, original/demo JSON records, or forecasting algorithms.

## Changes
- The backend keeps precise integer centavo storage, but exposes only clearly labeled peso-denominated amounts in the assistant context.
- Server computes revenue, gross profit, known-cost margins, category shares, observed monthly growth and other ratios. Missing cost or incomplete period information remains explicit.
- Groq receives bounded labeled fact references; it chooses the facts relevant to its explanation. The backend inserts the complete labels and numbers into a separate Verified figures section.
- The output gate rejects raw digit/currency/percentage claims, invalid fact references, common technical terms and incomplete completions. Unsupported output triggers the existing local fallback (including an overview for store-performance questions).
- Provider streaming is retained internally, but unchecked generated text is buffered. The browser displays genuine progress status and the final checked answer, not incremental unverified text.
- Older saved chat histories are not loaded into the new 8.4 conversation key. They are not deleted. Old assistant figures are stripped from conversation context.
- Local revenue forecast replies use plain-language planning readiness. The provider no longer receives algorithm names or evaluation error metrics.
- Frontend supports ordered lists and displays legacy inline line-break tags as separators. No raw HTML injection.
- Startup readiness checker expects assistant version 8.4.

## Verification
Run in Git Bash from the project root:
```
./.venv/Scripts/python.exe backend/phase8_4_test.py
```
A total of 41 offline assistant regression tests (including 8 new tests) passed during preparation, with mocked provider calls. Python compilation and JSX parsing passed. Full Windows/Flask integration, production build and live Groq behavior were not tested in the preparation environment.

Status: http://127.0.0.1:5000/api/assistant/status
Expected: assistant_version 8.4, configured true (if API key present), external_enabled true in configured local demo, streaming true, validated_final true.

Try: Analyze my store's overall performance. What are its strengths and weaknesses?
For the original untouched synthetic sample generated in December 2026, all-time transaction revenue is PHP 520,846.00, known-cost gross profit PHP 162,575.50, margin 31.21%, November 2026 revenue PHP 15,009.00, Pantry revenue PHP 177,845.00, and leading two categories account for 61.94% of revenue. Your results may differ if you edited the demo data.

## Limitations
The validator checks a restricted reference format and blocks obvious unsupported numeric text; it does not prove all qualitative statements, spelled-out numerical assertions or recommendations are correct. It may reject otherwise reasonable responses, and a valid fact may be irrelevant to the question. Numerical recommendations outside the supplied facts (e.g. a custom budget allocation) are not guaranteed. Review the saved-data figures and recommendations before making business decisions. Public demo external AI remains disabled.
