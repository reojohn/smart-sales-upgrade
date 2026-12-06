# ==================== IMPORT LIBRARIES ====================
# Import all necessary libraries for backend, AI, and serving frontend
from flask import Flask, request, jsonify, send_from_directory, redirect, g, Response, stream_with_context  # Flask web framework
from flask_cors import CORS  # Enable cross-origin requests from React frontend
import json  # Read/write JSON files for data storage
import os  # Handle file paths and directories
from pathlib import Path
import sys
# Support both python backend/app.py and gunicorn app:app.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.storage import JsonStore, StorageError, InputError, MissingError, ConflictError
from backend import ledger
from backend.services import BusinessService
from backend.api import create_api
from backend.forecasting import forecast, product_forecasts
from dotenv import load_dotenv
from backend import assistant, analytics, access, demo, planning
import tempfile

# ==================== CONFIGURATION ====================

# Initialize Flask app
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env", override=False)
MODE = access.mode_from_env()
WORKSPACE = access.workspace(MODE)
OWNER_USER = os.getenv("SMARTSALES_OWNER_USER", "owner")
OWNER_PASSWORD = os.getenv("SMARTSALES_OWNER_PASSWORD", "")
if MODE == "owner" and (len(OWNER_PASSWORD)<16 or not os.getenv("SMARTSALES_DATA_DIR")):
    raise RuntimeError("Owner mode requires SMARTSALES_DATA_DIR and an owner password of at least 16 characters.")
DEMO_TEMP = tempfile.TemporaryDirectory(prefix="smartsales-demo-") if MODE == "demo" else None
DATA_DIR = (Path(DEMO_TEMP.name) if MODE == "demo" else BASE_DIR.parent / ".demo-data" if MODE == "local-demo"
            else Path(os.environ.get("SMARTSALES_DATA_DIR", str(BASE_DIR.parent / ".local-data")))).expanduser().resolve()

REPORTING_VERSION = "7.1"
app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
LOCAL_DEV = MODE in ("local","local-demo")

# Enable CORS so frontend (React) can make API calls to backend
allowed_origins = [origin.strip() for origin in os.environ.get("SMARTSALES_CORS_ORIGINS", "").split(",") if origin.strip()]
if allowed_origins:
    CORS(app, resources={r"/*": {"origins": allowed_origins}})

@app.get("/api/health")
def health():
    state = store.snapshot()
    return jsonify({"status": "ok", "service": "smartsales", "storage_schema": state["schema_version"], "storage_revision": state["revision"], "reporting_version": REPORTING_VERSION, **WORKSPACE})


store = demo.prepare_demo(DATA_DIR) if WORKSPACE["synthetic"] else JsonStore(DATA_DIR)
app.register_blueprint(create_api(store, BusinessService(store)))

@app.get("/api/workspace")
def workspace_status():
    return jsonify(WORKSPACE)

@app.before_request
def protect_workspace():
    if MODE == "owner" and not access.credentials_ok(request.authorization,OWNER_USER,OWNER_PASSWORD):
        return jsonify(error="Store owner authentication required."),401,{"WWW-Authenticate": 'Basic realm="SmartSales owner", charset="UTF-8"'}
    problem=access.permission(MODE, request.method, request.path, request.headers.get("Origin"),
        request.host_url, allowed_origins, request.remote_addr, request.is_json)
    if problem:
        code,message=problem
        return jsonify(error=message),code
    if MODE=="demo" and access.is_api(request.path) and request.method!="OPTIONS":
        if not access.public_budget.take() or (request.path=="/api/mistral" and not access.chat_budget.take()):
            return jsonify(error="Demo is busy. Please try again in a minute."),429,{"Retry-After":"60"}
        if request.path in access.HEAVY:
            if not access.heavy_slots.acquire(blocking=False):
                return jsonify(error="Demo is preparing another analysis. Retry shortly."),503,{"Retry-After":"3"}
            g.demo_slot=True

@app.teardown_request
def release_demo_slot(error=None):
    if g.pop("demo_slot",False):access.heavy_slots.release()

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Referrer-Policy"]="same-origin"
    if access.is_api(request.path) or MODE=="owner":
        response.headers["Cache-Control"]="no-store"
    return response

