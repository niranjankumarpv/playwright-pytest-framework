# Test catalog: features → scenarios → automated tests

How to use this file:
1. **Explore the feature by hand first** on https://www.saucedemo.com (login `standard_user` / `secret_sauce`).
2. Read the scenarios below and try each one manually.
3. Then open the test file and see how the same scenario is automated.
4. Run just that feature: the command is under each heading.

Totals: **68 UI tests** (SauceDemo) + **30 API tests** (DummyJSON) + **13 unit tests** = **111**.
A "parametrized" test runs once per data row, so one function can be several tests.

---

## Part A — The application under test: SauceDemo (UI)

SauceDemo is a demo online shop: log in → browse 6 products → add to cart → checkout (3 steps) → order complete.
Practice users on its login page: `standard_user`, `locked_out_user`, `problem_user`, `performance_glitch_user`, `error_user`, `visual_user` (all use password `secret_sauce`).

### Feature 1 — Login and logout (17 tests)
`tests/ui/test_login.py` · run: `pytest tests/ui/test_login.py`

| # | Scenario (try it by hand) | Automated test | Type |
|---|---|---|---|
| 1.1 | Valid user logs in and lands on Products | `test_standard_user_can_log_in` | Positive · smoke |
| 1.2 | Wrong logins show the right error (7 cases from `data/invalid_logins.csv`): locked-out user, wrong password, unknown user, empty username, empty password, both empty, wrong-case username | `test_invalid_login_shows_error` | Negative · data-driven (CSV) |
| 1.3 | Login works by pressing Enter instead of clicking | `test_login_works_with_enter_key` | Usability |
| 1.4 | The red error message can be closed with its ✕ | `test_error_message_can_be_dismissed` | UI behaviour |
| 1.5 | Password field hides what you type | `test_password_is_masked` | Security |
| 1.6 | User can log out from the ☰ menu | `test_user_can_log_out` | Positive |
| 1.7 | Opening `/inventory.html`, `/cart.html`, `/checkout-step-one.html` without login sends you back to login (3 cases) | `test_protected_pages_need_login` | Security · parametrized |
| 1.8 | After logout, the browser Back button does not reopen the session | `test_back_button_after_logout_does_not_reopen_session` | Security |
| 1.9 | The deliberately slow `performance_glitch_user` still logs in | `test_performance_glitch_user_still_logs_in` | Performance · slow |

### Feature 2 — Products page (16 tests)
`tests/ui/test_inventory.py` · run: `pytest tests/ui/test_inventory.py`

| # | Scenario | Automated test | Type |
|---|---|---|---|
| 2.1 | All 6 products are listed | `test_all_six_products_are_listed` | Smoke |
| 2.2 | Product names match the expected catalogue | `test_product_names_match_catalogue` | Data check |
| 2.3 | Every price matches the catalogue (all mismatches reported together) | `test_every_price_matches_catalogue` | Soft assert |
| 2.4 | Default sort is Name (A to Z) | `test_default_sort_is_name_a_to_z` | Default state |
| 2.5 | Sorting works for A→Z, Z→A, price low→high, price high→low (4 cases) | `test_products_can_be_sorted` | Parametrized |
| 2.6 | Clicking a product opens a details page with the same name and price (3 products) | `test_product_details_page_matches_list` | Parametrized |
| 2.7 | Cart badge counts up when you add and down when you remove | `test_cart_badge_counts_added_and_removed_products` | State |
| 2.8 | "Add to cart" button changes to "Remove" | `test_add_button_switches_to_remove` | UI state |
| 2.9 | ☰ menu → Reset App State empties the cart | `test_reset_app_state_empties_the_cart` | State |
| 2.10 | Every product image has alt text | `test_every_product_image_has_alt_text` | Accessibility |
| 2.11 | Sort dropdown offers all 4 options | `test_sort_dropdown_offers_all_options` | Accessibility |

### Feature 3 — Cart (8 tests)
`tests/ui/test_cart.py` · run: `pytest tests/ui/test_cart.py`

