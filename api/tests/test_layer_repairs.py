"""
What a layer says about its settings has to be what the material got.

Three rules, each found by somebody trying to make the Layers panel say something untrue:

- a setting called "tested" that nobody burned — the source of an edited setting stays
  `testraster` on purpose, so a second field, `tested`, says whether the numbers are
  still the ones of the square;
- a tested engraving applied without its line spacing: tested at 0.1 mm, burned at 500 dpi;
- a selection moved to a layer that will not hold it, and gone from the layer it was in.
"""

import json

import pytest
from fastapi.testclient import TestClient

from openkerf_api.commands import CommandRunner
from openkerf_api.drawing import Drawing
from openkerf_api.edits import DesignError
from openkerf_api.library import Library
from openkerf_api.server import ApiServer
from openkerf_api.testgrid import interval_to_dpi


@pytest.fixture
def client(kernel, tmp_path):
    with TestClient(ApiServer(kernel, library_path=tmp_path / "r.db").build_app()) as c:
        yield c


def a_measured_setting(client, passes=2, interval=None, operation="snijden", name="Poplar"):
    """A setting the way the screen makes one: a board, and one of its squares."""
    material = client.post("/api/library/materials", json={"name": name}).json()
    body = {
        "material_id": material["id"],
        "thickness_mm": 3,
        "operation": operation,
        "passes": passes,
        "speed_min": 10,
        "speed_max": 20,
        "speed_steps": 2,
        "power_min": 40,
        "power_max": 60,
        "power_steps": 2,
    }
    if interval is not None:
        body.update(interval_min=interval, interval_max=interval, interval_steps=1)
    grid = client.post("/api/library/testgrids", json=body)
    assert grid.status_code in (200, 201), grid.text
    grid = grid.json()
    cell = grid["cells"][1]
    made = client.post(
        f"/api/library/testgrids/{grid['id']}/presets",
        json={"cells": [{"row": cell["row"], "column": cell["column"]}]},
    )
    assert made.status_code == 201, made.text
    return grid, made.json()["presets"][0]


def listed(client, preset_id):
    rows = client.get("/api/library/presets?all_machines=true").json()
    return next(p for p in rows if p["id"] == preset_id)


# ------------------------------------------------------------------ `tested`


def test_a_setting_from_a_square_is_tested(client):
    _, preset = a_measured_setting(client)
    assert listed(client, preset["id"])["tested"] is True


@pytest.mark.parametrize(
    "change",
    [
        {"speed_mm_s": 14},
        {"power_percent": 33},
        {"passes": 1},
        {"thickness_mm": 5},
        {"interval_mm": 0.2},
    ],
)
def test_an_edited_setting_is_no_longer_tested(client, change):
    _, preset = a_measured_setting(client)
    changed = client.patch(f"/api/library/presets/{preset['id']}", json=change).json()

    # The source says how the numbers came about; that is a decision, and it stays.
    assert changed["source"] == "testraster"
    assert changed["tested"] is False
    assert listed(client, preset["id"])["tested"] is False


def test_putting_the_numbers_back_makes_it_tested_again(client):
    _, preset = a_measured_setting(client)
    url = f"/api/library/presets/{preset['id']}"
    client.patch(url, json={"speed_mm_s": 14})
    assert client.patch(url, json={"speed_mm_s": preset["speed_mm_s"]}).json()["tested"]


def test_a_note_or_the_air_assist_does_not_undo_the_test(client):
    _, preset = a_measured_setting(client)
    changed = client.patch(
        f"/api/library/presets/{preset['id']}", json={"note": "net goed"}
    ).json()
    assert changed["tested"] is True


def test_two_settings_from_one_square_are_both_tested(client):
    """The board remembers one setting per square; the first is no less burned for it."""
    grid, first = a_measured_setting(client)
    cell = grid["cells"][1]
    second = client.post(
        f"/api/library/testgrids/{grid['id']}/presets",
        json={"cells": [{"row": cell["row"], "column": cell["column"]}]},
    ).json()["presets"][0]
    assert listed(client, first["id"])["tested"] is True
    assert listed(client, second["id"])["tested"] is True


def without_its_board(client, grid):
    assert client.delete(f"/api/library/testgrids/{grid['id']}").status_code == 200


