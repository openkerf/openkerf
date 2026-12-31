"""Saving by itself: when, what it says meanwhile, and what survives a stop or a kill."""

import errno
import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from openkerf_api.document import changes_the_work
from openkerf_api.gate import Pass
from openkerf_api.keeper import Keeper
from openkerf_api.projects import Projects
from openkerf_api.server import ApiServer


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "a.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock(server):
    clock = Clock()
    server.keeper.clock = clock
    server.keeper._not_before = 0.0
    return clock


def rect(client, x=10):
    answer = client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": x, "y_mm": 10, "width_mm": 5, "height_mm": 5},
    )
    assert answer.status_code == 201, answer.text


def names(server):
    return sorted(e["name"] for e in server.projects.list())


def keeping(client):
    return client.get("/api/design").json()["project"]["keeping"]


@pytest.fixture
def written(server, monkeypatch):
    """The moments a file was written, on the fake clock."""
    moments = []
    real = server.projects.write

    def write():
        moments.append(server.keeper.clock())
        return real()

    monkeypatch.setattr(server.projects, "write", write)
    return moments


# ------------------------------------------------------------------ when


def test_two_seconds_after_the_last_change(client, server, clock, written):
    rect(client)
    clock.now += 1.9
    server.keeper.tick()
    assert written == [] and keeping(client)["state"] == "saving"
    clock.now += 0.1
    server.keeper.tick()
    assert len(written) == 1 and keeping(client)["state"] == "saved"
    clock.now += 60
    server.keeper.tick()
    assert len(written) == 1, "nothing changed, so nothing to write"


def test_at_least_every_ten_seconds_while_somebody_works(client, server, clock, written):
    start = clock.now
    for _ in range(25):
        server.document.touch()
        rect(client) if clock.now == start else None
        server.keeper.tick()
        clock.now += 1
    assert [round(moment - start) for moment in written] == [10, 21], "the change at 11 waits ten seconds"


def test_a_slow_save_is_followed_by_ten_times_its_duration(client, server, clock, monkeypatch):
    moments = []
    real = server.projects.write

    def slow():
        moments.append(clock.now)
        clock.now += 3
        return real()

    monkeypatch.setattr(server.projects, "write", slow)
    rect(client)
    clock.now += 2
    server.keeper.tick()
    ended = clock.now
    server.document.touch()
    while len(moments) < 2:
        clock.now += 0.5
        server.keeper.tick()
        assert clock.now < ended + 60
    assert moments[1] - ended == pytest.approx(30)


def test_a_change_during_a_write_is_not_called_saved(client, server, clock, monkeypatch):
    real = server.projects._place

    def meanwhile(source, target):
        server.document.touch()
        real(source, target)

    monkeypatch.setattr(server.projects, "_place", meanwhile)
    rect(client)
    clock.now += 2
    server.keeper.tick()
    assert keeping(client)["state"] == "saving"
    monkeypatch.setattr(server.projects, "_place", real)
    clock.now += 2
    server.keeper.tick()
    assert keeping(client)["state"] == "saved"


def test_opening_and_doing_nothing_leaves_the_file_byte_for_byte_the_same(
    client, server, clock, kernel
):
    rect(client)
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/projects/Still")
    client.post("/api/project/new")
    file = server.projects.folder / "Still.openkerf"
    before = file.read_bytes(), file.stat().st_mtime_ns
    client.post("/api/projects/Still/open")
    for _ in range(60):
        clock.now += 1
        kernel.process_queue()
        server.keeper.tick()
        client.get("/api/design")
    assert (file.read_bytes(), file.stat().st_mtime_ns) == before


# -------------------------------------------------------------- when it fails


def test_a_copy_that_cannot_be_written_is_refused_in_a_sentence(client, server, monkeypatch):
    rect(client)
    client.post("/api/projects/Kastje")

    def full(*_):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr("openkerf_api.projects.os.replace", full)
    for path in ("/api/projects/Other", "/api/projects/Kastje/duplicate"):
        refused = client.post(path)
        assert refused.status_code == 409, path
        assert refused.headers["X-OpenKerf-Error"] == "project.diskFull"
    assert [p["name"] for p in client.get("/api/projects").json()] == ["Kastje"]
    assert client.get("/api/design").json()["project"]["name"] == "Kastje"


