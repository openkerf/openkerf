"""
Two ways work used to disappear without a word, and the names that lost letters.

The first three tests are the table "What goes wrong today" of
`docs/superpowers/specs/2026-12-28-saving-and-opening-design.md`; each failed on 793fb94.
"""

import errno
import os

import pytest
from fastapi.testclient import TestClient

from openkerf_api.projects import ProjectError, clean_name, same_name
from openkerf_api.server import ApiServer


def start(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "a.db")


@pytest.fixture
def server(kernel, tmp_path):
    return start(kernel, tmp_path)


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def rect(client, x=10):
    answer = client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": x, "y_mm": 10, "width_mm": 5, "height_mm": 5},
    )
    assert answer.status_code == 201, answer.text


def restart(kernel, server, tmp_path):
    """Stop, and a new server on the same files with nothing in the tree."""
    server.stop()
    kernel.elements.clear_all()
    return start(kernel, tmp_path)


def shapes(client):
    return len(client.get("/api/design").json()["elements"])


def test_a_restart_brings_back_the_newest_work(kernel, server, client, tmp_path):
    rect(client, 10)
    rect(client, 20)
    client.post("/api/projects/Monitor list")
    rect(client, 30)
    with TestClient(restart(kernel, server, tmp_path).build_app()) as again:
        assert shapes(again) == 3
        assert again.get("/api/design").json()["project"]["name"] == "Monitor list"


@pytest.mark.parametrize("export", ["/api/project/export.openkerf", "/api/design/export.svg"])
def test_an_export_does_not_count_as_saving(client, export):
    rect(client)
    client.post("/api/projects/Kastje")
    rect(client, 30)
    assert client.get(export).status_code == 200
    assert client.get("/api/design").json()["dirty"] is True


@pytest.mark.parametrize(
    "name", ["Café", "Doosje vóór Zoë", "Naambord (2)", "Kerst '26", "日本"]
)
def test_a_name_keeps_its_letters(client, name):
    assert clean_name(name) == name
    rect(client)
    assert client.post(f"/api/projects/{name}").json()["name"] == name
    assert [e["name"] for e in client.get("/api/projects").json()] == [name]


def test_a_restart_brings_back_every_sheet_and_the_one_you_were_on(
    kernel, server, client, tmp_path
):
    rect(client, 10)
    client.post("/api/projects/Two sheets")
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/sheets/sheet-2/activate")
    rect(client, 20)
    rect(client, 30)
    with TestClient(restart(kernel, server, tmp_path).build_app()) as again:
        assert again.get("/api/sheets").json()["active"] == "sheet-2"
        assert shapes(again) == 2
        again.post("/api/sheets/sheet-1/activate")
        assert shapes(again) == 1


def test_only_looking_at_another_sheet_is_remembered_too(kernel, server, client, tmp_path):
    rect(client, 10)
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/projects/Looking")
    client.post("/api/sheets/sheet-2/activate")
    assert client.get("/api/design").json()["dirty"] is False
    with TestClient(restart(kernel, server, tmp_path).build_app()) as again:
        assert again.get("/api/sheets").json()["active"] == "sheet-2"


CHANGES = {
    "a shape": lambda c: rect(c, 40),
    "a new layer": lambda c: c.post("/api/design/operations", json={"type": "cut"}),
    "a layer setting": lambda c: c.patch(
        f"/api/design/operations/{c.get('/api/design').json()['operations'][0]['id']}",
        json={"speed": 7},
    ),
    "a sheet added": lambda c: c.post("/api/sheets", json={"name": "Third"}),
    "a sheet renamed": lambda c: c.patch("/api/sheets/sheet-1", json={"name": "Lid"}),
    "a sheet resized": lambda c: c.patch("/api/sheets/sheet-1", json={"width_mm": 120}),
    "a sheet removed": lambda c: c.delete("/api/sheets/sheet-2"),
    "its material": lambda c: c.patch("/api/sheets/sheet-1", json={"material_id": 1}),
    "its thickness": lambda c: c.patch("/api/sheets/sheet-1", json={"thickness_mm": 3}),
    "the list": lambda c: c.post(
        "/api/series/attach",
        json={"kind": "numbers", "first": 1, "last": 5},
    ),
}


