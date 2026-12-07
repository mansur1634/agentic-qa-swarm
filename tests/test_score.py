import json
from pathlib import Path

from qaswarm import score as S

KEY = S.load_key(Path(__file__).resolve().parent.parent / "benchmark" / "answer_key.json")


def grp(type_, url, msg, status="CONFIRMED", gid="QS-x"):
    return {"id": gid, "type": type_, "url_path": url, "urls": [url], "messages": [msg], "status": status}


def test_answer_key_has_ten_bugs_with_rules():
    assert len(KEY) == 10 and len({b["id"] for b in KEY}) == 10
    assert all(b["match"] and b["how_to_detect"] and b["description"] for b in KEY)


def test_matching_hits_and_false_positive():
    rep = {"groups": [
        grp("http_error", "/shipping", "HTTP 404 GET http://h/shipping", gid="g1"),
        grp("a11y_input_label", "/login", "form field without accessible label: input[name=email] type=email", gid="g2"),
        grp("console_error", "/somewhere", "unrelated", gid="g3"),
        grp("layout_overflow", "/products", "horizontal overflow: document width 640px", status="UNCONFIRMED", gid="g4"),
    ]}
    s = S.score(rep, KEY)
    hit = {p["id"]: p for p in s["per_bug"]}
    assert hit["B05"]["detected"] and hit["B09"]["detected"]
    assert not hit["B07"]["detected"] and hit["B07"]["unconfirmed_only"]
    assert s["bugs_detected"] == 2 and s["detection_rate"] == 0.2
    assert s["false_positives"] == 1 and s["false_positive_groups"][0]["id"] == "g3"
    assert s["precision"] == round(2 / 3, 3)


def test_step_failure_from_search_500_matches_b06_not_b02():
    g = grp("step_failure", "/search", "expect_text failed: text 'x' not found on page")
    g["urls"] = ["/search?q=O%27Brien"]
    ids = S.matching_bugs(g, KEY)
    assert ids == ["B06"]


def test_markdown_table_renders():
    md = S.format_markdown(S.score({"groups": []}, KEY), KEY)
    assert "Detection rate: **0/10 (0%)**" in md and "| B10 |" in md
