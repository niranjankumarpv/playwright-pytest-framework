"""Products page: catalogue, sorting, product details, cart badge, basic accessibility."""
import allure
import pytest
from playwright.sync_api import expect

from data.test_data import PRODUCT_NAMES, PRODUCTS
from pages.inventory_page import InventoryPage

pytestmark = [pytest.mark.inventory, pytest.mark.regression, allure.feature("Products")]


@pytest.mark.smoke
def test_all_six_products_are_listed(inventory_page: InventoryPage):
    expect(inventory_page.items).to_have_count(len(PRODUCTS))


def test_product_names_match_catalogue(inventory_page: InventoryPage):
    # sorted(): this test checks WHICH products are shown; sorting has its own tests
    assert sorted(inventory_page.product_names()) == sorted(PRODUCT_NAMES)


def test_every_price_matches_catalogue(inventory_page: InventoryPage):
    """Soft-assert style: collect every mismatch, then fail once with the full list."""
    mismatches = []
    for name, (_, expected_price) in PRODUCTS.items():
        shown = inventory_page.price_of(name)
        if shown != expected_price:
            mismatches.append(f"{name}: shown {shown}, expected {expected_price}")
    assert not mismatches, "Price mismatches:\n" + "\n".join(mismatches)


def test_default_sort_is_name_a_to_z(inventory_page: InventoryPage):
    assert inventory_page.selected_sort() == "az"
    names = inventory_page.product_names()
    assert names == sorted(names)


@pytest.mark.parametrize(
    "option, field, descending",
    [
        pytest.param("az", "names", False, id="name-a-to-z"),
        pytest.param("za", "names", True, id="name-z-to-a"),
        pytest.param("lohi", "prices", False, id="price-low-to-high"),
        pytest.param("hilo", "prices", True, id="price-high-to-low"),
    ],
)
def test_products_can_be_sorted(inventory_page: InventoryPage, option, field, descending):
    inventory_page.sort_by(option)
    values = inventory_page.product_names() if field == "names" else inventory_page.product_prices()
    assert values == sorted(values, reverse=descending), f"Not sorted by {option}: {values}"


@pytest.mark.parametrize("name", ["Sauce Labs Backpack", "Sauce Labs Fleece Jacket", "Sauce Labs Onesie"])
def test_product_details_page_matches_list(inventory_page: InventoryPage, name):
    list_price = inventory_page.price_of(name)
    details = inventory_page.open_product(name)
    expect(details.name).to_have_text(name)
    assert details.price_value() == list_price
    expect(details.description).not_to_be_empty()
    details.back_to_products()


def test_cart_badge_counts_added_and_removed_products(inventory_page: InventoryPage):
    header = inventory_page.header
    header.expect_cart_count(0)
    inventory_page.add_to_cart("Sauce Labs Backpack")
    header.expect_cart_count(1)
    inventory_page.add_to_cart("Sauce Labs Bike Light")
    header.expect_cart_count(2)
    inventory_page.remove_from_cart("Sauce Labs Backpack")
    header.expect_cart_count(1)


def test_add_button_switches_to_remove(inventory_page: InventoryPage):
    """Strict mode lesson: get_by_role("button") also matched the card's image and title
    LINKS (they carry role="button"), so Playwright refused to guess. A <button> tag
    locator is exact here."""
    card = inventory_page.item_card("Sauce Labs Onesie")
    button = card.locator("button")
    expect(button).to_have_text("Add to cart")
    inventory_page.add_to_cart("Sauce Labs Onesie")
    expect(button).to_have_text("Remove")


def test_reset_app_state_empties_the_cart(inventory_page: InventoryPage):
    inventory_page.add_all_to_cart(PRODUCT_NAMES[:3])
    inventory_page.header.expect_cart_count(3)
    inventory_page.header.reset_app_state()
    inventory_page.header.expect_cart_count(0)


@pytest.mark.a11y
def test_every_product_image_has_alt_text(inventory_page: InventoryPage):
    """Basic accessibility: screen readers read the alt text of each image."""
    expect(inventory_page.item_images).to_have_count(len(PRODUCTS))
    for image in inventory_page.item_images.all():
        alt = image.get_attribute("alt")
        assert alt and alt.strip(), "An image has no alt text"


@pytest.mark.a11y
def test_sort_dropdown_offers_all_options(inventory_page: InventoryPage):
    options = inventory_page.sort_dropdown.locator("option")
    expect(options).to_have_text(list(InventoryPage.SORT_OPTIONS.values()))
