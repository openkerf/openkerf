"""An edit that was answered OK is in the project it was drawn in, whatever happens meanwhile."""

import asyncio
import random
import re
import signal
import threading
import time
import urllib.error
import zipfile

import pytest
from fastapi.testclient import TestClient
from test_keeper import Process, root  # noqa: F401  (a fixture)

from openkerf_api import gate as gate_module
from openkerf_api.gate import BURN, EDIT, ORDER, STEP, UNDO, Gate
from openkerf_api.projects import ProjectError
from openkerf_api.server import ApiServer

UNITS_PER_MM = 65535 / 25.4


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "a.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def rect(client, x=10):
    return client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": x, "y_mm": 10, "width_mm": 5, "height_mm": 5},
    )


def shapes(client):
    return len(client.get("/api/design").json()["elements"])


@pytest.fixture
def held(server, monkeypatch):
    """`held(what)` stops that step of an order halfway, until `go` is set."""
    started, go = threading.Event(), threading.Event()

    def hold(what):
        real = getattr(server.projects, what)

        def step(*args, **kwargs):
            started.set()
            assert go.wait(10)
            return real(*args, **kwargs)

        monkeypatch.setattr(server.projects, what, step)
        return started, go

    yield hold
    go.set()


def beside(action):
    answer = {}
    thread = threading.Thread(target=lambda: answer.update(it=action()))
    thread.start()
    return thread, answer


@pytest.mark.parametrize(
    "order",
    ["/api/projects/Other/open", "/api/project/new", "/api/sheets/sheet-2/activate"],
)
def test_an_edit_for_what_has_gone_is_refused_and_ends_up_nowhere(
    client, server, held, order, monkeypatch
):
    rect(client)
    client.post("/api/projects/Other")
    client.post("/api/project/new")
    client.post("/api/sheets", json={"name": "Second"})
    rect(client)
    client.post("/api/projects/Mine")
    if "sheets" in order:
        started, go = threading.Event(), threading.Event()
        real = server.sheets.save_active

        def step():
            started.set()
            go.wait(10)
            real()

        monkeypatch.setattr(server.sheets, "save_active", step)
    else:
        started, go = held("_vet")
    ordering, ordered = beside(lambda: client.post(order))
    assert started.wait(5)
    editing, edited = beside(lambda: rect(client, 50))
    time.sleep(0.2)
    assert editing.is_alive(), "it did not wait"
    # And who does not touch the work does not wait for it.
    before = time.monotonic()
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/status").status_code == 200
    client.post("/api/job/stop")
    client.post("/api/job/pause")
    assert time.monotonic() - before < 1
    go.set()
    ordering.join(10)
    editing.join(10)
    assert ordered["it"].status_code == 200, ordered["it"].text
    assert edited["it"].status_code == 409
    assert edited["it"].headers["X-OpenKerf-Error"] == "project.bedChanged"
    assert "was not made" in edited["it"].json()["detail"]
    for name in ("Other", "Mine"):
        client.post(f"/api/projects/{name}/open")
        client.post("/api/sheets/sheet-1/activate")
        assert shapes(client) == 1, name


@pytest.mark.parametrize("order", ["a copy", "a file that cannot be opened"])
def test_an_edit_goes_on_when_the_same_work_is_still_there(client, server, held, order):
    rect(client)
    client.post("/api/projects/Mine")
    if order == "a copy":
        started, go = held("_copy")
        ordering, _ = beside(lambda: client.post("/api/projects/Copy"))
    else:
        (server.projects.folder / "Bad.openkerf").write_bytes(b"PK no")
        started, go = held("_vet")
        ordering, _ = beside(lambda: client.post("/api/projects/Bad/open"))
    assert started.wait(5)
    editing, edited = beside(lambda: rect(client, 50))
    time.sleep(0.2)
    go.set()
    ordering.join(10)
    editing.join(10)
    assert edited["it"].status_code == 201, edited["it"].text
    assert server.document.dirty
    client.post("/api/project/new")
    client.post(f"/api/projects/{'Copy' if order == 'a copy' else 'Mine'}/open")
    assert shapes(client) == 2


def test_an_order_waits_for_the_edit_that_is_under_way(client, server, monkeypatch):
    rect(client)
    client.post("/api/projects/Mine")
    started, go = threading.Event(), threading.Event()
    real = server.drawing.create

    def slow(*args, **kwargs):
        started.set()
        go.wait(10)
        return real(*args, **kwargs)

    monkeypatch.setattr(server.drawing, "create", slow)
    editing, edited = beside(lambda: rect(client, 50))
    assert started.wait(5)
    ordering, _ = beside(lambda: client.post("/api/project/new"))
    time.sleep(0.2)
    assert ordering.is_alive()
    go.set()
    editing.join(10)
    ordering.join(10)
    assert edited["it"].status_code == 201
    assert shapes(client) == 0
    client.post("/api/projects/Mine/open")
    assert shapes(client) == 2


