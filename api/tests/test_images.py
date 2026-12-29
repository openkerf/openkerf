"""Images: visible on the canvas, and adjustable."""

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from openkerf_api.design import DesignReader
from openkerf_api.edits import DesignError
from openkerf_api.images import Images
from openkerf_api.server import ApiServer


@pytest.fixture
def client(kernel, tmp_path):
    with TestClient(ApiServer(kernel, library_path=tmp_path / "i.db").build_app()) as c:
        yield c


@pytest.fixture
def images(kernel):
    return Images(kernel)


def a_png(size=(120, 80)):
    """
    Not a flat colour but a shape with light and dark: on an even image contrast
    changes nothing, and then you are testing nothing.
    """
    from PIL import ImageDraw

    image = Image.new("RGB", size, (210, 210, 210))
    ImageDraw.Draw(image).ellipse((15, 10, 95, 65), fill=(40, 40, 40))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


@pytest.fixture
def loaded(client):
    client.post("/api/job/load", files={"file": ("foto.png", a_png(), "image/png")})
    elements = client.get("/api/design").json()["elements"]
    return next(e for e in elements if e["type"] == "elem image")


def test_an_image_appears_in_the_snapshot(loaded):
    """
    An image node has no as_geometry, so a path-only snapshot dropped it and it
    was invisible on the canvas.
    """
    assert loaded["image"] is not None
    assert loaded["image"]["width_mm"] > 0
    assert loaded["image"]["pixels"] == [120, 80]


def test_the_pixels_can_be_fetched(client, loaded):
    response = client.get(f"/api/design/elements/{loaded['id']}/image.png")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert Image.open(io.BytesIO(response.content)).size == (120, 80)


def test_the_pixels_are_as_long_as_the_answer_says(client, loaded):
    """
    The length the answer reports has to be the length it delivers.

    This went through one fixed file per element. If the canvas asked for the same
    picture twice at once — and it does, because every refresh hangs a new `?v=`
    number on it — then one request rewrote the file while the other was sending
    it. Uvicorn then fell over with `Too little data for declared Content-Length`,
    in the user's log.
    """
    response = client.get(f"/api/design/elements/{loaded['id']}/image.png")

    assert int(response.headers["content-length"]) == len(response.content)


def test_asking_a_rectangle_for_pixels_is_refused(client):
    created = client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": 10, "y_mm": 10, "width_mm": 10, "height_mm": 10},
    ).json()

    response = client.get(f"/api/design/elements/{created['ids'][0]}/image.png")

    assert response.status_code == 409


def test_dpi_can_be_set(client, loaded):
    response = client.post(
        f"/api/design/elements/{loaded['id']}/image", json={"dpi": 300}
    )

    assert response.status_code == 200
    element = next(
        e
        for e in client.get("/api/design").json()["elements"]
        if e["id"] == loaded["id"]
    )
    assert element["image"]["dpi"] == 300


def test_absurd_dpi_is_refused(client, loaded):
    for bad in (0, 5, 9999, "veel"):
        response = client.post(
            f"/api/design/elements/{loaded['id']}/image", json={"dpi": bad}
        )
        assert response.status_code == 409, bad


def test_an_image_can_be_moved_like_anything_else(kernel, client, loaded):
    before = loaded["image"]["x_mm"]

    client.post("/api/design/move", json={"ids": [loaded["id"]], "dx_mm": 10, "dy_mm": 0})

    element = next(
        e
        for e in client.get("/api/design").json()["elements"]
        if e["id"] == loaded["id"]
    )
    assert element["image"]["x_mm"] == pytest.approx(before + 10, abs=0.1)


def a_shape_png():
    from PIL import ImageDraw

    image = Image.new("L", (120, 90), 255)
    ImageDraw.Draw(image).ellipse((20, 15, 100, 75), fill=0)
    buffer = io.BytesIO()
    image.convert("RGB").save(buffer, "PNG")
    return buffer.getvalue()


def test_an_unknown_tracer_says_which_ones_there_are(client, images):
    """
    potrace needs an external library, so which tracers exist is a question — and the
    answer reaches the user through the refusal, not through a route of its own.

    `GET /api/design/vectorisers` used to be that route and had no caller anywhere: the
    app sends `vectrace` and nothing else, so nobody could pick potrace even where it
    was installed. The route is gone; what mattered about it is this sentence.
    """
    assert "vectrace" in images.vectorisers()

    client.post("/api/job/load", files={"file": ("t.png", a_png(), "image/png")})
    image = next(
        e for e in client.get("/api/design").json()["elements"] if e["type"] == "elem image"
    )
    response = client.post(
        f"/api/design/elements/{image['id']}/vectorise", json={"method": "kwast"}
    )

    assert response.status_code == 409
    assert "not available" in response.json()["detail"]
    assert "vectrace" in response.json()["detail"]


def test_vectorising_turns_pixels_into_paths(client):
    client.post("/api/job/load", files={"file": ("tekening.png", a_shape_png(), "image/png")})
    image = next(
        e for e in client.get("/api/design").json()["elements"] if e["type"] == "elem image"
    )

    response = client.post(f"/api/design/elements/{image['id']}/vectorise", json={})

    assert response.status_code == 200
    assert response.json()["ids"], "vectoriseren leverde geen pad op"
    paths = [
        e for e in client.get("/api/design").json()["elements"] if e["type"] == "elem path"
    ]
    assert len(paths) == 1
    assert paths[0]["path"]


