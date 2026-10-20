"""
Reading a Ruida controller, read-only: the session's reply matcher, the address table,
`RuidaLink.read_*` against the engine's emulator, and the `/api/controller/*` routes.

Nothing here writes to a controller. The one guard that says so for all of it is
`test_nothing_but_reads_reaches_the_controller`: every datagram the peer received from
the link is an ENQ probe, `DA 00 <address>` or `E8 01 <n>`.

The emulator lists its stored files with an unsorted `glob` (`ruida/emulator.py:786`),
so file names are compared as a set. It answers 100 for every file's run time
(`:1483-1484`) and `MEERK40T` for the mainboard version (`:1469-1470`). Every peer keeps
its files in a temporary directory of its own (`ruida_peer.py`); none of these tests
touches the user's MeerK40t directory.
"""

import re
import threading
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from openkerf_api import link as link_module
from openkerf_api.ruida import framing, memory
from openkerf_api.ruida.link import (
    READING,
    READING_BEFORE_JOB,
    LineBusy,
    ReadInterrupted,
    RuidaLink,
    _Job,
)
from openkerf_api.server import ApiServer
from ruida_peer import ruida_peer
from test_ruida_session_own import FakeTransport, framed, make_session

ACK = bytes([framing.ACK])
STATUS = b"\x04\x00"
STATUS_READ = framing.GET_SETTING + STATUS
FAST = dict(listen_port=0, reply_seconds=0.3, poll_seconds=0.02)


def wait_for(predicate, timeout=2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.005)
    raise AssertionError("Timed out waiting")


# -- the session: an explicit expected reply ------------------------------------------


@pytest.fixture
def transport():
    return FakeTransport()


@pytest.fixture
def session(transport):
    session = make_session(transport)
    session.open()
    wait_for(lambda: session.connected)
    yield session
    session.shutdown()


def test_a_memory_read_without_a_matcher_still_wants_exactly_nine_bytes(session, transport):
    """The default is `framing.expected_reply`: DA 01 <address> and nine bytes, as before.
    A longer datagram with the same prefix is dropped and the read times out."""
    assert framing.expected_reply(STATUS_READ) == framing.ExpectedReply(
        framing.SETTING_REPLY + STATUS, 9)
    assert framing.expected_reply(STATUS_READ + b"\x00") is None
    assert framing.expected_reply(b"\xe8\x01\x00\x01") is None
    nine = framing.SETTING_REPLY + STATUS + b"\x00\x00\x00\x00\x16"
    transport.respond = lambda data: [ACK, nine] if data == framed(STATUS_READ) else [ACK]
    assert session.write(STATUS_READ).result(2) == nine
    transport.respond = lambda data: ([ACK, framing.SETTING_REPLY + STATUS + b"LONGER\x00"]
                                      if data == framed(STATUS_READ) else [ACK])
    dropped = session.dropped
    with pytest.raises(TimeoutError):
        session.write(STATUS_READ).result(2)
    assert session.dropped == dropped + 1


def test_a_file_name_comes_back_whatever_its_length(session, transport):
    request, expect = framing.file_name(3)
    assert request == b"\xe8\x01\x00\x03"
    answer = request + b"BOX\x00"
    transport.respond = lambda data: [ACK, answer] if data == framed(request) else [ACK]
    assert session.write(request, expect=expect).result(2) == answer
    longer = request + b"SIGNLONG\x00"
    transport.respond = lambda data: [ACK, longer] if data == framed(request) else [ACK]
    assert session.write(request, expect=expect).result(2) == longer


def test_the_answer_for_another_file_is_not_this_files_answer(session, transport):
    request, expect = framing.file_name(3)
    other = framing.file_name(4)[0] + b"OTHER\x00"
    transport.respond = lambda data: [ACK, other] if data == framed(request) else [ACK]
    with pytest.raises(TimeoutError):
        session.write(request, expect=expect).result(2)


@pytest.mark.parametrize("answer", [b"MEERK40T\x00", b"\x00\x00\x00\x01\x02"],
                         ids=["string", "nine-bytes"])
