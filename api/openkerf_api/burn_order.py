"""
Shapes in a layer in the order of the drawing, not in the order of memory addresses.

`Elements.classify` collects the shapes for each layer in a `set()`
(`core/elements/elements.py:3376`, `record_hit`) and adds them to the layer from there.
A set of nodes is ordered by their addresses, so the same file gave another burn order
after every start: measured on one SVG in six processes, equal shapes in equal layers and
four different RD files. Importing, duplicating and pasting all go through it.

The repair is one step after the engine's own: the references this call added are put in
the order in which the shapes were handed in. What was already in the layer keeps its
place, so an order somebody chose is not touched. Installed from our plugin, like
`ruida_speed`, because every route that adds shapes needs it and none should have to
remember it.
"""

from __future__ import annotations

import functools


def install() -> bool:
    """Wrap `classify`; hands back whether anything was changed."""
    from meerk40t.core.elements.elements import Elemental

    original = Elemental.classify
    if getattr(original, "openkerf_burn_order", False):
        return False

    @functools.wraps(original)
    def classify(self, elements, *args, **kwargs):
        if elements is None:
            return original(self, elements, *args, **kwargs)
        elements = list(elements)
        if len(elements) < 2:
            return original(self, elements, *args, **kwargs)
        with self.node_lock:
            before = {id(child) for op in self.ops() for child in op.children}
            answer = original(self, elements, *args, **kwargs)
            handed = reversed(elements) if self.classify_reverse else elements
            place = {id(node): index for index, node in enumerate(handed)}
            for op in self.ops():
                _order(op, before, place)
        return answer

    classify.openkerf_burn_order = True
    Elemental.classify = classify
    return True


def _order(op, before: set, place: dict) -> None:
    """Sort the new references of one layer among the positions they already hold."""
    slots = [
        index
        for index, child in enumerate(op.children)
        if child.type == "reference"
        and id(child) not in before
        and id(child.node) in place
    ]
    if len(slots) < 2:
        return
    fresh = sorted((op.children[index] for index in slots),
                   key=lambda reference: place[id(reference.node)])
    for index, reference in zip(slots, fresh):
        op.children[index] = reference
