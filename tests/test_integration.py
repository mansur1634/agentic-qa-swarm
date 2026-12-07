"""Starts the demo app on a free port and runs the baseline plans on two devices."""
import json
from pathlib import Path

from qaswarm import consensus as C
from qaswarm import score as S
from qaswarm import testgen
from qaswarm.plan import load_plans
from qaswarm.swarm import run_swarm

ROOT = Path(__file__).resolve().parent.parent


def test_baseline_on_two_devices_finds_bugs_and_generates_tests(demo_url, tmp_path):
    plans = load_plans([ROOT / "baseline" / "plans"])
    data = run_swarm(plans, ["iPhone 15", "Desktop 1280x720"], demo_url, workers=2, repeat=1)
    assert len(data["runs"]) == len(plans) * 2
    assert not [r["error"] for r in data["runs"] if r["error"]]
    runs = data["runs"]
    groups = C.evaluate(C.group_findings(runs))
    rep = C.build_report(runs, groups, demo_url)
    assert rep["counts"]["confirmed"] >= 5
    s = S.score(rep, S.load_key(ROOT / "benchmark" / "answer_key.json"))
    assert s["bugs_detected"] >= 5
    files = testgen.generate(rep, tmp_path)
    assert len(files) == rep["counts"]["confirmed"]
