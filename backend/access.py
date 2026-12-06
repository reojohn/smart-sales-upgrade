"""Deployment modes and bounded process-local request protection."""
import hmac
import os
from collections import deque
from threading import Lock, BoundedSemaphore
from time import monotonic
from urllib.parse import urlsplit

MODES={"local","local-demo","demo","owner"}
def mode_from_env():
    mode=os.getenv("SMARTSALES_MODE","").strip() or ("local" if os.getenv("SMARTSALES_LOCAL_DEV")=="1" else "demo")
    if mode not in MODES: raise RuntimeError("Invalid SMARTSALES_MODE.")
    if mode in ("local","local-demo") and os.getenv("SMARTSALES_LOCAL_DEV")!="1":
        raise RuntimeError("Local modes require SMARTSALES_LOCAL_DEV=1.")
    return mode

def workspace(mode):
    return {"phase_version":"8.0","mode":mode,"synthetic":mode in ("demo","local-demo"),
            "read_only":mode=="demo","external_ai_allowed":mode != "demo"}

def credentials_ok(auth, user, password):
    if not auth or getattr(auth,"type",None)!="basic":return False
    return hmac.compare_digest((auth.username or "").encode(),user.encode()) & hmac.compare_digest((auth.password or "").encode(),password.encode())

def origin_ok(origin, host_url, configured, local=False):
    if not origin:return True  # non-browser clients
    allowed=set(configured)
    if local:
        allowed.update(("http://127.0.0.1:3000","http://localhost:3000","http://127.0.0.1:5000","http://localhost:5000"))
    else:
        # Host URL may be http behind TLS reverse proxy; configured HTTPS origin is preferred.
        allowed.add(host_url.rstrip("/"))
    return origin in allowed

def is_api(path):
    return path=="/api" or path.startswith("/api/") or path in ("/add_sales","/add_product_sales")

def permission(mode, method, path, origin, host_url, configured, remote, json_body):
    if mode in ("local","local-demo") and remote not in ("127.0.0.1","::1"):
        return 403,"Local workspace accepts loopback requests only."
    if not is_api(path):return None
    if not origin_ok(origin,host_url,configured,mode in ("local","local-demo")):
        return 403,"Origin not permitted."
    if method in ("GET","HEAD","OPTIONS"):return None
    if mode=="demo" and not (method=="POST" and path=="/api/mistral"):
        return 403,"Public demo is read-only. Explore reports and forecasts without changing records."
    if method in ("POST","PUT","PATCH","DELETE") and not json_body:
        return 415,"Use application/json."
    return None

class Window:
    def __init__(self,limit,seconds=60):
        self.limit=limit;self.seconds=seconds;self.times=deque();self.lock=Lock()
    def take(self,now=None):
        now=monotonic() if now is None else now
        with self.lock:
            while self.times and now-self.times[0]>=self.seconds:self.times.popleft()
            if len(self.times)>=self.limit:return False
            self.times.append(now);return True

public_budget=Window(180)
chat_budget=Window(30)
heavy_slots=BoundedSemaphore(2)
HEAVY={"/api/dashboard","/api/products-dashboard","/api/analytics","/api/mistral"}
