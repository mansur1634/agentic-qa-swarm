"""Regression test for QS-b05cd1bd: form field without accessible label: input[name=email] type=email

Type: a11y_input_label   Page: /login   Observed on: Desktop 1280x720, Desktop 1440x900, Pixel 7, iPad Pro 11, iPhone 15
Confirmed by: multiple agents

The test replays the recorded repro steps and asserts that the problem is gone.
It is marked xfail(strict=True) while the bug is open: it is expected to fail now,
and once the bug is fixed it XPASSes, which strict mode reports as a failure --
remove the marker then and keep the test as a permanent regression guard.
Set QASWARM_BASE_URL to point at another environment.
"""
import os

import pytest
from playwright.sync_api import sync_playwright

import _qaswarm_support as qs

BASE_URL = os.environ.get("QASWARM_BASE_URL", 'http://127.0.0.1:5077')

BUG = {'id': 'QS-b05cd1bd',
 'type': 'a11y_input_label',
 'url_path': '/login',
 'message': 'form field without accessible label: input[name=email] type=email',
 'normalized_message': 'form field without accessible label: input[name=email] type=email',
 'devices': ['Desktop 1280x720', 'Desktop 1440x900', 'Pixel 7', 'iPad Pro 11', 'iPhone 15'],
 'repro_steps': [{'action': 'goto', 'url': '/login'}]}


@pytest.fixture(scope="module")
def pw_browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        yield p, browser
        browser.close()


@pytest.mark.xfail(strict=True, reason="open bug QS-b05cd1bd")
@pytest.mark.parametrize("device", BUG["devices"])
def test_qs_b05cd1bd_a11y_input_label_login(pw_browser, device):
    p, browser = pw_browser
    problems = qs.reproduce(browser, p, device, BUG, BASE_URL)
    assert not problems, problems
