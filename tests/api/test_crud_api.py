"""Write endpoints: create (POST), replace (PUT), partial update (PATCH), delete (DELETE).

DummyJSON SIMULATES writes: responses look real, but nothing is saved on the server.
So each test checks the response of its own call; it cannot read the change back later.
"""
import allure
import pytest

from api.client import DummyJsonClient

pytestmark = [pytest.mark.api, pytest.mark.crud, pytest.mark.regression, allure.feature("Products CRUD API")]


@pytest.fixture
def new_product() -> dict:
    """Function-scoped fixture: a fresh payload per test, so one test editing it can't affect another."""
    return {"title": "QA Automation Mug", "price": 12.5, "category": "home-decoration",
            "description": "Created by the API test suite"}


@pytest.mark.smoke
def test_create_product(api: DummyJsonClient, new_product):
    response = api.add_product(new_product)
    assert response.status == 201
    body = response.json()
    assert isinstance(body["id"], int)
    for field, value in new_product.items():
        assert body[field] == value, f"{field}: sent {value!r}, got {body[field]!r}"


def test_replace_product_with_put(api: DummyJsonClient):
    response = api.update_product(1, {"title": "Renamed by PUT"})
    assert response.status == 200
    body = response.json()
    assert body["id"] == 1 and body["title"] == "Renamed by PUT"


def test_partial_update_with_patch_keeps_other_fields(api: DummyJsonClient):
    original = api.get_product(1).json()
    response = api.patch_product(1, {"price": 1.99})
    assert response.status == 200
    body = response.json()
    assert body["price"] == 1.99
    assert body["title"] == original["title"]       # untouched field is unchanged


def test_delete_product(api: DummyJsonClient):
    response = api.delete_product(1)
    assert response.status == 200
    body = response.json()
    assert body["id"] == 1
    assert body["isDeleted"] is True
    assert "deletedOn" in body


def test_update_unknown_product_returns_404(api: DummyJsonClient):
    response = api.update_product(99999, {"title": "Ghost"})
    assert response.status == 404


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"title": "Unicode ✓ नमस्ते", "price": 10}, id="unicode-title"),
        pytest.param({"title": "x" * 500, "price": 10}, id="very-long-title"),
        pytest.param({"title": "Zero price", "price": 0}, id="zero-price-boundary"),
    ],
)
def test_create_product_edge_cases(api: DummyJsonClient, payload):
    """Boundary / edge values: the API should accept and echo them unchanged."""
    response = api.add_product(payload)
    assert response.status == 201
    body = response.json()
    assert body["title"] == payload["title"] and body["price"] == payload["price"]