def test_unknown_vectoriser_is_refused(client, loaded):
    response = client.post(
        f"/api/design/elements/{loaded['id']}/vectorise", json={"method": "magie"}
    )
    assert response.status_code == 409


def test_cropping_shrinks_the_pixels(client, loaded):
    """Cutting half away really has to save half the pixels."""
    box = loaded["image"]

    response = client.post(
        f"/api/design/elements/{loaded['id']}/crop",
        json={
            "x_mm": box["x_mm"],
            "y_mm": box["y_mm"],
            "width_mm": box["width_mm"] / 2,
            "height_mm": box["height_mm"],
        },
    )

    assert response.status_code == 200
    png = client.get(f"/api/design/elements/{loaded['id']}/image.png").content
    assert Image.open(io.BytesIO(png)).size == (60, 80)


def test_a_crop_outside_the_image_is_refused(client, loaded):
    response = client.post(
        f"/api/design/elements/{loaded['id']}/crop",
        json={"x_mm": 5000, "y_mm": 5000, "width_mm": 10, "height_mm": 10},
    )
    assert response.status_code == 409


def test_a_crop_without_size_is_refused(client, loaded):
    response = client.post(
        f"/api/design/elements/{loaded['id']}/crop",
        json={"x_mm": 0, "y_mm": 0, "width_mm": 0, "height_mm": 10},
    )
    assert response.status_code == 409


# ------------------------------------------------------- niet-destructief

def enabled(client, element_id):
    state = client.get(f"/api/design/elements/{element_id}/image").json()
    return {a["name"] for a in state["adjustments"] if a["enabled"]}


def pixels(client, element_id):
    return client.get(f"/api/design/elements/{element_id}/image.png").content


def test_the_panel_can_see_what_is_switched_on(client, loaded):
    """
    Without this list you saw only buttons and had to remember what you had
    pressed.
    """
    state = client.get(f"/api/design/elements/{loaded['id']}/image").json()

    assert {a["name"] for a in state["adjustments"]} >= {
        "contrast",
        "gamma",
        "dither",
        "halftone",
        "tone",
    }
    assert all(a["enabled"] is False for a in state["adjustments"])
    assert state["adjustments"][0]["ranges"]


def test_an_adjustment_switches_on_and_off(client, loaded):
    before = pixels(client, loaded["id"])

    client.post(
        f"/api/design/elements/{loaded['id']}/image",
        json={"adjustment": "contrast", "enabled": True, "values": {"contrast": 60}},
    )
    changed = pixels(client, loaded["id"])
    assert changed != before
    assert enabled(client, loaded["id"]) == {"contrast"}

    client.post(
        f"/api/design/elements/{loaded['id']}/image",
        json={"adjustment": "contrast", "enabled": False},
    )
    assert pixels(client, loaded["id"]) == before
    assert enabled(client, loaded["id"]) == set()


def test_clicking_the_same_thing_twice_changes_nothing_more(client, loaded):
    """
    This went wrong: every click worked on the result of the previous one, so
    after a few times the image was burned away.
    """
    body = {"adjustment": "contrast", "enabled": True, "values": {"contrast": 60}}

    client.post(f"/api/design/elements/{loaded['id']}/image", json=body)
    once = pixels(client, loaded["id"])
    client.post(f"/api/design/elements/{loaded['id']}/image", json=body)
    twice = pixels(client, loaded["id"])

    assert once == twice


def test_everything_can_be_wiped_back_to_the_original(client, loaded):
    before = pixels(client, loaded["id"])
    for name in ("contrast", "tone", "edge_enhance"):
        client.post(
            f"/api/design/elements/{loaded['id']}/image",
            json={"adjustment": name, "enabled": True},
        )
    assert pixels(client, loaded["id"]) != before

    client.post(f"/api/design/elements/{loaded['id']}/image", json={"clear": True})

    assert pixels(client, loaded["id"]) == before
    assert enabled(client, loaded["id"]) == set()


def test_values_outside_their_range_are_refused(client, loaded):
    for values in ({"contrast": 500}, {"brightness": -900}):
        response = client.post(
            f"/api/design/elements/{loaded['id']}/image",
            json={"adjustment": "contrast", "enabled": True, "values": values},
        )
        assert response.status_code == 409, values


def test_an_unknown_adjustment_is_refused(client, loaded):
    response = client.post(
        f"/api/design/elements/{loaded['id']}/image",
        json={"adjustment": "sepia", "enabled": True},
    )
    assert response.status_code == 409


def test_a_setting_that_does_not_belong_is_refused(client, loaded):
    response = client.post(
        f"/api/design/elements/{loaded['id']}/image",
        json={"adjustment": "gamma", "enabled": True, "values": {"contrast": 10}},
    )
    assert response.status_code == 409


def test_an_unknown_dither_type_is_refused(client, loaded):
    response = client.post(
        f"/api/design/elements/{loaded['id']}/image",
        json={"adjustment": "dither", "enabled": True, "values": {"type": "handmatig"}},
    )
    assert response.status_code == 409


def test_cropping_can_be_undone(client, loaded):
    """Cropping goes into the recipe too, so the original stays."""
    box = loaded["image"]
    before = pixels(client, loaded["id"])

    client.post(
        f"/api/design/elements/{loaded['id']}/crop",
        json={
            "x_mm": box["x_mm"],
            "y_mm": box["y_mm"],
            "width_mm": box["width_mm"] / 2,
            "height_mm": box["height_mm"],
        },
    )
    assert pixels(client, loaded["id"]) != before

    client.delete(f"/api/design/elements/{loaded['id']}/crop")

    assert pixels(client, loaded["id"]) == before
