"""What the burn screen draws: the plan of the job itself, kept at the start."""

import base64
import io
import time

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from openkerf_api import commands, cutpath
from openkerf_api.server import ApiServer
from test_cutpath import a_layer, a_rect, wipe_layers
from test_job_time import a_filled_area


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "t.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def a_plan(server):
    return server.commands.preview_plan(server.cutpath.of_a_burn)


def a_square(client):
    shape = a_rect(client)
    wipe_layers(client)
    layer = a_layer(client)
    client.post("/api/design/assign", json={"ids": [shape], "operation_id": layer})


def test_nothing_before_the_first_start(client):
    assert client.get("/api/job/burning").json() == {"state": "none"}
    assert client.get("/api/status").json()["burn"] is None


def test_a_start_keeps_what_it_burns(client, server, kernel):
    """On the spooler's road, and the status names the same burn."""
    a_square(client)
    server.commands.start_job("One")
    path = client.get("/api/job/burning").json()
    assert path["state"] == "ready" and path["steps"]
    assert client.get("/api/status").json()["burn"] == path["id"]
    assert path["steps"][-1]["t2"] == pytest.approx(path["seconds"], abs=0.02)


def test_each_job_in_the_queue_keeps_its_own_picture(client, server, kernel, monkeypatch):
    """A second job took the picture of the one that was burning."""
    a_square(client)
    queue = []
    monkeypatch.setattr(type(kernel.device.spooler), "queue", property(lambda self: list(queue)))
    monkeypatch.setattr(server.commands, "_name_job", lambda *a: None)
    ran = server.commands.run

    def run(line):
        if line != commands.PLAN_SPOOL:
            return ran(line)
        queue.append(object())
        return []

    monkeypatch.setattr(server.commands, "run", run)
    burning = lambda: client.get("/api/job/burning").json().get("id")  # noqa: E731
    server.commands.start_job("One")
    one = burning()
    server.commands.start_job("Two")
    assert one and burning() == one
    queue.pop(0)
    two = burning()
    assert two and two != one
    # Moving the head goes through the same queue and burns nothing.
    queue[:] = [object()]
    assert burning() is None
    queue.clear()
    assert burning() == two


def test_the_picture_says_which_drawing_it_is_of(client, server):
    """The bed shows the progress on that drawing only, and not on what it became."""
    a_square(client)
    server.commands.start_job("One")
    work = lambda: client.get("/api/design").json()["work"]  # noqa: E731
    assert client.get("/api/job/burning").json()["work"] == work()
    a_square(client)
    assert client.get("/api/job/burning").json()["work"] != work()


def test_the_picture_belongs_to_the_machine_it_burns_on(client, server, kernel, monkeypatch):
    a_square(client)
    server.commands.start_job("One")
    monkeypatch.setattr(type(kernel.device.spooler), "queue", property(lambda self: []))
    assert server.commands.burning() is not None
    monkeypatch.setattr(server.commands, "_burn_on", object())
    assert server.commands.burning() is None


def test_a_picture_that_fails_never_costs_a_start(client, server, kernel):
    a_square(client)

    def broken(plan):
        raise ValueError("no")

    server.commands.path_of = broken
    server.commands.start_job("One")
    assert client.get("/api/job/burning").json() == {"state": "none"}


def test_a_large_plan_is_counted_and_not_drawn(client, server, monkeypatch):
    a_square(client)
    monkeypatch.setattr(cutpath, "STEP_LIMIT", 3)
    path = a_plan(server)
    assert path["state"] == "limited" and not path.get("steps")


def test_a_raster_comes_with_its_picture_the_right_way_round(server, kernel):
    """A black box left and a white one right: only the left side burns."""
    a_filled_area(kernel, dpi=254)
    [layer] = kernel.elements.ops()
    kernel.console("rect 60mm 20mm 20mm 10mm fill white stroke none\n")
    layer.add_reference(list(kernel.elements.elems())[-1])
    rasters = [s for s in a_plan(server)["steps"] if s["k"] == "raster"]
    assert rasters and all("mirrored" not in s for s in rasters)
    step = rasters[0]
    picture = Image.open(io.BytesIO(base64.b64decode(step["img"].split(",")[1])))
    assert max(picture.size) <= cutpath.PICTURE_PIXELS
    alpha = picture.getchannel("A")
    left = alpha.crop((0, 0, alpha.width // 6, alpha.height)).resize((1, 1)).getpixel((0, 0))
    assert left > 200
    # The preview before a burn shows the same picture.
    seen = [s for s in server.commands.preview_plan(server.cutpath.harvest)["steps"] if s["k"] == "raster"]
    assert [s["img"] for s in seen] == [s["img"] for s in rasters]


def test_it_costs_a_start_next_to_nothing(server, kernel):
    """12,800 lines in 0.04 s. With the lengths the cut-path window shows it was 8.4 s."""
    from meerk40t.core.cutcode.cutcode import CutCode
    from meerk40t.core.cutcode.linecut import LineCut
    from meerk40t.svgelements import Point
    from types import SimpleNamespace

    settings = {"speed": 10, "power": 500, "native_mm": 39.37}
    code = CutCode([LineCut(Point(i % 500, i // 500), Point(i % 500 + 1, i // 500), settings=settings)
                    for i in range(12800)])
    started = time.monotonic()
    path = server.cutpath.of_a_burn(SimpleNamespace(plan=[code]))
    took = time.monotonic() - started
    assert path["steps_total"] == 12800 and took < 2
