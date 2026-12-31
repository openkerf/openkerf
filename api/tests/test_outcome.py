"""
Whether a setting came out well, asked when the job is done.

Before this only a square of a test grid could be "tested": a starting value that had cut
twenty boards was still called not tested, on every screen. No job here reaches a machine;
the plan of the drawing stands in for the one a start makes, as in `test_burn_path.py`.
"""

import pytest

from openkerf_api import presetariat
from test_sheet_settings import birch, client, fifty_watts, ok, on_the_sheet, rect, server  # noqa: F401


def burn(server, client):  # noqa: F811
    server.commands.burn_path = server.commands.preview_plan(server.commands.path_of)
    server.commands._burn_on = server.kernel.device
    return ok(client.get("/api/job/burning"))


def say(client, path, good=True, layer=None):  # noqa: F811
    return client.post("/api/job/burning/outcome", json={
        "burn": path["id"], "layer": layer or path["asks"][0]["id"], "good": good})


def job_layers(client):  # noqa: F811
    return {one["id"]: one for one in ok(client.get("/api/job/layers"))["layers"]}


def red_square(client):  # noqa: F811
    ok(client.post("/api/job/load", files={"file": ("a.svg", b'''<svg xmlns="http://www.w3.org/2000/svg"
        width="100mm" height="100mm" viewBox="0 0 100 100"><rect x="10" y="10" width="20" height="20"
        fill="none" stroke="#ff0000"/></svg>''')}))


@pytest.fixture
def cutting(client):  # noqa: F811
    """A red square, so a cut layer with the starting value for 3 mm birch on it."""
    birch(client)
    red_square(client)
    ok(client.post("/api/design/use-material", json={}))
    return client


def test_a_starting_value_that_came_out_well_is_tested(server, cutting):  # noqa: F811
    before = ok(cutting.get("/api/library/presets"))
    path = burn(server, cutting)
    (ask,) = path["asks"]
    assert (ask["operation"], ask["material_name"], ask["thickness_mm"]) == (
        "snijden", "Berkentriplex", 3)
    layer = job_layers(cutting)[ask["id"]]
    assert not layer["tested"] and [w["code"] for w in layer["warnings"]] == ["nooit-gebrand"]

    kept = ok(say(cutting, path))
    assert kept["asks"] == [] and kept["preset"]["tested_in"] == "job"
    after = ok(cutting.get("/api/library/presets"))
    assert len(after) == len(before), "the setting that was there, not a second one"
    layer = job_layers(cutting)[ask["id"]]
    assert layer["tested"] and layer["warnings"] == []
    assert burn(server, cutting)["asks"] == [], "asked once per setting"
    # Its own evidence now: taking the import back leaves it.
    batch = next(p["import_batch"] for p in after if p["import_batch"])
    ok(cutting.delete(f"/api/library/imports/{batch}"))
    assert [p["id"] for p in ok(cutting.get("/api/library/presets"))] == [kept["preset"]["id"]]


def test_no_keeps_nothing_and_is_asked_again_after_the_next_job(server, cutting):  # noqa: F811
    before = ok(cutting.get("/api/library/presets"))
    path = burn(server, cutting)
    assert ok(cutting.get("/api/status"))["burn_asks"] == [path["asks"][0]["id"]]
    assert ok(say(cutting, path, good=False)) == {"preset": None, "asks": []}
    assert ok(cutting.get("/api/status"))["burn_asks"] == []
    assert ok(cutting.get("/api/library/presets")) == before
    # The other screen had the same question open.
    late = say(cutting, path)
    assert late.status_code == 409 and late.headers["x-openkerf-error"] == "outcome.answered"
    assert ok(cutting.get("/api/library/presets")) == before
    assert len(burn(server, cutting)["asks"]) == 1


def test_numbers_of_your_own_become_a_setting(server, cutting):  # noqa: F811
    layer = next(iter(job_layers(cutting)))
    ok(cutting.patch(f"/api/design/operations/{layer}",
                     json={"speed": 11, "power_percent": 63, "passes": 2}))
    path = burn(server, cutting)
    # Changed after the burn: what is kept is what was burned.
    ok(cutting.patch(f"/api/design/operations/{layer}", json={"speed": 40}))
    kept = ok(say(cutting, path))["preset"]
    assert (kept["speed_mm_s"], kept["power_percent"], kept["passes"]) == (11, 63, 2)
    assert (kept["source"], kept["tested"], kept["thickness_mm"]) == ("handmatig", True, 3)
    assert not job_layers(cutting)[layer]["tested"]
    ok(cutting.patch(f"/api/design/operations/{layer}", json={"speed": 11}))
    assert job_layers(cutting)[layer]["tested"]
    # And it holds for as long as the numbers stay these.
    turned = ok(cutting.patch(f"/api/library/presets/{kept['id']}", json={"speed_mm_s": 12}))
    assert (turned["tested"], turned["verified_at"]) == (False, None)


def test_nothing_to_ask_without_a_material_or_on_a_grid(server, client):  # noqa: F811
    fifty_watts(client)
    rect(client)
    assert burn(server, client)["asks"] == []
    material = ok(client.post("/api/library/materials", json={"name": "Perspex"}))
    on_the_sheet(client, material["id"])
    assert len(burn(server, client)["asks"]) == 1
    ok(client.post("/api/project/new", json={}))
    on_the_sheet(client, material["id"])
    ok(client.post("/api/library/testgrids", json={
        "material_id": material["id"], "operation": "snijden", "thickness_mm": 3,
        "speed_min": 5, "speed_max": 20, "speed_steps": 2,
        "power_min": 40, "power_max": 80, "power_steps": 2}))
    path = burn(server, client)
    assert path["steps"] and path["asks"] == []


