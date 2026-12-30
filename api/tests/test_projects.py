"""
Projects kept on the server: a folder of .openkerf files and the name of the open one.

Every number a docstring here names was measured on this working copy; a test that
quotes one nobody measured is worse than one that says nothing.
"""
import errno
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from openkerf_api import projects as projects_module
from openkerf_api.edits import DesignError
from openkerf_api.projects import ProjectError, Projects, clean_name
from openkerf_api.server import ApiServer


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "a.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


@pytest.fixture
def projects(server, tmp_path):
    """A Projects bound to the test server's drawing, on a folder of its own."""
    folder = tmp_path / "projects-under-test"
    return Projects(
        folder,
        drawing=server.drawing,
        library=server.library,
        sheets=server.sheets,
        document=server.document,
    )


def _files(projects):
    """The projects in the folder; what starts with a dot is OpenKerf's own record."""
    return sorted(p.name for p in projects.folder.iterdir() if not p.name.startswith("."))


def _draw_two_rects(client):
    client.post("/api/project/new")
    client.post("/api/design/elements", json={"type": "rect", "x_mm": 10, "y_mm": 10, "width_mm": 20, "height_mm": 20})
    client.post("/api/design/elements", json={"type": "rect", "x_mm": 40, "y_mm": 10, "width_mm": 20, "height_mm": 20})


def test_a_name_is_a_file_name():
    assert clean_name("  Kastje groot ") == "Kastje groot"
    assert clean_name("a/b") == "ab"
    assert clean_name("../etc") == "etc"
    assert clean_name(".hidden") == "hidden"
    assert clean_name("naïve") == "naïve"
    assert clean_name("x" * 80) == "x" * 60
    assert clean_name("   ") == ""
    assert clean_name("box_1-2.v3") == "box_1-2.v3"


def test_saving_writes_one_file_that_opens_to_the_same_design(projects, client):
    """
    Measured against the handbook's docs server, with its design on the bed (four
    layers, box panels, a living hinge, text and a QR code): saving took 0.099 s,
    opening it back took 0.023 s, and the file it wrote was 23,357 bytes — about
    23 KB for a design of that size.
    """
    _draw_two_rects(client)
    entry = projects.save("Kastje")
    files = _files(projects)
    assert files == ["Kastje.openkerf"], files
    assert entry["name"] == "Kastje" and entry["current"] is True
    assert zipfile.is_zipfile(projects.folder / "Kastje.openkerf")
    before = client.get("/api/design").json()
    client.post("/api/project/new")
    assert client.get("/api/design").json()["elements"] == []
    projects.open("Kastje")
    after = client.get("/api/design").json()
    assert len(after["elements"]) == len(before["elements"]) == 2
    assert projects.current == "Kastje"


def test_another_projects_name_is_taken(projects, client):
    """There is no "replace it" any more: that threw a project away from a save window."""
    _draw_two_rects(client)
    projects.save("A")
    projects.save("B")
    with pytest.raises(ProjectError) as refused:
        projects.save("A")
    assert refused.value.code == "project.exists"
    assert "A" in str(refused.value)
    assert projects.current == "B"
    # Saving the current project again never asks: that is what Save means.
    projects.save("B")


def test_save_a_copy_goes_on_in_the_copy(projects, client):
    _draw_two_rects(client)
    projects.save("First")
    client.post("/api/design/elements", json={"type": "rect", "x_mm": 70, "y_mm": 10, "width_mm": 5, "height_mm": 5})
    projects.save("Copy")
    assert projects.current == "Copy"
    client.post("/api/design/elements", json={"type": "rect", "x_mm": 90, "y_mm": 10, "width_mm": 5, "height_mm": 5})
    projects.open("First")
    assert len(client.get("/api/design").json()["elements"]) == 3
    projects.open("Copy")
    assert len(client.get("/api/design").json()["elements"]) == 4


def test_a_name_for_an_untitled_project_leaves_no_untitled_one(projects, client):
    _draw_two_rects(client)
    projects.write()
    assert _files(projects) == ["Untitled.openkerf"] and projects.untitled
    projects.save("Kastje")
    assert _files(projects) == ["Kastje.openkerf"] and not projects.untitled


def test_bad_names_are_refused_with_a_sentence(projects, client):
    _draw_two_rects(client)
    for bad in ("", "   ", "../x", "a/b", "." * 3):
        with pytest.raises(ProjectError) as refused:
            projects.save(bad)
        assert refused.value.code == "project.badName", bad
        assert isinstance(refused.value, DesignError)
    assert not projects.folder.exists() or _files(projects) == []


