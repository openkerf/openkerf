"""
What comes in from a file is one group, and a layer keeps the colour it has.

Measured before: a red line from a file was in a layer without a colour of its own. The screen
filled one in by the place in the list, so it was green, teal after a photo, and yellow after a
point. And with over two hundred empty layers of the engine counted along, the palette was
always full, so two layers got the same colour.
"""

import io

import pytest
from fastapi.testclient import TestClient
from meerk40t.svgelements import Color
from PIL import Image

from openkerf_api.palette import LOOKS_THE_SAME, colour_distance
from openkerf_api.server import ApiServer

FILE = b"""<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm" viewBox="0 0 100 100">
<rect x="5" y="5" width="20" height="20" fill="none" stroke="#ff0000"/>
<g id="part"><rect x="35" y="5" width="20" height="20" fill="#000000"/>
<circle cx="20" cy="60" r="9" fill="none" stroke="#0000ff"/></g>
<path d="M50 50 L80 80" stroke="#00aa00" fill="none"/></svg>"""


@pytest.fixture
def server(kernel, tmp_path):
    return ApiServer(kernel, library_path=tmp_path / "d.db")


@pytest.fixture
def client(server):
    with TestClient(server.build_app()) as c:
        yield c


def ok(answer):
    assert answer.status_code < 300, answer.text
    return answer.json()


def design(client):
    return ok(client.get("/api/design"))


def bring(client, name="a.svg", body=FILE):
    return ok(client.post("/api/job/load", files={"file": (name, body)}))["added"]


def colours(client):
    return {op["id"]: op["color"] for op in design(client)["operations"]}


def groups(client):
    return [e["group_id"] for e in design(client)["elements"]]


def places(client):
    found = design(client)
    return {e["id"]: [v / found["units_per_mm"] for v in e["bounds"]] for e in found["elements"]}


# ------------------------------------------------------------------- colours


def test_a_layer_keeps_its_colour_whatever_comes_before_it(client):
    bring(client)
    was = colours(client)
    assert "#ff0000" in was.values(), "the red line is not in a red layer"

    photo = io.BytesIO()
    Image.effect_noise((60, 40), 80).convert("RGB").save(photo, "PNG")
    bring(client, "a.png", photo.getvalue())
    ok(client.post("/api/design/elements", json={"type": "point", "x_mm": 80, "y_mm": 80}))
    ok(client.post("/api/design/operations", json={"type": "raster"}))

    now = colours(client)
    assert {one: now[one] for one in was} == was


def test_no_two_layers_look_the_same(client):
    """Also past the ten colours of the palette."""
    bring(client)
    for _ in range(12):
        ok(client.post("/api/design/operations", json={"type": "cut"}))
    all_of_them = list(colours(client).values())
    assert len(all_of_them) == 16
    # The first ones, while the palette still has room, are clearly apart.
    for i, one in enumerate(all_of_them):
        for other in all_of_them[:i]:
            assert colour_distance(one, other) > 0.04, (one, other)


def test_a_new_layer_keeps_away_from_a_red_that_was_drawn(client):
    bring(client)
    made = ok(client.post("/api/design/operations", json={"type": "cut"}))["id"]
    assert colour_distance(colours(client)[made], "#ff0000") >= LOOKS_THE_SAME


def test_undo_and_a_new_start_leave_the_colours_alone(client, server):
    bring(client)
    was = colours(client)
    ok(client.post("/api/design/operations", json={"type": "cut"}))
    ok(client.post("/api/design/undo"))
    assert colours(client) == was

    ok(client.post("/api/projects/Colours"))
    ok(client.post("/api/project/new"))
    ok(client.post("/api/projects/Colours/open"))
    assert sorted(colours(client).values()) == sorted(was.values())


# -------------------------------------------------------------------- groups


def test_a_file_comes_in_as_one_group(client):
    ids = bring(client)
    assert len(ids) == 4
    assert len(set(groups(client))) == 1 and groups(client)[0]


