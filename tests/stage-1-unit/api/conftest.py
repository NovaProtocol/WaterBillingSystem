import os

import pytest

import support

support.apply(db='api')
support.add_paths("api", "shared")
support.quiet_logs()

import pathlib

from app import app
from fastapi.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def _clean_test_db():
    uri = os.environ["SQLALCHEMY_DATABASE_URI"]
    path = uri.removeprefix("sqlite:///")
    pathlib.Path(path).unlink(missing_ok=True)
    yield


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c