@pytest.mark.parametrize(
    "name", ["Kast v1.", "aux", "Con.2", "a" * 70, 'with "quote"', " lead", "x:y", "a  b"]
)
def test_a_project_is_found_by_the_name_the_list_gives_it(client, server, name):
    """
    Names an earlier version made, and files put in the folder by hand. They were in the
    list, and could not be opened, downloaded, renamed or deleted.
    """
    from urllib.parse import quote

    _draw_two_rects(client)
    client.post("/api/projects/Real")
    data = (server.projects.folder / "Real.openkerf").read_bytes()
    client.post("/api/project/new")
    (server.projects.folder / f"{name}.openkerf").write_bytes(data)
    assert name in [e["name"] for e in client.get("/api/projects").json()]
    at = f"/api/projects/{quote(name, safe='')}"
    assert client.get(f"{at}/export.openkerf").content == data
    assert client.get(f"{at}/preview.svg").status_code == 200
    assert client.post(f"{at}/open").status_code == 200
    # It saves under that name, with a version of it.
    client.post("/api/design/elements/delete", json={"ids": [
        client.get("/api/design").json()["elements"][0]["id"]]})
    assert client.post("/api/project/save").json()["name"] == name
    assert client.get(f"{at}/versions").json()
    undo = client.delete(at).json()["undo"]
    assert name not in [e["name"] for e in client.get("/api/projects").json()]
    assert client.post(f"/api/project/removed/{undo}").json()["name"] == name
    copy = client.post(f"{at}/duplicate").json()["name"]
    assert clean_name(copy) == copy, "a new project has a name that is allowed"
    renamed = client.post(f"{at}/rename", json={"name": "Good name"})
    assert renamed.status_code == 200, renamed.text
    assert client.get("/api/projects/Good name/versions").json()


def test_no_name_leads_out_of_the_folder(projects, client, tmp_path):
    _draw_two_rects(client)
    projects.save("Kastje")
    outside = tmp_path / "outside.openkerf"
    outside.write_bytes((projects.folder / "Kastje.openkerf").read_bytes())
    (projects.folder / "sub").mkdir()
    (projects.folder / "sub" / "inner.openkerf").write_bytes(outside.read_bytes())
    data = outside.read_bytes()
    for name in ("../outside", "..", ".", "", "/", str(outside)[: -len(".openkerf")],
                 "sub/inner", "sub\\inner", "./Kastje", ".open", "Kastje\0"):
        for order in (projects.open, projects.duplicate, projects.delete, projects.file_of,
                      projects.history, projects.preview,
                      lambda n: projects.rename(n, "Else")):
            with pytest.raises(ProjectError):
                order(name)
    assert outside.read_bytes() == data and _files(projects) == ["Kastje.openkerf", "sub"]


def test_a_link_in_the_folder_is_never_written_through(projects, client, tmp_path):
    """
    Somebody who keeps a project elsewhere may have put a link here, and it opens. What is
    written and deleted is the link and never the file it leads to.
    """
    _draw_two_rects(client)
    projects.save("Kastje")
    outside = tmp_path / "outside.openkerf"
    outside.write_bytes((projects.folder / "Kastje.openkerf").read_bytes())
    data = outside.read_bytes()
    (projects.folder / "Link.openkerf").symlink_to(outside)
    projects.open("Link")
    _draw_two_rects(client)
    projects.keep_now()
    assert outside.read_bytes() == data
    projects.delete("Link")
    assert outside.read_bytes() == data


def test_rename_and_delete_leave_nothing_behind(projects, client):
    _draw_two_rects(client)
    projects.save("Old")
    entry = projects.rename("Old", "New")
    assert entry["name"] == "New" and projects.current == "New"
    assert _files(projects) == ["New.openkerf"]
    with pytest.raises(ProjectError) as refused:
        projects.rename("New", "New")
    assert refused.value.code == "project.exists"
    projects.delete("New")
    assert _files(projects) == []
    assert projects.current is None
    with pytest.raises(ProjectError) as missing:
        projects.open("New")
    assert missing.value.code == "project.missing"