def test_the_firmware_read_takes_a_string_or_five_value_bytes(session, transport, answer):
    request, expect = framing.string_setting(memory.wire(memory.FIRMWARE))
    assert request == b"\xda\x00\x05\x7f"
    reply = framing.SETTING_REPLY + b"\x05\x7f" + answer
    transport.respond = lambda data: [ACK, reply] if data == framed(request) else [ACK]
    assert session.write(request, expect=expect).result(2) == reply


def test_an_answer_glued_to_the_ack_is_taken(session, transport):
    request, expect = framing.file_name(1)
    answer = request + b"A\x00"
    transport.respond = lambda data: [ACK + answer] if data == framed(request) else [ACK]
    assert session.write(request, expect=expect).result(2) == answer


def test_an_answer_that_comes_well_after_the_ack_is_waited_for(session, transport):
    session.reply_seconds = 2
    request, expect = framing.file_name(2)
    transport.respond = lambda data: [ACK]
    future = session.write(request, expect=expect)
    wait_for(lambda: session.acks >= 2)
    time.sleep(0.1)
    assert not future.done() and session.busy
    transport.incoming.put(request + b"LATE\x00")
    assert future.result(2) == request + b"LATE\x00"
    assert not session.busy


def test_an_acknowledged_unanswered_name_read_fails_only_itself(session, transport):
    request, expect = framing.file_name(9)
    probes, generation = session.probes, session.generation
    transport.respond = lambda data: [ACK]
    with pytest.raises(TimeoutError):
        session.write(request, expect=expect).result(2)
    assert (session.probes, session.generation) == (probes, generation)
    assert session.connected
    assert session.write(b"next").result(2) is None


# -- the address table ----------------------------------------------------------------


@pytest.mark.parametrize("address, pair", [
    (0x200, "04 00"), (0x2FE, "05 7e"), (0x026, "00 26"), (0x205, "04 05"),
    (0x391, "07 11"), (memory.file_time(1), "07 11"), (memory.file_time(112), "08 00"),
])
def test_one_notation_decoded_in_code_and_encoded_on_the_wire(address, pair):
    """`07 10+n` on the low byte would give `07 80` for n = 112; encode14 carries."""
    assert memory.wire(address).hex(" ") == pair
    assert (memory.wire(address)[0] << 7) | memory.wire(address)[1] == address


def test_the_locks_are_in_the_table_and_never_read():
    locked = {e.address for e in memory.TABLE if e.access == "locked"}
    assert locked == set(range(0x181, 0x188)) | {0x591}
    assert not locked & {e.address for e in memory.readable()}
    for address in locked:
        with pytest.raises(ValueError):
            memory.wire(address)


def test_every_entry_is_well_formed():
    keys = [e.key for e in memory.TABLE]
    addresses = [e.address for e in memory.TABLE]
    assert len(set(keys)) == len(keys)
    assert len(set(addresses)) == len(addresses)
    for e in memory.TABLE:
        assert e.decoder in memory.DECODERS
        assert e.access in memory.ACCESS
        assert e.confidence in memory.CONFIDENCE
        assert e.group in memory.GROUPS or e.access == "locked"
        if not e.unit_certain:
            assert e.unit is None, e.key
    # The units nobody has settled are not given as certain.
    for key in ("laser1.min_power", "laser1.max_power", "laser1.pwm_frequency",
                "laser2.min_power", "laser2.max_power", "laser2.pwm_frequency"):
        entry = memory.by_key(key)
        assert not entry.unit_certain and entry.unit is None and entry.unit_candidates


def test_decoding_a_string_and_a_number():
    prefix = framing.SETTING_REPLY + b"\x05\x7f"
    assert memory.decode("string", prefix + b"MEERK40T\x00") == "MEERK40T"
    assert memory.decode("string", prefix + b"V1.2\x00") == "V1.2"
    assert memory.decode("string", prefix + b"\x00\x00\x00\x01\x02") == "0x82"
    from meerk40t.ruida.rdjob import encode32

    assert memory.decode("u35", prefix + encode32(320000)) == 320000
    assert memory.decode("s35", prefix + b"\x7f\x7f\x7f\x7f\x7f") == -1
    with pytest.raises(ValueError):
        memory.decode("u35", prefix + b"\x00\x00")


# -- the link against the emulator ----------------------------------------------------


