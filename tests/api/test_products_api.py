"""Products API (read endpoints): status codes, schema, pagination, search, filters, timing.

API test checklist used here, for every endpoint:
  1. status code       2. response shape (JSON schema)     3. the data itself
  4. negative cases    5. response time
"""
import allure
import pytest

from api.client import DummyJsonClient
from utils.schema import assert_matches_schema

pytestmark = [pytest.mark.api, pytest.mark.regression, allure.feature("Products API")]


@pytest.mark.smoke
def test_get_products_returns_first_page(api: DummyJsonClient):
    response = api.get_products()
    assert response.status == 200
    assert response.headers["content-type"].startswith("application/json")
    body = response.json()
    assert_matches_schema(body, "product_list")
    assert body["skip"] == 0
    assert len(body["products"]) == body["limit"] == 30
    assert body["total"] >= len(body["products"])


@pytest.mark.parametrize(
    "limit, skip",
    [pytest.param(5, 0, id="first-5"), pytest.param(10, 10, id="second-page-of-10"), pytest.param(1, 50, id="one-item")],
)
def test_pagination(api: DummyJsonClient, limit, skip):
    body = api.get_products(limit=limit, skip=skip).json()
    assert body["limit"] == limit and body["skip"] == skip
    assert len(body["products"]) == limit
    assert body["products"][0]["id"] == skip + 1      # ids are 1-based and in order


def test_pages_do_not_overlap(api: DummyJsonClient):
    first = {p["id"] for p in api.get_products(limit=10, skip=0).json()["products"]}
    second = {p["id"] for p in api.get_products(limit=10, skip=10).json()["products"]}
    assert first.isdisjoint(second)


def test_select_returns_only_requested_fields(api: DummyJsonClient):
    products = api.get_products(limit=3, select="title,price").json()["products"]
    for product in products:
        assert set(product) == {"id", "title", "price"}   # id is always included


@pytest.mark.smoke
def test_get_single_product(api: DummyJsonClient):
    response = api.get_product(1)
    assert response.status == 200
    product = response.json()
    assert_matches_schema(product, "product")
    assert product["id"] == 1


@pytest.mark.parametrize("bad_id", [0, 99999, "abc"], ids=["zero", "too-large", "not-a-number"])
def test_unknown_product_returns_404(api: DummyJsonClient, bad_id):
    response = api.get_product(bad_id)
    assert response.status == 404
    assert "not found" in response.json()["message"].lower()


@pytest.mark.parametrize("term", ["phone", "laptop"])
def test_search_returns_matching_products(api: DummyJsonClient, term):
    body = api.search_products(term).json()
    assert body["total"] > 0
    assert any(term in p["title"].lower() or term in p["description"].lower() for p in body["products"])


def test_search_with_no_match_returns_empty_list(api: DummyJsonClient):
    body = api.search_products("zzqxnotaproduct").json()
    assert body["total"] == 0 and body["products"] == []


def test_categories_and_filter_by_category(api: DummyJsonClient):
    categories = api.get_categories().json()
    assert len(categories) > 0
    slug = categories[0]["slug"]
    products = api.get_products_by_category(slug).json()["products"]
    assert products, f"No products in category {slug}"
    assert all(p["category"] == slug for p in products)


def test_response_time_is_acceptable(api: DummyJsonClient, settings):
    response = api.get_product(1)
    assert response.ok
    assert api.last_elapsed_ms < settings.api_max_response_ms, (
        f"Took {api.last_elapsed_ms:.0f} ms, limit is {settings.api_max_response_ms} ms")
