"""Pure-Python helpers: money maths and the site's naming rules.

No browser here, which is why tests/unit/test_shop_utils.py can test them in milliseconds.
Money uses Decimal, never float: 0.1 + 0.2 == 0.30000000000000004 with floats.
"""
from decimal import Decimal, ROUND_HALF_UP

from data.test_data import TAX_RATE

CENT = Decimal("0.01")


def to_money(text: str | Decimal | float) -> Decimal:
    """'$29.99', 'Item total: $29.99' or 29.99 -> Decimal('29.99')."""
    amount = str(text).split("$")[-1].strip()
    return Decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def order_totals(prices: list[Decimal]) -> dict[str, Decimal]:
    """Item total, tax (8%, rounded half up to the cent) and grand total, the way the site works them out."""
    item_total = sum((to_money(p) for p in prices), Decimal("0")).quantize(CENT)
    tax = (item_total * TAX_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"item_total": item_total, "tax": tax, "total": (item_total + tax).quantize(CENT)}


def product_slug(name: str) -> str:
    """The id the site builds for a product's buttons.

    'Sauce Labs Backpack' -> 'sauce-labs-backpack'
    (used as data-test="add-to-cart-sauce-labs-backpack")
    """
    return name.lower().replace(" ", "-")
