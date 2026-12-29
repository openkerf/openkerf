"""
Work that is not done twice: the snapshot after an edit, and an edit on a selection.

Counted in calls and not in seconds, so a slow computer does not fail the suite. What the
calls cost, measured on 800 shapes (400 rectangles, 400 paths of two cubics) before this:
the snapshot 200 ms after every edit, and moving everything 260 ms, of which 96 % went into
looking up the same tree 800 times.
"""

import builtins
import math

import pytest
from meerk40t.core.geomstr import Geomstr

from openkerf_api.bridges import path_length, segment_lengths
from openkerf_api.design import DesignReader
from openkerf_api.drawing import Drawing
from openkerf_api.edits import DesignEditor, DesignError, find_nodes


@pytest.fixture
def shapes(kernel):
    for index in range(6):
        kernel.console(f"rect {10 * index}mm 5mm 8mm 8mm\n")
    kernel.console("circle 80mm 80mm 10mm\n")
    kernel.elements.validate_ids()
    return kernel


def ids(kernel):
    return [node.id for node in kernel.elements.elems()]


@pytest.fixture
def walks(shapes, monkeypatch):
    """How often the whole tree is walked from the top."""
    counted = []
    flat = shapes.elements.flat

    def counting(**kwargs):
        counted.append(1)
        return flat(**kwargs)

    monkeypatch.setattr(shapes.elements, "flat", counting)
    return counted


# ------------------------------------------------------------------ looking up


def test_a_selection_is_looked_up_in_one_walk(shapes, walks):
    wanted = ids(shapes)
    walks.clear()

    found = find_nodes(shapes.elements, wanted)

    assert [node.id for node in found] == wanted
    assert len(walks) == 1


@pytest.mark.parametrize("lookup", ["editor", "drawing"])
def test_the_edits_look_their_selection_up_once(shapes, walks, lookup):
    wanted = ids(shapes)
    target = DesignEditor(shapes) if lookup == "editor" else Drawing(shapes)
    walks.clear()

    assert [node.id for node in target._nodes(wanted)] == wanted
    assert len(walks) == 1


def test_the_lookup_keeps_order_repeats_and_the_missing(shapes):
    first, second = ids(shapes)[:2]

    found = find_nodes(shapes.elements, [second, "gone", first, second, None, {"id": first}])

    assert [getattr(node, "id", None) for node in found] == [
        second, None, first, second, None, None]


def test_an_id_that_is_gone_is_still_refused(shapes):
    with pytest.raises(DesignError) as refused:
        DesignEditor(shapes).move([ids(shapes)[0], "gone"], 1, 0)

    assert refused.value.code == "edit.staleElement"


# ------------------------------------------------------------------ the snapshot


@pytest.fixture
def outlines(monkeypatch):
    """How many shapes had their path data written out."""
    counted = []
    as_path = Geomstr.as_path

    def counting(self):
        counted.append(1)
        return as_path(self)

    monkeypatch.setattr(Geomstr, "as_path", counting)
    return counted


def test_an_unchanged_shape_is_not_written_out_again(shapes, outlines):
    reader = DesignReader(shapes)
    first = reader.snapshot()
    assert len(outlines) == 7
    outlines.clear()

    assert reader.snapshot() == first
    assert outlines == []


def test_only_the_moved_shape_is_written_out_and_it_is_right(shapes, outlines):
    reader = DesignReader(shapes)
    reader.snapshot()
    DesignEditor(shapes).move(ids(shapes)[2], 3, 0)
    outlines.clear()

    after = reader.snapshot()

    assert len(outlines) == 1
    # A reader that remembers nothing has to say exactly the same.
    assert after == DesignReader(shapes).snapshot()


def test_what_is_gone_from_the_bed_is_forgotten(shapes):
    reader = DesignReader(shapes)
    reader.snapshot()
    kept = len(reader._outlines)
    shapes.elements.set_emphasis(list(shapes.elements.elems())[:3])
    shapes.console("element delete\n")

    reader.snapshot()

    assert len(reader._outlines) == kept - 3


# ------------------------------------------------------------------ the length


def curves():
    geometry = Geomstr()
    geometry.line(0, 100 + 50j)
    geometry.cubic(100 + 50j, 140 + 300j, 260 - 90j, 400 + 10j)
    geometry.quad(400 + 10j, 500 + 200j, 610 + 0j)
    geometry.arc(610 + 0j, 660 + 50j, 710 + 0j)
    geometry.end()
    geometry.cubic(0j, 0j, 0j, 0j)
    return geometry


def test_the_lengths_are_the_engines_own():
    geometry = curves()

    lengths = segment_lengths(geometry)

    for index in range(geometry.index):
        assert lengths[index] == pytest.approx(abs(geometry.length(index)), rel=1e-4)
    assert path_length(geometry) == pytest.approx(math.fsum(lengths))


def test_a_curve_does_not_go_looking_for_scipy(monkeypatch):
    """The engine imports scipy once per cubic (`geomstr.py:6070`); it is not installed
    with OpenKerf, and a failed import is not remembered: 0.1 ms each, every time."""
    asked = []
    real = builtins.__import__

    def watching(name, *args, **kwargs):
        if name.startswith("scipy"):
            asked.append(name)
        return real(name, *args, **kwargs)

    geometry = curves()
    monkeypatch.setattr(builtins, "__import__", watching)
    path_length(geometry)

    assert asked == []


def test_many_curves_are_all_counted():
    one = Geomstr()
    one.cubic(0j, 140 + 300j, 260 - 90j, 400 + 10j)
    many = Geomstr()
    for _ in range(5000):
        many.cubic(0j, 140 + 300j, 260 - 90j, 400 + 10j)

    assert path_length(many) == pytest.approx(5000 * path_length(one))


def test_a_length_that_is_not_a_number_is_left_out():
    geometry = curves()
    whole = path_length(geometry)
    geometry.cubic(complex(math.nan, 0), 0j, 0j, 1 + 0j)

    assert path_length(geometry) == pytest.approx(whole)
