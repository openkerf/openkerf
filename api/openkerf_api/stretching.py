"""
A stretched arc is a piece of an ellipse, and not of another circle.

The engine keeps an arc as three points, and `Geomstr.transform` moves those three. Stretched
in one direction they lie on an ellipse, and what is drawn through them is a circle again:
a path of 80 x 70 mm with corners of 22 mm, made 160 mm wide, came out 71.75 mm high, with its
outline up to 1.58 mm beside its place, and jumped to yet another shape on opening the
project, because a file holds the arc in another form. `Geomstr.rect` has the same fault for
a corner that is wider than it is high, as in an SVG with `rx="60"` on 80 x 50 mm: 0.53 mm
over the edge at the top and at the bottom.

So before a stretch the arcs become cubics, which may be stretched. One step in front of the
engine's own, because everything that draws, measures and burns a shape goes through there:
our corners, circles in an import, combined shapes and the plan of a job. Without a stretch
nothing changes. Installed from our plugin, like `burn_order`.

The engine's box of a curve is repaired here too (`box_of`), because a stretch, a place, an
alignment and the check on the bed all go by the box. Of some arcs it left out the furthest
point, and of a cubic that is nearly symmetric too: there `_cubic_local_extremes` divides one
rounding error by another. An arch asked at 40 mm high came out at 40.8, a slot asked 40 mm
wide at 40.5 and a half circle at 42.1.
"""

from __future__ import annotations

import cmath
import functools


def install() -> bool:
    """Wrap `transform`, `rect` and `bbox`; hands back whether anything was changed."""
    from meerk40t.core.geomstr import Geomstr

    box = Geomstr.bbox
    move, rect = Geomstr.transform, Geomstr.rect.__func__
    if getattr(move, "openkerf_stretching", False):
        return False

    @functools.wraps(move)
    def transform(self, mx, e=None):
        if e is None and not keeps_circles(mx):
            arcs_to_cubics(self)
        return move(self, mx, e)

    @functools.wraps(rect)
    def rounded(cls, x, y, width, height, rx=0, ry=0, settings=0):
        rx, ry = abs(rx), abs(ry)
        if not rx or not ry or abs(rx - ry) <= 1e-6 * max(rx, ry):
            return rect(cls, x, y, width, height, rx=rx, ry=ry, settings=settings)
        from meerk40t.svgelements import Matrix

        # Round corners on a rectangle of another height, and that one stretched.
        high = rx / ry
        made = rect(cls, x, y * high, width, height * high, rx=rx, ry=rx, settings=settings)
        made.transform(Matrix.scale(1, 1 / high))
        return made

    @functools.wraps(box)
    def bbox(self, mx=None, e=None):
        # With `mx` too: the engine takes that argument and does nothing with it.
        return box_of(self.segments[: self.index]) if e is None else box(self, mx, e)

    Geomstr.bbox = bbox
    transform.openkerf_stretching = True
    Geomstr.transform = transform
    Geomstr.rect = classmethod(rounded)
    return True


def keeps_circles(mx) -> bool:
    """Whether a circle is still a circle after it: moved, turned, mirrored or scaled."""
    wide, high = mx.a**2 + mx.b**2, mx.c**2 + mx.d**2
    slack = 1e-6 * max(wide, high)
    return abs(wide - high) <= slack and abs(mx.a * mx.c + mx.b * mx.d) <= slack


def _sweep(start: complex, through: complex, end: complex, middle: complex) -> float:
    """How far an arc turns, by the way round on which `through` lies, wherever on it."""
    sweep = cmath.phase((end - middle) / (start - middle))
    along, on = through - start, end - through
    if (along.conjugate() * on).imag > 0:
        return sweep % cmath.tau
    return -(-sweep % cmath.tau)


