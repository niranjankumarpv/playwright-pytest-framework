"""Settings that are not test data: URLs, credentials, thresholds.

Every value can be overridden with an environment variable, so CI can point the
same code at another environment without editing files, e.g.

    API_BASE_URL=https://staging-api.example.com pytest -m api

The UI base URL is NOT here: pytest-playwright owns it (pytest.ini `base_url`,
or `--base-url` on the command line).
"""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    # Sauce Demo shares one password for all its demo users
    sauce_password: str = os.getenv("SAUCE_PASSWORD", "secret_sauce")

    # DummyJSON: free public REST API used for the API tests
    api_base_url: str = os.getenv("API_BASE_URL", "https://dummyjson.com")
    api_username: str = os.getenv("API_USERNAME", "emilys")
    api_password: str = os.getenv("API_PASSWORD", "emilyspass")

    # Non-functional thresholds
    api_max_response_ms: int = int(os.getenv("API_MAX_RESPONSE_MS", "3000"))
    slow_login_timeout_ms: int = int(os.getenv("SLOW_LOGIN_TIMEOUT_MS", "15000"))


SETTINGS = Settings()
