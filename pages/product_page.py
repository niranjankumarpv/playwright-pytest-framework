from decimal import Decimal

from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.components.header import Header
from utils.shop import to_money


class ProductPage(BasePage):
    """Single product details page (inventory-item.html?id=N)."""
    PATH = "/inventory-item.html"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)
        self.name = page.get_by_test_id("inventory-item-name")
        self.price = page.get_by_test_id("inventory-item-price")
        self.description = page.get_by_test_id("inventory-item-desc")
        self.back_button = page.get_by_test_id("back-to-products")

    def expect_loaded(self):
        expect(self.back_button).to_be_visible()
        return self

    def price_value(self) -> Decimal:
        return to_money(self.price.inner_text())

    def back_to_products(self):
        from pages.inventory_page import InventoryPage
        self.back_button.click()
        return InventoryPage(self.page).expect_loaded()