def test_undo_is_alone_too(client, server, monkeypatch):
    """The engine swaps the whole tree for it; an edit in the middle of that was a 500."""
    rect(client)
    rect(client, 30)
    started, go = threading.Event(), threading.Event()
    real = server.editor.undo

    def slow(*args, **kwargs):
        started.set()
        go.wait(10)
        return real(*args, **kwargs)

    monkeypatch.setattr(server.editor, "undo", slow)
    undoing, _ = beside(lambda: client.post("/api/design/undo"))
    assert started.wait(5)
    editing, edited = beside(lambda: rect(client, 50))
    time.sleep(0.2)
    assert editing.is_alive()
    go.set()
    undoing.join(10)
    editing.join(10)
    assert edited["it"].status_code == 201, "the same work is still there"
    assert shapes(client) == 2


def test_an_edit_does_not_wait_for_ever(client, held, monkeypatch):
    monkeypatch.setattr(gate_module, "PATIENCE_SECONDS", 0.3)
    rect(client)
    client.post("/api/projects/Mine")
    started, go = held("_vet")
    ordering, _ = beside(lambda: client.post("/api/project/new"))
    assert started.wait(5)
    refused = rect(client, 50)
    assert refused.status_code == 409
    assert refused.headers["X-OpenKerf-Error"] == "project.stillBusy"
    go.set()
    ordering.join(10)
    assert rect(client).status_code == 201, "the one that gave up is not in the way"


def test_after_the_last_save_nothing_is_accepted(client, server):
    rect(client)
    server._save_the_last()
    refused = rect(client, 50)
    assert refused.headers["X-OpenKerf-Error"] == "project.stopping"
    assert client.get("/api/health").status_code == 200


def test_the_turns_are_fair_and_a_turn_that_is_called_off_is_passed_on():
    async def play():
        gate, seen = Gate(), []

        async def visit(name, kind, stay=0.01):
            await gate.enter(kind)
            seen.append(name)
            await asyncio.sleep(stay)
            gate.leave(kind)

        await gate.enter(EDIT)
        order = asyncio.create_task(visit("order", ORDER))
        await asyncio.sleep(0)
        edits = [asyncio.create_task(visit(f"edit {n}", EDIT)) for n in range(3)]
        await asyncio.sleep(0)
        assert seen == [], "an edit that came after the order goes after it"
        gate.leave(EDIT)
        await asyncio.gather(order, *edits)
        assert seen[0] == "order" and len(seen) == 4

        await gate.enter(EDIT)
        off = asyncio.create_task(visit("off", ORDER))
        await asyncio.sleep(0)
        late = asyncio.create_task(visit("late", EDIT))
        await asyncio.sleep(0)
        off.cancel()
        await asyncio.wait_for(late, 1)
        gate.leave(EDIT)
        with pytest.raises(ProjectError):
            await gate.enter(ORDER)
            await gate.enter(EDIT, patience=0.01)
        gate.leave(ORDER)
        assert not gate._alone and gate._together == 0 and not gate._queue

    asyncio.run(play())


LATE = {
    "a colour": (
        "/api/design/palette", lambda ids: {"color": "#0000ff", "ids": ids}, "drawing", "paint"
    ),
    "a stencil": (
        "/api/design/stencil",
        lambda ids: {"ids": ids, "bridge_mm": 1, "per_island": 2},
        "drawing", "make_stencil",
    ),
    "corners": (
        "/api/design/corners", lambda ids: {"ids": ids, "size_mm": 2}, "drawing", "corners"
    ),
    "an outline": (
        "/api/design/offset", lambda ids: {"ids": ids, "distance_mm": 2}, "drawing", "offset"
    ),
}


@pytest.mark.parametrize("what", LATE)
def test_a_change_that_is_only_one_by_what_it_asks_waits_too(client, server, held, what):
    path, body, _, _ = LATE[what]
    rect(client)
    client.post("/api/projects/Other")
    client.post("/api/project/new")
    ids = rect(client).json()["ids"]
    client.post("/api/projects/Mine")
    started, go = held("_vet")
    ordering, _ = beside(lambda: client.post("/api/projects/Other/open"))
    assert started.wait(5)
    changing, changed = beside(lambda: client.post(path, json=body(ids)))
    # Looking does not wait: the colour for new work, and the picture of an edit.
    before = time.monotonic()
    looked = client.post(path, json={**body([]), "preview": True} | ({} if "palette" in path else {"ids": ids}))
    assert looked.headers.get("X-OpenKerf-Error") not in ("project.bedChanged", "project.stillBusy")
    assert time.monotonic() - before < 1
    assert changing.is_alive(), "it did not wait"
    go.set()
    ordering.join(10)
    changing.join(10)
    assert changed["it"].headers["X-OpenKerf-Error"] == "project.bedChanged"


