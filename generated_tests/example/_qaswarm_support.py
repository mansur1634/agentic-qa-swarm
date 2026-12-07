"""Self-contained helpers shared by the runner and by generated regression tests.

This module only depends on the standard library and Playwright. It is copied
verbatim next to generated tests (as ``_qaswarm_support.py``) so that those
tests run without the qaswarm package installed.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from playwright.sync_api import Error as PWError
from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import expect

# --------------------------------------------------------------------------
# Signatures
# --------------------------------------------------------------------------
_ID_SEG = re.compile(r"^(\d+|[0-9a-f]{8,}|[0-9a-f]{8}-[0-9a-f-]{27})$", re.I)


def normalize_path(url: str) -> str:
    """Path of a URL with numeric / hex / uuid segments replaced by ':id'."""
    path = urlsplit(url or "").path or "/"
    segs = [":id" if _ID_SEG.match(s) else s for s in path.split("/")]
    out = "/".join(segs)
    if len(out) > 1:
        out = out.rstrip("/")
    return out or "/"


def normalize_message(msg: str) -> str:
    """Lowercase message without origins, quotes, numbers and ids."""
    m = re.sub(r"https?://[^/\s'\"]+", "", msg or "")
    m = re.sub(r"[\"'`]", "", m)
    m = re.sub(r"\b[0-9a-f]{8}-[0-9a-f-]{27}\b", "", m, flags=re.I)
    m = re.sub(r"\b[0-9a-f]{12,}\b", "", m, flags=re.I)
    m = re.sub(r"\d+", "", m)
    return re.sub(r"\s+", " ", m).strip().lower()


def signature(type_: str, url: str, message: str) -> tuple[str, str, str]:
    return (type_, normalize_path(url), normalize_message(message))


# --------------------------------------------------------------------------
# Device context
# --------------------------------------------------------------------------
def context_kwargs(playwright, device: str) -> dict:
    """Browser-context arguments for a Playwright descriptor or 'Desktop WxH'."""
    if device in playwright.devices:
        kw = dict(playwright.devices[device])
        kw.pop("default_browser_type", None)
        return kw
    m = re.search(r"(\d{3,4})\s*x\s*(\d{3,4})", device)
    if m:
        return {
            "viewport": {"width": int(m.group(1)), "height": int(m.group(2))},
            "device_scale_factor": 1,
            "is_mobile": False,
            "has_touch": False,
        }
    raise ValueError(f"unknown device: {device!r}")


# --------------------------------------------------------------------------
# Heuristic audit (runs inside the page)
# --------------------------------------------------------------------------
AUDIT_JS = r"""
(opts) => {
  const out = [];
  const vis = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  };
  const desc = (el) => {
    let d = el.tagName.toLowerCase();
    if (el.id) d += '#' + el.id;
    else if (el.classList.length) d += '.' + Array.from(el.classList).slice(0, 2).join('.');
    const n = el.getAttribute('name');
    if (n) d += '[name=' + n + ']';
    return d;
  };
  const txt = (s) => (s || '').trim();
  const labelled = (el) => {
    if (txt(el.getAttribute('aria-label'))) return true;
    const lb = el.getAttribute('aria-labelledby');
    if (lb && lb.split(/\s+/).some((id) => { const t = document.getElementById(id); return t && txt(t.textContent); })) return true;
    if (el.labels && Array.from(el.labels).some((l) => txt(l.textContent))) return true;
    return !!txt(el.getAttribute('title'));
  };
  const named = (el) => {
    if (labelled(el)) return true;
    if (txt(el.innerText || el.textContent)) return true;
    if (el.tagName === 'INPUT' && txt(el.value)) return true;
    const img = el.querySelector('img[alt]');
    return !!(img && txt(img.getAttribute('alt')));
  };

  document.querySelectorAll('img').forEach((img) => {
    if (!vis(img) || img.hasAttribute('alt') || img.getAttribute('role') === 'presentation') return;
    out.push({type: 'a11y_img_alt', message: 'image without alt attribute: img[src=' + (img.getAttribute('src') || '') + ']'});
  });

  const fields = 'input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=reset]):not([type=image]), select, textarea';
  document.querySelectorAll(fields).forEach((el) => {
    if (!vis(el) || labelled(el)) return;
    out.push({type: 'a11y_input_label', message: 'form field without accessible label: ' + desc(el) + ' type=' + (el.getAttribute('type') || el.tagName.toLowerCase())});
  });

  document.querySelectorAll('button, [role=button], input[type=submit], input[type=button], input[type=reset]').forEach((el) => {
    if (!vis(el) || named(el)) return;
    out.push({type: 'a11y_button_name', message: 'button without accessible name: ' + desc(el)});
  });

  const de = document.documentElement;
  const vw = opts.vw || window.innerWidth;
  if (de.scrollWidth > vw + 1) {
    out.push({type: 'layout_overflow', message: 'horizontal overflow: document width ' + de.scrollWidth + 'px exceeds viewport ' + vw + 'px'});
  }

  if (opts.mobile) {
    document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, [role=button]').forEach((el) => {
      if (!vis(el)) return;
      const r = el.getBoundingClientRect();
      if (r.width < 24 || r.height < 24) {
        out.push({type: 'tap_target', message: 'tap target smaller than 24px: ' + desc(el) + ' (' + Math.round(r.width) + 'x' + Math.round(r.height) + 'px)'});
      }
    });
  }
  return out;
}
"""


def audit(page, mobile: bool) -> list[dict]:
    try:
        vs = page.viewport_size
        return page.evaluate(AUDIT_JS, {"mobile": bool(mobile), "vw": vs["width"] if vs else 0})
    except PWError:
        return []


# --------------------------------------------------------------------------
# Browser event observer
# --------------------------------------------------------------------------
class Observer:
    """Collects console errors, page errors, failed requests and HTTP >= 400."""

    def __init__(self) -> None:
        self.events: list[dict] = []

    def attach(self, page) -> None:
        def where(request) -> str:
            try:
                if request.is_navigation_request():
                    return request.url
            except PWError:
                pass
            return page.url

        def on_console(msg):
            text = msg.text
            if msg.type == "error" and not text.startswith("Failed to load resource"):
                self.events.append({"type": "console_error", "url": page.url, "message": text})

        def on_pageerror(exc):
            self.events.append({"type": "page_error", "url": page.url, "message": str(exc)})

        def on_response(resp):
            if resp.status >= 400 and not resp.url.endswith("/favicon.ico"):
                req = resp.request
                self.events.append({
                    "type": "http_error", "url": where(req), "status": resp.status,
                    "message": f"HTTP {resp.status} {req.method} {resp.url}",
                })

        def on_failed(req):
            err = req.failure or "failed"
            if "ERR_ABORTED" in err or req.url.endswith("/favicon.ico"):
                return
            self.events.append({"type": "request_failed", "url": where(req), "message": f"{req.method} {req.url} failed: {err}"})

        page.on("console", on_console)
        page.on("pageerror", on_pageerror)
        page.on("response", on_response)
        page.on("requestfailed", on_failed)

    def drain(self) -> list[dict]:
        ev, self.events = self.events, []
        return ev


# --------------------------------------------------------------------------
# Steps
# --------------------------------------------------------------------------
class StepFailure(Exception):
    def __init__(self, message: str, fatal: bool = True):
        super().__init__(message)
        self.fatal = fatal


TARGET_KEYS = ("selector", "role", "text", "label", "placeholder")


def has_target(a: dict) -> bool:
    return any(a.get(k) for k in TARGET_KEYS)


def locate(page, a: dict):
    if a.get("selector"):
        return page.locator(a["selector"]).first, f"selector '{a['selector']}'"
    if a.get("role"):
        loc = page.get_by_role(a["role"], name=a.get("name")) if a.get("name") else page.get_by_role(a["role"])
        return loc.first, f"{a['role']} '{a.get('name', '')}'"
    if a.get("text"):
        return page.get_by_text(a["text"]).filter(visible=True).first, f"text '{a['text']}'"
    if a.get("label"):
        return page.get_by_label(a["label"]).first, f"label '{a['label']}'"
    if a.get("placeholder"):
        return page.get_by_placeholder(a["placeholder"]).first, f"placeholder '{a['placeholder']}'"
    raise StepFailure("step has no target (selector, role, text, label or placeholder)")


def _settle(page, timeout_ms: int) -> None:
    try:
        page.wait_for_load_state("load", timeout=min(timeout_ms, 3000))
    except PWError:
        pass
    page.wait_for_timeout(120)


def execute_step(page, step: dict, base_url: str, timeout_ms: int = 5000, shots_dir=None, tag: str = "run"):
    """Execute one normalized step dict. Raises StepFailure. Returns screenshot path or None."""
    act = step["action"]
    optional = bool(step.get("optional"))
    shot = None
    try:
        if act == "goto":
            url = step["url"]
            if url.startswith("/"):
                url = base_url.rstrip("/") + url
            try:
                resp = page.goto(url, wait_until="load", timeout=timeout_ms)
            except (PWTimeout, PWError) as exc:
                raise StepFailure(f"goto {step['url']} failed: {str(exc).splitlines()[0][:120]}") from exc
            want = step.get("expect_status")
            if want is not None and resp is not None and resp.status != int(want):
                raise StepFailure(f"goto {step['url']} expected status {want} but got {resp.status}", fatal=False)
        elif act == "click":
            loc, d = locate(page, step)
            try:
                loc.click(timeout=timeout_ms)
            except (PWTimeout, PWError) as exc:
                raise StepFailure(f"click failed: {d} not clickable or not found") from exc
            _settle(page, timeout_ms)
        elif act == "fill":
            loc, d = locate(page, step)
            try:
                loc.fill(str(step.get("value", "")), timeout=timeout_ms)
            except (PWTimeout, PWError) as exc:
                raise StepFailure(f"fill failed: {d} not fillable or not found") from exc
        elif act == "press":
            try:
                if has_target(step):
                    loc, _ = locate(page, step)
                    loc.press(step["key"], timeout=timeout_ms)
                else:
                    page.keyboard.press(step["key"])
            except (PWTimeout, PWError) as exc:
                raise StepFailure(f"press {step['key']} failed") from exc
            _settle(page, timeout_ms)
        elif act == "select":
            loc, d = locate(page, step)
            try:
                loc.select_option(str(step["value"]), timeout=timeout_ms)
            except (PWTimeout, PWError) as exc:
                raise StepFailure(f"select failed: {d} or option '{step['value']}' not found") from exc
        elif act == "check":
            loc, d = locate(page, step)
            try:
                loc.check(timeout=timeout_ms)
            except (PWTimeout, PWError) as exc:
                raise StepFailure(f"check failed: {d} not checkable or not found") from exc
        elif act == "wait_for":
            if step.get("ms") is not None and not has_target(step):
                page.wait_for_timeout(int(step["ms"]))
            else:
                loc, d = locate(page, step)
                try:
                    loc.wait_for(state="visible", timeout=timeout_ms)
                except (PWTimeout, PWError) as exc:
                    raise StepFailure(f"wait_for failed: {d} never became visible") from exc
        elif act in ("expect_text", "expect_no_text"):
            scope = page.locator(step["selector"]).first if step.get("selector") else page.locator("body")
            where = f"in '{step['selector']}'" if step.get("selector") else "on page"
            try:
                if act == "expect_text":
                    expect(scope).to_contain_text(step["text"], timeout=timeout_ms)
                else:
                    expect(scope).not_to_contain_text(step["text"], timeout=timeout_ms)
            except AssertionError as exc:
                verb = "not found" if act == "expect_text" else "unexpectedly present"
                raise StepFailure(f"{act} failed: text '{step['text']}' {verb} {where}", fatal=False) from exc
        elif act == "expect_visible":
            loc, d = locate(page, step)
            try:
                expect(loc).to_be_visible(timeout=timeout_ms)
            except AssertionError as exc:
                raise StepFailure(f"expect_visible failed: {d} is not visible", fatal=False) from exc
        elif act == "expect_url":
            if step.get("regex"):
                rx = re.compile(step["regex"])
                ok = lambda u: bool(rx.search(u))  # noqa: E731
                want = f"matching /{step['regex']}/"
            else:
                ok = lambda u: step["contains"] in u  # noqa: E731
                want = f"containing '{step['contains']}'"
            try:
                page.wait_for_url(ok, timeout=min(timeout_ms, 3000))
            except (PWTimeout, PWError) as exc:
                raise StepFailure(f"expect_url failed: expected URL {want} but was '{urlsplit(page.url).path}'", fatal=False) from exc
        elif act == "screenshot":
            if shots_dir is not None:
                from pathlib import Path
                Path(shots_dir).mkdir(parents=True, exist_ok=True)
                shot = str(Path(shots_dir) / f"{tag}-{step.get('name', 'shot')}.png")
                page.screenshot(path=shot, full_page=True)
        else:
            raise StepFailure(f"unknown action {act!r}")
    except StepFailure as exc:
        if optional:
            return None
        if act.startswith("expect") or act == "screenshot":
            exc.fatal = False
        raise
    return shot


def run_steps(page, steps: list[dict], base_url: str, observer: Observer, *, mobile: bool = False,
              timeout_ms: int = 5000, shots_dir=None, tag: str = "run") -> tuple[list[dict], int]:
    """Run steps; return (issues, completed_step_count). Issues carry step_index."""
    issues: list[dict] = []
    audited: set[str] = set()
    completed = 0
    for i, step in enumerate(steps):
        fatal = False
        try:
            execute_step(page, step, base_url, timeout_ms, shots_dir, tag)
            completed = i + 1
        except StepFailure as exc:
            fatal = exc.fatal
            issue = {"type": "step_failure", "url": page.url, "step_index": i, "message": str(exc)}
            if shots_dir is not None:
                try:
                    from pathlib import Path
                    Path(shots_dir).mkdir(parents=True, exist_ok=True)
                    p = str(Path(shots_dir) / f"{tag}-step{i}-fail.png")
                    page.screenshot(path=p, full_page=True)
                    issue["evidence"] = p
                except PWError:
                    pass
            issues.append(issue)
            if not fatal:
                completed = i + 1
        expected = step.get("expect_status") if step["action"] == "goto" else None
        for ev in observer.drain():
            if expected is not None and ev["type"] == "http_error" and ev.get("status") == int(expected):
                continue
            ev = {k: v for k, v in ev.items() if k != "status"}
            ev["step_index"] = i
            issues.append(ev)
        if fatal:
            break
        url = page.url
        if url and not url.startswith("about:") and url not in audited:
            audited.add(url)
            for a in audit(page, mobile):
                issues.append({"type": a["type"], "url": url, "step_index": i, "message": a["message"]})
    return issues, completed


# --------------------------------------------------------------------------
# Replay for generated regression tests
# --------------------------------------------------------------------------
def reproduce(browser, playwright, device: str, bug: dict, base_url: str, timeout_ms: int = 5000) -> list[str]:
    """Replay bug['repro_steps'] and return messages of problems matching the bug signature."""
    kw = context_kwargs(playwright, device)
    ctx = browser.new_context(**kw)
    try:
        page = ctx.new_page()
        obs = Observer()
        obs.attach(page)
        issues, _ = run_steps(page, bug["repro_steps"], base_url, obs, mobile=bool(kw.get("is_mobile")), timeout_ms=timeout_ms)
    finally:
        ctx.close()
    return [
        i["message"] for i in issues
        if i["type"] == bug["type"]
        and normalize_message(i["message"]) == bug["normalized_message"]
        and normalize_path(i["url"]) == bug["url_path"]
    ]
