"""
Offset outlines of random shapes, judged by another computation.

The module fills the shape and moves its sides. The judge here does neither: it takes
places on the bed, measures how far each lies from the old edge, and asks the new outline
only whether the place is inside it. A silently wrong outline is cut into the material, so
what the judge finds is counted per kind of shape and must be nothing.
"""

import cmath
import math
import os
import random
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from meerk40t.core.geomstr import Geomstr
from meerk40t.core.units import UNITS_PER_MM as MM
from meerk40t.svgelements import Color

from openkerf_api import offsetting
from openkerf_api.drawing import Drawing
from openkerf_api.looking import NobodyWaits
from openkerf_api.offsetting import OffsetFailed, offset_geometry
from openkerf_api.server import ApiServer

#: How many of each kind. 40 take 10 s; 1500 were tried once, in 5 minutes. One of those
#: 12000 was objected to: a loop of 0.07 x 0.0015 mm at the tip of a curve that crosses
#: itself counts for nothing (`offsetting._right`), and the outline is 0.04 mm nearer there.
MANY = int(os.environ.get("OPENKERF_OFFSET_SHAPES", "40"))
DISTANCES = (0.05, 0.1, 0.5, 1, 3, -0.05, -0.1, -0.5, -1, -3)


def shape(*contours, curved=False, closed=True):
    """Contours in millimetres as one path; curved ones go through their points."""
    made = Geomstr()
    for points in contours:
        if made.index:
            made.end()
        points = [complex(p) * MM for p in points]
        ends = points[1:] + points[:1] if closed else points[1:]
        for k, (a, b) in enumerate(zip(points, ends)):
            if curved:
                before, after = points[k - 1], points[(k + 2) % len(points)]
                made.cubic(a, a + (b - before) / 6, b - (after - a) / 6, b)
            else:
                made.line(a, b)
    return made


def lines_of(geometry, places=32):
    """The contours as points in millimetres, curves at so many places each."""
    from meerk40t.core.geomstr import TYPE_LINE

    if geometry is None:
        return []
    found = []
    for contour in offsetting._contours(geometry):
        points = []
        for index in range(contour.index):
            many = 1 if int(contour.segments[index][2].real) == TYPE_LINE else places
            points += [complex(contour.position(index, k / many)) for k in range(many)]
        found.append(np.array([*points, complex(contour.segments[contour.index - 1][4])]) / MM)
    return found


def times_round(places, line):
    """How often a closed line goes round each place, from the angle it turns."""
    seen = line[None, :] - places[:, None]
    return np.round(np.sum(np.angle(seen[:, 1:] / seen[:, :-1]), axis=1) / math.tau).astype(int)


def within(places, solids, holes=()):
    inside = np.zeros(len(places), bool)
    for line in solids:
        inside |= times_round(places, line) != 0
    for line in holes:
        inside &= times_round(places, line) == 0
    return inside


def edge_of(solids, holes, step=0.04):
    """
    Places all along the edge of the shape, and its corners.

    Of a part or a slit thinner than 0.004 mm there is no edge: a random curve that folds
    back on itself makes one half a millimetre long, and the module closes it.
    """
    places, across, corners = [], [], []
    for line in (*solids, *holes):
        for a, b in zip(line, line[1:]):
            if a == b:
                continue
            many = max(2, math.ceil(abs(b - a) / step))
            places.append(a + (np.arange(many) + 0.5) / many * (b - a))
            across.append(np.full(many, 1j * (b - a) / abs(b - a) * 2e-3))
        corners.append(line)
    places, across = np.concatenate(places), np.concatenate(across)
    one = within(places + across, solids, holes)
    other = within(places - across, solids, holes)
    return places[one != other], np.concatenate(corners)


def nearest(places, others):
    return np.array(
        [np.min(np.abs(part[:, None] - others[None, :]), axis=1) for part in places[:, None]]
    )[:, 0]


