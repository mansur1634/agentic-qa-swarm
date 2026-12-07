"""Run plans x devices x repeats in parallel (one Playwright instance per worker thread)."""
from __future__ import annotations

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from qaswarm.plan import Plan
from qaswarm.runner import run_plan


def build_tasks(plans: list[Plan], devices: list[str], repeat: int | None = None) -> list[tuple[Plan, str, int]]:
    tasks = []
    for plan in plans:
        n = repeat if repeat is not None else plan.repeat
        for device in devices:
            for r in range(n):
                tasks.append((plan, device, r))
    return tasks


def _worker(tasks, base_url, headless, shots_dir, timeout_ms, results, lock, progress):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        try:
            for idx, (plan, device, rep) in tasks:
                rec = run_plan(p, browser, plan, device, base_url, repeat_index=rep,
                               shots_dir=shots_dir, timeout_ms=timeout_ms)
                with lock:
                    results[idx] = rec
                    if progress:
                        progress(rec, len(results))
        finally:
            browser.close()


def run_swarm(plans: list[Plan], devices: list[str], base_url: str, *, workers: int = 3,
              repeat: int | None = None, headless: bool = True, shots_dir: str | Path | None = None,
              timeout_ms: int = 5000, progress=None) -> dict:
    tasks = list(enumerate(build_tasks(plans, devices, repeat)))
    workers = max(1, min(workers, len(tasks) or 1))
    chunks = [tasks[i::workers] for i in range(workers)]
    results: dict[int, dict] = {}
    lock = threading.Lock()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_worker, c, base_url, headless, shots_dir, timeout_ms, results, lock, progress)
                for c in chunks if c]
        for f in futs:
            f.result()
    runs = [results[i] for i in sorted(results)]
    return {
        "meta": {
            "tool": "qaswarm", "base_url": base_url, "devices": devices,
            "agents": sorted({p.agent for p in plans}), "plans": len(plans),
            "page_runs": len(runs), "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        },
        "runs": runs,
    }


def save_runs(data: dict, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return path