@app.errorhandler(413)
def too_large(error):
    return jsonify(error="Request exceeds the 1 MB limit."),413

@app.errorhandler(ConflictError)
def conflict(error):
    return jsonify(error=str(error)), 409

@app.errorhandler(InputError)
def invalid_input(error):
    return jsonify(error=str(error)), 400

@app.errorhandler(MissingError)
def missing_record(error):
    return jsonify(error=str(error)), 404

@app.errorhandler(StorageError)
def storage_failure(error):
    app.logger.error("Storage unavailable: %s", error)
    return jsonify(error="Storage unavailable. Check backend logs and backups."), 503

def load_json_file(filename, default):
    # No silent empty-data fallback on corruption.
    return store.read(filename)

# ==================== SERVE REACT STATIC FILES ====================
# Serve the React frontend build files from the backend
FRONTEND_BUILD_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "frontend", "build")
)

# Serve JavaScript files from React build
@app.route('/static/js/<path:filename>')
def serve_js(filename):
    return send_from_directory(os.path.join(FRONTEND_BUILD_DIR, "static/js"), filename)

# Serve CSS files from React build
@app.route('/static/css/<path:filename>')
def serve_css(filename):
    return send_from_directory(os.path.join(FRONTEND_BUILD_DIR, "static/css"), filename)

# Serve media files (images, fonts)
@app.route('/static/media/<path:filename>')
def serve_media(filename):
    return send_from_directory(os.path.join(FRONTEND_BUILD_DIR, "static/media"), filename)

# Generic static file handler for safety
@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory(os.path.join(FRONTEND_BUILD_DIR, "static"), filename)

# Local development never serves the potentially stale compiled React build.
@app.before_request
def local_frontend_guard():
    if not LOCAL_DEV:
        return None
    if request.endpoint in {"serve_js", "serve_css", "serve_media", "serve_static"}:
        return jsonify(error="Compiled frontend disabled in local mode. Use http://127.0.0.1:3000/."), 404
    if request.endpoint == "serve_react" and request.method in {"GET", "HEAD"}:
        path = request.path
        if path in {"/", "/dashboard", "/product_predictions", "/chatbot", "/inventory", "/transactions", "/movements", "/entry", "/settings", "/analytics", "/model-performance", "/reports"}:
            return redirect("http://127.0.0.1:3000" + path, code=302)
        # Unknown API paths should retain their normal JSON 404 response.
        if path == "/api" or path.startswith("/api/"):
            return jsonify(error="API endpoint not found"), 404
        return jsonify(error="Local Flask server is API-only. Open http://127.0.0.1:3000/."), 404
    return None

if LOCAL_DEV:
    print("LOCAL API ONLY: http://127.0.0.1:5000/api/health")
    print("REACT FRONTEND: http://127.0.0.1:3000/")
else:
    print("SERVING REACT FROM:", FRONTEND_BUILD_DIR)

@app.route("/api/dashboard")
def dashboard():
    horizon = request.args.get("horizon", "1")
    if horizon not in ("1", "3", "6"):
        raise InputError("Horizon must be 1, 3, or 6 months.")
    state = store.snapshot()
    rows = state["data"]["sales_data.json"]
    current = ledger.today()[:7]
    inputs, derived, note = ledger.forecast_inputs(state["data"], current)
    result = forecast(inputs, int(horizon))
    # Cached result must not be mutated.
    result = {**result, "message": (result["message"]+" "+note).strip()}
    value = result["prediction"]
    plan = planning.local_guidance(planning.context(state, int(horizon), result, current=current))
    recommendation = plan["outlook"]
    return jsonify(months=[r["month"] for r in rows], sales=[r["sales"] for r in rows],
        records=rows, revision=state["revision"], prediction=value, recommendation=recommendation,
        transaction_months=derived, forecasting_data_note=note, planning=plan,
        planning_ai_available=(MODE != "demo" and assistant.external_allowed() and bool(assistant.provider_config()[1])),
        # Legacy clients receive the selected forecast, not falsely attributed model values.
        linear_regression_prediction=value if result["selected_model"]=="Linear Regression" else None,
        timeseries_prediction=value if result["selected_model"] in ("ARIMA","SARIMA") else None,
        forecast=result)

