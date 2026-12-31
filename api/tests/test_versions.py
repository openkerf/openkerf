"""Previous versions: when one is kept, which go, and going back without losing anything."""

import os
import zipfile
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from openkerf_api import versions as versions_module
from openkerf_api.server import ApiServer
from openkerf_api.versions import Versions


class Clock:
    def __init__(self):
        self.now = datetime(2026, 12, 28, 12).timestamp()

    def __call__(self):
        return self.now


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "a.db")


@pytest.fixture
def clock(server):
    clock = Clock()
    server.projects.clock = server.projects.versions.clock = clock
    server.keeper.clock = clock
    server.keeper._not_before = 0.0
    return clock


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def rect(client, x=10):
    client.post(
        "/api/design/elements",
        json={"type": "rect", "x_mm": x, "y_mm": 10, "width_mm": 5, "height_mm": 5},
    )


def shapes(client):
    return len(client.get("/api/design").json()["elements"])


def versions(client, name="Kastje"):
    answer = client.get(f"/api/projects/{name}/versions")
    assert answer.status_code == 200, answer.text
    return answer.json()


def saved_after(client, server, clock, seconds=2):
    clock.now += seconds
    server.keeper.tick()


# ------------------------------------------------------------- when


def test_the_first_change_after_opening_keeps_what_was_there(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    client.post("/api/project/new")
    for old in server.projects.versions._files("Kastje"):
        old.unlink()
    client.post("/api/projects/Kastje/open")
    assert versions(client) == []
    rect(client, 20)
    saved_after(client, server, clock)
    kept = versions(client)
    assert len(kept) == 1
    client.post(f"/api/projects/Kastje/versions/{kept[0]['id']}/restore")
    assert shapes(client) == 1


def test_at_most_one_in_ten_minutes_while_working(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    start = len(versions(client))
    for minute in range(31):
        rect(client, minute + 1)
        saved_after(client, server, clock, 60)
    assert len(versions(client)) - start == 3


def test_save_keeps_one(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    before = len(versions(client))
    rect(client, 20)
    client.post("/api/project/save")
    assert len(versions(client)) == before + 1
    # The same state twice is one version.
    client.post("/api/project/save")
    assert len(versions(client)) == before + 1


def test_emptying_a_named_project_keeps_the_filled_one(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    rect(client, 20)
    saved_after(client, server, clock)
    client.post("/api/design/clear")
    saved_after(client, server, clock)
    newest = versions(client)[0]["id"]
    client.post(f"/api/projects/Kastje/versions/{newest}/restore")
    assert shapes(client) == 2


def test_a_file_changed_from_outside_is_kept_before_it_is_written_over(client, server, clock):
    rect(client)
    client.post("/api/projects/Other")
    folder = server.projects.folder
    theirs = (folder / "Other.openkerf").read_bytes()
    rect(client, 20)
    client.post("/api/projects/Kastje")
    before = {v["id"] for v in versions(client)}
    (folder / "Kastje.openkerf").write_bytes(theirs)
    rect(client, 40)
    saved_after(client, server, clock)
    new = [v for v in versions(client) if v["id"] not in before]
    assert len(new) == 1
    assert (folder / ".versions" / "Kastje" / f"{new[0]['id']}.openkerf").read_bytes() == theirs


@pytest.mark.parametrize("age", [timedelta(hours=1), timedelta(days=3), timedelta(days=40)])
def test_an_old_file_from_outside_is_kept_too_when_there_are_twenty(client, server, clock, age):
    """
    `cp -p`, a backup and a sync program keep the date of the file. Sorted by that date it
    was the oldest of twenty-one, so tidying up removed it straight away.
    """
    rect(client)
    client.post("/api/projects/Other")
    folder = server.projects.folder
    theirs = (folder / "Other.openkerf").read_bytes()
    client.post("/api/projects/Kastje")
    for n in range(22):
        rect(client, 20 + n)
        clock.now += 1
        client.post("/api/project/save")
    assert len(versions(client)) == 21, "twenty, and the last of today before those"
    (folder / "Kastje.openkerf").write_bytes(theirs)
    then = clock.now - age.total_seconds()
    os.utime(folder / "Kastje.openkerf", (then, then))
    rect(client, 60)
    saved_after(client, server, clock, 60)
    newest = versions(client)[0]["id"]
    assert (folder / ".versions" / "Kastje" / f"{newest}.openkerf").read_bytes() == theirs


def test_a_clock_that_was_set_back_does_not_change_the_order(shelf):
    store, clock, _ = shelf
    now = datetime.fromtimestamp(clock.now)
    first = put(shelf, "K", now, "first")
    second = put(shelf, "K", now - timedelta(days=2), "second")
    assert [v["id"] for v in store.list("K")] == [second, first]


def test_the_shapes_on_the_bed_are_kept_when_somebody_replaced_the_file(client, server, clock):
    """Nothing was changed since saving, so leaving wrote nothing: they were in no file."""
    rect(client)
    client.post("/api/projects/Kastje")
    theirs = (server.projects.folder / "Kastje.openkerf").read_bytes()
    rect(client, 20)
    saved_after(client, server, clock)
    (server.projects.folder / "Kastje.openkerf").write_bytes(theirs)
    client.post("/api/project/new")
    client.post("/api/projects/Kastje/open")
    assert shapes(client) == 2
    kept = {server.projects.versions.path("Kastje", v["id"]).read_bytes() for v in versions(client)}
    assert theirs in kept


# ------------------------------------------------------------- going back


def test_going_back_can_be_undone_the_same_way(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    first = versions(client)[0]["id"]
    clock.now += 5
    rect(client, 20)
    rect(client, 30)  # not saved by hand, not even written yet
    restored = client.post(f"/api/projects/Kastje/versions/{first}/restore")
    assert restored.status_code == 200, restored.text
    assert shapes(client) == 1
    project = client.get("/api/design").json()["project"]
    assert (project["name"], project["keeping"]["state"]) == ("Kastje", "saved")
    present = next(v for v in versions(client) if v["id"] != first)
    client.post(f"/api/projects/Kastje/versions/{present['id']}/restore")
    assert shapes(client) == 3


def test_a_version_as_a_copy_leaves_the_project_alone(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    first = versions(client)[0]["id"]
    rect(client, 20)
    made = client.post(f"/api/projects/Kastje/versions/{first}/copy").json()
    assert made["name"] == "Kastje 2" and made["current"] is True
    assert shapes(client) == 1
    client.post("/api/projects/Kastje/open")
    assert shapes(client) == 2


def test_a_damaged_version_leaves_the_work_alone(client, server, clock):
    rect(client)
    client.post("/api/projects/Kastje")
    first = versions(client)[0]["id"]
    rect(client, 20)
    server.projects.versions.path("Kastje", first).write_bytes(b"PK no")
    refused = client.post(f"/api/projects/Kastje/versions/{first}/restore")
    assert refused.status_code == 409
    assert shapes(client) == 2
    client.post("/api/projects/Kastje/open")
    assert shapes(client) == 2


def test_the_picture_of_a_version(client):
    rect(client)
    client.post("/api/projects/Kastje")
    id = versions(client)[0]["id"]
    assert client.get(f"/api/projects/Kastje/versions/{id}/preview.svg").text.startswith("<svg")
    gone = client.get("/api/projects/Kastje/versions/20200101T000000-000000/preview.svg")
    assert gone.headers["X-OpenKerf-Error"] == "project.versionMissing"


# ------------------------------------------------------------- which stay


@pytest.fixture
def shelf(tmp_path):
    clock = Clock()
    return Versions(tmp_path / ".versions", clock=clock), clock, tmp_path


def put(shelf, name, moment, text):
    """Saved at `moment`, and kept then."""
    versions, clock, folder = shelf
    file = folder / "work.openkerf"
    file.write_text(text)
    os.utime(file, (moment.timestamp(), moment.timestamp()))
    now, clock.now = clock.now, moment.timestamp()
    try:
        return versions.keep(name, file)
    finally:
        clock.now = now


def test_the_newest_twenty_and_one_of_each_of_fourteen_days(shelf):
    versions, clock, _ = shelf
    now = datetime.fromtimestamp(clock.now)
    for days in range(30, 0, -1):
        for hour in (9, 10, 11):
            put(shelf, "K", (now - timedelta(days=days)).replace(hour=hour), f"{days} {hour}")
    for minute in range(25):
        put(shelf, "K", now - timedelta(minutes=30 - minute), f"now {minute}")
    versions.tidy()
    kept = [datetime.fromisoformat(v["saved_at"]).astimezone() for v in versions.list("K")]
    today = [m for m in kept if m.date() == now.date()]
    older = [m for m in kept if m.date() != now.date()]
    assert len(today) == 21, "twenty, and the last of today of what is older than those"
    assert len(older) == 13 and {m.hour for m in older} == {11}
    assert min(older).date() == (now - timedelta(days=13)).date()


def test_the_limit_for_all_projects_takes_the_oldest_and_leaves_each_its_newest(shelf, monkeypatch):
    versions, clock, _ = shelf
    monkeypatch.setattr(versions_module, "KEEP_BYTES", 1000)
    now = datetime.fromtimestamp(clock.now)
    put(shelf, "Old", now - timedelta(hours=9), "o" * 400)
    for hour in (5, 4, 3, 2):
        put(shelf, "New", now - timedelta(hours=hour), str(hour) * 300)
    assert len(versions.list("Old")) == 1
    kept = [v["saved_at"] for v in versions.list("New")]
    # Three older ones of 300, and the last one does not count.
    assert len(kept) == 4 and kept == sorted(kept, reverse=True)
    monkeypatch.setattr(versions_module, "KEEP_BYTES", 700)
    versions.tidy()
    assert [v["saved_at"] for v in versions.list("New")] == kept[:3]


def test_one_large_project_that_cannot_shrink_costs_the_others_nothing(shelf, monkeypatch):
    """Nine of the ten versions of the small project went, and it did not help."""
    versions, clock, _ = shelf
    monkeypatch.setattr(versions_module, "KEEP_BYTES", 5000)
    now = datetime.fromtimestamp(clock.now)
    for n in range(10):
        put(shelf, "Small", now - timedelta(hours=30, minutes=-n), f"{n:010}")
    put(shelf, "Photos", now, "p" * 5200)
    assert len(versions.list("Small")) == 10


def test_a_project_full_of_photos_costs_only_its_own_history(shelf, monkeypatch):
    """By age alone nine of the ten versions of the small project went, and none of these."""
    versions, clock, _ = shelf
    monkeypatch.setattr(versions_module, "KEEP_BYTES", 5000)
    now = datetime.fromtimestamp(clock.now)
    for n in range(10):
        put(shelf, "Small", now - timedelta(hours=30, minutes=-n), f"{n:010}")
    for n in range(8):
        put(shelf, "Photos", now - timedelta(minutes=30 - n), str(n) * 1100)
    assert len(versions.list("Small")) == 10
    # The last one, and four older ones of 1,100.
    assert len(versions.list("Photos")) == 5


def test_versions_go_along_with_a_rename_and_away_with_a_delete(client, server):
    rect(client)
    client.post("/api/projects/Kastje")
    kept = versions(client)
    client.post("/api/projects/Kastje/rename", json={"name": "Doos"})
    assert versions(client, "Doos") == kept
    token = client.delete("/api/projects/Doos").json()["undo"]
    client.delete(f"/api/project/removed/{token}")
    assert not (server.projects.folder / ".versions" / "Doos").exists()


def test_a_version_is_a_whole_project_file(client, server):
    rect(client)
    client.post("/api/projects/Kastje")
    path = server.projects.versions.path("Kastje", versions(client)[0]["id"])
    with zipfile.ZipFile(path) as bundle:
        assert {"design.svg", "sheets.json", "project.json", "preview.svg"} <= set(bundle.namelist())