def test_a_burned_setting_whose_board_is_removed_stays_tested(client):
    """It was burned, and the board going to the bin does not undo that."""
    grid, preset = a_measured_setting(client)
    without_its_board(client, grid)
    left = listed(client, preset["id"])
    assert (left["source"], left["tested"]) == ("testraster", True)


def test_an_edited_setting_whose_board_is_removed_becomes_the_users_own(client):
    """
    With the board goes the only thing that could say 14 mm/s was never burned, so that is
    settled at that moment. Before: `tested` answered True for it.
    """
    grid, preset = a_measured_setting(client)
    client.patch(f"/api/library/presets/{preset['id']}", json={"speed_mm_s": 14})
    without_its_board(client, grid)
    left = listed(client, preset["id"])
    assert (left["source"], left["tested"]) == ("handmatig", False)


def test_removing_the_material_settles_a_setting_filed_under_another_one(client, kernel, tmp_path):
    """The other door a board leaves through."""
    grid, preset = a_measured_setting(client)
    other = client.post("/api/library/materials", json={"name": "Beuken"}).json()
    library = Library(tmp_path / "r.db")
    stray = library.add_preset(
        material_id=other["id"],
        operation="snijden",
        speed_mm_s=99,
        power_percent=50,
        source="testraster",
        origin_id=f"testgrid:{grid['id']}",
    )
    library.remove_material(grid["material_id"], with_everything=True)
    left = listed(client, stray["id"])
    assert (left["source"], left["tested"]) == ("handmatig", False)


@pytest.mark.parametrize(
    "change",
    [
        {"speed_mm_s": 14},
        {"power_percent": 33},
        {"passes": 1},
        {"thickness_mm": 5},
        {"interval_mm": 0.2},
    ],
)
def test_editing_a_setting_without_a_board_makes_it_the_users_own(client, change):
    grid, preset = a_measured_setting(client)
    without_its_board(client, grid)
    changed = client.patch(f"/api/library/presets/{preset['id']}", json=change).json()
    assert (changed["source"], changed["tested"]) == ("handmatig", False)


def test_saving_the_same_numbers_or_a_note_is_not_an_edit(client):
    """The form sends every field, also the ones nobody touched."""
    grid, preset = a_measured_setting(client)
    without_its_board(client, grid)
    same = {k: preset[k] for k in ("speed_mm_s", "power_percent", "passes", "thickness_mm")}
    kept = client.patch(
        f"/api/library/presets/{preset['id']}", json={**same, "note": "net goed"}
    ).json()
    assert (kept["source"], kept["tested"]) == ("testraster", True)


# ----------------------------------------------------- a library that travels


def test_a_board_of_two_passes_is_still_one_after_export_and_import(client, tmp_path):
    """
    The passes were left out of the INSERT, so the board came back with one and every
    setting burned in two read as changed.
    """
    a_measured_setting(client, passes=2)
    _, edited = a_measured_setting(client, passes=2, name="Beuken")
    client.patch(f"/api/library/presets/{edited['id']}", json={"speed_mm_s": 14})
    here = Library(tmp_path / "r.db")
    before = sorted((p["speed_mm_s"], p["passes"], p["tested"]) for p in here.presets())
    assert {row[2] for row in before} == {True, False}

    there = Library(tmp_path / "there" / "library.db")
    there.import_bundle(here.export_bundle())

    after = sorted((p["speed_mm_s"], p["passes"], p["tested"]) for p in there.presets())
    assert after == before
    assert [g["passes"] for g in there.test_grids()] == [2, 2]