@app.post("/api/forecast-planning")
def forecast_planning():
    # Existing access middleware blocks public-demo POSTs to this route.
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or type(body.get("horizon")) is not int or body["horizon"] not in (1,3,6):
        raise InputError("Horizon must be 1, 3, or 6 months.")
    if type(body.get("revision")) is not int or type(body.get("allow_external", False)) is not bool or type(body.get("refresh", False)) is not bool:
        raise InputError("Invalid planning request.")
    state = store.snapshot()
    if body["revision"] != state["revision"]:
        raise ConflictError("Saved records changed. Reload the forecast before requesting guidance.")
    result = planning.generate(state, body["horizon"], allow_external=body.get("allow_external",False),
                               public=MODE=="demo", refresh=body.get("refresh",False))
    return jsonify(result)

@app.route("/api/products-dashboard")
def products_dashboard():
    products=ledger.product_inputs(store.snapshot()["data"])
    forecasts=product_forecasts(products)
    by_id={r["id"]:r for r in products}
    return jsonify(predictions=[{**r,
        **{k:by_id[r["id"]][k] for k in ("sku","category","unit_cost_cents","unit_price_cents","low_stock_threshold","transaction_demand_history")},
        "demand_history":by_id[r["id"]]["manual_demand_history"]} for r in forecasts])

@app.get("/api/analytics")
def analytics_report():
    horizon = request.args.get("horizon", "1")
    if horizon not in ("1", "3", "6"):
        raise InputError("Horizon must be 1, 3, or 6.")
    snapshot = analytics.report_snapshot(store.snapshot(), request.args.get("start") or None,
                   request.args.get("end") or None, int(horizon), request.args.get("scope", "business"))
    response = jsonify({**snapshot, "reporting_version": REPORTING_VERSION, "synthetic":WORKSPACE["synthetic"]})
    response.headers["Cache-Control"] = "no-store"
    return response

@app.get("/api/assistant/status")
def assistant_status():
    return jsonify({**assistant.status(), "planning_version": planning.VERSION, **({"configured":False,"external_enabled":False} if MODE == "demo" else {})})

@app.route("/api/mistral", methods=["POST"])
def mistral_chat():
    if request.content_length is not None and request.content_length > assistant.MAX_BODY:
        return jsonify(error="Assistant request is too large."), 413
    # Limit the read even when the client does not supply a content length.
    raw = request.stream.read(assistant.MAX_BODY + 1)
    if len(raw) > assistant.MAX_BODY:
        return jsonify(error="Assistant request is too large."), 413
    try:
        body = json.loads(raw)
    except (ValueError, UnicodeError):
        raise InputError("Send valid JSON.") from None
    assistant.parse_body(body)
    if MODE == "demo":
        body={**body,"allow_external":False,"history":[]}
    snapshot=store.snapshot()
    def label(result):
        return assistant.demo_reply(result, public=MODE=="demo") if WORKSPACE["synthetic"] else result
    if "application/x-ndjson" in request.headers.get("Accept",""):
        def events():
            for event in assistant.stream_response(body,snapshot):
                if event["type"]=="final":event={**event,"result":label(event["result"])}
                yield json.dumps(event,ensure_ascii=False)+"\n"
        return Response(stream_with_context(events()),mimetype="application/x-ndjson",headers={"X-Accel-Buffering":"no","Cache-Control":"no-store"})
    return jsonify(label(assistant.respond(body,snapshot)))

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_react(path):
    # If request is for API endpoint, return 404
    if path.startswith('api/'):
        return jsonify({"error": f"API endpoint '/{path}' not found"}), 404

    # Serve static files if they exist
    full_path = os.path.join(FRONTEND_BUILD_DIR, path)
    if path != "" and os.path.isfile(full_path):
        return send_from_directory(FRONTEND_BUILD_DIR, path)

    # Serve React index.html for all other frontend routes
    index_path = os.path.join(FRONTEND_BUILD_DIR, 'index.html')
    if os.path.isfile(index_path):
        return send_from_directory(FRONTEND_BUILD_DIR, 'index.html')
    else:
        return "React build not found", 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host=os.environ.get("SMARTSALES_HOST", "127.0.0.1"), port=port, debug=False)