def box_of(rows) -> tuple:
    """Left, top, right and bottom of these segments, `nan` when nothing in them is drawn."""
    import numpy as np
    from meerk40t.core.geomstr import TYPE_ARC, TYPE_CUBIC, TYPE_LINE, TYPE_QUAD

    kinds = np.real(rows[:, 2]).astype(int)
    lines, quads = rows[kinds == TYPE_LINE], rows[kinds == TYPE_QUAD]
    cubics = rows[kinds == TYPE_CUBIC]
    across, down = [], []
    for part in (lines, quads, cubics):
        for end in (0, 4):
            across.append(part[:, end].real)
            down.append(part[:, end].imag)
    for points in (
        # A quad as the cubic it equals.
        (
            quads[:, 0],
            (quads[:, 0] + 2 * quads[:, 1]) / 3,
            (2 * quads[:, 1] + quads[:, 4]) / 3,
            quads[:, 4],
        ),
        (cubics[:, 0], cubics[:, 1], cubics[:, 3], cubics[:, 4]),
    ):
        if len(points[0]):
            across.append(_turns(*(p.real for p in points)))
            down.append(_turns(*(p.imag for p in points)))
    for row in rows[kinds == TYPE_ARC]:
        left, top, right, bottom = _box_of_an_arc(*(complex(row[k]) for k in (0, 1, 4)))
        across.append(np.array([left, right]))
        down.append(np.array([top, bottom]))
    across, down = np.concatenate(across), np.concatenate(down)
    across, down = across[~np.isnan(across)], down[~np.isnan(down)]
    if not len(across) or not len(down):
        return np.nan, np.nan, np.nan, np.nan
    return np.min(across), np.min(down), np.max(across), np.max(down)


def _turns(a, b, c, d):
    """
    Where these cubics turn back, in one direction.

    The roots of `p t² + q t + r`, each the way round in which no two almost equal numbers are
    taken from each other. So it holds with `p` at nought as well.
    """
    import numpy as np

    p, q, r = d - 3 * c + 3 * b - a, 2 * (a - 2 * b + c), b - a
    found = q * q - 4 * p * r
    half = -(q + np.copysign(np.sqrt(np.maximum(found, 0)), q)) / 2
    with np.errstate(all="ignore"):
        t = np.concatenate([half / p, r / half])
    a, b, c, d, found = (np.concatenate([one, one]) for one in (a, b, c, d, found))
    ok = (found > 0) & (t > 0) & (t < 1)
    a, b, c, d, t = a[ok], b[ok], c[ok], d[ok], t[ok]
    s = 1 - t
    return s**3 * a + 3 * s * s * t * b + 3 * s * t * t * c + t**3 * d


def _box_of_an_arc(start: complex, through: complex, end: complex) -> tuple:
    """Left, top, right and bottom of an arc: its ends, and its quarter points on the way."""
    from .offsetting import _centre

    places = [start, end]
    if abs(end - start) < 1e-9:
        middle, sweep = (start + through) / 2, cmath.tau
    else:
        middle = _centre(start, through, end)
        sweep = 0.0 if middle is None else _sweep(start, through, end, middle)
    if middle is not None:
        for quarter in (1, 1j, -1, -1j):
            turn = cmath.phase(quarter / (start - middle)) if start != middle else 0.0
            turn = turn % cmath.tau if sweep > 0 else -(-turn % cmath.tau)
            if abs(turn) < abs(sweep):
                places.append(middle + abs(start - middle) * quarter)
    across, down = [p.real for p in places], [p.imag for p in places]
    return min(across), min(down), max(across), max(down)


def arcs_to_cubics(geom) -> None:
    """Every arc in this geometry as cubics that lie within 0.0004 % of its radius."""
    import numpy as np
    from meerk40t.core.geomstr import TYPE_ARC, Geomstr

    from .offsetting import _centre, _round_about

    kinds = np.real(geom.segments[: geom.index, 2]).astype(int)
    if not np.any(kinds == TYPE_ARC):
        return
    out = Geomstr()
    for row, kind in zip(geom.segments[: geom.index], kinds):
        if kind != TYPE_ARC:
            out.append_segment(*row)
            continue
        start, through, info, _control, end = (complex(v) for v in row)
        first = out.index
        if abs(end - start) < 1e-9:
            # A whole circle: the point in between lies across.
            middle, sweep = (start + through) / 2, cmath.tau
        else:
            middle = _centre(start, through, end)
            if middle is None:
                out.line(start, end)
                out.segments[first][2] = complex(out.segments[first][2].real, info.imag)
                continue
            sweep = _sweep(start, through, end, middle)
        _round_about(out, middle, start, end, sweep)
        kept = out.segments[first : out.index, 2]
        out.segments[first : out.index, 2] = kept.real + 1j * info.imag
    geom.segments, geom.index, geom.capacity = out.segments, out.index, out.capacity
