"""
Who may come in from the network, and with what code.

OpenKerf listens on this computer only. Somebody with a tablet beside the laser had to start
it from a Terminal with `-b 0.0.0.0`, find the address, and type 32 characters that were
others after every start. Here that is one switch: it opens a second door on the address this
computer has on its network, and the page shows a QR code with that address and the code in it.

Three rules:

- **Closed until somebody opens it**, and only from this computer itself. After that it stays
  open over a restart, or the tablet stands in front of a shut door every morning.
- **The code is asked of everybody but this computer.** `from_here` decides who that is.
- **An access code given with `-t` is somebody else's business** (Docker, a script). Then
  nothing here is shown, kept or changed.
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import secrets
import socket
import threading
from pathlib import Path

from . import files
from .auth import is_loopback, token_matches
from .edits import DesignError

#: No 0 and O, no 1 and I: it is read off one screen and typed on another.
ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"

#: Eight of 32 is 40 bits: at 1,000 tries a second, 17 years for half of them.
LENGTH = 8

#: What a program in between adds. Then the caller may be anywhere, whatever the address says.
PASSED_ON = ("forwarded", "x-forwarded-for", "x-real-ip", "via")


def new_code() -> str:
    code = "".join(secrets.choice(ALPHABET) for _ in range(LENGTH))
    return f"{code[:4]}-{code[4:]}"


def _plain(code: str | None) -> str:
    return "".join(one for one in str(code or "").upper() if one.isalnum())


def lan_address() -> str | None:
    """
    The address of this computer on its network, or None when it is on none.

    A UDP socket that is connected sends nothing: it only asks which way out would be taken.
    """
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("192.0.2.1", 9))
        address = probe.getsockname()[0]
    except OSError:
        return None
    finally:
        probe.close()
    return None if is_loopback(address) or address.startswith("0.") else address


def _name(host: str) -> str:
    """The name in a `Host` header, without the port."""
    return host[1:].split("]")[0] if host.startswith("[") else host.split(":")[0]


def from_here(scope: dict) -> bool:
    """
    Is this asked by a browser on this computer?

    Both ends of the connection have to be this computer, and nothing may have passed it on.
    The name it was asked under too: a website can let its own name point here, and then a
    page of a stranger would be taken for the person at the keyboard.
    """
    headers = {key.decode("latin-1").lower(): value.decode("latin-1")
               for key, value in scope.get("headers") or []}
    if any(name in headers for name in PASSED_ON):
        return False
    ends = [scope.get("client"), scope.get("server")]
    if not all(end and is_loopback(str(end[0])) for end in ends):
        return False
    host = headers.get("host", "")
    if not is_loopback(_name(host)):
        return False
    origin = headers.get("origin")
    return origin is None or origin.split("://", 1)[-1] == host


#: Ends of names that nobody can buy, so no website has one: this computer, and a home network.
AT_HOME = (".localhost", ".local", ".localdomain", ".lan", ".home", ".internal", ".home.arpa",
           ".fritz.box")


def by_a_strange_name(scope: dict) -> bool:
    """
    Did this reach us under the name of a website?

    A stranger can let a name of their own point to 127.0.0.1, or to the address on the
    network. To the browser our answers are then theirs: their page could read the design and
    the camera here, and with the door closed change the work too, for name and origin agree.
    An address is not a name, and nobody can take it over.
    """
    try:
        ipaddress.ip_address(str(scope["server"][0]))
    except (KeyError, TypeError, ValueError):
        return False  # No connection at all: a test.
    host = dict(scope.get("headers") or []).get(b"host", b"").decode("latin-1")
    name = _name(host).lower().rstrip(".")
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return "." in name and not name.endswith(AT_HOME)
    return False


class KnownName:
    """ASGI layer: a website that borrows our address gets nothing, not even a look."""

    def __init__(self, app, access: Access):
        self.app = app
        self.access = access

    async def __call__(self, scope, receive, send):
        # With a code of your own (`-t`) a web server in between is meant to be there.
        if scope["type"] == "lifespan" or self.access.given:
            return await self.app(scope, receive, send)
        # A page may open a socket to any address and read along: the browser leaves it to us.
        socket_of_another = scope["type"] == "websocket" and from_a_website(scope)
        if not socket_of_another and not by_a_strange_name(scope):
            return await self.app(scope, receive, send)
        if scope["type"] == "websocket":
            return await send({"type": "websocket.close", "code": 1008})
        from fastapi.responses import JSONResponse

        from .server import refusal_headers

        refused = DesignError(
            "OpenKerf does not answer to this name. Open it on this computer at "
            f"http://localhost:{self.access.port}, or start it with an access code.",
            code="access.strangeName",
            values={"port": self.access.port},
        )
        answer = JSONResponse({"detail": str(refused)}, 403, refusal_headers(refused))
        await answer(scope, receive, send)


def over_the_network(scope: dict) -> bool:
    """Did this come in on an address that is not only this computer's?"""
    end = scope.get("server")
    try:
        return not ipaddress.ip_address(str(end[0])).is_loopback
    except (TypeError, ValueError):
        return False  # No address at all: a test, or a socket in a file.