def test_every_column_of_a_board_travels_or_is_named_here(client, tmp_path):
    """A column added to `test_grid` and forgotten in `_insert_grid` is lost in silence."""
    import sqlite3

    a_measured_setting(client, passes=2)
    here = Library(tmp_path / "r.db")
    with sqlite3.connect(here.path) as db:
        columns = {row[1] for row in db.execute("PRAGMA table_info(test_grid)")}
        # Something in every column that the import could forget, so that a default
        # cannot pass for a value that travelled.
        numbers = {
            name: 7
            for name in columns
            if name.endswith("_mm") or name in ("label_speed_mm_s", "label_power_percent")
        }
        filled = {
            **numbers,
            "thickness_mm": 3,
            "interval_min": 0.1,
            "interval_max": 0.1,
            "interval_steps": 1,
            "row_axis": "power",
            "column_axis": "speed",
            "group_id": "g1",
            "anchor": "center",
            "text_enabled": 0,
            "border_enabled": 1,
            "code_enabled": 1,
            "cutout_enabled": 1,
            "caption": "Plank",
            "alignment": json.dumps([{"x": 0.0, "y": 1.0}] * 4),
        }
        db.execute(
            f"UPDATE test_grid SET {', '.join(f'{k} = ?' for k in filled)}",
            tuple(filled.values()),
        )
    there = Library(tmp_path / "there" / "library.db")
    there.import_bundle(here.export_bundle())

    def row(library):
        with sqlite3.connect(library.path) as db:
            db.row_factory = sqlite3.Row
            return dict(db.execute("SELECT * FROM test_grid").fetchone())

    mine, theirs = row(here), row(there)
    # Numbers of another library's rows are renumbered; the photo is a file and travels
    # beside the table; the cut-out's setting does not exist yet when the board is written.
    renumbered = {"id", "material_id", "machine_id", "photo_path", "cutout_preset_id", "cells"}
    lost = {k for k in columns - renumbered if mine[k] != theirs[k]}
    assert lost == set()


def test_a_setting_from_a_project_file_is_not_tested_without_its_board(client, kernel, tmp_path):
    """
    A project carries the settings without their boards and without their machine. One
    from another laser arrived as `testraster`, and adopting it for the laser that is here
    made it "tested" on a machine that never burned it. The numbers stay, the claim goes.
    """
    _, measured = a_measured_setting(client, passes=2)
    drawing = Drawing(kernel)
    drawing.create("rect", x_mm=10, y_mm=10, width_mm=20, height_mm=20)
    project = drawing.export_project(Library(tmp_path / "r.db"))

    there = Library(tmp_path / "there" / "library.db")
    drawing.import_project(project, there)

    (got,) = there.presets()
    assert got["speed_mm_s"] == measured["speed_mm_s"]
    assert (got["source"], got["tested"]) == ("geimporteerd", False)


def test_an_older_project_is_compared_with_the_board_when_it_is_here(client, kernel, tmp_path):
    """
    A project written before `tested` existed says nothing about it. With the board in
    this library the squares do say it: the burned setting keeps its claim and its board,
    and the edited one does not get one.
    """
    import json
    import zipfile

    _, measured = a_measured_setting(client)
    _, edited = a_measured_setting(client, name="Beuken")
    client.patch(f"/api/library/presets/{edited['id']}", json={"speed_mm_s": 14})
    drawing = Drawing(kernel)
    drawing.create("rect", x_mm=10, y_mm=10, width_mm=20, height_mm=20)
    here = Library(tmp_path / "r.db")
    older = tmp_path / "older.openkerf"
    with zipfile.ZipFile(drawing.export_project(here)) as new, zipfile.ZipFile(older, "w") as old:
        for name in new.namelist():
            data = new.read(name)
            if name == "library.json":
                context = json.loads(data)
                for preset in context["presets"]:
                    del preset["tested"]
                data = json.dumps(context)
            old.writestr(name, data)
    for preset in here.presets():
        here.remove_preset(preset["id"])

    drawing.import_project(older, here)

    got = {p["speed_mm_s"]: (p["source"], p["tested"]) for p in here.presets()}
    assert got[measured["speed_mm_s"]] == ("testraster", True)
    assert got[14] == ("testraster", False)


def test_a_setting_typed_by_hand_is_not_tested(client):
    material = client.post("/api/library/materials", json={"name": "Beuken"}).json()
    preset = client.post(
        "/api/library/presets",
        json={
            "material_id": material["id"],
            "operation": "snijden",
            "speed_mm_s": 12,
            "power_percent": 65,
        },
    ).json()
    assert preset["tested"] is False


