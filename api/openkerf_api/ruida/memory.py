"""
What may be read from a Ruida's memory, address by address, and how to read it.

Read-only. Nothing in this module or its callers writes to the controller: no `DA 01`
write, no `E8 00` delete, no `E8 03` select or start, no `E8 04`, no `E5`. Starting a
stored file stays on the machine's own panel. A later phase may add writes for some
entries, which is why every entry carries an `access` class now; there is no write path
to use it.

**One notation.** An address is two 7-bit bytes on the wire, and the sources disagree
on how to write it down: OpenKerf's older code, ruida-pa and Ruida Bridge write the raw
pair (`05 7E`), MeerK40t's emulator and EduTech the decoded value (`0x2FE`). Here every
address is the decoded int and `wire()` encodes it with the engine's `encode14` when it
is sent: 0x200 → `04 00`, 0x2FE → `05 7E`, 0x026 → `00 26`, 0x205 → `04 05`, 0x391 →
`07 11` (asserted in `test_ruida_memory.py`). The run time of stored file n is
`0x390 + n` computed as a whole number and encoded, never `07 10+n` on the low byte,
which would overflow past n = 111.

Sources, cited per entry as:

- [M] MeerK40t at the pinned revision, `ruida/emulator.py` `mem_lookup`;
- [P] StevenIsaacs/ruida-pa `protocols/ruida/ruida_protocol.py`, which marks entries
  "verified RDC6442S" or "RDC8445S";
- [B] MrkyWtrs/ruida_bridge `ruida_bridge/app.py`, which runs against real controllers;
- [J] jnweiger/ruida-laser `doc/protocol.md`; [E] the EduTech wiki page on Ruida.

`confidence` is about the *address*: "verified" where [P], [B] or our own KH-5030 read
it on hardware, "names-agree" where only the sources' names for it agree. `unit_certain`
is about the *unit*, and is separate: a power limit is verified at its address, but
whether it counts percent or per mille is not settled, nor whether a PWM frequency is
in Hz or kHz. Where the unit is not certain the API says so and gives the raw number
only, with the candidates; none of these units has been measured on the KH-5030 yet.

`access`:

- `read`  — read-only by nature (identity, counters); never a write candidate;
- `user`  — a setting a user may one day change from OpenKerf (focus depth, jog
  distance, rotary);
- `vendor` — a machine setting a manufacturer sets (axis limits, laser limits);
- `locked` — the PC lock (0x181–0x187) and card lock (0x591). Never written, and not
  even read: `readable()` leaves them out, and `wire()` refuses them.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from meerk40t.ruida.rdjob import decode35, decodeu35, encode14

#: The status word, as the monitor reads it (`MEM_MACHINE_STATUS`, `04 00`).
STATUS = 0x200
#: How many documents the controller holds ([J][P][B] on hardware; [M]).
FILE_COUNT = 0x205
#: The stored run time of document n is at FILE_TIME_BASE + n, in milliseconds per [B]
#: on hardware and [M] (which answers 100 for every file).
FILE_TIME_BASE = 0x390
#: Mainboard version: a NUL-terminated string, not five value bytes ([M][P]).
FIRMWARE = 0x2FF
CARD_ID = 0x2FE

#: Decoders. `u35` and `s35` are the engine's `decodeu35`/`decode35` on the five value
#: bytes; `hex` is `u35` shown as hex because its bits are not known; `string` is
#: ASCII up to the first NUL.
DECODERS = ("u35", "s35", "hex", "string")
ACCESS = ("read", "user", "vendor", "locked")
CONFIDENCE = ("verified", "names-agree")


@dataclass(frozen=True)
class Entry:
    key: str
    group: str
    address: int
    label: str
    decoder: str = "u35"
    #: The unit of `value` when `unit_certain`; else None and the candidates below.
    unit: str | None = None
    unit_certain: bool = True
    unit_candidates: tuple[str, ...] = field(default=())
    confidence: str = "verified"
    access: str = "vendor"
    source: str = ""

    def wire(self) -> bytes:
        """The address as it goes on the wire; a locked one is refused."""
        return wire(self.address)


def wire(address: int) -> bytes:
    """`encode14(address)`; refuses the lock addresses so no caller can reach them."""
    if is_locked(address):
        raise ValueError(f"Address 0x{address:03X} is a controller lock and is never read.")
    if not 0 <= address <= 0x1FFF:
        raise ValueError(f"Address 0x{address:X} is outside the controller's memory map.")
    return encode14(address)


def is_locked(address: int) -> bool:
    return 0x181 <= address <= 0x187 or address == 0x591


def file_time(number: int) -> int:
    """The address of stored document `number`'s run time (1-based)."""
    return FILE_TIME_BASE + number


