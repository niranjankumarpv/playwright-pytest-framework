"""Network interception and monitoring with page.route() and page events.

Why this matters: Playwright sits between the browser and the network, so a test can
  - BLOCK requests   (route.abort)    -> faster runs, or test how the page copes without them
  - MOCK responses   (route.fulfill)  -> fake a backend answer, no test server needed
  - WATCH traffic    (page.on("response") / expect_response) -> catch broken calls
"""
import allure
import pytest
from playwright.sync_api import Page, Route, expect

from data.test_data import PRODUCTS, Users
from pages.inventory_page import InventoryPage
from pages.login_page import LoginPage

pytestmark = [pytest.mark.network, pytest.mark.regression, allure.feature("Network")]

# 1x1 transparent PNG, used as a fake image
TINY_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
)


def test_products_still_work_when_images_are_blocked(page: Page, auth_cookies):
    blocked = []

    def block_images(route: Route):
        blocked.append(route.request.url)
        route.abort()

    page.route("**/*.{png,jpg,jpeg,svg}", block_images)
    page.context.add_cookies(auth_cookies)
    inventory = InventoryPage(page).open().expect_loaded()

    expect(inventory.items).to_have_count(len(PRODUCTS))
    inventory.add_to_cart("Sauce Labs Backpack")
    inventory.header.expect_cart_count(1)
    assert blocked, "Expected at least one image request to be blocked"


def test_images_can_be_replaced_with_a_mock(page: Page, auth_cookies):
    served = []

    def fake_image(route: Route):
        served.append(route.request.url)
        route.fulfill(status=200, content_type="image/png", body=TINY_PNG)

    page.route("**/*.{jpg,jpeg}", fake_image)
    page.context.add_cookies(auth_cookies)
    InventoryPage(page).open().expect_loaded()
    expect(page.locator("img").first).to_be_visible()
    assert len(served) >= len(PRODUCTS), f"Only {len(served)} images were mocked"


def is_page_resource(request, base_url: str) -> bool:
    """A script, style, image or API call from the site itself, not the HTML document.

    Sauce Demo is a single-page app served as static files: a deep link such as
    /inventory.html comes back as HTTP 404 and the app still renders the page.
    So the document's status says nothing; the resources it loads do.
    """
    return request.url.startswith(base_url) and request.resource_type != "document"


def test_no_broken_requests_on_the_products_page(page: Page, auth_cookies, base_url):
    """Monitors every resource the products page loads from its own domain: none should fail."""
    failures = []
    page.on("response", lambda r: failures.append(f"{r.status} {r.url}")
            if r.status >= 400 and is_page_resource(r.request, base_url) else None)
    page.on("requestfailed", lambda r: failures.append(f"FAILED {r.url}")
            if is_page_resource(r, base_url) else None)

    page.context.add_cookies(auth_cookies)
    InventoryPage(page).open().expect_loaded()
    page.wait_for_load_state("networkidle")
    assert not failures, "Broken requests:\n" + "\n".join(failures)


def test_no_javascript_errors_during_login(page: Page):
    """Listens for uncaught JavaScript exceptions on the page."""
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    LoginPage(page).open().login_as(Users.STANDARD)
    assert not errors, f"JavaScript errors: {errors}"


def test_wait_for_a_specific_response(page: Page, auth_cookies):
    """expect_response() waits for one matching network response triggered by an action.
    Here: the first product image the products page downloads."""
    page.context.add_cookies(auth_cookies)
    with page.expect_response(lambda r: r.request.resource_type == "image") as response_info:
        page.goto(InventoryPage.PATH)
    image = response_info.value
    assert image.ok, f"{image.status} {image.url}"
    assert image.headers.get("content-type", "").startswith("image/")
