"""
A layer that burns is on the list, also when it only burns a hatch or a wobble.

A hatch is a node of its own that holds the shape, and the engine puts *that* in a layer:
the first line layer it likes, at 20 mm/s and 100 %. When the shape itself was in another
layer, that one held no shape of its own and was left out of the list as an unused default.
Measured on a rectangle of 40 x 20 mm in an area layer: 40.0 s of burning at full power, in
`/api/job/layers` and not in `/api/design`, so there was nothing to turn down.

A wobble takes the place of the line it is drawn along: that shape burns in the layer of the
wobble and in no other. The engine says so by hiding the shape, and a hidden shape was lost
in a file and burned twice after opening it; see `effects.py`.
"""

import re

import numpy as np
import pytest
from fastapi.testclient import TestClient
from meerk40t.core.geomstr import Geomstr

from openkerf_api.server import ApiServer

EFFECTS = ("hatch", "wobble")


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "e.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def design(client):
    return client.get("/api/design").json()


def layers(client):
    return {op["id"]: op for op in design(client)["operations"]}


def job(client):
    return {op["id"]: op for op in client.get("/api/job/layers").json()["layers"]}


def seconds(client):
    return client.get("/api/job/estimate").json()["seconds"]


def ok(answer):
    assert answer.status_code < 300, answer.text
    return answer.json()


def rectangle(client, x=10):
    body = {"type": "rect", "x_mm": x, "y_mm": 10, "width_mm": 40, "height_mm": 20}
    return ok(client.post("/api/design/elements", json=body))["ids"][0]


def in_a_layer(client, ids, kind, **values):
    made = ok(client.post("/api/design/operations", json={"type": kind, **values}))["id"]
    ok(client.post("/api/design/single-layer", json={"ids": ids, "operation_id": made}))
    return made


def in_no_layer(client, ids):
    for layer in list(layers(client).values()):
        inside = [one for one in ids if one in layer["element_ids"]]
        if inside:
            body = {"ids": inside, "operation_id": layer["id"]}
            ok(client.post("/api/design/unassign", json=body))


def add(client, ids, effect):
    ok(client.post("/api/design/effect", json={"ids": ids, "effect": effect}))


def the_other(client, *known):
    """The one layer that burns and is none of these."""
    burning = [one for one in job(client) if one not in known]
    assert len(burning) == 1, burning
    return burning[0]


@pytest.mark.parametrize("effect", EFFECTS)
@pytest.mark.parametrize("where", ["raster", "engrave", "cut", "none"])
def test_every_layer_that_burns_is_on_the_list(client, effect, where):
    shape = rectangle(client)
    if where == "none":
        in_no_layer(client, [shape])
        assert layers(client) == {}
    else:
        in_a_layer(client, [shape], where, speed=100, power_percent=30)
    add(client, [shape], effect)

    # A wobble leaves the layer somebody made behind, empty.
    listed = {key: one for key, one in layers(client).items() if one["element_ids"]}
    burning = job(client)
    assert set(burning) == set(listed)
    for one, layer in listed.items():
        assert layer["element_ids"] == [shape]
        assert burning[one]["elements"] == 1
    # The layer the shape is in itself stays the first; a wobble takes its place.
    (element,) = design(client)["elements"]
    assert set(element["operation_ids"]) == set(listed)
    assert len(listed) == (2 if effect == "hatch" and where != "none" else 1)
    assert listed[element["operation_id"]]["speed"] == 100


@pytest.mark.parametrize("effect", EFFECTS)
def test_that_layer_can_be_turned_down_switched_off_and_removed(client, effect):
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    quiet = seconds(client)
    add(client, [shape], effect)
    layer = the_other(client, own)
    ok(client.patch(f"/api/design/operations/{layer}", json={"speed": 20}))
    slow = seconds(client)
    assert slow >= 40
    # What the layer of the shape burns beside it: a wobble has taken the shape out.
    rest, beside = ({own}, quiet) if effect == "hatch" else (set(), 0)

    change = {"speed": 200, "power_percent": 10}
    ok(client.patch(f"/api/design/operations/{layer}", json=change))
    assert layers(client)[layer]["speed"] == 200
    assert layers(client)[layer]["power"] == 100
    assert job(client)[layer]["power_percent"] == 10
    assert seconds(client) < slow - 20

    ok(client.patch(f"/api/design/operations/{layer}", json={"output": False}))
    assert layers(client)[layer]["output"] is False
    assert set(job(client)) == rest
    assert (seconds(client) or 0) == beside

    ok(client.delete(f"/api/design/operations/{layer}"))
    assert layer not in layers(client)
    assert set(job(client)) == rest
    assert (seconds(client) or 0) == beside


@pytest.mark.parametrize("effect", EFFECTS)
def test_undo_and_redo_take_the_layer_along(client, effect):
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    quiet = seconds(client)
    add(client, [shape], effect)

    ok(client.post("/api/design/undo"))
    assert len(layers(client)) == len(job(client)) == 1
    assert seconds(client) == quiet

    ok(client.post("/api/design/redo"))
    assert set(job(client)) == {k for k, v in layers(client).items() if v["element_ids"]}
    assert len(job(client)) == (2 if effect == "hatch" else 1)
    assert (own in job(client)) == (effect == "hatch")


