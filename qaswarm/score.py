"""Score confirmed findings against a benchmark answer key."""
from __future__ import annotations

import json
import re
from pathlib import Path


def _rule_list(bug: dict) -> list[dict]:
    m = bug["match"]
    return m if isinstance(m, list) else [m]


def group_matches(group: dict, rule: dict) -> bool:
    types = rule["type"] if isinstance(rule["type"], list) else [rule["type"]]
    if group["type"] not in types:
        return False
    url_rx = re.compile(rule.get("url", ".*"))
    msg_rx = re.compile(rule.get("message", ".*"))
    return (any(url_rx.search(u) for u in group.get("urls", [group["url_path"]]))
            and any(msg_rx.search(m) for m in group.get("messages", [])))


def matching_bugs(group: dict, key: list[dict]) -> list[str]:
    return [b["id"] for b in key if any(group_matches(group, r) for r in _rule_list(b))]


def score(consensus: dict, key: list[dict]) -> dict:
    groups = consensus["groups"]
    confirmed = [g for g in groups if g["status"] == "CONFIRMED"]
    per_bug = []
    for b in key:
        hit_c = [g["id"] for g in confirmed if b["id"] in matching_bugs(g, [b])]
        hit_u = [g["id"] for g in groups if g["status"] != "CONFIRMED" and b["id"] in matching_bugs(g, [b])]
        per_bug.append({"id": b["id"], "category": b["category"], "detected": bool(hit_c),
                        "unconfirmed_only": (not hit_c) and bool(hit_u), "groups": hit_c or hit_u})
    detected = sum(1 for p in per_bug if p["detected"])
    fps = [g for g in confirmed if not matching_bugs(g, key)]
    n = len(key)
    return {
        "bugs_total": n, "bugs_detected": detected,
        "detection_rate": round(detected / n, 3) if n else 0.0,
        "confirmed_groups": len(confirmed),
        "false_positives": len(fps),
        "precision": round((len(confirmed) - len(fps)) / len(confirmed), 3) if confirmed else 0.0,
        "false_positive_groups": [{"id": g["id"], "type": g["type"], "url_path": g["url_path"],
                                   "message": (g["messages"] or [""])[0]} for g in fps],
        "per_bug": per_bug,
    }


def load_key(path: str | Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["bugs"] if isinstance(data, dict) else data


def format_markdown(s: dict, key: list[dict]) -> str:
    desc = {b["id"]: b["description"] for b in key}
    lines = [
        f"Detection rate: **{s['bugs_detected']}/{s['bugs_total']} ({s['detection_rate']:.0%})**  ",
        f"Confirmed groups: {s['confirmed_groups']}, false positives: {s['false_positives']}, precision: {s['precision']:.0%}",
        "",
        "| Bug | Category | Detected | Description |",
        "|---|---|---|---|",
    ]
    for p in s["per_bug"]:
        mark = "yes" if p["detected"] else ("unconfirmed only" if p["unconfirmed_only"] else "no")
        lines.append(f"| {p['id']} | {p['category']} | {mark} | {desc[p['id']]} |")
    if s["false_positive_groups"]:
        lines += ["", "False positives (confirmed, matching no planted bug):", ""]
        for g in s["false_positive_groups"]:
            lines.append(f"- {g['id']} {g['type']} {g['url_path']}: {g['message']}")
    return "\n".join(lines)