def from_a_website(scope: dict) -> bool:
    """A page of somebody else, open in a browser here, that sends something our way."""
    headers = dict(scope.get("headers") or [])
    origin = headers.get(b"origin")
    return origin is not None and origin.split(b"://", 1)[-1] != headers.get(b"host")


class Access:
    """The code, the switch, and the door on the network."""

    def __init__(self, path: Path, bind: str, port: int, given: str | None = None):
        self.path = path
        self.port = port
        self.given = given
        #: Started on the network by whoever typed the command; there is nothing to switch.
        self.wide = not is_loopback(bind)
        self._lock = threading.Lock()
        self._door = None
        self._task = None
        self._address: str | None = None
        #: Another program has our port on the network.
        self.taken = False
        kept = self._read()
        self.wanted = bool(kept.get("open")) and not given
        self._code = str(kept.get("code") or "") or new_code()
        if not given and self.wide and not kept.get("code"):
            self._write()

    # -------------------------------------------------------------- the code

    @property
    def code(self) -> str:
        return self.given or self._code

    def fits(self, supplied: str | None) -> bool:
        if not supplied:
            return False
        if self.given:
            return token_matches(supplied, self.given)
        return token_matches(_plain(supplied), _plain(self._code))

    def needed(self, scope: dict) -> bool:
        """Does whoever asks this need the code?"""
        if self.given:
            # Not by the bind alone: behind a web server of your own everybody comes from here.
            return self.wide or not from_here(scope)
        # By the address and not by the switch: while the door closes there is still somebody
        # in it. Measured with a switch that was off and a door that took 0.1 s more: 153
        # writes without a code.
        if self.wide or self.wanted or over_the_network(scope):
            return not from_here(scope)
        return from_a_website(scope)

    def renew(self) -> None:
        """Another code: every tablet that had the old one is out."""
        with self._lock:
            self._code = new_code()
            self._write()

    def _read(self) -> dict:
        try:
            kept = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}
        return kept if isinstance(kept, dict) else {}

    def _write(self) -> None:
        text = json.dumps({"open": self.wanted, "code": self._code})
        files.write_whole(self.path, text, private=True)

    # -------------------------------------------------------------- the door

    @property
    def address(self) -> str | None:
        """Where a tablet finds us, or None when it cannot."""
        return lan_address() if self.wide else self._address

    async def switch(self, on: bool) -> None:
        if self.wide:
            raise DesignError(
                "OpenKerf was started for the whole network. Start it again without that to "
                "close it.",
                code="access.wide",
            )
        async with self.turn:
            self.wanted = on
            await self._settle()
            shut, taken = on and self._address is None, self.taken
            self.wanted = on and not shut
            self._write()
        if shut and taken:
            raise DesignError(
                f"Another program on this computer uses port {self.port} on the network.",
                code="access.taken",
                values={"port": self.port},
            )
        if shut:
            raise DesignError(
                "This computer is not on a network. Connect it to the Wi-Fi the tablet is on, "
                "and try again.",
                code="access.noNetwork",
            )

    async def settle(self) -> None:
        """Open or shut, and along with this computer to another address. Asked every beat."""
        if self.wide or self.given:
            return
        async with self.turn:
            await self._settle()

    async def _settle(self) -> None:
        address = lan_address() if self.wanted else None
        self.taken = False
        if address == self._address:
            return
        await self.shut()
        if address is not None:
            await self._open(address)

    async def _open(self, address: str) -> None:
        import uvicorn

        door = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        door.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            door.bind((address, self.port))
        except OSError:
            door.close()
            self.taken = True
            return
        # Of the same app and in the same loop; it was started already, so no second `lifespan`.
        config = uvicorn.Config(
            self.app, log_level="warning", access_log=False, lifespan="off",
            timeout_graceful_shutdown=1,
        )
        self._door = uvicorn.Server(config)
        self._task = asyncio.create_task(self._door.serve(sockets=[door]))
        self._address = address

    async def shut(self) -> None:
        """The door closed, and whoever came in by it is out."""
        door, task = self._door, self._task
        self._door = self._task = self._address = None
        if door is None:
            return
        door.should_exit = True
        try:
            await asyncio.wait_for(task, 5)
        except TimeoutError:  # pragma: no cover
            pass

    def serves(self, app) -> None:
        """The app behind the door, at every start of the server."""
        self.app = app
        self.turn = asyncio.Lock()

    # ------------------------------------------------------------- the window

    def state(self) -> dict:
        """What the page shows, on this computer only: the code is in it."""
        import segno

        address = self.address
        is_open = address is not None and (self.wide or self._door is not None)
        url = f"http://{address}:{self.port}/" if is_open else None
        # Behind the `#`: a browser keeps that to itself, so the code is in no log.
        code = segno.make_qr(f"{url}#code={self._code}", error="m") if url else None
        return {
            "open": is_open,
            "wanted": self.wanted or self.wide,
            "fixed": self.wide,
            "taken": self.taken,
            "url": url,
            "code": self._code if is_open else None,
            "qr": ["".join("1" if dark else "0" for dark in row) for row in code.matrix]
            if code else None,
        }
