# Interview guide: explaining this framework

Read this with the code open. Every concept points to the file where it is used, so you can show it on screen.

---

## 1. The 2-minute pitch

> "I built a Python test framework with **Pytest as the runner** and **Playwright** for both the browser and the API.
> The UI side covers saucedemo.com (login, products, cart, checkout) with the **Page Object Model**: one class per
> page, plus a reusable header component. The API side covers DummyJSON with a **client class**, JSON **schema
> validation** and token-based auth.
>
> Test data lives outside the tests: CSV and JSON files drive the negative login and form-validation cases, so a new
> case is a new row, not new code. **Fixtures** in `conftest.py` handle setup: the user logs in **once per session**
> and every test reuses that session cookie, which keeps tests fast and independent.
>
> It runs **in parallel with xdist**, retries flaky failures once, and on failure saves a **screenshot and a
> Playwright trace** and attaches them to the **Allure** report. **GitHub Actions** runs smoke tests on every push,
> then the full regression on Chromium and Firefox. It's 111 tests: 68 UI, 30 API and 13 unit tests for the
> framework's own helpers."

---

## 2. Architecture

```
            tests/ (WHAT to check)                 pytest.ini + conftest.py (HOW to run)
   ┌───────────────┬───────────────┬────────┐    markers, base_url, fixtures, hooks, CLI options
   │ tests/ui      │ tests/api     │ unit   │
   └──────┬────────┴──────┬────────┴───┬────┘
          │               │            │
     pages/ (POM)     api/client.py   utils/  (money maths, data loading, schema check)
          │               │
   Playwright Page   Playwright APIRequestContext
          │               │
     saucedemo.com     dummyjson.com
                 data/ + config/  (test data and settings, outside the code)
```

Rule of thumb: **tests decide what is right; pages and clients only know how to do things.**

---

## 3. Every concept and where it lives

### Pytest

| Concept | Where | How to explain it |
|---|---|---|
| Test discovery | `pytest.ini` (`testpaths`, `python_files`) | Pytest finds `test_*.py` files and `test_*` functions. No class or main method needed. |
| Plain `assert` | everywhere | Pytest rewrites `assert` to show both values on failure, so no `assertEquals` methods. |
| Fixtures | `tests/*/conftest.py` | Reusable setup, requested by **argument name**. Pytest builds the dependency chain itself. |
| Fixture scope | `auth_cookies` (session), `page` (function) | Function = isolation; session = speed. Login once per session, but a fresh browser context per test. |
| `yield` teardown | `mobile_page`, `api_request_context` | Code after `yield` runs even if the test fails, like `finally`. |
| `conftest.py` hierarchy | root, `ui/`, `api/` | Root fixtures are visible everywhere; folder conftests add fixtures only for their folder. |
| `autouse` fixture | `_log_test_boundaries`, `_use_data_test_attribute` | Runs for every test without being asked for. |
| Factory fixture | `cart_with` in `ui/conftest.py` | Returns a function, so each test chooses its own data: `cart_with("Backpack", "Onesie")`. |
| Parametrized fixture | `mobile_page` (`params=[...]`) | Every test using it runs once per device. |
| Overriding a plugin fixture | `browser_context_args` | Same name as pytest-playwright's fixture; it extends it with our viewport. |
| `parametrize` + `ids` | `test_products_can_be_sorted` | One function, many cases, readable names in the report (`price-low-to-high`). |
| Data-driven from files | `invalid_logins.csv`, `checkout_validation.json`, `utils/data_loader.py` | Each row becomes a test. QA can add cases without touching Python. |
| Markers | `pytest.ini` `markers`, `pytestmark` in each file | Tag tests (`smoke`, `api`, `slow`), then run a subset with `-m`. |
| `--strict-markers` | `pytest.ini` | A typo in a marker name fails the run instead of silently matching nothing. |
| `skip` at runtime | `mobile_page` on Firefox | Skip when the environment can't run the test (Firefox has no mobile emulation). |
| `xfail` + `xfail_strict` | `test_protected_endpoint_without_token_is_rejected` | Documents a known bug without failing the build; turns red when the bug is fixed, so the marker gets removed. The empty-cart checkout test was an xfail until the live site fixed that bug, and strict mode caught it. |
| Hooks | `pytest_runtest_makereport` in `tests/conftest.py` | Pytest calls it after each test phase; we attach a screenshot to Allure on failure. |
| Custom CLI option | `pytest_addoption` (`--api-base-url`) | Point the same suite at another environment from the command line. |
| Built-in fixtures | `tmp_path`, `request`, `pytestconfig` | Temporary folder per test; info about the running test; access to CLI options. |
| `pytest.raises` | `test_schema_helper_lists_every_problem` | Asserts that code raises an exception, and inspects the message. |
| Logging | `pytest.ini` `log_cli_*`, `logging` in pages | `-o log_cli=true` shows live logs; failed tests show captured logs automatically. |
| Parallel | `pytest -n 4` (xdist) | 4 worker processes. Tests must be independent, which is why each test gets a fresh context. |
| Retries | `--reruns 1` | Retry a flaky failure once. Use it as a safety net, not a cure: fix the cause. |

