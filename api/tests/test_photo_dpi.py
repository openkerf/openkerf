"""The DPI of a photo: what stands on the screen is what burns."""

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from openkerf_api.server import ApiServer


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "s.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        made = c.post("/api/machines", json={"info": "ruida-beta", "label": "Ruby"}).json()
        c.post(f"/api/machines/{made['path']}/activate")
        c.post("/api/project/new", json={})
        yield c


def ok(answer):
    assert answer.status_code < 300, answer.text
    return answer.json()


def photo(client, name="a.png", dpi=96):
    """A picture of 200 lines: 52.9 mm at 96 dpi."""
    picture = Image.new("L", (200, 200))
    picture.putdata([(x * 7 + y * 3) % 256 for y in range(200) for x in range(200)])
    out = io.BytesIO()
    picture.save(out, "PNG", dpi=(dpi, dpi))
    ok(client.post("/api/job/load", files={"file": (name, out.getvalue(), "image/png")}))


def the_layer(client):
    [layer] = [o for o in ok(client.get("/api/design"))["operations"] if o["element_ids"]]
    return layer


def photos(client):
    return [e["image"]["dpi"] for e in ok(client.get("/api/design"))["elements"]]


def lines(server):
    """How many lines the plan holds: what the machine gets."""
    seconds, plan = server.drawing._plan_estimate(), server.drawing._geometry_estimate()
    return seconds[0], plan[0]


def tested_on_the_sheet(client):
    """A material whose area setting was made at 0.1 mm between the lines: 254 dpi."""
    machine = ok(client.get("/api/library/active-machine"))["id"]
    material = ok(client.post("/api/library/materials", json={"name": "Oak"}))["id"]
    ok(client.post("/api/library/presets", json={
        "material_id": material, "machine_id": machine, "operation": "graveren-raster",
        "thickness_mm": 3, "speed_mm_s": 300, "power_percent": 30, "passes": 1,
        "interval_mm": 0.1}))
    sheet = ok(client.get("/api/sheets"))["active"]
    ok(client.patch(f"/api/sheets/{sheet}", json={"material_id": material, "thickness_mm": 3}))


def test_the_layer_says_what_the_photo_burns_at(client, server):
    photo(client)
    assert (the_layer(client)["dpi"], photos(client)) == (96, [96])
    exact, quick = lines(server)
    # The estimate counted 1042 lines, of the 500 dpi the layer happened to have.
    assert quick == pytest.approx(exact, rel=0.05)


def test_the_line_spacing_of_the_material_burns(client, server):
    photo(client)
    coarse, _ = lines(server)
    ok(client.post("/api/project/new", json={"discard": True}))
    tested_on_the_sheet(client)
    photo(client)
    assert (the_layer(client)["speed"], the_layer(client)["dpi"], photos(client)) == (300, 254, [254])
    exact, quick = lines(server)
    assert quick == pytest.approx(exact, rel=0.05)
    # 529 lines and not 200, at twice the speed of the engine's own layer.
    assert exact > coarse
    assert ok(client.post("/api/design/use-material"))["already"] == [the_layer(client)["id"]]


def test_the_number_set_last_burns_on_the_layer_or_on_the_photo(client, server):
    photo(client)
    layer = the_layer(client)["id"]
    ok(client.patch(f"/api/design/operations/{layer}", json={"dpi": 300}))
    assert (the_layer(client)["dpi"], photos(client)) == (300, [300])
    many, _ = lines(server)
    [element] = ok(client.get("/api/design"))["elements"]
    ok(client.post(f"/api/design/elements/{element['id']}/image", json={"dpi": 150}))
    assert (the_layer(client)["dpi"], photos(client)) == (150, [150])
    assert ok(client.get(f"/api/design/elements/{element['id']}/image"))["dpi"] == 150
    few, quick = lines(server)
    assert few == pytest.approx(many / 2, rel=0.05) and quick == pytest.approx(few, rel=0.05)
    ok(client.post("/api/design/undo"))
    assert (the_layer(client)["dpi"], photos(client)) == (300, [300])


