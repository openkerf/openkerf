"""
What one thread writes while another reads: nothing gets lost in between.

Every test here writes for a second with readers beside it. With `Path.write_text` the list
of three sheets was down to one at the second change, and a reader found the file empty.
"""

import json
import threading
import time
from contextlib import contextmanager

import pytest

from openkerf_api.files import write_whole
from openkerf_api.server import ApiServer

SECONDS = 1.0


@contextmanager
def beside(*calls):
    """Run each of `calls` over and over, and raise what one of them raised."""
    stop, wrong = threading.Event(), []

    def again(call):
        while not stop.is_set():
            try:
                call()
            except BaseException as error:
                wrong.append(error)
                return

    threads = [threading.Thread(target=again, args=(call,), daemon=True) for call in calls]
    for thread in threads:
        thread.start()
    try:
        yield
    finally:
        stop.set()
        for thread in threads:
            thread.join(10)
    assert not any(thread.is_alive() for thread in threads), "a thread hangs"
    if wrong:
        raise wrong[0]


def turns():
    end, turn = time.monotonic() + SECONDS, 0
    while time.monotonic() < end:
        turn += 1
        yield turn


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "v.db")


def test_a_reader_never_finds_half_a_file(tmp_path):
    path = tmp_path / "list.json"
    write_whole(path, json.dumps([0] * 5000))
    with beside(*[lambda: json.loads(path.read_text())] * 3):
        for turn in turns():
            write_whole(path, json.dumps([turn] * 5000))
    assert [one.name for one in tmp_path.iterdir()] == ["list.json"]


def test_a_failed_write_leaves_the_old_file(tmp_path):
    path = tmp_path / "list.json"
    write_whole(path, "old")
    with pytest.raises(UnicodeEncodeError):
        write_whole(path, "\ud800")
    assert path.read_text() == "old"
    assert [one.name for one in tmp_path.iterdir()] == ["list.json"]


def test_no_sheet_disappears_while_the_page_asks_for_the_list(server):
    sheets = server.sheets
    sheets.add("Two")
    sheets.add("Three")
    with beside(*[sheets.state] * 3):
        for turn in turns():
            answer = sheets.update("sheet-1", material_id=turn)["sheets"]
            assert [one["name"] for one in answer] == ["Sheet 1", "Two", "Three"]
            assert answer[0]["material_id"] == turn
    assert turn > 1


def test_removing_a_material_and_renaming_a_sheet_both_last(server):
    """The library writes in the same list, from a thread of its own."""
    sheets, library = server.sheets, server.library
    sheets.add("Two")
    sheets.update("sheet-1", material_id=1)
    names = iter(range(10**9))
    with beside(lambda: sheets.update("sheet-2", name=f"Name {next(names)}"), sheets.state):
        for turn in turns():
            assert library._repoint_sheets(turn, turn + 1) == 1
            assert sheets.state()["sheets"][0]["material_id"] == turn + 1
    assert turn > 1


def test_the_list_answers_while_a_removed_sheet_makes_way(server, monkeypatch):
    """
    The status asks for the list on the loop that Stop needs as well. Measured with a load of
    3 s: with the list locked for that long, an answer took 2.52 s; now 0.01 s.
    """
    sheets = server.sheets
    sheets.add("Two")
    answered = threading.Event()

    def slow(sheet_id):
        threading.Thread(target=lambda: (sheets.state(), answered.set()), daemon=True).start()
        assert answered.wait(5), "the list waits for the sheet that is loading"

    monkeypatch.setattr(sheets, "_load", slow)
    assert [one["name"] for one in sheets.remove("sheet-1")["sheets"]] == ["Two"]


def test_a_disk_that_refuses_is_not_an_empty_list(server, monkeypatch):
    sheets = server.sheets
    sheets.add("Two")
    with monkeypatch.context() as patch:
        def refuse(self, *args, **kwargs):
            raise OSError(24, "Too many open files")

        patch.setattr(type(sheets.index_path), "read_text", refuse)
        with pytest.raises(OSError):
            sheets.state()
    assert [one["name"] for one in sheets.state()["sheets"]] == ["Sheet 1", "Two"]


def test_a_list_that_cannot_be_read_is_kept_beside_the_new_one(server):
    sheets = server.sheets
    sheets.state()
    sheets.index_path.write_text('[{"id": "sheet-1", "na')
    assert len(sheets.state()["sheets"]) == 1
    kept = sheets.index_path.with_suffix(".unreadable")
    assert kept.read_text() == '[{"id": "sheet-1", "na'


def test_a_material_that_goes_is_a_change_to_the_project(server):
    """The project kept the material that was merged away, and came back with it."""
    library, sheets, document = server.library, server.sheets, server.document
    old, new = (library.add_material(name)["id"] for name in ("Berken", "Birch"))
    sheets.update("sheet-1", material_id=old)
    document.clean(document.revision)
    library.merge_material(old, new)
    assert sheets.active()["material_id"] == new
    assert document.revision != document.saved_revision
