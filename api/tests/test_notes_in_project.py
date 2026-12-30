"""Where the numbers of a layer came from belongs to the project, and goes with it."""

import sqlite3
import time
import zipfile

import pytest
from fastapi.testclient import TestClient

from openkerf_api.server import ApiServer


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "v.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def a_layer(client):
    client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": 10, "y_mm": 10, "width_mm": 20, "height_mm": 10},
    )
    return next(o["id"] for o in client.get("/api/design").json()["operations"] if o["element_ids"])


def with_a_note(client, name):
    material = client.post("/api/library/materials", json={"name": f"Board {name}"}).json()
    preset = client.post(
        "/api/library/presets",
        json={
            "material_id": material["id"], "operation": "snijden", "speed_mm_s": 12,
            "power_percent": 60, "thickness_mm": 3,
        },
    ).json()
    layer = a_layer(client)
    client.post(f"/api/library/presets/{preset['id']}/apply", json={"operation_id": layer})
    client.post(f"/api/projects/{name}")
    return layer


def materials(server):
    return [n["material_name"] for sheet in server.provenance._read().values() for n in sheet.values()]


def test_each_project_has_its_own_notes(client, server):
    """Before: after *New* the notes of A were gone, and B opened after A had those of A."""
    with_a_note(client, "A")
    client.post("/api/project/new")
    assert materials(server) == []
    a_layer(client)
    client.post("/api/projects/B")
    client.post("/api/projects/A/open")
    assert materials(server) == ["Board A"]
    client.post("/api/projects/B/open")
    assert materials(server) == []


def test_a_note_alone_is_a_change_to_the_project(client, server):
    layer = with_a_note(client, "A")
    server.keeper.save_now()
    before = server.document.revision
    client.post("/api/library/presets/1/apply", json={"operation_id": layer})
    assert server.document.revision > before


def test_notes_of_another_library_are_not_taken(client, server):
    """There setting 1 is something else."""
    with_a_note(client, "A")
    client.post("/api/project/new")
    with server.library._connect() as db:
        db.execute("UPDATE about SET value = 'another'")
    server.library._uid = None
    client.post("/api/projects/A/open")
    assert materials(server) == []


def test_a_file_from_before_the_notes_were_in_it_gets_none(client, server, tmp_path):
    """Those that lay beside the library were about the project before it, and stayed for good."""
    with_a_note(client, "A")
    for body in (None, "[]", '{"library": 1}', '{"library": "%s", "sheets": {"sheet-1": [1]}}'):
        old = tmp_path / "old.zip"
        with zipfile.ZipFile(old, "w") as bundle:
            bundle.writestr("design.svg", "<svg/>")
            if body is not None:
                bundle.writestr("notes.json", body.replace("%s", server.library.uid()))
        with zipfile.ZipFile(old) as bundle:
            server.provenance.import_from(bundle, server.library.uid())
        assert materials(server) == []


def test_saving_does_not_wait_for_a_library_somebody_writes_in(client, server):
    """Before: 5.2 s, and then "database is locked" and nothing saved."""
    with_a_note(client, "A")
    server.library._uid = None
    other = sqlite3.connect(server.library.path)
    other.execute("BEGIN IMMEDIATE")
    began = time.monotonic()
    try:
        assert server.library.uid()
        server.document.touch()
        server.projects.write()
    finally:
        other.close()
    assert time.monotonic() - began < 2


def test_a_new_layer_does_not_get_the_note_of_a_deleted_one(client, server):
    layer = with_a_note(client, "A")
    client.delete(f"/api/design/operations/{layer}")
    assert materials(server) == []
