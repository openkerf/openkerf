"""
The picture on the bed is the result, and making it changes nothing.

Corners, Offset, Stencil and Text answer with the lines they would make. Every test here
compares that with the shape after the change, in coordinates, or looks at everything a
preview could have touched.
"""

import re
import threading
import time

import pytest
from fastapi.testclient import TestClient
from meerk40t.core.geomstr import Geomstr
from meerk40t.core.units import UNITS_PER_MM
from PIL import Image

from openkerf_api import offsetting
from openkerf_api.looking import Looker, NobodyWaits, picture
from openkerf_api.server import ApiServer, EventBridge

FONT = "meerk40t.jhf"


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "p.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def ok(answer):
    assert answer.status_code < 300, answer.text
    return answer.json()


def draw(client, **body):
    return ok(client.post("/api/design/elements", json=body))["ids"][0]


def rectangle(client, x=10, y=10, width=40, height=20):
    return draw(client, type="rect", x_mm=x, y_mm=y, width_mm=width, height_mm=height)


def add_path(kernel, d):
    with kernel.elements.undoscope("Path"):
        node = kernel.elements.elem_branch.add(
            type="elem path", geometry=Geomstr.svg(d)
        )
    kernel.elements.validate_ids()
    return node.id


#: A ring of straight lines: something falls out of it, and it has corners.
def ring(x):
    mm = UNITS_PER_MM
    outer = [(x, 10), (x + 40, 10), (x + 40, 50), (x, 50)]
    inner = [(x + 10, 20), (x + 30, 20), (x + 30, 40), (x + 10, 40)]
    return " ".join(
        "M" + " L".join(f"{a * mm},{b * mm}" for a, b in [*points, points[0]]) + " Z"
        for points in (outer, inner)
    )


def the_shapes(kernel, client, which):
    if which == "rectangle":
        return [rectangle(client)]
    if which == "circle":
        return [draw(client, type="circle", cx_mm=60, cy_mm=60, r_mm=15)]
    if which == "ellipse":
        return [draw(client, type="ellipse", cx_mm=60, cy_mm=60, rx_mm=15, ry_mm=8)]
    if which == "path":
        return [add_path(kernel, ring(60))]
    if which == "group":
        ids = [rectangle(client), rectangle(client, 80, 60), add_path(kernel, ring(140))]
        ok(client.post("/api/design/group", json={"ids": ids}))
        return ids
    if which == "rotated":
        ids = [rectangle(client), add_path(kernel, ring(100))]
        ok(client.post("/api/design/rotate", json={"ids": ids, "angle_deg": 30}))
        return ids
    if which == "mirrored":
        ids = [rectangle(client)]
        ok(client.post("/api/design/mirror", json={"ids": ids, "axis": "horizontal"}))
        return ids
    raise AssertionError(which)


SHAPES = ("rectangle", "circle", "ellipse", "path", "group", "rotated", "mirrored")
EDITS = {
    "round": ("/api/design/corners", {"style": "round", "size_mm": 3}),
    "chamfer": ("/api/design/corners", {"style": "chamfer", "size_mm": 3}),
    "outwards": ("/api/design/offset", {"distance_mm": 2}),
    "inwards": ("/api/design/offset", {"distance_mm": -2}),
    "stencil": ("/api/design/stencil", {"bridge_mm": 2, "per_island": 2}),
}


#: A curve has no corners, and nothing falls out of one closed line.
REFUSED = {
    *((which, edit) for which in ("circle", "ellipse") for edit in ("round", "chamfer")),
    *((which, "stencil") for which in ("rectangle", "circle", "ellipse", "mirrored")),
}


def elements(client):
    return {one["id"]: one for one in client.get("/api/design").json()["elements"]}


def points(path):
    """Along the whole line, close enough together to measure a hundredth of a millimetre."""
    geometry = Geomstr.svg(path)
    found = []
    for index in range(geometry.index):
        start, _c, info, _d, end = geometry.segments[index]
        if int(info.real) in (0x80, 0x8F):
            continue
        many = 1 if int(info.real) & 0xF0 == 0x20 else 200
        found += [geometry.position(index, t / many) for t in range(many + 1)]
    return found


def furthest(path, other) -> float:
    """How far the points of one line lie from the other at most, in millimetres."""
    import numpy as np

    here = np.array(points(path), dtype=complex)
    there = np.array(points(other), dtype=complex)
    starts, ends = there[:-1], there[1:]
    along = ends - starts
    size = np.abs(along) ** 2
    size[size == 0] = 1.0
    worst = 0.0
    for point in here:
        t = np.clip(((point - starts) * np.conj(along)).real / size, 0, 1)
        worst = max(worst, float(np.min(np.abs(point - (starts + t * along)))))
    return worst / UNITS_PER_MM


def the_same(path, other):
    assert path and other
    if path == other:
        return
    assert furthest(path, other) < 0.01
    assert furthest(other, path) < 0.01


# ------------------------------------------------------- the picture is the result


