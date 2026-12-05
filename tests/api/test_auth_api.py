"""Authentication API: login, token use, and the negative cases around it."""
import allure
import pytest

from api.client import DummyJsonClient
from utils.schema import assert_matches_schema

pytestmark = [pytest.mark.api, pytest.mark.auth, pytest.mark.regression, allure.feature("Auth API")]


@pytest.mark.smoke
def test_login_returns_tokens(api: DummyJsonClient, settings):
    response = api.login(settings.api_username, settings.api_password)
    assert response.status == 200
    body = response.json()
    assert_matches_schema(body, "login")
    assert body["username"] == settings.api_username
    assert body["accessToken"] != body["refreshToken"]


@pytest.mark.parametrize(
    "username, password",
    [
        pytest.param("emilys", "wrong-password", id="wrong-password"),
        pytest.param("nobody_here", "emilyspass", id="unknown-user"),
        pytest.param("", "", id="empty-credentials"),
    ],
)
def test_login_with_bad_credentials_is_rejected(api: DummyJsonClient, username, password):
    response = api.login(username, password)
    assert response.status == 400
    assert "message" in response.json()
    assert "accessToken" not in response.json()


def test_token_gives_access_to_current_user(api: DummyJsonClient, access_token, settings):
    """access_token is a session fixture: the login happens once and is shared."""
    response = api.me(access_token)
    assert response.status == 200
    assert response.json()["username"] == settings.api_username


@pytest.mark.xfail(reason="Known API gap found on the live site: DummyJSON answers /auth/me "
                          "with 200 even when no token is sent", strict=True)
def test_protected_endpoint_without_token_is_rejected(api: DummyJsonClient):
    """xfail = 'expected to fail': documents a known bug without breaking the build.
    With xfail_strict=true, the day the API starts returning 401 this test turns red
    (XPASS), so someone removes the marker and it becomes a normal check again."""
    response = api.me()
    assert response.status == 401


def test_protected_endpoint_with_invalid_token_is_rejected(api: DummyJsonClient):
    response = api.me("this.is.not.a.valid.token")
    assert response.status == 401
