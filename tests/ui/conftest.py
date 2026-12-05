"""UI fixtures: page objects, logged-in state and test-data factories.

pytest-playwright already provides these fixtures (you never create a browser yourself):
    playwright  (session)  -> the Playwright instance
    browser     (session)  -> one browser per worker, chosen with --browser chromium|firefox|webkit
    context     (function) -> a NEW, clean browser context per test (own cookies + storage)
    page        (function) -> a new tab in that context
    base_url    (session)  -> from pytest.ini or --base-url

Fixture SCOPE decides how long a fixture lives:
    function (default) - new for every test       -> isolation
    module             - once per test file
    session            - once per run / per xdist worker -> speed (e.g. login once)
"""
import allure
import pytest
from playwright.sync_api import Browser, Page

from config.settings import SETTINGS
from data.test_data import Users
from pages.cart_page import CartPage
from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage


# ---------- browser setup ----------
@pytest.fixture(scope="session", autouse=True)
def _use_data_test_attribute(playwright):
    """Sauce Demo marks elements with data-test="..."; make page.get_by_test_id() use it."""
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    """OVERRIDES pytest-playwright's fixture of the same name: settings for every new context."""
    return {**browser_context_args, "viewport": {"width": 1400, "height": 900}}


# ---------- logged-in state, created once ----------
@pytest.fixture(scope="session")
def auth_cookies(browser: Browser, base_url: str) -> list[dict]:
    """Logs in ONCE per session through the real UI and keeps the session cookie.

    Every test that needs a logged-in user reuses these cookies instead of typing the
    password again: faster, and the login screen is only tested by test_login.py.
    (The same idea as Playwright's storage_state.)
    """
    context = browser.new_context(base_url=base_url)
    page = context.new_page()
    LoginPage(page).open().login_as(Users.STANDARD)
    cookies = context.cookies()
    context.close()
    return cookies


# ---------- page-object fixtures ----------
@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page).open().expect_loaded()


@pytest.fixture
def inventory_page(page: Page, auth_cookies) -> InventoryPage:
    """Products page, already logged in as standard_user, with an EMPTY cart (fresh context)."""
    with allure.step("Reuse the saved login session"):
        page.context.add_cookies(auth_cookies)
    return InventoryPage(page).open().expect_loaded()


# ---------- factory fixture ----------
@pytest.fixture
def cart_with(inventory_page: InventoryPage):
    """FACTORY fixture: returns a function, so each test decides what goes in the cart.

        def test_x(cart_with):
            cart = cart_with("Sauce Labs Backpack", "Sauce Labs Onesie")
    """
    def _make_cart(*product_names: str) -> CartPage:
        inventory_page.add_all_to_cart(list(product_names))
        inventory_page.header.expect_cart_count(len(product_names))
        return inventory_page.header.open_cart()
    return _make_cart


# ---------- parametrized fixture ----------
@pytest.fixture(params=["iPhone 13", "Pixel 7"], ids=["iphone", "android"])
def mobile_page(request, playwright, browser: Browser, browser_name: str, base_url: str):
    """A fixture with params: every test that uses it runs once per device.

    playwright.devices holds Playwright's device presets (viewport, user agent, touch, scale).
    Device emulation is a NEW context, so this fixture creates and closes its own.
    """
    if browser_name == "firefox":
        pytest.skip("Firefox does not support mobile emulation (isMobile)")   # skip at runtime
    device = playwright.devices[request.param]
    context = browser.new_context(**device, base_url=base_url)
    page = context.new_page()
    yield page                     # test runs here
    context.close()                # teardown, always runs


@pytest.fixture(scope="session")
def slow_login_timeout() -> int:
    return SETTINGS.slow_login_timeout_ms