@pytest.mark.parametrize(
    "number, code",
    [
        (errno.ENOSPC, "project.diskFull"),
        (errno.EACCES, "project.noRights"),
        (errno.EIO, "project.notWritten"),
    ],
)
def test_a_failed_write_says_so_keeps_the_old_file_and_recovers(
    client, server, clock, monkeypatch, number, code
):
    rect(client)
    client.post("/api/projects/Kastje")
    file = server.projects.folder / "Kastje.openkerf"
    whole = file.read_bytes()
    real = os.replace

    def refuse(source, target, *rest):
        if str(target).endswith(".openkerf"):
            raise OSError(number, os.strerror(number))
        return real(source, target, *rest)

    monkeypatch.setattr("openkerf_api.projects.os.replace", refuse)
    rect(client, 30)
    clock.now += 2
    server.keeper.tick()
    said = keeping(client)
    assert (said["state"], said["code"]) == ("failed", code)
    assert said["reason"].endswith(".")
    assert file.read_bytes() == whole
    assert [p for p in server.projects.folder.iterdir() if p.name.startswith(".saving")] == []
    # Going on would lose it, so New and Open refuse until somebody says so.
    refused = client.post("/api/project/new")
    assert refused.headers["X-OpenKerf-Error"] == "project.notSaved"
    assert len(client.get("/api/design").json()["elements"]) == 2
    # By itself, once writing works again.
    monkeypatch.setattr("openkerf_api.projects.os.replace", real)
    clock.now += 10
    server.keeper.tick()
    assert keeping(client)["state"] == "saved"
    client.post("/api/project/new")
    client.post("/api/projects/Kastje/open")
    assert len(client.get("/api/design").json()["elements"]) == 2


def test_going_on_without_the_changes_is_possible(client, server, monkeypatch):
    rect(client)
    client.post("/api/projects/Kastje")
    rect(client, 30)

    def refuse(*_):
        raise OSError(errno.ENOSPC, "full")

    monkeypatch.setattr(server.projects, "_place", refuse)
    assert client.post("/api/project/new").status_code == 409
    assert client.post("/api/project/new?discard=1").status_code == 200
    assert client.get("/api/design").json()["elements"] == []


def test_going_on_drops_only_what_was_asked_about(client, server, monkeypatch):
    """What another screen drew after the question was in nobody's answer."""
    rect(client)
    client.post("/api/projects/Kastje")
    rect(client, 30)

    def refuse(*_):
        raise OSError(errno.ENOSPC, "full")

    def new(change):
        answer = client.post("/api/project/new", params={"discard": change})
        values = json.loads(answer.headers.get("X-OpenKerf-Error-Values", "{}"))
        return answer.status_code, values.get("change")

    monkeypatch.setattr(server.projects, "_place", refuse)
    status, asked = new("")
    assert status == 409 and asked
    rect(client, 50)
    status, newer = new(asked)
    assert status == 409 and newer != asked
    assert len(client.get("/api/design").json()["elements"]) == 3
    assert new(newer)[0] == 200


# ------------------------------------------------------- a project has a place


def test_a_failure_is_not_carried_over_to_other_work(client, server, clock, monkeypatch):
    """It said "Not saved" for ten seconds about a folder that was fine again."""
    rect(client)
    client.post("/api/projects/Kastje")

    def full(source, target):
        raise OSError(errno.ENOSPC, "full")

    with monkeypatch.context() as m:
        m.setattr(server.projects, "_place", full)
        rect(client, 20)
        clock.now += 2
        server.keeper.tick()
        assert keeping(client)["state"] == "failed"
        client.post("/api/project/new?discard=1")
    rect(client, 30)
    assert keeping(client)["state"] == "saving"
    clock.now += 2
    server.keeper.tick()
    assert keeping(client)["state"] == "saved"


def test_the_first_shape_makes_the_project(client, server, clock):
    assert client.get("/api/design").json()["project"]["name"] is None
    rect(client)
    clock.now += 2
    server.keeper.tick()
    project = client.get("/api/design").json()["project"]
    assert (project["name"], project["untitled"]) == ("Untitled", True)
    client.post("/api/project/new")
    rect(client)
    clock.now += 2
    server.keeper.tick()
    assert client.get("/api/design").json()["project"]["name"] == "Untitled 2"
    with zipfile.ZipFile(server.projects.folder / "Untitled.openkerf") as bundle:
        about = json.loads(bundle.read("project.json"))
    assert about["version"] == 1 and about["untitled"] is True


