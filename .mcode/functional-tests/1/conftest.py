"""Fixtures for the milestone 1 functional tests.

Prerequisite: the application started through the target lifecycle
(postgres, rabbitmq, redis and the eShop services on their launchSettings ports).
Set FT_CAPTURE_DIR to keep the verbatim responses each test observed.
"""

import json
import os
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))

import ft_common as ft  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def app_is_up():
    for base in (ft.IDENTITY, ft.CATALOG, ft.ORDERING, ft.WEBHOOKS):
        response = requests.get(f"{base}/health", timeout=ft.TIMEOUT)
        assert response.status_code == 200, f"{base} is not healthy: {response.status_code}"


@pytest.fixture(scope="session")
def alice():
    return ft.User("alice")


@pytest.fixture(scope="session")
def bob():
    return ft.User("bob")


@pytest.fixture(scope="session")
def receiver():
    server = ft.WebhookReceiver()
    yield server
    server.close()


@pytest.fixture
def capture(request):
    """capture(status, output, request_body=None) stores what the test observed."""

    def _capture(status, output, request_body=None):
        directory = os.environ.get("FT_CAPTURE_DIR")
        if not directory:
            return
        os.makedirs(directory, exist_ok=True)
        stem = os.path.join(directory, request.node.name)
        if not isinstance(output, str):
            output = json.dumps(output)
        with open(stem + ".status", "w") as handle:
            handle.write(str(status))
        with open(stem + ".out", "w") as handle:
            handle.write(output)
        if request_body is not None:
            with open(stem + ".req", "w") as handle:
                handle.write(request_body if isinstance(request_body, str) else json.dumps(request_body))

    return _capture