def test_the_list_is_read_from_the_folder_every_time(projects, client, tmp_path):
    """
    Measured on the docs server: a file copied into the projects folder by hand, with
    no save through the API at all, showed up in a plain `GET /api/projects` the very
    next time it was asked — nothing here is cached.
    """
    _draw_two_rects(client)
    projects.save("Mine")
    copied = projects.folder / "Copied in by hand.openkerf"
    copied.write_bytes((projects.folder / "Mine.openkerf").read_bytes())
    names = [e["name"] for e in projects.list()]
    assert set(names) == {"Mine", "Copied in by hand"}
    mine = next(e for e in projects.list() if e["name"] == "Mine")
    assert mine["current"] is True and mine["bytes"] > 0
    when = datetime.fromisoformat(mine["saved_at"])
    assert when.tzinfo is not None, mine["saved_at"]


def test_dirty_falls_after_save_and_open(projects, client):
    _draw_two_rects(client)
    assert client.get("/api/design").json()["dirty"] is True
    projects.save("Clean")
    assert client.get("/api/design").json()["dirty"] is False
    client.post("/api/design/elements", json={"type": "rect", "x_mm": 1, "y_mm": 1, "width_mm": 5, "height_mm": 5})
    assert client.get("/api/design").json()["dirty"] is True
    projects.open("Clean")
    assert client.get("/api/design").json()["dirty"] is False


def test_adopting_an_upload_moves_it_in_under_a_free_name(projects, client, tmp_path):
    _draw_two_rects(client)
    projects.save("Board")
    stray = tmp_path / "upload.openkerf"
    stray.write_bytes((projects.folder / "Board.openkerf").read_bytes())
    entry = projects.adopt(stray, "Board")
    assert entry["name"] == "Board 2" and projects.current == "Board 2"
    assert not stray.exists()
    assert _files(projects) == ["Board 2.openkerf", "Board.openkerf"]


def test_adopting_a_sixty_character_name_leaves_room_to_number_it(projects, client, tmp_path):
    """
    Before the fix, numbering a taken name at the full 60 characters wrote a file at 62
    — past `MAX_NAME` — which `open()` and `delete()` (both through `_valid`) then
    refused: an unopenable, undeletable row in the list.
    """
    sixty = "x" * 60
    _draw_two_rects(client)
    projects.save(sixty)
    stray = tmp_path / f"{sixty}.openkerf"
    stray.write_bytes((projects.folder / f"{sixty}.openkerf").read_bytes())
    entry = projects.adopt(stray, sixty)
    assert len(entry["name"]) <= 60, entry["name"]
    assert entry["name"] != sixty
    reopened = projects.open(entry["name"])
    assert reopened["project"]["name"] == entry["name"]
    projects.delete(entry["name"])


def test_saving_survives_a_filesystem_boundary_between_temp_and_the_folder(projects, client, monkeypatch):
    """
    `tempfile.mkdtemp()` (what `export_project` writes into) and `self.folder` both sit
    under the same filesystem in every test here, so a plain `os.replace` between them
    never raises. In the real deployment the projects folder is a mounted volume and the
    system temp directory is the container's own filesystem, so the same move raises
    `OSError(EXDEV)`. This test makes that boundary real without needing two actual
    filesystems: it fails `os.replace` whenever source and destination do not share a
    parent directory, which is exactly the shape of the two directories being different
    mounts.
    """
    _draw_two_rects(client)
    real_replace = projects_module.os.replace

    def crosses_devices(src, dst):
        if Path(src).parent != Path(dst).parent:
            raise OSError(errno.EXDEV, "cross-device link")
        return real_replace(src, dst)

    monkeypatch.setattr(projects_module.os, "replace", crosses_devices)

    entry = projects.save("Across")
    assert entry["name"] == "Across" and projects.current == "Across"
    assert (projects.folder / "Across.openkerf").exists()
    leftovers = [p.name for p in projects.folder.iterdir() if p.name.startswith(".saving-")]
    assert leftovers == [], leftovers

    client.post("/api/project/new")
    projects.open("Across")
    assert len(client.get("/api/design").json()["elements"]) == 2

    names = [e["name"] for e in projects.list()]
    assert names == ["Across"]


