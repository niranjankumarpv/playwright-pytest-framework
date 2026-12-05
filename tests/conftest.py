"""Root conftest: shared by EVERY test (unit, API and UI).

conftest.py files are loaded automatically by pytest, no import needed. They form a
hierarchy: fixtures here are visible to all tests; tests/ui/conftest.py adds browser-only
fixtures, tests/api/conftest.py adds API-only fixtures.

This file shows:
  - a custom command-line option   (pytest_addoption)
  - session-scoped fixtures        (created once per run, or once per xdist worker)
  - an autouse fixture             (runs for every test without being requested)
  - a hook                         (pytest_runtest_makereport) to attach evidence on failure
"""
import logging
from dataclasses import replace

import allure
import pytest

from config.settings import SETTINGS, Settings

log = logging.getLogger("tests")


# ---------- custom command-line option ----------
def pytest_addoption(parser):
    parser.addoption(
        "--api-base-url",
        action="store",
        default=None,
        help="Override the API base URL, e.g. --api-base-url=https://staging.example.com",
    )


# ---------- session fixtures ----------
@pytest.fixture(scope="session")
def settings(pytestconfig) -> Settings:
    """Settings for this run: env vars from config/settings.py, then command-line overrides."""
    api_url = pytestconfig.getoption("--api-base-url")
    return replace(SETTINGS, api_base_url=api_url) if api_url else SETTINGS


# ---------- autouse fixture ----------
@pytest.fixture(autouse=True)
def _log_test_boundaries(request):
    """Writes a start/end line for every test: handy when reading CI logs."""
    log.info("START %s", request.node.nodeid)
    yield                       # the test runs here
    log.info("END   %s", request.node.nodeid)


# ---------- hook: attach evidence to the Allure report when a UI test fails ----------
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Runs after each test phase (setup / call / teardown).

    pytest-playwright already saves a screenshot and trace to test-results/ on failure.
    This hook ALSO puts the screenshot and the URL straight into the Allure report,
    so whoever reads the report sees the failure without digging through folders.
    """
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page is not None and not page.is_closed():
            try:
                allure.attach(page.screenshot(full_page=True), name="screenshot on failure",
                              attachment_type=allure.attachment_type.PNG)
                allure.attach(page.url, name="url on failure", attachment_type=allure.attachment_type.TEXT)
            except Exception as err:  # never let evidence-collection hide the real failure
                log.warning("Could not attach failure evidence: %s", err)
