"""API fixtures. No browser is started for these tests.

Playwright's APIRequestContext sends HTTP requests directly (like the `requests` library),
with a base URL and default headers set once.
"""
import pytest
from playwright.sync_api import Playwright

from api.client import DummyJsonClient
from config.settings import Settings


@pytest.fixture(scope="session")
def api_request_context(playwright: Playwright, settings: Settings):
    context = playwright.request.new_context(
        base_url=settings.api_base_url,
        extra_http_headers={"Accept": "application/json"},
    )
    yield context
    context.dispose()           # teardown: close connections once all API tests are done


@pytest.fixture(scope="session")
def api(api_request_context) -> DummyJsonClient:
    return DummyJsonClient(api_request_context)


@pytest.fixture(scope="session")
def access_token(api: DummyJsonClient, settings: Settings) -> str:
    """Logs in once and shares the token with every test that needs auth."""
    response = api.login(settings.api_username, settings.api_password)
    assert response.status == 200, f"Login for test setup failed: {response.status} {response.text()}"
    return response.json()["accessToken"]