@pytest.mark.parametrize("edit", EDITS)
@pytest.mark.parametrize("which", SHAPES)
def test_the_shape_shown_is_the_shape_after_it(kernel, client, which, edit):
    ids = the_shapes(kernel, client, which)
    route, body = EDITS[edit]
    before = elements(client)

    shown = client.post(route, json={"ids": ids, **body, "preview": True})
    assert elements(client) == before
    done = client.post(route, json={"ids": ids, **body})

    assert shown.status_code == done.status_code
    assert (done.status_code >= 400) == ((which, edit) in REFUSED), done.text
    if done.status_code >= 400:
        assert shown.json() == done.json()
        assert shown.headers["X-OpenKerf-Error"] == done.headers["X-OpenKerf-Error"]
        assert elements(client) == before
        return
    after = elements(client)
    changed = [one for key, one in after.items() if before.get(key) != one]
    pictures = shown.json()["shapes"]
    assert len(pictures) == len(changed) > 0
    for one in pictures:
        close = min(
            changed,
            key=lambda e: abs(e["bounds"][0] / UNITS_PER_MM - one["x_mm"])
            + abs(e["bounds"][1] / UNITS_PER_MM - one["y_mm"]),
        )
        the_same(one["path"], close["path"])
        assert close["bounds"][0] / UNITS_PER_MM == pytest.approx(one["x_mm"], abs=0.01)
        assert close["bounds"][1] / UNITS_PER_MM == pytest.approx(one["y_mm"], abs=0.01)
    # Which present shape it takes the place of; an offset comes beside it.
    replaced = {one["id"] for one in pictures}
    if route.endswith("offset"):
        assert replaced == {None}
        assert set(before) <= set(after)
    else:
        assert replaced <= set(ids)
    # The rest of the answer is that of the edit, but for the ids it makes.
    said = {k: v for k, v in shown.json().items() if k not in ("shapes", "ids", "paths")}
    assert said == {k: v for k, v in done.json().items() if k not in ("ids", "paths")}


TEXTS = (
    {"text": "Hallo"},
    {"text": "Bo", "font": FONT, "font_size_mm": 14, "spacing": 1.5},
    {"text": "a; b | c & d \\ é (1)", "font_size_mm": 7.25},
)


@pytest.mark.parametrize("fields", TEXTS)
def test_a_new_text_stands_where_it_was_shown(client, fields):
    at = {"x_mm": 31.5, "y_mm": 47.25}

    (shown,) = ok(client.post("/api/design/text/preview", json={**fields, **at}))["shapes"]
    assert elements(client) == {}
    placed = elements(client).get(draw(client, type="text", **fields, **at))
    placed = placed or next(iter(elements(client).values()))

    assert shown["id"] is None
    the_same(shown["path"], placed["path"])
    assert placed["bounds"][0] / UNITS_PER_MM == pytest.approx(shown["x_mm"], abs=0.01)
    assert placed["bounds"][1] / UNITS_PER_MM == pytest.approx(shown["y_mm"], abs=0.01)


@pytest.mark.parametrize(
    "change",
    (
        {"text": "Other"},
        {"font": FONT},
        {"font_size_mm": 21},
        {"spacing": 1.8, "align": "middle"},
        {"text": "All", "font_size_mm": 6, "align": "end"},
    ),
)
def test_a_changed_text_is_the_text_that_was_shown(client, change):
    text = draw(client, type="text", x_mm=40, y_mm=60, text="Hallo", font_size_mm=12)
    ok(client.post("/api/design/rotate", json={"ids": [text], "angle_deg": 25}))
    before = elements(client)

    body = {"id": text, **change}
    (shown,) = ok(client.post("/api/design/text/preview", json=body))["shapes"]
    assert elements(client) == before
    ok(client.patch(f"/api/design/elements/{text}/text", json=change))

    after = elements(client)[text]
    assert after["path"] != before[text]["path"]
    assert shown["id"] == text
    the_same(shown["path"], after["path"])


# ------------------------------------------------------------- the same refusals


@pytest.mark.parametrize(
    "route, body",
    (
        ("/api/design/corners", {"style": "wavy", "size_mm": 3}),
        ("/api/design/corners", {"style": "round", "size_mm": 0}),
        ("/api/design/corners", {"style": "chamfer", "size_mm": 500}),
        ("/api/design/corners", {"style": "chamfer", "size_mm": "wide"}),
        ("/api/design/offset", {"distance_mm": 0}),
        ("/api/design/offset", {"distance_mm": None}),
        ("/api/design/offset", {"distance_mm": -10}),
        ("/api/design/offset", {"distance_mm": -40}),
        ("/api/design/stencil", {"bridge_mm": 0.2}),
        ("/api/design/stencil", {"per_island": 0}),
        ("/api/design/stencil", {}),
    ),
)
def test_a_preview_refuses_what_the_edit_refuses(client, route, body):
    shape = rectangle(client)
    before = client.get("/api/design").json()
    for ids in ([shape], [], ["gone"]):
        shown = client.post(route, json={"ids": ids, **body, "preview": True})
        done = client.post(route, json={"ids": ids, **body})

        assert shown.status_code == done.status_code == 409
        assert shown.json() == done.json()
        for header in ("X-OpenKerf-Error", "X-OpenKerf-Error-Values"):
            assert shown.headers.get(header) == done.headers.get(header)
    assert client.get("/api/design").json() == before


@pytest.mark.parametrize("edit", ("round", "outwards"))
def test_a_locked_shape_refuses_the_picture_too(client, edit):
    shape = rectangle(client)
    ok(client.post("/api/design/lock", json={"ids": [shape], "locked": True}))
    route, body = EDITS[edit]

    shown = client.post(route, json={"ids": [shape], **body, "preview": True})
    done = client.post(route, json={"ids": [shape], **body})

    assert shown.status_code == done.status_code == 409
    assert shown.json() == done.json()


@pytest.mark.parametrize(
    "fields",
    (
        {"text": "  "},
        {"text": 'say "hi"'},
        {"text": "Hallo", "font_size_mm": 0},
        {"text": "Hallo", "spacing": -1},
        {"text": "{name#-1}"},
    ),
)
def test_a_text_that_cannot_be_placed_is_not_shown_either(client, fields):
    at = {"x_mm": 10, "y_mm": 10}
    shown = client.post("/api/design/text/preview", json={**fields, **at})
    done = client.post("/api/design/elements", json={"type": "text", **fields, **at})

    assert shown.status_code == done.status_code == 409
    assert shown.json() == done.json()
    assert shown.headers["X-OpenKerf-Error"] == done.headers["X-OpenKerf-Error"]


