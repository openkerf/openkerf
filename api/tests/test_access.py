"""A tablet along: the switch, the code, and who counts as this computer. See `access.py`."""

import json
import socket
import stat
import threading
import time
import urllib.error
import urllib.request

import pytest

from openkerf_api import access as access_module
from openkerf_api.access import Access, from_here
from openkerf_api.server import ApiServer


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def ask(base, path, method="GET", body=None, **headers):
    """Status and answer, over a real connection: both its ends decide here."""
    request = urllib.request.Request(
        base + path, method=method, data=None if body is None else json.dumps(body).encode(),
        headers={"content-type": "application/json",
                 **{k.replace("_", "-"): v for k, v in headers.items()}})
    try:
        with urllib.request.urlopen(request, timeout=5) as answer:
            return answer.status, json.loads(answer.read() or b"null")
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("X-OpenKerf-Error")


@pytest.fixture
def network(monkeypatch):
    """The address of this computer itself, or a skip: there is no door without a network."""
    address = access_module.lan_address()
    if address is None:
        pytest.skip("this computer is on no network")
    return address


@pytest.fixture
def running(kernel, tmp_path):
    made = []

    def start(**options):
        port = free_port()
        server = ApiServer(kernel, port=port, library_path=tmp_path / "library.db", **options)
        server.start()
        made.append(server)
        here = f"http://127.0.0.1:{port}"
        for _ in range(100):
            try:
                if ask(here, "/api/health")[0] == 200:
                    break
            except OSError:
                time.sleep(0.05)
        return server, here

    yield start
    for server in made:
        server.stop()


def reachable(base) -> bool:
    try:
        return ask(base, "/api/health")[0] == 200
    except OSError:
        return False


RECT = {"type": "rect", "x_mm": 10, "y_mm": 10, "width_mm": 5, "height_mm": 5}


def test_a_tablet_comes_in_with_the_code_and_not_without(running, network):
    server, here = running()
    there = f"http://{network}:{server.port}"
    assert not reachable(there), "open before anybody asked"
    status, opened = ask(here, "/api/access", "PUT", {"open": True})
    assert status == 200 and opened["open"] and opened["url"] == there + "/"
    assert reachable(there)

    assert ask(there, "/api/design/elements", "POST", RECT) == (401, "access.needed")
    wrong = {"Authorization": "Bearer AAAA-AAAA"}
    assert ask(there, "/api/design/elements", "POST", RECT, **wrong)[0] == 401
    # As somebody types it: small letters, and no dash.
    typed = {"Authorization": "Bearer " + opened["code"].lower().replace("-", "")}
    assert ask(there, "/api/design/elements", "POST", RECT, **typed)[0] == 201
    assert ask(there, "/api/capabilities")[1]["auth_required"] is True
    # At the keyboard itself nothing changed.
    assert ask(here, "/api/design/elements", "POST", RECT)[0] == 201
    assert ask(here, "/api/capabilities")[1]["auth_required"] is False

    # The code is not for the tablet to read, not even with the code.
    assert ask(there, "/api/access", **typed) == (403, "access.hereOnly")
    assert ask(there, "/api/access", "PUT", {"open": False}, **typed)[0] == 403

    renewed = ask(here, "/api/access/code", "POST")[1]["code"]
    assert renewed != opened["code"]
    assert ask(there, "/api/design/elements", "POST", RECT, **typed)[0] == 401

    assert ask(here, "/api/access", "PUT", {"open": False})[1]["open"] is False
    assert not reachable(there)
    assert reachable(here)


def test_nobody_slips_in_while_the_door_closes(running, network):
    """Measured before the repair: 153 writes without a code, in 7 of 8 closings."""
    server, here = running()
    there, answers, stop = f"http://{network}:{server.port}", [], threading.Event()

    def push():
        while not stop.is_set():
            try:
                answers.append(ask(there, "/api/design/elements", "POST", RECT)[0])
            except OSError:
                pass

    pushing = [threading.Thread(target=push) for _ in range(3)]
    ask(here, "/api/access", "PUT", {"open": True})
    for one in pushing:
        one.start()
    for _ in range(4):
        ask(here, "/api/access", "PUT", {"open": False})
        ask(here, "/api/access", "PUT", {"open": True})
    stop.set()
    for one in pushing:
        one.join(5)
    assert answers and set(answers) == {401}


