# SmartSales — Phase 1 update

## Apply to the existing Git clone (recommended)
1. Stop the existing frontend and backend processes. Back up the entire local clone, including `.git`, outside the project folder. Keep that backup private because the old code contains a credential.
2. Extract the **Phase1_Update** archive into the existing project root, overwriting the matching source/config files. It has no `.git`, no JSON records, no `.env`, no installed dependencies, and no generated build. Do not delete the original clone. If you have made further source edits since the upload, compare the files before replacing them.
3. In Git Bash, from the root, run `git status` and check that the branch is `portfolio-optimization`. If it is not, switch to your existing branch or create it before committing.
4. Untrack the generated dependencies and build without removing them from your disk:
   ```
   git rm -r --cached --ignore-unmatch -- node_modules frontend/node_modules backend/node_modules venv .venv backend/venv frontend/build
   git status --short
   ```
   Do not force this command if Git reports conflicts; inspect the status first. The ignore file prevents future additions. This does NOT remove old commits. Do not push yet.
5. Install Python 3.12 (recommended; 3.11–3.13 supported by the launcher) and Node.js 22 LTS with npm, if not installed. Open a new terminal after installation. Double-click `Start System.bat` in the project root. The first start requires internet for dependencies.
6. The frontend opens at http://localhost:3000 (or http://127.0.0.1:3000) and the backend at http://127.0.0.1:5000/api/health. Close both server windows to stop. If installation fails, review the printed error; if dependency folders from the old clone are corrupt, remove only the generated dependency folder and reinstall.
7. After the first successful npm install, retain `frontend/package-lock.json` for future reproducible installations. No lockfile could be generated in the offline preparation environment.
8. From Git Bash with both servers stopped or running, run the offline Flask smoke test:
   ```
   ./.venv/Scripts/python.exe backend/phase1_smoke_test.py
   ```
   The test uses temporary data and mocks the AI network call. Verify the dashboard, inventory, and selling/restocking on localhost before proceeding.

## Secrets
The old Mistral key must be revoked/rotated, even if the code is no longer public. Copy `backend/.env.example` to `backend/.env` and put a newly generated key in `MISTRAL_API_KEY` only if you want AI enabled locally. Do not paste the key into chat or commit it. Without a key the chatbot returns a configuration message; other features work independently. The old live service may need its own updated secret configuration/code when rotating the old key; coordinate that separately. No keys were tested or rotated here.
The original Git history can still contain secrets. Do not push/transfer it before reviewing/sanitizing history.

## Data
The launcher creates `.local-data` from the current checkout's four backend JSON files only if a local copy is missing. Existing local edits are retained. `.local-backups/original-seed` holds the initial seed copy and a timestamped backup is made before each launch. Keep these directories private. Do not run two instances against the same JSON files. Robust transactional writes/locking remain Phase 2.
The recovered-source archive includes the recovered original JSON records; use it only as a separate reference or fresh working copy. It is not a complete archive of the original Git history.

## Development vs production
The frontend now uses relative API paths; the CRA dev proxy forwards requests to localhost:5000. Production same-origin Flask serving still uses the original `frontend/build` convention. Flask binds loopback and disables debug when launched directly. The legacy Express backend is retained but never started by the launcher. Do not deploy this patch yet; the production build must be regenerated in Render (since generated builds are ignored) and persistent storage/authentication must be addressed later. A separately hosted frontend would require a deliberate reverse-proxy or API configuration.
Mistral uses environment-only credentials, Bearer authentication, request timeouts and sanitized upstream errors. The model and endpoint remain unchanged. The missing read-only `/api/products` route now returns the shape already expected by HomePage.
The UI, forecast calculations, JSON record format and existing write routes are retained. The old manual diagnostics are guarded against running at import. No full runtime, Windows startup, dependency resolution, production build, or vulnerability audit has been verified in the preparation environment. No live endpoint was called.
