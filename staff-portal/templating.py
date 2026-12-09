"""Staff portal templates: local files first, shared files second."""

import os

import staff_auth

from shared.templating import build_templates, format_datetime

templates = build_templates(
    local_dir=os.path.join(os.path.dirname(__file__), "templates"),
    extra_globals={"current_user": staff_auth.current_user},
    filters={"datetimeformat": format_datetime},
)