@pytest.mark.parametrize("effect", EFFECTS)
def test_saving_and_opening_keep_it_on_the_list(client, effect):
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    add(client, [shape], effect)
    before = seconds(client)

    ok(client.post("/api/projects/hatch"))
    ok(client.post("/api/project/new"))
    assert layers(client) == {}
    ok(client.post("/api/projects/hatch/open"))

    assert len(job(client)) == (2 if effect == "hatch" else 1)
    assert set(job(client)) == {k for k, v in layers(client).items() if v["element_ids"]}
    assert seconds(client) == pytest.approx(before, abs=0.5)


def test_the_unused_layers_of_the_engine_stay_hidden(kernel, client):
    """Only what burns or what you made yourself is shown."""
    kernel.elements.load_default(performclassify=False)
    assert len([op for op in kernel.elements.ops() if not op.children]) > 3
    assert layers(client) == {}

    shape = rectangle(client)
    in_a_layer(client, [shape], "raster")
    add(client, [shape], "hatch")
    assert len(layers(client)) == 2


def test_a_hatch_whose_shape_is_gone_shows_no_layer(client):
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "raster")
    add(client, [shape], "hatch")
    layer = the_other(client, own)

    ok(client.post("/api/design/elements/delete", json={"ids": [shape]}))

    assert layer not in layers(client)
    assert job(client) == {}


def test_clearing_up_empty_layers_leaves_the_one_with_the_hatch(client):
    """It was counted as empty: the hatch silently stopped burning."""
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "raster")
    add(client, [shape], "hatch")
    layer = the_other(client, own)

    ok(client.post("/api/design/operations/prune"))

    assert set(job(client)) == {own, layer}


def test_splitting_another_path_leaves_the_hatch_in_its_layer(kernel, client):
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "raster")
    add(client, [shape], "hatch")
    layer = the_other(client, own)
    path = kernel.elements.elem_branch.add(
        type="elem path",
        geometry=Geomstr.svg("M0,0 L5000,0 L5000,5000 Z M9000,0 L14000,0 L14000,5000 Z"),
    )
    kernel.elements.validate_ids()

    assert ok(client.post("/api/design/split", json={"ids": [path.id]}))["count"] == 2

    assert shape in layers(client)[layer]["element_ids"]


@pytest.mark.parametrize("effect", EFFECTS)
def test_a_shape_moved_to_one_layer_burns_in_no_other(client, effect):
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster")
    add(client, [shape], effect)

    target = in_a_layer(client, [shape], "cut")

    assert set(job(client)) == {target}
    assert design(client)["elements"][0]["operation_ids"] == [target]


def test_a_colour_takes_the_hatch_along(client):
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster")
    add(client, [shape], "hatch")

    ok(client.post("/api/design/palette", json={"ids": [shape], "color": "#8E4EC6"}))

    assert len(job(client)) == 1
    assert seconds(client) > 5


def test_taking_the_shape_out_of_that_layer_takes_the_hatch_out(client):
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "raster")
    add(client, [shape], "hatch")
    layer = the_other(client, own)

    body = {"ids": [shape], "operation_id": layer}
    assert ok(client.post("/api/design/unassign", json=body))["removed"] == 1

    assert set(job(client)) == {own}


def test_half_a_hatch_does_not_leave_a_layer(client):
    """The hatch burns all its shapes or none, so "done" would be untrue."""
    first, second = rectangle(client), rectangle(client, x=80)
    own = in_a_layer(client, [first, second], "raster")
    add(client, [first, second], "hatch")
    layer = the_other(client, own)
    before = layers(client)

    answer = client.post(
        "/api/design/unassign", json={"ids": [first], "operation_id": layer}
    )

    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "layer.sharedEffect"
    assert layers(client) == before


@pytest.mark.parametrize("kind", ["raster", "dots", "image"])
def test_a_layer_with_a_hatch_stays_a_line_layer(client, kind):
    """The engine takes the hatch into an area layer without a word and burns nothing of it."""
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "raster")
    add(client, [shape], "hatch")
    layer = the_other(client, own)

    answer = client.post(f"/api/design/operations/{layer}/type", json={"type": kind})
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "layer.effectNeedsLines"

    answer = client.post(f"/api/design/operations/{layer}/merge-into/{own}")
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "layer.effectNeedsLines"
    assert layer in job(client)

    fresh = ok(client.post(f"/api/design/operations/{layer}/type", json={"type": "cut"}))
    assert job(client)[fresh["id"]]["type"] == "op cut"


def test_a_shape_in_a_wobble_is_not_hidden(client):
    """The engine marks it hidden and burns it: it was gone from the bed and the outline."""
    shape = rectangle(client)
    add(client, [shape], "wobble")

    assert design(client)["elements"][0]["hidden"] is False


def test_a_wobbled_shape_off_the_bed_is_reported(client):
    body = {"type": "rect", "x_mm": -20, "y_mm": 10, "width_mm": 40, "height_mm": 20}
    shape = ok(client.post("/api/design/elements", json=body))["ids"][0]
    before = client.get("/api/job/layers").json()["bounds"]
    add(client, [shape], "wobble")

    assert client.get("/api/job/layers").json()["bounds"] == before


def test_what_the_reader_hid_stays_hidden_in_the_file(kernel, client):
    seen, unseen = rectangle(client), rectangle(client, x=80)
    add(client, [seen], "wobble")
    kernel.elements.find_node(unseen).hidden = True

    text = client.get("/api/design/export.svg").text

    assert text.count('visibility="hidden"') == 1
    assert {one["id"]: one["hidden"] for one in design(client)["elements"]} == {
        seen: False,
        unseen: True,
    }