def test_two_windows_at_the_same_moment(running, network):
    server, here = running()
    for _ in range(4):
        said = []
        both = [threading.Thread(target=lambda on=on: said.append(
            ask(here, "/api/access", "PUT", {"open": on})[0])) for on in (True, False)]
        for one in both:
            one.start()
        for one in both:
            one.join(8)
        assert said == [200, 200]


def test_a_website_in_the_browser_here_writes_nothing(running):
    """With the door closed, where this computer needs no code."""
    _, here = running()
    foreign = {"Origin": "https://evil.example"}
    assert ask(here, "/api/design/elements", "POST", RECT, **foreign)[0] == 401
    assert ask(here, "/api/design/elements", "POST", RECT, Origin=here)[0] == 201


def test_a_website_that_borrows_our_address_gets_nothing(running):
    """
    Its name points to 127.0.0.1, so to the browser we are that website: name and origin
    agree. Before this it read the design and drew in it (200 and 201).
    """
    server, here = running()
    there = f"evil.example:{server.port}"
    borrowed = {"Host": there, "Origin": f"http://{there}"}
    refused = (403, "access.strangeName")
    assert ask(here, "/api/design", **borrowed) == refused
    assert ask(here, "/api/design/elements", "POST", RECT, **borrowed) == refused
    for name in ("localhost", "LocalHost", "localhost.", "127.0.0.1", "[::1]", "mymac.local",
                 "mymac", "openkerf.localhost"):
        assert ask(here, "/api/design", Host=f"{name}:{server.port}")[0] == 200, name


def test_it_gets_nothing_on_the_network_either(running, network):
    server, here = running()
    ask(here, "/api/access", "PUT", {"open": True})
    there = f"http://{network}:{server.port}"
    assert ask(there, "/api/design")[0] == 200
    assert ask(there, "/api/design", Host="evil.example") == (403, "access.strangeName")


def test_a_web_server_in_between_keeps_its_name_and_needs_the_code(running):
    """Before this whoever came through it drew without a code (201), with `-t` or not."""
    _, here = running(token="mine")
    through = {"Host": "laser.example", "X_Forwarded_For": "203.0.113.5"}
    assert ask(here, "/api/design", **through)[0] == 200
    assert ask(here, "/api/design/elements", "POST", RECT, **through)[0] == 401
    typed = {**through, "Authorization": "Bearer mine"}
    assert ask(here, "/api/design/elements", "POST", RECT, **typed)[0] == 201
    evil = {"Host": "evil.example", "Origin": "http://evil.example"}
    assert ask(here, "/api/design/elements", "POST", RECT, **evil)[0] == 401
    # At the keyboard itself still nothing to type.
    assert ask(here, "/api/design/elements", "POST", RECT)[0] == 201


def test_a_website_does_not_read_along_on_the_socket(running):
    """The browser lets any page open one. Before this it got the machine and the project."""
    server, here = running()

    def opened(origin):
        with socket.create_connection(("127.0.0.1", server.port), 5) as line:
            line.sendall((f"GET /api/ws HTTP/1.1\r\nHost: 127.0.0.1:{server.port}\r\n"
                          f"Origin: {origin}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                          "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
                          "Sec-WebSocket-Version: 13\r\n\r\n").encode())
            return int(line.recv(64).split()[1])

    assert opened("http://evil.example") == 403
    assert opened(here) == 101


def test_a_code_that_is_refused_is_said_with_the_capabilities(running, network):
    server, here = running()
    ask(here, "/api/access", "PUT", {"open": True})
    there = f"http://{network}:{server.port}"
    for typed, refused in ((server.token, False), ("AAAA-AAAA", True)):
        asked = ask(there, "/api/capabilities", Authorization=f"Bearer {typed}")[1]
        assert asked["code_refused"] is refused
    assert ask(there, "/api/capabilities")[1]["code_refused"] is False


def test_the_switch_and_the_code_survive_a_restart(running, network, tmp_path):
    server, here = running()
    code = ask(here, "/api/access", "PUT", {"open": True})[1]["code"]
    kept = tmp_path / "openkerf-access.json"
    assert stat.S_IMODE(kept.stat().st_mode) == 0o600
    server.stop()
    again, _ = running()
    there = f"http://{network}:{again.port}"
    for _ in range(40):
        if reachable(there):
            break
        time.sleep(0.05)
    assert reachable(there) and again.access.code == code