def test_an_answer_about_an_earlier_job_is_refused(server, cutting):  # noqa: F811
    first = burn(server, cutting)
    burn(server, cutting)
    late = say(cutting, first)
    assert late.status_code == 409 and late.headers["x-openkerf-error"] == "outcome.gone"


@pytest.mark.parametrize("dpi", [300, 750, 800, 900, 1200])
def test_an_area_keeps_its_line_spacing(server, cutting, dpi):  # noqa: F811
    layer = next(iter(job_layers(cutting)))
    layer = ok(cutting.post(f"/api/design/operations/{layer}/type", json={"type": "raster"}))["id"]
    ok(cutting.patch(f"/api/design/operations/{layer}",
                     json={"speed": 210, "power_percent": 17, "dpi": dpi}))
    ok(cutting.post("/api/design/fill", json={
        "ids": [ok(cutting.get("/api/design"))["elements"][0]["id"]], "color": "#000000"}))
    (ask,) = burn(server, cutting)["asks"]
    assert ask["operation"] == "graveren-raster"
    assert ask["interval_mm"] == pytest.approx(25.4 / dpi, abs=0.00001)
    assert ok(say(cutting, ok(cutting.get("/api/job/burning"))))["preset"]["interval_mm"]
    assert job_layers(cutting)[layer]["tested"]


def test_sharing_does_not_call_it_measured_on_a_board():
    """A square that was edited afterwards and then came out well has no board with those numbers."""
    changed = {"source": "testraster", "tested": True, "tested_in": "job"}
    assert presetariat._kind_of(changed) == "handmatig"
    assert presetariat._kind_of({**changed, "tested_in": "grid"}) == "testraster"


def test_a_grid_drawn_without_a_material_gets_one_afterwards(client):  # noqa: F811
    """Its best square could not be kept: the only way on was to burn another board."""
    fifty_watts(client)
    grid = ok(client.post("/api/library/testgrids", json={
        "operation": "snijden", "speed_min": 5, "speed_max": 20, "speed_steps": 2,
        "power_min": 40, "power_max": 80, "power_steps": 2}))
    pick = {"cells": [{"row": 0, "column": 1}]}
    url = f"/api/library/testgrids/{grid['id']}"
    assert client.post(f"{url}/presets", json=pick).status_code == 409
    assert client.put(f"{url}/material", json={"material_id": 999, "thickness_mm": 3}).status_code == 409
    wrong = ok(client.post("/api/library/materials", json={"name": "Kurk"}))["id"]
    ok(client.put(f"{url}/material", json={"material_id": wrong, "thickness_mm": 5}))
    material = ok(client.post("/api/library/materials", json={"name": "Perspex"}))["id"]
    ok(client.put(f"{url}/material", json={"material_id": material, "thickness_mm": 3}))
    (kept,) = ok(client.post(f"{url}/presets", json=pick))["presets"]
    assert (kept["material_id"], kept["thickness_mm"], kept["tested_in"]) == (material, 3, "grid")
    # A setting came off it: it stays now.
    other = ok(client.post("/api/library/materials", json={"name": "Vilt"}))["id"]
    late = client.put(f"{url}/material", json={"material_id": other, "thickness_mm": 9})
    assert late.status_code == 409
    after = ok(client.get(url))
    assert (after["material_id"], after["thickness_mm"]) == (material, 3)


def test_a_setting_moved_to_another_thickness_says_nothing_about_this_layer(server, cutting):  # noqa: F811
    """Put on a 3 mm layer, corrected to 5 mm since and tested there: this one is not tested."""
    (ask,) = burn(server, cutting)["asks"]
    mine = next(p for p in ok(cutting.get("/api/library/presets"))
                if p["operation"] == "snijden" and p["thickness_mm"] == 3)
    ok(cutting.patch(f"/api/library/presets/{mine['id']}", json={"thickness_mm": 5}))
    assert server.library.verify_preset(mine["id"])["tested"]
    assert not job_layers(cutting)[ask["id"]]["tested"]


def test_a_late_answer_does_not_mark_a_layer_of_another_project(server, cutting):  # noqa: F811
    """Sheets and layers are named from 1 again: only the material tells them apart."""
    path = burn(server, cutting)
    (ask,) = path["asks"]
    ok(cutting.post("/api/project/new", json={}))
    red_square(cutting)
    ok(cutting.patch(f"/api/design/operations/{ask['id']}", json={
        "speed": ask["speed_mm_s"], "power_percent": ask["power_percent"], "passes": ask["passes"]}))
    assert ok(cutting.get("/api/sheets"))["active"] == ask["sheet_id"]
    assert ok(say(cutting, path))["preset"]["tested"]
    assert not job_layers(cutting)[ask["id"]]["tested"]


def test_a_job_too_large_to_draw_asks_only_about_what_was_in_it(server, cutting, monkeypatch):  # noqa: F811
    from openkerf_api import cutpath
    monkeypatch.setattr(cutpath, "STEP_LIMIT", 1)
    path = burn(server, cutting)
    assert path["state"] == "limited" and path["burned"] == [path["asks"][0]["id"]]
    assert server.outcome.asks({**path, "burned": []}) == []


def test_a_cut_that_goes_down_between_the_passes_is_not_asked_about(server, cutting):  # noqa: F811
    """The setting has no place for the step, so "tested" would leave it out."""
    (layer,) = server.drawing.layers_in_the_list()
    layer.passes_custom, layer.passes = True, 3
    assert len(server.outcome.asks({"burned": [layer.id]})) == 1
    layer.z_step_mm = 1.0
    assert server.outcome.asks({"burned": [layer.id]}) == []