SVG = (
    b'<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="80mm">'
    b'<rect x="1" y="1" width="20" height="10"/></svg>'
)


def test_an_added_file_gives_the_project_its_name(client, server, clock):
    client.post("/api/job/load", files={"file": ("doosje.svg", SVG, "image/svg+xml")})
    project = client.get("/api/design").json()["project"]
    assert (project["name"], project["untitled"]) == ("doosje", False)
    clock.now += 2
    server.keeper.tick()
    assert names(server) == ["doosje"]
    # Only the first: a second file is an addition to this project.
    client.post("/api/job/load", files={"file": ("lid.svg", SVG, "image/svg+xml")})
    assert client.get("/api/design").json()["project"]["name"] == "doosje"


def test_an_untitled_project_that_never_held_a_shape_is_not_kept(client, server, clock):
    client.post("/api/sheets", json={"name": "Second"})
    server.projects._start("Untitled", nameless=True)
    server.keeper.save_now()
    assert names(server) == ["Untitled"]
    client.post("/api/project/new")
    assert names(server) == []


def test_an_emptied_untitled_project_keeps_its_way_back(kernel, client, server, tmp_path):
    """Eight shapes, select all, delete, stop: there was nothing left, versions included."""
    for n in range(8):
        rect(client, n * 10)
    server.keeper.save_now()
    client.post("/api/design/clear")
    server.keeper.save_now()
    again = restart(kernel, server, tmp_path)
    assert names(again) == ["Untitled"]
    with TestClient(again.build_app()) as c:
        # Left for other work it is no card of an empty bed in the list; its drawing comes back.
        c.post("/api/project/new")
        assert names(again) == []
        undo = again.projects.state()["emptied"]
        assert c.post(f"/api/project/removed/{undo}").json()["current"] is True
        assert len(c.get("/api/design").json()["elements"]) == 8
        assert names(again) == ["Untitled"]
        assert c.get("/api/projects/Untitled/versions").json()
        assert again.projects.state()["emptied"] is None


def test_the_drawing_of_an_emptied_project_comes_back_beside_other_work(client, server):
    rect(client)
    client.post("/api/projects/One")
    client.post("/api/project/new")
    rect(client)
    server.keeper.save_now()
    client.post("/api/design/clear")
    server.keeper.save_now()
    client.post("/api/projects/One/open")
    assert names(server) == ["One"]
    client.post(f"/api/project/removed/{server.projects.state()['emptied']}")
    assert sorted(names(server)) == ["One", "Untitled"]
    assert server.projects.current == "One"
    client.post("/api/projects/Untitled/open")
    assert len(client.get("/api/design").json()["elements"]) == 1


def emptied_one(client, server, x):
    rect(client, x)
    server.keeper.save_now()
    client.post("/api/design/clear")
    server.keeper.save_now()
    client.post("/api/project/new")


def test_two_emptied_projects_both_come_back_also_after_a_restart(kernel, client, server, tmp_path):
    """With one place to remember it, the first drawing could not be reached any more."""
    emptied_one(client, server, 10)
    emptied_one(client, server, 50)
    again = restart(kernel, server, tmp_path)
    with TestClient(again.build_app()) as c:
        left = []
        for _ in range(2):
            undo = again.projects.state()["emptied"]
            name = c.post(f"/api/project/removed/{undo}").json()["name"]
            c.post(f"/api/projects/{name}/open")
            left.append(round(c.get("/api/design").json()["elements"][0]["bounds"][0]))
        assert len(set(left)) == 2 and left[0] > left[1]
        assert again.projects.state()["emptied"] is None


def test_an_emptied_project_that_cannot_be_put_away_stays_in_the_list(client, server, monkeypatch):
    """The disk is full: *New* answered 500 with the bed empty already."""
    rect(client)
    server.keeper.save_now()
    client.post("/api/design/clear")
    server.keeper.save_now()

    def full(*args):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(server.projects, "_put_away", full)
    assert client.post("/api/project/new").status_code == 200
    assert names(server) == ["Untitled"]