@pytest.mark.parametrize("fields", ({"text": " "}, {"align": "left"}, {"font_size_mm": -2}))
def test_a_change_a_text_does_not_take_changes_nothing(client, fields):
    """A refused alignment came after the typeface, which was then already another."""
    text = draw(client, type="text", x_mm=10, y_mm=30, text="Hallo")
    before = client.get("/api/design").json()
    change = {"font": FONT, **fields}

    shown = client.post("/api/design/text/preview", json={"id": text, **change})
    done = client.patch(f"/api/design/elements/{text}/text", json=change)

    assert shown.status_code == done.status_code == 409
    assert shown.json() == done.json()
    assert client.get("/api/design").json() == before


def test_a_shape_that_is_no_text_is_refused(client):
    shape = rectangle(client)
    answer = client.post("/api/design/text/preview", json={"id": shape, "text": "a"})
    assert answer.headers["X-OpenKerf-Error"] == "draw.notText"


# ------------------------------------------------------------- mixed selections


def test_what_cannot_change_is_named_and_the_rest_is_shown(kernel, client, tmp_path):
    """
    An open line, a circle, a picture and a point beside a rectangle.

    The picture used to be an error 500, and the circle refused the whole edit after the
    rectangle had been changed.
    """
    photo = tmp_path / "photo.png"
    Image.new("L", (60, 40), 90).save(photo)
    rect = rectangle(client)
    line = draw(client, type="line", x1_mm=10, y1_mm=60, x2_mm=60, y2_mm=60)
    circle = draw(client, type="circle", cx_mm=100, cy_mm=60, r_mm=10)
    point = draw(client, type="point", x_mm=150, y_mm=60)
    file = {"file": ("photo.png", photo.read_bytes(), "image/png")}
    ok(client.post("/api/job/load", files=file))
    image = next(key for key, one in elements(client).items() if one["image"])
    everything = [rect, line, circle, point, image]

    body = {"ids": everything, "style": "round", "size_mm": 3}
    shown = ok(client.post("/api/design/corners", json={**body, "preview": True}))
    assert [one["id"] for one in shown["shapes"]] == [rect]
    assert {one["id"] for one in shown["left_out"]} == {line, circle, point, image}
    assert {one["code"] for one in shown["left_out"]} == {"corners.none"}
    assert all(one["reason"] for one in shown["left_out"])

    body = {"ids": everything, "distance_mm": 2}
    aside = ok(client.post("/api/design/offset", json={**body, "preview": True}))
    assert {one["id"] for one in aside["left_out"]} == {point}
    assert aside["left_out"][0]["code"] == "draw.noOffset"
    assert len(aside["shapes"]) == 4

    before = elements(client)
    done = ok(client.post("/api/design/corners", json={**body, "style": "round", "size_mm": 3}))
    assert done["left_out"] == shown["left_out"]
    after = elements(client)
    assert [key for key in before if after[key] != before[key]] == [rect]


# --------------------------------------------------------------- nothing changes


def everything(server, client):
    """All of the work a preview could have touched."""
    kernel = server.kernel
    undo = kernel.elements.undo
    root = kernel.root
    root.setting(str, "last_font", "")
    words = kernel.elements.mywordlist
    return {
        "design": client.get("/api/design").json(),
        "undo": (undo._undo_index, len(undo._undo_stack)),
        "revision": server.document.revision,
        "changed": server.document.dirty,
        "work": server.document.work(),
        "saved": client.get("/api/projects").json(),
        "estimate": client.get("/api/job/estimate").json(),
        "layers": client.get("/api/job/layers").json(),
        "last_font": root.last_font,
        "selected": [n.id for n in kernel.elements.elems(emphasized=True)],
        "counters": {k: list(v) for k, v in words.content.items()},
        "file": server.drawing.export_svg().read_text(),
    }


@pytest.fixture
def looks(kernel, client):
    """One preview of each kind, with a value to turn."""
    rect = rectangle(client)
    path = add_path(kernel, ring(100))
    text = draw(client, type="text", x_mm=20, y_mm=120, text="Hallo", font_size_mm=12)
    kernel.elements.mywordlist.add("count", 5, 2)
    return (
        lambda n: ("/api/design/corners", {"ids": [rect, path], "size_mm": 1 + n / 10}),
        lambda n: (
            "/api/design/corners",
            {"ids": [rect, path], "style": "chamfer", "size_mm": 1 + n / 10},
        ),
        lambda n: ("/api/design/offset", {"ids": [rect, text], "distance_mm": 1 + n / 10}),
        lambda n: ("/api/design/stencil", {"ids": [path, text], "bridge_mm": 1 + n / 10}),
        lambda n: (
            "/api/design/text/preview",
            {"id": text, "text": "Hallo" + "o" * n, "font": FONT},
        ),
        lambda n: (
            "/api/design/text/preview",
            {"x_mm": 5, "y_mm": 5, "text": "{count}" + "o" * n, "font": FONT},
        ),
    )


def test_twenty_previews_change_nothing(server, client, looks, monkeypatch):
    ok(client.post("/api/projects/before"))
    # The clock of the estimate and the autosave of the drawing above have had their turn.
    time.sleep(0.3)
    before = everything(server, client)
    touched, told = [], []
    monkeypatch.setattr(server.document, "on_change", lambda: touched.append(1))
    monkeypatch.setattr(
        EventBridge, "publish_threadsafe", lambda _self, event: told.append(event)
    )

    for n in range(20):
        for look in looks:
            route, body = look(n)
            assert ok(client.post(route, json={**body, "preview": True}))["shapes"]

    assert touched == []
    assert [event for event in told if event.get("type") != "status"] == []
    assert everything(server, client) == before