@pytest.fixture
def peer():
    with ruida_peer() as p:
        (p.files / "box.rd").write_bytes(b"")
        (p.files / "Sign-Long-Name.rd").write_bytes(b"")
        yield p


@pytest.fixture
def link(peer):
    link = RuidaLink(SimpleNamespace(address="127.0.0.1", magic=0x88),
                     send_port=peer.send_port, **FAST)
    assert link.connect()["state"] == "connected"
    yield link
    link.close()


def _sent_by_link(peer) -> list[bytes]:
    return [r.payload for r in peer.received if r.checksum_ok]


def _quiet(link):
    """The monitor held off and the line idle, so a peer pattern counts only our reads."""
    link.monitor.pause()
    wait_for(lambda: not link.session.busy)


def test_the_stored_files_with_their_names_and_run_times(link, peer):
    answer = link.read_files()
    files = answer["files"]
    assert files["count"] == 2 and files["missing"] is None and not files["truncated"]
    assert {f["name"] for f in files["files"]} == {"BOX", "SIGN-LON"}
    assert [f["number"] for f in files["files"]] == [1, 2]
    assert all(f["run_time_raw"] == 100 for f in files["files"])
    assert all(f["missing"] == {"name": None, "run_time": None} for f in files["files"])
    assert files["run_time_unit_certain"] is False
    assert (answer["asked"], answer["answered"], answer["unanswered"]) == (5, 5, 0)
    assert answer["warning"] is None


def test_no_files_is_an_empty_list(link, peer):
    for path in peer.files.iterdir():
        path.unlink()
    files = link.read_files()["files"]
    assert files["count"] == 0 and files["files"] == []


def test_the_file_list_stops_at_the_cap(link, peer):
    link.FILE_CAP = 1
    files = link.read_files()["files"]
    assert files["count"] == 2 and files["truncated"] and len(files["files"]) == 1


def test_identity_reads_the_card_and_the_version_string(link, peer):
    peer.memory[b"\x05\x7e"] = 0x65106510
    identity = link.read_identity()["identity"]
    assert identity == {"card_id": 0x65106510, "card_id_hex": "0x65106510",
                        "model": "RDC6442S", "firmware": "MEERK40T",
                        "missing": {"card_id": None, "firmware": None}}


def test_every_readable_parameter_once_in_table_order(link, peer):
    peer.memory[b"\x00\x13"] = 800
    answer = link.read_parameters()
    parameters = answer["parameters"]
    assert [p["key"] for p in parameters] == [e.key for e in memory.readable()]
    by_key = {p["key"]: p for p in parameters}
    assert by_key["work.x_range"]["value"] == 320000
    assert by_key["work.x_range"]["unit"] == "µm"
    assert by_key["work.x_range"]["wire"] == "00 26"
    assert by_key["work.x_range"]["address"] == "0x026"
    assert by_key["motion.idle_speed"]["value"] == 200000
    power = by_key["laser1.max_power"]
    assert (power["raw"], power["value"], power["unit"], power["unit_certain"]) == (
        800, 800, None, False)
    assert power["unit_candidates"] == ["%", "‰"]
    assert by_key["firmware"]["value"] == "MEERK40T" and by_key["firmware"]["raw"] is None
    assert all(p["missing"] is None for p in parameters)
    assert answer["asked"] == len(memory.readable())
    sent = _sent_by_link(peer)
    for entry in memory.readable():
        assert framing.GET_SETTING + entry.wire() in sent


def test_the_monitor_is_paused_for_the_read_and_resumed_after(link, peer):
    monitor = link.monitor
    wait_for(lambda: monitor.answers >= 3)
    seen = []
    original = monitor.pause

    def pause():
        original()
        seen.append(len(peer.received))

    monitor.pause = pause
    link.read_parameters()
    after = len(peer.received)
    ours = {framing.GET_SETTING + e.wire() for e in memory.readable()}
    during = [r.payload for r in peer.received[seen[0]:after] if r.checksum_ok]
    # At most one status read was already on the line when the pause came.
    strays = [p for p in during if p not in ours]
    assert len(strays) <= 1, strays
    assert not monitor.paused
    polls = monitor.polls
    wait_for(lambda: monitor.polls > polls + 2)