def test_a_named_project_that_is_emptied_is_kept(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    client.post("/api/design/clear")
    clock.now += 2
    server.keeper.tick()
    client.post("/api/project/new")
    assert names(server) == ["Kastje"]


def test_leaving_writes_the_pending_change_to_the_project_it_belongs_to(client, server, clock):
    rect(client)
    client.post("/api/projects/One")
    client.post("/api/project/new")
    rect(client)
    client.post("/api/projects/Two")
    rect(client, 30)  # not written yet, and the clock stands still
    client.post("/api/projects/One/open")
    assert len(client.get("/api/design").json()["elements"]) == 1
    rect(client, 40)
    rect(client, 50)
    client.post("/api/project/new")
    for name, shapes in (("One", 3), ("Two", 2)):
        client.post(f"/api/projects/{name}/open")
        assert len(client.get("/api/design").json()["elements"]) == shapes, name


# ------------------------------------------------------------ after a restart


def restart(kernel, server, tmp_path):
    server.stop()
    kernel.elements.clear_all()
    return ApiServer(kernel, library_path=tmp_path / "a.db")


def test_after_a_restart_the_open_project_is_open(kernel, server, client, tmp_path):
    rect(client)
    again = restart(kernel, server, tmp_path)
    assert again.projects.current == "Untitled" and again.projects.untitled
    assert again.document.dirty is False


def test_a_series_that_was_going_goes_on(kernel, server, client, tmp_path):
    rect(client)
    client.post("/api/series/attach", json={"kind": "numbers", "first": 1, "last": 5})
    data = server.series._read()
    data["run"] = {"done": [[0, 1]], "started_at": 1}
    data["current_row"] = 2
    server.series._write(data)
    again = restart(kernel, server, tmp_path)
    assert again.series._read()["run"]["done"] == [[0, 1]]
    assert again.series._read()["current_row"] == 2
    assert again.projects.current == "Untitled"


def old_state(server, client, tmp_path, project=None):
    """The files as the version before this one left them: no record of what was open."""
    server.keeper.save_now()
    server.sheets.save_active()
    for file in server.projects.folder.iterdir():
        if file.name != f"{project}.openkerf" and file.is_file():
            file.unlink()


def wake(kernel, tmp_path):
    kernel.elements.clear_all()
    return ApiServer(kernel, library_path=tmp_path / "a.db")


def test_first_start_with_work_on_the_bed(kernel, server, client, tmp_path):
    rect(client)
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/sheets/sheet-2/activate")
    rect(client)
    client.post("/api/sheets/sheet-1/activate")
    old_state(server, client, tmp_path)
    again = wake(kernel, tmp_path)
    assert names(again) == ["Untitled"] and again.projects.current == "Untitled"
    assert [s["name"] for s in again.sheets.state()["sheets"]] == ["Sheet 1", "Second"]


def test_first_start_with_a_safety_copy_that_differs(kernel, server, client, tmp_path):
    rect(client)
    old_state(server, client, tmp_path)
    rect(client, 30)
    copy = server.drawing.export_svg("herstel.svg").read_bytes()
    (tmp_path / "openkerf-herstel.svg").write_bytes(copy)
    again = wake(kernel, tmp_path)
    assert names(again) == ["Untitled", "Untitled 2"]
    assert again.projects.current == "Untitled"
    with TestClient(again.build_app()) as c:
        assert len(c.get("/api/design").json()["elements"]) == 1
        c.post("/api/projects/Untitled 2/open")
        assert len(c.get("/api/design").json()["elements"]) == 2
    assert (tmp_path / "openkerf-herstel.svg").read_bytes() == copy, "nothing is thrown away"
    # And only once.
    assert names(restart(kernel, again, tmp_path)) == ["Untitled", "Untitled 2"]


@pytest.mark.parametrize("broken_off", ["before the copy", "after the copy"])
def test_a_first_start_that_is_broken_off_does_it_again_and_not_twice(
    kernel, server, client, tmp_path, monkeypatch, broken_off
):
    """What was open is written down before the safety copy has its place; it was then lost."""
    rect(client)
    old_state(server, client, tmp_path)
    rect(client, 30)
    copy = server.drawing.export_svg("herstel.svg").read_bytes()
    (tmp_path / "openkerf-herstel.svg").write_bytes(copy)
    real = Projects._adopt_safety

    def dies(self, safety):
        if broken_off == "after the copy":
            real(self, safety)
        raise KeyboardInterrupt

    with monkeypatch.context() as m:
        m.setattr(Projects, "_adopt_safety", dies)
        with pytest.raises(KeyboardInterrupt):
            wake(kernel, tmp_path)
    again = wake(kernel, tmp_path)
    assert names(again) == ["Untitled", "Untitled 2"]
    again.projects.delete("Untitled 2")
    assert names(restart(kernel, again, tmp_path)) == ["Untitled"], "once is enough"


def test_a_safety_copy_that_finds_no_room_is_offered_again(
    kernel, server, client, tmp_path, monkeypatch
):
    rect(client)
    old_state(server, client, tmp_path)
    rect(client, 30)
    copy = server.drawing.export_svg("herstel.svg").read_bytes()
    (tmp_path / "openkerf-herstel.svg").write_bytes(copy)

    def full(self, source, name):
        raise OSError(errno.ENOSPC, "no room")

    with monkeypatch.context() as m:
        m.setattr(Projects, "_copy", full)
        assert names(wake(kernel, tmp_path)) == ["Untitled"]
    assert names(wake(kernel, tmp_path)) == ["Untitled", "Untitled 2"]


def test_first_start_with_a_saved_project_on_the_bed(kernel, server, client, tmp_path):
    """Equal to a saved project, and so is the safety copy: that project is open."""
    rect(client)
    client.post("/api/projects/Kastje")
    copy = server.drawing.export_svg("herstel.svg").read_bytes()
    (tmp_path / "openkerf-herstel.svg").write_bytes(copy)
    old_state(server, client, tmp_path, "Kastje")
    again = wake(kernel, tmp_path)
    assert names(again) == ["Kastje"] and again.projects.current == "Kastje"


def test_first_start_with_only_a_safety_copy_opens_it(kernel, server, client, tmp_path):
    rect(client)
    copy = server.drawing.export_svg("herstel.svg").read_bytes()
    client.post("/api/project/new?discard=1")
    for file in list(server.projects.folder.glob("*.openkerf")) + [
        server.projects.folder / ".open.json"
    ]:
        file.unlink()
    (tmp_path / "openkerf-herstel.svg").write_bytes(copy)
    again = wake(kernel, tmp_path)
    assert again.projects.current == "Untitled"
    assert sum(1 for _ in kernel.elements.elems()) == 1


# ------------------------------------------------------------- a route chooses


def test_every_write_route_is_a_change_or_says_why_not(server):
    """
    A write route that changes the work and is not in `CHANGES` is a change that is not
    saved. A new route fails here until somebody has chosen.
    """
    beside = re.compile(
        r"^/api/("
        r"job/(pause|resume|stop|adjust)|spooler/|printcut/|camera/"
        r"|machines|machine/(?!upload|frame)|tiling/(?!burn)"
        r"|controller/|presetariat/|library/|access(/code)?$"
        # It marks the change itself, only when a layer got a tested setting (`outcome._note`).
        r"|job/burning/outcome$"
        # The work stays on the bed, and what is saved is what was there before.
        r"|project/save$|projects/\{name\}/(rename|duplicate)$|project/removed/\{token\}$"
        r"|series/(upload|preview)$"
        r"|design/(clipboard/copy|fonts/import|generate/preview|text/preview)$)"
    )
    missing = []
    for route in server.build_app().routes:
        for method in (getattr(route, "methods", None) or set()) - {"GET", "HEAD", "OPTIONS"}:
            path = route.path
            chosen = Pass(server.document, method, path).needed
            if not chosen and not beside.match(path):
                missing.append(f"{method} {path}")
            # Clip art goes in by itself, after its download (`test_a_download_holds_up_nobody`).
            if chosen and path != "/api/clipart/insert" and "through_the_gate" not in [
                d.call.__name__ for d in route.dependant.dependencies
            ]:
                missing.append(f"{method} {path} does not wait its turn (dependencies=write)")
    assert missing == []


def test_a_setting_from_the_library_is_a_change(client):
    assert changes_the_work("POST", "/api/library/presets/3/apply")
    assert changes_the_work("POST", "/api/library/testgrids")
    assert not changes_the_work("GET", "/api/design/elements/x/image.png")


# ---------------------------------------------------------------- the real thing

SERVER = '''
import sys, threading, time
from pathlib import Path
sys.path.insert(0, {gauntlet!r})
import scratch_server
kernel, server, marker = scratch_server.bootstrap(Path(sys.argv[1]))
server.port = int(sys.argv[2])
server.start()
print("up", flush=True)
while True:
    time.sleep(0.2)
'''


class Process:
    """A server in a process of its own, with everything it writes under `root`."""

    def __init__(self, root: Path):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        gauntlet = Path(__file__).resolve().parents[2] / "frontend" / "gauntlet"
        self.process = subprocess.Popen(
            [sys.executable, "-c", SERVER.format(gauntlet=str(gauntlet)), str(root), str(self.port)],
            stdout=subprocess.PIPE,
            text=True,
            env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1])},
        )
        assert self.process.stdout.readline().strip() == "up"
        for _ in range(100):
            try:
                self.ask("GET", "/api/health")
                return
            except OSError:
                time.sleep(0.1)
        raise AssertionError("the server did not come up")

    def ask(self, method, path, body=None):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=10) as answer:
            return json.loads(answer.read())

    def rect(self, x):
        self.ask(
            "POST", "/api/design/elements",
            {"type": "rect", "x_mm": x, "y_mm": 10, "width_mm": 5, "height_mm": 5},
        )

    def end(self, number):
        self.process.send_signal(number)
        self.process.wait(20)


