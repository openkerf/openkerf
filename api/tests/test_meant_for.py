"""
What goes to the machine is the work somebody was looking at.

One browser prepared a box, another opened a lid, "Start now" was pressed in the first: the
lid was burned. Nothing here reaches a machine: the fixture's device is the dummy one, and
where it matters whether something was sent the last step is a list.
"""

import threading
import time

import pytest
from fastapi.testclient import TestClient
from test_gate import beside, rect, shapes

from openkerf_api.document import Document
from openkerf_api.server import ApiServer

ROUTES = {
    "/api/job/start": ("commands", "start_job"),
    "/api/tiling/burn": ("tiles", "burn"),
    "/api/series/burn": ("series", "burn"),
    "/api/machine/upload": ("ruida_upload", "upload"),
    "/api/machine/frame": ("motion", "frame"),
}


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "a.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


@pytest.fixture
def sent(server, monkeypatch):
    """Every order that got as far as the machine."""
    orders = []
    for path, (owner, method) in ROUTES.items():
        monkeypatch.setattr(
            getattr(server, owner), method, lambda *a, path=path, **k: orders.append(path) or {}
        )
    return orders


def prepared(client):
    """What the panel shows and will send along; every answer it is built from agrees."""
    work = client.get("/api/job/layers").json()["work"]
    assert client.get("/api/design").json()["work"] == work
    assert client.get("/api/job/estimate").json()["work"] == work
    assert client.get("/api/status").json()["work"] == work
    return work


def refused(answer):
    return answer.status_code == 409 and answer.headers["X-OpenKerf-Error"] == "job.workChanged"


@pytest.mark.parametrize("path", ROUTES)
@pytest.mark.parametrize("change", ["other project", "an edit", "another sheet", "undo"])
def test_other_work_than_was_prepared_is_not_sent(client, sent, path, change):
    client.post("/api/project/new")
    rect(client)
    client.post("/api/projects/Lid")
    client.post("/api/project/new")
    client.post("/api/sheets", json={"name": "Second"})
    for sheet in ("sheet-2", "sheet-1"):
        client.post(f"/api/sheets/{sheet}/activate")
        rect(client)
        rect(client, 30)
    client.post("/api/projects/Box")
    work = prepared(client)
    if change == "other project":
        client.post("/api/projects/Lid/open")
    elif change == "an edit":
        rect(client, 60)
    elif change == "undo":
        client.post("/api/design/undo")
    else:
        assert client.post("/api/sheets/sheet-2/activate").status_code == 200
    answer = client.post(path, json={"work": work})
    assert refused(answer), answer.text
    assert "nothing has been sent" in answer.json()["detail"]
    assert sent == []
    assert client.post(path, json={"work": prepared(client)}).status_code == 200
    # And who says nothing is taken at its word.
    assert client.post(path).status_code == 200
    assert client.post(path, json={}).status_code == 200
    assert sent == [path] * 3


def test_what_does_not_change_the_work_does_not_stand_in_the_way(client, server):
    """Saving by itself, a name, looking, moving the head, and burning it once more."""
    client.post("/api/project/new")
    rect(client)
    work = prepared(client)
    server.projects.settle()
    assert client.get("/api/design").json()["project"]["name"], "it is saved"
    client.post("/api/project/save")
    client.post("/api/projects/Box")
    client.post("/api/projects/Box/rename", json={"name": "Crate"})
    client.get("/api/job/path")
    client.get("/api/job/estimate?exact=1")
    client.get("/api/sheets")
    client.post("/api/machine/frame", json={"work": work})
    client.post("/api/machine/jog", json={"dx_mm": 1, "dy_mm": 1})
    client.post("/api/machine/connect")
    client.post("/api/machine/unlock")
    client.post("/api/design/clipboard/copy", json={"ids": []})
    assert prepared(client) == work
    for _ in range(3):
        answer = client.post("/api/job/start", json={"work": work})
        assert answer.status_code == 200, answer.text
        client.post("/api/job/pause")
        client.post("/api/job/resume")
        client.post("/api/job/stop")
    assert prepared(client) == work


@pytest.mark.parametrize("what", ["a zero point", "a rotary"])
def test_with_a_zero_point_or_a_rotary_it_can_be_burned_twice_too(client, server, what):
    """The drawing is shifted aside while the plan is built, and that is no change."""
    client.post("/api/project/new")
    rect(client)
    if what == "a rotary":
        set_up = client.post(
            "/api/machine/rotary", json={"active": True, "kind": "chuck", "diameter_mm": 80}
        )
        assert set_up.status_code == 200 and server.rotary.state()["active"], set_up.text
    else:
        client.post("/api/machine/origin", json={"x_mm": 20, "y_mm": 20})
    work = prepared(client)
    for _ in range(2):
        answer = client.post("/api/job/start", json={"work": work})
        assert answer.status_code == 200, answer.text
    assert prepared(client) == work