def test_previews_leave_the_undo_step_alone(client, looks):
    """One undo after looking is the last thing done, and not something of the picture."""
    last = rectangle(client, 200, 100)
    before = set(elements(client))
    for look in looks:
        route, body = look(3)
        ok(client.post(route, json={**body, "preview": True}))

    ok(client.post("/api/design/undo"))

    assert len(elements(client)) == len(before) - 1
    assert last in before


def test_the_change_after_a_picture_is_one_undo_step(kernel, client):
    ids = the_shapes(kernel, client, "group")
    before = [one["path"] for one in elements(client).values()]
    for edit in ("round", "chamfer", "outwards"):
        route, body = EDITS[edit]
        ok(client.post(route, json={"ids": ids, **body, "preview": True}))
        ok(client.post(route, json={"ids": ids, **body}))
        assert [one["path"] for one in elements(client).values()] != before
        ok(client.post("/api/design/undo"))
        assert [one["path"] for one in elements(client).values()] == before
        ids = list(elements(client))


# ---------------------------------------------------------- beside everything else


def test_a_picture_waits_for_nobody_and_nobody_for_it(server, client):
    """
    Somebody saves or opens a project, which has the gate and the lock to itself.

    And the other way round: a picture that takes long holds up no edit and no save.
    """
    shape = rectangle(client)
    body = {"ids": [shape], "distance_mm": 2, "preview": True}
    gate = server.document.gate
    with server.document.lock:
        gate._alone = True
        try:
            start = time.monotonic()
            ok(client.post("/api/design/offset", json=body))
            assert time.monotonic() - start < 1
        finally:
            gate._alone = False

    inside, go_on = threading.Event(), threading.Event()
    real = server.drawing._plan_offset

    def slow(*args, **kwargs):
        inside.set()
        assert go_on.wait(10)
        return real(*args, **kwargs)

    server.drawing._plan_offset = slow
    answers = []
    looking = [
        threading.Thread(
            target=lambda: answers.append(client.post("/api/design/offset", json=body))
        )
        for _ in range(6)
    ]
    try:
        for one in looking:
            one.start()
        assert inside.wait(5)
        start = time.monotonic()
        rectangle(client, 100, 100)
        ok(client.post("/api/projects/meanwhile"))
        client.post("/api/machine/estop")
        assert client.get("/api/status").status_code == 200
        assert time.monotonic() - start < 3
    finally:
        go_on.set()
        for one in looking:
            one.join(10)
    assert [one.status_code for one in answers] == [200] * 6


def test_a_picture_nobody_waits_for_stops():
    """Typing asks for a picture per value, and only the last one is looked at."""
    import asyncio

    class Gone:
        asked = 0

        async def is_disconnected(self):
            self.asked += 1
            return self.asked > 1

    steps = []

    def forever(check):
        while True:
            check()
            steps.append(1)
            time.sleep(0.005)

    start = time.monotonic()
    with pytest.raises(NobodyWaits):
        asyncio.run(Looker().look(Gone(), forever))
    assert steps
    assert time.monotonic() - start < 2


def test_a_picture_gives_way_quickly_and_only_while_it_is_made():
    """
    With six heavy pictures waiting a Stop took 188 ms, 295 at most, against 4 ms alone.
    One at a time and in turns of 0.2 ms it takes 8, 41 at most.
    """
    import asyncio
    import sys

    class Here:
        async def is_disconnected(self):
            return False

    usual = sys.getswitchinterval()
    at_once, most, during = 0, 0, set()

    def calculate(check):
        nonlocal at_once, most
        at_once += 1
        most = max(most, at_once)
        during.add(round(sys.getswitchinterval(), 6))
        time.sleep(0.02)
        at_once -= 1

    async def six():
        looker = Looker()
        await asyncio.gather(*(looker.look(Here(), calculate) for _ in range(6)))

    asyncio.run(six())
    assert most == 1
    assert during == {0.0002}
    assert sys.getswitchinterval() == pytest.approx(usual)


def test_a_text_drawn_beside_a_picture_keeps_all_its_letters(server, client):
    """
    A font object of the engine holds state while it draws, so two at once spoil each other.

    With the engine's own objects for the picture, the text on the bed lost letters.
    """
    registry = server.kernel.root.fonts
    used = []
    real = type(registry).cached_fontclass
    draw(client, type="text", x_mm=10, y_mm=10, text="Hallo", font=FONT)
    path = registry.full_name(FONT)

    server.drawing._looking_fonts.draw(
        registry, lambda fonts: used.append(fonts.cached_fontclass(path))
    )

    assert used[0] is not None
    assert used[0] is not real(registry, path)


# ---------------------------------------------------------------- the lines drawn


def test_a_rectangle_moves_its_sides_exactly(client):
    shape = rectangle(client)
    for distance, box in ((3, (7, 7, 53, 33)), (-3, (13, 13, 47, 27))):
        made = ok(client.post("/api/design/offset", json={"ids": [shape], "distance_mm": distance}))
        found = elements(client)[made["ids"][0]]["bounds"]
        assert [value / UNITS_PER_MM for value in found] == pytest.approx(box, abs=1e-6)


@pytest.mark.parametrize(
    "turn, distance", (("rotate(0)", 2), ("rotate(30)", 2), ("scale(-1,1)", -2))
)
def test_the_exact_outline_lies_on_that_of_the_engine(turn, distance):
    """
    In the cases where the engine leaves the corners whole.

    The other way round it cuts a piece off the corner the contour starts in.
    """
    from meerk40t.core.elements.offset_mk import path_offset
    from meerk40t.svgelements import Matrix

    mm = UNITS_PER_MM
    for shape in (
        Geomstr.rect(10 * mm, 10 * mm, 40 * mm, 20 * mm),
        Geomstr.rect(10 * mm, 10 * mm, 40 * mm, 20 * mm, rx=4 * mm, ry=4 * mm),
        Geomstr.circle(20 * mm, 50 * mm, 50 * mm),
    ):
        shape.transform(Matrix(turn))
        assert offsetting._bulging(shape)
        ours = offsetting.offset_geometry(shape, distance * mm).as_path().d()
        engine = path_offset(abs(shape.as_path()), distance * mm, interpolation=500)
        the_same(ours, Geomstr.svg(engine).as_path().d())