def decode(entry_decoder: str, reply: bytes):
    """
    The value in a reply to a memory read, by decoder; raises ValueError if it does
    not fit. A `string` reply is `DA 01 hi lo <ASCII> 00`; one that came back as the
    usual nine bytes is read as a string when its five bytes are printable ASCII ending
    in NUL, and otherwise as a number in hex, so neither form is lost.
    """
    body = bytes(reply[4:])
    if entry_decoder == "string":
        text = body.split(b"\x00", 1)[0]
        if len(reply) == 9 and not (body.endswith(b"\x00") and text and _printable(text)):
            return f"0x{decodeu35(body):X}"
        if not _printable(text):
            raise ValueError("The version is not printable text.")
        return text.decode("ascii")
    if len(reply) != 9:
        raise ValueError(f"A memory answer is nine bytes, not {len(reply)}.")
    if entry_decoder == "s35":
        return decode35(body)
    if entry_decoder == "hex":
        return f"0x{decodeu35(body):X}"
    return decodeu35(body)


def raw(reply: bytes):
    """The undecoded value: the 35-bit number for a nine-byte answer, else None."""
    if len(reply) == 9:
        return decodeu35(bytes(reply[4:9]))
    return None


def _printable(text: bytes) -> bool:
    return all(0x20 <= b <= 0x7E for b in text)


# -- the table ------------------------------------------------------------------------

_UM = "µm"
_UMS = "µm/s"
_UMS2 = "µm/s²"


def _axis(name: str, base: int) -> list[Entry]:
    """
    The per-axis block: X at 0x020, Y 0x030, Z 0x040, U 0x050 ([E][M]; offsets
    verified on an RDC8445S by [P] for +0x1 and +0x3..+0xA).
    """
    group = f"axis_{name.lower()}"
    k = name.lower()
    return [
        Entry(f"{k}.control", group, base + 0x0, f"{name} axis control bits", "hex",
              confidence="names-agree", source="[M][E]; bit meanings unknown"),
        Entry(f"{k}.step_length", group, base + 0x1, f"{name} step length", unit=None,
              unit_certain=False, unit_candidates=("nm", "µm"),
              source="[P] RDC8445S; unit not settled"),
        Entry(f"{k}.max_speed", group, base + 0x3, f"{name} maximum speed", unit=_UMS,
              source="[P][M]"),
        Entry(f"{k}.start_speed", group, base + 0x4, f"{name} start speed", unit=_UMS,
              source="[P][M]"),
        Entry(f"{k}.max_acceleration", group, base + 0x5, f"{name} maximum acceleration",
              unit=_UMS2, source="[P][M]"),
        Entry(f"{k}.range", group, base + 0x6, f"{name} range", unit=_UM,
              source="[P][M][B]"),
        Entry(f"{k}.jog_start_speed", group, base + 0x7, f"{name} key start speed",
              unit=None, unit_certain=False, unit_candidates=(_UMS,), source="[P]"),
        Entry(f"{k}.jog_acceleration", group, base + 0x8, f"{name} key acceleration",
              unit=None, unit_certain=False, unit_candidates=(_UMS2,), source="[P]"),
        Entry(f"{k}.emergency_deceleration", group, base + 0x9,
              f"{name} emergency deceleration", unit=None, unit_certain=False,
              unit_candidates=(_UMS2,), source="[P]"),
        Entry(f"{k}.home_offset", group, base + 0xA, f"{name} home offset", unit=_UM,
              source="[P]"),
        Entry(f"{k}.backlash", group, base + 0xB, f"{name} backlash", unit=None,
              unit_certain=False, unit_candidates=(_UM,), confidence="names-agree",
              source="[M][E]"),
    ]


def _laser(number: int, base: int, confidence: str) -> list[Entry]:
    group = f"laser_{number}"
    return [
        Entry(f"laser{number}.pwm_frequency", group, base, f"Laser {number} PWM frequency",
              unit=None, unit_certain=False, unit_candidates=("Hz", "kHz"),
              confidence=confidence, source="[P][M]; unit not settled"),
        Entry(f"laser{number}.min_power", group, base + 1, f"Laser {number} minimum power",
              unit=None, unit_certain=False, unit_candidates=("%", "‰"),
              confidence=confidence, source="[P][M]; % or ‰ not settled"),
        Entry(f"laser{number}.max_power", group, base + 2, f"Laser {number} maximum power",
              unit=None, unit_certain=False, unit_candidates=("%", "‰"),
              confidence=confidence, source="[P][M]; % or ‰ not settled"),
    ]


