"""Browser-level features: contexts, cookies, device emulation, tabs, JavaScript, screenshots."""
import allure
import pytest
from playwright.sync_api import Browser, Page, expect

from data.test_data import Users
from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage

pytestmark = [pytest.mark.browser, pytest.mark.regression, allure.feature("Browser features")]


def test_two_users_are_isolated_in_separate_contexts(browser: Browser, base_url):
    """A browser CONTEXT is like a separate incognito profile: own cookies and storage.
    Two contexts in one browser = two independent users, cheaply, in one test."""
    alice_ctx = browser.new_context(base_url=base_url)
    bob_ctx = browser.new_context(base_url=base_url)
    try:
        alice = LoginPage(alice_ctx.new_page()).open().login_as(Users.STANDARD)
        bob = LoginPage(bob_ctx.new_page()).open().login_as(Users.STANDARD)

        alice.add_all_to_cart(["Sauce Labs Backpack", "Sauce Labs Onesie"])
        alice.header.expect_cart_count(2)
        bob.page.reload()
        bob.header.expect_cart_count(0)     # Alice's cart did not leak into Bob's session
    finally:
        alice_ctx.close()
        bob_ctx.close()


def test_login_sets_session_cookie(login_page: LoginPage):
    login_page.login_as(Users.STANDARD)
    cookies = {c["name"]: c["value"] for c in login_page.page.context.cookies()}
    assert cookies.get("session-username") == Users.STANDARD


def test_clearing_cookies_logs_the_user_out(inventory_page: InventoryPage):
    inventory_page.page.context.clear_cookies()
    inventory_page.page.goto(InventoryPage.PATH)
    LoginPage(inventory_page.page).expect_loaded()


def test_site_works_on_mobile_devices(mobile_page: Page):
    """Runs twice (iPhone 13, Pixel 7) through the parametrized mobile_page fixture."""
    inventory = LoginPage(mobile_page).open().login_as(Users.STANDARD)
    assert mobile_page.viewport_size["width"] < 500
    inventory.add_to_cart("Sauce Labs Backpack")
    inventory.header.expect_cart_count(1)


def test_social_link_opens_in_new_tab(inventory_page: InventoryPage, base_url):
    """expect_popup() catches the new tab. Every external site is mocked with a route
    whose matcher is a Python function, so the test never depends on X, LinkedIn or
    Facebook being up (or on what the link is called today)."""
    page = inventory_page.page
    page.context.route(lambda url: not url.startswith(base_url),
                       lambda route: route.fulfill(body="mocked external page"))
    footer_link = page.locator("footer a[target='_blank']").first
    expect(footer_link).to_be_visible()
    with page.expect_popup() as popup_info:
        footer_link.click()
    popup = popup_info.value
    popup.wait_for_load_state()
    assert not popup.url.startswith(base_url), f"Popup stayed on the site: {popup.url}"
    assert len(page.context.pages) == 2


def test_page_title_via_javascript(login_page: LoginPage):
    """page.evaluate() runs JavaScript inside the page and returns the result to Python."""
    title = login_page.page.evaluate("() => document.title")
    assert title == "Swag Labs"
    expect(login_page.page).to_have_title("Swag Labs")


def test_keyboard_navigation_on_login_form(login_page: LoginPage, settings):
    """Accessibility-style check: the form can be completed with the keyboard only."""
    page = login_page.page
    login_page.username.focus()
    page.keyboard.type(Users.STANDARD)
    page.keyboard.press("Tab")
    page.keyboard.type(settings.sauce_password)
    page.keyboard.press("Enter")
    InventoryPage(page).expect_loaded()


def test_full_page_screenshot_is_saved(inventory_page: InventoryPage, tmp_path):
    """tmp_path is a built-in pytest fixture: a fresh temporary folder for each test."""
    file = tmp_path / "products.png"
    inventory_page.page.screenshot(path=str(file), full_page=True)
    assert file.exists() and file.stat().st_size > 1000


def test_element_screenshot_of_one_product(inventory_page: InventoryPage, tmp_path):
    file = tmp_path / "backpack.png"
    inventory_page.item_card("Sauce Labs Backpack").screenshot(path=str(file))
    assert file.exists()