@pytest.mark.parametrize(
    "d",
    (
        "M0,0 L9000,0 L9000,9000 L4500,3000 L0,9000 Z",  # A hollow.
        "M0,0 L9000,0 L9000,9000",  # Open.
        "M0,0 L20000,0 L20000,300 Z",  # A corner the engine cuts off.
        "M0,-9000 L5290,7281 L-8560,-2781 L8560,-2781 L-5290,7281 Z",  # Crosses itself.
        "M0,0 L9000,0 L9000,9000 Z M2000,1000 L3000,1000 L3000,2000 Z",  # A hole.
    ),
)
def test_what_does_not_bulge_everywhere_is_for_the_engine(d):
    assert offsetting._bulging(Geomstr.svg(d)) is None


@pytest.mark.parametrize("distance", (1, -1))
@pytest.mark.parametrize("turned", (False, True))
def test_a_hole_gets_smaller_where_the_shape_gets_bigger(client, kernel, distance, turned):
    """As the engine does it, 0.2 ms instead of 55 to 172 for this ring; drawn either way round."""
    from meerk40t.core.elements.offset_mk import path_offset

    mm = UNITS_PER_MM
    inner = [(10, 10), (30, 10), (30, 30), (10, 30), (10, 10)]
    lines = ([(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)], inner[::-1] if turned else inner)
    ring = Geomstr.svg(
        " ".join("M" + " L".join(f"{x * mm},{y * mm}" for x, y in line) for line in lines)
    )

    ours = offsetting.offset_geometry(ring, distance * mm)
    engine = Geomstr.svg(path_offset(abs(ring.as_path()), distance * mm, interpolation=500))

    boxes = [
        [[value / mm for value in one.bbox()] for one in offsetting._contours(made)]
        for made in (ours, engine)
    ]
    d = distance
    assert boxes[0] == [
        pytest.approx([-d, -d, 40 + d, 40 + d]), pytest.approx([10 + d, 10 + d, 30 - d, 30 - d])
    ]
    assert boxes[1] == [pytest.approx(box, abs=0.01) for box in boxes[0]]


def test_a_hole_that_closes_is_gone(kernel):
    mm = UNITS_PER_MM
    ring_ = Geomstr.svg(ring(0))
    assert len(offsetting._contours(ring_)) == 2
    (left,) = offsetting._contours(offsetting.offset_geometry(ring_, 11 * mm))
    assert left.bbox()[0] / mm == pytest.approx(-11)
    assert offsetting.offset_geometry(Geomstr.rect(0, 0, 40 * mm, 9 * mm), -5 * mm) is None


def test_a_ring_from_a_file_can_be_a_stencil(client):
    """
    One path with a hole in it, as every drawing program writes it.

    It was refused as an open line: the contours of a path from a file follow each other
    without the marker that the engine's fonts put between them.
    """
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" '
        'viewBox="0 0 100 100"><path stroke="red" fill="none" '
        'd="M10,10 L50,10 L50,50 L10,50 Z M20,20 L40,20 L40,40 L20,40 Z"/></svg>'
    )
    file = {"file": ("ring.svg", svg.encode(), "image/svg+xml")}
    ok(client.post("/api/job/load", files=file))
    (shape,) = elements(client)

    answer = ok(
        client.post("/api/design/stencil", json={"ids": [shape], "bridge_mm": 2, "per_island": 2})
    )

    assert (answer["islands"], answer["bridges"], answer["unbridged"]) == (1, 2, 0)


def test_the_picture_of_a_curve_is_light_and_still_right(client):
    """The engine's outline of an ellipse is 180 kB of text; ours is 10, and 6 on the bed."""
    shape = draw(client, type="ellipse", cx_mm=60, cy_mm=60, rx_mm=30, ry_mm=12)
    body = {"ids": [shape], "distance_mm": 2}
    (shown,) = ok(client.post("/api/design/offset", json={**body, "preview": True}))["shapes"]
    made = ok(client.post("/api/design/offset", json=body))["ids"][0]
    made = elements(client)[made]

    assert len(shown["path"]) < 8000 < len(made["path"])
    the_same(shown["path"], made["path"])


def test_an_empty_line_is_no_picture():
    assert picture([("a", Geomstr())]) == []


# ------------------------------------------------- outlines with corners inwards, and holes


def polygon(*contours):
    """A geometry of closed polygons, in millimetres."""
    made = Geomstr()
    for points in contours:
        if made.index:
            made.end()
        for (a, b), (c, d) in zip(points, [*points[1:], points[0]]):
            made.line(complex(a, b) * UNITS_PER_MM, complex(c, d) * UNITS_PER_MM)
    return made


def corners_of(geometry):
    return [
        sorted(
            (round(point.real / UNITS_PER_MM, 3), round(point.imag / UNITS_PER_MM, 3))
            for point in one.segments[: one.index, 0]
        )
        for one in offsetting._contours(geometry)
    ]


L = [(10, 10), (50, 10), (50, 25), (25, 25), (25, 50), (10, 50)]
NOTCH = [(0, 0), (40, 0), (40, 30), (22, 30), (22, 10), (18, 10), (18, 30), (0, 30)]
#: Two blocks of 20 mm with a bar of 2 mm between them.
BAR = [(0, 0), (20, 0), (20, 9), (30, 9), (30, 0), (50, 0)]
BAR += [(50, 20), (30, 20), (30, 11), (20, 11), (20, 20), (0, 20)]