TABLE: tuple[Entry, ...] = tuple([
    # identity
    Entry("card_id", "identity", CARD_ID, "Card ID", "hex", access="read",
          source="[M][P][B]; 0x65106510 RDC6442S, 0x65006500 RDC6442G"),
    Entry("firmware", "identity", FIRMWARE, "Mainboard version", "string", access="read",
          source="[M][P]; a C string"),
    # work area
    Entry("work.x_range", "work_area", 0x026, "X range", unit=_UM, source="[P][M][B]"),
    Entry("work.y_range", "work_area", 0x036, "Y range", unit=_UM, source="[P][M][B]"),
    Entry("work.z_range", "work_area", 0x046, "Z range", unit=_UM, source="[P] RDC8445S"),
    Entry("work.u_range", "work_area", 0x056, "U range", unit=_UM, source="[P] RDC8445S"),
    # axes — the ranges again under each axis would read the same address twice, so
    # the per-axis blocks leave +0x6 out.
    *[e for e in _axis("X", 0x020) if e.address != 0x026],
    *[e for e in _axis("Y", 0x030) if e.address != 0x036],
    *[e for e in _axis("Z", 0x040) if e.address != 0x046],
    *[e for e in _axis("U", 0x050) if e.address != 0x056],
    # lasers
    *_laser(1, 0x011, "verified"),
    *_laser(2, 0x017, "names-agree"),
    # motion
    Entry("motion.idle_speed", "motion", 0x005, "Idle (G0) speed", unit=_UMS,
          confidence="names-agree", source="[M] 'G0 Velocity'"),
    Entry("motion.home_speed", "motion", 0x00C, "Home speed", unit=_UMS,
          confidence="names-agree", source="[M][E]"),
    Entry("motion.idle_acceleration", "motion", 0x10A, "Idle (G0) acceleration",
          unit=_UMS2, confidence="names-agree", source="[M][E]"),
    # user
    Entry("user.focus_depth", "user", 0x10E, "Focus depth", unit=_UM, access="user",
          source="[P] RDC8445S"),
    Entry("user.jog_distance", "user", 0x10C, "Manual (jog) distance", unit=_UM,
          access="user", confidence="names-agree", source="[M][E]"),
    Entry("user.panel_fast_speed", "user", 0x131, "Panel jog fast speed", unit=_UMS,
          access="user", confidence="names-agree", source="[M][E]"),
    Entry("user.panel_slow_speed", "user", 0x132, "Panel jog slow speed", unit=_UMS,
          access="user", confidence="names-agree", source="[M][E]"),
    Entry("user.system_settings", "user", 0x100, "System settings bits", "hex",
          access="user", confidence="names-agree",
          source="[M][E]; return position 0x0000 origin, 0x4000 none, 0x8000 absolute"),
    # rotary — what LightBurn writes ([B])
    Entry("rotary.enabled", "rotary", 0x126, "Rotary enabled (user parameter 1)",
          access="user", source="[B]"),
    Entry("rotary.pulses", "rotary", 0x11F, "Rotary pulses per revolution",
          access="user", unit=None, unit_certain=False, unit_candidates=("pulses",),
          source="[B]"),
    Entry("rotary.diameter", "rotary", 0x121, "Rotary diameter", unit=_UM, access="user",
          source="[B]"),
    # counters — read-only by nature
    Entry("count.open_time", "counters", 0x201, "Total power-on time", unit=None,
          unit_certain=False, unit_candidates=("s",), confidence="names-agree",
          access="read", source="[M] 'Total Open Time (s)'"),
    Entry("count.work_time", "counters", 0x202, "Total work time", unit=None,
          unit_certain=False, unit_candidates=("s",), confidence="names-agree",
          access="read", source="[M] 'Total Work Time (s)'"),
    Entry("count.work_count", "counters", 0x203, "Total jobs run", unit="count",
          confidence="names-agree", access="read", source="[M]"),
    Entry("count.previous_work_time", "counters", 0x208, "Previous job time", unit=None,
          unit_certain=False, unit_candidates=("s", "ms"), confidence="names-agree",
          access="read", source="[M]"),
    Entry("count.laser_time", "counters", 0x211, "Total laser time", unit=None,
          unit_certain=False, unit_candidates=("s",), confidence="names-agree",
          access="read", source="[M]"),
    Entry("count.x_travel", "counters", 0x223, "X total travel", unit=None,
          unit_certain=False, unit_candidates=("m",), confidence="names-agree",
          access="read", source="[M] 'X Total Travel (m)'"),
    Entry("count.y_travel", "counters", 0x233, "Y total travel", unit=None,
          unit_certain=False, unit_candidates=("m",), confidence="names-agree",
          access="read", source="[M] 'Y Total Travel (m)'"),
    # locks: in the table so the rule is data, never read and never written.
    *[Entry(f"lock.pc_{i}", "locks", 0x181 + i, f"PC lock {i}", access="locked",
            confidence="names-agree", source="[M]") for i in range(7)],
    Entry("lock.card", "locks", 0x591, "Card lock", access="locked",
          confidence="names-agree", source="[M]"),
])

#: The groups, in the order a screen lists them.
GROUPS = ("identity", "work_area", "axis_x", "axis_y", "axis_z", "axis_u", "laser_1",
          "laser_2", "motion", "user", "rotary", "counters")


def readable() -> tuple[Entry, ...]:
    """Every entry a read asks for: all but the locked ones."""
    return tuple(e for e in TABLE if e.access != "locked")


def by_key(key: str) -> Entry:
    return next(e for e in TABLE if e.key == key)