@pytest.fixture
def root():
    import shutil
    import tempfile

    folder = Path(tempfile.mkdtemp(prefix="openkerf-killed-")).resolve()
    yield folder
    shutil.rmtree(folder, ignore_errors=True)


def test_killed_ten_seconds_after_the_last_change_everything_is_there(root):
    """Measured: the file was there 2.0 to 3.2 s after the last change."""
    first = Process(root)
    try:
        first.rect(10)
        first.ask("POST", "/api/sheets", {"name": "Second"})
        first.ask("POST", "/api/sheets/sheet-2/activate")
        first.rect(20)
        first.rect(30)
        time.sleep(10)
    finally:
        first.end(signal.SIGKILL)
    second = Process(root)
    try:
        assert second.ask("GET", "/api/sheets")["active"] == "sheet-2"
        assert len(second.ask("GET", "/api/design")["elements"]) == 2
        second.ask("POST", "/api/sheets/sheet-1/activate")
        assert len(second.ask("GET", "/api/design")["elements"]) == 1
    finally:
        second.end(signal.SIGKILL)


def test_killed_in_the_middle_of_work_at_most_ten_seconds_are_missing(root):
    first = Process(root)
    drawn = []
    try:
        end = time.monotonic() + 16
        while time.monotonic() < end:
            first.rect(len(drawn) % 90 + 1)
            drawn.append(time.monotonic())
            time.sleep(0.25)
        killed = time.monotonic()
    finally:
        first.end(signal.SIGKILL)
    second = Process(root)
    try:
        there = len(second.ask("GET", "/api/design")["elements"])
        assert there >= sum(1 for moment in drawn if moment < killed - 11.5), (there, len(drawn))
    finally:
        second.end(signal.SIGKILL)


