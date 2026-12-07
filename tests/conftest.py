import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def chromium_available():
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:
        return False


@pytest.fixture(scope="session")
def demo_url(chromium_available):
    if not chromium_available:
        pytest.skip("chromium browser not installed (python -m playwright install chromium)")
    port = _free_port()
    proc = subprocess.Popen([sys.executable, str(ROOT / "demo-app" / "app.py"), "--port", str(port)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    url = f"http://127.0.0.1:{port}"
    for _ in range(60):
        try:
            urllib.request.urlopen(url + "/", timeout=1)
            break
        except Exception:
            time.sleep(0.25)
    else:
        proc.kill()
        pytest.fail("demo app did not start")
    yield url
    proc.terminate()
    proc.wait(timeout=10)


def make_finding(type_="http_error", url="http://h/shipping", message="HTTP 404 GET http://h/shipping",
                 agent="a1", device="iPhone 15", plan="p", step_index=1, steps=None):
    return {"type": type_, "url": url, "device": device, "agent": agent, "plan": plan, "step_index": step_index,
            "message": message, "repro_steps": steps or [{"action": "goto", "url": "/shipping"}], "evidence": None}


def make_run(findings, agent="a1", plan="p", device="iPhone 15", repeat=0):
    return {"run_id": f"{agent}:{plan}:{device}:{repeat}", "agent": agent, "plan": plan, "device": device,
            "repeat": repeat, "base_url": "http://h", "error": None, "findings": findings}