# ------------------------------------------------- its own colour and its own name


def import_line(client, colour, x=60):
    """A triangle from a file, in one colour."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="200mm" '
        f'viewBox="0 0 200 200"><path d="M{x},60 L{x + 30},60 L{x + 30},90 Z" '
        f'stroke="{colour}" fill="none"/></svg>'
    )
    before = {one["id"] for one in design(client)["elements"]}
    file = {"file": ("line.svg", svg.encode(), "image/svg+xml")}
    ok(client.post("/api/job/load", files=file))
    (fresh,) = [one for one in design(client)["elements"] if one["id"] not in before]
    return fresh


def effect_on(client, shape, effect):
    before = set(layers(client))
    ok(client.post("/api/design/effect", json={"ids": [shape], "effect": effect}))
    fresh = [layer for key, layer in layers(client).items() if key not in before]
    return fresh[0] if fresh else None


@pytest.mark.parametrize("effect", EFFECTS)
def test_the_layer_of_an_effect_has_its_own_colour_and_name(kernel, client, effect):
    """It was the engine's spare layer: blue or transparent, and called "Engrave"."""
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)

    layer = effect_on(client, shape, effect)

    assert layer["label"] == effect.capitalize()
    assert job(client)[layer["id"]]["label"] == effect.capitalize()
    assert (layer["type"], layer["speed"], layer["power"]) == ("op engrave", 100, 300)
    from openkerf_api.drawing import Drawing

    palette = {colour.lower() for colour in Drawing.PALETTE}
    others = [str(op.color) for op in kernel.elements.ops() if op.id != layer["id"]]
    assert len(layer["color"]) == 7
    assert layer["color"].lower() not in {str(one).lower() for one in others} | palette


@pytest.mark.parametrize("effect", EFFECTS)
@pytest.mark.parametrize("colour", ("#0000ff", "#e5484d", "#84cc16", "#123456"))
def test_the_layer_of_an_effect_takes_no_other_shape(client, effect, colour):
    """A blue line from a file went to the hatch, and burned at whatever that was set to."""
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    import_line(client, "#84cc16", x=120)
    layer = effect_on(client, shape, effect)

    fresh = import_line(client, colour)

    assert fresh["operation_ids"]
    assert layer["id"] not in fresh["operation_ids"]
    assert layers(client)[layer["id"]]["element_ids"] == [shape]


@pytest.mark.parametrize("effect", EFFECTS)
def test_what_burns_with_an_effect_is_what_the_engine_makes_of_it(kernel, client, effect):
    """The same seconds and the same place in the order as in the engine's own layer."""
    shape = rectangle(client)
    other = rectangle(client, x=80)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    in_a_layer(client, [other], "cut", speed=10, power_percent=60)
    order = [op.id for op in kernel.elements.ops()]
    fresh = effect_on(client, shape, effect)["id"]
    after = [op.id for op in kernel.elements.ops()]
    engine = after[after.index(fresh) - 1]
    assert [one for one in after if one != fresh] == order
    # The engine's own layer keeps 20 mm/s and 100 %.
    ok(client.patch(f"/api/design/operations/{fresh}", json={"speed": 20, "power_percent": 100}))
    ours = seconds(client)

    node = kernel.elements.find_node(fresh)
    (reference,) = node.children
    kernel.elements.find_node(engine).add_reference(reference.node)
    reference.remove_node()
    assert seconds(client) == pytest.approx(ours, rel=1e-6)


def test_a_second_hatch_goes_with_the_first_and_a_wobble_beside_it(client):
    first, second, third = (rectangle(client, x) for x in (10, 60, 110))
    in_a_layer(client, [first, second, third], "raster", speed=100, power_percent=30)
    layer = effect_on(client, first, "hatch")
    path = f"/api/design/operations/{layer['id']}"
    ok(client.patch(path, json={"speed": 80, "power_percent": 25}))

    assert effect_on(client, second, "hatch") is None
    assert set(layers(client)[layer["id"]]["element_ids"]) == {first, second}
    wobble = effect_on(client, third, "wobble")

    assert (wobble["label"], wobble["speed"], wobble["power"]) == ("Wobble", 100, 300)
    assert wobble["color"] != layer["color"]


def test_a_hatch_in_a_layer_somebody_made_leaves_a_later_one_alone(client):
    first, second = rectangle(client), rectangle(client, x=60)
    mine = in_a_layer(client, [first], "cut", speed=7, power_percent=90)
    ok(client.post("/api/design/effect", json={"ids": [first], "effect": "hatch"}))
    ok(client.post("/api/design/single-layer", json={"ids": [first], "operation_id": mine}))
    in_a_layer(client, [second], "raster", speed=100, power_percent=30)

    ok(client.post("/api/design/effect", json={"ids": [second], "effect": "hatch"}))

    assert layers(client)[mine]["element_ids"] == [first]


def test_a_hatch_beside_blue_lines_in_use_gets_a_layer_of_its_own(client):
    """The engine put it with the blue lines there are, at whatever those burn."""
    shape, line = rectangle(client), rectangle(client, x=60)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    (before,) = [one for one in layers(client).values() if one["element_ids"] == [line]]

    fresh = effect_on(client, shape, "hatch")

    assert fresh["element_ids"] == [shape]
    assert layers(client)[before["id"]] == before


