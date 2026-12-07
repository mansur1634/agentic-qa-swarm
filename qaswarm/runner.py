"""Execute one plan on one emulated device and collect findings."""
from __future__ import annotations

import time
from pathlib import Path

from qaswarm import support
from qaswarm.models import Finding
from qaswarm.plan import Plan


def run_plan(playwright, browser, plan: Plan, device: str, base_url: str, *, repeat_index: int = 0,
             shots_dir: str | Path | None = None, timeout_ms: int = 5000) -> dict:
    """Run ``plan`` on ``device``; return a run record (JSON-serialisable)."""
    run_id = f"{plan.agent}:{plan.name}:{device}:{repeat_index}"
    tag = "".join(c if c.isalnum() else "_" for c in run_id)
    record = {
        "run_id": run_id, "agent": plan.agent, "plan": plan.name, "strategy": plan.strategy,
        "device": device, "repeat": repeat_index, "base_url": base_url,
        "steps_total": len(plan.steps), "steps_completed": 0, "duration_s": 0.0,
        "error": None, "findings": [],
    }
    t0 = time.time()
    ctx = None
    try:
        kw = support.context_kwargs(playwright, device)
        ctx = browser.new_context(**kw)
        page = ctx.new_page()
        obs = support.Observer()
        obs.attach(page)
        issues, done = support.run_steps(
            page, plan.steps, base_url, obs, mobile=bool(kw.get("is_mobile")),
            timeout_ms=timeout_ms, shots_dir=shots_dir, tag=tag,
        )
        record["steps_completed"] = done
        seen: set[tuple] = set()
        for it in issues:
            sig = support.signature(it["type"], it["url"], it["message"])
            if sig in seen:
                continue
            seen.add(sig)
            idx = int(it.get("step_index", 0))
            record["findings"].append(Finding(
                type=it["type"], url=it["url"], device=device, agent=plan.agent, plan=plan.name,
                step_index=idx, message=it["message"], evidence=it.get("evidence"),
                repro_steps=plan.steps[: idx + 1],
            ).to_dict())
    except Exception as exc:  # browser crash, bad device name, etc.
        record["error"] = f"{type(exc).__name__}: {str(exc).splitlines()[0][:200]}"
    finally:
        if ctx is not None:
            try:
                ctx.close()
            except Exception:
                pass
        record["duration_s"] = round(time.time() - t0, 2)
    return record
