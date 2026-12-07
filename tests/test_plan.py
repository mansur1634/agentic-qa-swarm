import json

import pytest

from qaswarm.plan import PlanError, load_plans, normalize_step, parse_text

YAML = """
agent: demo
plans:
  - name: one
    strategy: s
    repeat: 3
    steps:
      - goto: /
      - click: {text: Buy}
      - click: "#go"
      - fill: {label: Name, value: Bob}
      - press: Enter
      - select: {selector: select, value: x}
      - check: {label: Gift}
      - wait_for: {ms: 10}
      - expect_text: hello
      - expect_no_text: {text: oops}
      - expect_visible: "#a"
      - expect_url: /cart
      - screenshot: shot
"""


def test_yaml_plan_parses_all_actions():
    (p,) = parse_text(YAML)
    assert p.agent == "demo" and p.repeat == 3 and p.strategy == "s"
    assert [s["action"] for s in p.steps] == ["goto", "click", "click", "fill", "press", "select", "check",
                                              "wait_for", "expect_text", "expect_no_text", "expect_visible",
                                              "expect_url", "screenshot"]
    assert p.steps[2]["selector"] == "#go"
    assert p.steps[8]["text"] == "hello"
    assert p.steps[11]["contains"] == "/cart"


def test_json_plan_and_defaults():
    doc = {"name": "j", "agent": "x", "steps": [{"goto": "/a"}]}
    (p,) = parse_text(json.dumps(doc))
    assert p.repeat == 1 and p.steps == [{"action": "goto", "url": "/a"}]


@pytest.mark.parametrize("bad", [
    {"foo": 1},
    {"click": {}},
    {"fill": {"label": "x"}},
    {"goto": "relative"},
    {"expect_url": {}},
    {"click": {"text": "x", "bogus": 1}},
])
def test_invalid_steps_rejected(bad):
    with pytest.raises(PlanError):
        normalize_step(bad)


def test_plan_requires_name_agent_steps():
    with pytest.raises(PlanError):
        parse_text("steps: [{goto: /}]\nagent: a")
    with pytest.raises(PlanError):
        parse_text("name: n\nsteps: [{goto: /}]")
    with pytest.raises(PlanError):
        parse_text("name: n\nagent: a\nsteps: []")
    with pytest.raises(PlanError):
        parse_text("name: n\nagent: a\nrepeat: 0\nsteps: [{goto: /}]")


def test_optional_and_expect_status_modifiers():
    s = normalize_step({"click": {"selector": "#x"}, "optional": True})
    assert s["optional"] is True
    g = normalize_step({"goto": {"url": "/nope", "expect_status": 404}})
    assert g["expect_status"] == 404


def test_load_plans_from_directory(tmp_path):
    (tmp_path / "a.yaml").write_text("name: a\nagent: x\nsteps: [{goto: /}]")
    (tmp_path / "b.json").write_text(json.dumps({"name": "b", "agent": "x", "steps": [{"goto": "/"}]}))
    assert sorted(p.name for p in load_plans([tmp_path])) == ["a", "b"]


def test_baseline_plans_are_valid():
    from pathlib import Path
    plans = load_plans([Path(__file__).resolve().parent.parent / "baseline" / "plans"])
    assert {p.agent for p in plans} == {"baseline-happy-path", "baseline-adversarial", "baseline-a11y-visual"}
