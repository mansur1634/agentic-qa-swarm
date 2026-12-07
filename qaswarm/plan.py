"""Scenario plan schema (YAML or JSON).

A plan file is either one plan or a document with a ``plans:`` list::

    agent: happy-path          # default for every plan in the file
    plans:
      - name: buy-a-mug
        strategy: standard purchase flow
        repeat: 1
        steps:
          - goto: /
          - click: {text: "Products"}
          - fill: {label: "Search", value: "mug"}
          - expect_text: "Ceramic Mug"

Actions: goto, click, fill, press, select, check, wait_for, expect_text,
expect_no_text, expect_visible, expect_url, screenshot.

Targets (click/fill/press/select/check/wait_for/expect_visible) use one of
``selector``, ``role`` (+ ``name``), ``text``, ``label``, ``placeholder``.
Any step may set ``optional: true`` (skip silently when it fails), and ``goto``
may set ``expect_status`` (e.g. 404 for a deliberate not-found probe).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

TARGETS = ("selector", "role", "text", "label", "placeholder")

# action -> (scalar shorthand key, required keys, allowed extra keys)
ACTIONS: dict[str, tuple[str | None, tuple[str, ...], tuple[str, ...]]] = {
    "goto": ("url", ("url",), ("expect_status",)),
    "click": ("selector", (), TARGETS + ("name",)),
    "fill": (None, ("value",), TARGETS + ("name",)),
    "press": ("key", ("key",), TARGETS + ("name",)),
    "select": (None, ("value",), TARGETS + ("name",)),
    "check": ("selector", (), TARGETS + ("name",)),
    "wait_for": ("selector", (), TARGETS + ("name", "ms")),
    "expect_text": ("text", ("text",), ("selector",)),
    "expect_no_text": ("text", ("text",), ("selector",)),
    "expect_visible": ("selector", (), TARGETS + ("name",)),
    "expect_url": ("contains", (), ("contains", "regex")),
    "screenshot": ("name", (), ("name",)),
}
NEEDS_TARGET = {"click", "fill", "select", "check", "expect_visible"}


class PlanError(ValueError):
    pass


@dataclass
class Plan:
    name: str
    agent: str
    steps: list[dict]
    strategy: str = ""
    repeat: int = 1
    source: str = ""
    meta: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"name": self.name, "agent": self.agent, "strategy": self.strategy,
                "repeat": self.repeat, "steps": self.steps}


def normalize_step(raw, where: str = "step") -> dict:
    if not isinstance(raw, dict) or len(raw) < 1:
        raise PlanError(f"{where}: must be a mapping like '- click: {{text: Buy}}'")
    action = next((k for k in raw if k in ACTIONS), None)
    if action is None:
        raise PlanError(f"{where}: unknown action in {list(raw)}; valid: {sorted(ACTIONS)}")
    shorthand, required, extra = ACTIONS[action]
    val = raw[action]
    step: dict = {"action": action}
    if isinstance(val, dict):
        step.update(val)
    elif val is None:
        pass
    elif shorthand is None:
        raise PlanError(f"{where}: '{action}' needs a mapping")
    else:
        step[shorthand] = val
    for k, v in raw.items():  # sibling modifiers, e.g. optional: true
        if k != action:
            step[k] = v
    allowed = set(required) | set(extra) | {"optional", "action"}
    if shorthand:
        allowed.add(shorthand)
    unknown = set(step) - allowed
    if unknown:
        raise PlanError(f"{where}: unexpected keys {sorted(unknown)} for '{action}'")
    for k in required:
        if k not in step:
            raise PlanError(f"{where}: '{action}' requires '{k}'")
    if action in NEEDS_TARGET and not any(step.get(t) for t in TARGETS):
        raise PlanError(f"{where}: '{action}' needs one of {TARGETS}")
    if action == "expect_url" and not (step.get("contains") or step.get("regex")):
        raise PlanError(f"{where}: 'expect_url' needs 'contains' or 'regex'")
    if action == "wait_for" and not (any(step.get(t) for t in TARGETS) or step.get("ms") is not None):
        raise PlanError(f"{where}: 'wait_for' needs a target or 'ms'")
    if action == "goto" and not str(step["url"]).startswith(("/", "http://", "https://")):
        raise PlanError(f"{where}: goto url must start with '/' or http(s)://")
    return step


def parse_plan(data: dict, default_agent: str = "", source: str = "") -> Plan:
    if not isinstance(data, dict):
        raise PlanError(f"{source}: plan must be a mapping")
    name = data.get("name")
    if not name:
        raise PlanError(f"{source}: plan needs a 'name'")
    agent = data.get("agent") or default_agent
    if not agent:
        raise PlanError(f"{source}: plan '{name}' needs an 'agent'")
    steps_raw = data.get("steps")
    if not isinstance(steps_raw, list) or not steps_raw:
        raise PlanError(f"{source}: plan '{name}' needs a non-empty 'steps' list")
    repeat = int(data.get("repeat", 1))
    if repeat < 1:
        raise PlanError(f"{source}: plan '{name}' repeat must be >= 1")
    steps = [normalize_step(s, f"{source}:{name}:step {i}") for i, s in enumerate(steps_raw)]
    return Plan(name=str(name), agent=str(agent), steps=steps, strategy=str(data.get("strategy", "")),
                repeat=repeat, source=source)


def parse_text(text: str, source: str = "<string>") -> list[Plan]:
    try:
        data = yaml.safe_load(text)  # JSON is valid YAML
    except yaml.YAMLError as exc:
        raise PlanError(f"{source}: invalid YAML/JSON: {exc}") from exc
    if isinstance(data, dict) and "plans" in data:
        default_agent = data.get("agent", "")
        items = data["plans"]
        if not isinstance(items, list) or not items:
            raise PlanError(f"{source}: 'plans' must be a non-empty list")
        return [parse_plan(p, default_agent, source) for p in items]
    return [parse_plan(data, "", source)]


def load_plans(paths) -> list[Plan]:
    """Load plans from files and/or directories (*.yaml, *.yml, *.json)."""
    if isinstance(paths, (str, Path)):
        paths = [paths]
    plans: list[Plan] = []
    for p in map(Path, paths):
        files = sorted(f for f in p.rglob("*") if f.suffix in (".yaml", ".yml", ".json")) if p.is_dir() else [p]
        if not files:
            raise PlanError(f"no plan files found in {p}")
        for f in files:
            plans.extend(parse_text(f.read_text(encoding="utf-8"), str(f)))
    return plans
