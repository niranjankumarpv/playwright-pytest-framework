"""Cart page: contents, removal, persistence (localStorage), navigation."""
import json

import allure
import pytest
from playwright.sync_api import expect

from data.test_data import PRODUCT_NAMES, PRODUCTS
from pages.cart_page import CartPage
from pages.inventory_page import InventoryPage

pytestmark = [pytest.mark.cart, pytest.mark.regression, allure.feature("Cart")]


@pytest.mark.smoke
def test_added_products_appear_in_cart(cart_with):
    cart = cart_with("Sauce Labs Backpack", "Sauce Labs Onesie")
    assert sorted(cart.product_names()) == ["Sauce Labs Backpack", "Sauce Labs Onesie"]


def test_every_product_can_be_added(cart_with):
    cart = cart_with(*PRODUCT_NAMES)
    expect(cart.items).to_have_count(len(PRODUCTS))


def test_empty_cart_shows_no_items(inventory_page: InventoryPage):
    cart = inventory_page.header.open_cart()
    expect(cart.items).to_have_count(0)


def test_product_can_be_removed_in_cart(cart_with):
    cart = cart_with("Sauce Labs Bike Light", "Sauce Labs Backpack")
    cart.remove("Sauce Labs Bike Light")
    assert cart.product_names() == ["Sauce Labs Backpack"]
    cart.header.expect_cart_count(1)


def test_cart_survives_page_reload(cart_with):
    cart = cart_with("Sauce Labs Fleece Jacket")
    cart.page.reload()
    assert cart.product_names() == ["Sauce Labs Fleece Jacket"]


def test_cart_is_stored_in_local_storage(inventory_page: InventoryPage):
    """Reads browser state with JavaScript: the site keeps the cart as product ids in localStorage."""
    inventory_page.add_all_to_cart(["Sauce Labs Backpack", "Sauce Labs Bike Light"])
    stored = inventory_page.page.evaluate("() => window.localStorage.getItem('cart-contents')")
    expected_ids = {PRODUCTS["Sauce Labs Backpack"][0], PRODUCTS["Sauce Labs Bike Light"][0]}
    assert set(json.loads(stored)) == expected_ids


def test_continue_shopping_returns_to_products(cart_with):
    cart = cart_with("Sauce Labs Onesie")
    inventory = cart.continue_shopping()
    inventory.header.expect_cart_count(1)


def test_cart_page_can_be_opened_by_url(inventory_page: InventoryPage):
    inventory_page.add_to_cart("Sauce Labs Backpack")
    cart = CartPage(inventory_page.page).open().expect_loaded()
    assert cart.product_names() == ["Sauce Labs Backpack"]
