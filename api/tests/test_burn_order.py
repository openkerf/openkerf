"""
The same drawing burns in the same order, every time.

The engine gathers the shapes of a layer in a `set()` (`Elements.classify`), so their
order followed memory addresses: measured before this, one SVG in six processes gave four
different RD files. Within a layer the order is now that of the drawing (`burn_order`).

120 shapes and not three: a set that happens to come out in order would let these tests
pass with the fault still in.
"""

import pytest
from fastapi.testclient import TestClient
from meerk40t.svgelements import Color

from openkerf_api import burn_order
from openkerf_api.server import ApiServer


@pytest.fixture
def client(kernel, tmp_path):
    with TestClient(ApiServer(kernel, library_path=tmp_path / "d.db").build_app()) as c:
        yield c


def _import(client, count=120):
    shapes = "".join(
        f'<rect x="{5 + 9 * (i % 40)}" y="{5 + 9 * (i // 40)}" width="6" height="6" '
        f'fill="none" stroke="{"#ff0000" if i % 2 else "#0000ff"}"/>'
        for i in range(count)
    )
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="500mm" height="300mm" '
           f'viewBox="0 0 500 300">{shapes}</svg>')
    answer = client.post(
        "/api/job/load", files={"file": ("d.svg", svg.encode(), "image/svg+xml")})
    assert answer.status_code == 200, answer.text


def _drawn(client) -> list[str]:
    return [e["id"] for e in client.get("/api/design").json()["elements"]]


def _layers(client) -> list[list[str]]:
    operations = client.get("/api/design").json()["operations"]
    return [o["element_ids"] for o in operations if o["element_ids"]]


def _in_drawing_order(client, only) -> bool:
    place = {element_id: i for i, element_id in enumerate(_drawn(client)) if element_id in only}
    fresh = [[place[i] for i in layer if i in place] for layer in _layers(client)]
    assert sum(map(len, fresh)) == len(only)
    return all(layer == sorted(layer) for layer in fresh)


def test_an_import_burns_in_the_order_of_the_drawing(client):
    _import(client)

    assert len(_layers(client)) == 2
    assert _in_drawing_order(client, set(_drawn(client)))


@pytest.mark.parametrize("route", ["import", "duplicate", "paste", "grid"])
def test_what_is_added_goes_behind_what_was_there(client, route):
    _import(client)
    there, layers = _drawn(client), _layers(client)

    if route == "import":
        _import(client)
    elif route == "duplicate":
        client.post("/api/design/elements/duplicate", json={"ids": there})
    elif route == "grid":
        body = {"ids": there, "columns": 2, "rows": 1}
        assert client.post("/api/design/generate/grid", json=body).status_code == 200
    else:
        client.post("/api/design/clipboard/copy", json={"ids": there})
        client.post("/api/design/clipboard/paste", json={})

    added = set(_drawn(client)) - set(there)
    assert len(added) == 120
    assert _in_drawing_order(client, added)
    # The order that was there, which somebody may have chosen, is left alone.
    assert [layer[: len(old)] for layer, old in zip(_layers(client), layers)] == layers


def test_the_engines_own_reverse_setting_still_turns_the_order_round(kernel):
    kernel.elements.classify_reverse = True
    try:
        nodes = [
            kernel.elements.elem_branch.add(
                type="elem rect", x=i * 1000, y=0, width=900, height=900, stroke=Color("#ff0000"))
            for i in range(120)
        ]
        kernel.elements.classify(nodes)
        layer = next(op for op in kernel.elements.ops() if op.children)
        assert [child.node for child in layer.children] == nodes[::-1]
    finally:
        kernel.elements.classify_reverse = False


def test_a_second_install_changes_nothing():
    assert burn_order.install() is False
