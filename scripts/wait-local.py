"""Direct loopback readiness checks. No system proxy or external requests."""
import json
import os
import sys
import time
from urllib.error import HTTPError
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

opener = build_opener(ProxyHandler({}), NoRedirect())

def check_health(port):
    url = f"http://127.0.0.1:{port}/api/health"
    with opener.open(Request(url, headers={"Accept": "application/json"}), timeout=4) as response:
        if response.status != 200:
            raise RuntimeError(f"Health status {response.status}")
        data = json.load(response)
        if data.get("status") != "ok" or data.get("service") != "smartsales":
            raise RuntimeError("Unexpected SmartSales health response")
        expected = "local-demo" if os.getenv("SMARTSALES_START_DEMO")=="1" else "local"
        if data.get("phase_version")!="8.0" or data.get("mode")!=expected:
            raise RuntimeError(f"Expected Phase 8 {expected} backend. Restart with the correct launcher.")

def check_reporting(port):
    url = f"http://127.0.0.1:{port}/api/analytics?scope=business"
    try:
        with opener.open(Request(url, headers={"Accept": "application/json"}), timeout=12) as response:
            data = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            raise RuntimeError(f"Reporting endpoint missing on port {port}. Apply Phase 7.1 to the active project and restart both servers.") from error
        raise
    if data.get("reporting_version") != "7.1" or data.get("scope") != "business" or "summary" not in data:
        raise RuntimeError("Reporting backend version mismatch. Apply Phase 7.1 to this project and restart.")

def check_assistant(port):
    url = f"http://127.0.0.1:{port}/api/assistant/status"
    with opener.open(Request(url, headers={"Accept": "application/json"}), timeout=4) as response:
        data = json.load(response)
        if data.get("assistant_version") != "8.6":
            raise RuntimeError("Assistant backend version mismatch; apply Phase 8.6 and restart.")
        if data.get("planning_version") != "8.7":
            raise RuntimeError("Forecast planning backend version mismatch; apply Phase 8.7 and restart.")
        if not isinstance(data.get("configured"), bool):
            raise RuntimeError("Invalid assistant status response")

def check_frontend():
    with opener.open(Request("http://127.0.0.1:3000/", headers={"Accept": "text/html"}), timeout=5) as response:
        if response.status != 200 or "text/html" not in response.headers.get("Content-Type", ""):
            raise RuntimeError("React page not available")
        html = response.read(2_000_000)
        if b'id="root"' not in html and b"id='root'" not in html:
            raise RuntimeError("React root element missing")
    check_health(3000)
    check_assistant(3000)
    check_reporting(3000)

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("backend", "frontend"):
        print("Usage: wait-local.py backend|frontend")
        return 2
    mode = sys.argv[1]
    deadline = time.monotonic() + (90 if mode == "backend" else 240)
    last = None
    while time.monotonic() < deadline:
        try:
            if mode == "backend":
                check_health(5000)
                check_assistant(5000)
                check_reporting(5000)
            else:
                check_frontend()
            print(f"OK: {mode} ready.", flush=True)
            return 0
        except (OSError, ValueError, RuntimeError) as error:
            last = error
            time.sleep(2)
    print(f"ERROR: {mode} did not become ready: {last}", flush=True)
    print("Check the corresponding server terminal.", flush=True)
    return 1

if __name__ == "__main__":
    raise SystemExit(main())