def test_the_answer_does_not_travel_in_an_export(client, tmp_path):
    """It is worked out on reading, like the photo and the square."""
    import zipfile

    _, _ = a_measured_setting(client)
    library = Library(tmp_path / "r.db")
    with zipfile.ZipFile(library.export_bundle()) as bundle:
        texts = [bundle.read(n).decode() for n in bundle.namelist() if n.endswith(".json")]
    presets = next(d["presets"] for d in map(json.loads, texts) if "presets" in d)
    assert presets
    left = {k for k in presets[0] if k == "tested" or k.startswith("grid_")}
    assert left == set()


# --------------------------------------------------------- the Job overview


def a_layer(client, kind="cut", **fields):
    shape = client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": 20, "y_mm": 20, "width_mm": 50, "height_mm": 50},
    ).json()
    layer = client.post(
        "/api/design/operations", json={"type": kind, "speed": 1, "power_percent": 1, **fields}
    ).json()
    client.post(
        "/api/design/single-layer", json={"ids": shape["ids"], "operation_id": layer["id"]}
    )
    return layer


def in_the_job(client, layer):
    rows = client.get("/api/job/layers").json()["layers"]
    return next(row for row in rows if row["id"] == layer["id"])


def use(client, preset, layer):
    answer = client.post(
        f"/api/library/presets/{preset['id']}/apply", json={"operation_id": layer["id"]}
    )
    assert answer.status_code == 200, answer.text
    return answer.json()


def test_the_job_calls_a_tested_setting_tested(client):
    _, preset = a_measured_setting(client)
    layer = a_layer(client)
    use(client, preset, layer)
    row = in_the_job(client, layer)
    assert (row["source"], row["tested"]) == ("testraster", True)


def test_the_job_does_not_call_an_edited_setting_tested(client):
    _, preset = a_measured_setting(client)
    client.patch(f"/api/library/presets/{preset['id']}", json={"speed_mm_s": 14})
    layer = a_layer(client)
    use(client, preset, layer)
    row = in_the_job(client, layer)
    assert (row["source"], row["tested"]) == ("testraster", False)


def test_other_passes_on_the_layer_are_not_what_was_tested(client):
    """Speed and power still match, and the board went over it twice."""
    _, preset = a_measured_setting(client, passes=2)
    layer = a_layer(client)
    use(client, preset, layer)
    client.patch(f"/api/design/operations/{layer['id']}", json={"passes": 1})
    assert in_the_job(client, layer)["tested"] is False


# A note from before the passes, the spacing and the answer were written down.


def an_old_note(client, tmp_path):
    path = next(tmp_path.glob("**/*provenance*.json"))
    data = json.loads(path.read_text())
    for notes in data.values():
        for note in notes.values():
            for key in ("passes", "interval_mm", "tested"):
                note.pop(key, None)
    path.write_text(json.dumps(data))


def test_an_old_note_takes_the_passes_of_the_setting_too(client, tmp_path):
    _, preset = a_measured_setting(client, passes=2)
    layer = a_layer(client)
    use(client, preset, layer)
    an_old_note(client, tmp_path)
    assert in_the_job(client, layer)["tested"] is True
    client.patch(f"/api/design/operations/{layer['id']}", json={"passes": 1})
    row = in_the_job(client, layer)
    assert (row["tested"], row["untested"]) == (False, "changed")


def test_an_old_note_takes_the_line_spacing_of_the_setting_too(client, tmp_path):
    _, preset = a_measured_setting(client, interval=0.1, operation="graveren-raster")
    layer = a_layer(client, "raster")
    use(client, preset, layer)
    an_old_note(client, tmp_path)
    assert in_the_job(client, layer)["tested"] is True
    client.patch(f"/api/design/operations/{layer['id']}", json={"dpi": 500})
    assert in_the_job(client, layer)["tested"] is False


def test_an_old_note_of_a_setting_that_moved_on_is_not_tested(client, tmp_path):
    """
    The setting was put back on numbers of another square: tested, and not the numbers on
    this layer. The note keeps the old speed, so the layer still carries the note.
    """
    grid, preset = a_measured_setting(client, passes=1)
    # A second setting takes the square, so the first counts on every square of the board.
    cell = grid["cells"][1]
    client.post(
        f"/api/library/testgrids/{grid['id']}/presets",
        json={"cells": [{"row": cell["row"], "column": cell["column"]}]},
    )
    layer = a_layer(client)
    use(client, preset, layer)
    an_old_note(client, tmp_path)
    other = next(c for c in grid["cells"] if c["speed_mm_s"] != preset["speed_mm_s"])
    client.patch(
        f"/api/library/presets/{preset['id']}",
        json={k: other[k] for k in ("speed_mm_s", "power_percent")},
    )
    assert listed(client, preset["id"])["tested"] is True
    assert in_the_job(client, layer)["tested"] is False