| # | Scenario | Automated test | Type |
|---|---|---|---|
| 3.1 | Added products appear in the cart | `test_added_products_appear_in_cart` | Smoke |
| 3.2 | Every one of the 6 products can be added | `test_every_product_can_be_added` | Coverage |
| 3.3 | Empty cart shows no items | `test_empty_cart_shows_no_items` | Edge |
| 3.4 | A product can be removed on the cart page | `test_product_can_be_removed_in_cart` | Positive |
| 3.5 | Cart is still there after a page reload | `test_cart_survives_page_reload` | Persistence |
| 3.6 | The cart is stored in the browser's localStorage | `test_cart_is_stored_in_local_storage` | JavaScript / storage |
| 3.7 | "Continue Shopping" goes back to Products | `test_continue_shopping_returns_to_products` | Navigation |
| 3.8 | Cart page opens directly by URL when logged in | `test_cart_page_can_be_opened_by_url` | Navigation |

### Feature 4 — Checkout (12 tests)
`tests/ui/test_checkout.py` · run: `pytest tests/ui/test_checkout.py`

| # | Scenario | Automated test | Type |
|---|---|---|---|
| 4.1 | **Full order**: products → cart → your information → overview → complete → cart empty | `test_customer_can_place_an_order` | **E2E · smoke** |
| 4.2 | Item total + 8% tax + grand total are correct for 1 item, 2 items, all 6 (3 cases) | `test_order_totals_are_correct` | Calculation · parametrized |
| 4.3 | Form errors: missing first name, last name, postal code, all empty (4 cases from `data/checkout_validation.json`) | `test_checkout_form_requires_every_field` | Negative · data-driven (JSON) |
| 4.4 | Cancel on "Your Information" returns to the cart | `test_cancel_on_information_step_returns_to_cart` | Navigation |
| 4.5 | Cancel on "Overview" keeps the cart items | `test_cancel_on_overview_keeps_the_cart` | State |
| 4.6 | "Back Home" after the order returns to Products with an empty cart | `test_back_home_after_order` | Navigation |
| 4.7 | Checkout with an **empty cart** should be blocked (known site bug, see `FAILURES_AND_FIXES.md` #7) | `test_checkout_is_blocked_for_empty_cart` | Negative · non-strict xfail |

### Feature 5 — Browser-level behaviour (10 tests)
`tests/ui/test_browser_features.py` · run: `pytest tests/ui/test_browser_features.py`

| # | Scenario | Automated test | Playwright concept |
|---|---|---|---|
| 5.1 | Two users in two contexts don't see each other's cart | `test_two_users_are_isolated_in_separate_contexts` | Browser contexts |
| 5.2 | Login sets a `session-username` cookie | `test_login_sets_session_cookie` | Cookies |
| 5.3 | Clearing cookies logs the user out | `test_clearing_cookies_logs_the_user_out` | Cookies |
| 5.4 | Site works on iPhone 13 and Pixel 7 (2 cases; skipped on Firefox) | `test_site_works_on_mobile_devices` | Device emulation |
| 5.5 | A footer social link opens in a new tab | `test_social_link_opens_in_new_tab` | Popups + route mocking |
| 5.6 | Page title read with JavaScript | `test_page_title_via_javascript` | `page.evaluate()` |
| 5.7 | Login form can be completed with the keyboard only | `test_keyboard_navigation_on_login_form` | Keyboard / a11y |
| 5.8 | Full-page screenshot is saved | `test_full_page_screenshot_is_saved` | Screenshots, `tmp_path` |
| 5.9 | Screenshot of one product card | `test_element_screenshot_of_one_product` | Element screenshot |

### Feature 6 — Network behaviour (5 tests)
`tests/ui/test_network.py` · run: `pytest tests/ui/test_network.py`

| # | Scenario | Automated test | Playwright concept |
|---|---|---|---|
| 6.1 | Products page still works when images are blocked | `test_products_still_work_when_images_are_blocked` | `route.abort()` |
| 6.2 | Images can be replaced with a mock image | `test_images_can_be_replaced_with_a_mock` | `route.fulfill()` |
| 6.3 | No failed requests on the Products page | `test_no_broken_requests_on_the_products_page` | Request events |
| 6.4 | No JavaScript errors during login | `test_no_javascript_errors_during_login` | `pageerror` event |
| 6.5 | Wait for one specific network response | `test_wait_for_a_specific_response` | `expect_response()` |

---

## Part B — The API under test: DummyJSON (30 tests)

DummyJSON (https://dummyjson.com) is a free fake REST API. Try the requests in Postman or the browser first,
e.g. `https://dummyjson.com/products?limit=5`. Note: writes (POST/PUT/PATCH/DELETE) are simulated, nothing is stored.

### Feature 7 — Authentication API (7 tests)
`tests/api/test_auth_api.py` · run: `pytest tests/api/test_auth_api.py`

| # | Scenario | Automated test | Type |
|---|---|---|---|
| 7.1 | `POST /auth/login` returns access and refresh tokens | `test_login_returns_tokens` | Smoke |
| 7.2 | Wrong password, unknown user, empty credentials are rejected (3 cases) | `test_login_with_bad_credentials_is_rejected` | Negative · parametrized |
| 7.3 | The token gives access to `GET /auth/me` | `test_token_gives_access_to_current_user` | Bearer token |
| 7.4 | `/auth/me` without a token should be rejected (**real API bug: returns 200**) | `test_protected_endpoint_without_token_is_rejected` | Strict xfail |
| 7.5 | `/auth/me` with an invalid token is rejected | `test_protected_endpoint_with_invalid_token_is_rejected` | Negative |

### Feature 8 — Products API: read (15 tests)
`tests/api/test_products_api.py` · run: `pytest tests/api/test_products_api.py`

| # | Scenario | Automated test | Type |
|---|---|---|---|
| 8.1 | `GET /products` returns the first page, matching the JSON schema | `test_get_products_returns_first_page` | Smoke · schema |
| 8.2 | Pagination with `limit`/`skip` (3 cases) | `test_pagination` | Parametrized |
| 8.3 | Two pages never share a product | `test_pages_do_not_overlap` | Data check |
| 8.4 | `select=` returns only the requested fields | `test_select_returns_only_requested_fields` | Query params |
| 8.5 | `GET /products/1` returns one product | `test_get_single_product` | Smoke |
| 8.6 | Unknown ids 0, 99999, "abc" return 404 (3 cases) | `test_unknown_product_returns_404` | Negative · boundary |
| 8.7 | Search "phone" and "laptop" return matching products (2 cases) | `test_search_returns_matching_products` | Parametrized |
| 8.8 | Search with no match returns an empty list | `test_search_with_no_match_returns_empty_list` | Edge |
| 8.9 | Categories list, then filter by one category | `test_categories_and_filter_by_category` | Chained calls |
| 8.10 | Response time under the threshold (3000 ms) | `test_response_time_is_acceptable` | Non-functional |

### Feature 9 — Products API: write / CRUD (8 tests)
`tests/api/test_crud_api.py` · run: `pytest tests/api/test_crud_api.py`

| # | Scenario | Automated test | Type |
|---|---|---|---|
| 9.1 | `POST /products/add` creates a product | `test_create_product` | Smoke |
| 9.2 | `PUT` replaces a product | `test_replace_product_with_put` | Positive |
| 9.3 | `PATCH` changes one field and keeps the others | `test_partial_update_with_patch_keeps_other_fields` | Positive |
| 9.4 | `DELETE` marks a product deleted | `test_delete_product` | Positive |
| 9.5 | Updating an unknown product returns 404 | `test_update_unknown_product_returns_404` | Negative |
| 9.6 | Edge values accepted: Unicode title, 500-char title, zero price (3 cases) | `test_create_product_edge_cases` | Boundary · parametrized |

---

## Part C — Unit tests for the framework itself (13 tests)
`tests/unit/test_shop_utils.py` · run: `pytest -m unit` (no browser, runs in milliseconds)

| Scenario | Automated test |
|---|---|
| Money text like `"Tax: $3.20"` becomes a number | `test_to_money` (parametrized) |
| Order totals for two items | `test_order_totals_for_two_items` |
| Tax rounds half-up | `test_tax_rounds_half_up` |
| `Decimal` avoids float errors (0.1 + 0.2) | `test_decimal_avoids_float_error` |
| Product name → URL slug | `test_product_slug` (parametrized) |
| Test-data files are well formed (CSV, JSON) | `test_invalid_logins_csv_is_well_formed`, `test_checkout_json_is_well_formed` |
| Schema helper reports every problem | `test_schema_helper_lists_every_problem` |

---

## Useful runs

| Goal | Command |
|---|---|
| Everything | `pytest` |
| Only smoke | `pytest -m smoke` |
| One feature | `pytest tests/ui/test_cart.py` |
| One test, watch the browser | `pytest tests/ui/test_checkout.py::test_customer_can_place_an_order --headed --slowmo 500` |
| See all test names without running | `pytest --collect-only -q` |