def test_one_photo_changes_and_the_other_keeps_its_own(client, server):
    photo(client)
    photo(client, "b.png")
    layer = the_layer(client)
    assert len(layer["element_ids"]) == 2
    ok(client.patch(f"/api/design/operations/{layer['id']}", json={"dpi": 300}))
    first = layer["element_ids"][0]
    ok(client.post(f"/api/design/elements/{first}/image", json={"dpi": 100}))
    assert sorted(photos(client)) == [100, 300]
    # No one number for the layer: it says none rather than a wrong one.
    assert the_layer(client)["dpi"] is None
    exact, quick = lines(server)
    assert quick == pytest.approx(exact, rel=0.05)


def test_it_stays_so_in_a_file(client):
    photo(client)
    ok(client.patch(f"/api/design/operations/{the_layer(client)['id']}", json={"dpi": 300}))
    written = client.get("/api/design/export.svg").content
    ok(client.post("/api/project/new", json={"discard": True}))
    ok(client.post("/api/job/load", files={"file": ("b.svg", written, "image/svg+xml")}))
    assert (the_layer(client)["dpi"], photos(client)) == (300, [300])


def test_an_area_layer_keeps_its_own_dpi(client):
    ok(client.post("/api/design/operations", json={"type": "raster"}))
    layer = [o for o in ok(client.get("/api/design"))["operations"] if o["type"] == "op raster"][-1]
    ok(client.patch(f"/api/design/operations/{layer['id']}", json={"dpi": 200}))
    [now] = [o for o in ok(client.get("/api/design"))["operations"] if o["id"] == layer["id"]]
    assert now["dpi"] == 200


def test_a_photo_that_comes_later_takes_the_number_of_the_layer(client, server):
    """Also after one photo in it got a number of its own; b burned at its own 96."""
    tested_on_the_sheet(client)
    photo(client)
    first = the_layer(client)["element_ids"][0]
    ok(client.post(f"/api/design/elements/{first}/image", json={"dpi": 150}))
    photo(client, "b.png")
    assert photos(client) == [150, 254]
    # And it does so after saving and opening.
    written = client.get("/api/design/export.svg").content
    ok(client.post("/api/project/new", json={"discard": True}))
    ok(client.post("/api/job/load", files={"file": ("b.svg", written, "image/svg+xml")}))
    assert photos(client) == [150, 254]
    photo(client, "c.png")
    assert photos(client) == [150, 254, 254]


def a_layer(client, kind):
    before = {o["id"] for o in ok(client.get("/api/design"))["operations"]}
    ok(client.post("/api/design/operations", json={"type": kind}))
    [made] = [o["id"] for o in ok(client.get("/api/design"))["operations"] if o["id"] not in before]
    return made


def test_a_photo_that_moves_keeps_its_number_or_takes_the_new_one(client):
    photo(client)
    ok(client.patch(f"/api/design/operations/{the_layer(client)['id']}", json={"dpi": 300}))
    ids = the_layer(client)["element_ids"]
    plain, set_ = a_layer(client, "image"), a_layer(client, "image")
    ok(client.patch(f"/api/design/operations/{set_}", json={"dpi": 200}))
    ok(client.post("/api/design/single-layer", json={"ids": ids, "operation_id": plain}))
    assert (the_layer(client)["dpi"], photos(client)) == (300, [300])
    ok(client.post("/api/design/single-layer", json={"ids": ids, "operation_id": set_}))
    assert (the_layer(client)["dpi"], photos(client)) == (200, [200])
    ok(client.post("/api/design/undo"))
    assert (the_layer(client)["dpi"], photos(client)) == (300, [300])


def test_in_an_area_layer_the_layer_decides(client, server):
    photo(client)
    ids = the_layer(client)["element_ids"]
    area = a_layer(client, "raster")
    ok(client.patch(f"/api/design/operations/{area}", json={"dpi": 250}))
    ok(client.post("/api/design/single-layer", json={"ids": ids, "operation_id": area}))
    assert (the_layer(client)["dpi"], photos(client)) == (250, [250])
    refused = client.post(f"/api/design/elements/{ids[0]}/image", json={"dpi": 120})
    assert refused.status_code == 409 and refused.headers["X-OpenKerf-Error"] == "image.layerDpi"
    assert photos(client) == [250]
    exact, quick = lines(server)
    assert quick == pytest.approx(exact, rel=0.05)
