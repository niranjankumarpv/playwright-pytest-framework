# Failures from the first live run, and how they were fixed

First run against the real saucedemo.com and dummyjson.com, 5 Dec 2026:
**105 passed, 6 failed.** After the fixes: 110 passed, 1 xfailed (a known API bug, kept on purpose).

The suite was first built and run against local copies of both sites, because the build
environment could not reach the internet. These 6 failures are exactly the things a copy cannot
show: how the real sites behave today.

| # | Test | Root cause | Type |
|---|---|---|---|
| 1 | `test_protected_endpoint_without_token_is_rejected` | Real API bug: `/auth/me` returns 200 without a token | Product bug found |
| 2 | `test_checkout_should_be_blocked_for_empty_cart` | Known bug was fixed by the site; strict xfail caught it | Test outdated |
| 3 | `test_add_button_switches_to_remove` | Locator matched 3 elements (strict mode) | Locator too broad |
| 4 | `test_wait_for_a_specific_response` | SPA returns HTTP 404 for deep-link pages | Wrong assumption about the app |
| 5 | `test_no_broken_requests_on_the_products_page` | Same as 4 | Wrong assumption about the app |
| 6 | `test_social_link_opens_in_new_tab` | `data-test="social-twitter"` no longer exists | Locator changed in the app |

---

## 1. API accepted a request with no token

**Error**
```
assert response.status == 401
AssertionError: assert 200 == 401
GET /auth/me -> 200 (171 ms)
```

**Root cause:** a real security gap in the API. A protected endpoint should reject a request with no token
(401 Unauthorized), but DummyJSON answers 200.

**How it was diagnosed:** the client logs every call (`GET /auth/me -> 200`), so the status was visible
straight away. The test with an *invalid* token still got 401, which proved the test itself was right and
only the "no token at all" case is broken.

**Fix:** the test was not weakened. It was marked as a known bug:
```python
@pytest.mark.xfail(reason="Known API gap found on the live site: DummyJSON answers /auth/me "
                          "with 200 even when no token is sent", strict=True)
```
- The build stays green, but the bug is visible in every report as XFAIL with the reason.
- `strict=True`: if the API is ever fixed, the test passes unexpectedly (XPASS) and the run fails,
  so someone removes the marker.

**Concepts:** negative security testing, `xfail` vs `skip`, `xfail_strict`.

**Interview question:** *"Have your tests ever found a real bug? What did you do?"*
> "Yes. My auth tests check that a protected endpoint rejects requests. With an invalid token it returned 401
> as expected, but with no token at all it returned 200: a real authorization gap. I didn't delete or loosen
> the test. I marked it as a strict xfail with the reason, so it stays visible in every report without
> blocking the pipeline, and I'd log a defect. If the API gets fixed, the strict xfail turns red, which
> reminds us to make it a normal check again."

---

## 2. A "known bug" had been fixed: strict xfail turned red

**Error**
```
[XPASS(strict)] Known gap in the demo site: checkout is allowed with an EMPTY cart
```

**Root cause:** I had marked "checkout with an empty cart" as a known site bug (xfail). The live site now
blocks it, so the test passed, and `xfail_strict = true` in `pytest.ini` turns an unexpected pass into a failure.

**Fix:** removed the xfail and made it a normal negative test: `test_checkout_is_blocked_for_empty_cart`.

**Concepts:** `xfail_strict`, keeping known-bug markers honest, negative testing.

**Interview question:** *"What is the difference between skip and xfail? Why strict?"*
> "Skip means don't run it, for example the wrong browser or environment. Xfail means run it, but I expect it
> to fail because of a known bug. Strict xfail fails the build if the test unexpectedly passes. That happened to
> me: the site fixed an empty-cart checkout bug, strict mode turned the test red, and I converted it into a
> normal regression test. Without strict mode, that marker would have hidden a passing test forever."

---

## 3. Strict mode violation: locator matched 3 elements

**Error**
```
Error: strict mode violation: ... get_by_role("button") resolved to 3 elements:
  1) <a href="#" role="button" data-test="item-2-img-link" ...>
  2) <a href="#" role="button" data-test="item-2-title-link" ...>
  3) <button data-test="add-to-cart-sauce-labs-onesie">Add to cart</button>
```

**Root cause:** inside a product card, the image link and the title link both carry `role="button"`.
`get_by_role("button")` therefore matched 3 elements. Playwright's **strict mode** refuses to act on or assert
against an ambiguous locator, instead of silently picking the first one, which might be the wrong element.

**How it was diagnosed:** the error message itself lists all 3 matches with their HTML and suggests a unique
locator for each one.

**Fix:**
```python
# before
expect(card.get_by_role("button")).to_have_text("Add to cart")
# after
button = card.locator("button")      # only the real <button> element
expect(button).to_have_text("Add to cart")
```