def test_an_old_note_of_a_setting_that_is_gone_is_not_tested(client, tmp_path):
    _, preset = a_measured_setting(client)
    layer = a_layer(client)
    use(client, preset, layer)
    an_old_note(client, tmp_path)
    assert client.delete(f"/api/library/presets/{preset['id']}").status_code == 200
    assert in_the_job(client, layer)["tested"] is False


# No note on the layer: the job can only recognise the setting by its numbers.


@pytest.fixture
def laser(kernel):
    """A machine somebody set up; without one the library has no profile to compare."""
    kernel.device.setting(bool, "openkerf_configured", False)
    kernel.device.openkerf_configured = True


def on_the_table(client, material_id, thickness=3):
    sheet = client.get("/api/sheets").json()["sheets"][0]
    answer = client.patch(
        f"/api/sheets/{sheet['id']}",
        json={"material_id": material_id, "thickness_mm": thickness},
    )
    assert answer.status_code == 200, answer.text


def with_the_numbers_of(client, preset, kind="cut", **fields):
    layer = a_layer(client, kind)
    body = {
        "speed": preset["speed_mm_s"],
        "power_percent": preset["power_percent"],
        "passes": preset["passes"],
        **fields,
    }
    answer = client.patch(f"/api/design/operations/{layer['id']}", json=body)
    assert answer.status_code == 200, answer.text
    return layer


def test_the_same_numbers_on_the_same_material_are_tested(client, laser):
    _, preset = a_measured_setting(client, passes=1)
    on_the_table(client, preset["material_id"])
    layer = with_the_numbers_of(client, preset)
    row = in_the_job(client, layer)
    assert (row["preset_id"], row["tested"], row["untested"]) == (None, True, None)

    client.patch(f"/api/design/operations/{layer['id']}", json={"passes": 3})
    row = in_the_job(client, layer)
    assert (row["tested"], row["untested"]) == (False, "changed")


def test_the_same_numbers_on_another_kind_of_layer_are_not_tested(client, laser):
    _, preset = a_measured_setting(client, passes=1)
    on_the_table(client, preset["material_id"])
    layer = with_the_numbers_of(client, preset, "engrave")
    row = in_the_job(client, layer)
    assert (row["tested"], row["untested"]) == (False, "unknown")


def test_the_same_numbers_on_another_sheet_are_not_tested(client, laser):
    _, preset = a_measured_setting(client, passes=1)
    layer = with_the_numbers_of(client, preset)
    other = client.post("/api/library/materials", json={"name": "Beuken"}).json()

    # The sheet took the material of the grid. Without one nobody knows what this burns into.
    assert in_the_job(client, layer)["tested"] is True
    on_the_table(client, None, None)
    assert in_the_job(client, layer)["tested"] is False
    on_the_table(client, other["id"])
    assert in_the_job(client, layer)["tested"] is False
    on_the_table(client, preset["material_id"], 5)
    assert in_the_job(client, layer)["tested"] is False
    on_the_table(client, preset["material_id"], 3)
    assert in_the_job(client, layer)["tested"] is True


def test_the_same_numbers_from_another_machine_are_not_tested(client, laser, tmp_path):
    _, preset = a_measured_setting(client, passes=1)
    on_the_table(client, preset["material_id"])
    layer = with_the_numbers_of(client, preset)
    assert in_the_job(client, layer)["tested"] is True
    import sqlite3

    library = Library(tmp_path / "r.db")
    other = library.add_machine(name="The other laser")
    with sqlite3.connect(library.path) as db:
        for table in ("preset", "test_grid"):
            db.execute(f"UPDATE {table} SET machine_id = ?", (other["id"],))
    assert in_the_job(client, layer)["tested"] is False


