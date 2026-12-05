"""Unit tests for the framework's own helpers. No browser, no network: they run in milliseconds.

Testing your test utilities matters: if order_totals() were wrong, every checkout test
would compare the site against a wrong number.
"""
from decimal import Decimal

import pytest

from utils.data_loader import load_csv, load_json
from utils.schema import assert_matches_schema
from utils.shop import order_totals, product_slug, to_money

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "text, expected",
    [("$29.99", "29.99"), ("Item total: $39.98", "39.98"), ("Tax: $3.20", "3.20"), (7.99, "7.99"), ("$0", "0.00")],
)
def test_to_money(text, expected):
    assert to_money(text) == Decimal(expected)


def test_order_totals_for_two_items():
    totals = order_totals([Decimal("29.99"), Decimal("9.99")])
    assert totals == {"item_total": Decimal("39.98"), "tax": Decimal("3.20"), "total": Decimal("43.18")}


def test_tax_rounds_half_up():
    # 15.99 * 0.08 = 1.2792 -> 1.28
    assert order_totals([Decimal("15.99")])["tax"] == Decimal("1.28")


def test_decimal_avoids_float_error():
    assert 0.1 + 0.2 != 0.3                                  # the float problem
    assert to_money("0.1") + to_money("0.2") == to_money("0.3")   # Decimal gets it right


@pytest.mark.parametrize(
    "name, slug",
    [("Sauce Labs Backpack", "sauce-labs-backpack"),
     ("Test.allTheThings() T-Shirt (Red)", "test.allthethings()-t-shirt-(red)")],
)
def test_product_slug(name, slug):
    assert product_slug(name) == slug


def test_invalid_logins_csv_is_well_formed():
    rows = load_csv("invalid_logins.csv")
    assert rows, "CSV is empty"
    assert {"case_id", "username", "password", "expected_error"} <= set(rows[0])
    ids = [r["case_id"] for r in rows]
    assert len(ids) == len(set(ids)), "Duplicate case_id values"


def test_checkout_json_is_well_formed():
    rows = load_json("checkout_validation.json")
    assert all(row["error"].startswith("Error: ") for row in rows)


def test_schema_helper_lists_every_problem():
    bad = {"id": "one", "title": "", "price": -1}
    with pytest.raises(AssertionError) as err:
        assert_matches_schema(bad, "product")
    message = str(err.value)
    assert "id" in message and "price" in message and "description" in message
