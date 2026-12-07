"""Deduplicate findings and confirm them by agent consensus or deterministic reproduction."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from qaswarm.support import normalize_message, normalize_path, signature

CONFIRMED = "CONFIRMED"
UNCONFIRMED = "UNCONFIRMED"
LIKELY_PLAN_ERROR = "LIKELY_PLAN_ERROR"

# A step_failure on an interaction step whose target could not be found, reported by one agent only,
# is more likely a mistake in that agent's plan than an app bug. A deterministic re-run replays the
# same wrong plan and reproduces it, so reproduction cannot be trusted to confirm it.
_TARGET_NOT_FOUND = ("click failed:", "fill failed:", "select failed:", "check failed:", "wait_for failed:")


def is_plan_error_candidate(group: dict) -> bool:
    return group["type"] == "step_failure" and any(
        m.startswith(_TARGET_NOT_FOUND) and ("not found" in m or "never became visible" in m)
        for m in group["messages"])


def load_runs(paths) -> tuple[list[dict], dict]:
    runs: list[dict] = []
    base_url = ""
    for p in paths:
        data = json.loads(Path(p).read_text(encoding="utf-8"))
        runs.extend(data["runs"])
        base_url = base_url or data.get("meta", {}).get("base_url", "")
    return runs, {"base_url": base_url}


def group_id(sig: tuple) -> str:
    return "QS-" + hashlib.sha1("|".join(sig).encode()).hexdigest()[:8]


def _rel(url: str) -> str:
    u = urlsplit(url)
    return (u.path or "/") + (f"?{u.query}" if u.query else "")


def group_findings(runs: list[dict]) -> list[dict]:
    """Group findings by signature (type, normalized path, normalized message)."""
    cell_runs: dict[tuple, int] = defaultdict(int)  # (agent, plan, device) -> total runs
    for r in runs:
        cell_runs[(r["agent"], r["plan"], r["device"])] += 1

    groups: dict[tuple, dict] = {}
    cell_hits: dict[tuple, dict[tuple, int]] = defaultdict(lambda: defaultdict(int))
    for r in runs:
        for f in r.get("findings", []):
            sig = signature(f["type"], f["url"], f["message"])
            g = groups.get(sig)
            if g is None:
                g = groups[sig] = {
                    "id": group_id(sig), "type": sig[0], "url_path": sig[1], "normalized_message": sig[2],
                    "messages": [], "urls": [], "agents": set(), "devices": set(), "plans": set(),
                    "evidence": [], "occurrences": 0, "_repro": [],
                }
            g["occurrences"] += 1
            if f["message"] not in g["messages"] and len(g["messages"]) < 5:
                g["messages"].append(f["message"])
            rel = _rel(f["url"])
            if rel not in g["urls"] and len(g["urls"]) < 10:
                g["urls"].append(rel)
            g["agents"].add(f["agent"])
            g["devices"].add(f["device"])
            g["plans"].add(f"{f['agent']}/{f['plan']}")
            if f.get("evidence") and len(g["evidence"]) < 3:
                g["evidence"].append(f["evidence"])
            g["_repro"].append({"agent": f["agent"], "plan": f["plan"], "device": f["device"],
                                "steps": f.get("repro_steps", []), "step_index": f.get("step_index", 0),
                                "base_url": r.get("base_url", "")})
            cell_hits[sig][(f["agent"], f["plan"], f["device"])] += 1

    out = []
    for sig, g in groups.items():
        cells = cell_hits[sig]
        hits = sum(cells.values())
        total = sum(cell_runs[c] for c in cells)
        by_device: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for c, h in cells.items():
            by_device[c[2]][0] += h
            by_device[c[2]][1] += cell_runs[c]
        best = min(g["_repro"], key=lambda x: (len(x["steps"]), x["device"]))
        g["agents"] = sorted(g["agents"])
        g["devices"] = sorted(g["devices"])
        g["plans"] = sorted(g["plans"])
        g["reproducibility"] = {
            "hits": hits, "runs": total, "rate": round(hits / total, 3) if total else 0.0,
            "by_device": {d: round(h / t, 3) for d, (h, t) in sorted(by_device.items())},
        }
        g["repro"] = {k: best[k] for k in ("agent", "plan", "device", "steps", "step_index", "base_url")}
        del g["_repro"]
        g["status"] = UNCONFIRMED
        g["confirmed_by"] = None
        out.append(g)
    out.sort(key=lambda g: (g["type"], g["url_path"], g["normalized_message"]))
    return out


def evaluate(groups: list[dict], reproducer=None, min_agents: int = 2) -> list[dict]:
    """Set status: CONFIRMED if >= min_agents agents reported it, or reproducer(group) is True.

    Single-agent target-not-found step failures become LIKELY_PLAN_ERROR and skip reproduction."""
    for g in groups:
        if len(g["agents"]) >= min_agents:
            g["status"], g["confirmed_by"] = CONFIRMED, "multiple agents"
        elif is_plan_error_candidate(g):
            g["status"], g["confirmed_by"] = LIKELY_PLAN_ERROR, None
        elif reproducer is not None:
            ok = reproducer(g)
            g["reproduction"] = {"attempted": True, "reproduced": bool(ok)}
            if ok:
                g["status"], g["confirmed_by"] = CONFIRMED, "deterministic reproduction"
    return groups


class Reproducer:
    """Re-run a finding's repro steps N times in fresh contexts; all must reproduce the signature."""

    def __init__(self, base_url: str | None = None, reruns: int = 2, timeout_ms: int = 5000):
        self.base_url, self.reruns, self.timeout_ms = base_url, reruns, timeout_ms
        self._pw = self._browser = None

    def __enter__(self):
        from playwright.sync_api import sync_playwright
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=True)
        return self

    def __exit__(self, *exc):
        self._browser.close()
        self._pw.stop()

    def __call__(self, group: dict) -> bool:
        from qaswarm import support
        rp = group["repro"]
        bug = {"type": group["type"], "url_path": group["url_path"],
               "normalized_message": group["normalized_message"], "repro_steps": rp["steps"]}
        base = self.base_url or rp["base_url"]
        for _ in range(self.reruns):
            if not support.reproduce(self._browser, self._pw, rp["device"], bug, base, self.timeout_ms):
                return False
        return self.reruns > 0


