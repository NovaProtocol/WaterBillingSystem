"""Templates, docs config and vendored static files stay local.

The app used to load its theme, Leaflet and Font Awesome from the shared CDN.
This test fails if a CDN URL returns or a referenced local vendor file is missing.
"""

from __future__ import annotations

import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[3]
CDN_DOMAIN = "cdn." + "projectnova" + ".download"
INTERNAL_DOMAIN = "projectnova" + ".download"

TEMPLATES = [
    "shared/templates/common/base.html",
    "landing-page/templates/landing/base.html",
    "customer-portal/templates/customer/app.html",
]

REQUIRED_ASSETS = [
    "shared/static/common/vendor/font/6.7.2/all.min.css",
    "shared/static/common/vendor/font/webfonts/fa-solid-900.woff2",
    "shared/static/common/vendor/font/webfonts/fa-brands-400.woff2",
    "shared/static/common/vendor/leaflet/1.9.4/leaflet.css",
    "shared/static/common/vendor/leaflet/1.9.4/leaflet.js",
    "shared/static/common/vendor/leaflet/1.9.4/images/marker-icon.png",
    "shared/static/common/vendor/wbs/theme.css",
    "shared/static/common/vendor/wbs/mobile.css",
]


def test_templates_use_local_vendor_assets() -> None:
    text = "\n".join((BASE / rel).read_text() for rel in TEMPLATES)
    assert CDN_DOMAIN not in text
    assert "preconnect" not in text
    assert "/static/common/vendor/font/6.7.2/all.min.css" in text
    assert "/static/common/vendor/wbs/theme.css" in text
    assert "/static/common/vendor/leaflet/1.9.4/leaflet.js" in text

    for ref in set(re.findall(r"/static/common/vendor/[^\"'?]+", text)):
        assert (BASE / "shared/static" / ref.removeprefix("/static/")).is_file(), ref


def test_vendor_assets_exist() -> None:
    for rel in REQUIRED_ASSETS:
        assert (BASE / rel).is_file(), rel
    theme = (BASE / "shared/static/common/vendor/wbs/theme.css").read_text()
    assert INTERNAL_DOMAIN not in theme
    assert "/static/landing/img/bg.jpg" in theme


def test_docs_config_has_no_external_cdn() -> None:
    config = (BASE / "documentation/mkdocs.yml").read_text()
    assert "https://" not in config.replace(
        "https://novaprotocol.github.io/WaterBillingSystem/", ""
    ).replace("https://github.com/NovaProtocol/WaterBillingSystem", "")
    for page in (BASE / "documentation/docs").rglob("*.md"):
        assert INTERNAL_DOMAIN not in page.read_text(), page
