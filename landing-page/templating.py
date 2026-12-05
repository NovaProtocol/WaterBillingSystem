"""Landing page templates: local files first, shared files second."""

import os

from shared.templating import build_templates

templates = build_templates(
    local_dir=os.path.join(os.path.dirname(__file__), "templates"),
    extra_globals={"get_flashed_messages": lambda with_categories=None: []},
)