def test_the_door_goes_along_to_another_address(running, network, monkeypatch):
    server, here = running()
    ask(here, "/api/access", "PUT", {"open": True})
    monkeypatch.setattr(access_module, "lan_address", lambda: None)
    until = time.monotonic() + 6
    while ask(here, "/api/access")[1]["open"] and time.monotonic() < until:
        time.sleep(0.1)
    gone = ask(here, "/api/access")[1]
    assert gone["wanted"] and not gone["open"] and gone["code"] is None
    monkeypatch.setattr(access_module, "lan_address", lambda: network)
    while not ask(here, "/api/access")[1]["open"] and time.monotonic() < until + 6:
        time.sleep(0.1)
    assert reachable(f"http://{network}:{server.port}")


def test_without_a_network_the_switch_stays_off(running, monkeypatch):
    server, here = running()
    monkeypatch.setattr(access_module, "lan_address", lambda: None)
    assert ask(here, "/api/access", "PUT", {"open": True}) == (409, "access.noNetwork")
    assert server.local_only


def test_a_port_that_is_taken_is_said(running, network):
    server, here = running()
    with socket.socket() as other:
        other.bind((network, server.port))
        other.listen()
        assert ask(here, "/api/access", "PUT", {"open": True}) == (409, "access.taken")


def test_started_for_the_whole_network_it_shows_the_code_and_cannot_close(running, network):
    server, here = running(bind="0.0.0.0")
    state = ask(here, "/api/access")[1]
    assert state["open"] and state["fixed"] and state["code"] == server.token
    assert ask(here, "/api/access", "PUT", {"open": False}) == (409, "access.wide")
    assert ask(here, "/api/design/elements", "POST", RECT)[0] == 201
    there = f"http://{network}:{server.port}"
    assert ask(there, "/api/design/elements", "POST", RECT)[0] == 401


def test_a_code_of_your_own_is_asked_of_everybody_and_never_shown(running):
    server, here = running(bind="0.0.0.0", token="mine")
    assert ask(here, "/api/access") == (403, "access.hereOnly")
    assert ask(here, "/api/capabilities")[1]["lets_in"] is False
    assert ask(here, "/api/design/elements", "POST", RECT)[0] == 401
    for typed, status in (("MINE", 401), ("mine", 201)):
        assert ask(here, "/api/design/elements", "POST", RECT,
                   Authorization=f"Bearer {typed}")[0] == status


def scope(client="127.0.0.1", server="127.0.0.1", **headers):
    headers = {"host": "127.0.0.1:8080", **headers}
    return {"client": (client, 1), "server": (server, 8080),
            "headers": [(k.replace("_", "-").encode(), v.encode()) for k, v in headers.items()]}


@pytest.mark.parametrize("asked, here", [
    (scope(), True),
    (scope(host="localhost:8080", origin="http://localhost:8080"), True),
    (scope(client="::1", server="::1", host="[::1]:8080"), True),
    (scope(client="192.168.1.7"), False),
    (scope(server="192.168.1.20"), False),
    # A web server in between on this computer, for a caller from anywhere.
    (scope(x_forwarded_for="203.0.113.5"), False),
    (scope(via="1.1 proxy"), False),
    # The page of a stranger, whose name points here or who sends a form here.
    (scope(host="evil.example:8080"), False),
    (scope(origin="https://evil.example"), False),
    ({"client": None, "server": None, "headers": []}, False),
])
def test_who_counts_as_this_computer(asked, here):
    assert from_here(asked) is here


def test_the_qr_code_holds_the_address_and_the_code(tmp_path, monkeypatch):
    cv2 = pytest.importorskip("cv2")
    import numpy

    monkeypatch.setattr(access_module, "lan_address", lambda: "192.168.1.20")
    door = Access(tmp_path / "a.json", "0.0.0.0", 8080)
    rows = door.state()["qr"]
    picture = numpy.array([[0 if one == "1" else 255 for one in row] for row in rows], "uint8")
    picture = cv2.copyMakeBorder(picture, 4, 4, 4, 4, cv2.BORDER_CONSTANT, value=255)
    picture = cv2.resize(picture, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    read, *_ = cv2.QRCodeDetector().detectAndDecode(picture)
    assert read == f"http://192.168.1.20:8080/#code={door.code}"


def test_a_code_can_be_read_off_and_typed():
    codes = {access_module.new_code() for _ in range(200)}
    assert len(codes) == 200
    assert not set("".join(codes)) & set("01IO")
