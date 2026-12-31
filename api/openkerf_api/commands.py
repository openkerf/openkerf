"""
Serialised console execution and device capability detection.

Every write action goes through here. Console commands mutate shared kernel
state, so they are executed one at a time under a lock — HTTP requests arrive
on uvicorn worker threads and must not interleave mid-pipeline.
"""

import re
import threading
from contextlib import contextmanager, nullcontext

from . import effects
from .busy import (
    a_job_is_running,
    refuse_before_the_first_status,
    refuse_while_a_file_is_being_sent,
)
from .link import (
    refused_to_start,
    link_for,
    on_the_line,
    stop_on_the_line,
)

ANSI = re.compile(r"\x1b\[[0-9;]*[a-zA-Z]")

# The console reports failures as plain text on the channel rather than raising,
# so these are the markers that tell us a command did not take effect.
ERROR_MARKERS = (
    "is not a registered command",
    "Syntax Error",
    "Bad provider",
    "did not exist",
    # The engine reports an unreadable file only on the console channel and then returns
    # neatly. Without this marker HTTP 200 {"ok":true} came out of a file that was never
    # read — the user sees an empty bed and no reason at all why.
    "File is Malformed",
)

# The full job pipeline in one line: console commands chain through their
# input/output types only within a single line (verified against the engine).
#
# `clear` is not there for decoration. `plan copy` *adds* to the plan that is already there
# (planner.py:593, `data.append`), and the plan is kernel-global and stays after spooling.
# So without clear the second start carried the same work twice, the third three times, and
# the time estimate grew by a factor per press of the button — measured: 1701 s, 3364 s,
# 5027 s for the same design. That is the source of "150:40:23 for the same work" from gap
# B1: not one wrong formula but eleven copies of the same job in one plan. Worse than the
# number is what would have been burned: the machine cuts over every shape just as often.
# `spool` is a line of its own: just before it we look whether Stop was pressed.
PLAN_ALL = "plan clear copy preprocess validate blob preopt optimize"

# The same pipeline, but cut in two so that something can be put in the plan between
# `copy` and the rest. Only used when a layer carries a Z step; without that the line above
# stays literally what it was.
PLAN_COPY = "plan clear copy"
# The same route in two pieces, for mutators that need the cutcode.
PLAN_BLOB = "plan preprocess validate blob preopt optimize"
PLAN_SPOOL = "plan spool"


#: The plan pipeline in phases, for a build that has to be interruptible.
#:
#: Cut into pieces on purpose: each line starts with `plan`, which fetches the
#: kernel-global plan again, so the phases chain through it and not through the
#: console's input/output types. Measured identical to the one-liner (same cut
#: object count on 10, 100, 200, 400 and 960 shapes). What the pieces buy is the
#: gap between them: a job that wants the plan gets it there instead of after the
#: whole build. Measured per phase at 960 squares: copy 0.006 s, preprocess
#: 0.008 s, validate 0.000 s, blob 0.260 s, preopt 0.000 s, optimize 2.261 s.
PREVIEW_PHASES = ("plan preprocess", "plan validate", "plan blob")


def _is_damaged(path: str) -> bool:
    """Whether a file of a kind we do open cannot be read as that kind.

    Only asked when nothing came out of it. Pillow for a picture and an XML parser for an
    SVG; anything else is not judged here, and "holds no shapes" stays what we say.
    """
    lower = path.lower()
    try:
        if lower.endswith(".svg"):
            from xml.etree import ElementTree

            ElementTree.parse(path)
        elif lower.endswith(
            (".png", ".jpg", ".jpeg", ".jpe", ".bmp", ".gif", ".webp", ".tiff", ".ico")
        ):
            from PIL import Image

            with Image.open(path) as picture:
                picture.load()
    except Exception:
        return True
    return False


#: How hard a head brakes and pulls up at the end of a raster line, in mm/s².
#:
#: From the one raster timed on the KH-5030: a filled 20 × 10 mm at 150 mm/s took 77 s
#: where the lines alone make 54 s. The fineness was not noted, but the size of the file was
#: (12,177 bytes), and that fits 1000 dpi in one pass and 500 dpi in two: 394 lines both
#: ways, so 58 ms per turn. One measurement, so a machine with another motor differs.
LINE_END_ACCELERATION = 5200.0

#: A galvo turns a mirror and not a head.
GALVO = "balor"


def turning_seconds(speed_mm_s, turns, device=None) -> float:
    """
    The time a head spends turning round at the ends of raster lines.

    From full speed to a stand and back, so `2 v / a` each. The engine counts the lines and
    not the turns, and on a fine raster that is a third of the time.
    """
    if GALVO in str(getattr(device, "registered_path", "") or ""):
        return 0.0
    try:
        return max(0.0, 2.0 * float(speed_mm_s) / LINE_END_ACCELERATION * float(turns))
    except (TypeError, ValueError):
        return 0.0


def raster_turning(item, device=None) -> float:
    """`turning_seconds` of one piece of a plan; nothing for a piece that is no raster."""
    if type(item).__name__ != "RasterCut":
        return 0.0
    lines = item.height if item.horizontal else item.width
    # One way only: back again empty, so two turns for every line.
    turns = lines if item.bidirectional else 2 * lines
    return turning_seconds((item.settings or {}).get("speed"), turns, device)


def plan_seconds(items, device=None) -> tuple[float, int]:
    """
    Burn time plus travel time of a built plan, and how many items it holds.

    `duration_cut` + `duration_travel` per item, the sum the exact estimate has always
    made (`Drawing._plan_estimate_locked`) and the one a Ruida job is timed against
    (`build_job_bytes`). An item without them — a `ConsoleOperation` such as a Z step —
    adds nothing; one that breaks adds nothing rather than sinking the sum. On top of that
    the turns of a raster (`raster_turning`), which the engine leaves out.
    """
    seconds = 0.0
    pieces = 0
    for item in items or []:
        for name in ("duration_cut", "duration_travel"):
            fn = getattr(item, name, None)
            if callable(fn):
                try:
                    seconds += float(fn())
                except Exception:
                    pass
        flat = getattr(item, "flat", None)
        for piece in flat() if callable(flat) else ():
            seconds += raster_turning(piece, device)
        pieces += 1
    return seconds, pieces


#: The nodes whose box follows from their outline, and what holds them.
MEASURED = (
    "elem rect", "elem ellipse", "elem path", "elem line", "elem polyline",
    "group", "file", "effect hatch", "effect wobble",
)


def nothing_to_burn():
    from .edits import DesignError

    return DesignError(
        "There is nothing to burn. Draw or load something, and put it in a "
        "layer that burns: a layer that is switched off is skipped.",
        code="job.nothingToBurn",
    )


