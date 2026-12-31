"""
Where a job is, told by where its head is.

A Ruida does not say how far a job is, only where its head stands. The percentage, the time
left and the picture on the burn screen therefore went by the clock of the plan, and a plan
does not know how a machine brakes for a corner. Here the two come together: the plan says
where the head is at each moment, the machine says where it is now, so what is the moment?

One reading does not answer that: a head passes a place more than once, and X and Y are read
one after the other, 0.2 s apart, which at 150 mm/s is 30 mm. So each reading is held against
the plan on its own axis and at its own time, and it is the last ten seconds together that
have to fit: the moment now, and how fast the plan went by in those seconds.

What it does not know it does not claim. No plan to follow, a head that stands still or that
is somewhere the plan does not come: then the moment runs on by the clock from the last fit,
and `followed` says so.
"""

from __future__ import annotations

import math

import numpy as np

UNITS_PER_MM = 65535 / 25.4


class HeadClock:
    #: The readings that are held against the plan together, in seconds of burning.
    WINDOW = 10.0
    #: At least this many, over at least this long.
    READINGS, SPAN = 10, 4.0
    #: How far a head may be off the plan and still be on it, in millimetres. The plan is
    #: drawn with chords, and a reading is a few hundredths of a second old.
    NEAR = 3.0
    #: Beside a raster the head turns round outside the picture.
    TURNING = 20.0
    #: Of the readings of a window, how badly they may fit: 0 is all on the plan, 1 is none.
    FITS = 0.35
    #: Seconds of plan in a second of burning. A machine is slower than its plan in corners.
    PACES = np.array([0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2])
    #: How far from what was expected it looks, and how much further with each second unseen.
    REACH, WIDER, FURTHEST = 4.0, 0.5, 60.0
    #: The grid it looks on, in seconds of plan.
    STEP = 0.1
    #: Without a fit for this long the clock is a clock again.
    LOST = 20.0

    def __init__(self, steps: list[dict], seconds: float, to_machine):
        """
        `to_machine` turns a point in millimetres on the bed into what the machine reports.
        """
        self.seconds = float(seconds)
        self._knots(steps, to_machine)
        self._readings: list[tuple[int, float, float]] = []
        #: The last fit: at this second of burning the plan was at that moment, and the pace.
        #: One tuple, because the status reads it while the link's thread writes it.
        self._fit: tuple[float, float, float] | None = None

    @classmethod
    def of(cls, path: dict | None, device) -> "HeadClock | None":
        """For what `CutPath.of_a_burn` made of a job; `None` when that is not to be followed."""
        view = getattr(device, "view", None)
        steps = (path or {}).get("steps")
        if not steps or not path.get("seconds") or not hasattr(view, "position"):
            return None

        def to_machine(x, y):
            return view.position(x * UNITS_PER_MM, y * UNITS_PER_MM)

        clock = cls(steps, path["seconds"], to_machine)
        return clock if len(clock._t) > 1 else None

    def _knots(self, steps, to_machine) -> None:
        """The plan as straight pieces: a moment, a place, and how loose that is per axis."""
        moments, places, loose = [], [], []
        origin = to_machine(0, 0)
        #: What one millimetre is, in the units of the machine.
        self.mm = math.dist(origin, to_machine(1, 0)) or 1.0
        across = [abs(b - a) for a, b in zip(origin, to_machine(1, 0))]
        x_axis = 0 if across[0] >= across[1] else 1

        def add(moment, x, y, slack=(0.0, 0.0)):
            moments.append(moment)
            places.append(to_machine(x, y))
            loose.append(slack)

        for step in steps:
            if step.get("x0") is None or step.get("y0") is None:
                continue
            if step["k"] == "raster":
                self._raster(step, add, x_axis)
                continue
            start = (step["x0"], step["y0"])
            end = (step.get("x1", start[0]), step.get("y1", start[1]))
            add(step["t1"], *start)
            curve = step.get("c")
            if curve:
                points = [start, *zip(curve[::2], curve[1::2]), end]
                for part in (i / 8 for i in range(1, 8)):
                    x, y = _on_a_curve(points, part)
                    add(step["t1"] + (step["t2"] - step["t1"]) * part, x, y)
            add(step["t2"], *end)
        self._t = np.maximum.accumulate(np.array(moments, dtype=float)) if moments else np.array([])
        self._places = np.array(places, dtype=float).reshape(-1, 2)
        self._loose = np.array(loose, dtype=float).reshape(-1, 2)

    def _raster(self, step, add, x_axis) -> None:
        """
        Along one axis a raster goes from side to side too fast to read; along the other
        it goes line by line from its first to its last, and that is a clock.
        """
        x, y, w, h = step["x0"], step["y0"], step.get("w") or 0, step.get("h") or 0
        first = (step.get("sx", x), step.get("sy", y))
        last = (step.get("ex", x + w), step.get("ey", y + h))
        upright = bool(step.get("v"))
        wide = (w if not upright else h) / 2 + self.TURNING
        slack = [0.0, 0.0]
        slack[x_axis if not upright else 1 - x_axis] = wide * self.mm
        if upright:
            add(step["t1"], first[0], y + h / 2, slack)
            add(step["t2"], last[0], y + h / 2, slack)
        else:
            add(step["t1"], x + w / 2, first[1], slack)
            add(step["t2"], x + w / 2, last[1], slack)

    # -- what the machine says ------------------------------------------------------------

    def note(self, axis: int, value: float, ran: float) -> None:
        """One reading: the head was at `value` on this axis after `ran` seconds of burning."""
        self._readings.append((axis, float(value), float(ran)))
        while self._readings and self._readings[0][2] < ran - self.WINDOW:
            self._readings.pop(0)

    def fit(self) -> bool:
        """Put the clock right by the last readings. True when they fit the plan."""
        if len(self._readings) < self.READINGS:
            return False
        axis, value, ran = (np.array(one, dtype=float) for one in zip(*self._readings))
        axis = axis.astype(int)
        now = ran[-1]
        if now - ran[0] < self.SPAN:
            return False
        if all(np.ptp(value[axis == a]) < self.NEAR * self.mm for a in set(axis)):
            # It stands still, or goes to and fro on the spot: that fits any moment there.
            return False
        expected = self.at(now)
        seen, _, usual = self._fit or (0.0, 0.0, 1.0)
        since = now - seen
        reach = min(self.FURTHEST, self.REACH + self.WIDER * since)
        moments = np.arange(max(0.0, expected - reach),
                            min(self.seconds, expected + reach) + self.STEP, self.STEP)
        # moments × paces × readings
        then = moments[:, None, None] - self.PACES[None, :, None] * (now - ran)[None, None, :]
        off = self._off(then, axis, value)
        worth = np.minimum(off / (self.NEAR * self.mm), 1.0).mean(axis=2)
        # Between two moments that fit as well, the one that was expected: a second pass is
        # the same way once more.
        doubt = 0.1 * np.abs(moments - expected)[:, None] / reach
        doubt = doubt + 0.03 * np.abs(self.PACES - usual)[None, :]
        best = np.unravel_index(np.argmin(worth + doubt), worth.shape)
        if worth[best] > self.FITS:
            return False
        self._fit = now, float(moments[best[0]]), float(self.PACES[best[1]])
        return True

    def _off(self, then, axis, value):
        """How far each reading is from where the plan has the head at that moment."""
        at = np.clip(then, self._t[0], self._t[-1])
        after = np.clip(np.searchsorted(self._t, at), 1, len(self._t) - 1)
        before = after - 1
        span = self._t[after] - self._t[before]
        part = np.where(span > 0, (at - self._t[before]) / np.where(span > 0, span, 1), 1.0)
        place = self._places[before, axis] * (1 - part) + self._places[after, axis] * part
        slack = np.where(part < 1, self._loose[before, axis], self._loose[after, axis])
        slack = np.minimum(slack, self._loose[after, axis])
        return np.maximum(0.0, np.abs(place - value) - slack)

    # -- what the screen wants -------------------------------------------------------------

    def at(self, ran: float) -> float:
        """The moment of the plan after this many seconds of burning."""
        seen, moment, _ = self._fit or (0.0, 0.0, 1.0)
        return min(self.seconds, max(0.0, moment + (ran - seen) * self.pace()))

    @property
    def seen(self) -> bool:
        """Whether the head was ever on the plan, so that this knows more than a clock."""
        return self._fit is not None

    def followed(self, ran: float) -> bool:
        """Whether the head was seen on the plan, lately."""
        fit = self._fit
        return fit is not None and ran - fit[0] <= self.LOST

    def pace(self) -> float:
        """Seconds of plan in a second of burning, over the job so far."""
        seen, moment, _ = self._fit or (0.0, 0.0, 1.0)
        if seen < self.WINDOW:
            return 1.0
        return min(1.2, max(0.2, moment / seen))

    def left(self, ran: float) -> float:
        """How many seconds of burning there still are, at the pace so far."""
        return (self.seconds - self.at(ran)) / self.pace()


def _on_a_curve(points, part):
    """De Casteljau, for two control points or one."""
    while len(points) > 1:
        points = [
            (a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part)
            for a, b in zip(points, points[1:])
        ]
    return points[0]
