"""
A parallel outline at a distance.

The engine works one out for any path (`core/elements/offset_mk.py`), by cutting it into
500 pieces per curve: 24 ms for a rectangle outwards and 84 ms inwards, so 50 rectangles took
1.2 to 4 s, 60 ellipses 8 s, and a circle came back as 2000 short lines. It also cuts a piece
off the corner a contour starts in: 0.19 mm on a rectangle 2 mm inwards, 1.46 mm on a mirrored
one 2 mm outwards. And past the middle of a turned rectangle or a ring it gives the outline
inside out. So the outlines are worked out here, in three steps:

1. **What is inside** (`_filled`). A contour is a hole when it lies wholly inside another one
   and crosses none that lies there with it. Parts that cross, or lie against each other, are
   one shape. A line drawn twice is one line.
2. **The sides move** along their own normals. A contour that bulges everywhere keeps its
   arcs (`_moved`); any other goes as a polygon, its curves within `FINE` of their place. The
   moved lines cross each other in a notch or a narrow part, and of those lines the ones stay
   that have the shape on one side and nothing on the other (`_arranged`).
3. **The answer is looked at** before anybody gets it (`_right`), with places beside the old
   contours that must lie inside or outside the new outline. An outline that does not pass is
   worked out once more, then by the engine, and then refused: a wrong line would be cut.

The corners are mitred, as the engine does. A corner sharper than its limit is cut off at
the distance; the engine cuts it at half of that, or less. An open line has no inside, and
gets a line on one side of it (`_beside_a_line`).
"""

from __future__ import annotations

import cmath
import math

#: A corner whose mitre reaches further than this many times the distance is cut off.
SHARPEST = 4.0
#: In engine units; 2580 of them are a millimetre.
SAME = 1e-3
#: The engine draws a circle as four cubics, which lie this part of the radius beside it.
ROUND = 5e-4
#: A curve becomes lines that lie at most 0.001 mm beside it.
FINE = 2.58


#: Contours closer together than this lie against each other: 0.001 mm.
TOUCHING = 2.6
#: How far a place that is looked at lies on either side of the new outline: 0.002 mm.
BESIDE = 5.2

#: The engine is asked when ours is not certain, up to so many lines and curves: a line of
#: ornate text takes it 7 to 17 s, and nothing can break that off.
BY_THE_ENGINE = 60


#: How much nearer a line beside an open one may come before it is cut off. Two sides at an
#: angle run on past their crossing until they are this much too near, and that is at most
#: the root of this times half the distance: 0.3 units at 6 mm, within `TOUCHING`. At 0.02
#: it was 12, so the line fell apart there.
SLACK = 1e-5
#: A stretch of a line shorter than this, 0.01 mm, counts for nothing.
CRUMB = 10 * TOUCHING


class OffsetFailed(Exception):
    """No outline that is certainly right."""


def offset_geometry(geom, distance: float, check=None):
    """
    The outline `distance` outside this one (inside when negative).

    None when nothing is left of it; `OffsetFailed` when there is one that we cannot make.
    What lies in a hole counts as outside, so a hole gets smaller where the shape grows.
    """
    from meerk40t.core.geomstr import Geomstr

    check = check or (lambda: None)
    closed, made = [], []
    for contour in _joined_at_their_ends(_contours(geom)):
        check()
        points = _polyline(contour, distance)
        ring = _tidy(points[:-1]) if abs(points[0] - points[-1]) <= SAME else points[:0]
        if len(ring) < 3 or abs(_area(ring)) <= TOUCHING * _around(ring) / 2:
            made.append(_beside_a_line(points, distance, check))
        else:
            closed.append((contour, ring))
    if closed:
        made += _outlines(closed, distance, check)
    out = Geomstr()
    for one in made:
        if one is None or not one.index:
            continue
        if out.index:
            out.end()
        for index in range(one.index):
            out.append_segment(*one.segments[index])
    return out if out.index else None


def _outlines(closed, distance: float, check) -> list:
    """The outline of all closed contours together, looked at before it is handed back."""
    shape = _filled([ring for _contour, ring in closed], check)
    if shape.apart:
        try:
            made = _one_by_one(closed, shape, distance, check)
            if _right(made, shape, distance, check):
                return made
        except _Unclear:
            pass
    for seed in range(3):
        try:
            region = shape.region(seed, check)
            made = [_outline(region, distance, seed, check)]
        except _Unclear:
            continue
        if _right(made, shape, distance, check, region if shape.touching else None):
            return made
    if sum(contour.index for contour, _ring in closed) <= BY_THE_ENGINE:
        made = []
        for (contour, _ring), hole in zip(closed, shape.holes):
            check()
            made.append(_engine(contour, -distance if hole else distance))
        if _right(made, shape, distance, check):
            return made
    raise OffsetFailed


def _one_by_one(closed, shape, distance: float, check) -> list:
    """Contours that lie clear of each other each by itself, so that an arc stays an arc."""
    made = []
    for (contour, _ring), hole, loops in zip(closed, shape.holes, shape.loops):
        away = -distance if hole else distance
        sides = _bulging(contour)
        one = _moved(sides, away) if sides else None
        made.append(_outline(loops, away, 0, check) if one is None else one)
    return made


