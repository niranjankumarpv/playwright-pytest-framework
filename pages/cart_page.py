import allure
from playwright.sync_api import Page

from pages.base_page import BasePage
from pages.components.header import Header
from utils.shop import product_slug


class CartPage(BasePage):
    PATH = "/cart.html"
    TITLE = "Your Cart"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)
        self.items = page.get_by_test_id("inventory-item")
        self.item_names = page.get_by_test_id("inventory-item-name")
        self.checkout_button = page.get_by_test_id("checkout")
        self.continue_shopping_button = page.get_by_test_id("continue-shopping")

    def product_names(self) -> list[str]:
        return self.item_names.all_inner_texts()

    @allure.step("Remove '{name}' in the cart")
    def remove(self, name: str):
        self.page.get_by_test_id(f"remove-{product_slug(name)}").click()
        return self

    def continue_shopping(self):
        from pages.inventory_page import InventoryPage
        self.continue_shopping_button.click()
        return InventoryPage(self.page).expect_loaded()

    def checkout(self):
        from pages.checkout_page import CheckoutInfoPage
        with allure.step("Start checkout"):
            self.checkout_button.click()
        return CheckoutInfoPage(self.page).expect_loaded()