def test_the_name_somebody_gave_stays(client):
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    layer = effect_on(client, shape, "hatch")
    path = f"/api/design/operations/{layer['id']}"
    ok(client.patch(path, json={"label": "Filling"}))
    assert layers(client)[layer["id"]]["label"] == "Filling"


def test_one_undo_takes_the_layer_of_the_effect_away(client):
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    before = [(one["id"], one["color"], one["label"]) for one in layers(client).values()]
    effect_on(client, shape, "hatch")
    ok(client.post("/api/design/undo"))
    after = [(one["id"], one["color"], one["label"]) for one in layers(client).values()]
    assert after == before


def test_name_and_colour_survive_saving_and_opening(client):
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    layer = effect_on(client, shape, "hatch")
    ok(client.post("/api/projects/hatched"))
    ok(client.post("/api/project/new"))
    ok(client.post("/api/projects/hatched/open"))
    (again,) = [one for one in layers(client).values() if one["label"] == "Hatch"]
    assert again["color"] == layer["color"]


def test_the_transparent_layer_of_an_older_project_has_a_colour_on_screen(kernel, client):
    from meerk40t.svgelements import Color

    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    layer = effect_on(client, shape, "hatch")
    kernel.elements.find_node(layer["id"]).color = Color("#0000ff00")
    assert layers(client)[layer["id"]]["color"].lower() == "#0000ff"


# ------------------------------------------------- what it starts at, and the refusals


@pytest.mark.parametrize("effect", EFFECTS)
@pytest.mark.parametrize(
    "where, values, start",
    [
        ("engrave", (60, 40), (60, 400)),
        ("raster", (250, 12), (250, 120)),
        ("cut", (6, 90), (100, 200)),
        ("none", None, (100, 200)),
    ],
)
def test_a_new_effect_starts_as_its_shape_burns_or_weak(client, effect, where, values, start):
    """It was 20 mm/s and 100 %, a cut through most of what is on the bed."""
    shape = rectangle(client)
    if values is None:
        in_no_layer(client, [shape])
    else:
        speed, power = values
        in_a_layer(client, [shape], where, speed=speed, power_percent=power)

    body = {"ids": [shape], "effect": effect}
    said = ok(client.post("/api/design/effect", json=body))["layer"]

    layer = layers(client)[said["id"]]
    assert (layer["speed"], layer["power"]) == start
    assert said["label"] == effect.capitalize() and said["created"] is True
    assert (said["speed_mm_s"], said["power_percent"] * 10) == start


def test_of_several_layers_an_effect_starts_at_the_weakest(client):
    first, second = rectangle(client), rectangle(client, x=80)
    in_a_layer(client, [first], "engrave", speed=60, power_percent=40)
    in_a_layer(client, [second], "raster", speed=250, power_percent=12)

    body = {"ids": [first, second], "effect": "hatch"}
    said = ok(client.post("/api/design/effect", json=body))["layer"]

    assert (said["speed_mm_s"], said["power_percent"]) == (250, 12)


@pytest.mark.parametrize("first", EFFECTS)
@pytest.mark.parametrize("second", EFFECTS)
def test_a_second_effect_on_a_shape_is_refused(client, first, second):
    """Everything stayed on the list, and with a wobble among them nothing burned."""
    shape = rectangle(client)
    add(client, [shape], first)
    before = seconds(client)

    body = {"ids": [shape], "effect": second}
    answer = client.post("/api/design/effect", json=body)

    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "effect.already"
    assert seconds(client) == before


def test_a_shape_without_lines_gets_no_effect(kernel, client):
    kernel.elements.elem_branch.add(type="elem point", x=1000, y=1000)
    kernel.elements.validate_ids()
    (point,) = design(client)["elements"]

    body = {"ids": [point["id"]], "effect": "wobble"}
    answer = client.post("/api/design/effect", json=body)

    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "effect.noOutline"


# ------------------------------------------------- the same bytes after every road


@pytest.fixture
def burn(server, client):
    """The job as the file a Ruida gets. Nothing connects, nothing is sent."""
    ok(client.post("/api/machines", json={"info": "ruida-beta", "label": "R"}))
    return lambda mutators=(): bytes(server.commands.build_job_bytes(mutators))


def as_file(client, road):
    """The design as a project or as an SVG, and that opened in an empty one."""
    if road == "project":
        ok(client.post("/api/projects/again"))
        ok(client.post("/api/project/new"))
        ok(client.post("/api/projects/again/open"))
        return
    text = client.get("/api/design/export.svg").content
    ok(client.post("/api/project/new"))
    file = {"file": ("again.svg", text, "image/svg+xml")}
    ok(client.post("/api/job/load", files=file))


def another_sheet(client) -> str:
    state = ok(client.post("/api/sheets", json={"name": "Two"}))
    return next(one["id"] for one in state["sheets"] if one["name"] == "Two")


def there_and_back(client):
    """To another sheet and back."""
    (sheet,) = client.get("/api/sheets").json()["sheets"]
    ok(client.post(f"/api/sheets/{another_sheet(client)}/activate"))
    assert design(client)["elements"] == []
    ok(client.post(f"/api/sheets/{sheet['id']}/activate"))


