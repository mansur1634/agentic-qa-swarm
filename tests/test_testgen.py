import py_compile

from conftest import make_finding, make_run
from qaswarm import consensus as C
from qaswarm import testgen


def _report():
    steps = [{"action": "goto", "url": "/shipping"}]
    runs = [make_run([make_finding(agent="a1", steps=steps)], agent="a1"),
            make_run([make_finding(agent="a2", steps=steps, device="Pixel 7")], agent="a2", device="Pixel 7"),
            make_run([make_finding(type_="page_error", url="http://h/x", message="solo", agent="a1")], agent="a1", plan="q")]
    return C.build_report(runs, C.evaluate(C.group_findings(runs)), "http://h:1")


def test_only_confirmed_findings_get_tests_and_compile(tmp_path):
    files = testgen.generate(_report(), tmp_path)
    assert len(files) == 1
    for f in [*files, tmp_path / "_qaswarm_support.py"]:
        py_compile.compile(str(f), doraise=True, cfile=str(tmp_path / "x.pyc"))
    src = files[0].read_text(encoding="utf-8")
    assert 'pytest.mark.xfail(strict=True, reason="open bug QS-' in src
    assert "http://h:1" in src and "QASWARM_BASE_URL" in src
    assert "iPhone 15" in src and "Pixel 7" in src
    assert "import qaswarm" not in src and "from qaswarm" not in src


def test_support_copy_is_standalone(tmp_path):
    testgen.generate(_report(), tmp_path)
    assert "qaswarm" not in "\n".join(
        l for l in (tmp_path / "_qaswarm_support.py").read_text(encoding="utf-8").splitlines() if l.startswith(("import", "from")))
