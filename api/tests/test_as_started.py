"""
The program started as people start it, and not as a test does.

`Start OpenKerf.command` runs `meerk40t --no-gui -d -e "openkerf ..."`. Its main thread is
done after the start, and Python then refuses work for every thread pool. Stop and every
edit answered 500 that way while 2838 tests were green, because each of those kept its main
thread. Everything here is written under a home folder of its own.
"""

import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

API = Path(__file__).resolve().parents[1]


class Program:
    def __init__(self, home: Path):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        (home / "Library" / "Application Support").mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "OPENKERF_"))}
        self.said = (home / "said").open("w+")
        self.process = subprocess.Popen(
            [
                sys.executable, "-c", "from meerk40t.main import run; run()",
                "--no-gui", "-d", "-e", f"openkerf -p {self.port}",
            ],
            cwd=home,
            stdin=subprocess.DEVNULL,
            stdout=self.said,
            stderr=subprocess.STDOUT,
            env={**env, "HOME": str(home), "PYTHONPATH": str(API)},
        )
        for _ in range(200):
            try:
                if self.ask("GET", "/api/health")[0] == 200:
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise AssertionError((home / "said").read_text())
        time.sleep(0.5)  # The main thread ends after the server is up.

    def ask(self, method, path, body=None):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as answer:
                return answer.status, json.loads(answer.read() or "null")
        except urllib.error.HTTPError as refusal:
            return refusal.code, refusal.read().decode()


@pytest.fixture(scope="module")
def program(tmp_path_factory):
    home = tmp_path_factory.mktemp("home")
    program = Program(home)
    yield program
    program.process.send_signal(signal.SIGTERM)
    try:
        program.process.wait(15)
    except subprocess.TimeoutExpired:
        program.process.kill()
        raise
    finally:
        program.said.close()
    assert "after interpreter shutdown" not in (home / "said").read_text()


def test_stop_gets_through(program):
    status, said = program.ask("POST", "/api/job/stop")
    assert status == 200, said


def test_an_edit_a_picture_of_it_and_a_name(program):
    rect = {"type": "rect", "x_mm": 20, "y_mm": 20, "width_mm": 30, "height_mm": 30}
    status, made = program.ask("POST", "/api/design/elements", rect)
    assert status == 201, made
    offset = {"ids": made["ids"], "distance_mm": 2}
    status, seen = program.ask("POST", "/api/design/offset", {**offset, "preview": True})
    assert status == 200 and len(seen["shapes"]) == 1, seen
    status, said = program.ask("POST", "/api/design/offset", offset)
    assert status == 200, said
    status, said = program.ask("PATCH", "/api/sheets/sheet-1", {"name": "Front"})
    assert status == 200 and said["sheets"][0]["name"] == "Front", said
    for order in ("/api/projects/Box", "/api/project/save", "/api/project/new"):
        status, said = program.ask("POST", order)
        assert status in (200, 201), (order, said)


def test_no_pool_that_gives_up_when_the_main_thread_ends():
    """What is not on a road above would fail on somebody's screen; see `threads.py`."""
    found = [
        f"{path.name}:{number}"
        for path in sorted((API / "openkerf_api").rglob("*.py"))
        for number, line in enumerate(path.read_text().splitlines(), 1)
        if re.search(r"\bThreadPoolExecutor\(|\brun_in_executor\(|\basyncio\.to_thread\(", line)
    ]
    assert found == []
