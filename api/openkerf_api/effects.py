"""
A hatch or a wobble: what it burns, where it burns, and how it stays one thing.

To the engine an effect is a container in the drawing: it holds the shapes, and a layer
refers to the container. A **hatch** burns its lines beside the shape, which stays in its own
layer. A **wobble** burns *instead of* the outline, and the engine gets that by marking the
shape hidden for as long as the wobble holds it.

That mark is where it went wrong, on every road a shape can take. Measured on a wobbled
rectangle of 40 x 20 mm: saved and opened, it burned nothing, or its plain outline as well
(6387 bytes of RD became 6594 in a cut layer, and 33450 in an area layer); a copy was
invisible and burned nothing; a tile burned the outline too; turning did nothing; and the cut
layer said "1 shape" and cut nothing.

So we do not hide. A shape in a wobble is an ordinary, visible shape that is **not in its own
layer any more**: it burns in the layer of the wobble, and the lists say so because it is so.
`settle` brings what the engine makes, and what older files hold, into that form. The rule
beside it: an effect is in a layer, or it is not there (`drop_idle`).
"""

import re
from copy import copy
from pathlib import Path
from xml.etree import ElementTree

from meerk40t.core.elements.element_types import elem_nodes
from meerk40t.core.geomstr import (
    TYPE_CUBIC,
    TYPE_END,
    TYPE_LINE,
    TYPE_NOP,
    TYPE_POINT,
    TYPE_QUAD,
    Geomstr,
)
from meerk40t.svgelements import Matrix

from .stretching import arcs_to_cubics

WOBBLE = "effect wobble"


def is_effect(node) -> bool:
    return str(getattr(node, "type", "")).startswith("effect ")


def effect_of(node):
    """The effect that burns this shape. The nearest: the engine skips one inside another."""
    parent = getattr(node, "parent", None)
    while parent is not None:
        if is_effect(parent):
            return parent
        parent = getattr(parent, "parent", None)
    return None


def shapes_of(effect) -> list:
    """The shapes this effect burns, by the engine's own rule."""
    return [node for node in effect.affected_children() if not is_effect(node)]


#: How many pieces of line one shape may bring to the bed. A wobble makes ten per
#: millimetre: 1,199 round a rectangle of 40 x 20 mm, 31,999 round one of 1000 x 600.
LINES_LIMIT = 40_000


class _Outline:
    """An outline where the engine expects a shape."""

    def __init__(self, geometry):
        self.geometry = geometry

    def as_geometry(self, **_):
        return self.geometry


def to_machine(kernel) -> Matrix:
    """From the bed to the machine, as a plan takes every shape (`cutplan.preprocess`)."""
    device = kernel.device
    matrix = Matrix(device.view.matrix)
    rotary = getattr(device, "rotary", None)
    if rotary is not None and rotary.active:
        matrix.post_scale(rotary.scale_x, rotary.scale_y)
    return matrix


def lines_of(effect, outline, matrix, length: float | None = None):
    """
    What this effect burns of this outline, as the engine makes it, or None.

    None for an effect whose lines we do not know, and for more pieces than the bed can
    draw. `length` is the length of the outline, to know that beforehand.

    The engine puts the shape in the machine's own units first and makes the lines there, so
    we do that as well and take them back to the bed. On a machine that is mirrored it
    matters: a hatch of 1 mm in a rectangle from 10 to 30.4 mm burns at 10.4 on a GRBL, and
    was drawn at 11.

    A hatch is worked out per shape by the engine as well, so these are its lines. Several
    shapes in one wobble the engine does in one go; then a next shape has the same curls, but
    they begin elsewhere on the circle.
    """
    if effect.type not in ("effect hatch", WOBBLE):
        return None
    one = copy(effect)
    # While something is dragged the engine leaves the lines out.
    one._interim = False
    one.recalculate()
    if effect.type == WOBBLE:
        if length and length > LINES_LIMIT * one._interval:
            return None
    else:
        x0, y0, x1, y1 = outline.bbox()
        # A line per distance at the least, whatever the angle.
        if min(x1 - x0, y1 - y0) * int(one.loops) > LINES_LIMIT * one._distance:
            return None
    there = Geomstr(outline)
    there.transform(matrix)
    one.preprocess(None, matrix, None)
    one.affected_children = lambda: [_Outline(there)]
    if effect.type == WOBBLE:
        lines = Geomstr(one.as_geometry())
    else:
        lines = Geomstr()
        for part in one.as_geometries():
            lines.append(part)
    if lines.index > LINES_LIMIT:
        return None
    lines.transform(~matrix)
    return lines


def path_of(lines) -> str | None:
    """
    Lines as path data in whole units of the engine (1/2580 mm).

    `as_path().d()` writes twelve digits per number: the wobble of a rectangle of
    1000 x 600 mm was 960,879 characters and took 0.36 s. None for a kind of piece we do not
    know.
    """
    arcs_to_cubics(lines)
    out, at = [], None
    for start, a, info, b, end in lines.segments[: lines.index].tolist():
        kind = int(info.real) & 0xFF
        if kind in (TYPE_NOP, TYPE_END, TYPE_POINT):
            continue
        if kind == TYPE_LINE:
            letter, points = "l", (end,)
        elif kind == TYPE_QUAD:
            letter, points = "q", (a, end)
        elif kind == TYPE_CUBIC:
            letter, points = "c", (a, b, end)
        else:
            return None
        x, y = round(start.real), round(start.imag)
        if (x, y) != at:
            out.append(f"M{x} {y}")
        out.append(letter + " ".join(f"{round(p.real) - x} {round(p.imag) - y}" for p in points))
        at = round(end.real), round(end.imag)
    return "".join(out)


