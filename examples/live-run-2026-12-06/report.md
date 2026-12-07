# QA swarm report

Target: `http://127.0.0.1:5077`  
Generated: 2026-12-07T04:05:15+00:00  
Page runs: 180  (run errors: 0; deterministic re-runs per unconfirmed finding: 2)

## Summary

| Distinct findings | Confirmed | Unconfirmed |
|---|---|---|
| 27 | 26 | 0 |

## Confirmed findings

| ID | Type | Page | Message | Agents | Devices | Repro rate | Confirmed by |
|---|---|---|---|---|---|---|---|
| QS-ca658be6 | a11y_button_name | `/` | button without accessible name: button.nav-toggle | a11y-visual, happy-path | Pixel 7, iPhone 15 | 100% (12/12) | multiple agents |
| QS-7a3f7f3a | a11y_button_name | `/about` | button without accessible name: button.nav-toggle | a11y-visual, happy-path | Pixel 7, iPhone 15 | 100% (12/12) | multiple agents |
| QS-c3359636 | a11y_button_name | `/account` | button without accessible name: button.nav-toggle | happy-path | Pixel 7, iPhone 15 | 100% (4/4) | deterministic reproduction |
| QS-4d806547 | a11y_button_name | `/cart` | button without accessible name: button.nav-toggle | a11y-visual, adversarial, happy-path | Pixel 7, iPhone 15 | 100% (28/28) | multiple agents |
| QS-4b7b24cb | a11y_button_name | `/checkout` | button without accessible name: button.nav-toggle | a11y-visual | Pixel 7, iPhone 15 | 100% (4/4) | deterministic reproduction |
| QS-e9c044f7 | a11y_button_name | `/login` | button without accessible name: button.nav-toggle | a11y-visual, adversarial, happy-path | Pixel 7, iPhone 15 | 100% (20/20) | multiple agents |
| QS-c932f93a | a11y_button_name | `/no-such-page-xyz` | button without accessible name: button.nav-toggle | a11y-visual | Pixel 7, iPhone 15 | 100% (4/4) | deterministic reproduction |
| QS-a5e1f274 | a11y_button_name | `/nope` | button without accessible name: button.nav-toggle | adversarial | Pixel 7, iPhone 15 | 100% (4/4) | deterministic reproduction |
| QS-26bcbc27 | a11y_button_name | `/product/-1` | button without accessible name: button.nav-toggle | adversarial | Pixel 7, iPhone 15 | 100% (4/4) | deterministic reproduction |
| QS-0b6f52f0 | a11y_button_name | `/product/:id` | button without accessible name: button.nav-toggle | a11y-visual, adversarial, happy-path | Pixel 7, iPhone 15 | 100% (36/36) | multiple agents |
| QS-8f5173d4 | a11y_button_name | `/product/abc` | button without accessible name: button.nav-toggle | adversarial | Pixel 7, iPhone 15 | 100% (4/4) | deterministic reproduction |
| QS-dbb61d73 | a11y_button_name | `/products` | button without accessible name: button.nav-toggle | a11y-visual, adversarial, happy-path | Pixel 7, iPhone 15 | 100% (32/32) | multiple agents |
| QS-18d16cd4 | a11y_button_name | `/search` | button without accessible name: button.nav-toggle | adversarial, happy-path | Pixel 7, iPhone 15 | 100% (12/12) | multiple agents |
| QS-05cdfe9f | a11y_button_name | `/shipping` | button without accessible name: button.nav-toggle | a11y-visual, happy-path | Pixel 7, iPhone 15 | 100% (8/8) | multiple agents |
| QS-aa43a847 | a11y_img_alt | `/product/:id` | image without alt attribute: img[src=/img/1.svg] | a11y-visual, adversarial, happy-path | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (80/80) | multiple agents |
| QS-b05cd1bd | a11y_input_label | `/login` | form field without accessible label: input[name=email] type=email | a11y-visual, adversarial, happy-path | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (40/40) | multiple agents |
| QS-113ad27c | http_error | `/cart` | HTTP 404 GET http://127.0.0.1:5077/cart/ | adversarial | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (10/10) | deterministic reproduction |
| QS-dfb04c39 | http_error | `/login` | HTTP 404 GET http://127.0.0.1:5077/login/ | adversarial | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (10/10) | deterministic reproduction |
| QS-5fcf1bc1 | http_error | `/products` | HTTP 404 GET http://127.0.0.1:5077/products/ | adversarial | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (10/10) | deterministic reproduction |
| QS-13961eae | http_error | `/search` | HTTP 500 GET http://127.0.0.1:5077/search?q=%27+%22+%25+%26+%3Cscript%3Ealert%281%29%3C%2... | adversarial | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (10/10) | deterministic reproduction |
| QS-c339b173 | http_error | `/shipping` | HTTP 404 GET http://127.0.0.1:5077/shipping | a11y-visual, happy-path | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (20/20) | multiple agents |
| QS-51ed684f | layout_overflow | `/products` | horizontal overflow: document width 656px exceeds viewport 393px | a11y-visual, adversarial, happy-path | Pixel 7, iPhone 15 | 100% (28/28) | multiple agents |
| QS-91bca4ed | layout_overflow | `/search` | horizontal overflow: document width 980px exceeds viewport 393px | adversarial | Pixel 7, iPad Pro 11, iPhone 15 | 100% (6/6) | deterministic reproduction |
| QS-1caab1e9 | page_error | `/product/:id` | Cannot read properties of undefined (reading 'average') | a11y-visual, happy-path | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (20/20) | multiple agents |
| QS-66f5355e | step_failure | `/search` | expect_no_text failed: text 'Internal Server Error' unexpectedly present on page | adversarial | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (10/10) | deterministic reproduction |
| QS-3ca8bb5f | step_failure | `/search` | expect_text failed: text 'Ceramic Mug' not found on page | adversarial, happy-path | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (20/20) | multiple agents |