def test_adopting_survives_the_same_filesystem_boundary(projects, client, tmp_path, monkeypatch):
    """
    `adopt()` is reached from a live route (`POST /api/project/open`) with a file that
    `self._upload_path` put under a `tempfile.mkdtemp()` directory of its own — the same
    boundary `save()` documents and crosses with a stage-then-rename, and in the deployed
    image just as real here: the upload directory and the projects folder need not share
    a filesystem. Before this test, `adopt()` did a bare `os.replace(path, ...)`, which
    `save()`'s own docstring says raises `OSError(EXDEV)` on exactly that boundary.
    """
    _draw_two_rects(client)
    projects.save("Board")
    real_replace = projects_module.os.replace

    def crosses_devices(src, dst):
        if Path(src).parent != Path(dst).parent:
            raise OSError(errno.EXDEV, "cross-device link")
        return real_replace(src, dst)

    monkeypatch.setattr(projects_module.os, "replace", crosses_devices)

    stray = tmp_path / "upload.openkerf"
    stray.write_bytes((projects.folder / "Board.openkerf").read_bytes())

    entry = projects.adopt(stray, "Board")

    assert entry["name"] == "Board 2" and projects.current == "Board 2"
    assert not stray.exists()
    assert len(client.get("/api/design").json()["elements"]) == 2
    leftovers = [p.name for p in projects.folder.iterdir() if p.name.startswith(".saving-")]
    assert leftovers == [], leftovers


def _headers(server):
    return {"X-OpenKerf-Token": server.token}


def test_the_routes_save_list_open_rename_and_delete(client, server):
    _draw_two_rects(client)
    h = _headers(server)
    saved = client.post("/api/projects/Kastje", headers=h)
    assert saved.status_code == 200, saved.text
    assert saved.json()["name"] == "Kastje"
    assert client.get("/api/design").json()["project"] == {
        "name": "Kastje",
        "saved_at": saved.json()["saved_at"],
        "untitled": False,
        "emptied": None,
        "bed": server.document.bed,
        "keeping": {"state": "saved", "reason": None, "code": None},
    }

    listed = client.get("/api/projects").json()
    assert [e["name"] for e in listed] == ["Kastje"] and listed[0]["current"] is True

    client.post("/api/project/new", headers=h)
    assert client.get("/api/design").json()["project"]["name"] is None

    opened = client.post("/api/projects/Kastje/open", headers=h)
    assert opened.status_code == 200 and opened.json()["project"]["name"] == "Kastje"
    assert len(client.get("/api/design").json()["elements"]) == 2

    renamed = client.post("/api/projects/Kastje/rename", json={"name": "Doos"}, headers=h)
    assert renamed.status_code == 200 and renamed.json()["name"] == "Doos"
    assert client.get("/api/design").json()["project"]["name"] == "Doos"

    gone = client.delete("/api/projects/Doos", headers=h)
    assert gone.status_code == 200
    assert client.get("/api/projects").json() == []
    assert client.get("/api/design").json()["project"]["name"] is None


def test_the_routes_refuse_with_a_code_in_the_header(client, server):
    _draw_two_rects(client)
    h = _headers(server)
    client.post("/api/projects/A", headers=h)
    client.post("/api/projects/B", headers=h)
    refused = client.post("/api/projects/A", headers=h)
    assert refused.status_code == 409
    assert refused.headers["X-OpenKerf-Error"] == "project.exists"
    bad = client.post("/api/projects/..%2Fx", headers=h)
    assert bad.status_code in (400, 404, 409, 422)
    missing = client.post("/api/projects/Nobody/open", headers=h)
    assert missing.status_code == 409 and missing.headers["X-OpenKerf-Error"] == "project.missing"


def test_an_upload_becomes_a_project_and_the_export_carries_its_name(client, server, tmp_path):
    _draw_two_rects(client)
    h = _headers(server)
    client.post("/api/projects/Board", headers=h)
    exported = client.get("/api/project/export.openkerf")
    assert exported.status_code == 200
    assert 'filename="Board.openkerf"' in exported.headers["content-disposition"]
    uploaded = client.post(
        "/api/project/open",
        files={"file": ("Board.openkerf", exported.content, "application/zip")},
        headers=h,
    )
    assert uploaded.status_code == 200, uploaded.text
    assert uploaded.json()["name"] == "Board 2"
    assert sorted(e["name"] for e in client.get("/api/projects").json()) == ["Board", "Board 2"]


def test_every_project_route_that_writes_is_guarded(client):
    """
    Structural, not a 401 walk: the `server`/`client` fixtures bind to loopback, so
    `require_write` never refuses there (see `test_write_actions.py`'s own `local_client`,
    which is bound the same way and is why that suite's guard test reads the dependency
    list instead of firing requests). This asks the same question the same way, scoped to
    the project routes this task adds.
    """
    mutating = [
        route
        for route in client.app.routes
        if route.path.startswith("/api/project")
        and getattr(route, "methods", set()) & {"POST", "PATCH", "PUT", "DELETE"}
    ]
    assert mutating, "there are project write routes"
    for route in mutating:
        names = [getattr(d.call, "__name__", "") for d in route.dependant.dependencies]
        assert "require_write" in names, f"{route.path} has no write guard"


