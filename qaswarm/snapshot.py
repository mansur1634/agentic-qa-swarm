"""Black-box page outline for agents: headings, links, buttons, form fields, visible text."""
from __future__ import annotations

from qaswarm import support

OUTLINE_JS = r"""
() => {
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const t = (el) => (el.innerText || el.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 80);
  const pick = (sel, f) => Array.from(document.querySelectorAll(sel)).map((el) => ({v: vis(el), d: f(el)}));
  return {
    title: document.title,
    headings: pick('h1,h2,h3', (e) => e.tagName.toLowerCase() + ': ' + t(e)),
    links: pick('a[href]', (e) => t(e) + ' -> ' + e.getAttribute('href')),
    buttons: pick('button, [role=button], input[type=submit]', (e) => (t(e) || e.value || e.getAttribute('aria-label') || '(no visible text)') + (e.id ? ' #' + e.id : '') + (e.className ? ' .' + String(e.className).split(' ')[0] : '')),
    fields: pick('input:not([type=hidden]):not([type=submit]), select, textarea', (e) => e.tagName.toLowerCase() + ' type=' + (e.type || '') + ' name=' + (e.name || '') + ' id=' + (e.id || '') + ' placeholder=' + (e.placeholder || '') + ' aria-label=' + (e.getAttribute('aria-label') || '')),
    text: document.body.innerText.trim().replace(/\n{2,}/g, '\n').slice(0, 1500),
  };
}
"""


def snapshot(url: str, device: str = "Desktop 1440x900", screenshot: str | None = None) -> str:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(**support.context_kwargs(p, device))
        page = ctx.new_page()
        resp = page.goto(url, wait_until="load")
        data = page.evaluate(OUTLINE_JS)
        if screenshot:
            page.screenshot(path=screenshot, full_page=True)
        browser.close()
    out = [f"URL: {url}  device: {device}  status: {resp.status if resp else '?'}", f"title: {data['title']}"]
    for key in ("headings", "links", "buttons", "fields"):
        out.append(f"{key}:")
        out += [f"  {'' if i['v'] else '[hidden] '}{i['d']}" for i in data[key]] or ["  (none)"]
    out += ["visible text:", data["text"]]
    return "\n".join(out)