def test_the_same_numbers_at_another_line_spacing_are_not_tested(client, laser):
    _, preset = a_measured_setting(client, passes=1, interval=0.1, operation="graveren-raster")
    on_the_table(client, preset["material_id"])
    layer = with_the_numbers_of(client, preset, "raster", dpi=254)
    assert in_the_job(client, layer)["tested"] is True
    client.patch(f"/api/design/operations/{layer['id']}", json={"dpi": 500})
    assert in_the_job(client, layer)["tested"] is False


def test_every_setting_with_these_numbers_is_looked_at(client, laser):
    """The first one in the list is for another material; the measured one comes after it."""
    first = client.post("/api/library/materials", json={"name": "Abachi"}).json()
    _, preset = a_measured_setting(client, passes=1)
    client.post(
        "/api/library/presets",
        json={
            "material_id": first["id"],
            "operation": "snijden",
            "speed_mm_s": preset["speed_mm_s"],
            "power_percent": preset["power_percent"],
        },
    )
    on_the_table(client, preset["material_id"])
    layer = with_the_numbers_of(client, preset)
    row = in_the_job(client, layer)
    assert (row["source"], row["tested"]) == ("testraster", True)


def test_a_setting_put_on_another_kind_of_layer_is_not_tested(client):
    """An engraved area and one line at the same numbers are two different burns."""
    _, preset = a_measured_setting(client, interval=0.1, operation="graveren-raster")
    layer = a_layer(client, "engrave")
    use(client, preset, layer)
    row = in_the_job(client, layer)
    assert (row["preset_id"], row["tested"], row["untested"]) == (preset["id"], False, "kind")


def test_a_setting_put_on_while_another_laser_was_chosen_is_not_tested(client, laser, tmp_path):
    _, preset = a_measured_setting(client)
    layer = a_layer(client)
    use(client, preset, layer)
    assert in_the_job(client, layer)["tested"] is True
    library = Library(tmp_path / "r.db")
    other = library.add_machine(name="The other laser")
    path = next(tmp_path.glob("**/*provenance*.json"))
    data = json.loads(path.read_text())
    for notes in data.values():
        for note in notes.values():
            note["machine_id"] = other["id"]
    path.write_text(json.dumps(data))
    row = in_the_job(client, layer)
    assert (row["tested"], row["untested"]) == (False, "machine")


def test_a_layer_nobody_measured_is_not_tested(client):
    layer = a_layer(client)
    assert in_the_job(client, layer)["tested"] is False


# ------------------------------------------------------------- line spacing


def test_the_conversion_is_the_one_the_board_burned_with():
    assert interval_to_dpi(0.1) == 254
    assert interval_to_dpi(0.08) == 318


def test_applying_a_setting_with_a_line_spacing_sets_the_dpi(client, kernel):
    _, preset = a_measured_setting(client, interval=0.1, operation="graveren-raster")
    assert preset["interval_mm"] == 0.1
    layer = a_layer(client, "raster")
    client.patch(f"/api/design/operations/{layer['id']}", json={"dpi": 500})

    use(client, preset, layer)

    assert kernel.elements.find_node(layer["id"]).dpi == 254
    assert in_the_job(client, layer)["tested"] is True
    client.patch(f"/api/design/operations/{layer['id']}", json={"dpi": 500})
    assert in_the_job(client, layer)["tested"] is False


def test_a_setting_without_a_line_spacing_leaves_the_dpi_alone(client, kernel):
    material = client.post("/api/library/materials", json={"name": "Beuken"}).json()
    preset = client.post(
        "/api/library/presets",
        json={
            "material_id": material["id"],
            "operation": "graveren-raster",
            "speed_mm_s": 200,
            "power_percent": 20,
        },
    ).json()
    layer = a_layer(client, "raster")
    client.patch(f"/api/design/operations/{layer['id']}", json={"dpi": 333})
    use(client, preset, layer)
    assert kernel.elements.find_node(layer["id"]).dpi == 333


def test_a_line_spacing_out_of_range_changes_nothing_at_all(client, kernel):
    """The speed is written before the dpi is looked at, so the refusal comes first."""
    material = client.post("/api/library/materials", json={"name": "Beuken"}).json()
    preset = client.post(
        "/api/library/presets",
        json={
            "material_id": material["id"],
            "operation": "graveren-raster",
            "speed_mm_s": 200,
            "power_percent": 20,
            "interval_mm": 0.001,
        },
    ).json()
    layer = a_layer(client, "raster")
    answer = client.post(
        f"/api/library/presets/{preset['id']}/apply", json={"operation_id": layer["id"]}
    )
    assert answer.status_code == 409
    assert kernel.elements.find_node(layer["id"]).speed == 1