def test_a_read_is_refused_during_an_upload_a_job_a_move_and_another_read(link, peer):
    heard = len(peer.received)
    link._file.acquire()
    try:
        for flag, use in (("_uploading", "uploading"), ("_reading", "reading"),
                          (None, "moving")):
            if flag:
                setattr(link, flag, True)
            with pytest.raises(LineBusy) as refused:
                link.read_identity()
            assert refused.value.use == use
            if flag:
                setattr(link, flag, False)
        link._job = _Job("burn", 3)
        with pytest.raises(LineBusy) as refused:
            link.read_files()
        assert refused.value.use == "burning"
        link._job = None
    finally:
        link._file.release()
    link.monitor.pause()
    assert not any(r.payload[:2] == b"\xe8\x01" for r in peer.received[heard:])
    assert all(r.payload == STATUS_READ or r.payload[:2] == b"\xda\x00"
               for r in peer.received[heard:])


def test_a_move_and_a_job_are_refused_while_the_controller_is_read(link):
    link._file.acquire()
    link._reading = True
    try:
        with pytest.raises(ConnectionError, match=re.escape(READING)):
            link.move_by(1, 0)
        with pytest.raises(ConnectionError, match=re.escape(READING_BEFORE_JOB)):
            link.start_job(b"\xd8\x00")
    finally:
        link._reading = False
        link._file.release()


def test_one_unanswered_read_marks_that_item_and_the_rest_goes_on(link, peer):
    _quiet(link)
    peer.swallow_replies((False, True))
    clients = len(link.monitor.second_client._reads)
    answer = link.read_identity()
    identity = answer["identity"]
    assert identity["card_id"] == 0x65006500 and identity["model"] is None
    assert identity["firmware"] is None
    assert identity["missing"] == {"card_id": None, "firmware": "unanswered"}
    assert (answer["asked"], answer["answered"], answer["unanswered"]) == (2, 1, 1)
    assert answer["warning"] is None
    # The monitor's second-client window is fed by the monitor alone.
    assert len(link.monitor.second_client._reads) == clients
    assert link.connection()["state"] == "connected"


def test_a_controller_that_stops_answering_is_given_up_with_a_warning(link, peer):
    """With every answer lost: five unanswered reads at 0.3 s, then the rest skipped."""
    _quiet(link)
    peer.swallow_replies((True,))
    started = time.monotonic()
    answer = link.read_parameters()
    took = time.monotonic() - started
    missing = [p["missing"] for p in answer["parameters"]]
    assert missing[:5] == ["unanswered"] * 5
    assert set(missing[5:]) == {"skipped"}
    assert answer["asked"] == 5 and answer["unanswered"] == 5
    assert answer["warning"]["code"] == "controller.secondClient"
    assert answer["warning"]["unanswered"] == 5
    assert took < 5 * 0.3 + 1.0


def test_past_the_deadline_nothing_more_is_asked(link, peer):
    link.READ_SECONDS = 0
    answer = link.read_parameters()
    assert answer["asked"] == 0
    assert {p["missing"] for p in answer["parameters"]} == {"deadline"}


def test_a_missing_ack_ends_the_read_with_nothing(link, peer):
    _quiet(link)
    peer.drop_ack_next(1)
    with pytest.raises(ReadInterrupted):
        link.read_identity()
    assert not link._reading and link._file.acquire(blocking=False)
    link._file.release()
    wait_for(lambda: link.connection()["state"] == "connected")


def test_nothing_but_reads_reaches_the_controller(link, peer):
    """Every datagram the link sent: ENQ, DA 00 <address> or E8 01 <n> — never DA 01,
    E8 00, E8 03, E8 04 or E5."""
    link.read_identity()
    link.read_parameters()
    link.read_files()
    link.read_controller()
    link.monitor.stop()
    sent = _sent_by_link(peer)
    assert sent
    for payload in sent:
        assert (payload == bytes([framing.ENQ])
                or len(payload) == 4 and payload[:2] in (b"\xda\x00", b"\xe8\x01")), \
            payload.hex()
        assert payload[:2] not in (b"\xda\x01", b"\xe8\x00", b"\xe8\x03", b"\xe8\x04")
        assert payload[:1] != b"\xe5"
    # The files are where they were.
    assert sorted(p.name for p in peer.files.iterdir()) == ["Sign-Long-Name.rd", "box.rd"]