def test_a_series_goes_on_plate_after_plate(client):
    client.post("/api/project/new")
    csv = ("n.csv", "name\nAnna\nBram\nCees\n", "text/csv")
    file = client.post("/api/series/upload", files={"file": csv}).json()["file"]
    client.post("/api/series/attach", json={"file": file})
    client.post(
        "/api/design/elements",
        json={"type": "text", "x_mm": 20, "y_mm": 20, "text": "{name}", "font_size_mm": 8},
    )
    before = prepared(client)
    state = client.post("/api/series/start", json={}).json()
    for plate in range(3):
        assert state["work"] == prepared(client)
        burned = client.post("/api/series/burn", json={"work": state["work"]})
        assert burned.status_code == 200, burned.text
        again = client.post(
            "/api/series/burn", json={"work": burned.json()["work"], "confirm": True}
        )
        assert again.status_code == 200, again.text
        state = client.post("/api/series/advance").json()
        if plate == 0:
            assert refused(client.post("/api/series/burn", json={"work": before})), (
                "that was about Anna, and Bram is on the bed"
            )
    assert state["finished"]


def test_nothing_changes_while_the_plan_is_built(client, server, monkeypatch):
    client.post("/api/project/new")
    rect(client)
    client.post("/api/projects/Box")
    work = prepared(client)
    started, go = threading.Event(), threading.Event()
    on_the_bed = []

    def slow(*args, **kwargs):
        started.set()
        go.wait(10)
        on_the_bed.append(len(list(server.kernel.elements.elems())))
        return []

    monkeypatch.setattr(server.commands, "start_job", slow)
    starting, answer = beside(lambda: client.post("/api/job/start", json={"work": work}))
    assert started.wait(5)
    others = [
        beside(lambda: client.post("/api/project/new")),
        beside(lambda: rect(client, 50)),
    ]
    time.sleep(0.2)
    assert all(thread.is_alive() for thread, _ in others)
    before = time.monotonic()
    for path in ("/api/status", "/api/design", "/api/job/layers"):
        assert client.get(path).status_code == 200
    for verb in ("pause", "resume", "stop"):
        client.post(f"/api/job/{verb}")
    assert time.monotonic() - before < 1
    go.set()
    starting.join(10)
    for thread, _ in others:
        thread.join(10)
    assert answer["it"].status_code == 200
    assert on_the_bed == [1]


def test_a_file_on_its_way_to_the_machine_holds_up_nobody(client, server, monkeypatch):
    client.post("/api/project/new")
    rect(client)
    sending, go = threading.Event(), threading.Event()

    def slow(name, built):
        built()
        sending.set()
        go.wait(10)
        return {}

    monkeypatch.setattr(server.ruida_upload, "upload", slow)
    uploading, _ = beside(lambda: client.post("/api/machine/upload", json={"name": "A"}))
    assert sending.wait(5)
    before = time.monotonic()
    assert rect(client, 50).status_code == 201
    assert time.monotonic() - before < 2
    go.set()
    uploading.join(10)


def test_what_was_read_halfway_an_order_is_not_what_is_there_after_it(
    client, server, monkeypatch, sent
):
    client.post("/api/project/new")
    rect(client)
    client.post("/api/projects/Lid")
    client.post("/api/project/new")
    seen = []
    real = server.projects._opened

    def step(*args):
        # The other work is on the bed by now, and the order is not done with it.
        seen.append(client.get("/api/job/layers").json()["work"])
        return real(*args)

    monkeypatch.setattr(server.projects, "_opened", step)
    client.post("/api/projects/Lid/open")
    assert len(seen) == 1 and shapes(client) == 1
    assert refused(client.post("/api/job/start", json={"work": seen[0]}))
    assert sent == []


def test_a_start_that_waited_behind_another_project_is_not_for_that_one(
    client, server, monkeypatch, sent
):
    """Also when it does not say what it was meant for."""
    client.post("/api/project/new")
    rect(client)
    client.post("/api/projects/Lid")
    client.post("/api/project/new")
    rect(client)
    started, go = threading.Event(), threading.Event()
    real = server.projects._vet

    def step():
        started.set()
        go.wait(10)
        return real()

    monkeypatch.setattr(server.projects, "_vet", step)
    opening, _ = beside(lambda: client.post("/api/projects/Lid/open"))
    assert started.wait(5)
    starting, answer = beside(lambda: client.post("/api/job/start"))
    time.sleep(0.2)
    go.set()
    opening.join(10)
    starting.join(10)
    assert refused(answer["it"])
    assert sent == []


def test_what_was_prepared_before_a_restart_is_about_something_else():
    assert Document().work() != Document().work()
