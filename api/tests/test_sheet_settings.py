"""What is in the laser decides what a layer burns at."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from openkerf_api import sheet_settings
from openkerf_api.server import ApiServer

TABLE = json.loads((Path(__file__).parent / "known_settings.json").read_text())
RED = b'''<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" viewBox="0 0 100 100">
<rect x="10" y="10" width="20" height="20" fill="none" stroke="#ff0000"/>
<rect x="50" y="10" width="20" height="20" fill="#000000"/></svg>'''


@pytest.mark.parametrize("case", TABLE["cases"], ids=lambda c: c["name"])
def test_the_table_both_sides_keep_to(case):
    presets = [{**TABLE["preset"], **p} for p in case["presets"]]
    sheet = case.get("sheet", {"material_id": 7, "thickness_mm": 3})
    found = sheet_settings.setting_for(case["layer"], sheet, 1, presets)
    assert (found or {}).get("id") == case["want"]
    if found:
        assert sheet_settings.worth(found) == case["worth"]


@pytest.fixture
def server(kernel, tmp_path):
    server = ApiServer(kernel, library_path=tmp_path / "s.db")

    def no_network(*a, **k):
        raise AssertionError("the network was asked")

    server.presetariat.catalogue = no_network
    return server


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


def fifty_watts(client):
    machine = ok(client.get("/api/library/active-machine"))
    ok(client.patch(f"/api/library/machines/{machine['id']}",
                    json={"laser_type": "co2-glass", "power_watt": 50}))


def on_the_sheet(client, material_id, thickness=3):
    sheet = ok(client.get("/api/sheets"))["active"]
    ok(client.patch(f"/api/sheets/{sheet}",
                    json={"material_id": material_id, "thickness_mm": thickness}))


def birch(client):
    fifty_watts(client)
    taken = ok(client.post("/api/library/starter/take", json={"material": "Berkentriplex"}))
    on_the_sheet(client, taken["material_id"])
    return taken


def layers(client):
    design = ok(client.get("/api/design"))
    return {
        op["type"]: (op["speed"], op["power"] / 10)
        for op in design["operations"] if op["element_ids"]
    }


def rect(client, **more):
    return ok(client.post("/api/design/elements", json={
        "type": "rect", "x_mm": 60, "y_mm": 60, "width_mm": 20, "height_mm": 20, **more}))


# ---------------------------------------------------------------- the common materials


def test_the_common_materials_are_there_without_a_network(client):
    fifty_watts(client)
    answer = ok(client.get("/api/library/starter/materials"))
    assert answer["known"] is True
    found = {m["name"]: m for m in answer["materials"]}
    assert found["Berkentriplex"]["thicknesses"] == [3, 4, 6]
    assert found["Berkentriplex"]["power_watt"] == 50
    assert found["Berkentriplex"]["material_id"] is None


def test_without_a_power_it_asks_first(client):
    answer = ok(client.get("/api/library/starter/materials"))
    assert answer == {"known": False, "materials": []}


def test_one_press_takes_one_material_and_can_be_taken_back(client):
    taken = birch(client)
    assert taken["added"] == 5
    assert [m["name"] for m in ok(client.get("/api/library/materials"))] == ["Berkentriplex"]
    again = {m["name"]: m for m in ok(client.get("/api/library/starter/materials"))["materials"]}
    assert again["Berkentriplex"]["ids"] == []
    assert again["Berkentriplex"]["material_id"] == taken["material_id"]

    twice = client.post("/api/library/starter/take", json={"material": "Berkentriplex"})
    assert twice.status_code == 409
    assert twice.headers["x-openkerf-error"] == "library.starter.alreadyHere"

    ok(client.delete(f"/api/library/imports/{taken['import_batch']}"))
    assert ok(client.get("/api/library/materials")) == []


def test_a_material_nobody_has_values_for(client):
    fifty_watts(client)
    answer = client.post("/api/library/starter/take", json={"material": "Marmer"})
    assert answer.headers["x-openkerf-error"] == "library.starter.noMaterial"


# ------------------------------------------------------------------------- new layers


def test_a_shape_drawn_on_birch_burns_as_birch(client, server):
    birch(client)
    rect(client)
    assert layers(client) == {"op engrave": (250, 30)}
    [layer] = [o for o in ok(client.get("/api/design"))["operations"] if o["element_ids"]]
    noted = server.provenance.lookup(server.sheets.active_id, layer["id"], 250, 30)
    assert noted["tested"] is False and noted["material_name"] == "Berkentriplex"


def test_the_material_goes_before_what_the_colour_did_last_time(client):
    rect(client)
    [layer] = [o for o in ok(client.get("/api/design"))["operations"] if o["element_ids"]]
    ok(client.patch(f"/api/design/operations/{layer['id']}",
                    json={"speed": 33, "power_percent": 44}))
    colour = layer["color"]
    ok(client.post("/api/project/new", json={"discard": True}))
    birch(client)
    [new] = rect(client)["ids"]
    ok(client.post("/api/design/palette", json={"color": colour, "ids": [new]}))
    assert layers(client) == {"op engrave": (250, 30)}


def test_a_drawing_that_comes_in_burns_at_the_material(client):
    birch(client)
    ok(client.post("/api/job/load", files={"file": ("a.svg", RED, "image/svg+xml")}))
    assert layers(client) == {"op cut": (12, 75), "op raster": (300, 25)}


def test_a_file_with_its_own_speeds_keeps_them(client, tmp_path):
    rect(client)
    [layer] = [o for o in ok(client.get("/api/design"))["operations"] if o["element_ids"]]
    ok(client.patch(f"/api/design/operations/{layer['id']}",
                    json={"speed": 33, "power_percent": 44}))
    written = client.get("/api/design/export.svg").content
    assert b'type="op ' in written
    ok(client.post("/api/project/new", json={"discard": True}))
    birch(client)
    ok(client.post("/api/job/load", files={"file": ("b.svg", written, "image/svg+xml")}))
    assert layers(client)["op engrave"] == (33, 44)


def test_a_layer_that_is_there_already_is_left_alone(client):
    rect(client)
    before = layers(client)
    birch(client)
    rect(client)
    assert layers(client) == before


def test_no_setting_for_this_thickness_is_no_setting(client):
    taken = birch(client)
    on_the_sheet(client, taken["material_id"], 18)
    rect(client)
    assert layers(client)["op engrave"] != (250, 20)


def test_the_strip_says_what_a_new_layer_gets(client):
    birch(client)
    palette = ok(client.get("/api/design/palette"))
    [now] = [c for c in palette["colors"] if c["color"] == palette["default_color"].lower()]
    assert now["memory"]["from_material"] and now["memory"]["speed_mm_s"] == 12
    assert now["drawn"]["worth"] == "starting"
    assert now["drawn"]["from_material"] and now["drawn"]["speed_mm_s"] == 250
    [shape] = rect(client)["ids"]
    assert layers(client) == {"op engrave": (250, 30)}
    other = next(c["color"] for c in palette["colors"] if c is not now)
    ok(client.post("/api/design/palette", json={"color": other, "ids": [shape]}))
    assert layers(client) == {"op cut": (12, 75)}


# ------------------------------------------------------------------- all layers at once


def test_one_press_puts_the_material_on_every_layer_and_one_undo_takes_it_off(client):
    ok(client.post("/api/job/load", files={"file": ("a.svg", RED, "image/svg+xml")}))
    before = layers(client)
    birch(client)
    done = ok(client.post("/api/design/use-material"))
    assert (len(done["changed"]), done["already"], done["without"]) == (2, [], [])
    assert layers(client) == {"op cut": (12, 75), "op raster": (300, 25)}
    assert len(ok(client.post("/api/design/use-material"))["already"]) == 2
    ok(client.post("/api/design/undo"))
    assert layers(client) == before


def test_it_says_what_is_missing(client):
    rect(client)
    empty = client.post("/api/design/use-material")
    assert empty.headers["x-openkerf-error"] == "material.notFilled"
    taken = birch(client)
    on_the_sheet(client, taken["material_id"], 18)
    none = client.post("/api/design/use-material")
    assert none.headers["x-openkerf-error"] == "material.noSettings"


# ------------------------------------------------------- what the reviewer measured


def undone(client):
    ok(client.post("/api/design/undo"))


def test_a_test_board_keeps_its_own_values(client):
    taken = birch(client)
    ok(client.post("/api/library/testgrids", json={
        "operation": "snijden", "material_id": taken["material_id"],
        "thickness_mm": 3, "row_axis": "speed",
        "column_axis": "power", "speed_min": 8, "speed_max": 20, "speed_steps": 2,
        "power_min": 40, "power_max": 90, "power_steps": 2, "cell_mm": 18, "gap_mm": 4,
        "origin_x_mm": 60, "origin_y_mm": 70, "passes": 1, "text": True,
        "code_enabled": True, "cutout_enabled": True}))
    def board():
        return [(o["label"], o["speed"], o["power"]) for o in ok(client.get("/api/design"))["operations"]]
    before = board()
    assert len(before) > 4
    refused = client.post("/api/design/use-material")
    assert refused.headers["x-openkerf-error"] == "material.noSettings"
    assert board() == before


def test_a_new_layer_is_one_step_back(client):
    birch(client)
    def count():
        return len(ok(client.get("/api/design"))["operations"])
    empty = count()
    ok(client.post("/api/design/operations", json={"type": "cut"}))
    assert count() == empty + 1
    undone(client)
    assert count() == empty


def test_a_shape_to_a_new_layer_is_one_step_back(client):
    birch(client)
    [shape] = rect(client)["ids"]
    ok(client.post("/api/design/palette", json={"color": "#30a46c", "ids": [shape]}))
    assert layers(client) == {"op cut": (12, 75)}
    undone(client)
    assert layers(client) == {"op engrave": (250, 30)}


def test_a_setting_that_cannot_burn_changes_nothing_at_all(client):
    ok(client.post("/api/job/load", files={"file": ("a.svg", RED, "image/svg+xml")}))
    before = layers(client)
    taken = birch(client)
    [area] = [p for p in ok(client.get("/api/library/presets"))
              if p["operation"] == "graveren-raster" and p["material_id"] == taken["material_id"]
              and p["thickness_mm"] == 3]
    ok(client.patch(f"/api/library/presets/{area['id']}", json={"interval_mm": 5}))
    refused = client.post("/api/design/use-material")
    assert refused.headers["x-openkerf-error"] == "layer.intervalRange"
    assert layers(client) == before


def test_the_material_is_no_habit_of_a_colour(client):
    birch(client)
    [shape] = rect(client)["ids"]
    colour = ok(client.get("/api/design/palette"))["colors"][4]["color"]
    ok(client.post("/api/design/palette", json={"color": colour, "ids": [shape]}))
    on_the_sheet(client, None, None)
    assert ok(client.get("/api/design/palette"))["colors"][4]["memory"] is None


def test_a_corrected_starting_value_is_somebodys_own(client):
    taken = birch(client)
    [cut] = [p for p in ok(client.get("/api/library/presets"))
             if p["operation"] == "snijden" and p["thickness_mm"] == 3]
    ok(client.patch(f"/api/library/presets/{cut['id']}", json={"note": "read"}))
    [cut] = [p for p in ok(client.get("/api/library/presets")) if p["id"] == cut["id"]]
    assert sheet_settings.worth(cut) == "starting"
    ok(client.patch(f"/api/library/presets/{cut['id']}", json={"speed_mm_s": 7}))
    ok(client.delete(f"/api/library/imports/{taken['import_batch']}"))
    [left] = ok(client.get("/api/library/presets"))
    assert left["speed_mm_s"] == 7 and sheet_settings.worth(left) == "own"


def test_an_english_reader_gets_an_english_library(client):
    fifty_watts(client)
    body = {"material": "Berkentriplex", "name": "Birch plywood"}
    taken = ok(client.post("/api/library/starter/take", json=body))
    [material] = ok(client.get("/api/library/materials"))
    assert (material["id"], material["name"]) == (taken["material_id"], "Birch plywood")
    # And the catalogue still knows it is this one.
    found = {m["name"]: m for m in ok(client.get("/api/library/starter/materials"))["materials"]}
    assert found["Berkentriplex"]["material_id"] == taken["material_id"]


def test_a_card_that_was_waved_away_does_not_hide_the_question(client, server):
    ok(client.post("/api/library/starter/dismiss", json={"state": "dismissed"}))
    assert ok(client.get("/api/library/active-machine"))["starter_state"] == "dismissed"
    assert ok(client.get("/api/library/starter/materials"))["known"] is False