# -- the routes -----------------------------------------------------------------------


@pytest.fixture
def client(kernel, tmp_path, peer, monkeypatch):
    monkeypatch.setattr(
        link_module.Links, "_make",
        lambda self, device: RuidaLink(device, send_port=peer.send_port, listen_port=0,
                                       reply_seconds=0.3, poll_seconds=0.05))
    server = ApiServer(kernel, library_path=tmp_path / "d.db")
    with TestClient(server.build_app()) as c:
        c.server = server
        yield c
    server.links.close()


def _ruida(client, kernel):
    made = client.post("/api/machines", json={"info": "ruida-beta"})
    assert made.status_code == 201, made.text
    kernel.device.address = "127.0.0.1"


def test_the_capability_says_ruida_only(client, kernel):
    assert client.get("/api/capabilities").json()["controller"] == {
        "files": False, "parameters": False}
    _ruida(client, kernel)
    assert client.get("/api/capabilities").json()["controller"] == {
        "files": True, "parameters": True}


def test_refused_when_not_a_ruida_and_when_not_connected(client, kernel):
    answer = client.get("/api/controller/files")
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "controller.notRuida"
    _ruida(client, kernel)
    for route in ("identity", "parameters", "files", "backup"):
        answer = client.get(f"/api/controller/{route}")
        assert answer.status_code == 409, route
        assert answer.headers["X-OpenKerf-Error"] == "controller.notConnected"
        assert "Connect first." in answer.json()["detail"]


def test_the_routes_read_through_the_link(client, kernel, peer):
    _ruida(client, kernel)
    peer.memory[b"\x05\x7e"] = 0x65106510
    assert client.post("/api/machine/connect").status_code == 200
    identity = client.get("/api/controller/identity")
    assert identity.status_code == 200, identity.text
    assert identity.json()["identity"]["model"] == "RDC6442S"
    assert identity.json()["read_at"]
    files = client.get("/api/controller/files").json()["files"]
    assert {f["name"] for f in files["files"]} == {"BOX", "SIGN-LON"}
    parameters = client.get("/api/controller/parameters").json()["parameters"]
    assert len(parameters) == len(memory.readable())

    backup = client.get("/api/controller/backup")
    assert backup.status_code == 200, backup.text
    assert re.fullmatch(r'attachment; filename="ruida-RDC6442S-\d{8}-\d{4}\.json"',
                        backup.headers["Content-Disposition"])
    document = backup.json()
    assert document["format"] == "openkerf-ruida-backup" and document["read_only"]
    assert document["identity"]["firmware"] == "MEERK40T"
    assert len(document["parameters"]) == len(memory.readable())
    assert document["files"]["count"] == 2
    assert document["machine"]["address"] == "127.0.0.1"


def test_a_busy_line_is_a_refusal_with_its_code(client, kernel):
    _ruida(client, kernel)
    assert client.post("/api/machine/connect").status_code == 200
    link = client.server.links.for_device(kernel.device)
    link._file.acquire()
    link._uploading = True
    try:
        answer = client.get("/api/controller/parameters")
    finally:
        link._uploading = False
        link._file.release()
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "controller.busyUploading"


def test_the_controller_routes_are_get_and_behind_the_write_guard(client):
    """Reads, but they hold the machine's line: behind the token off loopback."""
    routes = [r for r in client.app.routes
              if getattr(r, "path", "").startswith("/api/controller/")]
    assert {r.path for r in routes} == {"/api/controller/identity",
                                        "/api/controller/parameters",
                                        "/api/controller/files",
                                        "/api/controller/backup"}
    for route in routes:
        assert route.methods == {"GET"}
        names = [getattr(d.call, "__name__", "") for d in route.dependant.dependencies]
        assert "require_write" in names, route.path


def test_concurrent_reads_one_goes_the_other_is_refused(link, peer):
    results, errors = [], []
    barrier = threading.Barrier(2)

    def read():
        barrier.wait()
        try:
            results.append(link.read_parameters())
        except LineBusy as busy:
            errors.append(busy.use)

    threads = [threading.Thread(target=read) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(10)
    assert len(results) == 1 and errors == ["reading"]
