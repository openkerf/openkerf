"""
Keeping track of whether the work on the bed is also in its file.

MeerK40t itself has no "changed since saving" flag. A plain flag of our own is not enough
either: a save takes time, and a change made while the file is being written must not be
declared saved when it lands. So every change raises `revision`, and a save says which
revision it wrote.

Changes are marked in three places, and one is enough: every console command that does not
demonstrably only read (`touch(command)`), every direct tree change (the `_refresh` of the
editors), and every write route in `CHANGES` once it has answered (`gate.Passing`, which also
covers the tail of an edit that ran a console command first and set the rest directly).
"""

import re
import secrets
import threading
from contextlib import contextmanager

# Commands that do not change the design.
# `plan` builds a cut plan from the existing operations; it does not touch the element tree,
# so a time estimate does not make your design dirty. The second half talks to the machine,
# the camera or the device list.
READ_ONLY = {
    "version", "save", "flush", "channel", "help", "plan",
    "spool", "device", "camera0", "home", "physical_home", "move_absolute",
    "move_relative", "lock", "unlock", "pause", "resume", "estop", "abort", "focusz",
}

#: The write routes that change something a project file holds: shapes, layers, sheets and
#: the list of a series. `test_keeper.py` holds every write route of the app against this
#: list, so a new one has to choose. Those that also preview are in `BY_WHAT_THEY_ASK`.
CHANGES = tuple(
    (method, re.compile(f"^{path}$"))
    for method, path in (
        ("*", r"/api/design/(?!clipboard/copy$|fonts/import$|generate/preview$|text/preview$|palette$|stencil$|corners$|offset$).+"),
        ("POST", r"/api/job/load"),
        ("POST", r"/api/clipart/insert"),
        ("POST", r"/api/sheets"),
        ("PATCH", r"/api/sheets/[^/]+"),
        ("DELETE", r"/api/sheets/[^/]+"),
        ("POST", r"/api/sheets/[^/]+/move"),
        ("POST", r"/api/series/attach"),
        ("DELETE", r"/api/series"),
        ("POST", r"/api/series/plate"),
        ("POST", r"/api/library/presets/[^/]+/apply"),
        ("POST", r"/api/library/testgrids"),
        ("POST", r"/api/library/testgrids/[^/]+/remove-from-design"),
    )
)


#: These change the work or only look, and their body says which: a colour for the selection
#: or for new work, an edit or its preview.
BY_WHAT_THEY_ASK = {
    "/api/design/palette": lambda body: bool(body.get("ids")),
    "/api/design/stencil": lambda body: not body.get("preview"),
    "/api/design/corners": lambda body: not body.get("preview"),
    "/api/design/offset": lambda body: not body.get("preview"),
}

#: Not a change to save, and yet about the list on the bed. They read it, work and write it
#: back; with another project in between, its list was replaced by that of the first. The
#: steps of a tile run are the same kind: a burn that was still planning put its own copy back.
STEPS = re.compile(
    r"^/api/(series/(row|start|advance|redo|stop)|tiling/(start|align|advance|cancel))$"
)

#: The steps that also say: do not burn. A burn still building its plan is held back by them,
#: as Stop does, or the laser starts after somebody pressed "Stop these tiles".
HOLDS_BACK = re.compile(r"^/api/(series/stop|tiling/cancel)$")

#: Another state of the same work. Alone as well, but a burn that has copied the drawing does
#: not mind (`gate.py`).
UNDOES = re.compile(r"^/api/design/(undo|redo)$")

#: What sends the work on the bed to the machine, or the head around it. Alone until that
#: has been read off the bed, so that it is the work it was meant for and nothing in between
#: (`Pass.enter`).
BURNS = re.compile(
    r"^/api/(job/start|tiling/burn|series/burn|machine/upload|machine/frame)$"
)


def changes_the_work(method: str, path: str) -> bool:
    """Whether this request, once it has succeeded, changed what a project file holds."""
    if method in ("GET", "HEAD", "OPTIONS"):
        return False
    return any(m in ("*", method) and p.match(path) for m, p in CHANGES)


def burns_the_work(method: str, path: str) -> bool:
    return method == "POST" and bool(BURNS.match(path))