@pytest.mark.parametrize("road", ["project", "svg", "sheet"])
@pytest.mark.parametrize("where", ["cut", "raster", "engrave"])
@pytest.mark.parametrize("effect", EFFECTS)
def test_opening_again_burns_the_same(client, burn, effect, where, road):
    """
    A wobbled shape burned its plain line as well after opening: on a Ruida 6387 bytes
    became 6594 in a cut layer and 33450 in an area layer, 43 s became 208 s.

    5 bytes are left on a side of a whole number of steps: the file moves its corners by
    0.00003 mm, and one step of 0.1 mm more or less fits.
    """
    shape = rectangle(client)
    in_a_layer(client, [shape], where, speed=100, power_percent=30)
    add(client, [shape], effect)
    before, listed = len(burn()), [one["label"] for one in job(client).values()]

    there_and_back(client) if road == "sheet" else as_file(client, road)

    assert abs(len(burn()) - before) <= 10
    assert [one["label"] for one in job(client).values()] == listed


def older(text: str) -> str:
    """The file as it was written before: the wobble hides its shape, in both ways."""
    inside = text.index("<", text.index("autohide"))
    head = re.sub(r'autohide="[^"]*"', 'autohide="True"', text[:inside])
    shape, rest = text[inside:].split(">", 1)
    shape = re.sub(r' (visibility|hidden)="[^"]*"', "", shape)
    name, values = shape.split(" ", 1)
    return f'{head}{name} visibility="hidden" hidden="True" {values}>{rest}'


def test_an_older_file_with_a_wobble_opens_whole(client, burn):
    """The shape was gone from the drawing, and the wobble that held it burned nothing."""
    shape = rectangle(client)
    in_a_layer(client, [shape], "cut", speed=100, power_percent=30)
    add(client, [shape], "wobble")
    before = len(burn())
    text = older(client.get("/api/design/export.svg").text)
    assert 'visibility="hidden"' in text and 'autohide="True"' in text

    ok(client.post("/api/project/new"))
    file = {"file": ("old.svg", text.encode(), "image/svg+xml")}
    ok(client.post("/api/job/load", files=file))

    (element,) = design(client)["elements"]
    assert element["hidden"] is False
    assert [one["label"] for one in job(client).values()] == ["Wobble"]
    assert abs(len(burn()) - before) <= 10


# ------------------------------------------------- a copy looks and burns as the original


def pasted(client, shape):
    ok(client.post("/api/design/clipboard/copy", json={"ids": [shape]}))
    ok(client.post("/api/design/clipboard/paste", json={}))


COPIES = {
    "duplicate": lambda c, one: ok(c.post("/api/design/elements/duplicate", json={"ids": [one]})),
    "paste": pasted,
    "grid": lambda c, one: ok(
        c.post(
            "/api/design/generate/grid",
            json={"ids": [one], "columns": 2, "rows": 1, "gap_x_mm": 5},
        )
    ),
}


@pytest.mark.parametrize("how", COPIES)
@pytest.mark.parametrize("effect", [None, *EFFECTS])
def test_a_copy_burns_as_the_original(client, burn, effect, how):
    """
    A copy of a wobbled shape was invisible, stood on the list and burned nothing. And after
    a repeat on a grid every plain shape burned twice: the engine put them in a layer of its
    own as well.
    """
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "cut", speed=100, power_percent=30)
    if effect:
        add(client, [shape], effect)
    once, quiet = seconds(client), layers(client)

    COPIES[how](client, shape)

    assert len(design(client)["elements"]) == 2
    assert not any(one["hidden"] for one in design(client)["elements"])
    after = layers(client)
    assert set(after) == set(quiet)
    for key, layer in after.items():
        assert len(layer["element_ids"]) == 2 * len(quiet[key]["element_ids"])
    assert seconds(client) == pytest.approx(2 * once, abs=1.0)
    assert own in after

    ok(client.post("/api/design/undo"))
    assert layers(client) == quiet


@pytest.mark.parametrize("effect", EFFECTS)
def test_on_another_sheet_the_effect_burns_the_same(client, burn, effect):
    shape = rectangle(client)
    in_a_layer(client, [shape], "cut", speed=100, power_percent=30)
    add(client, [shape], effect)
    before = len(burn())
    fresh = another_sheet(client)
    first = client.get("/api/sheets").json()["sheets"][0]["id"]
    ok(client.post(f"/api/sheets/{first}/activate"))

    ok(client.post(f"/api/sheets/{fresh}/move", json={"ids": [shape]}))
    ok(client.post(f"/api/sheets/{fresh}/activate"))

    (element,) = design(client)["elements"]
    assert effect.capitalize() in {one["label"] for one in job(client).values()}
    if effect == "wobble":
        assert abs(len(burn()) - before) <= 10


@pytest.mark.parametrize("effect", EFFECTS)
def test_clearing_up_doubles_keeps_a_shape_that_burns_otherwise(client, effect):
    plain, other = rectangle(client), rectangle(client)
    in_a_layer(client, [plain, other], "cut", speed=100, power_percent=30)
    add(client, [other], effect)

    found = client.get("/api/design/duplicates").json()

    assert (found["stacks"], found["extra"]) == (0, 0)


@pytest.mark.parametrize("effect", [None, *EFFECTS])
def test_as_one_tile_it_burns_the_same(client, burn, effect):
    """The tile brought the plain line back: 6387 bytes became 6589."""
    from meerk40t.core.units import UNITS_PER_MM

    from openkerf_api.tilerun import Alignment, Rect, TileMutator

    shape = rectangle(client)
    in_a_layer(client, [shape], "cut", speed=100, power_percent=30)
    if effect:
        add(client, [shape], effect)
    whole = TileMutator(
        burn_mm=Rect(0, 0, 300, 300),
        alignment=Alignment(0.0, 0.0, 0.0, 0.0),
        units_per_mm=UNITS_PER_MM,
    )
    assert abs(len(burn([whole])) - len(burn())) <= 10


