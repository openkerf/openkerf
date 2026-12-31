"""The small files beside the library: what is written stays, whoever else writes."""

import threading

from openkerf_api.palette import Palette
from openkerf_api.provenance import Provenance
from test_sheet_settings import birch, client, ok, server  # noqa: F401


def at_once(*jobs):
    go = threading.Barrier(len(jobs))

    def run(job):
        go.wait()
        job()

    threads = [threading.Thread(target=run, args=(job,)) for job in jobs]
    [t.start() for t in threads]
    [t.join() for t in threads]


def test_notes_made_at_the_same_moment_are_all_kept(tmp_path):
    """Four at a time, fifty times over: 150 of the 200 were lost before `files.alone`."""
    notes = Provenance(tmp_path / "notes.json")
    colours = Palette(tmp_path / "colours.json")
    for turn in range(50):
        at_once(*(
            lambda i=i: notes.record(f"sheet-{turn}", f"C{i}", {"id": i}) for i in range(4)
        ))
        at_once(*(
            lambda c=c: colours.remember(f"m{turn}", c, speed=10) for c in ("#ff0000", "#00ff00")
        ))
    assert sum(len(sheet) for sheet in notes._read().values()) == 200
    assert sum(len(machine) for machine in colours._read().values()) == 100


def test_a_grid_says_what_lies_in_the_laser(client):  # noqa: F811
    """Only for a sheet that does not say: a choice made there stays."""
    def grid(name, thickness=4):
        material = ok(client.post("/api/library/materials", json={"name": name}))["id"]
        ok(client.post("/api/library/testgrids", json={
            "material_id": material, "operation": "snijden", "thickness_mm": thickness,
            "speed_min": 5, "speed_max": 20, "speed_steps": 2,
            "power_min": 40, "power_max": 80, "power_steps": 2}))
        return material

    def sheet():
        return next(s for s in ok(client.get("/api/sheets"))["sheets"] if s["active"])

    assert sheet()["material_id"] is None
    first = grid("Perspex")
    assert (sheet()["material_id"], sheet()["thickness_mm"]) == (first, 4)
    grid("Vilt")
    assert sheet()["material_id"] == first

    def clean(thickness):
        path = f"/api/sheets/{sheet()['id']}"
        ok(client.patch(path, json={"material_id": None, "thickness_mm": thickness}))

    clean(3)
    grid("Kurk", 6)
    assert (sheet()["material_id"], sheet()["thickness_mm"]) == (None, 3)
    leather = grid("Leer", None)
    assert (sheet()["material_id"], sheet()["thickness_mm"]) == (leather, 3)