#: The orders that put other work on the bed, or the bed's work under another name. They run
#: alone (`gate.py`). `named` ones say something about the work that was there when they were
#: sent, and are refused like an edit once that has gone.
EXCHANGES = tuple(
    (method, re.compile(f"^{path}$"), kind)
    for method, path, kind in (
        ("POST", r"/api/project/new", "any"),
        ("POST", r"/api/project/open", "any"),
        ("POST", r"/api/project/removed/[^/]+", "any"),
        ("POST", r"/api/projects/[^/]+", "named"),
        ("POST", r"/api/projects/[^/]+/open", "any"),
        ("POST", r"/api/projects/[^/]+/versions/[^/]+/(restore|copy)", "any"),
        ("DELETE", r"/api/projects/[^/]+", "any"),
        ("POST", r"/api/sheets/[^/]+/activate", "any"),
        ("POST", r"/api/sheets/[^/]+/move", "named"),
        ("DELETE", r"/api/sheets/[^/]+", "named"),
        # A box that does not fit goes on over sheets of its own, one after the other.
        ("POST", r"/api/design/generate/box", "named"),
        # The engine puts a whole other tree in place; an edit in the middle of that finds
        # no branch for its layers (a 500, twice in 2900 requests).
        ("POST", r"/api/design/(undo|redo)", "named"),
    )
)


def exchanges_the_work(method: str, path: str) -> str | None:
    """Whether this request has to be alone, and of which kind it is."""
    return next((k for m, p, k in EXCHANGES if m == method and p.match(path)), None)


class Document:
    def __init__(self):
        #: Held by whatever needs the work as a whole to stand still: writing it to its
        #: file, putting other work in its place, switching sheets, and copying the
        #: drawing into a plan. Edits do not take it — a save never holds
        #: up a drag; the revision tells whether one came in meanwhile. What keeps an edit
        #: out while other work comes on the bed is the gate, and not this lock.
        self.lock = threading.RLock()
        self.revision = 0
        self.saved_revision = 0
        #: Goes up when other work comes on the bed.
        self.bed = 0
        #: Goes up at every Stop, so that a burn still being prepared does not start after it.
        self.stops = 0
        #: The stops there were when the burn now at the gate was asked for; `None` without one.
        self.burn_asked_at = None
        #: The burn at the gate calls this once it has copied the drawing (`Gate.copied`).
        self.copied = lambda: None
        #: The sheet somebody is looking at; `ApiServer` fills it in.
        self.sheet = lambda: None
        #: The row of the list the bed shows; `ApiServer` fills it in.
        self.row = lambda: None
        #: Other work is being put on the bed at this moment.
        self.exchanging = False
        #: A token from before a restart is about something else.
        self._run = secrets.token_hex(4)
        from .gate import Gate  # it needs the lists above

        self.gate = Gate()
        #: Whatever has to be put right after a change; `ApiServer` fills it in.
        self.settle = lambda: None
        #: Called after every change, on the thread that made it (`Keeper.changed`).
        self.on_change = None
        self._count = threading.Lock()
        self._local = threading.local()

    @property
    def dirty(self) -> bool:
        return self.revision != self.saved_revision

    def touch(self, command: str | None = None) -> None:
        if getattr(self._local, "quiet", 0):
            return
        if command is not None:
            first = command.strip().split(" ", 1)[0]
            if first in READ_ONLY or command.startswith("clipboard copy"):
                return
        with self._count:
            self.revision += 1
        if self.on_change is not None:
            self.on_change()

    def clean(self, revision: int) -> None:
        """
        The file holds this revision.

        Taken *before* the reading or writing it is about: what came in meanwhile is not in
        the file, and calling that saved is how it gets lost.
        """
        self.saved_revision = revision

    def where(self) -> tuple:
        """What is on the bed, to tell an edit that was meant for something else."""
        return self.bed, self.sheet()

    def work(self) -> str:
        """
        This work and no other, for a screen that shows it and later asks to burn it.

        Goes with every answer the interface builds its picture of a job from, taken before
        that answer is read. A change, other work, another sheet and another row of a series
        all give another one; saving and renaming do not.
        """
        there = f"{self._run}.{self.bed}.{self.revision}.{self.row()}.{self.sheet()}"
        # Halfway an order what somebody reads may be half of it.
        return f"{there}.halfway" if self.exchanging else there

    def still_at(self, where: tuple) -> bool:
        """Until somebody asks for the sheets there is no telling which one it is."""
        bed, sheet = self.where()
        return bed == where[0] and (sheet == where[1] or None in (sheet, where[1]))

    @contextmanager
    def quiet(self):
        """What this thread does in here is not a change: loading, or putting back."""
        self._local.quiet = getattr(self._local, "quiet", 0) + 1
        try:
            yield
        finally:
            self._local.quiet -= 1

    @contextmanager
    def aside(self):
        """
        The drawing is different for a moment and put back afterwards.

        Quiet, and nobody may save it meanwhile: a file written between a shift for the
        zero point and its return would hold the shifted drawing as the saved one.
        """
        with self.lock, self.quiet():
            yield
