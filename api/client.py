"""API client for DummyJSON (https://dummyjson.com), built on Playwright's APIRequestContext.

Why a client class? The same idea as a page object, for APIs:
  - tests call `api.get_product(1)` instead of repeating URLs and headers,
  - if an endpoint changes, one method changes, not twenty tests.
The client only SENDS requests and returns the raw response; tests do the asserting.

Note: DummyJSON simulates writes. POST/PUT/PATCH/DELETE return realistic responses
but nothing is stored, so a created product cannot be fetched back afterwards.
"""
import logging
import time

import allure
from playwright.sync_api import APIRequestContext, APIResponse

log = logging.getLogger(__name__)


class DummyJsonClient:
    def __init__(self, request: APIRequestContext):
        self.request = request
        self.last_elapsed_ms: float = 0.0

    def _send(self, method: str, path: str, **kwargs) -> APIResponse:
        """Every call goes through here: one place for timing, logging and report steps."""
        with allure.step(f"{method.upper()} {path}"):
            start = time.perf_counter()
            response = self.request.fetch(path, method=method.upper(), **kwargs)
            self.last_elapsed_ms = (time.perf_counter() - start) * 1000
            log.info("%s %s -> %s (%.0f ms)", method.upper(), path, response.status, self.last_elapsed_ms)
            allure.attach(response.text(), name=f"{method.upper()} {path} response",
                          attachment_type=allure.attachment_type.JSON)
        return response

    # ---------- products ----------
    def get_products(self, limit: int | None = None, skip: int | None = None,
                     select: str | None = None) -> APIResponse:
        params = {k: v for k, v in {"limit": limit, "skip": skip, "select": select}.items() if v is not None}
        return self._send("get", "/products", params=params)

    def get_product(self, product_id: int | str) -> APIResponse:
        return self._send("get", f"/products/{product_id}")

    def search_products(self, query: str) -> APIResponse:
        return self._send("get", "/products/search", params={"q": query})

    def get_categories(self) -> APIResponse:
        return self._send("get", "/products/categories")

    def get_products_by_category(self, slug: str) -> APIResponse:
        return self._send("get", f"/products/category/{slug}")

    def add_product(self, payload: dict) -> APIResponse:
        return self._send("post", "/products/add", data=payload)

    def update_product(self, product_id: int, payload: dict) -> APIResponse:
        return self._send("put", f"/products/{product_id}", data=payload)

    def patch_product(self, product_id: int, payload: dict) -> APIResponse:
        return self._send("patch", f"/products/{product_id}", data=payload)

    def delete_product(self, product_id: int) -> APIResponse:
        return self._send("delete", f"/products/{product_id}")

    # ---------- auth ----------
    def login(self, username: str, password: str, expires_in_mins: int = 30) -> APIResponse:
        return self._send("post", "/auth/login",
                          data={"username": username, "password": password, "expiresInMins": expires_in_mins})

    def me(self, token: str | None = None) -> APIResponse:
        headers = {"Authorization": f"Bearer {token}"} if token is not None else {}
        return self._send("get", "/auth/me", headers=headers)
