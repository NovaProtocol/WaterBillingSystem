import threading
import time

import pytest

import support

support.apply()
support.add_paths("shared", "staff-portal")
support.quiet_logs()
from app import app
from uvicorn import Config, Server

t = threading.Thread(
    target=Server(Config(app, host="127.0.0.1", port=9103, log_level="warning")).run,
    daemon=True,
)
t.start()
time.sleep(1)


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture
def page(browser):
    p = browser.new_page()
    yield p
    p.close()
