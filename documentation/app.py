import logging
import os
import sys
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from shared.logger import attach_sqlite_logging
from shared.middleware import CacheControlMiddleware, http_log


def require_env(*names):
    for name in names:
        if not os.environ.get(name):
            print(f"FATAL: Environment variable {name} is required but not set.")
            sys.exit(1)


require_env("SECRET_KEY", "DEPLOYMENT_TYPE")

SITE_DIR = Path(__file__).resolve().parent / "site"

app = FastAPI(title="Water Billing Docs")
_DEBUG_DEPLOY = os.environ.get("DEPLOYMENT_TYPE", "").lower() in ("debug", "development")
app.add_middleware(CacheControlMiddleware, is_debug=_DEBUG_DEPLOY)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/")
async def index():
    return FileResponse(SITE_DIR / "index.html")


@app.get("/{path:path}")
async def serve_docs(path: str):
    if not path:
        path = "index.html"
    parts = path.rstrip("/")
    candidates = [parts, os.path.join(parts, "index.html"), parts + ".html"]
    for c in candidates:
        full = os.path.normpath(os.path.join(str(SITE_DIR), c))
        if (full == str(SITE_DIR) or full.startswith(str(SITE_DIR) + os.sep)) and os.path.isfile(
            full
        ):
            return FileResponse(full)
    return JSONResponse({"error": "Not found"}, status_code=404)


attach_sqlite_logging("documentation")



app.middleware("http")(http_log())
