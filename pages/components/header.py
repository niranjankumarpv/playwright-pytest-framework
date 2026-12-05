"""Header component: cart icon + badge and the burger menu.

A COMPONENT object (not a page object): the header appears on every page after login,
so it lives in one class and pages compose it (`self.header = Header(page)`)
instead of copying its locators into every page.
"""
import allure
from playwright.sync_api import Page, expect


class Header:
    def __init__(self, page: Page):
        self.page = page
        self.cart_link = page.get_by_test_id("shopping-cart-link")
        self.cart_badge = page.get_by_test_id("shopping-cart-badge")
        self.menu_button = page.locator("#react-burger-menu-btn")
        self.logout_link = page.get_by_test_id("logout-sidebar-link")
        self.reset_link = page.get_by_test_id("reset-sidebar-link")
        self.all_items_link = page.get_by_test_id("inventory-sidebar-link")

    def open_cart(self):
        from pages.cart_page import CartPage   # imported here to avoid a circular import
        with allure.step("Open the cart"):
            self.cart_link.click()
        return CartPage(self.page).expect_loaded()

    def open_menu(self):
        self.menu_button.click()
        expect(self.logout_link).to_be_visible()

    def logout(self):
        from pages.login_page import LoginPage
        with allure.step("Log out"):
            self.open_menu()
            self.logout_link.click()
        return LoginPage(self.page).expect_loaded()

    def reset_app_state(self):
        with allure.step("Reset app state from the menu"):
            self.open_menu()
            self.reset_link.click()

    def expect_cart_count(self, count: int):
        """0 means the badge is not shown at all."""
        if count == 0:
            expect(self.cart_badge).to_have_count(0)
        else:
            expect(self.cart_badge).to_have_text(str(count))