@pytest.mark.parametrize("distance", (0.05, 0.1, 0.5, 2, -0.05, -0.1, -0.5, -2))
@pytest.mark.parametrize("turned", (False, True))
def test_an_l_shape_moves_all_its_sides(distance, turned):
    """0.3 ms, where the engine took 20 to 140."""
    d = distance
    made = offsetting.offset_geometry(polygon(L[::-1] if turned else L), d * UNITS_PER_MM)
    around = [(10 - d, 10 - d), (50 + d, 10 - d), (50 + d, 25 + d)]
    around += [(25 + d, 25 + d), (25 + d, 50 + d), (10 - d, 50 + d)]
    (found,) = corners_of(made)
    assert len(found) == 6
    for one, other in zip(found, sorted((round(x, 3), round(y, 3)) for x, y in around)):
        assert one == pytest.approx(other, abs=0.0011)


def test_a_notch_narrower_than_twice_the_distance_closes():
    """One of exactly twice the distance too, without a line left in it."""
    for distance in (2, 2.5):
        made = offsetting.offset_geometry(polygon(NOTCH), distance * UNITS_PER_MM)
        d = distance
        assert corners_of(made) == [
            pytest.approx([(-d, -d), (-d, 30 + d), (40 + d, -d), (40 + d, 30 + d)], abs=0.001)
        ]
    (open_,) = corners_of(offsetting.offset_geometry(polygon(NOTCH), 1.9 * UNITS_PER_MM))
    assert len(open_) == 8


def test_a_narrow_part_goes_and_leaves_two_shapes():
    made = offsetting.offset_geometry(polygon(BAR), -1 * UNITS_PER_MM)
    assert sorted(map(len, corners_of(made))) == [4, 4]
    assert [round(value / UNITS_PER_MM, 3) for value in made.bbox()] == [1, 1, 49, 19]


def turned_by(geometry, degrees):
    from meerk40t.svgelements import Matrix

    geometry.transform(Matrix(f"rotate({degrees})"))
    return geometry


def test_past_the_middle_nothing_is_left():
    """Turned, or in a ring, it came out inside out and could be burned."""
    mm = UNITS_PER_MM
    for degrees in (0, 30, 45):
        rect = turned_by(polygon([(0, 0), (80, 0), (80, 50), (0, 50)]), degrees)
        assert offsetting.offset_geometry(rect, -24 * mm) is not None
        assert offsetting.offset_geometry(rect, -25 * mm) is None
        assert offsetting.offset_geometry(rect, -26 * mm) is None
    ring_ = Geomstr.circle(20 * mm, 0, 0)
    ring_.end()
    ring_.append(Geomstr.circle(15 * mm, 0, 0), end=False)
    assert len(offsetting._contours(offsetting.offset_geometry(ring_, -2 * mm))) == 2
    assert offsetting.offset_geometry(ring_, -2.6 * mm) is None


def test_two_parts_that_grow_into_each_other_become_one():
    pair = polygon(
        [(0, 0), (20, 0), (20, 20), (0, 20)], [(22, 0), (42, 0), (42, 20), (22, 20)]
    )
    assert len(corners_of(offsetting.offset_geometry(pair, 0.5 * UNITS_PER_MM))) == 2
    (one,) = corners_of(offsetting.offset_geometry(pair, 2 * UNITS_PER_MM))
    assert one == pytest.approx([(-2, -2), (-2, 22), (44, -2), (44, 22)], abs=0.001)


def test_two_parts_that_lie_across_each_other_are_one_shape():
    pair = polygon(
        [(10, 10), (40, 10), (40, 40), (10, 40)], [(25, 25), (55, 25), (55, 55), (25, 55)]
    )
    for d in (2, -2):
        (one,) = corners_of(offsetting.offset_geometry(pair, d * UNITS_PER_MM))
        around = [(10 - d, 10 - d), (40 + d, 10 - d), (40 + d, 25 - d), (55 + d, 25 - d)]
        around += [(55 + d, 55 + d), (25 - d, 55 + d), (25 - d, 40 + d), (10 - d, 40 + d)]
        assert len(one) == 8
        for here, there in zip(one, sorted(around)):
            assert here == pytest.approx(there, abs=0.0011)


def test_a_corner_too_sharp_for_a_mitre_keeps_its_distance():
    """The engine cut this one 1.8 mm short of the 2 mm that was asked for."""
    points = [(10, 10), (70, 10), (70, 20)]
    made = offsetting.offset_geometry(polygon(points), 2 * UNITS_PER_MM)
    for x, y in corners_of(made)[0]:
        for (a, b), (c, d) in zip(points, [*points[1:], points[0]]):
            along = complex(c - a, d - b)
            there = complex(x - a, y - b)
            t = min(1, max(0, (there * along.conjugate()).real / abs(along) ** 2))
            assert abs(there - t * along) > 1.998


# ------------------------------------------------- a radius that fits, and stretched arcs


def box(kernel, shape):
    bounds = kernel.elements.find_node(shape).as_geometry().bbox()
    return [round(float(value) / UNITS_PER_MM, 2) for value in bounds]


@pytest.mark.parametrize("preview", (True, False))
@pytest.mark.parametrize(
    "size, radius, largest", (((80, 50), 26, 25), ((80, 50), 600, 25), ((40, 20), 30, 10))
)
def test_a_radius_that_does_not_fit_is_refused(kernel, client, size, radius, largest, preview):
    """On 80 x 50 mm a radius of 60 mm gave a bow tie of 80 x 70 mm, and it burned."""
    shape = rectangle(client, width=size[0], height=size[1])
    body = {"ids": [shape], "style": "round", "size_mm": radius, "preview": preview}

    answer = client.post("/api/design/corners", json=body)

    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "draw.radiusTooBig"
    assert f"at most {largest} mm" in answer.json()["detail"]
    assert kernel.elements.find_node(shape).rx in (0, None)
    ok(client.post("/api/design/corners", json={**body, "size_mm": largest}))
    assert box(kernel, shape) == [10, 10, 10 + size[0], 10 + size[1]]


