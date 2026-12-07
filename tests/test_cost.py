import pytest

from qaswarm import cost
from qaswarm.cli import main


def test_page_runs_and_tokens():
    e = cost.estimate(agents=3, plans_per_agent=6, devices=5, repeats=2, tokens_per_plan=4000,
                      agent_overhead_tokens=10000, secs_per_run=5, workers=3)
    assert e.page_runs == 3 * 6 * 5 * 2 == 180
    assert e.plan_tokens == 18 * 4000
    assert e.total_tokens == 18 * 4000 + 3 * 10000
    assert e.wall_seconds == pytest.approx(180 * 5 / 3)
    assert e.usd is None


def test_usd_when_rate_given():
    e = cost.estimate(1, 1, 1, 1, tokens_per_plan=1_000_000, agent_overhead_tokens=0, usd_per_mtok=3.0)
    assert e.usd == pytest.approx(3.0)


def test_negative_rejected():
    with pytest.raises(ValueError):
        cost.estimate(agents=-1)


def test_table_and_cli(capsys):
    assert main(["estimate", "--agents", "3", "--plans", "6", "--devices", "all", "--repeat", "2"]) == 0
    out = capsys.readouterr().out
    assert "Page runs" in out and "180" in out and "LLM tokens, total" in out