@pytest.mark.parametrize("verb", ["row", "advance", "redo", "start", "stop"])
def test_a_step_of_a_series_does_not_land_in_the_next_project(client, server, monkeypatch, verb):
    """
    The step reads the list, works, and writes it back. With another project in between
    the list of the first came to stand in the second (`row`, `start` and `stop`; a series
    that is running keeps other projects away by itself).
    """
    for name, rows in (("Other", "Xander\nYara\nZoe"), ("Mine", "Anna\nBram\nCees")):
        client.post("/api/project/new")
        sent = client.post(
            "/api/series/upload", files={"file": ("n.csv", f"name\n{rows}\n", "text/csv")}
        )
        client.post("/api/series/attach", json={"file": sent.json()["file"]})
        client.post(
            "/api/design/elements",
            json={"type": "text", "x_mm": 20, "y_mm": 20, "text": "{name}", "font_size_mm": 8},
        )
        assert client.post(f"/api/projects/{name}").status_code in (200, 201)
    if verb in ("advance", "redo", "stop"):
        assert client.post("/api/series/start", json={}).status_code == 200
    started, go = threading.Event(), threading.Event()
    real, first = server.series._write, []

    def slow(data):
        if first:
            return real(data)
        first.append(data)
        if verb == "stop":
            real(data)
        started.set()
        go.wait(10)
        return real(data)

    monkeypatch.setattr(server.series, "_write", slow)
    stepping, stepped = beside(lambda: client.post(f"/api/series/{verb}", json={"row": 1}))
    assert started.wait(5)
    ordering, ordered = beside(lambda: client.post("/api/projects/Other/open"))
    ordering.join(1)
    go.set()
    stepping.join(10)
    ordering.join(10)
    assert stepped["it"].status_code == 200, stepped["it"].text
    came = ordered["it"].status_code == 200
    assert came or verb in ("start", "advance", "redo"), ordered["it"].text
    names = [row["name"] for row in client.get("/api/series").json()["rows"]]
    assert names == (["Xander", "Yara", "Zoe"] if came else ["Anna", "Bram", "Cees"])
    assert client.get("/api/design").json()["project"]["name"] == ("Other" if came else "Mine")


def test_a_download_holds_up_nobody(client, server, held):
    rect(client)
    client.post("/api/projects/Mine")
    fetching, arrived = threading.Event(), threading.Event()

    def slow(address, timeout=None):
        fetching.set()
        arrived.wait(10)
        return b'<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"><rect width="9" height="9"/></svg>'

    server.clipart.fetch = slow
    url = {"url": "https://api.iconify.design/mdi/heart.svg"}
    inserting, inserted = beside(lambda: client.post("/api/clipart/insert", json=url))
    assert fetching.wait(5)
    before = time.monotonic()
    assert rect(client, 30).status_code == 201
    assert client.post("/api/design/undo").status_code == 200
    assert time.monotonic() - before < 2
    arrived.set()
    inserting.join(10)
    assert inserted["it"].status_code == 201, inserted["it"].text
    # And what was asked for work that has gone in the meantime comes nowhere.
    fetching.clear()
    arrived.clear()
    inserting, inserted = beside(lambda: client.post("/api/clipart/insert", json=url))
    assert fetching.wait(5)
    assert client.post("/api/project/new").status_code == 200
    arrived.set()
    inserting.join(10)
    assert inserted["it"].headers["X-OpenKerf-Error"] == "project.bedChanged"
    assert shapes(client) == 0


