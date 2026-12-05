import allure
from playwright.sync_api import Page, expect

from config.settings import SETTINGS
from pages.base_page import BasePage


class LoginPage(BasePage):
    PATH = "/"

    def __init__(self, page: Page):
        super().__init__(page)
        # Locator strategies, best first: test id > role/label > id > css > xpath.
        # The login form's inputs carry stable ids, so ids are used here.
        self.username = page.locator("#user-name")
        self.password = page.locator("#password")
        self.login_button = page.locator("#login-button")
        self.error = page.get_by_test_id("error")
        self.error_close = page.get_by_test_id("error-button")

    def expect_loaded(self):
        expect(self.login_button).to_be_visible()
        return self

    @allure.step("Log in as '{username}'")
    def login(self, username: str, password: str | None = None):
        """Fills the form and clicks Login. Does not check the result: tests decide that."""
        self.username.fill(username)
        self.password.fill(SETTINGS.sauce_password if password is None else password)
        self.login_button.click()
        return self

    def login_as(self, username: str):
        """Successful login: returns the products page."""
        from pages.inventory_page import InventoryPage
        self.login(username)
        return InventoryPage(self.page).expect_loaded()

    def login_with_enter_key(self, username: str, password: str):
        self.username.fill(username)
        self.password.fill(password)
        self.password.press("Enter")

    def expect_error(self, message: str):
        expect(self.error).to_have_text(message)

    def close_error(self):
        self.error_close.click()