def test_a_deleted_project_comes_back_until_it_is_gone_for_good(client, server):
    _draw_two_rects(client)
    client.post("/api/projects/Kastje")
    client.post("/api/project/save")
    before = client.get("/api/projects/Kastje/versions").json()
    token = client.delete("/api/projects/Kastje").json()["undo"]
    # The open one: its drawing goes off the bed too, or the next change would put the
    # same drawing back in the list as "Untitled".
    assert client.get("/api/design").json()["elements"] == []
    back = client.post(f"/api/project/removed/{token}")
    assert back.json()["name"] == "Kastje"
    assert client.get("/api/projects/Kastje/versions").json() == before != []
    assert len(client.get("/api/design").json()["elements"]) == 2
    token = client.delete("/api/projects/Kastje").json()["undo"]
    assert client.delete(f"/api/project/removed/{token}").status_code == 200
    gone = client.post(f"/api/project/removed/{token}")
    assert gone.headers["X-OpenKerf-Error"] == "project.gone"
    assert list((server.projects.folder / ".removed").iterdir()) == []
    assert client.post("/api/project/removed/..%2f..").status_code in (404, 405, 409)


def test_the_copy_of_a_name_that_ends_in_its_own_number_keeps_it(client):
    """A copy of "Lampenkap 38" was called "Lampenkap 39", which reads as another lamp."""
    _draw_two_rects(client)
    client.post("/api/projects/Lampenkap 38")
    copy = client.post("/api/projects/Lampenkap 38/duplicate").json()["name"]
    assert copy == "Lampenkap 38 2"
    assert client.post(f"/api/projects/{copy}/duplicate").json()["name"] == "Lampenkap 38 3"


@pytest.mark.parametrize("name", ["..", "."])
def test_a_file_called_dots_is_an_ordinary_file(client, name):
    """".." is its own basename, so it was written over the directory above: a 500."""
    svg = b'<svg xmlns="http://www.w3.org/2000/svg" width="20mm" height="20mm"></svg>'
    answer = client.post("/api/job/load", files={"file": (name, svg, "image/svg+xml")})
    assert answer.status_code < 500, answer.text


def test_a_duplicate_and_a_download_do_not_open_anything(client):
    _draw_two_rects(client)
    client.post("/api/projects/Kastje")
    client.post("/api/projects/Kast")
    twin = client.post("/api/projects/Kastje/duplicate").json()
    assert twin["name"] == "Kastje 2"
    assert client.post("/api/projects/Kastje 2/duplicate").json()["name"] == "Kastje 3"
    file = client.get("/api/projects/Kastje/export.openkerf")
    assert file.content[:2] == b"PK"
    assert client.get("/api/design").json()["project"]["name"] == "Kast"


def test_the_picture_travels_in_the_file(client, server):
    _draw_two_rects(client)
    client.post("/api/projects/Kastje")
    picture = client.get("/api/projects/Kastje/preview.svg")
    assert picture.headers["content-type"].startswith("image/svg+xml")
    assert "sandbox" in picture.headers["content-security-policy"]
    assert picture.text.count("<path") >= 1
    assert client.get("/api/projects").json()[0]["picture"] is True


def test_another_drawing_from_this_computer_is_a_new_project(client):
    _draw_two_rects(client)
    client.post("/api/projects/Here")
    svg = (
        b'<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="80mm">'
        b'<rect x="1" y="1" width="20" height="10"/></svg>'
    )
    made = client.post("/api/project/open", files={"file": ("Bord.svg", svg)})
    assert made.status_code == 200, made.text
    assert made.json()["name"] == "Bord"
    assert len(client.get("/api/design").json()["elements"]) == 1
    client.post("/api/projects/Here/open")
    assert len(client.get("/api/design").json()["elements"]) == 2


def test_a_drawing_that_cannot_be_read_leaves_what_is_open_alone(client):
    _draw_two_rects(client)
    client.post("/api/projects/Here")
    refused = client.post("/api/project/open", files={"file": ("no.svg", b"not a drawing")})
    assert refused.status_code >= 400
    state = client.get("/api/design").json()
    assert (state["project"]["name"], len(state["elements"])) == ("Here", 2)
    assert [e["name"] for e in client.get("/api/projects").json()] == ["Here"]


