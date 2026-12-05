"""Test bootstrap shared by every suite.

Each conftest used to restate the same twelve env defaults, the same log
directory override and the same path insertions. Four of them also set a
SECRET_KEY shorter than Settings accepts, so those suites could not start at
all. One place now owns the defaults.
"""

from __future__ import annotations

import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Settings rejects anything shorter than 32 characters.
_SECRET_KEY = "test-secret-0123456789abcdef0123456789"

_DEFAULTS = {
    "SECRET_KEY": _SECRET_KEY,
    "NFC_PWD_SECRET": "a" * 64,
    "XENDIT_API_KEY": "test",
    "XENDIT_WEBHOOK_TOKEN": "test",
    "INTERNAL_API_KEY": "test",
    "DEPLOYMENT_TYPE": "DEBUG",
    "DEBUG": "true",
    "SESSION_COOKIE_SECURE": "true",
    "REVERSE_PROXY_PREFIX": "",
    "SHARED_STATIC_DIR": "",
    "SHARED_TEMPLATES_DIR": "",
    "GUEST_DB_PASSWORD": "",
    "API_BASE_URL": "http://api:8008",
    "CACHE_TYPE": "SimpleCache",
}


def apply(*, db: str | None = None, **overrides: str) -> None:
    """Set the test defaults, without overwriting a value already in the environment.

    ``db`` names the SQLite file for a suite that talks to the database.
    """
    for key, value in {**_DEFAULTS, **({"SQLALCHEMY_DATABASE_URI": f"sqlite:////tmp/wbs_{db}_test.db"} if db else {}), **overrides}.items():
        os.environ.setdefault(key, value)


def add_paths(*names: str) -> None:
    """Put repo directories on sys.path, first-listed inserted first.

    Insertion order is the precedence order the original conftests used: the last
    name ends up first, so ``add_paths("shared", "staff-portal")`` makes the
    portal's ``app``/``templating`` modules win over the shared package.
    """
    for name in names:
        sys.path.insert(0, os.path.join(BASE, name))


def quiet_logs() -> None:
    """Send structured logs to /tmp so a test run never writes into the repo."""
    import importlib

    # Imported here because the module only resolves once add_paths("shared") ran.
    module = importlib.import_module("shared.logger")
    setattr(module, "_LOG_DIR", "/tmp/wbs-logs")