@pytest.mark.parametrize("number", [signal.SIGTERM, signal.SIGHUP])
def test_told_to_stop_it_writes_first(root, number):
    first = Process(root)
    first.rect(10)
    first.end(number)
    second = Process(root)
    try:
        assert len(second.ask("GET", "/api/design")["elements"]) == 1
    finally:
        second.end(signal.SIGKILL)


def test_told_twice_it_still_ends(server, monkeypatch):
    """
    A closed terminal window sends more than one signal. The second one came in on the same
    thread in the middle of the save of the first, waited for a lock that save held, and the
    process never ended. Measured with unsaved work and two SIGTERMs 2 to 48 ms apart: 24 of
    24 servers were still there after 12 s; with the second one let go, 0 of 24.
    """
    told, saves = [], []
    mine = signal.signal(signal.SIGTERM, lambda *_: told.append(1))
    try:
        server._write_before_ending()
        stop = server.projects.stop

        def told_again():
            saves.append(1)
            if len(saves) == 1:
                os.kill(os.getpid(), signal.SIGTERM)
            stop()

        monkeypatch.setattr(server.projects, "stop", told_again)
        os.kill(os.getpid(), signal.SIGTERM)
        assert (saves, told) == ([1], [1])
    finally:
        signal.signal(signal.SIGTERM, mine)


