"""
Who may be at the work on the bed: many edits together, or one order that puts other work there.

The rule this keeps: an edit that was answered OK is in the project it was drawn in. Opening
a project writes the present one and then empties the bed; an edit that got in between those
two was answered and then thrown away. Measured with four clients drawing while a fifth
opened, copied and deleted projects: 737 of 2257 accepted edits were in no file.

So an order waits for the edits that are under way, and edits wait for the order. After it
an edit goes on when the same work is still there (a copy was saved, a file could not be
opened), and is refused when other work is: it was meant for what has gone.

Every write route passes here, through `through_the_gate` in `server.py` and `Passing`, and
which route is what is a list (`CHANGES`, `EXCHANGES`, `BURNS`, `STEPS` in `document.py`). Waiting costs no
thread: it happens on the event loop. What is in none of them, such as Stop, Pause and every
GET, never comes here.

Measured afterwards with the same test: 0 of 3609 lost, and an edit waited 0.25 s at most;
with 800 shapes on the bed 0.44 s, with a photo of 12 MB 1.19 s. Status and Stop together
took 0.2 s at most in all of them.

Against a deadlock there is one order: first through here, then `Document.lock`. Nobody who
holds that lock comes here, and saving by itself does not either.
"""

from __future__ import annotations

import asyncio
import threading
import time
from collections import deque

from .document import (
    BY_WHAT_THEY_ASK,
    HOLDS_BACK,
    STEPS,
    burns_the_work,
    changes_the_work,
    exchanges_the_work,
)
from .projects import ProjectError
from .threads import beside

#: Longer than any order took; after it an edit is refused rather than left hanging.
PATIENCE_SECONDS = 20.0
#: And a burn: nobody expects the laser to begin long after the press.
BURN_PATIENCE_SECONDS = 5.0


class _Waiting:
    def __init__(self, alone: bool):
        self.alone = alone
        self.loop = asyncio.get_running_loop()
        self.turn = self.loop.create_future()
        self.granted = False

    def go(self) -> None:
        self.granted = True
        self.loop.call_soon_threadsafe(
            lambda: self.turn.done() or self.turn.set_result(None)
        )


class Gate:
    def __init__(self):
        # Held for a few lines at a time, never while waiting.
        self._state = threading.Lock()
        self._together = 0
        self._alone = False
        self._queue: deque[_Waiting] = deque()
        self._shut = False

    async def enter(self, alone: bool, patience: float | None = None) -> None:
        """In turn: who came first goes first, so an order is not kept waiting by new edits."""
        with self._state:
            self._refuse_when_shut()
            if not self._queue and not self._alone and not (alone and self._together):
                self._take(alone)
                return
            waiting = _Waiting(alone)
            self._queue.append(waiting)
        try:
            await asyncio.wait({waiting.turn}, timeout=patience)
        finally:
            with self._state:
                inside = waiting.granted
                if not inside and waiting in self._queue:
                    self._queue.remove(waiting)
                    self._next()
            if inside and not waiting.turn.done():
                # The turn came while we were being called off.
                self.leave(alone)
                inside = False
        if not inside:
            self._refuse_when_shut()
            raise ProjectError(
                "Something else is still busy, so this has not been done. Try it "
                "again.",
                code="project.stillBusy",
            )

    def leave(self, alone: bool) -> None:
        with self._state:
            if alone:
                self._alone = False
            else:
                self._together -= 1
            self._next()

    def _take(self, alone: bool) -> None:
        if alone:
            self._alone = True
        else:
            self._together += 1

    def _next(self) -> None:
        while self._queue and not self._alone:
            first = self._queue[0]
            if first.alone and self._together:
                return
            self._queue.popleft()
            self._take(first.alone)
            first.go()

    def _refuse_when_shut(self) -> None:
        if self._shut:
            raise ProjectError(
                "OpenKerf is stopping, so this change was not made.",
                code="project.stopping",
            )

    def shut(self, seconds: float = 5.0) -> None:
        """
        Before the last save: nobody new gets in, and what is under way may finish.

        From a thread, or from the handler of a signal, so this one does block.
        """
        with self._state:
            self._shut = True
            waiting, self._queue = list(self._queue), deque()
            for one in waiting:
                one.loop.call_soon_threadsafe(
                    lambda turn=one.turn: turn.done() or turn.set_result(None)
                )
        end = time.monotonic() + seconds
        while (self._together or self._alone) and time.monotonic() < end:
            time.sleep(0.01)

    def open(self) -> None:
        self._shut = False