def wrong(chance, solids, holes, made, distance):
    """What is wrong with this outline, or an empty text."""
    edge, corners = edge_of(solids, holes)
    # Where two parts cross there is a corner too.
    far, lines = abs(distance), lines_of(made)
    if any(abs(line[0] - line[-1]) > 1e-3 for line in lines):
        return "an open line"
    ends = np.concatenate(lines) if lines else np.zeros(0, complex)
    if len(ends):
        ends = ends[chance.choice(len(ends), min(len(ends), 150), replace=False)]
        if nearest(ends, edge).min() < far - 0.008:
            return f"{far - nearest(ends, edge).min():.4f} mm too near"
        if np.any(within(ends, solids, holes) != (distance < 0)):
            return "on the wrong side"
    start = edge[chance.integers(0, len(edge), 500)]
    aside = chance.uniform(0, 1.6 * far, 500) * np.exp(1j * chance.uniform(0, math.tau, 500))
    places = start + aside
    off, inside = nearest(places, edge), within(places, solids, holes)
    filled = sum((times_round(places, line) for line in lines), np.zeros(500, int)) % 2 == 1
    if distance > 0:
        must, may_not = inside | (off < far - 0.01), ~inside & (off > far + 0.01)
        turned = filled
    else:
        must, may_not = ~inside | (off < far - 0.01), inside & (off > far + 0.01)
        turned = ~filled
    if np.any(must & ~turned):
        return f"{np.sum(must & ~turned)} places missing"
    # A mitre reaches four times the distance from its corner at most.
    ahead = np.concatenate([corners, crossing_places(solids, holes)])
    may_not &= nearest(places, ahead) > 4.1 * far + 0.01
    if np.any(may_not & turned):
        return f"{np.sum(may_not & turned)} places too many"
    return ""


