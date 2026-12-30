"""
The one time of a job, with the turns of a raster in it.

Measured on the KH-5030 on 11 October 2026: a filled 20 × 10 mm at 150 mm/s took 77 s. The
estimate said 54 to 57 s, because the engine counts the lines and not the turns between them.
"""

import pytest
from fastapi.testclient import TestClient

from openkerf_api import commands
from openkerf_api.server import ApiServer


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "t.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def a_filled_area(kernel, dpi=1000, passes=1, bidirectional=True, speed=150, width=20):
    kernel.elements.clear_all()
    kernel.console("operation* delete\n")
    kernel.console(f"rect 20mm 20mm {width}mm 10mm fill black stroke none\n")
    kernel.console("op raster\n")
    for op in list(kernel.elements.ops()):
        if op.type != "op raster":
            op.remove_node()
    [layer] = [op for op in kernel.elements.ops() if op.type == "op raster"]
    for child in list(layer.children):
        child.remove_node()
    layer.speed, layer.power, layer.dpi = speed, 150, dpi
    layer.bidirectional, layer.passes, layer.passes_custom = bidirectional, passes, True
    layer.add_reference(next(iter(kernel.elements.elems())))
    return layer


def seconds(client, exact=True):
    answer = client.get("/api/job/estimate", params={"exact": exact})
    assert answer.status_code == 200, answer.text
    return answer.json()["seconds"]


@pytest.mark.parametrize("dpi, passes", [(1000, 1), (500, 2)])
def test_the_burn_that_was_timed_is_estimated_right(client, kernel, dpi, passes):
    """Which of the two it was nobody wrote down; the file fits both, and so does the time."""
    a_filled_area(kernel, dpi, passes)
    assert seconds(client) == pytest.approx(77, abs=2)


@pytest.mark.parametrize("how", [
    {}, {"dpi": 254}, {"passes": 3}, {"bidirectional": False}, {"speed": 400}, {"width": 90},
])
def test_the_quick_time_and_the_plan_agree(client, kernel, how):
    a_filled_area(kernel, **how)
    assert seconds(client, exact=False) == pytest.approx(seconds(client), rel=0.04)


def test_faster_is_not_as_much_faster_as_it_looks(client, kernel):
    """Twice the speed is half the time on the lines, and twice the time at their ends."""
    a_filled_area(kernel, speed=150)
    slow = seconds(client)
    a_filled_area(kernel, speed=300)
    assert seconds(client) > slow * 0.6


def test_a_cut_takes_what_it_took(client, kernel):
    kernel.elements.clear_all()
    kernel.console("operation* delete\n")
    kernel.console("rect 20mm 20mm 40mm 30mm\nop cut\nelement* classify\n")
    [layer] = [op for op in kernel.elements.ops() if op.children]
    layer.speed = 20
    assert seconds(client) == pytest.approx(140 / 20, abs=0.1)


def test_a_mirror_does_not_brake(kernel):
    class Galvo:
        registered_path = "provider/device/balor"

    assert commands.turning_seconds(1000, 400, Galvo()) == 0
    assert commands.turning_seconds(1000, 400) > 0


def test_the_window_shows_the_same_time(client, kernel, server):
    a_filled_area(kernel)
    path = server.commands.preview_plan(server.cutpath.harvest, [])
    assert path["seconds"] == pytest.approx(seconds(client), abs=0.1)
