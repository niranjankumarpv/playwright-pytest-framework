"""The three checkout steps, one page object each."""
from decimal import Decimal

import allure
from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.components.header import Header
from utils.shop import to_money


class CheckoutInfoPage(BasePage):
    """Step 1: customer information."""
    PATH = "/checkout-step-one.html"
    TITLE = "Checkout: Your Information"

    def __init__(self, page: Page):
        super().__init__(page)
        self.first_name = page.locator("#first-name")
        self.last_name = page.locator("#last-name")
        self.postal_code = page.locator("#postal-code")
        self.continue_button = page.get_by_test_id("continue")
        self.cancel_button = page.get_by_test_id("cancel")
        self.error = page.get_by_test_id("error")

    @allure.step("Fill customer details: '{first}' '{last}' '{postal}'")
    def fill(self, first: str, last: str, postal: str):
        self.first_name.fill(first)
        self.last_name.fill(last)
        self.postal_code.fill(postal)
        return self

    def continue_to_overview(self):
        self.continue_button.click()
        return CheckoutOverviewPage(self.page).expect_loaded()

    def submit_expecting_error(self, message: str):
        self.continue_button.click()
        expect(self.error).to_have_text(message)
        return self

    def cancel(self):
        from pages.cart_page import CartPage
        self.cancel_button.click()
        return CartPage(self.page).expect_loaded()


class CheckoutOverviewPage(BasePage):
    """Step 2: order summary with item total, tax and total."""
    PATH = "/checkout-step-two.html"
    TITLE = "Checkout: Overview"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)
        self.item_names = page.get_by_test_id("inventory-item-name")
        self.subtotal_label = page.get_by_test_id("subtotal-label")
        self.tax_label = page.get_by_test_id("tax-label")
        self.total_label = page.get_by_test_id("total-label")
        self.finish_button = page.get_by_test_id("finish")
        self.cancel_button = page.get_by_test_id("cancel")

    def totals(self) -> dict[str, Decimal]:
        """Reads the three amounts shown, as Decimals."""
        return {
            "item_total": to_money(self.subtotal_label.inner_text()),
            "tax": to_money(self.tax_label.inner_text()),
            "total": to_money(self.total_label.inner_text()),
        }

    def finish(self):
        with allure.step("Finish the order"):
            self.finish_button.click()
        return CheckoutCompletePage(self.page).expect_loaded()

    def cancel(self):
        from pages.inventory_page import InventoryPage
        self.cancel_button.click()
        return InventoryPage(self.page).expect_loaded()


class CheckoutCompletePage(BasePage):
    """Step 3: order confirmation."""
    PATH = "/checkout-complete.html"
    TITLE = "Checkout: Complete!"

    def __init__(self, page: Page):
        super().__init__(page)
        self.header = Header(page)
        self.complete_header = page.get_by_test_id("complete-header")
        self.back_home_button = page.get_by_test_id("back-to-products")

    def back_home(self):
        from pages.inventory_page import InventoryPage
        self.back_home_button.click()
        return InventoryPage(self.page).expect_loaded()
