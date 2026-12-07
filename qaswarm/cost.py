"""Pre-run cost estimate: page runs, LLM tokens for plan generation, wall time."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Estimate:
    agents: int
    plans_per_agent: int
    devices: int
    repeats: int
    tokens_per_plan: int
    agent_overhead_tokens: int
    secs_per_run: float
    workers: int
    usd_per_mtok: float | None = None

    @property
    def total_plans(self) -> int:
        return self.agents * self.plans_per_agent

    @property
    def page_runs(self) -> int:
        return self.agents * self.plans_per_agent * self.devices * self.repeats

    @property
    def plan_tokens(self) -> int:
        return self.total_plans * self.tokens_per_plan

    @property
    def overhead_tokens(self) -> int:
        return self.agents * self.agent_overhead_tokens

    @property
    def total_tokens(self) -> int:
        return self.plan_tokens + self.overhead_tokens

    @property
    def wall_seconds(self) -> float:
        return self.page_runs * self.secs_per_run / max(1, self.workers)

    @property
    def usd(self) -> float | None:
        if self.usd_per_mtok is None:
            return None
        return self.total_tokens / 1_000_000 * self.usd_per_mtok


def estimate(agents=3, plans_per_agent=6, devices=5, repeats=2, tokens_per_plan=3500,
             agent_overhead_tokens=15000, secs_per_run=6.0, workers=3, usd_per_mtok=None) -> Estimate:
    for name, v in (("agents", agents), ("plans_per_agent", plans_per_agent), ("devices", devices), ("repeats", repeats)):
        if v < 0:
            raise ValueError(f"{name} must be >= 0")
    return Estimate(agents, plans_per_agent, devices, repeats, tokens_per_plan, agent_overhead_tokens,
                    secs_per_run, workers, usd_per_mtok)


def format_table(e: Estimate) -> str:
    rows = [
        ("Agents", f"{e.agents}"),
        ("Plans per agent", f"{e.plans_per_agent}"),
        ("Devices", f"{e.devices}"),
        ("Repeats per plan x device", f"{e.repeats}"),
        ("Page runs (agents x plans x devices x repeats)", f"{e.page_runs:,}"),
        ("LLM tokens, plan generation", f"{e.plan_tokens:,}  ({e.total_plans} plans x {e.tokens_per_plan:,})"),
        ("LLM tokens, agent overhead", f"{e.overhead_tokens:,}  ({e.agents} agents x {e.agent_overhead_tokens:,})"),
        ("LLM tokens, total (estimate)", f"{e.total_tokens:,}"),
        ("Browser wall time (estimate)", f"{e.wall_seconds / 60:.1f} min  ({e.secs_per_run}s/run, {e.workers} workers)"),
    ]
    if e.usd is not None:
        rows.append(("Token cost at supplied rate", f"${e.usd:,.2f}  (${e.usd_per_mtok}/Mtok blended)"))
    else:
        rows.append(("Token cost", "pass --usd-per-mtok to price it"))
    w = max(len(r[0]) for r in rows)
    line = "+-" + "-" * w + "-+-" + "-" * 44 + "-+"
    out = [line]
    for k, v in rows:
        out.append(f"| {k:<{w}} | {v:<44} |")
    out.append(line)
    return "\n".join(out)