def _beside_a_line(points, distance: float, check):
    """
    The line beside an open one, on one side of it; None when nothing of it is left.

    That side is away from the hollow of the line, or towards it when the distance is
    negative. The sides move as in a closed shape, and what then lies closer than the
    distance to any other part of the old line goes. Within the distance of one old side
    lies one stretch of a new one at most, so that is an interval for each pair.

    The engine's own line came too close in 257 of 400 tried at random, and beside one
    straight line of 30 mm it drew one of 60, there and back.
    """
    import numpy as np
    from meerk40t.core.geomstr import Geomstr

    points = points[np.concatenate([[True], np.abs(np.diff(points)) > 0.25])]
    if len(points) < 2:
        return None
    if _area(points - points[0]) <= TOUCHING * abs(points[-1] - points[0]):
        distance = -distance
    along = np.diff(points)
    along /= np.abs(along)
    normal = -1j * along * distance
    turn = np.angle(along[1:] / along[:-1])
    line = [points[0] + normal[0]]
    for k, angle in enumerate(turn):
        corner, before, after = points[k + 1], along[k], along[k + 1]
        reach = 1 / max(math.cos(angle / 2), 1e-9)
        if angle * distance >= 0 and reach <= SHARPEST:
            line.append(corner + normal[k] * cmath.exp(0.5j * angle) * reach)
        elif angle * distance >= 0:
            short = distance * math.tan(angle / 4)
            line += [corner + normal[k] + before * short, corner + normal[k + 1] - after * short]
        else:
            line += [corner + normal[k], corner + normal[k + 1]]
    line = np.array([*line, points[-1] + normal[-1]])
    line = line[np.concatenate([[True], np.abs(np.diff(line)) > 1e-6])]
    a, b = line[:-1], line[1:]
    if not len(a):
        return None

    edge, low, high = _too_near(a, b, points[:-1], points[1:], abs(distance) - SLACK, check)
    order = np.lexsort((low, edge))
    edge, low, high = edge[order], low[order], high[order]
    begins = np.searchsorted(edge, np.arange(len(a) + 1))
    runs: list = []
    whole = False  # Whether the last run goes on to the end of its line.
    for n in range(len(a)):
        free, here = [], 0.0
        before, whole = whole, False
        for k in range(begins[n], begins[n + 1]):
            if low[k] > here:
                free.append((here, low[k]))
            here = max(here, high[k])
        if here < 1:
            free.append((here, 1.0))
        for start, end in free:
            if (end - start) * abs(b[n] - a[n]) < SAME:
                whole = before and (start, end) == (0, 1)
                continue
            piece = [a[n] + start * (b[n] - a[n]), a[n] + end * (b[n] - a[n])]
            if runs and start == 0 and before:
                runs[-1].append(piece[1])
            else:
                runs.append(piece)
            whole = end == 1.0
    joined: list = []
    for run in runs:
        if not joined or not _meet(joined[-1], run):
            joined.append(run)
    out = Geomstr()
    for run in joined:
        if np.sum(np.abs(np.diff(run))) < CRUMB:
            continue
        if out.index:
            out.end()
        for start, end in zip(run, run[1:]):
            out.line(complex(start), complex(end))
    return out if out.index else None


