"""Work drawn beside a file does not get a colour that looks like a layer of that file."""

import pytest
from fastapi.testclient import TestClient

from openkerf_api.palette import LOOKS_THE_SAME, colour_distance

SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="50mm" viewBox="0 0 100 50">
<rect x="5" y="5" width="60" height="30" fill="none" stroke="#ff0000" stroke-width="0.1"/></svg>"""
RED = "#e5484d"


@pytest.fixture
def client(kernel):
    from openkerf_api.server import ApiServer

    with TestClient(ApiServer(kernel).build_app()) as client:
        yield client


def draw(client):
    client.get("/api/design/palette")  # as every page does
    made = client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": 100, "y_mm": 100, "width_mm": 20, "height_mm": 20},
    ).json()
    design = client.get("/api/design").json()
    return next(e for e in design["elements"] if e["id"] in made["ids"])["stroke"][:7].lower()


def test_a_rectangle_beside_a_red_line_from_a_file_is_not_red(client):
    """Before: #ff0000 cut and our #e5484d engraved, 0.069 apart and the same on the bed."""
    assert colour_distance("#ff0000", RED) < LOOKS_THE_SAME
    client.post("/api/job/load", files={"file": ("cut.svg", SVG)})
    drawn = draw(client)
    assert colour_distance("#ff0000", drawn) >= LOOKS_THE_SAME
    # And it stays there: the second one goes with the first.
    assert draw(client) == drawn


def test_neither_is_what_the_pen_draws(client):
    client.get("/api/design/palette")
    client.post("/api/job/load", files={"file": ("cut.svg", SVG)})
    assert client.post("/api/design/path", json={"points": [[100, 100], [150, 100]]}).status_code == 201
    design = client.get("/api/design").json()
    assert RED not in [str(e["stroke"])[:7].lower() for e in design["elements"]]


def test_a_colour_somebody_takes_themselves_stays(client):
    client.post("/api/job/load", files={"file": ("cut.svg", SVG)})
    client.post("/api/design/palette", json={"color": RED})
    assert draw(client) == RED


def test_without_a_file_it_is_the_first_colour(client):
    assert draw(client) == draw(client) == RED
