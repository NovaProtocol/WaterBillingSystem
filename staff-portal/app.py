import logging
import os
import sys

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from shared.config import shared_static_dir
from shared.errors import install_error_handlers
from shared.logger import attach_sqlite_logging
from shared.middleware import CacheControlMiddleware, RequestIDMiddleware, http_log

_TITLES = {
    400: "Bad Request", 401: "Unauthorized", 403: "Forbidden", 404: "Not Found",
    405: "Method Not Allowed", 408: "Request Timeout", 429: "Too Many Requests",
    500: "Internal Server Error", 502: "Bad Gateway", 503: "Service Unavailable", 504: "Gateway Timeout",
}

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("staff-portal")


def require_env(*names):
    for name in names:
        if not os.environ.get(name):
            print(f"FATAL: Environment variable {name} is required but not set.")
            sys.exit(1)


require_env("SECRET_KEY", "INTERNAL_API_KEY", "API_BASE_URL", "DEPLOYMENT_TYPE")

app = FastAPI(title="Water Billing Staff Portal")

app.mount("/static", StaticFiles(directory=shared_static_dir()), name="static")

_DEBUG_DEPLOY = os.environ.get("DEPLOYMENT_TYPE", "").lower() in ("debug", "development")



import routes

app.include_router(routes.router)

# Parity with the old Flask endpoints: url_for('staff_blueprint.x') and
# request.endpoint == 'staff_blueprint.x' in templates.
for route in routes.router.routes:
    if getattr(route, "name", None):
        route.name = "staff_blueprint." + route.name

app.add_middleware(RequestIDMiddleware)
app.add_middleware(CacheControlMiddleware, is_debug=_DEBUG_DEPLOY)
install_error_handlers(app)


@app.get("/health")
async def health():
    return {"status": "ok"}


from templating import templates as _templates


def _err(request: Request, code: int, title: str, msg: str):
    accept = request.headers.get("accept", "")
    if "application/json" in accept and "text/html" not in accept:
        return JSONResponse({"error": {"code": _TITLES.get(code, "Error"), "message": msg, "request_id": getattr(request.state, "request_id", "")}}, status_code=code)
    return _templates.TemplateResponse(request, "common/error.html", {"code": code, "title": title, "message": msg}, status_code=code)


attach_sqlite_logging("staff-portal")



@app.middleware("http")
async def staff_session_middleware(request: Request, call_next):
    from staff_auth import clear_staff, set_staff

    set_staff(request)
    try:
        response = await call_next(request)
    finally:
        clear_staff()
    return response


app.middleware("http")(http_log())