class JobFile(bytes):
    """
    An RD file as `build_job_bytes` makes it, with the cut plan's estimate beside it.

    `seconds` is `plan_seconds` of the very plan the bytes were written from — mutators,
    rotary and all — so the job on the line is timed against itself and not against a
    second build that could have read a changed design. `None` when it could not be
    worked out. Everything else treats it as the bytes it is.
    """

    seconds: float | None = None
    #: What this file burns, step by step (`CutPath.of_a_burn`), for the burn screen.
    path: dict | None = None
    #: What tells from the head where this job is (`HeadClock`).
    head = None


class PlanYielded(RuntimeError):
    """A preview build gave the plan up because a job claimed it."""


class CommandError(RuntimeError):
    def __init__(self, command, output):
        super().__init__(f"Command failed: {command}")
        self.command = command
        self.output = output


class CommandRunner:
    def __init__(self, kernel, document=None):
        self.kernel = kernel
        self._lock = threading.Lock()
        # The cut plan is kernel-global: `plan copy` adds to whatever is there and
        # `plan clear` throws away whatever somebody else was reading. So a whole
        # pipeline needs a lock of its own, above the per-line one — otherwise two
        # pipelines interleave and both get half a plan.
        self._plan_lock = threading.RLock()
        # How often a real job has claimed the plan. A preview build watches this
        # number and gives way when it moves; it does not need to know who moved it.
        self._plan_claims = 0
        #: How many of those are at work now.
        self._plans_for_real = 0
        #: Set by the server: makes the picture of a plan (`CutPath.of_a_burn`).
        self.path_of = None
        #: What that needs of the drawing; a burn asks it before the drawing is let go.
        self.note_layers = None
        self._noted = None
        #: What the job started last burns; None before the first. Read it with `burning`.
        self.burn_path: dict | None = None
        #: The machine it was started on, and what each job in the engine's queue burns.
        self._burn_on = None
        self._queued_paths: list[tuple[object, dict | None]] = []
        # Set by the server; every write command makes the design dirty.
        self.document = document
        # Set by the server as well: the rotary, which scales Y while the plan is being
        # built (see rotary.py). None means "no rotary layer at all", which is what a test
        # or a script that builds a runner of its own gets.
        self.rotary = None
        # `build_job_bytes`'s own driver, reused across calls; see there. `None` until
        # first asked for, and thrown away the moment the active device no longer
        # matches `_upload_device` — it belongs to one device, not to this runner.
        self._upload_driver = None
        self._upload_device = None

    def run(self, command: str) -> list[str]:
        """Execute one console line and return its output. Raises CommandError."""
        captured: list[str] = []
        channel = self.kernel.channel("console")

        with self._lock:
            channel.watch(captured.append)
            try:
                self.kernel.console(command + "\n")
            finally:
                channel.unwatch(captured.append)

        if self.document is not None:
            self.document.touch(command)
        output = [ANSI.sub("", str(line)).strip() for line in captured]
        output = [line for line in output if line]
        for line in output:
            if any(marker in line for marker in ERROR_MARKERS):
                raise CommandError(command, output)
        return output

    def supports(self, name: str, input_type: str = "None") -> bool:
        """
        Whether the active device provides this console command.

        `find` searches the active services first and then the kernel — exactly
        what the console parser does — so this reflects the device that is
        actually selected. pause/resume/estop are registered by device services
        (Ruida and Lihuiyu both do), not by the kernel, so availability changes
        when the user switches device; the dummy device has none of them.
        """
        return any(True for _ in self.kernel.find("command", input_type, f"{name}$"))

    def capabilities(self) -> dict:
        # Pause, resume and stop from the machine's link: a Ruida's own line answers
        # for itself, every other laser's `EngineLink` asks this console as before.
        link = self.link()
        motion = link.motion_capabilities()
        return {
            "start": self.supports("plan") and self.supports("spool"),
            "pause": bool(motion.get("pause")),
            "resume": bool(motion.get("resume")),
            "stop": bool(motion.get("stop")),
            # A link that carries jobs holds one job at a time and has no queue to
            # clear (`clear_queue`); the spooler's machines keep theirs.
            "clear_queue": self.supports("spool")
            and not getattr(link, "carries_jobs", False),
            "load": self.supports("load"),
            # Whether a job can be put in the machine's memory as a file. Reported
            # rather than left to be found out on the button, because it is the one
            # refusal of that route that is about the machine standing there: on a K40
            # the control can be grey with a reason instead of a press that can only
            # fail.
            "upload": self.keeps_files(),
        }

    def keeps_files(self) -> bool:
        """Whether the active machine has a memory to put a file in.

        Which is a Ruida, and is asked as "does its controller hold an `RDJob`" rather
        than by the name of the driver: that object is what `build_job_bytes` writes
        into, so this is the same question the refusal below asks, and there is one
        answer to it instead of a list of driver names kept up to date in two places.
        """
        device = getattr(self.kernel, "device", None)
        live_driver = getattr(device, "driver", None)
        live_controller = getattr(live_driver, "controller", None)
        return live_controller is not None and hasattr(live_controller, "job")

    # --------------------------------------------------------------- actions

    def load(self, path) -> list[str]:
        """The engine's `load`, with the hatches and wobbles as this program has them."""
        elements = self.kernel.elements
        there = {id(node) for node in elements.elems_nodes()}
        effects.revive(path)
        output = self.run(f'load "{path}"')
        effects.settle(elements)
        # The reader gives a turned rectangle with round corners the box round its box: one of
        # 60 x 30 mm at 25 degrees was 2 mm too large on each side, and resized to 80 x 80 mm
        # it landed up to 6 mm beside its place. And a file from before `stretching.box_of` has
        # the wrong box of a curve written in it. So every outline measures itself again.
        for node in elements.elems_nodes():
            if id(node) not in there and node.type in MEASURED:
                node.set_dirty_bounds()
        return output

    def load_our_own(self, path) -> list[str]:
        """
        A sheet or a project, which says itself what is in which layer.

        In a file without any layer the engine sorts the shapes itself: work that burned
        nothing came back in an "Engrave" at 20 mm/s and 100 %.
        """
        elements = self.kernel.elements
        sorts, elements.classify_new = elements.classify_new, False
        try:
            return self.load(path)
        finally:
            elements.classify_new = sorts

    def load_file(self, path: str) -> list[str]:
        """
        Reading a file in, and being honest when that does not work.

        The console reports a failure as text on the channel and then simply returns, so
        without this check "succeeded" came out of a file that was never read. Two things can
        go wrong: the file is unreadable (the engine shouts "File is Malformed"), or it is
        readable but empty — an SVG without shapes loads without complaint and produces an
        empty bed. Both get their own sentence here, in the language of somebody who wanted to
        open a drawing.

        A damaged photo and a `.txt` leave the bed empty just as quietly, without the
        engine raising anything: measured, both came back as "holds no shapes, look for a
        hidden layer". So an empty bed is asked why before it is called a drawing without
        shapes.
        """
        from .edits import DesignError

        name = path.rsplit("/", 1)[-1]
        voor = self._element_count()
        try:
            output = self.load(path)
        except CommandError as e:
            raise DesignError(
                f"“{name}” cannot be read. Check that it is an SVG, DXF, PNG, JPG or RD "
                "file and that it is not damaged.",
                code="load.unreadable",
                values={"name": name},
                technical="\n".join(str(line) for line in e.output or []),
            ) from e
        if self._element_count() <= voor:
            if not self._can_open(path):
                raise DesignError(
                    f"OpenKerf cannot open “{name}”. Use an SVG, DXF, PNG, JPG or RD file.",
                    code="load.unsupported",
                    values={"name": name},
                )
            if _is_damaged(path):
                raise DesignError(
                    f"“{name}” cannot be read. Check that it is an SVG, DXF, PNG, JPG or RD "
                    "file and that it is not damaged.",
                    code="load.unreadable",
                    values={"name": name},
                )
            raise DesignError(
                f"“{name}” holds no shapes. Look in the drawing program whether "
                "everything stands on a hidden layer.",
                code="load.noShapes",
                values={"name": name},
            )
        return output

    def _can_open(self, path: str) -> bool:
        """Whether any loader takes this kind of file, by the engine's own list."""
        for loader, _name, _short in self.kernel.find("load"):
            for _description, extensions, _mime in loader.load_types():
                if path.lower().endswith(extensions):
                    return True
        return False

    def _element_count(self) -> int:
        """How many shapes are in the tree; 0 when the engine does not co-operate."""
        try:
            return sum(1 for _ in self.kernel.elements.elems())
        except Exception:
            return 0

    def start_job(self, name: str | None = None, mutators=()) -> list[str]:
        """
        Building the plan and sending it to the machine.

        First look at *whether* there is anything to burn. An empty design ran cheerfully
        through here and reported "succeeded": the user presses start, the app says yes, and
        nothing happens at the machine. That is the most annoying kind of mistake — you go and
        state beside it waiting.

        `mutators` are operations on the copied plan (tiles, Z steps). See `_plan_and_spool`.

        Two roads from here, chosen by the machine's link (`link.py`). A link that
        `carries_jobs` — a Ruida over our own line — gets the job as one RD file,
        built by `build_job_bytes` with the same mutators, rotary and claim on the plan
        the spooler's road applies, and streams it on a worker of its own. Every other
        laser plans and spools exactly as before.
        """
        # Not while a file is going out: the spooler would pick this up and the
        # driver write it down the line the upload is using. In the runner and not
        # in the route, so the tile burn (`tilerun.py:734`) and the series burn
        # (`series.py:2278`) — the other two callers of this method — are covered by
        # the same line.
        refuse_while_a_file_is_being_sent(self.kernel)
        stops = getattr(self.document, "burn_asked_at", None)
        if stops is None:
            stops = self._stops()
        link = self.link()
        if getattr(link, "carries_jobs", False):
            output = self._start_on_the_line(link, name, mutators, stops)
        else:
            burnable = self._require_something_to_burn()
            output = self._plan_and_spool(mutators, stops)
            self._name_job(name, burnable)
        if self._stops() != stops:
            # Pressed between the last look and the sending: that stop may have reached
            # the machine before the job did, so once more.
            self.stop()
            self._refuse_after_a_stop(stops)
        return output

    def _stops(self) -> int:
        return getattr(self.document, "stops", 0)

    def _refuse_after_a_stop(self, stops: int) -> None:
        """
        The last thing before a job leaves: was Stop pressed since it was asked for?

        Building the plan of a large design takes seconds, and a Stop in that time had
        nothing to stop yet; the job then started after it.
        """
        from .edits import DesignError

        if self._stops() != stops:
            raise DesignError(
                "You pressed Stop before the job had started, so it was not started.",
                code="job.stoppedBeforeStart",
            )

    def _start_on_the_line(self, link, name, mutators, stops) -> list[str]:
        """
        `start_job` for a link that carries jobs: the RD file, then `link.start_job`.

        The refusals that cost nothing come before the build, which plans the whole
        job: nothing to burn, a job still on the line, no line at all. What the link
        itself says no to afterwards — it went away while we built, or something took
        the line meanwhile — is its `ConnectionError`, turned into a sentence here.

        No `wordlist advance` either, where `spool` runs one inside itself
        (`core/spoolers.py:57`): a series primes the list itself before every burn and
        reads that advance as drift to undo (`Series._ensure_primed`).
        """
        from .edits import DesignError

        burnable = self._require_something_to_burn()
        self._refuse_beside_a_job()
        if (link.connection() or {}).get("state") != "connected":
            raise DesignError(
                "There is no connection to the machine, so nothing was sent. Connect "
                "first, then try again.",
                code="machine.notConnected",
            )
        rd = self.build_job_bytes(mutators)
        if not rd:
            raise nothing_to_burn()
        title = self._job_title(name, burnable)
        # The plan's own estimate travels with the job: the link keeps it, and the
        # status counts the burn against it (`StatusReader.line_job_snapshot`).
        estimate = getattr(rd, "seconds", None)
        # Again: building takes seconds, and somebody may stand at the panel.
        self._refuse_beside_a_job()
        self._refuse_after_a_stop(stops)
        # Before the start and back on a refusal: the first heartbeat with this job in it
        # may come before `start_job` is back.
        earlier = self.burn_path, self._burn_on
        self.burn_path, self._burn_on = getattr(rd, "path", None), self.kernel.device
        try:
            link.start_job(
                rd, title, estimate_seconds=estimate, head=getattr(rd, "head", None)
            )
        except (ConnectionError, TimeoutError) as error:
            self.burn_path, self._burn_on = earlier
            raise refused_to_start(error) from error
        return [f"Sent {title} ({len(rd)} bytes) to the machine."]

    def _refuse_beside_a_job(self) -> None:
        """
        No job beside another, also not beside one that was started at the panel.

        That one is not on our line, so the line looked free: measured with the emulator
        at "running" and at "paused", a start answered 200 and sent the whole file, where
        moving the head and an upload were refused.
        """
        from .edits import DesignError

        refuse_before_the_first_status(self.kernel)
        if a_job_is_running(self.kernel):
            raise DesignError(
                "A job is already on this machine, so nothing was sent. Wait until it "
                "is done, or stop it.",
                code="job.alreadyOnTheMachine",
            )

    def _require_something_to_burn(self) -> int:
        """The count `start_job` does too, split out so both read it."""
        from .design import shapes_in

        burnable = 0
        for operation in self.kernel.elements.ops():
            if not str(operation.type).startswith("op "):
                continue
            if not getattr(operation, "output", True):
                continue
            burnable += len(shapes_in(operation))
        if not burnable:
            raise nothing_to_burn()
        return burnable

    def build_job_bytes(self, mutators=()) -> bytes:
        """
        The job as a file, without spooling it.

        Same pipeline as `start_job` up to and including `optimize`, and then not
        `spool` but a `RuidaDriver` of our own: it writes its commands into
        `controller.job`, an `RDJob`, and `get_contents()` is exactly the contents of
        an `.rd` file — the tail with SET_FILE_SUM and END_OF_FILE from `write_tail`
        included.

        Not `self.kernel.device.driver` — the one actually attached to the machine.
        `RuidaDriver.plot_start` ends on `controller.stop_record()`, which is
        literally `start_sending()`: on a connected Ruida, finishing the job against
        the live driver would ship the file to the machine the moment somebody asks
        for its bytes, with nobody having pressed "send". The engine hits the same
        problem in `save_job` (`ruida/device.py:603`) and solves it the same way: a
        `RuidaDriver(service)` of its own, with its own `RuidaController` and its own
        `RDJob` buffer — no connection, no send thread reaching the machine.

        `_upload_driver_for` builds that driver once per device and reuses it: a
        fresh `RuidaController` per call starts a status thread that never ends — ten
        calls to this method must not leave ten such threads running. Its buffer is
        cleared before every build instead.

        Why not `save_job` itself: it sets `controller.write` to `f.write` and then
        *executes* the RDJob, while the bytes we want are the ones that land in the
        buffer before anything is sent. Measured (CLAUDE.md): 4 bytes in the file, 623
        left in the buffer.

        The mutators are the same as an ordinary job — tiles, Z steps, series —
        including `_share_pass_settings` afterwards. Without that last one every pass
        gets its own RD layer and the controller says "file invalid".

        Returned as a `JobFile`: the bytes, with `seconds` — `plan_seconds` of this
        same plan, the sum `/api/job/estimate?exact=1` makes — which a burn on the line
        hands to the link as the job's estimate. Not `LaserJob._estimate`: that keeps
        only the last cutcode's `time_at_end_of_burn` (`core/laserjob.py:39-43`).
        """
        from .edits import DesignError
        from meerk40t.core.laserjob import LaserJob

        device = getattr(self.kernel, "device", None)
        if not self.keeps_files():
            raise DesignError(
                "This machine cannot keep files in its memory. Only a Ruida can.",
                code="upload.notRuida",
            )

        self._require_something_to_burn()
        with self.claim_plan():
            with self.rotary_applied():
                self._plan_without_spooling(mutators)
                plan = self.kernel.planner.get_or_make_plan("0")
                # Unfiltered: a Z step per pass and a focus board's height changes are
                # `ConsoleOperation` items among the cutcode, not iterable themselves,
                # and `LaserJob.execute_item` runs them through `generate()` just as
                # readily as it runs cutcode. Dropping them here would silently flatten
                # every pass onto one height.
                steps = list(plan.plan)
                # Before the driver walks the plan: what the burn will take, from
                # the plan itself.
                seconds, _ = plan_seconds(steps, self.kernel.device)
                path = self._path_of(plan, self._noted)
                driver = self._upload_driver_for(device)
                job = LaserJob("upload", steps, driver=driver)
                driver.job_start(job)
                while not job.execute():
                    pass
                driver.job_finish(job)
                built = JobFile(driver.controller.job.get_contents())
                built.seconds = seconds if seconds > 0 else None
                built.path = path
                # Here, because a rotary puts another scale on the machine's own units.
                built.head = self._head_clock(path)
                return built

    def _upload_driver_for(self, device):
        """
        The `build_job_bytes` driver for `device`, made once and reused.

        `RuidaController.__init__` unconditionally starts a daemon thread
        (`ruida/controller.py:50`) whose loop has no way out. While the device is not
        connected — and the engine's Ruida device never is: its session is
        `ClosedSession` (`ruida/closed.py`) — that loop only calls
        `service.connect()`, which `ClosedSession` turns into nothing. A fresh
        `RuidaDriver` per call would still leave one more such thread behind every
        time somebody builds a file: measured, 10 calls to
        `build_job_bytes` before this method existed left 20 extra threads running
        (a status monitor and a `_data_sender` per call, `task-1-report-fix-3.md`).
        One driver per device instead, emptied (`controller.job.buffer.clear()`)
        before each build; thrown away only when the active device changes, since a
        build driver belongs to one device and not to this runner.

        `resume_monitor()` releases `_job_lock` (`ruida/controller.py:95`), held
        since `__init__` (`:49`) to keep the status thread paused until something
        starts it for real. Left held, it is not just that thread that blocks on
        it forever: every `stop_record()` at the end of a job (`ruida/driver.py:301`)
        starts a `_data_sender` that also opens with `_job_lock.acquire()`
        (`:141`) — so *even with the driver reused*, every build left one more
        thread stuck on that same lock, forever. Measured: 10 builds, 10 blocked
        `_data_sender` threads, still alive 3 s later. Releasing the lock once,
        here, lets the status thread and every `_data_sender` take their turn on
        it normally instead — measured after: 10 builds, one extra thread total
        (the reused driver's own status monitor), the same as after one.
        """
        from meerk40t.ruida.driver import RuidaDriver

        if self._upload_driver is None or self._upload_device is not device:
            driver = RuidaDriver(device)
            # `__init__` puts `controller.recv` on the shared `<device>/recv`
            # channel (`ruida/driver.py:47,48`) — the same channel the live
            # driver's own controller watches. A build driver never needs an
            # answer (it talks to a no-op `write` and only ever assembles bytes),
            # but a reply on that channel while this driver still exists would be
            # decoded twice: `update_x`/`update_y` (`ruida/controller.py:259-277`)
            # write `self.service.driver.native_x/native_y` — `device.driver`, the
            # *live* driver, so the same value would land there a second time for
            # no reason. No path toward the machine either way, but there is
            # nothing this watcher is for, so it comes straight off.
            driver.recv.unwatch(driver.controller.recv)
            # The bytes stay in `controller.job`; nothing is written anywhere.
            driver.controller.write = lambda data: None
            # `__init__` acquires `_job_lock` and never releases it
            # (`ruida/controller.py:49`) — meant to hold the status thread until
            # something calls `resume_monitor` (`:95`), once a real connection is
            # ready. Left unreleased, every `stop_record` at the end of a job
            # (`ruida/driver.py:301`) starts a `_data_sender` that also blocks on
            # this same lock forever, one more leaked, permanently blocked thread
            # per build (measured: 10 builds, 10 stuck `_data_sender` threads,
            # still alive 3 s later — see `task-1-report-fix-3.md`). Releasing it
            # once here lets the status thread and every `_data_sender` take turns
            # on it normally instead.
            driver.controller.resume_monitor()
            self._upload_driver = driver
            self._upload_device = device
        driver = self._upload_driver
        driver.controller.job.buffer.clear()
        self._reset_upload_driver_state(driver)
        return driver

    @staticmethod
    def _reset_upload_driver_state(driver) -> None:
        """
        Put a reused build driver back in the state a fresh one starts in.

        Reusing the driver (not just its controller) reuses whatever a previous
        build left on it too. Measured: `power_dirty`/`speed_dirty` (`ruida/driver.py
        :51,55`) start `True` and `_move` (`:555-559`) sets them `False` the moment
        it writes `speed_laser_1`/`max_power_1`/`min_power_1` once — after that,
        every further build on the same driver skipped those commands entirely.
        On the same rectangle, the same runner: build 1 was 433 bytes; builds 2 and
        3 were 418, missing exactly `SPEED_LASER_1` (`c9 02 ...`) and the min/max
        power pair (`c6 02 .../c6 01 ...`). `CommandRunner` lives for the life of an
        `ApiServer` (`server.py:273`), so this was not theoretical: the first upload
        of a session would be right and every one after it would go to the machine
        without speed or power.

        So every field `RuidaDriver.__init__` sets *other than* the construction
        of `service`/`events`/`controller`/`recv`/`name` (`:35-48`) — the expensive,
        stateful half we deliberately keep — goes back to its `__init__` value here,
        one line per field, in the same order, so the next build starts exactly as
        fresh as the first:
        """
        driver.native_x = 0  # `:37` — a fresh job always starts its own move deltas at 0.
        driver.native_y = 0  # `:38` — same.
        driver.on_value = 0  # `:50` — laser on/off state from the previous job.
        driver.power_dirty = True  # `:51` — the flag this bug was found on.
        driver._current_power = -1.0  # `:52` — its sentinel, "no power written yet".
        driver._jog_speed = 600.0  # `:54` — constant default; reset for parity.
        driver.speed_dirty = True  # `:55` — the other flag this bug was found on.
        driver.absolute_dirty = True  # `:56` — same shape, same risk, untested by the
        # reviewer's measurement but identical to the two that were wrong.
        driver._absolute = True  # `:57`
        driver.paused = False  # `:58`
        driver.is_relative = False  # `:59`
        driver.laser = False  # `:60`
        driver._shutdown = False  # `:62` — a previous build's abort must not reach this one.
        driver.queue = []  # `:64` — `plot_start` clears this at the end of a normal run;
        # reset here too in case a previous build raised before reaching that point.
        driver._queue_current = 0  # `:65`
        driver._queue_total = 0  # `:66`
        from meerk40t.core.plotplanner import PlotPlanner

        driver.plot_planner = PlotPlanner(  # `:67-69`
            dict(), single=True, ppi=False, shift=False, group=True
        )
        driver._aborting = False  # `:70`
        driver._signal_updates = False  # `:72` — constant; reset for parity.
        # `settings` is `Parameters`' own dict (`core/parameters.py`), populated as the
        # design's cut settings are read; a fresh driver always starts with an empty
        # one (`Parameters.__init__`, guarded so a second real `__init__` call would
        # not reach it — this is not that call, so it is safe to clear directly).
        driver.settings.clear()

    def _plan_without_spooling(self, mutators=()) -> list[str]:
        """
        `_plan_and_spool_locked`, but without the last step.

        Same `opt_merge_ops`/`opt_merge_passes` treatment as `_plan_with_mutators`, and
        for the same reason: left on, the optimisation glues pieces together and
        pushes console steps to the back, so a Z step would drop after burning
        instead of between passes. For a file headed into the machine's memory that
        is as much a mistake as for an ordinary job — the risk lands on the
        workpiece and on the lens.
        """
        all_mutators = list(mutators)
        after = []
        if self._focus_layers():
            from meerk40t.core.node.util_console import ConsoleOperation

            all_mutators.append(lambda steps: self._with_focus_moves(steps, ConsoleOperation))
        if self._multi_pass_layers():
            from meerk40t.core.node.util_console import ConsoleOperation

            all_mutators.append(lambda steps: self._with_passes(steps, ConsoleOperation))
            after.append(self._share_pass_settings)
        with self._merging(off=True):
            output = self.run(PLAN_COPY)
            self._apply_mutators(all_mutators)
            # What the burn screen says about the layers comes from the drawing too, and
            # that may change from here on.
            self._noted = self._note_the_layers()
            self._finish_the_plan()
            self._apply_mutators(after)
            return output

    def _finish_the_plan(self) -> None:
        """
        `PLAN_BLOB`, on the plan itself and not as a console line.

        A console line is taken one at a time (`run`), and this one is as long as working
        out the job takes: every edit that needs the console waited for it. The steps are
        the ones the engine's own commands take (`core/planner.py`, `plan_preprocess` to
        `plan_optimize`), and what they work on is a copy.

        Drawing goes on after `preprocess` and not before: that is where a `{name}` in a
        text gets its name, out of the list that is attached at that moment. Measured with
        the list taken off just before it: a job of 0 bytes, and with another list attached
        the wrong name.
        """
        from meerk40t.core.cutplan import CutPlanningFailedError

        plan = self.kernel.planner.get_or_make_plan("0")
        try:
            plan.preprocess()
            if self.document is not None:
                self.document.copied()
            plan.execute()
        except CutPlanningFailedError as error:
            plan.clear()
            raise CommandError(PLAN_BLOB, [str(error)]) from error
        plan.blob()
        plan.preopt()
        plan.execute()

    # ------------------------------------------------------ zakken per pass

    @contextmanager
    def claim_plan(self):
        """
        Take the plan for real work, and say so first.

        The counter goes up *before* the lock is asked for, so a preview build that
        is halfway through sees the claim at its next phase boundary and gives up
        instead of finishing a plan that is about to be thrown away.

        A phase boundary is as fine as this gets: `plan optimize` is one console call
        and cannot be interrupted from outside, and at the preview ceiling it is the
        2.26 s of a 3.2 s build. Measured on 990 squares, a start fired 0, 200 and
        600 ms after a build began answered 200 after 3.23, 3.05 and 2.50 s. So this
        is not "at most one phase" — it is two to three and a half seconds in the
        heaviest case the preview admits, and all three of those starts succeeded.
        """
        with self._lock:
            self._plan_claims += 1
            self._plans_for_real += 1
        try:
            with self._plan_lock:
                yield
        finally:
            with self._lock:
                self._plans_for_real -= 1

    @contextmanager
    def _plan_to_look_at(self, claims: int):
        """
        The plan for a preview, and never by waiting for a job.

        A preview holds the drawing still while it copies it. Waiting for a job that was
        being worked out for 3 s, it kept a save waiting for 3.4 s and the edit after that
        for 3.2 s.
        """
        while not self._plan_lock.acquire(timeout=0.05):
            self._give_way(claims)
        try:
            self._give_way(claims)
            yield
        finally:
            self._plan_lock.release()

    @contextmanager
    def _merging(self, off: bool):
        """
        Without the engine's merging of layers and passes, and then as it was.

        Only with the plan in hand. A preview that read these while a job had them off put
        that back afterwards, and they stayed off for good.
        """
        root = self.kernel.root
        root.setting(bool, "opt_merge_ops", True)
        root.setting(bool, "opt_merge_passes", True)
        earlier = (root.opt_merge_ops, root.opt_merge_passes)
        if off:
            root.opt_merge_ops = False
            root.opt_merge_passes = False
        try:
            yield
        finally:
            root.opt_merge_ops, root.opt_merge_passes = earlier

    @property
    def plan_claims(self) -> int:
        return self._plan_claims

    def preview_plan(self, harvest, mutators=()):
        """
        Build the plan for looking at, and hand it to `harvest` before letting go.

        Same route as a real job — the pass unfolding and the shared settings dict
        included, because a preview that skips our own workarounds shows something
        the machine will not do — with `spool` left off and the lock released
        between the phases.

        `mutators` is what the burn would add and this must add too. It exists for the
        series: on the last plate the places the list has no names left for hold the
        literal `{name#+2}`, and a cut-path window that drew those nine characters — and
        a jig frame on every plate after the first — would be answering "what does the
        machine do, when" about a job nobody is going to run.

        `harvest` runs while the lock is still held: after this method there is no
        plan any more (`plan clear` in the `finally`), and a caller holding a
        reference into it would be reading the next job's work.

        Raises `PlanYielded` when a job claimed the plan meanwhile. That is not an
        error but the answer: whoever is burning wins.
        """
        with self.rotary_applied():
            return self._preview_plan_locked(harvest, mutators)

    def _preview_plan_locked(self, harvest, mutators=()):
        # Split off only so that the rotary wraps the whole build; `preprocess` is the
        # phase that reads `device.rotary`, and it is one of the phases below.
        multi = self._multi_pass_layers()
        # `_merging(off=multi)` for the same reason as in `_plan_with_mutators`: with merging
        # on, the optimisation glues the passes into one piece and pushes the console steps to
        # the back, so the preview would draw a Z drop that happens after the burning instead
        # of between the passes.
        off = bool(multi)
        started = False
        claims = self._plan_claims
        try:
            # The drawing first and then the plan, the order of a start. The Burn tab has
            # this built by itself, so an edit may come in while the shapes are copied.
            document = getattr(self, "document", None)
            still = document.aside() if document is not None else nullcontext()
            with still, self._plan_to_look_at(claims), self._merging(off):
                started = True
                self.run(PLAN_COPY)
                # In the burn's own order: what a plate leaves out first, and only then
                # the passes of what is left. The other way round the passes of a place
                # that is not burned at all would be unfolded and then removed.
                if mutators:
                    self._apply_mutators(list(mutators))
                if multi:
                    from meerk40t.core.node.util_console import ConsoleOperation

                    self._apply_mutators(
                        [lambda steps: self._with_passes(steps, ConsoleOperation)]
                    )
            for phase in PREVIEW_PHASES:
                with self._plan_to_look_at(claims), self._merging(off):
                    self.run(phase)
            with self._plan_to_look_at(claims), self._merging(off):
                if multi:
                    self._apply_mutators([self._share_pass_settings])
                self.run("plan preopt")
                self.run("plan optimize")
                return harvest(self.kernel.planner.default_plan)
        finally:
            if started:
                with self._plan_lock:
                    self.run("plan clear")

    @contextmanager
    def rotary_applied(self):
        """
        The rotary's Y scale, for as long as the plan is being built.

        Sits here and not at the routes because every plan goes through this class: a job,
        a tile run, the cut-path preview and the exact estimate. A scale that reached only
        one of them would show a preview of a job that burns differently.
        """
        if self.rotary is None:
            yield None
            return
        with self.rotary.applied() as scale:
            yield scale

    def _give_way(self, claims: int) -> None:
        if self._plan_claims != claims or self._plans_for_real:
            raise PlanYielded()

    def _plan_and_spool(self, mutators=(), stops=None) -> list[str]:
        """
        Building the plan. With mutators in two steps, otherwise in one.

        A mutator is a callable that gets the plan steps and hands them back. The order
        counts: tiles first (clipping and moving), Z steps afterwards (unfolding the passes) —
        the other way round you clip the same work six times.

        The ordinary route stays one line up to `spool`: that path is walked on every job and
        deserves no extra bends.
        """
        with self.claim_plan():
            # The rotary scales Y on its way to the machine (rotary.py), in the same place
            # and for the same reason as the zero point: the design on screen is untouched.
            with self.rotary_applied():
                return self._plan_and_spool_locked(mutators, stops)

    def _plan_and_spool_locked(self, mutators=(), stops=None) -> list[str]:
        """The same, with the plan already claimed. See `claim_plan`."""
        all_mutators = list(mutators)
        after = []
        if self._focus_layers():
            from meerk40t.core.node.util_console import ConsoleOperation

            # Before the passes: the height belongs to the layer, and unfolding the passes
            # only repeats the layer. The other way round the repeats would each get their
            # own move of zero.
            all_mutators.append(lambda steps: self._with_focus_moves(steps, ConsoleOperation))
        if self._multi_pass_layers():
            from meerk40t.core.node.util_console import ConsoleOperation

            all_mutators.append(lambda steps: self._with_passes(steps, ConsoleOperation))
            # After the blobbing: one layer's passes belong in one RD layer.
            after.append(self._share_pass_settings)
        if not all_mutators and not after:
            output = self.run(PLAN_ALL)
        else:
            output = self._plan_with_mutators(all_mutators, after)
        if stops is not None:
            self._refuse_after_a_stop(stops)
        device = self.kernel.device
        path = self._path_of(self.kernel.planner.get_or_make_plan("0"))
        before = self._queue_of(device)
        output += self.run(PLAN_SPOOL)
        waiting = self._queue_of(device)
        self._queued_paths = [
            one for one in self._queued_paths if any(one[0] is job for job in waiting)
        ] + [(job, path) for job in waiting if not any(job is other for other in before)]
        self.burn_path, self._burn_on = path, device
        return output

    @staticmethod
    def _queue_of(device) -> list:
        return list(getattr(getattr(device, "spooler", None), "queue", None) or [])

    def burning(self) -> dict | None:
        """
        What the machine on the screen is burning, or burned last.

        The engine keeps a queue: with a second job in it the first one still burns, and
        moving the head is a job there as well, which burns nothing. A Ruida has no queue.
        """
        device = self.kernel.device
        queue = self._queue_of(device)
        if queue:
            return next((path for job, path in self._queued_paths if job is queue[0]), None)
        if self._burn_on is not None and self._burn_on is not device:
            return None
        return self.burn_path

    def _head_clock(self, path):
        """What follows the head through this plan. Never costs a start either."""
        from .headclock import HeadClock

        try:
            return HeadClock.of(path, self.kernel.device)
        except Exception as error:
            self.kernel.channel("console")(f"The head is not followed: {error!r}")
            return None

    def _note_the_layers(self):
        """What `path_of` needs of the drawing, taken while that stands still."""
        try:
            return self.note_layers() if self.note_layers is not None else None
        except Exception as error:
            self.kernel.channel("console")(f"The burn screen knows no layers: {error!r}")
            return None

    def _path_of(self, plan, noted=None) -> dict | None:
        """What this plan burns, for the screen beside the laser. Never costs a start."""
        if self.path_of is None:
            return None
        try:
            return self.path_of(plan, noted)
        except Exception as error:
            self.kernel.channel("console")(f"The burn screen has no picture: {error!r}")
            return None

    def _plan_with_mutators(self, mutators, post=()) -> list[str]:
        """
        Build the plan, work on it, and only then finish it.

        `opt_merge_ops`/`opt_merge_passes` go off while we are working on the plan. With
        those flags on, the optimisation glues pieces into one cutcode and pushes console
        steps to the back — then a Z only drops once burning has already happened, and you
        notice that on the workpiece instead of on the screen. They are the user's settings,
        so they go back in a `finally`.

        The plan is a copy of the tree: `plan copy` calls `copy_children_as_real`, which
        dereferences the ReferenceNodes and copies the shapes themselves. So what is mutated
        here does not touch the user's design.
        """
        # A step that only moves the work leaves nothing to glue wrongly, and a job with a
        # zero point burns in the order it would burn in without one.
        off = bool(post) or not all(getattr(one, "only_moves", False) for one in mutators)
        with self._merging(off):
            output = self.run(PLAN_COPY)
            self._apply_mutators(mutators)
            output += self.run(PLAN_BLOB)
            # Only now, because a mutator that touches the cutcode can only see anything
            # *after* `blob`. Spooling is the caller's, as the last step.
            self._apply_mutators(post)
            return output

    def _apply_mutators(self, mutators) -> list:
        """The processors over the copied plan. Returns the new steps."""
        plan = self.kernel.planner.get_or_make_plan("0")
        steps = list(plan.plan)
        for mutator in mutators:
            steps = list(mutator(steps))
        plan.plan[:] = steps
        return steps

    def build_plan(self, mutators=()) -> list:
        """
        The copied and mutated plan, without finishing it.

        Exists because you cannot look at it otherwise: `blob` replaces the operations with
        one `CutCode`, so after a full `plan` line there is no layer with children left to
        establish anything about. What the mutators do is exactly what should be tested here,
        and this is the only place where that is still visible.

        Deliberately does not run the spooler: this is the hook for tests, not a second way
        to start a job.
        """
        self.run(PLAN_COPY)
        return self._apply_mutators(mutators)

    def _z_stepped_layers(self) -> list:
        """
        Layers that burn, do more than one pass *and* carry a Z step.

        The machine is asked first whether it has a Z axis. That is not doubling up on the
        refusal when setting it: a layer keeps its step when you switch to another machine,
        and without this question a design made on a diode laser would send a `z_move` on the
        Ruida that does not exist there — in the middle of the job, with the head on the work.
        """
        found = []
        device = getattr(self.kernel, "device", None)
        if device is None or not getattr(device, "supports_z_axis", False):
            return found
        if not self.kernel.find("command", "None", "z_move$"):
            return found
        try:
            operations = list(self.kernel.elements.ops())
        except Exception:  # pragma: no cover - a tree without an ops branch
            return found
        for operation in operations:
            if not str(getattr(operation, "type", "")).startswith("op "):
                continue
            if not getattr(operation, "output", True):
                continue
            if not getattr(operation, "z_step_mm", None):
                continue
            if int(getattr(operation, "passes", 1) or 1) < 2:
                continue
            found.append(operation)
        return found

    @staticmethod
    def _share_pass_settings(steps) -> list:
        """
        Keeping the passes of one layer inside one RD layer.

        Runs *after* `blob`, because before then the copies do not exist. `blob` gives every
        pass its own settings dict (`core/cutplan.py` `_blob_convert` copies the dict as soon
        as `passes` and `implicit_passes` differ) and the Ruida driver groups its layers on
        the identity of that dict (`ruida/rdjob.py:1434`). So every pass became an extra layer
        in the file. Measured on the real RD stream of a board with four squares: 4 layers at
        one pass, **8** at two, and 4 again as soon as the copies share their dict. A board of
        sixteen squares comes to 33 layers at two passes, and then the controller says "file
        invalid" and the laser stands still.

        The key is the `id` from the settings dict: copies of the same operation carry the
        same one. Layers with a Z step are deliberately left out: there a `z_move` belongs
        between the passes, and that sequence was measured with a layer of its own per pass.
        """
        first: dict = {}
        for step in steps:
            if not hasattr(step, "__iter__"):
                continue
            for item in step:
                settings = getattr(item, "settings", None)
                if not isinstance(settings, dict):
                    continue
                if settings.get("z_step_mm"):
                    continue
                key = settings.get("id")
                if key is None:
                    continue
                shared = first.setdefault(key, settings)
                if shared is not settings:
                    item.settings = shared
        return list(steps)

    def _multi_pass_layers(self) -> list:
        """
        Layers that burn and do more than one pass.

        Why this deserves a route of its own through the plan: `blob` makes every pass a
        piece of cutcode of its own **with a settings dict of its own**
        (`core/cutplan.py:_blob_convert` copies the dict as soon as `passes` and
        `implicit_passes` differ). The Ruida driver groups its RD layers on the identity of
        that dict (`ruida/rdjob.py:1434`), so every pass became an *extra* layer in the file.
        Measured on a test board of four squares: 4 RD layers at one pass, 8 at two. A board
        of sixteen squares then goes above what the controller accepts, and it says nothing
        better than "file invalid" — with a laser standing still.

        What *does* work is putting the same node in the plan list several times: `blob`
        makes fresh cutcode per place and the settings dict stays one object, so the number of
        layers stays equal to the number of operations. That is exactly what the Z step
        already did; this is that route for *every* layer with more than one pass.

        Aside: `opt_merge_passes` would solve the same thing by making one copy with
        `passes=N`, but the Ruida driver does not look at that number (not a single reference
        to `passes` in `ruida/driver.py`) — then the layer would silently burn once.
        """
        found = []
        try:
            operations = list(self.kernel.elements.ops())
        except Exception:  # pragma: no cover - a tree without an ops branch
            return found
        for operation in operations:
            if not str(getattr(operation, "type", "")).startswith("op "):
                continue
            if not getattr(operation, "output", True):
                continue
            if int(getattr(operation, "implicit_passes", 1) or 1) < 2:
                continue
            found.append(operation)
        return found

    @staticmethod
    def _with_passes(steps, console_operation) -> list:
        """
        Unfolding the passes: every layer appears in the plan as often as it burns.

        With a Z step a `z_move` comes between the passes and one back at the end; without a Z
        step it is only the repeating. Pure arithmetic on the step list, so testable without a
        machine.
        """
        uitgebreid = []
        for step in steps:
            z_step = getattr(step, "z_step_mm", None)
            passes = int(getattr(step, "implicit_passes", 0) or getattr(step, "passes", 1) or 1)
            if passes < 2:
                uitgebreid.append(step)
                continue
            # The counter on the operation goes to one: we do the repeating now.
            step.passes = 1
            step.passes_custom = True
            for index in range(passes):
                uitgebreid.append(step)
                if z_step and index < passes - 1:
                    uitgebreid.append(
                        console_operation(command=f"z_move {z_step:.3f}mm")
                    )
            if z_step:
                uitgebreid.append(
                    console_operation(command=f"z_move {-z_step * (passes - 1):.3f}mm")
                )
        return uitgebreid

    def _focus_layers(self) -> list:
        """
        Layers of a focus board: they carry a Z offset of their own.

        Same first question as the Z step per pass, and for the same reason: a board drawn
        on a machine with a Z axis keeps its offsets when you switch to a machine without
        one, and there a `z_move` does not exist. Then the board burns every mark at the
        same height — which looks like an answer and is not — but at least the job does not
        die on an unknown command with the head on the work.
        """
        found = []
        device = getattr(self.kernel, "device", None)
        if device is None or not getattr(device, "supports_z_axis", False):
            return found
        if not self.kernel.find("command", "None", "z_move$"):
            return found
        try:
            operations = list(self.kernel.elements.ops())
        except Exception:  # pragma: no cover - a tree without an ops branch
            return found
        for operation in operations:
            if not str(getattr(operation, "type", "")).startswith("op "):
                continue
            if not getattr(operation, "output", True):
                continue
            if getattr(operation, "focus_z_mm", None) is None:
                continue
            if not list(getattr(operation, "children", []) or []):
                # An empty layer burns nothing, so its height means nothing. This is not
                # hypothetical: the engine restores the previous session's layer list from
                # `operations.cfg` (see CLAUDE.md), so an empty focus layer from yesterday
                # would put `z_move` steps in today's unrelated job.
                continue
            found.append(operation)
        return found

    @staticmethod
    def _with_focus_moves(steps, console_operation) -> list:
        """
        The plan steps with the focus board's height changes in them.

        Every layer that carries `focus_z_mm` gets a `z_move` in front of it — of the
        *difference* with the height the head is already at, not of the offset itself,
        because `z_move` is a relative move. At the end one move back to where the head
        started, so the next job on the same sheet is not burned at the last mark's height.

        Only when the height actually changes: a layer unfolded into several passes appears
        several times in the list, and a `z_move 0` between the copies would be a command
        for nothing. Pure arithmetic on the step list, so testable without a machine.
        """
        out = []
        current = 0.0
        for step in steps:
            offset = getattr(step, "focus_z_mm", None)
            if offset is None or not list(getattr(step, "children", []) or []):
                # Same reason as in `_focus_layers`: a layer with nothing in it does not
                # get a height change of its own.
                out.append(step)
                continue
            wanted = float(offset)
            if abs(wanted - current) > 1e-6:
                out.append(console_operation(command=f"z_move {wanted - current:.3f}mm"))
                current = wanted
            out.append(step)
        if abs(current) > 1e-6:
            out.append(console_operation(command=f"z_move {-current:.3f}mm"))
        return out

    @staticmethod
    def _with_z_moves(steps, console_operation) -> list:
        """The plan steps with the Z movements in them. Pure arithmetic, so testable."""
        uitgebreid = []
        for step in steps:
            z_step = getattr(step, "z_step_mm", None)
            passes = int(getattr(step, "passes", 1) or 1)
            if not z_step or passes < 2:
                uitgebreid.append(step)
                continue
            # The counter on the operation goes to one: we do the repeating now.
            step.passes = 1
            step.passes_custom = True
            for index in range(passes):
                uitgebreid.append(step)
                if index < passes - 1:
                    uitgebreid.append(
                        console_operation(command=f"z_move {z_step:.3f}mm")
                    )
            uitgebreid.append(
                console_operation(command=f"z_move {-z_step * (passes - 1):.3f}mm")
            )
        return uitgebreid

    def _name_job(self, name, burnable: int) -> None:
        """
        Giving the fresh job a name a human recognises (gap P4).

        The engine calls it `Spooler:3 items` as soon as there is no file name: the class name
        plus the length of the command list (spoolers.py:612). The `spool` command takes its
        label from `elements.basename` and knows no option to put something else in it, so we
        rename the job after it is in the queue. Only when the engine knew nothing itself: if
        you have loaded a file, that name is better than ours.
        """
        title = self._job_title(name, burnable)
        try:
            queue = list(self.kernel.device.spooler.queue)
        except Exception:
            return
        if not queue:
            return
        job = queue[-1]
        current = str(getattr(job, "label", "") or "")
        if current and not re.fullmatch(r"\w+:\d+ items?", current):
            return
        try:
            job.label = title
        except Exception:  # pragma: no cover - the engine must not break us
            pass

    @staticmethod
    def _job_title(name, burnable: int) -> str:
        """The sheet's name, or a count of what burns; for the spooler and for a link."""
        title = (name or "").strip()
        if not title:
            title = f"{burnable} operation" + ("" if burnable == 1 else "en")
        return title

    def link(self):
        """The active machine's link (`link.py`), with this runner as its console."""
        return link_for(self.kernel, None, self)

    def pause(self) -> list[str]:
        """
        Pausing, and nothing else — `EngineLink.pause` keeps the engine's toggle from
        turning a second press into a resume.
        """
        # A pause is realtime, straight onto the line an upload is using, with no
        # spooler in between. And there is nothing to pause during an upload:
        # `start_job` cannot have run.
        refuse_while_a_file_is_being_sent(self.kernel)
        link = self.link()
        if link.kind != "engine" and link.machine_state() == "paused":
            return ["already paused"]
        return on_the_line(link.pause)

    def resume(self) -> list[str]:
        """
        Resuming. `EngineLink.resume` checks it has actually happened — a lihuiyu's
        `resume` leaves the driver paused, see there.
        """
        refuse_while_a_file_is_being_sent(self.kernel)
        return on_the_line(self.link().resume)

    def stop(self) -> list[str]:
        """
        Abort the running job. Never refused here: not while a file is being sent, not
        while a job burns. It must stay reachable in one call, always — and on a Ruida
        it goes ahead of anything still queued on our line.
        """
        if self.document is not None:
            self.document.stops += 1
        return stop_on_the_line(self.link().stop)

    def clear_queue(self) -> list[str]:
        """
        Empty the spooler's queue. Refused on a link that carries jobs (a Ruida): its
        one job is on the line, not in a queue, and the engine's spooler beside it is
        empty — so "cleared" would be said over a job that burns on. Stop ends it.
        """
        from .edits import DesignError

        if getattr(self.link(), "carries_jobs", False):
            raise DesignError(
                "This machine has no queue: it holds one job at a time. Press Stop to "
                "end that job.",
                code="job.noQueue",
            )
        return self.run("spool clear")