@pytest.mark.parametrize("what", CHANGES)
def test_everything_a_project_file_holds_is_a_change(client, what):
    rect(client)
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/projects/Held")
    assert client.get("/api/design").json()["dirty"] is False
    answer = CHANGES[what](client)
    assert answer is None or answer.status_code < 300, answer.text
    assert client.get("/api/design").json()["dirty"] is True, what


def test_looking_is_not_a_change(client, server):
    rect(client)
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/projects/Looked at")
    ids = [client.get("/api/design").json()["elements"][0]["id"]]
    before = server.document.revision
    for method, path, body in (
        ("GET", "/api/job/estimate", None),
        ("GET", "/api/job/estimate?exact=1", None),
        ("GET", "/api/job/path", None),
        ("POST", "/api/design/clipboard/copy", {"ids": ids}),
        ("POST", "/api/sheets/sheet-2/activate", {}),
        ("POST", "/api/sheets/sheet-1/activate", {}),
        ("POST", "/api/design/generate/preview", {"kind": "polygon", "sides": 5}),
        ("POST", "/api/design/palette", {"color": "#0000ff"}),
        ("GET", "/api/design/export.svg", None),
        ("GET", "/api/project/export.openkerf", None),
    ):
        answer = client.request(method, path, json=body)
        assert answer.status_code < 500, f"{path}: {answer.text}"
        assert server.document.revision == before, path


def test_a_drawing_that_is_different_for_a_moment_is_never_the_one_that_is_saved(client, server):
    """
    What a sheet of a series leaves out is hidden while its time is worked out. A save in
    that window would put the hidden shapes in the file and call it saved.
    """
    import threading

    rect(client)
    inside, on = threading.Event(), threading.Event()

    def burn():
        shape = next(iter(server.kernel.elements.elems()))
        with server.document.aside():
            shape.hidden = True
            inside.set()
            on.wait(5)
            shape.hidden = False

    other = threading.Thread(target=burn)
    other.start()
    inside.wait(5)
    saver = threading.Thread(target=server.keeper.save_now)
    saver.start()
    saver.join(0.2)
    assert saver.is_alive(), "the save should wait until the drawing is back"
    on.set()
    other.join()
    saver.join()
    client.post("/api/project/new")
    client.post("/api/projects/Untitled/open")
    assert not client.get("/api/design").json()["elements"][0]["hidden"]


# --------------------------------------------------------------------- names


def test_what_a_file_name_cannot_hold_goes_out():
    for sign in '/\\:*?"<>|\x00\n\t\x7f':
        assert clean_name(f"a{sign}b") == "ab", repr(sign)
    assert clean_name(".hidden") == "hidden"
    assert clean_name("end. ") == "end"
    assert clean_name("end...") == "end"
    assert clean_name("e\u0301") == "\u00e9"
    assert len(clean_name("é" * 80)) == 60


@pytest.mark.parametrize("name", ["CON", "con.txt", "LPT1", "nul"])
def test_names_windows_keeps_are_refused(client, name):
    rect(client)
    refused = client.post(f"/api/projects/{name}")
    assert refused.status_code == 409
    assert refused.headers["X-OpenKerf-Error"] == "project.badName"


def test_capitals_and_accents_make_no_second_name(client, server):
    assert same_name("Kastje", "kastje")
    assert same_name("Caf\u00e9", "CAFE\u0301")
    rect(client)
    client.post("/api/projects/Kastje")
    client.post("/api/projects/Other")
    refused = client.post("/api/projects/kastje")
    assert refused.headers["X-OpenKerf-Error"] == "project.exists"
    renamed = client.post("/api/projects/Kastje/rename", json={"name": "kastje"})
    assert renamed.status_code == 200, renamed.text
    assert sorted(e["name"] for e in client.get("/api/projects").json()) == ["Other", "kastje"]