def test_ungroup_gives_back_the_groups_the_file_had(client):
    ids = bring(client)
    ok(client.post("/api/design/ungroup", json={"ids": ids}))
    assert sorted(g or "" for g in groups(client)) == ["", "", "part", "part"]


def test_two_groups_grouped_are_one_thing(client):
    """The nearest group was reported, so a click still took only half of it."""
    ids = [
        ok(client.post("/api/design/elements", json={
            "type": "rect", "x_mm": 10 + 30 * i, "y_mm": 10, "width_mm": 10, "height_mm": 10
        }))["ids"][0]
        for i in range(4)
    ]
    for some in (ids[:2], ids[2:], ids):
        ok(client.post("/api/design/group", json={"ids": some}))
    assert len(set(groups(client))) == 1
    ok(client.post("/api/design/ungroup", json={"ids": ids}))
    assert len(set(groups(client))) == 2 and all(groups(client))


@pytest.mark.parametrize("body", [
    b'<svg xmlns="http://www.w3.org/2000/svg" width="50mm" height="50mm" viewBox="0 0 50 50">'
    b'<circle cx="25" cy="25" r="9" fill="none" stroke="#ff0000"/></svg>',
])
def test_one_shape_is_not_a_group(client, body):
    bring(client, body=body)
    assert groups(client) == [None]


def test_a_file_that_is_one_group_gets_no_second_one(client):
    inside = FILE.replace(b'<rect x="5"', b'<g id="all"><rect x="5"').replace(b"</svg>", b"</g></svg>")
    ids = bring(client, body=inside)
    ok(client.post("/api/design/ungroup", json={"ids": ids}))
    assert None in groups(client)


def test_a_file_opened_as_a_project_is_not_grouped(client):
    ok(client.post("/api/project/open", files={"file": ("a.svg", FILE)}))
    assert None in groups(client)


def test_a_group_moves_as_one_and_a_shape_of_it_alone(client):
    ids = bring(client)
    before = places(client)
    ok(client.post("/api/design/move", json={"ids": [ids[0]], "dx_mm": 5, "dy_mm": 0}))
    after = places(client)
    assert after[ids[0]][0] == pytest.approx(before[ids[0]][0] + 5, abs=0.01)
    assert {i: after[i] for i in ids[1:]} == {i: before[i] for i in ids[1:]}


def test_aligning_keeps_the_drawing_whole(client):
    other = ok(client.post("/api/design/elements", json={
        "type": "rect", "x_mm": 150, "y_mm": 100, "width_mm": 20, "height_mm": 20
    }))["ids"]
    ids = bring(client)
    before = places(client)
    ok(client.post("/api/design/align", json={"ids": ids + other, "mode": "right"}))
    after = places(client)
    steps = {round(after[i][0] - before[i][0], 2) for i in ids}
    assert len(steps) == 1, steps


def test_nesting_one_group_says_what_to_do(client):
    ids = bring(client)
    refused = client.post("/api/design/nest", json={"ids": ids})
    assert refused.status_code == 409
    assert refused.headers["x-openkerf-error"] == "nest.oneGroup"


def test_grouping_changes_nothing_in_the_file_for_the_laser(client, server):
    server.kernel.console("service device start ruida -i\n")
    bring(client)
    grouped = bytes(server.commands.build_job_bytes([]))
    ok(client.post("/api/design/ungroup", json={"ids": list(places(client))}))
    assert bytes(server.commands.build_job_bytes([])) == grouped


# ------------------------------------------------- found by somebody else, after building


def rect(client, x=150):
    return ok(client.post("/api/design/elements", json={
        "type": "rect", "x_mm": x, "y_mm": 100, "width_mm": 20, "height_mm": 20
    }))["ids"]


def kinds_of(client, one):
    layers = {op["id"]: op["type"] for op in design(client)["operations"]}
    [shape] = [e for e in design(client)["elements"] if e["id"] == one]
    return [layers[i] for i in shape["operation_ids"]]


