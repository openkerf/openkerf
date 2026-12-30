"""
De machine bewegen: homen, jogpen, ontgrendelen.

The verbs go to the machine's link (`link.py`): a Ruida over our own line, every other
laser through the engine's console as before (`EngineLink`). What stays here is
everything about the request itself — finite numbers, a jog of zero, a frame outside the
bed, the rotary, nothing while a job burns or a file goes out — so both links get the
same guards, asked before the link is.
"""

import ipaddress
import json

from .busy import (
    a_job_is_running,
    refuse_before_the_first_status,
    refuse_while_a_file_is_being_sent,
)
from .commands import CommandRunner
from .edits import DesignError, _finite

MOVES = ("home", "physical_home", "unlock", "lock")

#: The motion block `/api/capabilities` has always served, read from the link.
MOTION_KEYS = MOVES + ("move", "jog", "focus")


# Where saved positions live (gap J6).
#
# On the device service, not in our library: a position is a property of *this* machine
# with *this* jig on it, and a service's settings are made for exactly that — they move
# along when the machine changes profile, and they survive a restart without us having to
# migrate a table. The library belongs to somebody else and is about material.
POSITIONS_KEY = "openkerf_positions"
MAX_POSITIES = 12
MAX_NAAM = 40

# The user origin (gap J12).
#
# Beside the saved positions and for the same reason: a zero point belongs to *this*
# machine with *this* offcut on it, not to the browser you happen to be sitting at. One per
# machine — two zero points at once is no longer a zero point.
ORIGIN_KEY = "openkerf_origin"

# Verbinden en verbreken: a Ruida through our own line, every other laser through the
# console commands its family registers. Both live in `link.py`; the names are imported
# here because this is where they were looked for.
from .link import (  # noqa: E402
    CONNECTS,
    DISCONNECTS,
    FOCUS,
    busy_notice,
    is_ruida,
    links_for,
    on_the_line,
)

# What `_idle()` says when a job is running, as a sentence and a code.
#
# Two, because releasing the motors is not the same act as moving the head, and the
# reader is entitled to know which one was refused. Moving during a burn spoils the
# work; letting go during a burn takes the drive out from under a head that is
# following a path, and the job is lost outright. Both are about *burning* — the
# refusal for a file going down the line is `machine.sendingAFile`, one layer down in
# `busy.py`, and says something else again.
# Written as two little functions rather than two (sentence, code) pairs, and the
# sentence guard is why: `i18n.test.ts` reads this package for `DesignError(...)`
# calls and compares each one's sentence against `en.ts` under its literal code. A
# pair handed to a `raise` one screen away is invisible to it — measured, the first
# attempt at this scored twice, once for a catalogue entry "the API no longer sends"
# and once for a refusal that had become unreadable. Sentence and code belong in the
# same call.
#
# Both carry a code. This one went without for as long as it was the only refusal
# here, and that stopped being defensible the moment `machine.motorsWhileBurning`
# stood beside it: the same situation, one arm answering in Dutch and the other in
# English, decided by which button you pressed.
def _is_ipv4(address: str) -> bool:
    try:
        ipaddress.IPv4Address(address)
    except ValueError:
        return False
    return True


def _moving_while_burning() -> DesignError:
    return DesignError(
        "A job is running, and moving the head now would ruin it. Stop the job first.",
        code="machine.movingWhileBurning",
    )


def _motors_while_burning() -> DesignError:
    return DesignError(
        "A job is running, and releasing the motors now would ruin it. Stop the job "
        "first.",
        code="machine.motorsWhileBurning",
    )


def _zonder_echo(output, command: str) -> str:
    """
    What the engine had to report, without the echo of the command itself.

    The console channel echoes every line that goes into it, with a timestamp. Measured on
    the real machine with an address where nothing is: the UDP session reports nothing at
    all, so the only thing left was "[11:51:29] ruida_connect". Serving that up as a reason
    is worse than saying there is no reason.
    """
    lines = [
        line
        for line in output
        if line.strip() and not line.strip().endswith(command)
    ]
    return " ".join(lines).strip()