class Pass:
    """One request at the gate: it goes in once its body is here, and out before its answer."""

    def __init__(self, document, method: str, path: str):
        self.document = document
        self.alone = exchanges_the_work(method, path)
        self.burns = burns_the_work(method, path)
        self.changes = changes_the_work(method, path)
        self.asks = BY_WHAT_THEY_ASK.get(path) if method == "POST" else None
        self.steps = method == "POST" and bool(STEPS.match(path))
        self.holds_back = method == "POST" and bool(HOLDS_BACK.match(path))
        #: Meant for the work that was there when it was sent.
        self.meant_for = document.where()
        self.stops = document.stops
        self.inside = False

    @property
    def needed(self) -> bool:
        return bool(self.alone or self.burns or self.changes or self.asks or self.steps)

    @property
    def reads_the_body(self) -> bool:
        return bool(self.burns or self.asks)

    async def enter(self, body: dict | None = None) -> None:
        """
        `body` for the routes whose turn depends on it. A burn may say in `work` which work
        it is meant for (`Document.work`); one that says nothing is taken at its word, as
        long as nothing was exchanged while it waited here.
        """
        body = body or {}
        if self.holds_back:
            # Before the wait: the burn it is about holds the gate.
            self.document.stops += 1
        if self.asks:
            self.changes = self.asks(body)
            if not self.changes:
                return
        patience = PATIENCE_SECONDS
        if self.burns:
            patience = BURN_PATIENCE_SECONDS
        elif self.alone and not self.changes:
            patience = None
        await self.document.gate.enter(self._takes_all, patience)
        self.inside = True
        there = self.document.still_at(self.meant_for)
        if self.burns:
            self.document.burn_asked_at = self.stops
            wanted = body.get("work")
            if not there or (wanted and wanted != self.document.work()):
                raise ProjectError(
                    "The work on the bed has changed since you looked at it, so "
                    "nothing was sent. Look at what is there now, then try again.",
                    code="job.workChanged",
                )
        self.document.exchanging = bool(self.alone)
        if (self.changes or self.steps or self.alone == "named") and not there:
            raise ProjectError(
                "This change was not made, because the work on the bed changed in the "
                "meantime. Do it again if you still want it.",
                code="project.bedChanged",
            )

    @property
    def _takes_all(self) -> bool:
        return bool(self.alone or self.burns)

    def leave(self) -> None:
        """
        Also for a route that has read what it needs and is only going to be busy with the
        machine: sending a file or driving around the work keeps no edit waiting.
        """
        if self.inside:
            self.inside = False
            if self.alone:
                self.document.exchanging = False
            if self.burns:
                self.document.burn_asked_at = None
            self.document.gate.leave(self._takes_all)


class Passing:
    """
    ASGI layer: whoever changes the work, burns it or puts other work there has a `Pass`.

    The route goes in itself (`through_the_gate` in `server.py`), after its body has been
    read: a photo that takes ten seconds to upload holds up nobody. Here it goes out, once
    the change has been noted and before the answer is sent.
    """

    def __init__(self, app, document):
        self.app = app
        self.document = document

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS"):
            return await self.app(scope, receive, send)
        mine = Pass(self.document, scope["method"], scope["path"])
        if not mine.needed:
            return await self.app(scope, receive, send)
        scope["openkerf.pass"] = mine

        async def answering(message):
            if message["type"] == "http.response.start":
                if message["status"] < 400:
                    if mine.changes or mine.alone:
                        # Not on the loop: Stop and the status have to get through.
                        await beside(self.document.settle)
                    if mine.changes:
                        # A client that asks for the state next sees it.
                        self.document.touch()
                mine.leave()
            await send(message)

        try:
            await self.app(scope, receive, answering)
        finally:
            mine.leave()