def a_photo(client):
    photo = io.BytesIO()
    Image.effect_noise((60, 40), 80).convert("RGB").save(photo, "PNG")
    return bring(client, "a.png", photo.getvalue())


@pytest.mark.parametrize("what", ["photo", "area", "point"])
def test_red_from_the_strip_is_a_layer_that_cuts(client, what):
    """
    The layer of a photo got the red of the palette, and then a click on red put an outline in
    it: answered 200, and the outline was in no layer at all.
    """
    if what == "photo":
        a_photo(client)
    elif what == "area":
        bring(client, body=FILE)
    else:
        ok(client.post("/api/design/elements", json={"type": "point", "x_mm": 80, "y_mm": 80}))
    [one] = rect(client)
    ok(client.post("/api/design/palette", json={"color": "#E5484D", "ids": [one]}))
    assert kinds_of(client, one) == ["op cut"]


def test_a_colour_whose_layer_cannot_hold_it_changes_nothing(client):
    a_photo(client)
    [one] = rect(client)
    was = kinds_of(client, one)
    [photos] = [op["color"] for op in design(client)["operations"] if op["type"] == "op image"]
    refused = client.post("/api/design/palette", json={"color": photos, "ids": [one]})
    assert refused.status_code == 409
    assert refused.headers["x-openkerf-error"] == "layer.takesOnly"
    assert kinds_of(client, one) == was


def test_the_boards_are_read_once_and_not_per_layer(client, server):
    for _ in range(8):
        ok(client.post("/api/design/operations", json={"type": "cut"}))
    reads = []
    boards = server.drawing.grid_operations
    server.drawing.grid_operations = lambda: reads.append(1) or boards()
    server.drawing.settle_colours()
    assert not reads, "nothing to colour, so nothing to look up"
    next(iter(server.drawing._shown_layers())).color = Color("black")
    reads.clear()
    server.drawing.settle_colours()
    assert len(reads) == 1


def test_a_change_that_was_made_is_not_called_failed(client, server):
    def broken():
        raise RuntimeError("no colours today")

    server.drawing.settle_colours = broken
    assert rect(client)


def test_one_undo_takes_a_file_away_again(client):
    rect(client)
    bring(client)
    ok(client.post("/api/design/undo"))
    assert len(design(client)["elements"]) == 1


def test_a_file_beside_the_bed_comes_onto_it_as_a_whole(client):
    ids = bring(client)
    ok(client.post("/api/design/move", json={"ids": ids, "dx_mm": 900, "dy_mm": 0}))
    before = places(client)
    ok(client.post("/api/design/nest", json={"ids": ids, "margin_mm": 5, "onto_the_bed": True}))
    after = places(client)
    assert min(after[i][0] for i in ids) == pytest.approx(0, abs=0.01)
    assert len({round(after[i][0] - before[i][0], 2) for i in ids}) == 1


@pytest.mark.parametrize("how", ["duplicate", "paste"])
def test_a_copy_of_a_file_is_one_group_too(client, how):
    ids = bring(client)
    if how == "duplicate":
        made = ok(client.post("/api/design/elements/duplicate", json={"ids": ids}))["ids"]
    else:
        ok(client.post("/api/design/clipboard/copy", json={"ids": ids}))
        made = ok(client.post("/api/design/clipboard/paste", json={}))["ids"]
    of = {e["id"]: e["group_id"] for e in design(client)["elements"]}
    assert len(made) == 4
    assert len({of[i] for i in made}) == 1 and of[made[0]]
    assert of[made[0]] != of[ids[0]]


def test_a_copy_of_loose_shapes_stays_loose(client):
    ids = rect(client, 60) + rect(client, 120)
    made = ok(client.post("/api/design/elements/duplicate", json={"ids": ids}))["ids"]
    of = {e["id"]: e["group_id"] for e in design(client)["elements"]}
    assert [of[i] for i in made] == [None, None]
