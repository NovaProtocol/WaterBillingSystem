"""One Jinja environment per portal, built the same way every time.

Every portal had its own copy of the same 30 lines: a choice loader that puts the
portal's templates ahead of the shared ones, a ``url_for`` that walks the router,
and a ``config`` global. They had drifted: one had an error message nobody else
had, one had a fake ``get_flashed_messages``, one added a date filter.
"""

from __future__ import annotations

import datetime
import importlib
import os
from collections.abc import Callable
from typing import Any

from fastapi.templating import Jinja2Templates
from jinja2 import ChoiceLoader, Environment, FileSystemLoader, select_autoescape

from shared.config import shared_templates_dir


def reverse_url(router: Any, name: str, **params: str) -> str:
    """Turn a route name into a path, filling ``{placeholders}``.

    Raises rather than returning a broken URL: a typo in a template should fail
    loudly at render time, not produce a link to nowhere.
    """
    for route in router.routes:
        if getattr(route, "name", None) == name:
            path = route.path_format
            for key, value in params.items():
                path = path.replace("{" + key + "}", str(value))
            return path
    raise RuntimeError(f"url_for: unknown endpoint {name!r} (typo or unregistered route)")


def format_datetime(ts: Any) -> str:
    """Render a timestamp to minutes, or an empty string when it is unusable."""
    if not ts:
        return ""
    try:
        return datetime.datetime.strptime(str(ts)[:19], "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return ""


def _router(module_name: str) -> Any:
    """Resolve the router at call time: routes imports this module, so a top-level
    import of routes here would be a cycle."""
    return importlib.import_module(module_name).router


def build_templates(
    *,
    router_module: str = "routes",
    local_dir: str,
    extra_globals: dict[str, Any] | None = None,
    filters: dict[str, Callable[..., Any]] | None = None,
) -> Jinja2Templates:
    """Environment with the portal's templates ahead of the shared ones."""
    env = Environment(
        loader=ChoiceLoader(
            [FileSystemLoader(local_dir), FileSystemLoader(shared_templates_dir())]
        ),
        autoescape=select_autoescape(["html", "xml"]),
    )
    env.globals["url_for"] = lambda name, **params: reverse_url(
        _router(router_module), name, **params
    )
    env.globals["config"] = {
        "DEBUG_ENABLED": os.environ.get("DEBUG", "false").lower() in ("true", "1", "yes")
    }
    env.globals.update(extra_globals or {})
    env.filters.update(filters or {})
    return Jinja2Templates(env=env)
