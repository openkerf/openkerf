"""
What the check before burning promises, held against what the burn does.

A start with work outside the bed went out: the panel said so in red under the drawing, and
"Start now" stayed on. And one job had three times: 418 s on the start button, 438 s in the
cut plan it was counted against and 587 s in the cut-path window. No job here reaches a
machine: the kernel fixture has the dummy device.
"""

import time

import pytest
from fastapi.testclient import TestClient

from openkerf_api.server import ApiServer
from openkerf_api.tiling import Alignment


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "trust.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def a_rect(client, x, y=20.0, w=50.0, h=50.0):
    answer = client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": x, "y_mm": y, "width_mm": w, "height_mm": h},
    )
    return answer.json()["ids"][0]


def outside(client):
    return client.get("/api/job/layers").json()["bounds"]["outside_bed_ids"]


def bed(server):
    return server.drawing.bed_mm()


def spy(server, monkeypatch):
    sent = []
    monkeypatch.setattr(
        server.commands, "start_job", lambda name=None, mutators=(): sent.append(name) or []
    )
    return sent


def test_a_start_with_work_outside_the_bed_is_refused(client, server, monkeypatch):
    sent = spy(server, monkeypatch)
    width, height = bed(server)
    a_rect(client, width - 20)

    answer = client.post("/api/job/start")

    assert answer.status_code == 409, answer.text
    assert answer.headers["X-OpenKerf-Error"] == "job.outsideBed"
    assert f"{width:.0f} × {height:.0f} mm" in answer.json()["detail"]
    assert sent == []


def test_work_on_the_bed_starts(client, server, monkeypatch):
    sent = spy(server, monkeypatch)
    a_rect(client, 20)
    assert client.post("/api/job/start").status_code == 200
    assert len(sent) == 1


def test_a_shape_that_does_not_burn_may_lie_beside_the_bed(client, server, monkeypatch):
    """Parking a spare part beside the bed is a way of working, not a mistake."""
    sent = spy(server, monkeypatch)
    width, _ = bed(server)
    a_rect(client, 20)
    parked = a_rect(client, width + 50)
    assert outside(client) == [parked]

    layer = next(
        e["operation_ids"][0]
        for e in client.get("/api/design").json()["elements"]
        if e["id"] == parked
    )
    gone = client.post("/api/design/unassign", json={"ids": [parked], "operation_id": layer})
    assert gone.status_code == 200, gone.text

    assert outside(client) == []
    assert client.post("/api/job/start").status_code == 200
    assert len(sent) == 1


def test_the_zero_point_counts(client, server, monkeypatch):
    spy(server, monkeypatch)
    width, _ = bed(server)
    a_rect(client, 20)
    monkeypatch.setattr(server.motion, "origin", lambda: {"x_mm": width - 40, "y_mm": 0})
    monkeypatch.setattr(server.drawing, "origin", lambda: {"x_mm": width - 40, "y_mm": 0})
    assert client.post("/api/job/start").status_code == 409


def test_a_file_for_the_memory_is_judged_without_the_zero_point(server, client, monkeypatch):
    """It is made of the drawing as it stands (`RuidaUpload._upload`)."""
    width, _ = bed(server)
    a_rect(client, 20)
    monkeypatch.setattr(server.drawing, "origin", lambda: {"x_mm": width - 40, "y_mm": 0})
    assert server.drawing.bounds_report()["outside_bed"] == 1
    assert server.drawing.bounds_report(placed=False)["outside_bed"] == 0
    a_rect(client, width + 5)
    answer = client.post("/api/machine/upload", json={"name": "PROEF"})
    assert answer.headers["X-OpenKerf-Error"] == "job.outsideBed"


def test_a_measured_sheet_counts_where_it_lies(client, server):
    """With print and cut the pose decides, and neither the drawing nor the zero point."""
    width, _ = bed(server)
    shape = a_rect(client, width + 10)
    assert outside(client) == [shape]
    server.drawing.pose = lambda: Alignment(0.0, -200.0, 0.0, 0.0)
    assert outside(client) == []
    server.drawing.pose = lambda: Alignment(0.0, 200.0, 0.0, 0.0)
    assert outside(client) == [shape]


def test_a_turned_circle_is_measured_by_its_line(client, server):
    """The turned box of a circle sticks out where the circle does not."""
    width, _ = bed(server)
    r = 50.0
    circle = client.post(
        "/api/design/elements",
        json={"type": "circle", "cx_mm": width - r, "cy_mm": 60.0, "r_mm": r},
    )
    assert circle.status_code == 201, circle.text
    # Turned 3 degrees about 0,0 and shifted back so that the middle stays where it was.
    import cmath
    import math

    middle = complex(width - r, 60.0)
    back = middle - middle * cmath.exp(1j * math.radians(3))
    server.drawing.pose = lambda: Alignment(3.0, back.real, back.imag, 0.0)
    assert outside(client) == []


