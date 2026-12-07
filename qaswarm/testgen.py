"""Generate one pytest regression test per CONFIRMED finding.

Generated tests replay the finding's repro steps with the Playwright sync API
and assert that the bug is absent. They fail today, so they are marked
``xfail(strict=True)``: CI stays green while the bug is open, and turns red
(XPASS strict) the moment the bug is fixed, telling you to delete the marker.
"""
from __future__ import annotations

import pprint
import re
from pathlib import Path

SUPPORT_SRC = Path(__file__).with_name("support.py")

TEMPLATE = '''"""Regression test for {id}: {title}

Type: {type}   Page: {url_path}   Observed on: {devices_str}
Confirmed by: {confirmed_by}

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

BASE_URL = os.environ.get("QASWARM_BASE_URL", {base_url!r})

BUG = {bug}


@pytest.fixture(scope="module")
def pw_browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        yield p, browser
        browser.close()


@pytest.mark.xfail(strict=True, reason="open bug {id}")
@pytest.mark.parametrize("device", BUG["devices"])
def test_{ident}(pw_browser, device):
    p, browser = pw_browser
    problems = qs.reproduce(browser, p, device, BUG, BASE_URL)
    assert not problems, problems
'''


def _slug(s: str, n: int = 40) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:n] or "bug"


def generate(report: dict, out_dir: str | Path, base_url: str | None = None) -> list[Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "_qaswarm_support.py").write_text(SUPPORT_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    base = base_url or report.get("meta", {}).get("base_url") or "http://127.0.0.1:5077"
    written: list[Path] = []
    for g in report["groups"]:
        if g["status"] != "CONFIRMED":
            continue
        bug = {
            "id": g["id"], "type": g["type"], "url_path": g["url_path"],
            "message": (g["messages"] or [""])[0], "normalized_message": g["normalized_message"],
            "devices": g["devices"], "repro_steps": g["repro"]["steps"],
        }
        ident = f"{g['id'].replace('-', '_').lower()}_{_slug(g['type'] + '_' + g['url_path'])}"
        title = bug["message"].replace("\n", " ")[:100].replace('"""', "'")
        src = TEMPLATE.format(
            id=g["id"], title=title, type=g["type"], url_path=g["url_path"],
            devices_str=", ".join(g["devices"]), confirmed_by=g.get("confirmed_by"),
            base_url=base, bug=pprint.pformat(bug, width=100, sort_dicts=False),
            ident=ident,
        )
        path = out / f"test_{ident}.py"
        path.write_text(src, encoding="utf-8")
        written.append(path)
    return written
