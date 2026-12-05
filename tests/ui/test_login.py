"""Login page: positive, negative, keyboard, security and slow-user cases.

Test design used here:
  - Positive path: a valid user gets in.
  - Negative paths, data-driven from data/invalid_logins.csv (equivalence partitions:
    locked user, wrong password, unknown user, empty fields, case sensitivity).
  - Security: protected pages cannot be opened without logging in.
"""
import re

import allure
import pytest
from playwright.sync_api import Page, expect

from data.test_data import Users
from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage
from utils.data_loader import as_params, load_csv

pytestmark = [pytest.mark.login, pytest.mark.regression, allure.feature("Login")]


@pytest.mark.smoke
def test_standard_user_can_log_in(login_page: LoginPage):
    inventory = login_page.login_as(Users.STANDARD)
    expect(inventory.page).to_have_url(re.compile(r"/inventory\.html$"))


@pytest.mark.parametrize(
    "username, password, expected_error",
    as_params(load_csv("invalid_logins.csv"), "username", "password", "expected_error"),
)
def test_invalid_login_shows_error(login_page: LoginPage, username, password, expected_error):
    """One CSV row = one test. Add a row to the CSV to add a test case: no code change."""
    login_page.login(username, password)
    login_page.expect_error(expected_error)
    expect(login_page.login_button).to_be_visible()   # still on the login page


def test_login_works_with_enter_key(login_page: LoginPage, settings):
    login_page.login_with_enter_key(Users.STANDARD, settings.sauce_password)
    InventoryPage(login_page.page).expect_loaded()


def test_error_message_can_be_dismissed(login_page: LoginPage):
    login_page.login("", "")
    expect(login_page.error).to_be_visible()
    login_page.close_error()
    expect(login_page.error).to_be_hidden()


def test_password_is_masked(login_page: LoginPage):
    expect(login_page.password).to_have_attribute("type", "password")


def test_user_can_log_out(login_page: LoginPage):
    inventory = login_page.login_as(Users.STANDARD)
    login = inventory.header.logout()
    expect(login.username).to_have_value("")


@pytest.mark.parametrize("path", ["/inventory.html", "/cart.html", "/checkout-step-one.html"])
def test_protected_pages_need_login(page: Page, path: str):
    """Security check: opening an inner page directly sends you back to login with an error."""
    page.goto(path)
    login = LoginPage(page).expect_loaded()
    login.expect_error(f"Epic sadface: You can only access '{path}' when you are logged in.")


def test_back_button_after_logout_does_not_reopen_session(login_page: LoginPage):
    inventory = login_page.login_as(Users.STANDARD)
    inventory.header.logout()
    login_page.page.go_back()
    LoginPage(login_page.page).expect_loaded()


@pytest.mark.slow
def test_performance_glitch_user_still_logs_in(login_page: LoginPage, slow_login_timeout: int):
    """This demo user is deliberately slow. Playwright's auto-wait handles it: no sleep() needed,
    only a longer timeout on the one assertion that waits for the slow page."""
    login_page.login(Users.PERFORMANCE_GLITCH)
    expect(InventoryPage(login_page.page).title).to_have_text("Products", timeout=slow_login_timeout)
