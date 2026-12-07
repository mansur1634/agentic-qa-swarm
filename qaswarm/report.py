"""Markdown + JSON report from a consensus report (optionally with a score)."""
from __future__ import annotations

import json
from pathlib import Path


def _cell(s: str, n: int = 90) -> str:
    s = s.replace("|", "\\|").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "..."


def render_markdown(rep: dict, score_md: str | None = None) -> str:
    m, c = rep["meta"], rep["counts"]
    L = ["# QA swarm report", "",
         f"Target: `{m['base_url']}`  ", f"Generated: {m['created']}  ",
         f"Page runs: {m['page_runs']}  (run errors: {m['run_errors']}; deterministic re-runs per unconfirmed finding: {m['reruns']})", "",
         "## Summary", "",
         "| Distinct findings | Confirmed | Unconfirmed |", "|---|---|---|",
         f"| {c['groups']} | {c['confirmed']} | {c['unconfirmed']} |", ""]
    confirmed = [g for g in rep["groups"] if g["status"] == "CONFIRMED"]
    unconf = [g for g in rep["groups"] if g["status"] != "CONFIRMED"]

    def table(groups):
        rows = ["| ID | Type | Page | Message | Agents | Devices | Repro rate | Confirmed by |",
                "|---|---|---|---|---|---|---|---|"]
        for g in groups:
            r = g["reproducibility"]
            rows.append(f"| {g['id']} | {g['type']} | `{g['url_path']}` | {_cell((g['messages'] or [''])[0])} | "
                        f"{', '.join(g['agents'])} | {', '.join(g['devices'])} | {r['rate']:.0%} ({r['hits']}/{r['runs']}) | "
                        f"{g.get('confirmed_by') or '-'} |")
        return rows

    L += ["## Confirmed findings", ""]
    L += table(confirmed) if confirmed else ["None."]
    L += ["", "## Unconfirmed findings", "",
          "Reported by a single agent and not reproduced deterministically. Treat as leads, not bugs.", ""]
    L += table(unconf) if unconf else ["None."]
    L += ["", "## Reproducibility by device (confirmed findings)", ""]
    devs = sorted(rep["per_device"])
    L += ["| ID | " + " | ".join(devs) + " |", "|---|" + "---|" * len(devs)]
    for g in confirmed:
        bd = g["reproducibility"]["by_device"]
        L.append(f"| {g['id']} | " + " | ".join(f"{bd[d]:.0%}" if d in bd else "-" for d in devs) + " |")
    L += ["", "## Per device", "", "| Device | Page runs | Distinct findings | Confirmed |", "|---|---|---|---|"]
    for d, v in rep["per_device"].items():
        L.append(f"| {d} | {v['page_runs']} | {v['groups']} | {v['confirmed']} |")
    L += ["", "## Per agent", "", "| Agent | Page runs | Raw findings | Distinct | Confirmed | Confirmed, only this agent |", "|---|---|---|---|---|---|"]
    for a, v in rep["per_agent"].items():
        L.append(f"| {a} | {v['page_runs']} | {v['findings']} | {v['groups']} | {v['confirmed']} | {v['unique_confirmed']} |")
    if score_md:
        L += ["", "## Benchmark score", "", score_md]
    L.append("")
    return "\n".join(L)


def write_report(rep: dict, out_dir: str | Path, score: dict | None = None, score_md: str | None = None) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    md = out / "report.md"
    js = out / "report.json"
    md.write_text(render_markdown(rep, score_md), encoding="utf-8")
    payload = dict(rep)
    if score is not None:
        payload["score"] = score
    js.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return md, js
