# Playwright + Pytest automation framework

UI tests for [saucedemo.com](https://www.saucedemo.com) (a practice shop: login, products, cart, checkout)
and API tests for [dummyjson.com](https://dummyjson.com) (a free practice REST API), in one Python framework.

**111 tests**: 68 UI · 30 API · 13 unit. Built with Playwright for Python, Pytest, the Page Object Model,
data-driven tests, parallel runs, retries, HTML and Allure reports, and GitHub Actions CI.

## Tech stack

| Package | Version | Used for |
|---|---|---|
| pytest | 9.2.0 | Test runner: discovery, fixtures, markers, parametrize, hooks |
| playwright | 1.65.3 | Browser automation (Chromium, Firefox, WebKit) and API requests |
| pytest-playwright | 0.10.0 | Plugin that gives tests ready `browser` / `context` / `page` fixtures and CLI options |
| pytest-xdist | 3.8.0 | Parallel runs (`-n 4`) |
| pytest-rerunfailures | 16.7 | Retry flaky failures (`--reruns 1`) |
| pytest-html | 4.2.0 | One-file HTML report |
| allure-pytest | 2.16.2 | Allure report with steps, screenshots and API responses |
| jsonschema | 4.26.0 | Validates API response structure |

## Project structure

```
playwright-pytest-saucedemo/
├── pytest.ini                  # pytest settings: base_url, markers, default options, logging
├── requirements.txt
├── config/settings.py          # URLs, credentials, thresholds (overridable by env vars)
├── data/
│   ├── test_data.py            # users, product catalogue, customer, tax rate
│   ├── invalid_logins.csv      # data-driven login cases (one row = one test)
│   └── checkout_validation.json
├── pages/                      # Page Object Model
│   ├── base_page.py            # shared by every page
│   ├── components/header.py    # cart badge + menu, reused by all inner pages
│   ├── login_page.py · inventory_page.py · product_page.py
│   ├── cart_page.py · checkout_page.py (3 steps)
├── api/
│   ├── client.py               # DummyJsonClient: one method per endpoint
│   └── schemas/*.json          # JSON schemas for API responses
├── utils/
│   ├── shop.py                 # money maths (Decimal), product slugs
│   ├── data_loader.py          # CSV/JSON -> pytest params
│   └── schema.py               # JSON schema assertion
├── tests/
│   ├── conftest.py             # ALL tests: CLI option, settings, logging, failure-evidence hook
│   ├── ui/conftest.py          # UI fixtures: login once, page objects, factory, devices
│   ├── ui/test_login.py · test_inventory.py · test_cart.py · test_checkout.py
│   ├── ui/test_network.py      # block / mock / monitor network traffic
│   ├── ui/test_browser_features.py  # contexts, cookies, devices, new tab, JS, screenshots
│   ├── api/conftest.py         # API request context, client, token
│   ├── api/test_products_api.py · test_auth_api.py · test_crud_api.py
│   └── unit/test_shop_utils.py # tests for the framework's own helpers
├── docs/INTERVIEW_GUIDE.md     # every concept explained + interview questions
└── .github/workflows/tests.yml # CI: smoke, then regression on Chromium + Firefox
```

## Setup (macOS)

Needs Python 3.10 or newer (`python3 --version`).

```bash
cd ~/Niranjan/projects/playwright-pytest-saucedemo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium firefox webkit
```

Optional, to view Allure reports: `brew install allure`.

First time only: put the CI workflow and VS Code settings in place (they are kept in `setup/`):

```bash
mkdir -p .github/workflows .vscode
mv setup/tests.yml .github/workflows/tests.yml
mv setup/vscode-settings.json .vscode/settings.json
mv setup/vscode-extensions.json .vscode/extensions.json
rmdir setup
```

In VS Code, accept the recommended extensions (Python, Playwright). The Testing panel then lists every test.

## Commands

| Goal | Command |
|---|---|
| Run everything | `pytest` |
| See the browser | `pytest --headed --slowmo 300` |
| Only smoke tests | `pytest -m smoke` |
| Only API tests (no browser) | `pytest -m api` |
| UI tests except slow ones | `pytest tests/ui -m "not slow"` |
| One file | `pytest tests/ui/test_checkout.py` |
| One test | `pytest tests/ui/test_login.py::test_user_can_log_out` |
| By name keyword | `pytest -k "sort or totals"` |
| Another browser | `pytest --browser firefox` (or `webkit`) |
| Several browsers | `pytest --browser chromium --browser firefox` |
| Real Chrome / Edge | `pytest --browser-channel chrome` |
| Mobile emulation for all tests | `pytest --device "iPhone 13"` |
| Parallel, 4 workers | `pytest -n 4` |
| Retry failures once | `pytest --reruns 1 --reruns-delay 2` |
| Stop at first failure | `pytest -x` |
| Rerun only last failures | `pytest --lf` |
| Live logs in the console | `pytest -o log_cli=true` |
| HTML report | `pytest --html=reports/report.html --self-contained-html` |
| Allure report | `pytest --alluredir=reports/allure-results` then `allure serve reports/allure-results` |
| Trace of every test | `pytest --tracing on` |
| Video of failures | `pytest --video retain-on-failure` |
| Another environment | `pytest --base-url https://staging.example.com --api-base-url https://api.staging.example.com` |
| List tests without running | `pytest --collect-only -q` |
| Show slowest tests | `pytest --durations=10` |

### When a test fails

Failed UI tests leave evidence in `test-results/<test-name>/`:

- `test-failed-1.png`: full-page screenshot
- `trace.zip`: open it with `python -m playwright show-trace test-results/<test-name>/trace.zip` to replay
  every step with DOM snapshots, network calls and console logs

The Allure report also gets the screenshot and the URL, attached by the hook in `tests/conftest.py`.

## Execution flow

1. `pytest` reads `pytest.ini` (paths, base URL, markers, default options).
2. It loads `tests/conftest.py`, then `tests/ui/conftest.py` or `tests/api/conftest.py` for the folder.
3. It collects tests. `parametrize` turns one function into many test cases (each CSV row is a test).
4. For each UI test, fixtures are created in dependency order:
   `playwright` → `browser` (once per worker) → `context` (new per test) → `page` → page-object fixtures.
5. `auth_cookies` logs in once per session; `inventory_page` reuses those cookies, so the test starts on Products.
6. The test calls page-object methods; Playwright auto-waits before every action; `expect()` retries assertions.
7. Teardown runs after `yield` in reverse order: contexts and pages close even if the test failed.
8. The `pytest_runtest_makereport` hook attaches a screenshot to Allure for failures;
   pytest-playwright saves the screenshot and trace to `test-results/`.
9. Reports are written: terminal summary, plus HTML / Allure if asked.

## Push to GitHub

```bash
cd ~/Niranjan/projects/playwright-pytest-saucedemo
git init
git add .
git commit -m "Playwright + Pytest framework: UI, API, CI"
git branch -M main
git remote add origin https://github.com/<your-username>/playwright-pytest-saucedemo.git
git push -u origin main
```

After the push, the **Actions** tab runs the CI workflow.

## Notes

- DummyJSON simulates writes: POST/PUT/PATCH/DELETE return realistic responses but nothing is saved.
- `test_protected_endpoint_without_token_is_rejected` is marked `xfail`: on the live API, `/auth/me` answers 200
  even without a token. Strict mode makes it fail loudly if the API is ever fixed.
- Sauce Demo is a single-page app: deep links such as `/inventory.html` return HTTP 404 while the page still renders,
  so network checks look at page resources, not the HTML document.