def test_a_file_from_a_mac_is_found_under_the_name_you_see(client, server):
    """Copied in by hand, "é" is two characters in the file name; on screen it is one."""
    rect(client)
    client.post("/api/projects/Plain")
    folder = server.projects.folder
    (folder / "Cafe\u0301.openkerf").write_bytes((folder / "Plain.openkerf").read_bytes())
    names = [e["name"] for e in client.get("/api/projects").json()]
    assert "Caf\u00e9" in names
    assert client.post("/api/projects/Caf\u00e9/open").status_code == 200


# ------------------------------------------------------------- not another's work


def test_undo_does_not_bring_the_previous_project_back(client):
    """The engine keeps its undo steps across a load; saved by itself, that mixes two."""
    rect(client, 10)
    rect(client, 20)
    client.post("/api/projects/One")
    client.post("/api/project/new")
    rect(client, 30)
    client.post("/api/projects/Two")
    client.post("/api/projects/One/open")
    client.post("/api/design/undo")
    assert shapes(client) == 2


def test_undo_stays_on_its_own_sheet(client):
    rect(client, 10)
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/sheets/sheet-2/activate")
    client.post("/api/design/undo")
    assert shapes(client) == 0


def test_a_damaged_file_leaves_the_open_project_alone(client, server):
    rect(client)
    client.post("/api/projects/Good")
    whole = (server.projects.folder / "Good.openkerf").read_bytes()
    broken = bytearray(whole)
    middle = len(broken) // 3
    broken[middle : middle + 40] = b"\0" * 40
    (server.projects.folder / "Bad.openkerf").write_bytes(broken)
    refused = client.post("/api/projects/Bad/open")
    assert refused.status_code == 409
    assert refused.headers["X-OpenKerf-Error"] == "project.damaged"
    uploaded = client.post("/api/project/open", files={"file": ("Bad.openkerf", bytes(broken))})
    assert uploaded.headers["X-OpenKerf-Error"] == "project.damaged"
    state = client.get("/api/design").json()
    assert state["project"]["name"] == "Good" and len(state["elements"]) == 1
    assert sorted(e["name"] for e in client.get("/api/projects").json()) == ["Bad", "Good"]


def test_a_project_the_engine_stumbles_over_puts_the_bed_back(client, server, monkeypatch):
    """Past every check, the load itself fails: what was on the bed is on the bed."""
    rect(client)
    client.post("/api/projects/Here")
    client.post("/api/project/new")
    rect(client)
    rect(client, 30)
    client.post("/api/projects/There")
    real = server.commands.run
    failed = []

    def stumble(command):
        if command.startswith("load") and not failed:
            failed.append(command)
            raise RuntimeError("no")
        return real(command)

    monkeypatch.setattr(server.commands, "run", stumble)
    assert client.post("/api/projects/Here/open").status_code == 409
    assert failed
    assert shapes(client) == 2
    assert client.get("/api/design").json()["project"]["name"] == "There"


def test_a_name_that_is_in_a_project_file_cannot_leave_the_folder(client, server, tmp_path):
    import json
    import zipfile

    evil = tmp_path / "evil.openkerf"
    with zipfile.ZipFile(evil, "w") as bundle:
        bundle.writestr("design.svg", "<svg xmlns='http://www.w3.org/2000/svg'/>")
        bundle.writestr("sheets/../../x.svg", "<svg/>")
        bundle.writestr("sheets.json", json.dumps({"sheets": [{"id": "../../x"}]}))
    with pytest.raises(ProjectError) as refused:
        server.projects.adopt(evil, "evil")
    assert refused.value.code == "project.damaged"


