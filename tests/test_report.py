from conftest import make_finding, make_run
from qaswarm import consensus as C
from qaswarm import report as R
from qaswarm import score as S


def _rep():
    runs = [make_run([make_finding(agent="a1")], agent="a1"),
            make_run([make_finding(agent="a2")], agent="a2", device="Pixel 7"),
            make_run([make_finding(type_="page_error", url="http://h/x", message="boom", agent="a1")], agent="a1", plan="q")]
    return C.build_report(runs, C.evaluate(C.group_findings(runs)), "http://h")


def test_markdown_sections():
    md = R.render_markdown(_rep())
    for h in ("# QA swarm report", "## Confirmed findings", "## Unconfirmed findings", "## Per device",
              "## Per agent", "## Reproducibility by device"):
        assert h in md
    assert "| 2 | 1 | 1 |" in md
    assert "multiple agents" in md and "iPhone 15" in md and "Pixel 7" in md


def test_write_report_with_score(tmp_path):
    key = S.load_key(__import__("pathlib").Path(__file__).resolve().parent.parent / "benchmark" / "answer_key.json")
    rep = _rep()
    s = S.score(rep, key)
    md, js = R.write_report(rep, tmp_path, s, S.format_markdown(s, key))
    assert "## Benchmark score" in md.read_text(encoding="utf-8")
    import json
    assert json.loads(js.read_text(encoding="utf-8"))["score"]["bugs_total"] == 10