### Playwright

| Concept | Where | How to explain it |
|---|---|---|
| Browser → Context → Page | `ui/conftest.py` docstring | Browser = the app; context = an isolated incognito profile (own cookies and storage); page = a tab. Contexts are cheap, so each test gets a new one. |
| Auto-waiting | every `click()` / `fill()` | Before acting, Playwright waits until the element is attached, visible, stable, enabled and receives events. No `sleep()` anywhere. |
| Web-first assertions | `expect(...).to_have_text(...)` | `expect` retries until the condition is true or the timeout ends (5 s by default). Plain `assert` checks once. |
| Locator strategy | `pages/*.py` | Prefer user-facing or test ids: `get_by_test_id` > `get_by_role` / label > `#id` > CSS > XPath. |
| Custom test-id attribute | `_use_data_test_attribute` | The site uses `data-test`, so `set_test_id_attribute("data-test")` makes `get_by_test_id` work. |
| Lazy locators | `self.username = page.locator(...)` in `__init__` | A Locator is a recipe, not an element. It is found fresh at every use, so no stale-element errors. |
| Filtering locators | `InventoryPage.item_card()` | `items.filter(has=...)`: "the product card that contains this name", with no XPath. |
| Reusing login (session state) | `auth_cookies` + `inventory_page` | Log in once, save the cookies, add them to each new context. Same idea as `storage_state`. |
| Multiple contexts | `test_two_users_are_isolated_in_separate_contexts` | Two users at once in one browser, with fully separate sessions. |
| Cookies and storage | `test_login_sets_session_cookie`, `test_cart_is_stored_in_local_storage` | `context.cookies()`, `page.evaluate("localStorage...")`. |
| Network: block | `test_products_still_work_when_images_are_blocked` | `page.route(pattern, route.abort)`. |
| Network: mock | `test_images_can_be_replaced_with_a_mock`, `test_social_link_opens_in_new_tab` | `route.fulfill(...)` returns a fake response, so no real backend is needed. |
| Network: monitor | `test_no_broken_requests_on_the_products_page` | `page.on("response")` / `page.on("requestfailed")` to catch 4xx/5xx. |
| Wait for a response | `test_wait_for_a_specific_response` | `with page.expect_response(...)` around the action that triggers it. |
| JS errors | `test_no_javascript_errors_during_login` | `page.on("pageerror")` collects uncaught exceptions. |
| New tab / popup | `test_social_link_opens_in_new_tab` | `with page.expect_popup()` catches the new page object. |
| Run JavaScript | `test_page_title_via_javascript` | `page.evaluate("() => document.title")`. |
| Keyboard | `test_keyboard_navigation_on_login_form`, `login_with_enter_key` | `keyboard.type/press`, `locator.press("Enter")`. |
| Device emulation | `mobile_page`, `--device` | Viewport, user agent, touch and pixel ratio from `playwright.devices`. |
| Cross-browser | `--browser firefox`, CI matrix | Same tests on Chromium, Firefox and WebKit (Safari's engine). |
| Screenshots | `--screenshot=only-on-failure`, `test_full_page_screenshot_is_saved` | Full page or a single element. |
| Trace viewer | `--tracing=retain-on-failure` | A recording of every step with DOM snapshots, network and console. Best debugging tool. |
| API testing | `tests/api/conftest.py`, `api/client.py` | `playwright.request.new_context(base_url=...)`, then `get/post/put/patch/delete`. |

### Framework design

| Concept | Where | How to explain it |
|---|---|---|
| Page Object Model | `pages/` | Locators and actions per page; tests read like user stories; a UI change means one file changes. |
| Base page | `pages/base_page.py` | Shared `open()`, `expect_loaded()`, title locator. |
| Component object | `pages/components/header.py` | The header is on every page, so it is one class that pages compose. |
| Fluent navigation | `cart.checkout().fill(...).continue_to_overview()` | Methods return the next page object. |
| No asserts in pages | `pages/` | Pages only confirm they are loaded; business checks stay in tests. |
| API client pattern | `api/client.py` | One method per endpoint; one `_send()` for timing, logging and report steps. |
| Config vs data | `config/settings.py` vs `data/` | Config = where and how (URLs, timeouts, from env vars). Data = what (users, products, cases). |
| Environment switching | env vars, `--base-url`, `--api-base-url` | Same code for dev, staging and prod; nothing hard-coded in tests. |
| Money with Decimal | `utils/shop.py` | Floats give `0.1 + 0.2 = 0.30000000000000004`; Decimal is exact. |
| Unit tests for helpers | `tests/unit/` | If the totals helper were wrong, every checkout test would compare against a wrong number. |
| Schema validation | `utils/schema.py`, `api/schemas/` | Checks the whole response shape at once and lists every problem. |
| Soft-assert pattern | `test_every_price_matches_catalogue` | Collect all mismatches, then fail once with the full list. |
| Evidence on failure | hook + pytest-playwright options | Screenshot, trace and URL, in `test-results/` and the Allure report. |
| CI pipeline | `.github/workflows/tests.yml` | Smoke first (fast feedback), then regression on two browsers in parallel, with reports uploaded. |

---

## 4. Testing concepts shown in the suite

| Concept | Example |
|---|---|
| Positive testing | `test_standard_user_can_log_in` |
| Negative testing | `test_invalid_login_shows_error`, `test_unknown_product_returns_404` |
| Equivalence partitioning | Invalid logins grouped by kind: locked, wrong password, unknown user, empty field, wrong case |
| Boundary values | Zero price, very long title, `limit=1`, `skip=50`, the cheapest single item |
| End-to-end | `test_customer_can_place_an_order` |
| Security | `test_protected_pages_need_login`, back button after logout, empty-cart checkout blocked, invalid token → 401 |
| Accessibility basics | Image alt text, keyboard-only login |
| Non-functional | API response time, the slow `performance_glitch_user` |
| Smoke vs regression | `-m smoke` (8 critical tests) vs `-m regression` (the full functional suite) |
| Test pyramid | 13 unit (fast) → 30 API (fast, stable) → 68 UI (slower, cover user flows) |
| Test independence | New browser context per test; function-scoped payload fixtures; no test relies on another |
| Known bug handling | `xfail` with a reason, strict mode (found on the live API: `/auth/me` without a token returns 200) |

---

## 5. Likely interview questions, with answers

**1. Why Playwright over Selenium?**
Auto-waiting and web-first assertions remove most flakiness. One install gives Chromium, Firefox and WebKit with no
driver management. Contexts make isolation cheap. It has built-in network interception, the trace viewer and API
testing. Selenium is still fine and has the bigger ecosystem (Grid, Appium for mobile), which is why mobile stays on Appium.

**2. What is the difference between a browser, a context and a page?**
Browser = the launched app (one per worker here). Context = an isolated session, like a fresh incognito profile.
Page = a tab inside a context. A new context per test gives isolation almost for free.

**3. How do you avoid logging in before every test?**
`auth_cookies` (session scope) logs in once through the UI and keeps the cookies. `inventory_page` adds them to each
new context and opens the products page directly. With xdist, each worker logs in once.

**4. How do you handle waits?**
I don't write sleeps. Actions auto-wait; `expect()` retries assertions. For something genuinely slow I raise the
timeout on that one assertion (`test_performance_glitch_user_still_logs_in`). For network-driven changes I use
`expect_response` or `wait_for_load_state`.

**5. What's the difference between `assert` and `expect`?**
`assert` checks once, right now. `expect(locator)` retries until the condition holds or the timeout ends. I use
`expect` for anything on the page and `assert` for plain Python values I've already read.

**6. Explain fixture scopes, and when you would use session scope.**
Function: new per test (isolation). Class/module: shared within a group. Session: once per run (expensive setup like
login, API context, DB connection). Rule: the widest scope that doesn't let tests affect each other.

**7. How does `yield` work in a fixture?**
Code before `yield` is setup, the yielded value goes to the test, and code after runs as teardown, even when the
test fails.

**8. What is `conftest.py`?**
A file pytest loads automatically for its folder and the folders below. Fixtures and hooks there are available
without imports. I split it: root (all tests), `ui/` (browser), `api/` (API).

**9. How do you do data-driven testing?**
`@pytest.mark.parametrize`, with data from CSV/JSON through `as_params()`, which also sets readable test ids.

**10. How do you run only some tests?**
Markers (`-m "smoke"`, `-m "api and not slow"`), keywords (`-k sort`), a path, or a node id
(`file.py::test_name`).

**11. How do you run tests in parallel, and what makes that safe?**
`pytest -n 4` with xdist. It's safe because tests share nothing: new context per test, no shared mutable data, and
session fixtures are created per worker.

**12a. What did the first run against the live sites teach you?**
Five things the test doubles could not show: the API accepted `/auth/me` without a token (now a strict xfail), the site had
fixed the empty-cart checkout bug (strict xfail turned red, so it became a normal test), a role-based locator matched
three elements (strict mode), the SPA returns 404 for deep-link documents (so I monitor resources instead), and the
footer link ids had changed (so I locate by behaviour: any footer link opening a new tab).

**12. How do you deal with flaky tests?**
First find the cause: usually a missing wait, shared state or test-order dependency. Use web-first assertions and
isolated contexts. `--reruns 1` is a CI safety net, and every rerun gets looked at.

**13. What happens when a test fails? How do you debug it?**
A screenshot and a trace are saved for that test. I open the trace (`playwright show-trace`) and step through every
action with the DOM, network and console at each step. The Allure report also has the screenshot and the URL.

**14. How do you test APIs here?**
Playwright's `APIRequestContext` through a client class. For each endpoint: status code, JSON schema, data values,
negative cases (404, 400, 401), and response time.

**15. Why validate with a JSON schema?**
One call checks required fields, types and ranges, and reports every violation. It catches contract changes that
individual asserts miss.

**16. How do you handle authentication in API tests?**
A session fixture logs in once and returns the token. Tests pass it as a Bearer header. Separate tests check the
negative paths: no token and an invalid token both return 401.

**17. How do you mock a backend in UI tests?**
`page.route(pattern, handler)` with `route.fulfill(status, body)` to return fake data, or `route.abort()` to
simulate an outage. I use it for images and for an external site in the new-tab test.

**18. Why the Page Object Model? Any downsides?**
One place per page for locators and actions: easy maintenance, readable tests. The downside is that large page
classes become "god objects", so I split shared parts into components (the header) and keep asserts out of pages.

**19. How do you choose locators?**
Test ids or user-facing attributes first (role, label, text), then ids, then CSS. XPath only as a last resort.
Stable attributes survive redesigns.

**20. How do you switch environments?**
`--base-url` for the UI, `--api-base-url` or environment variables for everything else. Nothing is hard-coded in tests.

**21. What does the hook in `tests/conftest.py` do?**
`pytest_runtest_makereport` runs after each test phase. If the test body failed and it had a page, it attaches a
full-page screenshot and the URL to Allure. It's wrapped in try/except so evidence collection never hides the real failure.

**22. Why Decimal for prices?**
Binary floats can't represent most decimals exactly. Decimal with half-up rounding matches how the shop calculates tax.

**23. Walk me through your CI pipeline.**
On push and PR: a smoke job on Chromium; if it passes, regression runs on Chromium and Firefox in parallel (xdist,
one rerun). HTML and Allure results are uploaded always; traces and screenshots are uploaded on failure. A nightly
schedule runs everything.

**24. Robot Framework or Pytest?**
I've built the same site in both (robot-web-saucedemo). Robot suits teams with non-programmers: keyword syntax, rich
logs out of the box. Pytest suits engineering-heavy teams: plain Python, more flexible fixtures, easier to extend
and unit-test, and the huge plugin ecosystem.

**25. What would you add next?**
Visual regression (screenshot comparison), accessibility scans with axe-core, Appium mobile tests under the same
Pytest runner, a Locust or k6 load test for the API, and test-data setup through the API instead of the UI.

---

## 6. Live demo script (5 minutes)

```bash
source .venv/bin/activate
pytest -m smoke --headed --slowmo 300          # watch the critical flow
pytest tests/ui/test_login.py -v               # each CSV row shows as its own test
pytest -m api -v                               # no browser, under 10 seconds
pytest -n 4                                    # the whole suite in parallel
pytest --collect-only -q | tail -1             # "111 tests collected"
python -m playwright show-trace test-results/<failed-test>/trace.zip   # if anything failed
```

To show debugging: change an expected value in a test, run it, then open the trace.

---

## 7. Comparison cheat sheet

| | Selenium | Playwright |
|---|---|---|
| Waiting | Manual explicit waits | Auto-wait + retrying assertions |
| Browsers | Needs a driver per browser | Bundled Chromium, Firefox, WebKit |
| Isolation | New driver = slow | New context = milliseconds |
| Network mocking | Not built in | `page.route` |
| Debugging | Screenshots, logs | Trace viewer |
| API testing | Separate library | Built in |
| Mobile apps | Appium | Not supported (device emulation only) |

| | Robot Framework | Pytest |
|---|---|---|
| Syntax | Keywords, tabular | Plain Python |
| Setup | `Test Setup` / `Teardown` | Fixtures with scopes and `yield` |
| Data-driven | `[Template]` | `parametrize` |
| Tags | `[Tags]` + `-i` | Markers + `-m` |
| Parallel | pabot | pytest-xdist |
| Reports | `log.html`, `report.html` built in | pytest-html, Allure (plugins) |