def test_of_several_rectangles_those_it_fits_on_change(client):
    large, small = rectangle(client, height=30), rectangle(client, x=60, width=8)
    body = {"ids": [large, small], "style": "round", "size_mm": 5}

    answer = ok(client.post("/api/design/corners", json=body))

    assert answer["rounded"] == [large]
    (left,) = answer["left_out"]
    assert (left["id"], left["code"], left["values"]["max"]) == (small, "draw.radiusTooBig", 4)

    body["size_mm"] = 100
    answer = client.post("/api/design/corners", json=body)
    assert "at most 4 mm" in answer.json()["detail"]


def test_corners_on_a_stretched_rectangle_are_round(kernel, client):
    """They were 20 mm long and 10 high, and stuck out 0.4 mm."""
    import math

    shape = rectangle(client, width=80, height=50)
    stretch = {"ids": [shape], "x_mm": 10, "y_mm": 10, "width_mm": 160, "height_mm": 50}
    ok(client.post("/api/design/resize", json=stretch))
    ok(
        client.post(
            "/api/design/corners", json={"ids": [shape], "style": "round", "size_mm": 10}
        )
    )
    length = kernel.elements.find_node(shape).as_geometry().length() / UNITS_PER_MM
    assert float(length) == pytest.approx(2 * 140 + 2 * 30 + 20 * math.pi, abs=0.01)
    assert box(kernel, shape) == [10, 10, 170, 60]


@pytest.mark.parametrize("kind", ("rectangle", "path"))
def test_stretched_round_corners_stay_in_their_box_and_in_the_file(kernel, client, kind):
    """A path of 80 x 70 mm with corners of 22 mm became 160 x 71.75 mm, and moved on opening."""
    if kind == "rectangle":
        shape = rectangle(client, width=80, height=70)
    else:
        d = "M{0},{0} L{1},{0} L{1},{2} L{0},{2} Z"
        d = d.format(10 * UNITS_PER_MM, 90 * UNITS_PER_MM, 80 * UNITS_PER_MM)
        shape = add_path(kernel, d)
    body = {"ids": [shape], "style": "round", "size_mm": 22}
    ok(client.post("/api/design/corners", json=body))
    stretch = {"ids": [shape], "x_mm": 10, "y_mm": 10, "width_mm": 160, "height_mm": 70}
    ok(client.post("/api/design/resize", json=stretch))
    assert box(kernel, shape) == [10, 10, 170, 80]
    before = kernel.elements.find_node(shape).as_geometry().as_path().d()

    ok(client.post("/api/projects/stretched"))
    ok(client.post("/api/project/new"))
    ok(client.post("/api/projects/stretched/open"))

    (again,) = kernel.elements.elems()
    assert [round(float(v) / UNITS_PER_MM, 2) for v in again.as_geometry().bbox()] == [
        10, 10, 170, 80,
    ]
    assert furthest(before, again.as_geometry().as_path().d()) < 0.005