## Unconfirmed findings

Reported by a single agent and not reproduced deterministically. Treat as leads, not bugs.

| ID | Type | Page | Message | Agents | Devices | Repro rate | Confirmed by |
|---|---|---|---|---|---|---|---|
| QS-ada3852c | step_failure | `/cart` | click failed: button 'Add to cart' not clickable or not found | adversarial | Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15 | 100% (10/10) | - |

## Reproducibility by device (confirmed findings)

| ID | Desktop 1280x720 | Desktop 1440x900 | Pixel 7 | iPad Pro 11 | iPhone 15 |
|---|---|---|---|---|---|
| QS-ca658be6 | - | - | 100% | - | 100% |
| QS-7a3f7f3a | - | - | 100% | - | 100% |
| QS-c3359636 | - | - | 100% | - | 100% |
| QS-4d806547 | - | - | 100% | - | 100% |
| QS-4b7b24cb | - | - | 100% | - | 100% |
| QS-e9c044f7 | - | - | 100% | - | 100% |
| QS-c932f93a | - | - | 100% | - | 100% |
| QS-a5e1f274 | - | - | 100% | - | 100% |
| QS-26bcbc27 | - | - | 100% | - | 100% |
| QS-0b6f52f0 | - | - | 100% | - | 100% |
| QS-8f5173d4 | - | - | 100% | - | 100% |
| QS-dbb61d73 | - | - | 100% | - | 100% |
| QS-18d16cd4 | - | - | 100% | - | 100% |
| QS-05cdfe9f | - | - | 100% | - | 100% |
| QS-aa43a847 | 100% | 100% | 100% | 100% | 100% |
| QS-b05cd1bd | 100% | 100% | 100% | 100% | 100% |
| QS-113ad27c | 100% | 100% | 100% | 100% | 100% |
| QS-dfb04c39 | 100% | 100% | 100% | 100% | 100% |
| QS-5fcf1bc1 | 100% | 100% | 100% | 100% | 100% |
| QS-13961eae | 100% | 100% | 100% | 100% | 100% |
| QS-c339b173 | 100% | 100% | 100% | 100% | 100% |
| QS-51ed684f | - | - | 100% | - | 100% |
| QS-91bca4ed | - | - | 100% | 100% | 100% |
| QS-1caab1e9 | 100% | 100% | 100% | 100% | 100% |
| QS-66f5355e | 100% | 100% | 100% | 100% | 100% |
| QS-3ca8bb5f | 100% | 100% | 100% | 100% | 100% |

## Per device

| Device | Page runs | Distinct findings | Confirmed |
|---|---|---|---|
| Desktop 1280x720 | 36 | 11 | 10 |
| Desktop 1440x900 | 36 | 11 | 10 |
| Pixel 7 | 36 | 27 | 26 |
| iPad Pro 11 | 36 | 12 | 11 |
| iPhone 15 | 36 | 27 | 26 |

## Per agent

| Agent | Page runs | Raw findings | Distinct | Confirmed | Confirmed, only this agent |
|---|---|---|---|---|---|
| a11y-visual | 60 | 136 | 14 | 14 | 2 |
| adversarial | 60 | 178 | 19 | 18 | 9 |
| happy-path | 60 | 144 | 15 | 15 | 1 |

## Benchmark score

Detection rate: **8/10 (80%)**  
Confirmed groups: 26, false positives: 3, precision: 88%

| Bug | Category | Detected | Description |
|---|---|---|---|
| B01 | state | no | Cart count in the header is not decremented after removing an item (stale badge, still shows the old count after the cart is emptied). |
| B02 | functional | yes | Product search is case-sensitive: searching 'mug' finds nothing while 'Mug' finds the Ceramic Mug. |
| B03 | validation | no | Checkout accepts a malformed email address (for example 'not-an-email') and places the order. |
| B04 | console_error | yes | Opening the Wireless Mouse product page throws an uncaught TypeError from the rating script (no review data for that product). |
| B05 | broken_link | yes | The footer 'Shipping info' link points to /shipping, which returns 404. |
| B06 | server_error | yes | Searching for a term containing an apostrophe (for example O'Brien) returns HTTP 500. |
| B07 | layout_mobile | yes | The product list page overflows horizontally on phone-width viewports because of a fixed-width comparison table. |
| B08 | a11y_alt | yes | The main image on each product page has no alt attribute. |
| B09 | a11y_label | yes | The email field on the login form has only a placeholder and no accessible label. |
| B10 | a11y_button_name | yes | The icon-only navigation toggle button (visible on narrow viewports) has no accessible name. |

False positives (confirmed, matching no planted bug):

- QS-113ad27c http_error /cart: HTTP 404 GET http://127.0.0.1:5077/cart/
- QS-dfb04c39 http_error /login: HTTP 404 GET http://127.0.0.1:5077/login/
- QS-5fcf1bc1 http_error /products: HTTP 404 GET http://127.0.0.1:5077/products/
