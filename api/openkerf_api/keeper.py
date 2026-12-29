"""
Saving by itself: when the work goes into the project file.

A change is written 2 seconds after the last one, and at least every 10 seconds while the
changes keep coming. After a slow save the next one waits ten times as long as that save
took, so a design with a large photo spends at most a tenth of the time on it.

What it says is one of three words, and *saved* is the careful one: only when the file on
the disk holds the latest change. `Document.revision` decides that, so a change made while
the file is being written leaves the state on `saving` until the next write.

**Which thread.** `tick` is a kernel job, on the thread that also handles the tree signals,
and what reads the element tree runs there too (`_on_the_engine`): a thread of our own
would read the tree while the kernel is moving it. Compressing and writing need nothing of
the engine, so those happen beside it, and an edit never waits for them. It does wait for an
order that puts other work on the bed, which writes first: see `gate.py`.

Measured in a browser, dragging a shape for 25 seconds while the project saves: with 800
shapes and with a photo of 4000 x 3000 (a file of 13 MB, 1.4 to 1.8 s per save) 99 of 100
frames took 19 ms or less and none more than 33 ms. A dropped shape was answered within
99 ms with the 800 shapes and within 25 ms with the photo.
"""

from __future__ import annotations

import sys
import threading
import time

from .edits import DesignError
from .projects import _why

QUIET_SECONDS = 2.0
LONGEST_SECONDS = 10.0
REST_FACTOR = 10.0
RETRY_SECONDS = 10.0


class Keeper:
    def __init__(self, document, projects, clock=time.monotonic, kernel=None):
        self.document = document
        self.projects = projects
        self.clock = clock
        self.kernel = kernel
        #: Writes in a thread of its own when `tick` runs as a kernel job; without it a
        #: `tick` is over when the file is there.
        self.beside = False
        #: Called with the state whenever that changes.
        self.on_state = None
        self._first: float | None = None  # the first change that is not in the file
        self._last = 0.0
        self._not_before = 0.0
        self._failed: dict | None = None
        self._said: dict | None = None
        self._writing = threading.Lock()
        document.on_change = self.changed
        projects.settle = self.save_now
        projects.on_tree = self._on_the_engine
        projects.on_other_work = self.start_over

    # ------------------------------------------------------------------ deciding
    def changed(self) -> None:
        self._last = self.clock()
        if self._first is None:
            self._first = self._last
        self._say()

    def start_over(self) -> None:
        """Other work is on the bed: a failure of what was there is not a failure of this."""
        self._failed = self._first = None
        self._not_before = 0.0
        self._say()

    def tick(self) -> None:
        """Every second: is it time to write?"""
        if not self.document.dirty:
            if self._first is not None and not self._writing.locked():
                self._first = None
            self._say()
            return
        now = self.clock()
        if self._first is None:
            self._first = self._last = now
        due = now >= self._last + QUIET_SECONDS or now >= self._first + LONGEST_SECONDS
        if not due or now < self._not_before or self._writing.locked():
            return
        if self.beside:
            threading.Thread(target=self._try, name="openkerf-keeper", daemon=True).start()
        else:
            self._try()

    def _try(self) -> None:
        try:
            self.save_now()
        except Exception:
            pass  # Said in `state()`, and tried again.

    def save_now(self) -> dict:
        """
        In the file now, whatever the clock says. Raises when that fails.

        For *Save*, before other work comes on the bed, and before OpenKerf stops.
        """
        # In this order everywhere: whoever holds the document and asks for a save may not
        # wait for a tick that waits for the document.
        with self.document.lock, self._writing:
            started = self.clock()
            try:
                self._write()
            except Exception as error:
                self._failed = self._explain(error)
                self._not_before = self.clock() + RETRY_SECONDS
                self._say()
                raise
            ended = self.clock()
            self._failed = None
            self._not_before = ended + REST_FACTOR * (ended - started)
            # A change that came in meanwhile has waited since then.
            self._first = started if self.document.dirty else None
        self._say()
        return self.state()

    def _write(self) -> None:
        for attempt in (1, 2, 3):
            revision = self.document.revision
            try:
                self.projects.write()
                return
            except OSError:
                raise
            except Exception:
                # The tree was changed while it was being read. Once more, unless nothing
                # changed: then it is not that.
                if attempt == 3 or self.document.revision == revision:
                    raise

    @staticmethod
    def _explain(error: Exception) -> dict:
        if not (isinstance(error, DesignError) and error.code):
            if not isinstance(error, OSError):
                print(f"OpenKerf: saving failed: {error!r}", file=sys.stderr)
            error = _why(error)
        return {"state": "failed", "reason": str(error), "code": error.code}

    # ------------------------------------------------------------------ saying
    def state(self) -> dict:
        if not self.document.dirty:
            return {"state": "saved", "reason": None, "code": None}
        return self._failed or {"state": "saving", "reason": None, "code": None}

    def _say(self) -> None:
        state = self.state()
        if state != self._said:
            self._said = state
            if self.on_state is not None:
                self.on_state(state)

    # ------------------------------------------------------------------ the thread
    def _on_the_engine(self, read):
        """`read()` on the kernel's own thread, or here when that one is not running."""
        engine = getattr(self.kernel, "scheduler_thread", None)
        if engine is None or engine is threading.current_thread() or not self.beside:
            return read()
        answer: dict = {}
        ready = threading.Event()
        taken = threading.Lock()

        def once():
            if not taken.acquire(blocking=False):
                return
            try:
                answer["value"] = read()
            except BaseException as error:
                answer["error"] = error
            finally:
                ready.set()

        job = self.kernel.add_job(once, name=f"openkerf-read-{id(ready)}", times=1, interval=0)
        while not ready.wait(0.05):
            if engine.is_alive() and self.kernel.state == "active":
                continue
            # Stopping: nobody runs that job any more, and nobody moves the tree either.
            if taken.acquire(blocking=False):
                self.kernel.unschedule(job)
                return read()
        if "error" in answer:
            raise answer["error"]
        return answer["value"]