def layers_of(node) -> list:
    """The layers that refer to this shape or this effect."""
    return [r.parent for r in getattr(node, "_references", []) if r.parent is not None]


def leave_layers(node) -> int:
    references = [r for r in getattr(node, "_references", []) if r.parent is not None]
    for reference in references:
        reference.remove_node()
    return len(references)


def wobbled(node) -> bool:
    """Whether a wobble burns this shape, in a layer of the wobble."""
    effect = effect_of(node)
    return effect is not None and effect.type == WOBBLE and bool(layers_of(effect))


def holding(nodes) -> list:
    """The effects these shapes are in, each with the ones among them that it burns."""
    found: dict[int, tuple] = {}
    for node in nodes:
        effect = effect_of(node)
        if effect is not None:
            found.setdefault(id(effect), (effect, []))[1].append(node)
    return list(found.values())


def with_their_effects(nodes) -> list | None:
    """
    What to put in a group round these shapes, or None when an effect would be torn apart.

    The engine makes the group where the first shape is. With that one in a hatch, a plain
    shape beside it came under the hatch as well: it was hatched, and in a wobble its own cut
    was gone after a paste. So an effect goes into the group as a whole. Shapes that are all
    in the same effect stay in it, with their group.
    """
    chosen = {id(node) for node in nodes}
    units: dict[int, object] = {}
    for node in nodes:
        unit = parent = node
        while (parent := getattr(parent, "parent", None)) is not None:
            if not is_effect(parent):
                continue
            inside = {id(one) for one in parent.flat(types=elem_nodes)}
            if chosen <= inside:
                break
            if not inside <= chosen:
                return None
            unit = parent
        units.setdefault(id(unit), unit)
    return list(units.values())


def dissolve(effect) -> None:
    """Take the effect away and leave its shapes where they are."""
    leave_layers(effect)
    children = list(effect.children)
    if children:
        effect.insert_siblings(children, below=False)
    effect.remove_node()


def _all(elements) -> list:
    return [node for node in elements.elems_nodes() if is_effect(node)]


def drop_idle(elements) -> None:
    """
    An effect in no layer burns nothing, and one without shapes neither: take them away.

    Without this one, removing the layer of a wobble left the wobble itself behind: it came
    back as soon as the shape was put in a layer, and kept out every other effect.
    """
    for effect in _all(elements):
        if not layers_of(effect) or not list(effect.flat(types=elem_nodes)):
            dissolve(effect)


def settle(elements) -> None:
    """
    Every effect in the form of this module: nothing hidden, and a wobble in the place of the
    outline. For what the engine just made and for what a file just brought in.
    """
    for effect in _all(elements):
        if not getattr(effect, "autohide", False):
            continue
        effect.autohide = False
        for node in effect.flat(types=elem_nodes):
            if effect_of(node) is effect:
                node.hidden = False
        take_the_place(effect)
    drop_idle(elements)


def take_the_place(effect) -> None:
    """The shapes of a wobble out of their own layers: the wobble burns instead."""
    if effect.type == WOBBLE and layers_of(effect):
        for node in shapes_of(effect):
            leave_layers(node)


def alike(effect, nodes):
    """These shapes in an effect of their own with the same settings, in no layer yet."""
    fresh = copy(effect)
    fresh.id = None
    fresh._emphasized = fresh._selected = False
    parent = nodes[0].parent
    while is_effect(parent):
        parent = parent.parent
    parent.add_node(fresh)
    fresh.append_children(list(nodes))
    fresh.altered()
    return fresh


def revive(path) -> None:
    """
    Shapes that a wobble hid, visible again in the file, before the engine reads it.

    Projects from before this module carry the mark. The engine's reader takes such a shape
    for hidden work, puts it apart from the drawing and out of its layer, and the project
    came back without it.
    """
    path = Path(path)
    if path.suffix.lower() != ".svg":
        return
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return
    if 'type="effect ' not in source or 'visibility="hidden"' not in source:
        return
    try:
        tree = ElementTree.fromstring(source)
    except ElementTree.ParseError:
        return
    shapes = {
        inside.get("id")
        for group in tree.iter()
        if str(group.get("type")).startswith("effect ") and group.get("autohide") == "True"
        for inside in group.iter()
        if inside.get("visibility") == "hidden"
    }

    def visible(tag):
        text = tag.group(0)
        name = re.search(r'\sid="([^"]*)"', text)
        if name is None or name.group(1) not in shapes:
            return text
        text = text.replace(' visibility="hidden"', "", 1)
        return text.replace(' hidden="True"', ' hidden="False"', 1)

    path.write_text(
        re.sub(r'<[^<>]*\svisibility="hidden"[^<>]*>', visible, source), encoding="utf-8"
    )