def test_under_pressure_every_accepted_edit_is_in_a_file(root):  # noqa: F811
    """
    Three clients draw while a fourth opens, copies, deletes and goes back. Every rectangle
    has a width of its own, so it can be looked up in the files afterwards.

    Measured before the gate, 40 seconds with four clients: 737 of 2257 accepted edits were
    in no file.
    """
    run = Process(root)
    accepted, codes, stop = [], set(), time.monotonic() + 8
    numbers, lock = iter(range(1, 10**6)), threading.Lock()

    def edit():
        while time.monotonic() < stop:
            with lock:
                n = next(numbers)
            try:
                run.ask(
                    "POST", "/api/design/elements",
                    {"type": "rect", "x_mm": 5, "y_mm": 5, "width_mm": 1 + n / 100,
                     "height_mm": 5},
                )
                accepted.append(n)
            except urllib.error.HTTPError as error:
                codes.add(error.headers["X-OpenKerf-Error"])
            time.sleep(0.01)

    def order():
        pick, turn = random.Random(4), 0
        while time.monotonic() < stop:
            turn += 1
            what = pick.choice(["open", "open", "new", "copy", "back"])
            name = run.ask("GET", "/api/design")["project"]["name"]
            if what == "new":
                run.ask("POST", "/api/project/new")
            elif what == "copy":
                run.ask("POST", f"/api/projects/Copy{turn}")
            elif what == "open":
                run.ask("POST", f"/api/projects/{pick.choice('AB')}/open")
            elif name:
                there = run.ask("GET", f"/api/projects/{name}/versions".replace(" ", "%20"))
                if there:
                    at = f"/api/projects/{name}/versions/{there[0]['id']}/restore"
                    run.ask("POST", at.replace(" ", "%20"))
            time.sleep(0.1)

    try:
        for name in "AB":
            run.rect(1)
            run.ask("POST", f"/api/projects/{name}")
            run.ask("POST", "/api/project/new")
        threads = [threading.Thread(target=t) for t in (edit, edit, edit, order)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        run.ask("POST", "/api/project/save")
    finally:
        run.end(signal.SIGKILL)
    widths = set()
    for path in (root / "projects").rglob("*.openkerf"):
        with zipfile.ZipFile(path) as bundle:
            for part in bundle.namelist():
                if part.endswith(".svg") and part != "preview.svg":
                    found = re.findall(rb'width="([\d.]+)"', bundle.read(part))
                    widths |= {round((float(w) / UNITS_PER_MM - 1) * 100) for w in found}
    assert len(accepted) > 100
    assert [n for n in accepted if n not in widths] == []
    assert codes <= {"project.bedChanged"}


# ------------------------------------------------------ Stop before the job has left
@pytest.mark.parametrize("passes", [1, 3])
def test_a_stop_while_the_plan_is_built_keeps_the_job_from_starting(
    server, client, monkeypatch, passes
):
    """Pressed during the seconds a large plan takes, it had nothing to stop yet."""
    rect(client)
    layer = client.get("/api/design").json()["operations"][0]["id"]
    client.patch(f"/api/design/operations/{layer}", json={"passes": passes})
    ran, planning, go = [], threading.Event(), threading.Event()
    real = server.commands.run

    def run(command):
        ran.append(command)
        if "blob" in command:
            planning.set()
            assert go.wait(10)
        return real(command) if command != "plan spool" else []

    monkeypatch.setattr(server.commands, "run", run)
    answers = []
    start = threading.Thread(target=lambda: answers.append(client.post("/api/job/start")))
    start.start()
    assert planning.wait(10)
    assert client.post("/api/job/stop").status_code in (200, 409)
    go.set()
    start.join(10)
    assert answers[0].status_code == 409
    assert answers[0].headers["X-OpenKerf-Error"] == "job.stoppedBeforeStart"
    assert "plan spool" not in ran
    # And an earlier Stop does not stand in the way of the next one.
    assert client.post("/api/job/start").status_code == 200
    assert ran[-1] == "plan spool"


@pytest.mark.parametrize("what, passed", [("job", {EDIT, UNDO, ORDER}), ("run", {EDIT, UNDO})])
def test_who_may_go_on_while_a_burn_is_worked_out(what, passed):
    """Nobody before the drawing is copied; after it whoever the burn has no say over."""

    async def play():
        for kind in (EDIT, STEP, UNDO, ORDER, BURN):
            gate = Gate()
            await gate.enter(BURN)
            early = asyncio.create_task(gate.enter(kind))
            step = asyncio.create_task(gate.enter(STEP))
            await asyncio.sleep(0.01)
            assert not early.done(), kind
            gate.copied(what)
            await asyncio.sleep(0.01)
            assert early.done() == (kind in passed), kind
            assert not step.done()
            if early.done():
                # And one that comes later passes the step that is waiting.
                gate.leave(kind)
                await asyncio.wait_for(gate.enter(EDIT), 1)
                gate.leave(EDIT)
            gate.leave(BURN)
            await asyncio.wait_for(early, 1)
            if kind not in passed:
                gate.leave(kind)
            await asyncio.wait_for(step, 1)
            gate.leave(STEP)
            assert not gate._alone and not gate._burn and not gate._together

    asyncio.run(play())


def test_a_stop_while_a_start_waits_for_its_turn_keeps_it_from_starting(
    server, client, monkeypatch
):
    rect(client)
    ran = []
    real = server.commands.run
    monkeypatch.setattr(server.commands, "run", lambda c: ran.append(c) or real(c))
    gate = server.document.gate
    gate._take(ORDER)  # an order is under way
    answers = []
    start = threading.Thread(target=lambda: answers.append(client.post("/api/job/start")))
    start.start()
    until = time.monotonic() + 5
    while not gate._queue and time.monotonic() < until:
        time.sleep(0.01)
    assert gate._queue
    client.post("/api/job/stop")
    gate.leave(ORDER)
    start.join(10)
    assert answers[0].headers["X-OpenKerf-Error"] == "job.stoppedBeforeStart"
    assert "plan spool" not in ran