class MachineControl:
    def __init__(self, kernel, runner: CommandRunner | None = None):
        self.kernel = kernel
        self.runner = runner or CommandRunner(kernel)

    def capabilities(self) -> dict:
        """What the machine's link says it can be asked; the keys the UI has always read."""
        caps = self._link_for_the_machine().motion_capabilities()
        return {name: bool(caps.get(name)) for name in MOTION_KEYS}

    def connection_capabilities(self) -> dict:
        """A block of its own, not under `motion`: connecting does not move the head."""
        link = self._link_for_the_machine()
        if link.kind != "engine":
            # Our own line always knows how to open and close.
            return {"connect": True, "disconnect": True}
        return {
            "connect": link.command(CONNECTS) is not None,
            "disconnect": link.command(DISCONNECTS) is not None,
        }

    # ------------------------------------------------------------- connection

    def _link_for_the_machine(self):
        device = getattr(self.kernel, "device", None)
        return links_for(self.kernel).for_device(device, self.runner)

    def _connection(self) -> dict:
        """
        Is a machine on the line? The same source as the status bar.

        `StatusReader.connection` knows per family where it is and says "unknown" where
        nothing reports it — and that last one is here the difference between "could not
        check" and "is open".
        """
        from .status import StatusReader

        return StatusReader(self.kernel).connection(getattr(self.kernel, "device", None))

    def connect(self) -> dict:
        return self._link(CONNECTS, "connect", "connected")

    def disconnect(self) -> dict:
        return self._link(DISCONNECTS, "disconnect", "disconnected")

    def _link(self, names, verb: str, wanted: str) -> dict:
        device = getattr(self.kernel, "device", None)
        if is_ruida(device):
            return self._ruida_link(device, verb, wanted)

        link = self._link_for_the_machine()
        command = link.command(names)
        if command is None:
            raise DesignError(
                "This machine has no separate connection to open or close: that "
                "happens by itself when work goes to it.",
                code="machine.connectsItself",
            )
        # `EngineLink` runs the console command and, after a connect, waits for a
        # session that confirms asynchronously; the state is then read the way the
        # status bar reads it.
        getattr(link, verb)()
        output = link.output
        state = self._connection()

        # The engine reports a failed connection only on the channel and then
        # returns quietly (`ruida/device.py:452`). The state afterwards is therefore
        # the only honest answer; when that cannot be read, the output is all we have
        # and we do not commit ourselves.
        if state.get("state") not in (wanted, "unknown"):
            klacht = _zonder_echo(output, command)
            raise DesignError(
                "The connection to the machine did not change as asked. Is the machine "
                "on, and is the address in the machine settings right?",
                code="machine.connectFailed",
                technical=klacht or None,
            )
        return {"connection": state, "output": output}

    def _ruida_link(self, device, verb: str, wanted: str) -> dict:
        """
        Our own line to a Ruida (`ruida/link.py`). One line to a controller: connecting
        this machine closes whatever line another machine still had open — a switch made
        from the console never passed through `MachineManager.activate`.

        `RuidaLink.connect` waits a bounded time for the first answer and lets the line
        go if none came, saying which address stayed silent; that sentence is the
        reason given here. "connecting" after that wait is not a connection.
        """
        links = links_for(self.kernel)
        if verb == "connect":
            links.only(device)
        link = links.for_device(device)
        reading = getattr(link, verb)()
        state = self._connection()
        if state.get("state") == wanted:
            return {"connection": state, "output": []}
        if verb == "disconnect":
            raise DesignError(
                "Disconnecting from the Ruida failed: the connection is still open. "
                "Look at the machine before you try again.",
                code="machine.ruidaStillOpen",
            )
        address = str(getattr(device, "address", "") or "").strip()
        if address and not _is_ipv4(address):
            raise DesignError(
                f"“{address}” is not an address of a Ruida. Fill in four numbers with dots "
                "in the machine settings, such as 192.168.1.100.",
                code="machine.ruidaAddress",
                values={"address": address},
            )
        # The link's own text says how long it waited; that goes with the messages.
        detail = (reading or {}).get("detail") or state.get("detail")
        if detail and address:
            raise DesignError(
                f"The Ruida at {address} does not answer. Is the machine on, and is the "
                "address in the machine settings right?",
                code="machine.ruidaConnectFailed",
                values={"address": address},
                technical=detail,
            )
        raise DesignError(
            "The connection to the Ruida failed. Is the machine on, and is the address "
            "in the machine settings right?",
            code="machine.ruidaSilent",
        )

    def _idle(self, burning=_moving_while_burning) -> None:
        """
        No moving while something is burning.

        The UI disables the buttons, but the UI is advice: a second tab, a phone or a curl
        command can go straight through it. Moving the head during a job ruins it at best.

        And nothing while a file is going to the machine, which is the same rule with
        the two streams the other way round: a jog reaches `active_session.write`
        through `RuidaDriver.move_abs`, the same `send_q` the blocks of an upload are
        going down, and the receiver weaves both into one `RDJob` without a word. That
        file is then started from the panel, on material. See `busy.py`.

        Two questions and not one, and `'queued'` is deliberately not among the answers
        acted on here: a jog leaves a job in the spooler reporting `is_running()` False
        for as long as the move takes, so refusing on the queue would make the movers
        block each other. `busy.py` has that measured.

        `burning` builds the refusal for the second half, because `unlock` and `lock`
        are refused for a different reason than a jog is and the reader should be told
        which. The questions are shared; only the wording is not.
        """
        refuse_while_a_file_is_being_sent(self.kernel)
        refuse_before_the_first_status(self.kernel)
        if a_job_is_running(self.kernel):
            raise burning()

    def _require(self, command: str, capability: str | None = None):
        """
        Whether the machine's link can be asked this. `command` names it in the
        sentence, as the console knows it; `capability` is its key in
        `motion_capabilities()` when that differs.
        """
        caps = self._link_for_the_machine().motion_capabilities()
        if not caps.get(capability or command):
            raise DesignError(
                "This machine cannot do this from OpenKerf. Use the buttons on the "
                "machine itself.",
                code="machine.cannotDoThis",
                technical=f"This device does not know '{command}'.",
            )

    def home(self, physical: bool = False, force: bool = False) -> dict:
        """
        To the zero point. The head really moves — and with a rotary fitted it moves
        into it.

        A chuck rotary stands in the bed where the gantry wants to go, so homing Y drives
        the head against it. The engine's own guard for that lives in the rotary service
        that never attaches to a Ruida (see rotary.py), so it is ours, and it is a refusal
        and not a greyed-out button: the interface is advice and a second tab takes no
        notice of it. `force` is the way through for whoever has taken the rotary out —
        the interface asks first and passes it on.
        """
        command = "physical_home" if physical else "home"
        self._require(command)
        self._idle()
        if not force:
            reason = self._rotary().homing_refusal()
            if reason is not None:
                raise DesignError(reason, code="rotary.homeWhileActive")
        link = self._link_for_the_machine()
        return {"output": on_the_line(link.home, bool(physical)), "forced": bool(force)}

    def _rotary(self):
        from .rotary import RotaryControl

        return RotaryControl(self.kernel)

    def move_to(self, x_mm, y_mm) -> dict:
        """Absolute position. The head moves; this is not a drawing command."""
        self._require("move_absolute", "move")
        self._idle()
        x = _finite(x_mm, "x_mm")
        y = _finite(y_mm, "y_mm")
        return {"output": on_the_line(self._link_for_the_machine().move_to, x, y)}

    def frame(self, x_mm, y_mm, width_mm, height_mm) -> dict:
        """
        Sending the head around the four corners of the work.

        This is the last check before you burn: does it fit on the material, is it straight,
        is the clamp in the way. The laser stays off — there is only movement, with the same
        guard as on a jog.
        """
        self._require("move_absolute", "frame")
        self._idle()
        x = _finite(x_mm, "x_mm")
        y = _finite(y_mm, "y_mm")
        width = _finite(width_mm, "width_mm")
        height = _finite(height_mm, "height_mm")
        if width <= 0 or height <= 0:
            raise DesignError(
                "There is nothing on the bed to show the outline of. Draw or load "
                "something first.",
                code="machine.nothingToOutline",
            )

        bed = self._bed_mm()
        if bed and (x < 0 or y < 0 or x + width > bed[0] or y + height > bed[1]):
            raise DesignError(
                f"The outline is {width:.0f} × {height:.0f} mm and falls outside the "
                f"bed of {bed[0]:.0f} × {bed[1]:.0f} mm. The head was not moved. Move "
                "the work first.",
                code="machine.outlineOffBed",
                values={
                    "width": round(width),
                    "height": round(height),
                    "bed_width": round(bed[0]),
                    "bed_height": round(bed[1]),
                },
            )

        # Back to the first corner, so that you really see the round close.
        corners = [
            (x, y),
            (x + width, y),
            (x + width, y + height),
            (x, y + height),
            (x, y),
        ]
        # How the corners go out is the link's: `EngineLink.trace` puts them in the
        # engine's queue with `move_absolute -f`, `RuidaLink.trace` sends them over our
        # own line. That no job is running has already been checked above.
        output = on_the_line(self._link_for_the_machine().trace, corners)
        return {
            "output": output,
            "corners": len(corners),
            "notice": busy_notice(output),
        }

    def _bed_mm(self):
        """The work area in millimetres, or None when the device does not say."""
        device = getattr(self.kernel, "device", None)
        try:
            from meerk40t.core.units import Length

            return (Length(device.bedwidth).mm, Length(device.bedheight).mm)
        except Exception:
            return None

    def jog(self, dx_mm, dy_mm) -> dict:
        self._require("move_relative", "jog")
        self._idle()
        dx = _finite(dx_mm, "dx_mm")
        dy = _finite(dy_mm, "dy_mm")
        if dx == 0 and dy == 0:
            raise DesignError(
                "A distance of zero moves nothing. Choose a distance.",
                code="machine.moveNothing",
            )
        return {"output": on_the_line(self._link_for_the_machine().move_by, dx, dy)}

    def focus(self, distance_mm) -> dict:
        """
        Moving the head up or down. Focusing is daily work: a new material
        thickness, a new height.
        """
        self._require(FOCUS, "focus")
        self._idle()
        distance = _finite(distance_mm, "distance_mm")
        if distance == 0:
            raise DesignError(
                "A distance of zero moves nothing. Choose a distance.",
                code="machine.moveNothing",
            )
        if abs(distance) > 100:
            raise DesignError(
                "More than 100 mm at once is too far for the focus. Use smaller steps.",
                code="machine.focusTooFar",
            )
        return {"output": on_the_line(self._link_for_the_machine().focus, distance)}

    # ------------------------------------------------- bewaarde positions (J6)

    def _device(self):
        device = getattr(self.kernel, "device", None)
        if device is None:
            raise DesignError(
                "There is no active machine. Choose one in the machine settings.",
                code="machine.noneActive",
            )
        return device

    def positions(self) -> list[dict]:
        """
        The positions this machine remembers.

        LightBurn's Move window has them and we did not: anybody with a jig on the bed wants
        to record "top-left corner of the jig" once instead of jogging it together again
        every session.
        """
        device = self._device()
        try:
            device.setting(str, POSITIONS_KEY, "[]")
            raw = json.loads(getattr(device, POSITIONS_KEY, "[]") or "[]")
        except Exception:
            return []
        if not isinstance(raw, list):
            return []
        clean = []
        for item in raw:
            if not isinstance(item, dict):
                continue
            name = str(item.get("name", "")).strip()
            x, y = item.get("x_mm"), item.get("y_mm")
            if not name or not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
                continue
            clean.append({"name": name, "x_mm": float(x), "y_mm": float(y)})
        return clean

    def _write_positions(self, positions: list[dict]) -> list[dict]:
        device = self._device()
        device.setting(str, POSITIONS_KEY, "[]")
        setattr(device, POSITIONS_KEY, json.dumps(positions))
        # Otherwise it is only there until the next restart, and then it is not a memory
        # but a joke.
        try:
            self.kernel.write_configuration()
        except Exception:  # pragma: no cover - the engine must not break us
            pass
        return positions

    def save_position(self, name, x_mm=None, y_mm=None) -> dict:
        """
        Save a position. Without coordinates: where the head is now.

        That last one is the normal way — you jog to the corner of your jig and record it
        there; typing numbers is possible too, but then you knew them already.
        """
        name = str(name or "").strip()[:MAX_NAAM]
        if not name:
            raise DesignError(
                "A saved position needs a name.",
                code="machine.positionNeedsName",
            )

        if x_mm is None or y_mm is None:
            current = self._current_mm()
            if current is None:
                raise DesignError(
                    "This machine does not report where its head is, so there is no "
                    "position to save.",
                    code="machine.noPositionToSave",
                )
            x_mm, y_mm = current
        x = _finite(x_mm, "x_mm")
        y = _finite(y_mm, "y_mm")

        positions = [p for p in self.positions() if p["name"].lower() != name.lower()]
        positions.append({"name": name, "x_mm": round(x, 2), "y_mm": round(y, 2)})
        if len(positions) > MAX_POSITIES:
            raise DesignError(
                f"There are already {MAX_POSITIES} saved positions. Remove one first.",
                code="machine.tooManyPositions",
                values={"max": MAX_POSITIES},
            )
        self._write_positions(positions)
        return {"name": name, "x_mm": round(x, 2), "y_mm": round(y, 2)}

    def delete_position(self, name) -> dict:
        name = str(name or "").strip()
        positions = [p for p in self.positions() if p["name"].lower() != name.lower()]
        self._write_positions(positions)
        return {"deleted": name}

    def _current_mm(self):
        """Where the head is now, in millimetres — or None when it does not say."""
        from .status import StatusReader

        positie = StatusReader(self.kernel).position(self._device())
        mm = positie.get("mm")
        if not mm or len(mm) < 2:
            return None
        return (float(mm[0]), float(mm[1]))

    # ----------------------------------------------- user origin (J12)
    #
    # LightBurn has Set Origin / Clear Origin / Go to Origin: you put a zero point on your
    # workpiece and the work burns from there. That is the operation when aligning on an
    # offcut — the board lies askew in the bed, and you do not want to drag your whole
    # drawing to get it onto it.
    #
    # The engine does not know it (a grep over `core` and `ruida` for `user_origin` and
    # `set_origin`: no hits), so this is our layer. Deliberately no change to the device's
    # `View`: that also carries homing and the canvas size, and a zero point that silently
    # moves the bed is a trap. It is a shift applied once, at the moment the work goes into
    # the machine — see `Drawing.shift_in_plan`.

    def origin(self) -> dict | None:
        """The zero point of this machine, or None when none is set."""
        try:
            device = self._device()
        except DesignError:
            return None
        try:
            device.setting(str, ORIGIN_KEY, "")
            raw = getattr(device, ORIGIN_KEY, "") or ""
            if not raw:
                return None
            value = json.loads(raw)
        except Exception:
            return None
        if not isinstance(value, dict):
            return None
        x, y = value.get("x_mm"), value.get("y_mm")
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            return None
        return {"x_mm": float(x), "y_mm": float(y)}

    def set_origin(self, x_mm=None, y_mm=None) -> dict:
        """
        Record the zero point. Without coordinates: where the head is now.

        That last one is the normal way — you jog to the corner of your board and press the
        button. Typing numbers is possible, but then you knew them already.
        """
        if x_mm is None or y_mm is None:
            current = self._current_mm()
            if current is None:
                raise DesignError(
                    "This machine does not report where its head is, so no zero point "
                    "can be set here.",
                    code="machine.noPositionForOrigin",
                )
            x_mm, y_mm = current
        x = round(_finite(x_mm, "x_mm"), 2)
        y = round(_finite(y_mm, "y_mm"), 2)

        bed = self._bed_mm()
        if bed and not (0 <= x <= bed[0] and 0 <= y <= bed[1]):
            raise DesignError(
                f"The point {x:.0f}, {y:.0f} mm lies outside the bed of {bed[0]:.0f} × "
                f"{bed[1]:.0f} mm. Choose a zero point on the bed.",
                code="machine.originOffBed",
                values={
                    "x": round(x),
                    "y": round(y),
                    "bed_width": round(bed[0]),
                    "bed_height": round(bed[1]),
                },
            )

        device = self._device()
        device.setting(str, ORIGIN_KEY, "")
        setattr(device, ORIGIN_KEY, json.dumps({"x_mm": x, "y_mm": y}))
        self._store()
        return {"x_mm": x, "y_mm": y}

    def clear_origin(self) -> dict:
        """Back to the machine's own zero point."""
        device = self._device()
        device.setting(str, ORIGIN_KEY, "")
        setattr(device, ORIGIN_KEY, "")
        self._store()
        return {"cleared": True}

    def _store(self) -> None:
        # Otherwise it is there until the next restart, and then it is not a zero point but
        # a joke.
        try:
            self.kernel.write_configuration()
        except Exception:  # pragma: no cover - the engine must not break us
            pass

    # ---------------------------------------------- adjusting during a job (J11)
    #
    # In its Move window LightBurn has two columns "Adjust Speed" and "Adjust Power" with
    # which you rescue a running job instead of doing it again. The engine can do this, but
    # not everywhere: only the grbl driver has `set_power_scale`/`set_speed_scale` (realtime
    # overrides 0x90/0x99), and it is also the only one that sets
    # `has_adjustable_power`/`has_adjustable_speed` to True. The Ruida driver sets speed and
    # power per cut segment from the settings and has no realtime channel for it.
    #
    # So: the same rule as with air assist and the Z axis — what the machine *can* do decides
    # what you see. On a Ruida these buttons do not exist.

    ADJUST_MIN = 0.1
    ADJUST_MAX = 2.0

    def _driver(self):
        return getattr(getattr(self.kernel, "device", None), "driver", None)

    def _can(self, wat: str) -> bool:
        driver = self._driver()
        question = getattr(driver, f"has_adjustable_{wat}", None)
        if question is None:
            return False
        try:
            return bool(question())
        except Exception:  # pragma: no cover - a driver that does not co-operate
            return False

    def adjust_capabilities(self) -> dict:
        return {"power": self._can("power"), "speed": self._can("speed")}

    def adjustment(self) -> dict:
        """What is adjusted right now, as a factor (1.0 = as designed)."""
        driver = self._driver()
        caps = self.adjust_capabilities()
        return {
            "power": float(getattr(driver, "power_scale", 1.0) or 1.0)
            if caps["power"]
            else None,
            "speed": float(getattr(driver, "speed_scale", 1.0) or 1.0)
            if caps["speed"]
            else None,
            "supported": caps,
        }

    def adjust(self, power=None, speed=None) -> dict:
        """
        Adjusting speed and power, while the job is running as well.

        The factor is a multiplication on what the layer says, not a new value: the layer
        keeps its setting, because that is evidence (it may come from a preset). This is a
        correction to one burn session.
        """
        driver = self._driver()
        if driver is None:
            raise DesignError(
                "There is no active machine. Choose one in the machine settings.",
                code="machine.noneActive",
            )
        applied = {}
        for name, value in (("power", power), ("speed", speed)):
            if value is None:
                continue
            if not self._can(name):
                raise DesignError(
                    "The speed and power of this machine cannot be changed during a "
                    "job. Stop the job, change the layer and start again.",
                    code="machine.noAdjusting",
                )
            factor = _finite(value, name)
            if not self.ADJUST_MIN <= factor <= self.ADJUST_MAX:
                raise DesignError(
                    f"{factor * 100:.0f}% is not possible during a job. Choose between "
                    f"{self.ADJUST_MIN * 100:.0f}% and {self.ADJUST_MAX * 100:.0f}%.",
                    code="machine.adjustRange",
                    values={
                        "factor": round(factor * 100),
                        "min": round(self.ADJUST_MIN * 100),
                        "max": round(self.ADJUST_MAX * 100),
                    },
                )
            getattr(driver, f"set_{name}_scale")(factor)
            applied[name] = factor
        if not applied:
            raise DesignError(
                "Give a factor for speed or power.",
                code="machine.adjustNothing",
            )
        return {**self.adjustment(), "applied": applied}

    def unlock(self) -> dict:
        """Release the motors, so the head can be moved by hand.

        The full guard, with its own sentence for the burning half. These two were the
        only members of `MOVES` that asked `_idle()` nothing, so they went through
        during a burn — measured: with a running job in the spooler, `unlock()` reached
        the runner with `('unlock',)`. Releasing the motors then takes the drive out
        from under a head that is following a path and the job is lost, and there is no
        legitimate "let go" in the middle of one: whoever wants to move the head by
        hand stops the job first.
        """
        self._idle(_motors_while_burning)
        self._require("unlock")
        return {"output": on_the_line(self._link_for_the_machine().unlock)}

    def lock(self) -> dict:
        """Hold the motors again.

        The same guard as `unlock`, because it is the counterpart: half a rule is the
        half somebody reads wrongly later.
        """
        self._idle(_motors_while_burning)
        self._require("lock")
        return {"output": on_the_line(self._link_for_the_machine().lock)}