# ------------------------------------------------- moving to another layer


def shapes_in(kernel, layer_id):
    return {
        child.node.id
        for child in kernel.elements.find_node(layer_id).children
        if getattr(child, "node", None) is not None
    }


def test_a_layer_that_will_not_hold_the_shape_leaves_it_where_it_was(kernel):
    drawing = Drawing(kernel)
    shape = drawing.create("rect", x_mm=10, y_mm=10, width_mm=20, height_mm=20)["ids"]
    cut = drawing.create_operation("cut")["id"]
    dots = drawing.create_operation("dots")["id"]
    drawing.single_layer(shape, operation_id=cut)

    with pytest.raises(DesignError) as refusal:
        drawing.single_layer(shape, operation_id=dots)

    assert refusal.value.code == "layer.takesOnly"
    assert shapes_in(kernel, cut) == set(shape)
    assert shapes_in(kernel, dots) == set()


def test_what_fits_moves_and_what_does_not_stays(kernel):
    drawing = Drawing(kernel)
    rect = drawing.create("rect", x_mm=10, y_mm=10, width_mm=20, height_mm=20)["ids"]
    point = drawing.create("point", x_mm=50, y_mm=50)["ids"]
    cut = drawing.create_operation("cut")["id"]
    dots = drawing.create_operation("dots")["id"]
    drawing.single_layer(rect, operation_id=cut)

    result = drawing.single_layer(rect + point, operation_id=dots)

    assert result["assigned"] == 1
    assert result["refused"] == 1
    assert result["why"]
    assert shapes_in(kernel, cut) == set(rect)
    assert shapes_in(kernel, dots) == set(point)


def test_moving_is_one_step_back(client, kernel):
    """Out of two layers and into a third, and one undo puts all of it back."""
    first = a_layer(client)
    second = client.post(
        "/api/design/operations", json={"type": "engrave", "speed": 9, "power_percent": 9}
    ).json()
    third = client.post(
        "/api/design/operations", json={"type": "engrave", "speed": 8, "power_percent": 8}
    ).json()
    ids = list(shapes_in(kernel, first["id"]))
    client.post("/api/design/assign", json={"ids": ids, "operation_id": second["id"]})
    before = [shapes_in(kernel, x["id"]) for x in (first, second, third)]
    assert [len(x) for x in before] == [1, 1, 0]

    client.post("/api/design/single-layer", json={"ids": ids, "operation_id": third["id"]})
    assert [len(shapes_in(kernel, x["id"])) for x in (first, second, third)] == [0, 0, 1]

    client.post("/api/design/undo")
    assert [len(shapes_in(kernel, x["id"])) for x in (first, second, third)] == [1, 1, 0]


# --------------------------------------------------------- another kind


def passes_in_the_plan(kernel):
    """What goes to the machine: N copies of the work, or one that says N."""
    CommandRunner(kernel).run("plan copy preprocess validate blob")
    return sum(
        int(getattr(piece, "passes", 0) or 0)
        for step in kernel.planner.get_or_make_plan("0").plan
        for piece in (step if hasattr(step, "__iter__") else [])
        if hasattr(piece, "passes")
    )


@pytest.mark.parametrize("kind", ["engrave", "raster"])
def test_the_passes_survive_a_change_of_kind_into_the_plan(kernel, kind):
    """
    `passes` was carried over and `passes_custom` was not, and without it the engine
    reads one pass whatever the number says.
    """
    drawing = Drawing(kernel)
    shape = drawing.create("rect", x_mm=10, y_mm=10, width_mm=20, height_mm=20)["ids"]
    cut = drawing.create_operation("cut")["id"]
    drawing.single_layer(shape, operation_id=cut)
    drawing.update_operation(cut, passes=3)

    fresh = drawing.change_operation_type(cut, kind)["id"]

    assert kernel.elements.find_node(fresh).implicit_passes == 3
    assert passes_in_the_plan(kernel) == 3
