import logging
import os
import sys

from fastapi import FastAPI, Request

from shared.errors import install_error_handlers
from shared.logger import attach_sqlite_logging
from shared.middleware import CacheControlMiddleware, RequestIDMiddleware, http_log

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("webhook")


def require_env(*names):
    for name in names:
        if not os.environ.get(name):
            print(f"FATAL: Environment variable {name} is required but not set.")
            sys.exit(1)


require_env("SECRET_KEY", "INTERNAL_API_KEY", "API_BASE_URL", "DEPLOYMENT_TYPE")

app = FastAPI(title="Water Billing Webhook")
_DEBUG_DEPLOY = os.environ.get("DEPLOYMENT_TYPE", "").lower() in ("debug", "development")
app.add_middleware(RequestIDMiddleware)
app.add_middleware(CacheControlMiddleware, is_debug=_DEBUG_DEPLOY)

import routes

app.include_router(routes.router)
install_error_handlers(app)


@app.get("/health")
async def health():
    return {"status": "ok"}


attach_sqlite_logging("webhook")



app.middleware("http")(http_log())
