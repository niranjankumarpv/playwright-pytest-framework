from decimal import Decimal

import allure
from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.components.header import Header
from utils.shop import product_slug, to_money


class InventoryPage(BasePage):
    PATH = "/inventory.html"
    TITLE = "Products"

    SORT_OPTIONS = {"az": "Name (A to Z)", "za": "Name (Z to A)",
                    "lohi": "Price (low to high)", "hilo": "Price (high to low)"}

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)
        self.items = page.get_by_test_id("inventory-item")
        self.item_names = page.get_by_test_id("inventory-item-name")
        self.item_prices = page.get_by_test_id("inventory-item-price")
        self.sort_dropdown = page.get_by_test_id("product-sort-container")
        self.item_images = self.items.locator("img")   # one image per product card

    # ---------- reading the page ----------
    def product_names(self) -> list[str]:
        # all_inner_texts() returns immediately, so first wait for at least one item
        expect(self.items.first).to_be_visible()
        return self.item_names.all_inner_texts()

    def product_prices(self) -> list[Decimal]:
        expect(self.items.first).to_be_visible()
        return [to_money(text) for text in self.item_prices.all_inner_texts()]

    def item_card(self, name: str):
        """One product card, found by FILTERING the list by its name (a common Playwright pattern)."""
        return self.items.filter(has=self.page.get_by_test_id("inventory-item-name").filter(has_text=name))

    def price_of(self, name: str) -> Decimal:
        return to_money(self.item_card(name).get_by_test_id("inventory-item-price").inner_text())

    # ---------- actions ----------
    @allure.step("Sort products by '{option}'")
    def sort_by(self, option: str):
        """option = az | za | lohi | hilo (the <select>'s option values)."""
        self.sort_dropdown.select_option(option)
        return self

    @allure.step("Add '{name}' to the cart")
    def add_to_cart(self, name: str):
        self.page.get_by_test_id(f"add-to-cart-{product_slug(name)}").click()
        return self

    def add_all_to_cart(self, names: list[str]):
        for name in names:
            self.add_to_cart(name)
        return self

    @allure.step("Remove '{name}' from the cart")
    def remove_from_cart(self, name: str):
        self.page.get_by_test_id(f"remove-{product_slug(name)}").click()
        return self

    def open_product(self, name: str):
        from pages.product_page import ProductPage
        with allure.step(f"Open product '{name}'"):
            self.item_names.filter(has_text=name).click()
        return ProductPage(self.page).expect_loaded()

    def selected_sort(self) -> str:
        return self.sort_dropdown.input_value()