def crossing_places(solids, holes):
    found = []
    lines = [*solids, *holes]
    for k, one in enumerate(lines):
        for other in lines[:k]:
            a, r = one[:-1, None], np.diff(one)[:, None]
            c, s = other[None, :-1], np.diff(other)[None, :]
            with np.errstate(all="ignore"):
                cross = (np.conj(r) * s).imag
                t = (np.conj(c - a) * s).imag / cross
                u = (np.conj(c - a) * r).imag / cross
            hit = (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
            found.append((a + t * r)[hit])
    return np.concatenate(found) if found else np.zeros(0, complex)


# -- shapes ------------------------------------------------------------------------


def star(chance, middle, many, low, high):
    turns = np.sort(chance.uniform(0, math.tau, many))
    return list(middle + chance.uniform(low, high, many) * np.exp(1j * turns))


def block(x, y, width, height):
    return [
        complex(x, y), complex(x + width, y), complex(x + width, y + height),
        complex(x, y + height),
    ]


def teeth(many, width, slot, height, back=5):
    points, x = [0j], 0.0
    for _ in range(many):
        points += [x + 1j * height, x + width + 1j * height, x + width + 0j]
        x += width + slot
        points.append(x + 0j)
    return [*points, complex(x, -back), complex(0, -back)]


def drawn(chance, kind):
    """The solids and the holes of a random shape of this kind."""
    if kind == "star":
        return [star(chance, 30 + 30j, chance.integers(3, 30), 3, 15)], []
    if kind == "hole":
        middle = 30 + 30j
        solid = star(chance, middle, 24, 14, 20)
        return [solid], [star(chance, middle, chance.integers(8, 14), 2, 4)]
    if kind == "twice":
        one = star(chance, 30 + 30j, chance.integers(5, 20), 5, 15)
        k = int(chance.integers(0, len(one)))
        again = one[k:] + one[:k]
        return [one, again[::-1] if chance.random() < 0.5 else again], []
    if kind == "across":
        return [
            star(chance, 30 + 30j + chance.uniform(0, 12) * cmath.exp(2.1j * k), 14, 3, 12)
            for k in range(3)
        ], []
    if kind == "touching":
        size = chance.uniform(3, 12, 4)
        solids = [block(0, 0, size[0], 10), block(size[0], 0, size[1], 10)]
        solids.append(block(size[0], 10, size[2], size[3]))
        return solids, []
    if kind == "comb":
        width, slot = chance.uniform(0.2, 3, 2)
        return [teeth(int(chance.integers(2, 12)), width, slot, chance.uniform(2, 20))], []
    if kind == "hole against the edge":
        x = chance.uniform(2, 20)
        return [block(0, 0, 30, 30)], [block(x, 0, 5, chance.uniform(2, 20))]
    return [
        star(chance, complex(12 * k, chance.uniform(0, 6)), 9, 5, 9) for k in range(4)
    ], []


KINDS = (
    "star", "hole", "twice", "across", "touching", "comb", "hole against the edge", "curves",
)


def sound(line):
    """Whether these random points give a line that does not cross itself."""
    a, b, sizes = offsetting._edges([np.array(line) * MM])
    return not len(offsetting._crossings(a, b, sizes, lambda: None)[0])


@pytest.mark.parametrize("kind", KINDS)
def test_random_shapes_are_right_all_round(kind):
    """
    Before, a shape drawn twice moved the wrong way, parts that lay across each other could
    vanish, a comb whose slots closed was refused, and blocks against each other stayed two.
    """
    chance = np.random.default_rng(KINDS.index(kind))
    turner = random.Random(KINDS.index(kind))
    done = 0
    while done < MANY:
        solids, holes = drawn(chance, kind)
        if not all(map(sound, (*solids, *holes))):
            continue
        done += 1
        turn = cmath.exp(1j * turner.choice((0, 0, math.pi / 2, turner.uniform(0, 6))))
        contours = [[p * turn for p in one] for one in (*solids, *holes)]
        contours = [one[::-1] if turner.random() < 0.5 else one for one in contours]
        distance = turner.choice(DISTANCES)
        curved = kind == "curves"
        old = [lines_of(shape(one, curved=curved))[0] for one in contours]
        turner.shuffle(order := list(range(len(contours))))
        drawing = shape(*(contours[k] for k in order), curved=curved)

        made = offset_geometry(drawing, distance * MM)

        found = wrong(chance, old[: len(solids)], old[len(solids) :], made, distance)
        assert not found, (kind, done, distance, found, contours)


def boxes(geometry):
    return sorted(
        [
            *(round(float(v), 2) for v in (line.real.min(), line.imag.min())),
            *(round(float(v), 2) for v in (line.real.max(), line.imag.max())),
        ]
        for line in lines_of(geometry)
    )


def test_a_square_drawn_twice_is_one_square():
    """10 mm and 0.1 mm more gave 9.8, twice."""
    square = block(50, 50, 10, 10)
    for again in (square, square[::-1], square[2:] + square[:2]):
        assert boxes(offset_geometry(shape(square, again), 0.1 * MM)) == [[49.9, 49.9, 60.1, 60.1]]
        assert boxes(offset_geometry(shape(square, again), -2 * MM)) == [[52, 52, 58, 58]]


def test_a_circle_drawn_twice_is_one_circle():
    """It was refused."""
    circle = Geomstr.circle(10 * MM, 60 * MM, 60 * MM)
    twice = Geomstr(circle)
    twice.end()
    twice.append(Geomstr.circle(10 * MM, 60 * MM, 60 * MM), end=False)
    assert boxes(offset_geometry(twice, 0.1 * MM)) == [[49.9, 49.9, 70.1, 70.1]]


def test_a_comb_whose_slots_close_is_a_block():
    """
    It was refused, and beside a square in one path it was left out without a word.

    Eight teeth of 1 mm with 0.3 between them, 3 mm outwards.
    """
    comb = teeth(8, 1, 0.3, 3)
    assert boxes(offset_geometry(shape(comb), 3 * MM)) == [[-3, -8, 13.4, 6]]
    beside = offset_geometry(shape(comb, block(40, 0, 10, 10)), 3 * MM)
    assert boxes(beside) == [[-3, -8, 13.4, 6], [37, -3, 53, 13]]


def test_blocks_against_each_other_are_one_block():
    pair = shape(block(0, 0, 10, 10), block(10, 0, 10, 10))
    assert boxes(offset_geometry(pair, 2 * MM)) == [[-2, -2, 22, 12]]
    assert boxes(offset_geometry(pair, -2 * MM)) == [[2, 2, 18, 8]]


def test_a_bar_that_starts_inside_the_arm_of_a_c_is_no_hole():
    """The bar vanished from the outline, because its first corner lies in the C."""
    c = [10 + 10j, 60 + 10j, 60 + 60j, 10 + 60j, 10 + 50j, 50 + 50j, 50 + 20j, 10 + 20j]
    bar = block(20, 12, 5, 28)
    for one in (bar, bar[2:] + bar[:2]):
        (line,) = lines_of(offset_geometry(shape(c, one), 1 * MM))
        area = abs(np.sum((np.conj(line[:-1]) * line[1:]).imag)) / 2
        assert area == pytest.approx(1724, abs=0.1)


def test_a_line_that_crosses_itself_is_filled_everywhere():
    """A five-pointed star in one line: its middle is no hole, and its notches move too."""
    points = [20 * cmath.exp(1j * math.tau * 2 * k / 5) for k in range(5)]
    chance = np.random.default_rng(5)
    for distance in (1, -1):
        made = offset_geometry(shape(points), distance * MM)
        assert len(lines_of(made)) == 1
        assert not wrong(chance, lines_of(shape(points)), [], made, distance)


@pytest.mark.parametrize("name", ("Zapfino", "Brush Script", "Bradley Hand Bold", "Arial"))
def test_ornate_text(kernel, tmp_path, name):
    """
    Its swashes run across the next letter. A line of Zapfino took 2 to 6 s, now 0.2.

    A letter is solid where its lines go round, whichever way; the engine's fonts draw the
    holes the other way round, so the sum of the turns says what is ink.
    """
    font = Path("/System/Library/Fonts/Supplemental") / f"{name}.ttf"
    if not font.exists():
        pytest.skip("this typeface is not on this computer")
    server = ApiServer(kernel, library_path=tmp_path / "p.db")
    with TestClient(server.build_app()) as client:
        answer = client.post(
            "/api/design/elements",
            json={
                "type": "text", "x_mm": 20, "y_mm": 60, "text": "Boa&8gQ", "font": str(font),
                "font_size_mm": 20,
            },
        )
    assert answer.status_code < 300, answer.text
    letters = kernel.elements.find_node(answer.json()["ids"][0]).as_geometry()
    old = lines_of(letters, 24)
    edge = edge_of_ink(old)
    chance = np.random.default_rng(1)
    for distance in (0.1, 1, -0.1):
        made = lines_of(offset_geometry(letters, distance * MM))
        ends = np.concatenate(made)
        ends = ends[chance.choice(len(ends), min(len(ends), 300), replace=False)]
        assert nearest(ends, edge).min() > abs(distance) - 0.005
        spread = chance.uniform(0, abs(distance) * 0.9, 600)
        places = edge[chance.integers(0, len(edge), 600)]
        places = places + spread * np.exp(1j * chance.uniform(0, math.tau, 600))
        filled = sum(times_round(places, line) for line in made) % 2 == 1
        assert np.all(filled == (distance > 0))


def edge_of_ink(lines):
    """Two places on every piece of the lines that have ink on one side only."""

    def ink(places):
        return sum(times_round(places, line) for line in lines) != 0

    start = np.concatenate([line[:-1] for line in lines])
    along = np.concatenate([np.diff(line) for line in lines])
    start, along = start[np.abs(along) > 1e-9], along[np.abs(along) > 1e-9]
    across = np.tile(1j * along / np.abs(along) * 2e-3, 2)
    places = np.concatenate([start + along / 4, start + along * 3 / 4])
    return places[ink(places + across) != ink(places - across)]


# -- the look at the answer ----------------------------------------------------------


@pytest.mark.parametrize(
    "answer, distance",
    (
        ([block(52, 52, 6, 6)], 2),  # The wrong way.
        ([block(49.5, 49.5, 11, 11)], 2),  # Not far enough.
        ([block(47, 47, 16, 16)], 2),  # Too far.
        ([block(48, 48, 14, 14)], 2),  # The other one was left out.
        ([block(48, 48, 14, 14), block(83, 53, 4, 4)], 2),  # And here taken for a hole.
        ([], 2),
        ([block(48, 48, 14, 14)], -2),
        ([block(51, 51, 8, 8), block(82, 52, 6, 6)], -2),
        ([block(52, 52, 6, 6), block(80, 50, 10, 10)], -2),
    ),
)
def test_a_wrong_outline_is_noticed(answer, distance):
    squares = [block(50, 50, 10, 10), block(80, 50, 10, 10)]
    old = offsetting._filled([np.array(one) * MM for one in squares], lambda: None)
    right = [block(50 - distance, 50 - distance, 10 + 2 * distance, 10 + 2 * distance)]
    right.append([p + 30 for p in right[0]])

    assert offsetting._right([shape(*right)], old, distance * MM, lambda: None)
    assert not offsetting._right([shape(*answer)], old, distance * MM, lambda: None)


def test_an_outline_nobody_is_sure_of_is_refused_in_a_sentence(kernel, tmp_path, monkeypatch):
    monkeypatch.setattr(offsetting, "_right", lambda *_args: False)
    with pytest.raises(OffsetFailed):
        offset_geometry(shape(block(0, 0, 10, 10)), MM)
    server = ApiServer(kernel, library_path=tmp_path / "p.db")
    with TestClient(server.build_app()) as client:
        body = {"type": "rect", "x_mm": 1, "y_mm": 1, "width_mm": 9, "height_mm": 9}
        made = client.post("/api/design/elements", json=body).json()["ids"]
        answer = client.post("/api/design/offset", json={"ids": made, "distance_mm": 1})
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "draw.offsetFailed"


def test_an_outline_can_be_broken_off():
    """Asked at least every so many pairs of lines, also in the middle of ornate text."""
    chance = np.random.default_rng(3)
    many = [star(chance, complex(9 * (k % 20), 9 * (k // 20)), 40, 3, 7) for k in range(200)]
    left = 25

    def check():
        nonlocal left
        left -= 1
        if left < 0:
            raise NobodyWaits

    with pytest.raises(NobodyWaits):
        offset_geometry(shape(*many), 0.3 * MM, check)


# -- open lines --------------------------------------------------------------------


def test_beside_an_open_line():
    """The engine drew one of 60 mm beside this one of 30, there and back."""
    straight = [10 + 10j, 40 + 10j]
    for distance, y in ((1, 11), (-1, 9)):
        (line,) = lines_of(offset_geometry(shape(straight, closed=False), distance * MM))
        assert line == pytest.approx(np.array([10 + 1j * y, 40 + 1j * y]))
    corner = [10 + 10j, 40 + 10j, 40 + 40j]
    for distance in (1, -1):
        (line,) = lines_of(offset_geometry(shape(corner, closed=False), distance * MM))
        d = distance
        assert line == pytest.approx(
            np.array([complex(10, 10 - d), complex(40 + d, 10 - d), complex(40 + d, 40)])
        )


def test_random_open_lines_keep_their_distance():
    """The engine's came too near in 257 of 400."""
    chance = np.random.default_rng(8)
    for _ in range(150):
        points = list(chance.uniform(0, 40, chance.integers(2, 8)) + 1j * chance.uniform(0, 40))
        points = [complex(p.real, y) for p, y in zip(points, chance.uniform(0, 40, len(points)))]
        distance = float(chance.choice(DISTANCES))
        made = lines_of(offset_geometry(shape(points, closed=False), distance * MM))
        old = np.array(points)
        for line in made:
            places = (line[:-1, None] + np.linspace(0, 1, 40) * np.diff(line)[:, None]).ravel()
            for a, b in zip(old, old[1:]):
                t = np.clip(((places - a) * np.conj(b - a)).real / abs(b - a) ** 2, 0, 1)
                assert np.min(np.abs(places - a - t * (b - a))) > abs(distance) - 1e-3


def cubic_line(*curves):
    made = Geomstr()
    for one in curves:
        made.cubic(*(complex(p) * MM for p in one))
    return made


def pieces_beside(curves, distance, many):
    """
    How many stretches of the line beside these curves keep the distance, on that side.

    From places close together on the curves themselves. Two stretches whose ends meet are one:
    the loop between them went. None when the ends are too close to each other to say.
    """
    t = np.linspace(0, 1, many)
    s = 1 - t
    line = [s**3 * a + 3 * s * s * t * b + 3 * s * t * t * c + t**3 * d for a, b, c, d in curves]
    way = [s * s * (b - a) + 2 * s * t * (c - b) + t * t * (d - c) for a, b, c, d in curves]
    line, way = np.concatenate(line), np.concatenate(way)
    keep = np.concatenate([[True], np.abs(np.diff(line)) > 1e-9]) & (np.abs(way) > 1e-6)
    line, way = line[keep], way[keep]
    beside = line - 1j * way / np.abs(way) * distance
    far = abs(distance)
    good = np.flatnonzero(to_line(beside, line) >= far - 1e-5 * max(1, far))
    if not len(good):
        return 0, beside[:0]
    step = np.abs(np.diff(beside)).max()
    runs = np.split(good, np.flatnonzero(np.diff(good) > 1) + 1)
    count, unclear = 1, any(np.abs(np.diff(beside[run])).sum() < 0.1 for run in runs)
    for one, other in zip(runs, runs[1:]):
        gap = abs(beside[other[0]] - beside[one[-1]])
        count += gap > 20 * max(step, 0.002)
        unclear |= 0.008 + 3 * step < gap <= 20 * max(step, 0.002)
    return None if unclear else count, beside[good]


def to_line(places, line):
    """How far each of these places lies from an open line."""
    a, way = line[:-1], np.diff(line)
    found = []
    for k in range(0, len(places), 400):
        aside = places[k : k + 400, None] - a
        t = np.clip((aside * np.conj(way)).real / np.abs(way) ** 2, 0, 1)
        found.append(np.abs(aside - t * way).min(axis=1))
    return np.concatenate(found)


def right_beside(curves, distance):
    """The pieces beside these curves, held against the curves; None when nobody can say."""
    made = offset_geometry(cubic_line(*curves), distance * MM)
    lines = lines_of(made)
    for many in (2000, 6000):
        count, missed = None, math.inf
        for side in (distance, -distance):
            wanted, beside = pieces_beside(curves, side, many)
            if len(beside) and lines:
                some = beside[:: many // 200]
                far = np.min([to_line(some, line) for line in lines], axis=0)
                off = np.mean(far > 0.02)
            else:
                off = float(bool(lines) or len(beside) > 30)
            if off < missed:
                count, missed = wanted, off
        if count == len(lines) and missed < 0.03:
            break
    line = lines_of(cubic_line(*curves), 400)
    line = np.concatenate(line)
    line = line[np.concatenate([[True], np.abs(np.diff(line)) > 1e-9])]
    for one in lines:
        assert to_line(one, line).min() > abs(distance) - 0.004, (curves, distance)
    if count is None:
        return None
    assert (len(lines), missed < 0.03) == (count, True), (curves, distance, count, missed)
    return count


@pytest.mark.parametrize("distance", (0.1, 0.5, 1, 2, 4, 6, -0.1, -0.5, -1, -2, -4, -6))
@pytest.mark.parametrize(
    "curve",
    (
        (20 + 20j, 40 + 0j, 60 + 60j, 90 + 20j),
        (20 + 20j, 40 + 10j, 60 + 10j, 90 + 20j),
        (20 + 20j, 30 + 20j, 30 + 40j, 40 + 40j),
    ),
)
def test_beside_a_gentle_curve_is_one_line(curve, distance):
    """The first gave 40 pieces at 6 mm and the second 74 at -2, with 0.002-0.009 mm between."""
    assert len(lines_of(offset_geometry(cubic_line(curve), distance * MM))) == 1
    assert right_beside([curve], distance) == 1


def test_a_real_gap_beside_a_curve_stays_a_gap():
    """This one passes itself so closely that 1.39 mm of the line beside it has no room."""
    first = (105.7 + 55.54j, 145.64 + 65.03j, 121.18 + 46.44j, 133.82 + 72.69j)
    second = (133.82 + 72.69j, 146.46 + 98.95j, 70.39 + 34.62j, 108.6 + 40.87j)
    lines = lines_of(offset_geometry(cubic_line(first, second), -MM))
    assert len(lines) == 2
    assert abs(lines[0][-1] - lines[1][0]) == pytest.approx(1.39, abs=0.01)
    assert right_beside([first, second], -1) == 2


def test_random_curves_have_as_many_lines_beside_them_as_there_is_room_for():
    """Of 150 curves 49 fell apart, up to 61 pieces for one."""
    chance = np.random.default_rng(5)
    counts = []
    while len(counts) < MANY:
        size = chance.choice([4, 15, 40])
        near = lambda: complex(*chance.uniform(-size, size, 2))  # noqa: E731
        start = complex(*chance.uniform(30, 150, 2))
        curves, on = [], near()
        for _ in range(chance.integers(1, 3)):
            end = start + near()
            before = end + near()
            curves.append((start, start + on, before, end))
            start, on = end, end - before
        distance = float(chance.choice([0.05, 0.1, 0.5, 1, 2, 4, 6]) * chance.choice([1, -1]))
        counts.append(right_beside(curves, distance))
    assert counts.count(None) < MANY / 10 and max(filter(None, counts)) > 1


# -- loose lines that make up one outline ------------------------------------------

SIDES = [(0, 40), (40, 40 + 20j), (40 + 20j, 20j), (20j, 0)]


def loose(*lines):
    geom = Geomstr()
    for k, (a, b) in enumerate(lines):
        if k:
            geom.end()
        geom.line(complex(a) * MM, complex(b) * MM)
    return geom


@pytest.mark.parametrize("turned", [(), (1, 2), (0, 3), (0, 1, 2, 3)])
@pytest.mark.parametrize("distance", [2, -2])
def test_four_loose_sides_are_a_rectangle(turned, distance):
    """
    As a drawing program writes them, each drawn whichever way. 2 mm outside 40 x 20 mm lay
    2 mm inside it, as four lines that cross.
    """
    sides = [(b, a) if k in turned else (a, b) for k, (a, b) in enumerate(SIDES)]
    made = offset_geometry(loose(*sides), distance * MM)
    left, top, right, bottom = (v / MM for v in made.bbox())
    assert (left, top) == pytest.approx((-distance, -distance), abs=1e-3)
    assert (right, bottom) == pytest.approx((40 + distance, 20 + distance), abs=1e-3)
    assert made.index == 4


def test_a_gap_a_drawing_program_leaves_is_no_gap():
    sides = [(a, b * (1 - 1e-4) if k == 0 else b) for k, (a, b) in enumerate(SIDES)]
    assert offset_geometry(loose(*sides), 2 * MM).index == 4
    sides[0] = (0, 39)  # A real gap stays one: this is an open line.
    made = offset_geometry(loose(*sides), 2 * MM)
    assert abs(made.segments[0][0] - made.segments[made.index - 1][4]) > MM


def test_a_line_that_is_there_twice_counts_once():
    """There and back is no outline: 2 mm beside it lay a line on both sides."""
    for twice in (((0, 40), (0, 40)), ((0, 40), (40, 0))):
        made = offset_geometry(loose(*twice), 2 * MM)
        assert made.index == 1
        assert abs(made.bbox()[1] / MM) == pytest.approx(2, abs=1e-3)
    made = offset_geometry(loose(*SIDES, SIDES[2][::-1]), 2 * MM)
    assert made.index == 4
    assert made.bbox()[0] / MM == pytest.approx(-2, abs=1e-3)


def test_each_loose_line_gets_a_line():
    made = offset_geometry(loose(*((3j * k, 40 + 3j * k) for k in range(5))), 2 * MM)
    assert len(lines_of(made)) == 5


def test_loose_sides_as_shapes_of_their_own(kernel):
    """The same rectangle when each side came in as a shape."""
    elements = kernel.elements
    drawing = Drawing(kernel)
    ids = []
    for a, b in SIDES:
        node = elements.elem_branch.add(
            type="elem path", geometry=loose((a, b)), stroke=Color("red")
        )
        elements.validate_ids()
        ids.append(node.id)
    apart = elements.elem_branch.add(
        type="elem path", geometry=loose((100, 120)), stroke=Color("red")
    )
    elements.validate_ids()
    made = drawing.offset([*ids, apart.id], 2)["ids"]
    assert len(made) == 2
    boxes = sorted(
        tuple(round(v / MM) for v in node.as_geometry().bbox())
        for node in elements.elems()
        if node.id in made
    )
    assert boxes[0] == (-2, -2, 42, 22)


def test_another_colour_is_another_outline(kernel):
    elements = kernel.elements
    ids = []
    for (a, b), colour in zip(SIDES[:2], ("red", "blue")):
        node = elements.elem_branch.add(
            type="elem path", geometry=loose((a, b)), stroke=Color(colour)
        )
        elements.validate_ids()
        ids.append(node.id)
    assert len(Drawing(kernel).offset(ids, 2)["ids"]) == 2