@pytest.mark.parametrize("effect", [None, *EFFECTS])
def test_on_printed_sheet_it_burns_the_same(client, burn, effect):
    """Print and cut moves the plan in the same way as a tile."""
    from meerk40t.core.units import UNITS_PER_MM

    from openkerf_api.printcut import PoseMutator
    from openkerf_api.tilerun import Alignment

    shape = rectangle(client)
    in_a_layer(client, [shape], "cut", speed=100, power_percent=30)
    if effect:
        add(client, [shape], effect)
    here = PoseMutator(Alignment(0.0, 0.0, 0.0, 0.0), UNITS_PER_MM)
    assert abs(len(burn([here])) - len(burn())) <= 10


@pytest.mark.parametrize("effect", EFFECTS)
def test_a_shape_with_an_effect_turns(client, effect):
    """It said "rotated", did nothing and left no step to undo."""
    shape = rectangle(client)
    add(client, [shape], effect)
    before = design(client)["elements"][0]["path"]

    ok(client.post("/api/design/rotate", json={"ids": [shape], "angle_deg": 30}))
    assert design(client)["elements"][0]["path"] != before

    ok(client.post("/api/design/undo"))
    assert design(client)["elements"][0]["path"] == before


def test_one_of_two_wobbled_shapes_can_go_elsewhere(client):
    first, second = rectangle(client), rectangle(client, x=80)
    add(client, [first, second], "wobble")

    target = in_a_layer(client, [first], "cut")

    burning = job(client)
    assert layers(client)[target]["element_ids"] == [first]
    assert sorted(one["elements"] for one in burning.values()) == [1, 1]


def test_without_the_layer_of_its_wobble_a_shape_burns_nowhere(client):
    """The list said a layer, and nothing burned."""
    shape = rectangle(client)
    in_a_layer(client, [shape], "cut", speed=100, power_percent=30)
    add(client, [shape], "wobble")
    (wobble,) = job(client)

    ok(client.delete(f"/api/design/operations/{wobble}"))

    assert job(client) == {}
    assert design(client)["elements"][0]["operation_ids"] == []
    ok(client.post("/api/design/undo"))
    assert set(job(client)) == {wobble}


@pytest.mark.parametrize("filled", (False, True))
def test_the_quick_time_of_an_area_layer_counts_a_shape_without_a_fill(client, filled):
    """The head goes over its whole box: 164.8 s, and the quick estimate said 0.0."""
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=100, power_percent=30)
    ok(client.post("/api/design/fill", json={"ids": [shape], "filled": filled}))

    exact = client.get("/api/job/estimate?exact=1").json()["seconds"]

    assert exact > 100
    assert seconds(client) == pytest.approx(exact, rel=0.05)


# -- a group, a copy and another sheet -----------------------------------------------


def what_burns(client):
    """Per layer that burns: kind, speed, power, passes and how many shapes it holds."""
    listed = layers(client)
    return sorted(
        (listed[one]["type"], listed[one]["speed"], listed[one]["power"],
         listed[one]["passes"], len(listed[one]["element_ids"]))
        for one in job(client)
    )


@pytest.mark.parametrize("effect", EFFECTS)
@pytest.mark.parametrize("first", (True, False))
def test_a_group_with_a_plain_shape_burns_as_before(client, effect, first):
    """The plain one was hatched too, or wobbled and no longer cut."""
    one, other = rectangle(client), rectangle(client, 60)
    in_a_layer(client, [one, other], "cut", speed=11, power_percent=61)
    add(client, [one if first else other], effect)
    before, took = what_burns(client), seconds(client)

    ok(client.post("/api/design/group", json={"ids": [one, other]}))
    assert (what_burns(client), seconds(client)) == (before, pytest.approx(took))
    groups = {e["group_id"] for e in design(client)["elements"]}
    assert len(groups) == 1 and None not in groups

    ok(client.post("/api/design/clipboard/copy", json={"ids": [one, other]}))
    ok(client.post("/api/design/clipboard/paste", json={}))
    assert [(*b[:4], 2 * b[4]) for b in before] == what_burns(client)
    assert len({e["group_id"] for e in design(client)["elements"]}) == 2

    ok(client.post("/api/design/ungroup", json={"ids": [one, other]}))
    assert [(*b[:4], 2 * b[4]) for b in before] == what_burns(client)


def test_a_group_does_not_tear_a_hatch_apart(client):
    one, other, third = (rectangle(client, x) for x in (10, 60, 110))
    in_a_layer(client, [one, other, third], "cut", speed=11, power_percent=61)
    add(client, [one, other], "hatch")
    before = what_burns(client)

    answer = client.post("/api/design/group", json={"ids": [other, third]})
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "draw.groupSplitsEffect"
    for ids in ([one, other], [one, other, third]):
        ok(client.post("/api/design/group", json={"ids": ids}))
        assert what_burns(client) == before


REPEATS = {
    "duplicate": lambda c, ids: c.post("/api/design/elements/duplicate", json={"ids": ids}),
    "grid": lambda c, ids: c.post(
        "/api/design/generate/grid", json={"ids": ids, "columns": 2, "rows": 1}
    ),
    "radial": lambda c, ids: c.post(
        "/api/design/generate/radial", json={"ids": ids, "repeats": 2, "radius_mm": 60}
    ),
    "paste": lambda c, ids: (
        c.post("/api/design/clipboard/copy", json={"ids": ids}),
        c.post("/api/design/clipboard/paste", json={}),
    )[1],
}


