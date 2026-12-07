"""Command line: python -m qaswarm estimate|run|consensus|testgen|report|score"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from qaswarm import cost, devices, plan as planmod


def _cmd_estimate(a) -> int:
    n_dev = int(a.devices) if a.devices.isdigit() else len(devices.resolve_devices(a.devices))
    n_plans = a.plans
    if a.plans_dir:
        n_plans = len(planmod.load_plans([a.plans_dir]))
    e = cost.estimate(a.agents, n_plans, n_dev, a.repeat, a.tokens_per_plan, a.agent_overhead_tokens,
                      a.secs_per_run, a.workers, a.usd_per_mtok)
    print(cost.format_table(e))
    return 0


def _cmd_run(a) -> int:
    from qaswarm.swarm import run_swarm, save_runs

    plans = planmod.load_plans(a.plans)
    if a.agent:
        for p in plans:
            p.agent = a.agent
    devs = devices.resolve_devices(a.devices)
    out = Path(a.out)
    tasks = sum((a.repeat if a.repeat else p.repeat) for p in plans) * len(devs)
    print(f"{len(plans)} plans x {len(devs)} devices -> {tasks} page runs against {a.url}", file=sys.stderr)

    def progress(rec, done):
        n = len(rec["findings"])
        print(f"[{done}/{tasks}] {rec['run_id']} findings={n}" + (f" ERROR {rec['error']}" if rec["error"] else ""), file=sys.stderr)

    data = run_swarm(plans, devs, a.url, workers=a.workers, repeat=a.repeat, headless=not a.headed,
                     shots_dir=out.parent / "evidence", timeout_ms=a.timeout_ms, progress=progress)
    save_runs(data, out)
    total = sum(len(r["findings"]) for r in data["runs"])
    print(f"wrote {out} ({len(data['runs'])} runs, {total} raw findings)")
    return 1 if any(r["error"] for r in data["runs"]) else 0


def _cmd_consensus(a) -> int:
    from qaswarm import consensus as C

    runs, meta = C.load_runs(a.runs)
    groups = C.group_findings(runs)
    base = a.url or meta["base_url"]
    if a.rerun > 0 and any(len(g["agents"]) < a.min_agents for g in groups):
        with C.Reproducer(base_url=base, reruns=a.rerun) as rep:
            C.evaluate(groups, rep, a.min_agents)
    else:
        C.evaluate(groups, None, a.min_agents)
    report = C.build_report(runs, groups, base, a.rerun)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    c = report["counts"]
    print(f"wrote {out}: {c['groups']} distinct findings, {c['confirmed']} confirmed, {c['unconfirmed']} unconfirmed, {c.get('likely_plan_error', 0)} likely plan errors")
    return 0


def _cmd_testgen(a) -> int:
    from qaswarm import testgen

    rep = json.loads(Path(a.consensus).read_text(encoding="utf-8"))
    files = testgen.generate(rep, a.out, a.base_url)
    print(f"wrote {len(files)} regression tests to {a.out}")
    return 0


def _cmd_score(a) -> int:
    from qaswarm import score as S

    rep = json.loads(Path(a.consensus).read_text(encoding="utf-8"))
    key = S.load_key(a.key)
    s = S.score(rep, key)
    print(S.format_markdown(s, key))
    if a.json_out:
        Path(a.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json_out).write_text(json.dumps(s, indent=2), encoding="utf-8")
    return 0


def _cmd_report(a) -> int:
    from qaswarm import report as R, score as S

    rep = json.loads(Path(a.consensus).read_text(encoding="utf-8"))
    s = md = None
    if a.key:
        key = S.load_key(a.key)
        s = S.score(rep, key)
        md = S.format_markdown(s, key)
    mdp, jsp = R.write_report(rep, a.out_dir, s, md)
    print(f"wrote {mdp} and {jsp}")
    return 0


def _cmd_snapshot(a) -> int:
    from qaswarm.snapshot import snapshot

    print(snapshot(a.url, a.device, a.screenshot))
    return 0


def _cmd_summary(a) -> int:
    """Distinct findings of one runs.json (what a single agent saw)."""
    from qaswarm import consensus as C

    runs, _ = C.load_runs(a.runs)
    groups = C.group_findings(runs)
    for g in groups:
        r = g["reproducibility"]
        print(f"{g['type']:<18} {g['url_path']:<22} {r['hits']}/{r['runs']} runs  devices={len(g['devices'])}  {g['messages'][0][:110]}")
        print(f"    repro: plan '{g['repro']['plan']}' step {g['repro']['step_index']} on {g['repro']['device']}")
    print(f"{len(groups)} distinct findings from {len(runs)} page runs; errors: {sum(1 for r in runs if r.get('error'))}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="qaswarm", description="Independent QA agents, consensus, regression tests.")
    sub = p.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("estimate", help="print the cost estimate for a live run")
    e.add_argument("--agents", type=int, default=3)
    e.add_argument("--plans", type=int, default=6, help="plans per agent")
    e.add_argument("--plans-dir", help="count plans from this directory instead of --plans")
    e.add_argument("--devices", default="all", help="'all', a number, or comma-separated names")
    e.add_argument("--repeat", type=int, default=2)
    e.add_argument("--tokens-per-plan", type=int, default=3500)
    e.add_argument("--agent-overhead-tokens", type=int, default=15000)
    e.add_argument("--secs-per-run", type=float, default=6.0)
    e.add_argument("--workers", type=int, default=3)
    e.add_argument("--usd-per-mtok", type=float, help="blended USD per million tokens, if you want a price")
    e.set_defaults(fn=_cmd_estimate)

    r = sub.add_parser("run", help="run plans across the device matrix")
    r.add_argument("--plans", nargs="+", required=True, help="plan files or directories")
    r.add_argument("--url", required=True, help="base URL of the app under test")
    r.add_argument("--devices", default="all")
    r.add_argument("--repeat", type=int, help="override each plan's repeat")
    r.add_argument("--workers", type=int, default=3)
    r.add_argument("--agent", help="override the agent name on every plan")
    r.add_argument("--out", default="runs/runs.json")
    r.add_argument("--timeout-ms", type=int, default=5000)
    r.add_argument("--headed", action="store_true")
    r.set_defaults(fn=_cmd_run)

    c = sub.add_parser("consensus", help="deduplicate and confirm findings")
    c.add_argument("runs", nargs="+", help="runs.json files, one or more per agent")
    c.add_argument("--out", default="reports/consensus.json")
    c.add_argument("--rerun", type=int, default=2, help="deterministic re-runs for single-agent findings (0 disables)")
    c.add_argument("--min-agents", type=int, default=2)
    c.add_argument("--url", help="override the base URL used for re-runs")
    c.set_defaults(fn=_cmd_consensus)

    t = sub.add_parser("testgen", help="generate pytest regression tests for confirmed findings")
    t.add_argument("--consensus", default="reports/consensus.json")
    t.add_argument("--out", default="generated_tests")
    t.add_argument("--base-url")
    t.set_defaults(fn=_cmd_testgen)

    rp = sub.add_parser("report", help="write report.md and report.json")
    rp.add_argument("--consensus", default="reports/consensus.json")
    rp.add_argument("--out-dir", default="reports")
    rp.add_argument("--key", help="answer key; adds a benchmark score section")
    rp.set_defaults(fn=_cmd_report)

    s = sub.add_parser("score", help="score confirmed findings against a benchmark answer key")
    s.add_argument("--consensus", default="reports/consensus.json")
    s.add_argument("--key", default="benchmark/answer_key.json")
    s.add_argument("--json-out")
    s.set_defaults(fn=_cmd_score)

    sn = sub.add_parser("snapshot", help="print a text outline of one page (for black-box exploration)")
    sn.add_argument("--url", required=True)
    sn.add_argument("--device", default="Desktop 1440x900")
    sn.add_argument("--screenshot", help="also save a full-page PNG here")
    sn.set_defaults(fn=_cmd_snapshot)

    sm = sub.add_parser("summary", help="list the distinct findings in runs.json files")
    sm.add_argument("runs", nargs="+")
    sm.set_defaults(fn=_cmd_summary)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (planmod.PlanError, ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
