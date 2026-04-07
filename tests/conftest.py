from __future__ import annotations

from werkzeug.test import Client
from werkzeug.wrappers import Response
import pytest

from convertparty.app import create_app


@pytest.fixture
def app(tmp_path):
    return create_app(state_dir=tmp_path / "runtime", start_workers=False)


@pytest.fixture
def client(app):
    return Client(app, Response)


@pytest.fixture
def storage(app):
    return app.storage
