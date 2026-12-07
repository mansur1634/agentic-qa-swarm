from conftest import make_finding, make_run
from qaswarm import consensus as C


def _runs():
    f1 = make_finding(agent="a1", device="iPhone 15")
    f2 = make_finding(agent="a2", device="Pixel 7", url="http://h2/shipping", message="HTTP 404 GET http://h2/shipping")
    solo = make_finding(type_="page_error", url="http://h/p/1", message="boom 7", agent="a1")
    return [
        make_run([f1, solo], agent="a1", device="iPhone 15", repeat=0),
        make_run([], agent="a1", device="iPhone 15", repeat=1),
        make_run([f2], agent="a2", device="Pixel 7"),
    ]


def test_grouping_merges_equivalent_findings():
    groups = C.group_findings(_runs())
    assert len(groups) == 2
    ship = next(g for g in groups if g["type"] == "http_error")
    assert ship["agents"] == ["a1", "a2"]
    assert ship["devices"] == ["Pixel 7", "iPhone 15"]
    assert ship["occurrences"] == 2


def test_status_by_agent_consensus_and_unconfirmed():
    groups = C.evaluate(C.group_findings(_runs()))
    by = {g["type"]: g for g in groups}
    assert by["http_error"]["status"] == C.CONFIRMED and by["http_error"]["confirmed_by"] == "multiple agents"
    assert by["page_error"]["status"] == C.UNCONFIRMED


def test_status_by_reproduction():
    groups = C.evaluate(C.group_findings(_runs()), reproducer=lambda g: g["type"] == "page_error")
    solo = next(g for g in groups if g["type"] == "page_error")
    assert solo["status"] == C.CONFIRMED and solo["confirmed_by"] == "deterministic reproduction"


def test_failed_reproduction_stays_unconfirmed():
    groups = C.evaluate(C.group_findings(_runs()), reproducer=lambda g: False)
    solo = next(g for g in groups if g["type"] == "page_error")
    assert solo["status"] == C.UNCONFIRMED and solo["reproduction"]["reproduced"] is False


def test_reproducibility_rate_across_repeats():
    groups = C.group_findings(_runs())
    solo = next(g for g in groups if g["type"] == "page_error")
    r = solo["reproducibility"]
    assert (r["hits"], r["runs"], r["rate"]) == (1, 2, 0.5)
    assert r["by_device"] == {"iPhone 15": 0.5}


def test_report_counts_per_agent_and_device():
    runs = _runs()
    groups = C.evaluate(C.group_findings(runs))
    rep = C.build_report(runs, groups, "http://h")
    assert rep["counts"] == {"groups": 2, "confirmed": 1, "unconfirmed": 1, "likely_plan_error": 0}
    assert rep["per_agent"]["a1"]["page_runs"] == 2 and rep["per_device"]["Pixel 7"]["confirmed"] == 1


def _step_run(agent, msg):
    f = make_finding(type_="step_failure", url="http://h/cart", message=msg, agent=agent)
    return make_run([f], agent=agent)


def test_single_agent_target_not_found_is_likely_plan_error_even_if_reproducible():
    msg = "click failed: button 'Add to cart' not clickable or not found"
    groups = C.evaluate(C.group_findings([_step_run("a1", msg)]), reproducer=lambda g: True)
    assert groups[0]["status"] == C.LIKELY_PLAN_ERROR
    assert "reproduction" not in groups[0]


def test_two_agents_target_not_found_still_confirmed():
    msg = "fill failed: label 'Email' not fillable or not found"
    groups = C.evaluate(C.group_findings([_step_run("a1", msg), _step_run("a2", msg)]))
    assert groups[0]["status"] == C.CONFIRMED


def test_single_agent_assertion_failure_not_plan_error():
    msg = "expect_text failed: text '1' not found in '#cart-count'"
    groups = C.evaluate(C.group_findings([_step_run("a1", msg)]), reproducer=lambda g: True)
    assert groups[0]["status"] == C.CONFIRMED


def test_plan_error_counted_in_report():
    msg = "click failed: button 'X' not clickable or not found"
    runs = [_step_run("a1", msg)]
    groups = C.evaluate(C.group_findings(runs))
    rep = C.build_report(runs, groups, "http://h")
    assert rep["counts"]["likely_plan_error"] == 1 and rep["counts"]["unconfirmed"] == 0