def build_report(runs: list[dict], groups: list[dict], base_url: str, reruns: int = 0) -> dict:
    per_agent: dict[str, dict] = defaultdict(lambda: {"page_runs": 0, "findings": 0, "groups": 0, "confirmed": 0, "unique_confirmed": 0})
    per_device: dict[str, dict] = defaultdict(lambda: {"page_runs": 0, "groups": 0, "confirmed": 0})
    for r in runs:
        per_agent[r["agent"]]["page_runs"] += 1
        per_agent[r["agent"]]["findings"] += len(r.get("findings", []))
        per_device[r["device"]]["page_runs"] += 1
    for g in groups:
        for a in g["agents"]:
            per_agent[a]["groups"] += 1
            if g["status"] == CONFIRMED:
                per_agent[a]["confirmed"] += 1
                if len(g["agents"]) == 1:
                    per_agent[a]["unique_confirmed"] += 1
        for d in g["devices"]:
            per_device[d]["groups"] += 1
            if g["status"] == CONFIRMED:
                per_device[d]["confirmed"] += 1
    return {
        "meta": {"base_url": base_url, "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 "page_runs": len(runs), "reruns": reruns,
                 "run_errors": sum(1 for r in runs if r.get("error"))},
        "counts": {
            "groups": len(groups),
            "confirmed": sum(1 for g in groups if g["status"] == CONFIRMED),
            "unconfirmed": sum(1 for g in groups if g["status"] == UNCONFIRMED),
            "likely_plan_error": sum(1 for g in groups if g["status"] == LIKELY_PLAN_ERROR),
        },
        "per_agent": dict(sorted(per_agent.items())),
        "per_device": dict(sorted(per_device.items())),
        "groups": groups,
    }