@pytest.mark.parametrize("road", REPEATS)
def test_a_copy_of_a_shape_in_no_layer_is_in_none(client, road):
    """Original and copy came in an "Engrave" at 20 mm/s and 100 %."""
    shape = rectangle(client)
    in_no_layer(client, [shape])
    ok(REPEATS[road](client, [shape]))
    assert len(design(client)["elements"]) == 2
    assert (what_burns(client), layers(client)) == ([], {})


def to_sheet(client, road, shape):
    """The shape on a second sheet with nothing on it, which is then the active one."""
    if road == "move":
        other = another_sheet(client)
        here = client.get("/api/sheets").json()["active"]
        if here == other:
            first = next(s["id"] for s in client.get("/api/sheets").json()["sheets"])
            ok(client.post(f"/api/sheets/{first}/activate"))
        ok(client.post(f"/api/sheets/{other}/move", json={"ids": [shape]}))
        ok(client.post(f"/api/sheets/{other}/activate"))
    else:
        ok(client.post("/api/design/clipboard/copy", json={"ids": [shape]}))
        other = another_sheet(client)
        ok(client.post(f"/api/sheets/{other}/activate"))
        for layer in list(layers(client)):
            ok(client.delete(f"/api/design/operations/{layer}"))
        ok(client.post("/api/design/clipboard/paste", json={}))


@pytest.mark.parametrize("road", ("move", "paste"))
@pytest.mark.parametrize("effect", (None, *EFFECTS))
def test_on_another_sheet_a_shape_burns_as_it_did(client, road, effect):
    """
    One in an area layer at 101 mm/s and 21 % came there in an "Engrave" at 35 mm/s and
    100 %, and one in two layers was in one of them.
    """
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=101, power_percent=21)
    cut = {"type": "cut", "speed": 11, "power_percent": 61, "passes": 3}
    cut = ok(client.post("/api/design/operations", json=cut))["id"]
    ok(client.post("/api/design/assign", json={"ids": [shape], "operation_id": cut}))
    if effect:
        add(client, [shape], effect)
    before, took = what_burns(client), seconds(client)
    assert len(before) == {None: 2, "hatch": 3, "wobble": 1}[effect]

    to_sheet(client, road, shape)

    assert (what_burns(client), seconds(client)) == (before, pytest.approx(took, rel=1e-3))


def test_on_another_sheet_an_equal_layer_takes_the_shape(client):
    shape = rectangle(client)
    in_a_layer(client, [shape], "raster", speed=101, power_percent=21)
    ok(client.post("/api/design/clipboard/copy", json={"ids": [shape]}))
    other = another_sheet(client)
    ok(client.post(f"/api/sheets/{other}/activate"))
    for layer in list(layers(client)):
        ok(client.delete(f"/api/design/operations/{layer}"))
    there = rectangle(client)
    in_a_layer(client, [there], "raster", speed=101, power_percent=22)
    equal = in_a_layer(client, [there], "raster", speed=101, power_percent=21)

    ok(client.post("/api/design/clipboard/paste", json={}))

    assert [len(layers(client)[equal]["element_ids"]), what_burns(client)] == [
        2, [("op raster", 101, 210, 1, 2)]
    ]


def test_work_in_no_layer_comes_back_in_none(client):
    """In a file without any layer the engine sorted the shapes itself, at 100 %."""
    shape = rectangle(client)
    in_no_layer(client, [shape])
    for layer in list(layers(client)):
        ok(client.delete(f"/api/design/operations/{layer}"))
    there_and_back(client)
    assert (what_burns(client), len(design(client)["elements"])) == ([], 1)
    ok(client.post("/api/projects/nothing"))
    ok(client.post("/api/project/new"))
    ok(client.post("/api/projects/nothing/open"))
    assert (what_burns(client), len(design(client)["elements"])) == ([], 1)


# ------------------------------------------------------------ the lines on the bed


def drawn(client):
    """The effect of the one shape on the bed, as the bed gets it."""
    (element,) = design(client)["elements"]
    return element["effect"]


def pieces(path):
    """The straight pieces of path data as `path_of` writes it: (x0, y0, x1, y1)."""
    found, at = [], (0, 0)
    for kind, x, y in re.findall(r"([Ml])(-?\d+) (-?\d+)", path):
        to = (int(x), int(y)) if kind == "M" else (at[0] + int(x), at[1] + int(y))
        if kind == "l":
            found.append((*at, *to))
        at = to
    return found


def in_mm(client, path):
    per_mm = design(client)["units_per_mm"]
    return [tuple(v / per_mm for v in piece) for piece in pieces(path)]


def planned_pieces(server, layer):
    """The straight pieces of this layer in the plan of a job, taken back to the bed, in mm."""
    plan = server.cutpath.runner.preview_plan(server.cutpath.harvest, [])
    return [
        (step["x0"], step["y0"], step["x1"], step["y1"])
        for step in plan["steps"]
        if step["op"] == layer and "x1" in step
    ]


def furthest(some, others):
    """How far a piece lies from the nearest among the others, whichever way it runs."""
    some, others = np.array(some), np.array(others)
    others = np.concatenate([others, others[:, [2, 3, 0, 1]]])
    return max(np.abs(others - one).max(axis=1).min() for one in some)