def test_round_a_rotary_only_x_has_an_end(client, server, monkeypatch):
    _, height = bed(server)
    a_rect(client, 20, y=height + 20)
    assert len(outside(client)) == 1
    settings = server.rotary.settings()
    monkeypatch.setattr(server.rotary, "settings", lambda: {**settings, "active": True})
    assert outside(client) == []


def test_a_sheet_larger_than_the_bed_is_sent_to_the_tiles(client, server, monkeypatch):
    sent = spy(server, monkeypatch)
    width, _ = bed(server)
    sheet = client.get("/api/sheets").json()["sheets"][0]
    changed = client.patch(
        f"/api/sheets/{sheet['id']}", json={"width_mm": width * 1.8, "height_mm": 200}
    )
    assert changed.status_code == 200, changed.text
    a_rect(client, 20, w=width * 1.5)

    answer = client.post("/api/job/start")

    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "job.sheetNeedsTiles"
    assert sent == []


def settled(client):
    until = time.monotonic() + 30
    while time.monotonic() < until:
        answer = client.get("/api/job/estimate?settle=1").json()
        if not answer["settling"]:
            return answer
        time.sleep(0.02)
    raise AssertionError("the plan never came")


def test_the_window_and_the_plan_name_one_time(client):
    """
    The button, the cut-path window and the plan a job counts against: one time.

    With a filled area in it, because there the window was furthest off: it added 0.119 s
    for every line of a raster and took 9 % off every speed.
    """
    for operation in client.get("/api/design").json()["operations"]:
        client.delete(f"/api/design/operations/{operation['id']}")
    line, area = a_rect(client, 10), a_rect(client, 100, w=20, h=10)
    client.post("/api/design/fill", json={"ids": [area], "color": "#000000"})
    for operation in client.get("/api/design").json()["operations"]:
        client.delete(f"/api/design/operations/{operation['id']}")
    for kind, shape in (("raster", area), ("cut", line)):
        layer = client.post("/api/design/operations", json={"type": kind}).json()["id"]
        client.post("/api/design/assign", json={"ids": [shape], "operation_id": layer})

    button = settled(client)
    window = client.get("/api/job/path").json()
    plan = client.get("/api/job/estimate?exact=1").json()

    assert button["method"] == "plan"
    assert any(step["k"] == "raster" for step in window["steps"])
    assert window["seconds"] == pytest.approx(plan["seconds"], abs=0.1)
    assert button["seconds"] == pytest.approx(plan["seconds"], abs=0.1)
    assert button["seconds_total"] == button["seconds"]


def test_the_first_answer_does_not_wait_for_the_plan(client):
    a_rect(client, 10)
    first = client.get("/api/job/estimate?settle=1").json()
    assert first["seconds"] > 0
    assert first["method"] == ("geometry" if first["settling"] else "plan")
    # Nobody who does not ask gets a plan built.
    assert client.get("/api/job/estimate").json()["settling"] is False


@pytest.mark.parametrize("kind", ["cut", "raster", "hatch", "wobble"])
def test_the_preview_leaves_the_drawing_where_it_is(client, server, kind):
    """
    The preview with a zero point is the drawing moved by hand, without moving it.

    It moved the drawing itself while it built. The Burn tab has it built after every edit,
    and with a zero point of 50 mm an x set to 10 mm meanwhile ended at -40 mm (six of six
    times, 900 squares); a start in that time was refused for work that fits.
    """
    shape = a_rect(client, 10)
    for operation in client.get("/api/design").json()["operations"]:
        client.delete(f"/api/design/operations/{operation['id']}")
    effect = kind in ("hatch", "wobble")
    layer = client.post(
        "/api/design/operations", json={"type": "engrave" if effect else kind}
    ).json()["id"]
    client.post("/api/design/assign", json={"ids": [shape], "operation_id": layer})
    if effect:
        made = client.post("/api/design/effect", json={"ids": [shape], "effect": kind})
        assert made.status_code in (200, 201), made.text
    seen = []

    def harvest(plan):
        seen.append(server.drawing.bounds_report()["work"]["x_mm"])
        return server.cutpath.harvest(plan)

    origin = {"x_mm": 50.0, "y_mm": 30.0}
    shift = server.drawing.shift_in_plan(origin)
    ours = server.commands.preview_plan(harvest, shift)
    plain = server.commands.preview_plan(server.cutpath.harvest)
    server.kernel.elements.set_emphasis(list(server.kernel.elements.elems()))
    server.kernel.console("translate 50mm 30mm\n")
    start = server.commands.preview_plan(server.cutpath.harvest)

    assert seen == [pytest.approx(10, abs=0.1)]
    places = lambda answer: [(s["x0"], s["y0"], s["t2"]) for s in answer["steps"]]  # noqa: E731
    assert places(ours) == [pytest.approx(p, abs=0.05) for p in places(start)]
    assert ours["steps"][0]["x0"] == pytest.approx(plain["steps"][0]["x0"] + 50, abs=0.1)