**Concepts:** Playwright strict mode, locator specificity, ARIA roles vs HTML tags.

**Interview question:** *"What is strict mode in Playwright?"*
> "A locator used for an action or assertion must resolve to exactly one element. If it matches several,
> Playwright throws an error instead of guessing. In my project, `get_by_role('button')` inside a product card
> matched the real button plus two links that had `role=button`. The error listed all three, so the fix was quick:
> I narrowed it to the `<button>` element. Selenium would have silently used the first match, which was a link,
> and the test would have checked the wrong thing."

---

## 4 and 5. The page loads, but the server says 404

**Errors**
```
test_wait_for_a_specific_response:
  assert response_info.value.ok   ->  False   (url .../inventory.html)

test_no_broken_requests_on_the_products_page:
  Broken requests:
  404 https://www.saucedemo.com/inventory.html
```

**Root cause:** Sauce Demo is a **single-page application (SPA)** hosted as static files. Opening a deep link
such as `/inventory.html` directly returns **HTTP 404** for the HTML document; the JavaScript app then loads
and renders the products page anyway. Every UI test that opens that page passed, so the page really works.
My assumption that "status 200 = page OK" was wrong for this app.

**Fix:** check what the page actually loads, not the document's status.
```python
def is_page_resource(request, base_url):
    # site's own scripts, styles, images, API calls: not the HTML document
    return request.url.startswith(base_url) and request.resource_type != "document"
```
- The broken-requests monitor now ignores the document and fails on any broken script, style or image.
- `expect_response` now waits for the first product **image** and checks it is OK and really an image.

**Concepts:** SPAs and client-side routing, `resource_type`, network listeners, `expect_response`,
not trusting assumptions.

**Interview question:** *"A test fails with 404 but the page works in the browser. How do you investigate?"*
> "I check what returned the 404. On Sauce Demo it was the HTML document for a deep link: the site is a
> single-page app on static hosting, so the server answers 404 and the JavaScript app still renders the page.
> All the UI tests on that page passed, which confirmed the page was fine. So I changed the network check to
> monitor the resources the page loads (scripts, styles, images) by `resource_type`, and ignore the document.
> In a real project I'd also raise it with the dev team, because a 404 on real pages hurts SEO and monitoring."

---

## 6. Locator no longer exists: timeout

**Error**
```
TimeoutError: Locator.click: Timeout 30000ms exceeded.
  - waiting for get_by_test_id("social-twitter")
```

**Root cause:** the footer link's `data-test="social-twitter"` is gone, most likely renamed after Twitter became X.
Playwright's auto-wait waited the full 30 seconds for an element that never appeared.

**Fix:** locate by **behaviour**, not by a name that can change, and mock every external site:
```python
page.context.route(lambda url: not url.startswith(base_url),        # any external URL
                   lambda route: route.fulfill(body="mocked external page"))
footer_link = page.locator("footer a[target='_blank']").first         # any link opening a new tab
expect(footer_link).to_be_visible()
with page.expect_popup() as popup_info:
    footer_link.click()
```
- `route()` with a Python function as the URL matcher covers X, LinkedIn and Facebook alike.
- The test checks the real requirement, "a footer link opens a new tab", not the brand name.
- `expect(...).to_be_visible()` first gives a clear 5-second assertion failure instead of a 30-second click timeout.

**Concepts:** locator resilience, auto-wait and timeouts, `expect_popup`, mocking third-party sites.

**Interview question:** *"How do you make tests survive UI changes?"*
> "Locate by what the user sees or what the element does: role, label, test id, or behaviour, never by long
> XPath or styling classes. And keep locators in page objects, so a change is a one-line fix. In my project a
> social link's test id changed after Twitter became X. I rewrote the test to find any footer link that opens a
> new tab, and mocked all external sites with a route. Now it tests the requirement, not the brand name, and it
> never depends on a third-party site being up."

---

## Debugging approach used every time

1. **Read the full error.** Playwright errors list the locator, what it matched, and the call log.
2. **Check the logs.** Each API call is logged with status and time; each test logs START and END.
3. **Reproduce alone:** `pytest tests/ui/test_network.py::test_wait_for_a_specific_response --headed`
4. **Open the trace** for UI failures: `python -m playwright show-trace test-results/<test>/trace.zip`
5. **Decide whose problem it is:** product bug (report it, xfail), outdated test (update it), or wrong assumption
   (fix the test and document why).
6. **Never weaken a test just to make it green.** Every fix above still checks the real requirement.

## One-line summary for interviews

> "My first run against the live sites had 6 failures out of 111. One was a real authorization bug in the API,
> one was a known bug the site had since fixed, and four came from my own assumptions: a too-broad locator, a
> single-page app returning 404 for deep links, and a renamed link. Each fix kept the test's intent; none
> weakened it."
