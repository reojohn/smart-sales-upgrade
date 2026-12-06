SmartSales local startup fix (Phase 4)
=====================================
Close all existing SmartSales terminal windows. Back up your current project.
Extract this ZIP directly into the folder containing Start System.bat and
replace the listed files. Do not delete your JSON data or .git directory.

Double-click Start System.bat. It starts Flask on 127.0.0.1:5000 and React
on 127.0.0.1:3000, waits for both and checks that the frontend proxy can
reach the backend before opening the browser. Only port 3000 is the UI.

Open http://127.0.0.1:3000/dashboard to verify the model metrics and Business
operations. If you navigate to the local Flask UI paths, Flask redirects
to the React development server instead of serving frontend/build.
Production static serving is unchanged (SMARTSALES_LOCAL_DEV is set only
by the local launcher). Do not set this variable on Render.

The CRA workaround is specific to react-scripts 5.0.1. It supplies a valid
allowedHosts entry for the explicit loopback host, retains host validation
and the package.json proxy, and does not edit node_modules. Phase 5 Vite
migration should remove the workaround and replace the launcher.

Optional diagnostic in Git Bash from the project root:
  cd frontend
  node scripts/start-local.cjs --check
  cd ..
  curl -H "Accept: application/json" http://127.0.0.1:3000/api/health
  curl -I http://127.0.0.1:5000/dashboard

If startup fails, keep the server windows open and inspect their output.
No real JSON data, dependencies, .env, Git metadata or compiled build is
included in this fix.
