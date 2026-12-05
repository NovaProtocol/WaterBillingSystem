import pytest

import support

support.apply()
support.add_paths("customer-portal")
support.quiet_logs()
from app import app
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