def test_a_radius_from_a_file_is_held_to_the_rectangle(client, kernel):
    """`rx="60"` on 80 x 50 mm stuck out 0.53 mm at the top and at the bottom."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="200mm" '
        'viewBox="0 0 200 200"><rect x="50" y="50" width="80" height="50" rx="60" '
        'stroke="#ff0000" fill="none"/></svg>'
    )
    file = {"file": ("r.svg", svg.encode(), "image/svg+xml")}
    ok(client.post("/api/job/load", files=file))
    (shape,) = elements(client)
    assert box(kernel, shape) == [50, 50, 130, 100]


@pytest.mark.parametrize("through", (0.5, 0.15))
def test_a_resized_arc_lands_in_the_box_that_was_asked(kernel, client, through):
    """
    The engine left the furthest point of some arcs out of their box: of 150 random arcs up to
    2.1 mm, and 9.9 mm when the point in between was not the middle one. A stretch goes by the
    box, so the arc landed as far beside its place, 4.4 mm at 100 x 70 mm.
    """
    import cmath

    import numpy as np
    from meerk40t.core.geomstr import Geomstr

    for turn, sweep in ((0.3, 1.0), (1.2, 2.5), (4, -3.5), (2, 5.5), (5.9, -0.8)):
        spots = 100 + 100j + 30 * np.exp(1j * (turn + sweep * np.linspace(0, 1, 4001)))
        left, top = spots.real.min(), spots.imag.min()
        wide, high = np.ptp(spots.real), np.ptp(spots.imag)
        arc = Geomstr()
        ends = (100 + 100j + 30 * cmath.exp(1j * (turn + sweep * t)) for t in (0, through, 1))
        arc.arc(*(one * UNITS_PER_MM for one in ends))
        true = [left, top, left + wide, top + high]
        assert [v / UNITS_PER_MM for v in arc.bbox()] == pytest.approx(true, abs=1e-4)

        node = kernel.elements.elem_branch.add(type="elem path", geometry=arc)
        kernel.elements.validate_ids()
        box_mm = {"x_mm": 10, "y_mm": 10, "width_mm": 100, "height_mm": 70}
        ok(client.post("/api/design/resize", json={"ids": [node.id], **box_mm}))

        asked = 10 + (spots.real - left) / wide * 100 + 1j * (10 + (spots.imag - top) / high * 70)
        made = node.as_geometry()
        there = [
            complex(made.position(k, t)) / UNITS_PER_MM
            for k in range(made.index)
            for t in (0.0, 0.25, 0.5, 0.75)
        ]
        assert max(np.abs(asked - one).min() for one in there) < 0.05
        ok(client.post("/api/design/elements/delete", json={"ids": [node.id]}))


def on_the_curve(geometry):
    """Left, top, right and bottom in millimetres, from 2001 places on each curve."""
    import numpy as np
    from meerk40t.core.geomstr import TYPE_ARC, TYPE_LINE

    t, spots = np.linspace(0, 1, 2001), []
    for a, b, kind, c, d in geometry.segments[: geometry.index]:
        if int(kind.real) == TYPE_ARC:
            middle = offsetting._centre(a, b, d)
            sweep = np.angle((b - middle) / (a - middle)) + np.angle((d - middle) / (b - middle))
            spots.append(middle + (a - middle) * np.exp(1j * sweep * t))
        elif int(kind.real) == TYPE_LINE:
            spots.append(np.array([a, d]))
        else:
            spots.append((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t**3 * d)
    spots = np.concatenate(spots) / UNITS_PER_MM
    return [spots.real.min(), spots.imag.min(), spots.real.max(), spots.imag.max()]


@pytest.mark.parametrize("many", (1, 60))
def test_the_box_of_a_curve_goes_round_the_curve(many):
    """
    `_cubic_local_extremes` missed the top of a cubic that is nearly symmetric, and it has a
    second form for more than 45 segments.
    """
    import numpy as np

    chance = np.random.default_rng(4)
    for turn in range(200):
        made = Geomstr()
        for _ in range(many):
            a, b, c, d = (complex(*chance.uniform(0, 100, 2)) * UNITS_PER_MM for _ in range(4))
            if turn % 2:
                # A rounding error beside symmetric: the one that went wrong.
                d = complex(d.real, a.imag)
                c = complex(d.real, b.imag * (1 + chance.uniform(-1, 1) * 1e-15))
            made.cubic(a, b, c, d)
        assert [v / UNITS_PER_MM for v in made.bbox()] == pytest.approx(
            on_the_curve(made), abs=1e-4
        )


def test_the_box_of_a_nearly_straight_quad():
    for bend in (0, 1e-12, 1e-6, 1, 1e5):
        made = Geomstr()
        made.quad(0j, 5e5 + 1j * bend, 1e6 + 0j)
        assert made.bbox() == pytest.approx((0, 0, 1e6, bend / 2))
        assert made.length() == pytest.approx(1e6, rel=0.01)


SHAPES = {
    "arch": '<path d="M50,80 V50 A20,20 0 0 1 90,50 V80 z"/>',
    "slot": '<path d="M20,20 h30 a5,5 0 0 1 0,10 h-30 a5,5 0 0 1 0,-10 z"/>',
    "half circle": '<path d="M50,50 A20,20 0 0 0 90,50"/>',
    "wave": '<path d="M20,20 C40,0 60,60 90,20"/>',
    "turned": '<rect x="20" y="20" width="60" height="30" rx="6" transform="rotate(25 50 35)"/>',
}


def imported(client, body):
    drawn = body.replace("/>", ' stroke="#ff0000" fill="none"/>')
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="200mm" '
        f'viewBox="0 0 200 200">{drawn}</svg>'
    )
    ok(client.post("/api/job/load", files={"file": ("s.svg", svg.encode(), "image/svg+xml")}))
    return list(elements(client))[-1]


@pytest.mark.parametrize("name", SHAPES)
def test_an_imported_shape_gets_the_size_that_was_asked(kernel, client, name):
    """
    An arch asked at 40 mm high came out at 40.8, a slot asked 40 mm wide at 40.5 and a half
    circle at 42.1. The turned rectangle had the box round its box, 2 mm too much on each side.
    """
    shape = imported(client, SHAPES[name])
    node = kernel.elements.find_node(shape)
    assert [v / UNITS_PER_MM for v in node.bounds] == pytest.approx(
        on_the_curve(node.as_geometry()), abs=1e-3
    )
    size = {"x_mm": 30, "y_mm": 40, "width_mm": 40, "height_mm": 40}
    ok(client.post("/api/design/resize", json={"ids": [shape], **size}))
    assert on_the_curve(node.as_geometry()) == pytest.approx([30, 40, 70, 80], abs=2e-3)


def test_a_slot_is_aligned_by_its_furthest_point(kernel, client):
    """0.24 mm beside it, for a slot of 40 mm."""
    slot, square = imported(client, SHAPES["slot"]), rectangle(client, 100, 100, 40, 40)
    ok(client.post("/api/design/align", json={"ids": [slot, square], "mode": "left"}))
    assert box(kernel, square)[0] == box(kernel, slot)[0] == 15


def test_the_top_of_an_arch_above_the_bed_is_seen(kernel, client):
    """The box ended 1 mm under the top, so 0.8 mm above the bed went unnoticed."""
    shape = imported(client, SHAPES["arch"])
    outside = lambda: client.get("/api/job/layers").json()["bounds"]["outside_bed"]  # noqa: E731
    ok(client.post("/api/design/move", json={"ids": [shape], "dx_mm": 0, "dy_mm": -29.9}))
    assert outside() == 0
    ok(client.post("/api/design/move", json={"ids": [shape], "dx_mm": 0, "dy_mm": -0.9}))
    assert outside() == 1


def test_a_box_written_in_an_older_file_is_measured_again(kernel, client):
    shape = imported(client, SHAPES["arch"])
    text = client.get("/api/design/export.svg").text
    assert ' bounds="' in text
    old = re.sub(r' (paint_)?bounds="[^"]*"', r' \1bounds="0, 0, 1000, 1000"', text)
    ok(client.post("/api/design/elements/delete", json={"ids": [shape]}))
    ok(client.post("/api/job/load", files={"file": ("o.svg", old.encode(), "image/svg+xml")}))
    (shape,) = elements(client)
    assert box(kernel, shape) == [50, 30, 90, 80]
