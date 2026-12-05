"""BasePage: what every page object shares.

Page Object Model (POM) rules used across this framework:
  1. A page object holds LOCATORS and ACTIONS for one page. It never holds asserts
     about business rules; tests decide what is right or wrong.
  2. It can hold "expect_loaded"-style checks that only confirm we are on the page.
  3. Actions that move to another page RETURN that page's object, so tests read as a flow:
         cart = inventory.header.open_cart()
         info = cart.checkout()
  4. Locators are Playwright Locator objects: lazy (nothing is searched until used)
     and auto-waiting (actions wait until the element is visible, enabled and stable).
"""
import logging

import allure
from playwright.sync_api import Locator, Page, expect

log = logging.getLogger(__name__)


class BasePage:
    PATH = "/"           # each page overrides this with its own URL path
    TITLE: str | None = None   # text of the page heading, if the page has one

    def __init__(self, page: Page):
        self.page = page
        # get_by_test_id reads the data-test attribute (set once in tests/ui/conftest.py)
        self.title: Locator = page.get_by_test_id("title")

    def open(self):
        """Go straight to this page's URL (relative to --base-url)."""
        with allure.step(f"Open {self.__class__.__name__} ({self.PATH})"):
            log.info("Opening %s", self.PATH)
            self.page.goto(self.PATH)
        return self

    def expect_loaded(self):
        """Confirms we are on this page. Web-first assertion: retries until it passes or times out."""
        if self.TITLE:
            expect(self.title).to_have_text(self.TITLE)
        return self

    @property
    def url(self) -> str:
        return self.page.url