# ------------------------------------------------------ what the safety copy promised


def test_saving_does_not_rename_your_document(kernel, client, server):
    """`save` puts the name of its file on the document, and that came back as the job name."""
    rect(client)
    kernel.elements._filename = "/somewhere/my-design.svg"
    server.keeper.save_now()
    assert kernel.elements.basename == "my-design.svg"


def test_saving_leaves_nothing_behind_in_the_temporary_folder(client, server, tmp_path, monkeypatch):
    """A save every ten seconds with a photo of 12 MB fills a disk in an afternoon."""
    import tempfile

    scratch = tmp_path / "scratch"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    rect(client)
    server.keeper.save_now()
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/sheets/sheet-2/activate")
    client.post("/api/projects/Clean")
    client.post("/api/projects/Clean/open")
    assert list(scratch.iterdir()) == []


def test_the_state_goes_to_who_looks_along(client, server, clock):
    said = []
    server.keeper.on_state = lambda state: said.append(state["state"])
    rect(client)
    clock.now += 2
    server.keeper.tick()
    assert said == ["saving", "saved"]


def test_a_keeper_of_its_own_has_a_clock_that_goes(server):
    assert Keeper(server.document, server.projects).clock() > 0


def test_a_photo_is_compressed_once_and_again_when_it_changes(kernel, client, server):
    """
    Measured on a photo of 4000 x 3000 with grain: an edit during a save waited up to
    738 ms while the engine compressed it, and 163 ms with this. 800 shapes: the engine's
    thread is held for 82 ms at a time.
    """
    from PIL import Image, ImageDraw

    from openkerf_api import picture

    photo = Image.effect_noise((300, 200), 80).convert("RGB")
    import io

    out = io.BytesIO()
    photo.save(out, "PNG")
    client.post("/api/job/load", files={"file": ("photo.png", out.getvalue(), "image/png")})
    asked = []
    lend = picture.Photos._lend
    server.drawing.photos._lend = lambda image, dpi, png: (asked.append(len(png)), lend(image, dpi, png))
    server.keeper.save_now()
    node = server.drawing.photo_nodes()[0]
    first = server.drawing.photos._made[id(node.image)][1]
    assert len(asked) == 1
    assert "save" not in node.image.__dict__, "the photo is itself again after the save"

    def in_the_file():
        import base64

        with zipfile.ZipFile(server.projects.folder / "photo.openkerf") as bundle:
            svg = bundle.read("design.svg").decode()
        return base64.b64decode(re.search(r'base64,([^"]+)"', svg)[1])

    assert in_the_file() == first
    ImageDraw.Draw(node.image).rectangle((0, 0, 50, 50), fill="white")
    server.document.touch()
    server.keeper.save_now()
    assert in_the_file() != first


def test_stop_does_not_wait_behind_other_requests(server, client, monkeypatch):
    """
    The routes share forty threads. With all of them waiting for the disk, a stop waited
    along until one came free; it has a lane of its own.
    """
    free, busy = threading.Event(), []

    def waiting():
        busy.append(1)
        free.wait(20)
        return []

    monkeypatch.setattr(server.projects, "list", waiting)
    monkeypatch.setattr(server.commands, "stop", lambda: ["stopped"])
    with ThreadPoolExecutor(50) as pool:
        try:
            for _ in range(45):
                pool.submit(client.get, "/api/projects")
            end = time.monotonic() + 5
            while len(busy) < 40 and time.monotonic() < end:
                time.sleep(0.01)
            assert len(busy) == 40
            stop = pool.submit(client.post, "/api/job/stop")
            assert stop.result(3).json()["output"] == ["stopped"]
        finally:
            free.set()
