"""Checkout: the full order flow, totals maths and form validation."""
import allure
import pytest
from playwright.sync_api import expect

from data.test_data import CUSTOMER, PRODUCT_NAMES, PRODUCTS
from utils.data_loader import as_params, load_json
from utils.shop import order_totals

pytestmark = [pytest.mark.checkout, pytest.mark.regression, allure.feature("Checkout")]


@pytest.mark.smoke
@pytest.mark.e2e
@allure.story("Customer places an order")
def test_customer_can_place_an_order(cart_with):
    """End to end: products -> cart -> details -> overview -> complete -> cart is empty."""
    cart = cart_with("Sauce Labs Backpack", "Sauce Labs Bike Light")
    overview = cart.checkout().fill(CUSTOMER["first"], CUSTOMER["last"], CUSTOMER["postal"]).continue_to_overview()
    complete = overview.finish()
    expect(complete.complete_header).to_have_text("Thank you for your order!")
    complete.header.expect_cart_count(0)


@pytest.mark.parametrize(
    "products",
    [
        pytest.param(["Sauce Labs Onesie"], id="one-cheapest-item"),
        pytest.param(["Sauce Labs Backpack", "Sauce Labs Bike Light"], id="two-items"),
        pytest.param(PRODUCT_NAMES, id="all-six-items"),
    ],
)
def test_order_totals_are_correct(cart_with, products):
    """The site's item total, 8% tax and grand total must equal what Python calculates."""
    overview = (cart_with(*products).checkout()
                .fill(CUSTOMER["first"], CUSTOMER["last"], CUSTOMER["postal"])
                .continue_to_overview())
    expected = order_totals([PRODUCTS[name][1] for name in products])
    assert overview.totals() == expected
    assert sorted(overview.item_names.all_inner_texts()) == sorted(products)


@pytest.mark.parametrize(
    "first, last, postal, error",
    as_params(load_json("checkout_validation.json"), "first", "last", "postal", "error"),
)
def test_checkout_form_requires_every_field(cart_with, first, last, postal, error):
    info = cart_with("Sauce Labs Onesie").checkout()
    info.fill(first, last, postal).submit_expecting_error(error)


def test_cancel_on_information_step_returns_to_cart(cart_with):
    cart = cart_with("Sauce Labs Onesie").checkout().cancel()
    assert cart.product_names() == ["Sauce Labs Onesie"]


def test_cancel_on_overview_keeps_the_cart(cart_with):
    overview = (cart_with("Sauce Labs Backpack").checkout()
                .fill(CUSTOMER["first"], CUSTOMER["last"], CUSTOMER["postal"])
                .continue_to_overview())
    inventory = overview.cancel()
    inventory.header.expect_cart_count(1)


def test_back_home_after_order(cart_with):
    complete = (cart_with("Sauce Labs Bike Light").checkout()
                .fill(CUSTOMER["first"], CUSTOMER["last"], CUSTOMER["postal"])
                .continue_to_overview()
                .finish())
    inventory = complete.back_home()
    inventory.header.expect_cart_count(0)


@pytest.mark.xfail(
    strict=False,
    reason="Known SauceDemo bug that flips on and off: Checkout with an empty cart "
           "sometimes opens 'Checkout: Your Information'. Non-strict so the suite stays "
           "green either way; an XPASS in the report means the site is fixed today.",
)
def test_checkout_is_blocked_for_empty_cart(inventory_page):
    """Negative test: with nothing in the cart, Checkout must not leave the cart page.
    History: strict xfail (bug) -> normal test (one local run on 5 Dec 2026 looked fixed)
    -> failed on every CI run from 5 to 10 Dec, because the bug is still there in CI.
    Now a non-strict xfail: the site is outside our control and behaves inconsistently.
    See docs/FAILURES_AND_FIXES.md, section 7."""
    cart = inventory_page.header.open_cart()
    cart.checkout_button.click()
    expect(cart.title).to_have_text("Your Cart")