def test_a_running_series_refuses_new_open_and_going_back(client, server):
    _draw_two_rects(client)
    client.post("/api/projects/Plates")
    client.post("/api/project/save")
    version = client.get("/api/projects/Plates/versions").json()[0]["id"]
    client.post("/api/series/attach", json={"kind": "numbers", "first": 1, "last": 5})
    data = server.series._read()
    data["run"] = {"done": [[0, 1]], "started_at": 1}
    server.series._write(data)
    for path in (
        "/api/project/new",
        "/api/projects/Plates/open",
        f"/api/projects/Plates/versions/{version}/restore",
    ):
        refused = client.post(path)
        assert refused.headers["X-OpenKerf-Error"].startswith("series."), path
    assert len(client.get("/api/design").json()["elements"]) == 2


@pytest.fixture
def apart(tmp_path):
    """A folder that keeps capitals apart, as on Linux; on a Mac a small disk of that kind."""
    (tmp_path / "Aa").touch()
    if not (tmp_path / "aa").exists():
        yield tmp_path
        return
    if sys.platform != "darwin":
        pytest.skip("this disk does not tell capitals apart")
    disk, there = tmp_path / "disk.sparseimage", tmp_path / "disk"
    made = subprocess.run(
        ["hdiutil", "create", "-quiet", "-size", "20m", "-type", "SPARSE",
         "-fs", "Case-sensitive HFS+", "-volname", "apart", str(disk)]
    )
    attach = ["hdiutil", "attach", "-quiet", "-nobrowse", "-mountpoint", str(there), str(disk)]
    if made.returncode or subprocess.run(attach).returncode:
        pytest.skip("no disk that tells capitals apart")
    yield there
    subprocess.run(["hdiutil", "detach", "-quiet", "-force", str(there)])


@pytest.mark.parametrize("order", ["rename", "delete"])
def test_a_project_that_differs_only_in_capitals_is_not_the_open_one(
    projects, client, apart, order
):
    """
    Renaming or deleting it took the open project along: that one lost its name or its bed,
    and its drawing was saved over the other.
    """
    projects.folder = apart / "projects"
    projects.versions.folder = projects.folder / ".versions"
    _draw_two_rects(client)
    projects.save("mine")
    other = projects.folder / "Mine.openkerf"
    other.write_bytes((projects.folder / "mine.openkerf").read_bytes())
    before = other.read_bytes()
    client.post("/api/design/elements", json={"type": "rect", "x_mm": 70, "y_mm": 10, "width_mm": 5, "height_mm": 5})
    if order == "rename":
        projects.rename("Mine", "Other")
        assert (projects.folder / "Other.openkerf").read_bytes() == before
    else:
        projects.delete("Mine")
        assert _files(projects) == ["mine.openkerf"]
    assert projects.current == "mine"
    assert len(client.get("/api/design").json()["elements"]) == 3, "still on the bed"
    projects.settle()
    assert "mine.openkerf" in _files(projects)


def test_a_space_behind_the_name_is_still_the_open_project(client):
    """The project went out of the list and stayed on the bed, and came back by itself."""
    _draw_two_rects(client)
    client.post("/api/projects/Mine")
    assert client.delete("/api/projects/Mine%20").status_code == 200
    assert client.get("/api/design").json()["elements"] == []
    assert client.get("/api/design").json()["project"]["name"] is None


def test_the_open_project_can_be_deleted_before_it_has_a_file(projects, client):
    _draw_two_rects(client)
    projects._start("Fresh")
    projects.document.touch()
    projects.delete("Fresh")
    assert projects.current is None and _files(projects) == []


@pytest.mark.parametrize(
    "drawing, empty",
    [
        ("<svg xmlns='http://www.w3.org/2000/svg'/>", True),
        ("<svg xmlns='http://www.w3.org/2000/svg'><pa", False),
        (None, False),
    ],
)
def test_only_a_project_that_can_be_read_is_called_empty(tmp_path, drawing, empty):
    """A damaged one was, and that invites somebody to remove what can still be saved."""
    from openkerf_api.projects import _holds_nothing, _sheets_in

    path = tmp_path / "a.openkerf"
    with zipfile.ZipFile(path, "w") as bundle:
        bundle.writestr("project.json", "{}")
        if drawing is not None:
            bundle.writestr("design.svg", drawing)
    sheets = _sheets_in(path)
    assert (bool(sheets) and all(map(_holds_nothing, sheets.values()))) is empty