def test_opening_puts_no_group_around_the_drawing(kernel, client):
    """Every open and every switch of sheet used to add one, so shapes sank a level a day."""
    two = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="80mm">'
        b'<rect x="1" y="1" width="20" height="10"/><circle cx="50" cy="50" r="9"/></svg>'
    )
    client.post("/api/job/load", files={"file": ("doosje.svg", two, "image/svg+xml")})
    client.post("/api/sheets", json={"name": "Second"})
    client.post("/api/projects/Flat")
    for _ in range(3):
        client.post("/api/projects/Flat/open")
        rect(client, 60)
        client.post("/api/sheets/sheet-2/activate")
        client.post("/api/sheets/sheet-1/activate")
    # The one the file came in with, and it is directly on the drawing.
    groups = [n for n in kernel.elements.elem_branch.flat() if n.type == "group"]
    assert [g.parent.type for g in groups] == ["branch elems"]
    assert shapes(client) == 5


def test_a_layer_without_shapes_comes_back(kernel, server, client, tmp_path):
    rect(client)
    made = client.post("/api/design/operations", json={"type": "raster"}).json()
    client.post("/api/projects/Layers")
    before = {o["id"] for o in client.get("/api/design").json()["operations"]}
    with TestClient(restart(kernel, server, tmp_path).build_app()) as again:
        after = {o["id"] for o in again.get("/api/design").json()["operations"]}
        assert after == before, made


def test_a_disk_error_is_a_sentence(client, server, monkeypatch):
    rect(client)

    def full(*_):
        raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))

    monkeypatch.setattr(server.projects, "_place", full)
    refused = client.post("/api/projects/Full")
    assert refused.status_code == 409
    assert refused.headers["X-OpenKerf-Error"] == "project.notSaved"


# ------------------------------------------- an edit that was answered is in its project


def test_an_edit_during_a_copy_is_not_called_saved(client, server, monkeypatch):
    """
    Eleven shapes on the bed, "Saved", and two after a kill: `_opened` called everything
    saved that had come in since the write.
    """
    rect(client)
    client.post("/api/projects/Kastje")
    real = server.projects._copy

    def meanwhile(source, name):
        copied = real(source, name)
        server.document.touch()
        return copied

    monkeypatch.setattr(server.projects, "_copy", meanwhile)
    monkeypatch.setattr(server.projects, "settle", lambda: None)
    client.post("/api/projects/Copy")
    assert server.document.dirty


def test_an_edit_while_going_back_is_not_called_saved(client, server, monkeypatch):
    rect(client)
    client.post("/api/projects/Kastje")
    first = client.get("/api/projects/Kastje/versions").json()[-1]["id"]
    rect(client, 20)
    client.post("/api/project/save")
    real = server.projects._place

    def meanwhile(source, target):
        server.document.touch()
        real(source, target)

    monkeypatch.setattr(server.projects, "_place", meanwhile)
    client.post(f"/api/projects/Kastje/versions/{first}/restore")
    assert server.document.dirty


SVG = b'''<svg xmlns="http://www.w3.org/2000/svg" width="50mm" height="50mm" viewBox="0 0 50 50">
<rect x="5" y="5" width="30" height="20" stroke="red" fill="none"/></svg>'''


def test_a_file_does_not_give_its_name_to_another_project(client, server, monkeypatch):
    """Four of four times the project that was opened meanwhile was renamed after the file."""
    rect(client)
    client.post("/api/projects/Bee")
    client.post("/api/project/new")
    real = server.commands.load_file

    def slow(path):
        result = real(path)
        server.projects.open("Bee")
        return result

    monkeypatch.setattr(server.commands, "load_file", slow)
    client.post("/api/job/load", files={"file": ("Tekening.svg", SVG, "image/svg+xml")})
    assert server.projects.current == "Bee"
    assert "Bee" in [e["name"] for e in client.get("/api/projects").json()]
