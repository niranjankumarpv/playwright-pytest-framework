"""Static test data: users, the product catalogue and a checkout customer.

Kept apart from the tests so a data change never means editing test logic.
Bigger tables (invalid logins, form validation) live in CSV / JSON files next to this one.
"""
from decimal import Decimal


class Users:
    """Sauce Demo's public practice users (listed on the site's login page)."""
    STANDARD = "standard_user"
    LOCKED_OUT = "locked_out_user"
    PROBLEM = "problem_user"
    PERFORMANCE_GLITCH = "performance_glitch_user"
    ERROR = "error_user"
    VISUAL = "visual_user"


# name -> (product id used by the site, price shown on the site)
PRODUCTS = {
    "Sauce Labs Backpack": (4, Decimal("29.99")),
    "Sauce Labs Bike Light": (0, Decimal("9.99")),
    "Sauce Labs Bolt T-Shirt": (1, Decimal("15.99")),
    "Sauce Labs Fleece Jacket": (5, Decimal("49.99")),
    "Sauce Labs Onesie": (2, Decimal("7.99")),
    "Test.allTheThings() T-Shirt (Red)": (3, Decimal("15.99")),
}

PRODUCT_NAMES = list(PRODUCTS)

CUSTOMER = {"first": "Niranjan", "last": "Kumar", "postal": "560001"}

TAX_RATE = Decimal("0.08")