@pytest.mark.parametrize("effect, count", [("hatch", 20), ("wobble", 1199)])
def test_the_bed_gets_the_lines_that_burn(server, client, effect, count):
    """On 40 x 20 mm: a hatch of 20 lines, a wobble of 1,199 pieces."""
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "cut", speed=10, power_percent=60)
    add(client, [shape], effect)
    layer = the_other(client, own)

    lines = drawn(client)
    assert lines["operation_ids"] == [layer]
    assert lines["outline_ids"] == ([own] if effect == "hatch" else [])
    on_the_bed, burned = in_mm(client, lines["path"]), planned_pieces(server, layer)
    # A last piece of no length may fall either way.
    assert len(on_the_bed) == pytest.approx(count, abs=1)
    assert len(burned) == pytest.approx(count, abs=1)
    assert furthest(on_the_bed, burned) < 0.02
    assert furthest(burned, on_the_bed) < 0.02


@pytest.mark.parametrize("effect", EFFECTS)
def test_the_lines_follow_an_edit(client, effect):
    shape = rectangle(client)
    in_a_layer(client, [shape], "cut")
    add(client, [shape], effect)
    before = pieces(drawn(client)["path"])
    body = {"ids": [shape], "dx_mm": 50, "dy_mm": 0}
    ok(client.post("/api/design/move", json=body))
    after = pieces(drawn(client)["path"])
    per_mm = design(client)["units_per_mm"]
    assert len(after) == len(before)
    assert min(p[0] for p in after) - min(p[0] for p in before) == pytest.approx(
        50 * per_mm, abs=2
    )


def test_looking_at_the_bed_does_not_change_what_burns(client, burn):
    shape = rectangle(client)
    in_a_layer(client, [shape], "cut")
    add(client, [shape], "wobble")
    first = burn()
    for _ in range(3):
        design(client)
    assert burn() == first


def test_more_lines_than_the_bed_can_draw_are_not_sent(kernel, client):
    """Then the bed shows the outline and the panel says so; it burns all the same."""
    shape = rectangle(client)
    own = in_a_layer(client, [shape], "cut")
    add(client, [shape], "hatch")
    effect = kernel.elements.find_node(shape).parent
    effect.hatch_distance = "0.0004mm"
    effect.recalculate()
    lines = drawn(client)
    assert lines["path"] is None
    assert lines["operation_ids"] and lines["outline_ids"] == [own]


@pytest.mark.parametrize("flip", [(False, False), (False, True), (True, False)], ids=str)
@pytest.mark.parametrize(
    "effect, settings",
    [
        ("hatch", {}),
        ("hatch", {"hatch_angle": "45deg"}),
        ("wobble", {}),
        ("wobble", {"wobble_type": "circle_left"}),
        ("wobble", {"wobble_type": "sinewave"}),
        ("wobble", {"wobble_type": "jigsaw"}),
    ],
    ids=str,
)
def test_on_a_mirrored_machine_the_bed_gets_the_lines_that_burn(
    kernel, server, client, effect, settings, flip
):
    """
    Against the plan, which has the machine in it; the cut objects of a layer do not.

    On a GRBL, mirrored as it is made, a hatch from y = 10 was drawn at 11, 12, 13 and
    burned at 10.4, 11.4, 12.4; one of 45 degrees was drawn across the one that burned.
    """
    kernel.console("service device start -i ruida\n")
    device = kernel.device
    device.flip_x, device.flip_y = flip
    device.realize()
    body = {"type": "rect", "x_mm": 10, "y_mm": 10, "width_mm": 40, "height_mm": 20.4}
    shape = ok(client.post("/api/design/elements", json=body))["ids"][0]
    own = in_a_layer(client, [shape], "cut")
    add(client, [shape], effect)
    node = kernel.elements.find_node(shape).parent
    for name, value in settings.items():
        setattr(node, name, value)
    node.recalculate()
    layer = the_other(client, own)

    on_the_bed, burned = in_mm(client, drawn(client)["path"]), planned_pieces(server, layer)
    assert len(on_the_bed) == pytest.approx(len(burned), abs=2) and burned
    assert furthest(on_the_bed, burned) < 0.03
    assert furthest(burned, on_the_bed) < 0.03


def test_a_hatch_that_burns_nothing_says_so(server, client):
    """Too low for a line: the plan holds no piece of it, and the bed gets an empty path."""
    body = {"type": "rect", "x_mm": 10, "y_mm": 10, "width_mm": 60, "height_mm": 0.8}
    shape = ok(client.post("/api/design/elements", json=body))["ids"][0]
    own = in_a_layer(client, [shape], "cut")
    add(client, [shape], "hatch")
    assert drawn(client)["path"] == ""
    assert planned_pieces(server, the_other(client, own)) == []


def test_a_hatch_with_the_outline_of_a_circle_is_drawn(kernel, client):
    """An outline with curves in it: that made it "too many lines to draw"."""
    body = {"type": "circle", "cx_mm": 50, "cy_mm": 50, "r_mm": 10}
    shape = ok(client.post("/api/design/elements", json=body))["ids"][0]
    in_a_layer(client, [shape], "cut")
    add(client, [shape], "hatch")
    plain = drawn(client)["path"]
    kernel.elements.find_node(shape).parent.include_outlines = True
    path = drawn(client)["path"]
    assert "c" in path and "c" not in plain
    assert path.count("l") == plain.count("l")