def hang_together(shapes, colours) -> list[list[int]]:
    """
    Which of these shapes are pieces of one outline, as groups of places in the list.

    For a drawing whose lines each came in as a shape: together selected they are the
    rectangle somebody sees. Of one colour, because another colour is another layer.
    """
    contours, owner = [], []
    for k, geom in enumerate(shapes):
        for contour in _contours(geom) if geom is not None else ():
            contours.append(contour)
            owner.append(k)
    group = list(range(len(shapes)))

    def head(k):
        while group[k] != k:
            k = group[k]
        return k

    def together(one, other):
        a, b = head(owner[one]), head(owner[other])
        if colours[owner[one]] == colours[owner[other]]:
            group[max(a, b)] = min(a, b)

    once, again = _without_repeats(contours)
    for one, other in again:
        together(one, other)
    for n, other in enumerate(_mates([contours[k] for k in once])[1]):
        if other is not None:
            together(once[n // 2], once[other // 2])
    found: dict = {}
    for k in range(len(shapes)):
        found.setdefault(head(k), []).append(k)
    return list(found.values())


def _without_repeats(contours) -> tuple[list, list]:
    """
    The places of the contours without the open lines that are there twice, whichever way
    they were drawn, and which line each of those repeats.

    The two would go on in each other at both ends: a contour there and back, with a line
    on both sides of it.
    """
    once, again, seen = [], [], {}
    for k, contour in enumerate(contours):
        rows = contour.segments[: contour.index]
        if abs(rows[0][0] - rows[-1][4]) > CRUMB:
            way = [
                (round(complex(row[c]).real / TOUCHING), round(complex(row[c]).imag / TOUCHING))
                for row in rows
                for c in (0, 1, 3, 4)
            ]
            first = seen.setdefault(min(tuple(way), tuple(way[::-1])), k)
            if first != k:
                again.append((k, first))
                continue
        once.append(k)
    return once, again


def _mates(contours) -> tuple[list, list]:
    """The ends of the contours, 2k and 2k + 1 for contour k, and which end each goes on in."""
    ends = []
    for contour in contours:
        ends += [complex(contour.segments[0][0]), complex(contour.segments[contour.index - 1][4])]
    cells: dict = {}
    for n, place in enumerate(ends):
        cells.setdefault((place.real // CRUMB, place.imag // CRUMB), []).append(n)
    beside = []
    for place, n in zip(ends, range(len(ends))):
        x, y = place.real // CRUMB, place.imag // CRUMB
        beside.append(
            [
                m
                for i in (-1, 0, 1)
                for j in (-1, 0, 1)
                for m in cells.get((x + i, y + j), ())
                if m != n and abs(ends[m] - place) <= CRUMB
            ]
        )
    return ends, [
        near[0] if len(near) == 1 and len(beside[near[0]]) == 1 else None for near in beside
    ]


def _joined_at_their_ends(contours) -> list:
    """
    Loose lines that go on in each other, as one contour.

    A drawing program may write the four sides of a rectangle as four lines. Each by itself
    got a line beside it, on a side that went by the way it was drawn: 2 mm outside a
    rectangle of 40 x 20 mm lay inside it, and the four crossed at the corners. Where more
    than two ends come together nobody can say which go on in which, so those stay as they
    are.
    """
    from meerk40t.core.geomstr import Geomstr

    contours = [contours[k] for k in _without_repeats(contours)[0]]
    ends, mate = _mates(contours)
    joined, done = [], set()
    # From a free end first; what is left after that goes round.
    for first in sorted(range(len(ends)), key=lambda n: (mate[n] is not None, n)):
        if first // 2 in done:
            continue
        run, here, last = Geomstr(), first, None
        while here is not None and here // 2 not in done:
            done.add(here // 2)
            rows = contours[here // 2].segments[: contours[here // 2].index].copy()
            if here % 2:
                rows = rows[::-1, ::-1].copy()
            if last is not None:
                rows[0][0] = last
            for row in rows:
                run.append_segment(*row)
            last = rows[-1][4]
            here = mate[here ^ 1]
        if here == first:
            run.segments[run.index - 1][4] = run.segments[0][0]
        joined.append(run)
    return joined


def _meet(run, other) -> bool:
    """
    Whether a line goes on in the next stretch, past a loop that went; joined where they cross.

    What goes beyond that crossing is less than 0.02 mm in all. An end that stops short of it by more than
    `TOUCHING` has a gap in front of it, and stays an end.
    """
    if abs(other[0] - run[-1]) <= SAME:
        run += other[1:]
        return True
    gone = 0.0
    for back in range(len(run) - 1, 0, -1):
        r = run[back] - run[back - 1]
        skipped = 0.0
        for k in range(len(other) - 1):
            s = other[k + 1] - other[k]
            gap, cross = other[k] - run[back - 1], (r.conjugate() * s).imag
            if abs(cross) > 1e-9 * abs(r) * abs(s):
                t, u = (gap.conjugate() * s).imag / cross, (gap.conjugate() * r).imag / cross
                spare = TOUCHING / abs(r) if back == len(run) - 1 else 0
                early = TOUCHING / abs(s) if k == 0 else 0
                lost = gone + skipped + max(0, 1 - t) * abs(r) + max(0, u) * abs(s)
                if 0 <= t <= 1 + spare and -early <= u <= 1 and lost <= 2 * CRUMB:
                    run[back:] = [run[back - 1] + t * r, *other[k + 1 :]]
                    return True
            skipped += abs(s)
            if skipped > 2 * CRUMB:
                break
        gone += abs(r)
        if gone > 2 * CRUMB:
            break
    return False


def _too_near(a, b, c, d, reach: float, check):
    """Which stretch of the lines `a`-`b` lies within `reach` of the lines `c`-`d`."""
    import numpy as np

    order = np.argsort(np.minimum(a.real, b.real))
    left = np.minimum(a.real, b.real)[order]
    widest = float(np.max(np.abs(b.real - a.real)))
    low = np.searchsorted(left, np.minimum(c.real, d.real) - reach - widest)
    high = np.searchsorted(left, np.maximum(c.real, d.real) + reach)
    found = [(np.zeros(0, int), np.zeros(0), np.zeros(0))]
    for old, k in _in_turns(low, high, check):
        n = order[k]
        ok = (
            (np.maximum(a.real[n], b.real[n]) >= np.minimum(c.real[old], d.real[old]) - reach)
            & (np.maximum(a.imag[n], b.imag[n]) >= np.minimum(c.imag[old], d.imag[old]) - reach)
            & (np.minimum(a.imag[n], b.imag[n]) <= np.maximum(c.imag[old], d.imag[old]) + reach)
        )
        n, old = n[ok], old[ok]
        # The old line along the x-axis, from 0 to `length`.
        length = np.abs(d[old] - c[old])
        way = (d[old] - c[old]) / length
        p, q = (a[n] - c[old]) / way, (b[n] - c[old]) / way
        r = q - p
        begin, end = np.full(len(n), np.inf), np.full(len(n), -np.inf)
        with np.errstate(all="ignore"):
            for middle in (0, length):
                # Within a circle round one of its ends.
                half = -((p - middle) * np.conj(r)).real / np.abs(r) ** 2
                room = half**2 - (np.abs(p - middle) ** 2 - reach**2) / np.abs(r) ** 2
                root = np.sqrt(np.maximum(room, 0))
                hit = room > 0
                begin = np.where(hit, np.minimum(begin, half - root), begin)
                end = np.where(hit, np.maximum(end, half + root), end)
            # Or beside it, between its ends.
            u, v = -p.real / r.real, (length - p.real) / r.real
            level = np.abs(r.real) < 1e-9
            inside = (p.real >= 0) & (p.real <= length)
            u, v = (
                np.where(level, np.where(inside, -np.inf, np.inf), np.minimum(u, v)),
                np.where(level, np.where(inside, np.inf, -np.inf), np.maximum(u, v)),
            )
            w, x = (-reach - p.imag) / r.imag, (reach - p.imag) / r.imag
            flat = np.abs(r.imag) < 1e-9
            within = np.abs(p.imag) < reach
            w, x = (
                np.where(flat, np.where(within, -np.inf, np.inf), np.minimum(w, x)),
                np.where(flat, np.where(within, np.inf, -np.inf), np.maximum(w, x)),
            )
        u, v = np.maximum(u, w), np.minimum(v, x)
        hit = u < v
        begin = np.where(hit, np.minimum(begin, u), begin)
        end = np.where(hit, np.maximum(end, v), end)
        begin, end = np.maximum(begin, 0), np.minimum(end, 1)
        ok = begin < end
        found.append((n[ok], begin[ok], end[ok]))
    return tuple(np.concatenate(column) for column in zip(*found))


def _contours(geom) -> list:
    """Every run of segments that hang together, each as a geometry of its own."""
    from meerk40t.core.geomstr import TYPE_END, Geomstr

    runs, last = [], None
    for row in geom.segments[: geom.index]:
        kind = int(row[2].real) & 0xF0
        if kind == TYPE_END & 0xF0:
            last = None
            continue
        if last is None or abs(row[0] - last) > SAME:
            runs.append(Geomstr())
        runs[-1].append_segment(*row)
        last = row[4]
    return runs


def _engine(contour, distance: float):
    """The engine's outline, for when ours is not certain."""
    from meerk40t.core.elements.offset_mk import path_offset
    from meerk40t.core.geomstr import Geomstr

    path = path_offset(abs(contour.as_path()), distance, interpolation=500)
    if path is None or len(path) == 0:
        return None
    path.validate_connections()
    return Geomstr.svg(path)


def _bulging(geom) -> list | None:
    """The sides of one closed contour that bulges everywhere, clockwise, or None."""
    from meerk40t.core.geomstr import TYPE_ARC, TYPE_CUBIC, TYPE_END, TYPE_LINE

    rows = []
    for index in range(geom.index):
        start, first, info, second, end = (complex(v) for v in geom.segments[index])
        kind = int(info.real)
        if kind == TYPE_END:
            if index < geom.index - 1:
                return None
            continue
        if kind == TYPE_LINE:
            if abs(end - start) > SAME:
                rows.append((start, (), end))
        elif kind == TYPE_ARC:
            rows.append((start, (first,), end))
        elif kind == TYPE_CUBIC:
            if max(abs(p - start) for p in (first, second, end)) > SAME:
                rows.append((start, (first, second), end))
        else:
            return None
    if len(rows) < 2 or abs(rows[0][0] - rows[-1][2]) > SAME:
        return None
    if any(abs(a[2] - b[0]) > SAME for a, b in zip(rows, rows[1:])):
        return None

    around = [p for start, controls, _end in rows for p in (start, *controls)]
    area = sum(
        a.real * b.imag - b.real * a.imag for a, b in zip(around, around[1:] + around[:1])
    )
    if area == 0:
        return None
    if area < 0:
        rows = [(end, controls[::-1], start) for start, controls, end in reversed(rows)]

    sides = []
    turned = 0.0
    for start, controls, end in rows:
        if not controls:
            along = (end - start) / abs(end - start)
            sides.append((start, (), end, along, along, None))
            continue
        halfway = controls[0] if len(controls) == 1 else _on_cubic(start, *controls, end, 0.5)
        middle = _centre(start, halfway, end)
        if middle is None:
            return None
        if len(controls) == 2 and not _is_round(start, *controls, end, middle):
            return None
        sweep = sum(
            cmath.phase((b - middle) / (a - middle))
            for a, b in ((start, halfway), (halfway, end))
        )
        if sweep <= 0:
            return None  # A hollow, or half a circle or more in one of the halves.
        turned += sweep
        leaving = 1j * (start - middle) / abs(start - middle)
        arriving = 1j * (end - middle) / abs(end - middle)
        sides.append((start, controls, end, leaving, arriving, middle))
    for one, following in zip(sides, sides[1:] + sides[:1]):
        turn = cmath.phase(following[3] / one[4])
        if turn < -1e-6:
            return None
        if turn > 1e-4 and (one[5] is not None or following[5] is not None):
            return None  # A corner against an arc.
        if 1 / max(math.cos(turn / 2), 1e-9) > SHARPEST:
            return None
        turned += turn
    # Once around: a five-pointed star drawn in one line also turns one way only.
    return sides if abs(turned - 2 * math.pi) < 1e-3 else None


def _centre(a: complex, b: complex, c: complex) -> complex | None:
    """The centre of the circle through three points."""
    b, c = b - a, c - a
    cross = 2 * (b.real * c.imag - b.imag * c.real)
    if abs(cross) < 1e-9 * max(abs(b), abs(c), 1.0) ** 2:
        return None
    return a + 1j * (b * abs(c) ** 2 - c * abs(b) ** 2) / cross


def _on_cubic(a: complex, b: complex, c: complex, d: complex, t):
    u = 1 - t
    return u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d


def _is_round(start, first, second, end, middle) -> bool:
    """Is this cubic a piece of the circle around `middle`?"""
    radius = abs(start - middle)
    square = [((p - q) / (q - middle)).real for p, q in ((first, start), (second, end))]
    return all(
        abs(abs(_on_cubic(start, first, second, end, t) - middle) - radius) <= ROUND * radius
        for t in (0.25, 0.75, 1.0)
    ) and all(abs(value) < 1e-3 for value in square)


def _moved(sides, distance: float):
    """Every side along its own normal; None when one disappears by it, empty when all do."""
    from meerk40t.core.geomstr import Geomstr

    ends = []
    for one, following in zip(sides, sides[1:] + sides[:1]):
        corner = one[2]
        turn = cmath.phase(following[3] / one[4])
        # Along the bisector of the two normals, as far as their mitre goes.
        outwards = -1j * one[4] * cmath.exp(0.5j * turn)
        ends.append(corner + outwards * distance / math.cos(turn / 2))
    starts = ends[-1:] + ends[:-1]

    out = Geomstr()
    gone = 0
    for (old, controls, _end, along, _arriving, middle), start, end in zip(
        sides, starts, ends
    ):
        if not controls:
            if ((end - start) * along.conjugate()).real <= SAME:
                gone += 1
            else:
                out.line(start, end)
            continue
        radius = abs(old - middle)
        if radius + distance <= SAME:
            gone += 1
            continue
        larger = (radius + distance) / radius
        if len(controls) == 2:
            out.cubic(start, *(middle + (p - middle) * larger for p in controls), end)
            continue
        sweep = sum(
            cmath.phase((b - middle) / (a - middle))
            for a, b in ((old, controls[0]), (controls[0], _end))
        )
        _round_about(out, middle, start, end, sweep)
    if gone == len(sides):
        return Geomstr()
    return None if gone else out


def _round_about(out, middle: complex, start: complex, end: complex, sweep: float):
    """
    A piece of a circle, as cubics of an eighth at most.

    Not as arcs: the engine reads a quarter arc of 22 mm back from a file 0.068 mm beside
    its place. These cubics lie 0.0001 mm beside it.
    """
    pieces = max(1, math.ceil(abs(sweep) / (math.pi / 4) - 1e-6))
    step = sweep / pieces
    reach = 4 / 3 * math.tan(step / 4)
    here = start
    for piece in range(1, pieces + 1):
        there = end
        if piece < pieces:
            there = middle + (start - middle) * cmath.exp(1j * step * piece)
        out.cubic(
            here,
            here + 1j * (here - middle) * reach,
            there - 1j * (there - middle) * reach,
            there,
        )
        here = there


def _polyline(contour, distance: float = 0.0):
    """
    The points of a contour, its curves cut so that no piece lies `FINE` beside them.

    Nor beside the curve at that distance: the mitre of two pieces that turn by an angle
    `v` reaches `distance * v * v / 8` too far. In text 2 mm outwards that was 0.02 mm.
    """
    import numpy as np
    from meerk40t.core.geomstr import TYPE_CUBIC, TYPE_LINE, TYPE_QUAD, Geomstr

    from .stretching import arcs_to_cubics

    round_ones = Geomstr(contour)
    arcs_to_cubics(round_ones)
    parts = []
    widest = math.sqrt(8 * FINE / max(abs(distance), FINE))
    steps = np.arange(33) / 32
    for start, first, info, second, end in round_ones.segments[: round_ones.index]:
        kind = int(info.real)
        if kind == TYPE_LINE:
            parts.append(np.array([start]))
            continue
        if kind == TYPE_QUAD:
            first, second = start + (first - start) * 2 / 3, end + (first - end) * 2 / 3
        elif kind != TYPE_CUBIC:
            continue
        bend = 6 * max(abs(start - 2 * first + second), abs(first - 2 * second + end))
        many = max(1, math.ceil(math.sqrt(bend / (8 * FINE))))
        places = _on_cubic(start, first, second, end, steps)
        chords = places[1:] - places[:-1]
        chords = chords[np.abs(chords) > 1e-9]
        turned = np.zeros(33)
        if len(chords) == 32:
            turned[1:-1] = np.cumsum(np.abs(np.angle(chords[1:] / chords[:-1])))
            turned[-1] = turned[-2]
        # Cut where the curve bends most.
        cuts = turned / widest + many * steps
        many = max(1, math.ceil(cuts[-1] - 1e-9))
        t = np.interp(np.arange(many) * cuts[-1] / many, cuts, steps)
        parts.append(_on_cubic(start, first, second, end, t))
    return np.concatenate([*parts, [contour.segments[contour.index - 1][4]]])


def _area(ring) -> float:
    import numpy as np

    return float(np.sum((np.conj(ring) * np.roll(ring, -1)).imag)) / 2


def _around(ring) -> float:
    import numpy as np

    return float(np.sum(np.abs(np.roll(ring, -1) - ring)))


def _tidy(points):
    """
    Without double points, and without points on the line between their neighbours.

    Up to 0.0001 mm is the same place: a few times what `_shifted` moves a corner.
    """
    import numpy as np

    points = points[np.abs(points - np.roll(points, 1)) > 0.25]
    before = None
    while len(points) > 3 and len(points) != before:
        before = len(points)
        last, after = np.roll(points, 1), np.roll(points, -1)
        chord = after - last
        length = np.abs(chord)
        length[length == 0] = 1.0
        ahead = ((points - last) * np.conj(after - points)).real > 0
        flat = ahead & (np.abs(((points - last) * np.conj(chord)).imag) / length < 0.25)
        # Never two neighbours in one go.
        flat &= ~np.roll(flat, 1)
        points = points[~flat]
    return points


def _edges(loops):
    """All lines of these loops as two arrays, start and end, and how many each loop has."""
    import numpy as np

    if not loops:
        return np.zeros(0, complex), np.zeros(0, complex), []
    a = np.concatenate(loops)
    b = np.concatenate([np.roll(loop, -1) for loop in loops])
    return a, b, [len(loop) for loop in loops]


# -- what is inside ---------------------------------------------------------------


class _Filled:
    """Closed contours, and what lies inside them."""

    def __init__(self, loops, holes, apart, touching):
        #: Per contour the loops round what it encloses, that on their left. More than one
        #: when it crosses itself.
        self.loops = loops
        self.holes = holes
        #: No contour crosses or touches another, or itself.
        self.apart = apart
        self.touching = touching
        #: As lines round the shape: a hole goes the other way round.
        self.lines = [
            loop[::-1] if hole else loop
            for one, hole in zip(loops, holes)
            for loop in one
        ]

    def edge(self, check):
        """
        The pieces of the lines that have the shape on one side only: start and end.

        And the places where two lines cross.
        """
        import numpy as np

        a, b, sizes = _edges(self.lines)
        if self.apart or not len(a):
            return a, b, a[:0]
        first, second, at_first, at_second = _crossings(a, b, sizes, check)
        base = np.arange(len(a))
        line = np.concatenate([base, base, first, second])
        along = np.concatenate([np.zeros(len(a)), np.ones(len(a)), at_first, at_second])
        order = np.lexsort((along, line))
        line, along = line[order], along[order]
        same = line[:-1] == line[1:]
        line, low, high = line[:-1][same], along[:-1][same], along[1:][same]
        start, end = (a[line] + t * (b[line] - a[line]) for t in (low, high))
        long = np.abs(end - start) > SAME
        start, end = start[long], end[long]
        aside = 1j * (end - start) / np.abs(end - start) * TOUCHING
        middle = (start + end) / 2
        left = _times_around(middle + aside, a, b, check) > 0
        right = _times_around(middle - aside, a, b, check) > 0
        crossed = a[first] + at_first * (b[first] - a[first])
        return start[left & ~right], end[left & ~right], crossed

    def region(self, seed: int, check) -> list:
        """The same shape as loops that do not cross or touch."""
        if self.apart:
            return self.lines
        if not self.touching:
            return _arranged(_jittered(self.lines, seed), _shape, check)
        # Closed first, then opened: a seam between two parts goes, and so does a wall
        # without thickness between a hole and the edge it lies against.
        wide = _loops(self.lines, TOUCHING / 2, seed, check)
        narrow = _loops(wide, -TOUCHING, seed, check)
        return _loops(narrow, TOUCHING / 2, seed, check)


def _filled(rings, check) -> _Filled:
    loops = []
    crossing = False
    for ring in rings:
        a, b, sizes = _edges([ring])
        if len(_crossings(a, b, sizes, check)[0]):
            crossing = True
            for seed in range(4):
                try:
                    loops.append(_arranged(_jittered([ring], seed), _either, check))
                    break
                except _Unclear:
                    continue
            else:
                raise OffsetFailed
        else:
            loops.append([ring if _area(ring) > 0 else ring[::-1]])

    count = len(rings)
    boxes = [_box(one) for one in loops]
    holders = [set() for _ in range(count)]
    across = [set() for _ in range(count)]
    same: dict[int, int] = {}
    for i in range(count):
        for j in range(i):
            if j in same or _clear_of(boxes[i], boxes[j]):
                continue
            check()
            how = _lies(loops[i], loops[j], check)
            if how == "same":
                same[i] = j
                break
            if how == "across":
                across[i].add(j)
                across[j].add(i)
            elif how == "inside":
                holders[i].add(j)
            elif how == "around":
                holders[j].add(i)
    # What was compared before its double was found.
    for i in same:
        holders[i] = across[i] = set()
    for i in range(count):
        holders[i] -= same.keys()
        across[i] -= same.keys()

    holes = [len(_groups(holders[i], across)) % 2 == 1 for i in range(count)]
    # Two holes in the same part that cross each other are one hole.
    for group in _groups({i for i in range(count) if holes[i]}, [
        {j for j in across[i] if holes[j] and holders[j] == holders[i]} for i in range(count)
    ]):
        first, *others = sorted(group)
        if others:
            together = [loop for i in group for loop in loops[i]]
            loops[first] = _filled_together(together, check)
            for i in others:
                loops[i] = []
    for i in same:
        loops[i] = []
    lines = [loop for one in loops for loop in one]
    touching = _touch(lines, check)
    return _Filled(
        loops, holes, not (crossing or same or any(across) or touching), touching
    )


def _filled_together(loops, check) -> list:
    for seed in range(4):
        try:
            return _Filled([loops], [False], False, _touch(loops, check)).region(seed, check)
        except _Unclear:
            continue
    raise OffsetFailed


def _groups(members, links) -> list[set]:
    """The members in groups that hang together by their links."""
    left, groups = set(members), []
    while left:
        group, reached = set(), {left.pop()}
        while reached:
            one = reached.pop()
            group.add(one)
            more = links[one] & left
            left -= more
            reached |= more
        groups.append(group)
    return groups


def _box(loops):
    import numpy as np

    points = np.concatenate(loops) if loops else np.zeros(1, complex)
    return (
        points.real.min(), points.imag.min(), points.real.max(), points.imag.max()
    )


def _clear_of(one, other) -> bool:
    return (
        one[0] > other[2] + TOUCHING
        or other[0] > one[2] + TOUCHING
        or one[1] > other[3] + TOUCHING
        or other[1] > one[3] + TOUCHING
    )


def _lies(one, other, check) -> str:
    """How `one` lies to `other`: "same", "inside", "around", "across" or "beside"."""
    if not one or not other:
        return "beside"
    a, b, _sizes = _edges(one)
    c, d, _sizes = _edges(other)
    here, there = _cut_up(a, b, c, d, check)
    inside, outside = _sides_of(here, c, d, check)
    if inside and outside:
        return "across"
    within, without = _sides_of(there, a, b, check)
    if within and without:
        return "across"
    if not (inside or outside or within or without):
        return "same"
    if inside:
        return "inside"
    return "around" if within else "beside"


def _cut_up(a, b, c, d, check):
    """Places along the lines `a`-`b` and `c`-`d`, one at least between any two crossings."""
    import numpy as np

    lines = (np.concatenate([a, c]), np.concatenate([b, d]))
    first, second, at_first, at_second = _crossings(*lines, [len(a), len(c)], check, len(a))
    found = []
    for start, end, edge, at in (
        (a, b, first, at_first), (c, d, second - len(a), at_second)
    ):
        base = np.arange(len(start))
        every = np.concatenate([base, base, edge])
        along = np.concatenate([np.zeros(len(base)), np.ones(len(base)), at])
        order = np.lexsort((along, every))
        every, along = every[order], along[order]
        middle = (along[:-1] + along[1:]) / 2
        ok = every[:-1] == every[1:]
        every, middle = every[:-1][ok], middle[ok]
        places = start[every] + middle * (end[every] - start[every])
        if not len(edge) and len(places) > 24:
            # Nothing is crossed, so any place that is clear of the other will do.
            places = places[:: len(places) // 24]
        found.append(places)
    return found


def _sides_of(places, a, b, check) -> tuple[bool, bool]:
    """Whether some of these places lie clearly inside these loops, and some outside."""
    import numpy as np

    clear = places[~_within(places, a, b, TOUCHING, check)]
    if not len(clear):
        return False, False
    inside = _times_around(clear, a, b, check) != 0
    return bool(np.any(inside)), bool(np.any(~inside))


def _touch(loops, check) -> bool:
    """Whether a corner lies against a line that is not beside it on the same loop."""
    import numpy as np

    a, b, sizes = _edges(loops)
    if not len(a):
        return False
    length = np.abs(b - a)
    ring = np.repeat(np.arange(len(sizes)), sizes)
    begin = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(int)
    walked = np.cumsum(length) - length
    walked -= walked[begin][ring]
    whole = np.add.reduceat(length, begin)[ring]
    for point, edge, t, gap in _close_pairs(a, a, b, TOUCHING, check):
        near = gap < TOUCHING
        point, edge, t, gap = point[near], edge[near], t[near], gap[near]
        along = np.abs(walked[edge] + t * length[edge] - walked[point])
        along = np.minimum(along, whole[point] - along)
        if np.any((ring[point] != ring[edge]) | (along > 3 * gap + 0.5)):
            return True
    return False


# -- the lines that stay ----------------------------------------------------------


class _Unclear(Exception):
    """The pieces do not fit together; another seed then does."""


def _shape(times):
    return times > 0


def _either(times):
    return times != 0


def _outline(loops, distance: float, seed: int, check):
    """The outline at a distance of loops that have the shape on their left."""
    from meerk40t.core.geomstr import Geomstr

    out = Geomstr()
    for loop in _loops(loops, distance, seed, check):
        if out.index:
            out.end()
        for a, b in zip(loop, [*loop[1:], loop[0]]):
            out.line(complex(a), complex(b))
    return out


def _loops(loops, distance: float, seed: int, check) -> list:
    return _arranged(_shifted(loops, distance, seed), _shape, check)


def _jittered(loops, seed: int) -> list:
    """Every corner up to 0.00002 mm aside, so that no two lines lie on each other."""
    import numpy as np

    chance = np.random.default_rng(seed)
    return [
        loop + chance.uniform(-0.05, 0.05, len(loop)) + 1j * chance.uniform(-0.05, 0.05, len(loop))
        for loop in loops
    ]


def _shifted(loops, distance: float, seed: int) -> list:
    """
    All sides moved along their normal, joined at the corners.

    A corner that opens up gets its mitre. One that closes does too when both its sides keep
    some length. Otherwise the line goes past its old place, so that the piece too much
    turns the other way round and counts as nothing.

    Every corner moves by up to 0.00003 mm too far, and each by another bit. Without that,
    the two sides of a slot of exactly twice the distance would lie on each other.
    """
    import numpy as np

    chance = np.random.default_rng(seed)
    moved = []
    for points in loops:
        if len(points) < 3:
            continue
        along = np.roll(points, -1) - points
        length = np.abs(along)
        along /= length
        before = np.roll(along, 1)
        turn = np.angle(along / before)
        far = distance + math.copysign(1, distance) * chance.uniform(0.02, 0.08, len(points))
        half = np.tan(np.clip(turn, -3.1, 3.1) / 2)
        reach = 1 / np.maximum(np.cos(turn / 2), 1e-9)
        opens = (turn * distance > 0) | (np.abs(turn) < 1e-6)
        pointed = opens & (reach <= SHARPEST)
        blunt = opens & ~pointed
        # What is left of the side after and before each corner. Too sharp for a mitre is
        # cut off square, at the distance from the corner.
        short = far * np.tan(turn / 4)
        gained = np.where(blunt, short, far * half)
        after = length + gained + np.roll(gained, -1)
        kept = np.minimum(after, np.roll(after, 1)) > 1.0
        plain = pointed | (~opens & kept & (reach <= 50))

        one, other = points - 1j * before * far, points - 1j * along * far
        mitre = points - 1j * before * np.exp(0.5j * turn) * far * reach
        aside = chance.uniform(-0.05, 0.05, len(points)) + 1j * chance.uniform(
            -0.05, 0.05, len(points)
        )
        line = np.stack([one, points + aside, other], axis=1)
        keep = np.ones(line.shape, bool)
        line[plain, 0] = mitre[plain]
        keep[plain, 1:] = False
        line[blunt, 0] += (before * short)[blunt]
        line[blunt, 2] -= (along * short)[blunt]
        keep[blunt, 1] = False
        moved.append(line[keep])
    return moved


def _arranged(loops, filled, check) -> list:
    """
    Of lines that cross each other those that have the shape on one side only, as loops.

    How often the lines go round a place says whether the shape is there: `filled`. That
    number is counted for one place beside each loop and then followed along it, one more or
    one less at every crossing. Back at the start it has to be the same again.
    """
    import numpy as np

    a, b, sizes = _edges(loops)
    if not len(a):
        return []
    first, second, at_first, at_second = _crossings(a, b, sizes, check)
    # From the right of the other line to its left is one time more round.
    turn = np.sign((np.conj(b[second] - a[second]) * (b[first] - a[first])).imag).astype(int)
    edge = np.concatenate([first, second])
    at = np.concatenate([at_first, at_second])
    node = np.tile(np.arange(len(first)), 2)
    step = np.concatenate([turn, -turn])
    order = np.lexsort((at, edge))
    edge, at, node, step = edge[order], at[order], node[order], step[order]
    where = a[edge] + at * (b[edge] - a[edge])

    # A place to start in each loop: beside the longest line, in its longest free part.
    length = np.abs(b - a)
    begins = np.concatenate([[0], np.cumsum(sizes)]).astype(int)
    lows = np.searchsorted(edge, begins)
    places, from_run = [], []
    for n in range(len(sizes)):
        longest = int(begins[n] + np.argmax(length[begins[n] : begins[n + 1]]))
        low, high = np.searchsorted(edge, [longest, longest + 1])
        stops = np.concatenate([[0.0], at[low:high], [1.0]])
        widest = int(np.argmax(np.diff(stops)))
        middle = (stops[widest] + stops[widest + 1]) / 2
        free = (stops[widest + 1] - stops[widest]) * length[longest]
        along = (b[longest] - a[longest]) / length[longest]
        places.append(
            a[longest] + middle * (b[longest] - a[longest]) - 1j * along * min(0.01, free / 100)
        )
        from_run.append(low + widest - 1 - lows[n])
    right = _times_around(np.array(places), a, b, check)

    kept: list = []
    done = []
    for n in range(len(sizes)):
        low, high = lows[n], lows[n + 1]
        count = high - low
        if not count:
            if bool(filled(right[n] + 1)) != bool(filled(right[n])):
                loop = a[begins[n] : begins[n + 1]]
                done.append(loop[::-1] if filled(right[n]) else loop)
            continue
        # Run k goes from crossing k to the next; the one before the first is the last.
        steps = step[low:high]
        if steps.sum() != 0:
            raise _Unclear
        times = np.cumsum(steps)
        times += right[n] - times[from_run[n] % count]
        on_right, on_left = filled(times), filled(times + 1)
        for k in np.nonzero(on_right != on_left)[0]:
            i, j = low + k, low + (k + 1) % count
            if j > i:
                between = a[edge[i] + 1 : edge[j] + 1]
            else:
                between = np.concatenate(
                    [a[edge[i] + 1 : begins[n + 1]], a[begins[n] : edge[j] + 1]]
                )
            points = np.concatenate([[where[i]], between, [where[j]]])
            if on_right[k]:
                kept.append((node[j], node[i], points[::-1]))
            else:
                kept.append((node[i], node[j], points))
    return [loop for loop in map(_tidy, done + _joined(kept)) if _is_a_loop(loop)]


def _is_a_loop(points) -> bool:
    """Not a sliver: 0.0008 mm wide on average at least."""
    return len(points) > 2 and abs(_area(points)) > _around(points)


def _joined(runs) -> list:
    """Runs from crossing to crossing, end to end."""
    import numpy as np

    leaving: dict = {}
    for index, (start, _end, _points) in enumerate(runs):
        leaving.setdefault(start, []).append(index)
    loops, used = [], [False] * len(runs)
    for index in range(len(runs)):
        if used[index]:
            continue
        origin, parts = runs[index][0], []
        here = index
        while True:
            used[here] = True
            _start, end, points = runs[here]
            parts.append(points[:-1])
            if end == origin:
                break
            choices = [one for one in leaving.get(end, ()) if not used[one]]
            if not choices:
                raise _Unclear
            if len(choices) > 1:
                # Two corners against each other: keep to the shape on the left.
                along = points[-1] - points[-2]
                choices.sort(
                    key=lambda one: -np.angle((runs[one][2][1] - runs[one][2][0]) / along)
                )
            here = choices[0]
        loops.append(np.concatenate(parts))
    return loops


def _in_turns(low, high, check, most: int = 400_000):
    """The pairs (i, j) with `low[i] <= j < high[i]`, some hundred thousand at a time."""
    import numpy as np

    counts = np.maximum(high - low, 0)
    ends = np.cumsum(counts)
    i = 0
    while i < len(counts):
        base = ends[i - 1] if i else 0
        k = max(i + 1, int(np.searchsorted(ends, base + most, side="right")))
        check()
        many = counts[i:k]
        one = np.repeat(np.arange(i, k), many)
        if len(one):
            offset = np.arange(len(one)) - np.repeat(np.cumsum(many) - many, many)
            yield one, low[one] + offset
        i = k


def _crossings(a, b, sizes, check, split=None):
    """
    Which of the lines `a`-`b` cross, and how far along each; not a line and the next.

    With `split`, only those before it with those after it.
    """
    import numpy as np

    count = len(a)
    following = np.arange(count) + 1
    begin = 0
    for size in sizes:
        if size:
            following[begin + size - 1] = begin
        begin += size
    spans = [
        (np.minimum(a.real, b.real), np.maximum(a.real, b.real)),
        (np.minimum(a.imag, b.imag), np.maximum(a.imag, b.imag)),
    ]
    # Along the direction in which the fewest lie beside each other.
    tried = []
    for low, high in spans:
        order = np.argsort(low, kind="stable")
        last = np.searchsorted(low[order], high[order], side="right")
        tried.append((int(np.sum(last)), order, last))
    which = 0 if tried[0][0] <= tried[1][0] else 1
    _many, order, last = tried[which]
    low, high = spans[1 - which]
    found = [(np.zeros(0, int), np.zeros(0, int), np.zeros(0), np.zeros(0))]
    for i, j in _in_turns(np.arange(count) + 1, last, check):
        i, j = order[i], order[j]
        ok = (low[i] <= high[j]) & (low[j] <= high[i])
        i, j = i[ok], j[ok]
        i, j = np.minimum(i, j), np.maximum(i, j)
        ok = (following[i] != j) & (following[j] != i)
        if split is not None:
            ok = (i < split) & (j >= split)
        i, j = i[ok], j[ok]
        r, s, gap = b[i] - a[i], b[j] - a[j], a[j] - a[i]
        cross = (np.conj(r) * s).imag
        with np.errstate(all="ignore"):
            t = (np.conj(gap) * s).imag / cross
            u = (np.conj(gap) * r).imag / cross
        ok = (cross != 0) & (t > 0) & (t < 1) & (u > 0) & (u < 1)
        found.append((i[ok], j[ok], t[ok], u[ok]))
    return tuple(np.concatenate(column) for column in zip(*found))


def _times_around(places, a, b, check):
    """How many times the lines go round each of these places."""
    import numpy as np

    times = np.zeros(len(places), int)
    order = np.argsort(places.imag)
    rows = places.imag[order]
    low = np.searchsorted(rows, np.minimum(a.imag, b.imag), side="left")
    high = np.searchsorted(rows, np.maximum(a.imag, b.imag), side="left")
    for edge, k in _in_turns(low, high, check):
        place = order[k]
        up = b.imag[edge] > a.imag[edge]
        side = (np.conj(b[edge] - a[edge]) * (places[place] - a[edge])).imag
        np.add.at(times, place[up & (side > 0)], 1)
        np.add.at(times, place[~up & (side < 0)], -1)
    return times


def _close_pairs(places, a, b, reach: float, check):
    """Places and lines whose boxes come within `reach`: (place, line, how far along, gap)."""
    import numpy as np

    order = np.argsort(places.real)
    across = places.real[order]
    low = np.searchsorted(across, np.minimum(a.real, b.real) - reach, side="left")
    high = np.searchsorted(across, np.maximum(a.real, b.real) + reach, side="right")
    top, bottom = np.minimum(a.imag, b.imag) - reach, np.maximum(a.imag, b.imag) + reach
    square = np.maximum(np.abs(b - a) ** 2, 1e-12)
    for edge, k in _in_turns(low, high, check):
        place = order[k]
        ok = (places.imag[place] >= top[edge]) & (places.imag[place] <= bottom[edge])
        edge, place = edge[ok], place[ok]
        along = b[edge] - a[edge]
        t = ((places[place] - a[edge]) * np.conj(along)).real / square[edge]
        t = np.clip(t, 0, 1)
        yield place, edge, t, np.abs(places[place] - a[edge] - t * along)


def _within(places, a, b, reach: float, check):
    """Which of these places lie closer than `reach` to one of the lines."""
    import numpy as np

    close = np.zeros(len(places), bool)
    for place, _edge, _t, gap in _close_pairs(places, a, b, reach, check):
        close[place[gap < reach]] = True
    return close


# -- looking at the answer ----------------------------------------------------------

#: So many places are looked at along the old contours, and corners of the new ones.
PLACES = 1500


def _right(made, shape: _Filled, distance: float, check, region=None) -> bool:
    """
    Whether this is the outline of that shape at that distance, looked at from the outside.

    Beside every old contour, just before the new outline and just past it: there the shape
    must be, or must not be. No corner of the new outline may be too close to the shape or
    on its wrong side, and its lines do not cross. That holds for every contour, so one that
    was left out, or taken for a hole, is noticed.

    `region` is the shape without its seams, when it had any. The tips of points thinner
    than 0.001 mm are gone from it too, up to 0.01 mm of their length in text, and the new
    outline does not go round those.
    """
    import numpy as np

    loops = []
    for one in made:
        for contour in _contours(one) if one is not None else []:
            points = _polyline(contour)
            if abs(points[0] - points[-1]) > SAME + 0.5:
                return False
            loops.append(points[:-1])
    c, d, sizes = _edges(loops)
    if len(_crossings(c, d, sizes, check)[0]):
        return False
    a, b, old = _edges(shape.lines)
    start, end, crossed = shape.edge(check)
    far = abs(distance)

    if len(c):
        corners = c[:: max(1, len(c) // PLACES)]
        old_edge = (start, end) if region is None else _edges(region)[:2]
        if np.any(_within(corners, *old_edge, far * 0.999 - BESIDE, check)):
            return False
        filled = _times_around(corners, a, b, check) > 0
        if np.any(filled if distance > 0 else ~filled):
            return False
    if not len(start):
        return not len(c)

    # Places along the old edge: the longest pieces, and some everywhere.
    picked = np.arange(0, len(start), max(1, 2 * len(start) // PLACES))
    if len(start) > PLACES:
        picked = np.union1d(picked, np.argsort(-np.abs(start - end))[: PLACES // 2])
    if shape.apart:
        # Every contour has a word in it, however small.
        begins = np.cumsum([0, *old[:-1]])
        picked = np.union1d(picked, np.concatenate([begins, begins + np.array(old) // 2]))
    along = end[picked] - start[picked]
    middle = (start[picked] + end[picked]) / 2
    away = -1j * along / np.abs(along) * math.copysign(1, distance)

    if region is not None:
        # What went with the seams has no outline: parts and gaps thinner than 0.004 mm.
        back = _times_around(middle - 4 * TOUCHING * away, a, b, check) > 0
        front = _times_around(middle + 4 * TOUCHING * away, a, b, check) > 0
        thick = (back & ~front) if distance > 0 else (~back & front)
        middle, away = middle[thick], away[thick]
    if far > 2 * BESIDE:
        reached = _times_around(middle + away * (far - BESIDE), c, d, check) % 2 == 1
        if np.any(reached if distance < 0 else ~reached):
            return False
    past = middle + away * (far + BESIDE)
    there = _times_around(past, a, b, check) > 0
    past = past[there if distance < 0 else ~there]
    past = past[~_within(past, start, end, far + BESIDE / 2, check)]
    # Near a corner the mitre reaches further. Two parts against each other have corners
    # together that neither has by itself.
    corners, reach = [crossed], [np.full(len(crossed), SHARPEST)]
    for loops in (shape.lines, region or []):
        for loop in loops:
            turn = np.angle((np.roll(loop, -1) - loop) / (loop - np.roll(loop, 1)))
            size = np.minimum(1 / np.maximum(np.cos(turn / 2), 1e-9), SHARPEST)
            sharp = (turn * distance > 0) & ((size - 1) * far > BESIDE / 4)
            corners.append(loop[sharp])
            reach.append(size[sharp])
    corners, reach = np.concatenate(corners), np.concatenate(reach) * far
    if len(corners) and len(past):
        reach = reach * 1.02 + 2 * BESIDE
        clear = np.ones(len(past), bool)
        for place, corner, _t, gap in _close_pairs(
            past, corners, corners, float(np.max(reach)), check
        ):
            clear[place[gap < reach[corner]]] = False
        past = past[clear]
    reached = _times_around(past, c, d, check) % 2 == 1
    return not np.any(reached if distance > 0 else ~reached)


def thinned(geom, tolerance: float):
    """
    The same line with fewer points, for the screen only.

    The engine's outline of an ellipse is 2000 lines and 180 kB of text; fifty of them would
    be 9 MB to draw a dashed line of. In rounds: every second point goes when it lies within
    `tolerance` of the line between its neighbours, and never two neighbours in one round.
    """
    import numpy as np
    from meerk40t.core.geomstr import TYPE_LINE, Geomstr

    count = geom.index
    if count < 200:
        return geom
    rows = geom.segments[:count]
    if not np.all(np.real(rows[:, 2]).astype(int) == TYPE_LINE):
        out = Geomstr()
        run = Geomstr()
        for row in [*rows, None]:
            if row is not None and int(row[2].real) == TYPE_LINE:
                run.append_segment(*row)
                continue
            _add(out, thinned(run, tolerance) if run.index >= 200 else run)
            run = Geomstr()
            if row is not None:
                out.append_segment(*row)
        return out
    breaks = np.nonzero(np.abs(rows[1:, 0] - rows[:-1, 4]) > SAME)[0] + 1
    out = Geomstr()
    for part in np.split(rows, breaks):
        points = np.concatenate([part[:, 0], part[-1:, 4]])
        while len(points) > 8:
            before, here, after = points[:-2:2], points[1:-1:2], points[2::2]
            here = here[: len(after)]
            before = before[: len(after)]
            chord = after - before
            length = np.abs(chord)
            length[length == 0] = 1.0
            away = np.abs(((here - before) * np.conj(chord)).imag) / length
            drop = np.nonzero(away <= tolerance)[0] * 2 + 1
            if len(drop) < len(points) // 8:
                break
            points = np.delete(points, drop)
        for a, b in zip(points, points[1:]):
            out.line(complex(a), complex(b))
    return out


def _add(out, more) -> None:
    for index in range(more.index):
        out.append_segment(*more.segments[index])
