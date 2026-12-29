"""
What is one act on the screen is one undo step.

*Leave the others out* beside a test grid switched the other layers off one request at a
time: with three layers, three undo steps, and after one undo two of them still did not
burn. And *Save a copy* forgot every step, although the bed had not changed.
"""

import pytest
from fastapi.testclient import TestClient

from openkerf_api.server import ApiServer


@pytest.fixture
def client(kernel, tmp_path):
    with TestClient(ApiServer(kernel, library_path=tmp_path / "e.db").build_app()) as c:
        yield c


def ok(answer):
    assert answer.status_code < 300, answer.text
    return answer.json()


def rectangle(client, x):
    body = {"type": "rect", "x_mm": x, "y_mm": 10, "width_mm": 20, "height_mm": 20}
    return ok(client.post("/api/design/elements", json=body))["ids"][0]


def three_layers(client):
    made = []
    for x in (10, 40, 70):
        shape = rectangle(client, x)
        layer = ok(client.post("/api/design/operations", json={"type": "cut"}))["id"]
        body = {"ids": [shape], "operation_id": layer}
        ok(client.post("/api/design/single-layer", json=body))
        made.append(layer)
    return made


def burning(client):
    return [op["output"] for op in client.get("/api/design").json()["operations"]]


def switch(client, ids, on):
    return ok(client.post("/api/design/operations/output", json={"ids": ids, "output": on}))


def test_leaving_layers_out_is_one_step(client):
    layers = three_layers(client)
    assert switch(client, layers, False) == {"ids": layers, "output": False}
    assert burning(client) == [False, False, False]
    ok(client.post("/api/design/undo"))
    assert burning(client) == [True, True, True]
    ok(client.post("/api/design/redo"))
    assert burning(client) == [False, False, False]


def test_a_layer_that_is_gone_does_not_stop_the_others(client):
    layers = three_layers(client)
    switch(client, layers, False)
    ok(client.delete(f"/api/design/operations/{layers[1]}"))
    assert switch(client, layers, True)["ids"] == [layers[0], layers[2]]
    assert burning(client) == [True, True]


def test_switching_what_is_that_way_already_is_no_step(client):
    layers = three_layers(client)
    rectangle(client, 100)
    count = len(client.get("/api/design").json()["elements"])
    switch(client, layers, True)
    ok(client.post("/api/design/undo"))
    assert len(client.get("/api/design").json()["elements"]) == count - 1


def shapes(client):
    return len(client.get("/api/design").json()["elements"])


def test_after_saving_a_copy_undo_still_works(client):
    ok(client.post("/api/project/new"))
    rectangle(client, 10)
    ok(client.post("/api/projects/One"))
    rectangle(client, 40)
    ok(client.post("/api/projects/Two"))
    assert client.get("/api/design").json()["project"]["name"] == "Two"

    ok(client.post("/api/design/undo"))
    assert shapes(client) == 1
    ok(client.post("/api/design/redo"))
    assert shapes(client) == 2
    ok(client.post("/api/design/undo"))
    ok(client.post("/api/project/save"))

    # The step went into the copy; the first one is as it was left.
    ok(client.post("/api/projects/One/open"))
    assert shapes(client) == 2
    # Other work on the bed: those steps are not about this.
    client.post("/api/design/undo")
    assert shapes(client) == 2
    ok(client.post("/api/projects/Two/open"))
    assert shapes(client) == 1


@pytest.mark.parametrize(
    "body", [{}, {"ids": 5, "output": True}, {"ids": [], "output": None}, {"ids": [], "output": "false"}]
)
def test_switching_asks_for_layers_and_a_yes_or_no(client, body):
    layers = three_layers(client)
    answer = client.post("/api/design/operations/output", json={"ids": layers, **body} if body else body)
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"].startswith("draw.switchLayers")
    assert burning(client) == [True, True, True]
