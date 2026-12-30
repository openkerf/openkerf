"""
What an edit would make, without making it: the picture on the bed while a value changes.

One function in `drawing.py` works out the new lines (`_plan_corners`, `_plan_offset`,
`_plan_stencil`, `_plan_text`); the edit writes them and the preview only returns them, so
the picture is the result. Here is what looking needs besides that:

- the engine's text drawing without its side effects (`LookingFonts`);
- a place to work of its own (`Looker`), so that a heavy picture never holds up a Stop, a
  save or an edit. A preview does not pass the gate, takes no lock of the document, and
  stops at the next shape once the browser no longer wants it.
"""

from __future__ import annotations

import asyncio
import copy
import sys
import threading

import anyio

from .threads import beside

#: How often a picture under way asks whether anybody still waits for it.
STILL_WANTED_SECONDS = 0.05
#: One picture at a time: they take turns with everything else, a Stop among it.
AT_ONCE = 1
#: How long a picture may hold on while something else wants to go on. Python's own 5 ms is
#: counted per turn, and one Stop takes a good number of turns.
TURN_SECONDS = 0.0002


class NobodyWaits(Exception):
    """The browser called this picture off: a newer value, or the page is closed."""


def wanted() -> None:
    """For a calculation without a browser behind it, such as the edit itself."""


class Looker:
    def __init__(self):
        self._turn: anyio.CapacityLimiter | None = None  # Made on the loop.

    async def look(self, request, calculate):
        """
        `calculate(check)` on a thread of our own; `check()` raises once nobody waits.

        Not on the threads the routes share: there are forty, and forty heavy pictures would
        leave none for a Stop.
        """
        gone = threading.Event()

        def check():
            if gone.is_set():
                raise NobodyWaits

        def run():
            check()
            usual = sys.getswitchinterval()
            sys.setswitchinterval(TURN_SECONDS)
            try:
                return calculate(check)
            finally:
                sys.setswitchinterval(usual)

        self._turn = self._turn or anyio.CapacityLimiter(AT_ONCE)
        work = asyncio.create_task(beside(run, turn=self._turn))
        # When the request itself is called off nobody is left to hear how it ended.
        work.add_done_callback(lambda done: done.cancelled() or done.exception())
        try:
            while not work.done():
                await asyncio.wait({work}, timeout=STILL_WANTED_SECONDS)
                if not work.done() and await request.is_disconnected():
                    gone.set()
                    break
            return await work
        finally:
            gone.set()


#: The dashed line may lie this far beside the line it stands for.
THIN_MM = 0.004


def picture(entries) -> list[dict]:
    """
    New lines as the bed draws them: the path in the units and form of `GET /api/design`.

    `entries` is `(id, geometry)`. The id is the shape this takes the place of, or `None`
    for one that comes beside the others. `x_mm` and `y_mm` are the top left corner.
    """
    from meerk40t.core.units import UNITS_PER_MM

    from .offsetting import thinned

    shapes = []
    for shape_id, geometry in entries:
        path = thinned(geometry, THIN_MM * UNITS_PER_MM).as_path().d()
        if not path:
            continue
        box = geometry.bbox()
        shapes.append(
            {
                "id": shape_id,
                "path": path,
                "x_mm": round(float(box[0]) / UNITS_PER_MM, 4),
                "y_mm": round(float(box[1]) / UNITS_PER_MM, 4),
            }
        )
    return shapes


class _Beside:
    """Something of the engine with a few answers of our own."""

    def __init__(self, real, **own):
        self.__dict__.update(own)
        self._real = real

    def __getattr__(self, name):
        return getattr(self._real, name)


class LookingFonts:
    """
    The engine's own text drawing, with nothing of it shared.

    Three things in it are not for looking. A font object holds state while it draws
    (`tools/ttfparser.py:355`, `self.active`), so a picture drawn at the same moment as a
    text being placed takes letters out of that text; so these are font objects of our own.
    `create_linetext_node` makes its typeface the one for every next text, by writing
    `last_font`. And a counter in a text goes up every time it is read.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._fonts: dict[str, object] = {}

    def draw(self, registry, action):
        """`action(fonts)`, with a registry that draws as the engine's and writes nowhere."""
        with self._lock:
            context = registry.context
            elements = context.elements

            def translate(pattern, elemnode=None, increment=True):
                return elements.wordlist_translate(pattern, elemnode, increment=False)

            fonts = copy.copy(registry)
            fonts._available_fonts = registry.available_fonts()
            fonts.context = _Beside(
                context,
                last_font=getattr(context, "last_font", "") or "",
                setting=lambda *_a: None,
                elements=_Beside(elements, wordlist_translate=translate),
            )
            fonts.cached_fontclass = lambda path: self._font(registry, path)
            return action(fonts)

    def _font(self, registry, path):
        if path not in self._fonts:
            if len(self._fonts) >= 16:
                self._fonts.pop(next(iter(self._fonts)))
            # The function under the engine's cache, so this makes one of our own.
            self._fonts[path] = type(registry).cached_fontclass.__wrapped__(registry, path)
        return self._fonts[path]
