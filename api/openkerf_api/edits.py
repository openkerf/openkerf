"""
Editing elements: move, resize, rotate, layer assignment, undo, redo.

Element transforms in MeerK40t act on the *emphasized* selection, not on an
argument. Each edit therefore sets emphasis to exactly the nodes it targets and
then runs the console command, so the engine's own selection ends up matching
what the user picked in the browser. Emphasis is a set, so the same code path
handles one element or twenty.

Undo caveat, re-verified against the engine: ids normally *do* survive an undo.
What undo restores is a whole-tree snapshot, so it can land on a state from
before ids were assigned at all — then `validate_ids()` renumbers and hands out
different ids than the client holds. Undo can also step back further than the
last edit (observed: three moves, one undo, two of them gone), so the tree after
an undo is not reliably the tree the client was looking at.

Both are reasons not to trust a held id afterwards, which is why undo/redo
report `ids_invalidated` and the frontend drops its selection instead of
risking a stale id pointing at another element.
"""

import math

from . import effects
from .commands import CommandRunner
from .design import _visual_angle, shapes_burned_by
from .photo_dpi import joins, set_layer_dpi
from .refusals import Refusal, field_label


class DesignError(Refusal):
    """A refusal the user can act on. See `refusals.Refusal` for the code and the values."""


def _finite(value, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as e:
        raise DesignError(
            f"“{field_label(name)}” has to be a number.",
            code="value.notANumber",
            values={"field": name},
        ) from e
    if not math.isfinite(number):
        raise DesignError(
            f"“{field_label(name)}” has to be a number.",
            code="value.notANumber",
            values={"field": name},
        )
    return number


def _positive(value, name: str) -> float:
    number = _finite(value, name)
    if number <= 0:
        raise DesignError(
            f"“{field_label(name)}” has to be greater than zero.",
            code="value.notPositive",
            values={"field": name},
        )
    return number


# The layer kinds that burn an area line by line, and so have a line spacing. The engine
# keeps it as a DPI; on the other kinds it is an ignored key.
FILLS_AN_AREA = ("op raster", "op image")

# The kinds of layer a library setting is about. Twelve mm/s at 65 % on a line and on an
# area are two different burns, so numbers measured on the one say nothing about the other.
# The interface has the same table (`OPERATION_LAYER` in `layers.ts`).
SETTING_LAYERS = {
    "snijden": ("op cut",),
    "graveren-vector": ("op engrave",),
    "graveren-raster": ("op raster", "op image"),
    "markeren": ("op engrave", "op dots"),
}


def fill_dpi(interval_mm) -> int:
    """The DPI a line spacing gives a layer, or the refusal when no layer can burn it."""
    dpi = interval_to_dpi(interval_mm)
    if not 10 <= dpi <= 2000:
        raise DesignError(
            f"A layer cannot burn a line spacing of {float(interval_mm):g} mm. "
            "Change it in this setting to a value between 0.013 and 2.5 mm.",
            code="layer.intervalRange",
            values={"interval": float(interval_mm)},
        )
    return dpi


def interval_to_dpi(interval_mm) -> int:
    """
    The line spacing in the engine's own word for it: 0.1 mm is 254 dpi.

    One conversion, because a setting that comes off a board has to burn the way that
    board burned: its squares are drawn with this number (`testgrid.py`), and applying the
    setting to a layer uses the same one (`apply_settings`).
    """
    return int(round(25.4 / float(interval_mm)))


def _mm(value: float) -> str:
    """Console commands take unit strings; millimetres keep it readable."""
    return f"{value:.4f}mm"


# What a layer will take, in the words a reader uses for it. The engine keeps the list of
# element types per operation class (`_allowed_elements`), which is the authority; this is
# only the naming, and only for the kinds whose list is narrower than "any shape".
_ONLY_TAKES = {"op dots": "point"}

# The names of the layer kinds, as the interface writes them.
_LAYER_KINDS = {
    "op cut": "Cut",
    "op engrave": "Engrave",
    "op raster": "Engrave (raster)",
    "op image": "Image",
    "op dots": "Dots",
}


def _layer_kind(operation) -> str:
    return _LAYER_KINDS.get(str(getattr(operation, "type", "")), "This")


def _takes_only(operation, n: int) -> str:
    """Why a shape did not go in, said in one sentence with a way out."""
    kind = _layer_kind(operation)
    takes = _ONLY_TAKES.get(str(getattr(operation, "type", "")))
    if takes == "point":
        return (
            f"A {kind} layer burns single points, so a point is the only thing it takes; "
            f"{n} shape{'s' if n != 1 else ''} stayed out of it. Place points with the "
            "point tool, or choose another kind of layer for these shapes."
        )
    allowed = ", ".join(
        str(name).replace("elem ", "")
        for name in getattr(operation, "_allowed_elements", ()) or ()
    )
    if allowed:
        return (
            f"A {kind} layer takes only {allowed}; {n} shape"
            f"{'s' if n != 1 else ''} stayed out of it."
        )
    return f"{n} shape{'s' if n != 1 else ''} did not go into this layer."


def _ids(value) -> list[str]:
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)) or not value:
        raise DesignError(
            "Select at least one shape first.",
            code="edit.needsElement",
        )
    return [str(v) for v in value]


def _subpath_count(node) -> int:
    """How many loose pieces a shape has; 0 when there is no geometry."""
    try:
        geometry = (
            node.final_geometry() if hasattr(node, "final_geometry") else node.as_geometry()
        )
        geometry.ensure_proper_subpaths()
        return len(list(geometry.as_subpaths()))
    except AttributeError:
        return 0


def find_nodes(elements, ids) -> list:
    """
    The node behind each id, in the order asked, `None` for an id nothing carries.

    One walk through the tree for the whole selection. The engine's `find_node` walks it
    again for every id, so an edit on a selection cost the square of the design: measured
    on moving 800 shapes, 966,000 nodes visited and 0.25 of the 0.26 s. Like `find_node`,
    the first node with an id is the one that has it.
    """
    ids = list(ids)
    # Anything that is not a string is no id; an unhashable one may not break the lookup.
    missing = {node_id for node_id in ids if isinstance(node_id, str)}
    found = {}
    if missing:
        for node in elements.flat():
            if node.id in missing:
                found[node.id] = node
                missing.discard(node.id)
                if not missing:
                    break
    return [found.get(node_id) if isinstance(node_id, str) else None for node_id in ids]


class DesignEditor:
    def __init__(self, kernel, runner: CommandRunner | None = None):
        self.kernel = kernel
        self.runner = runner or CommandRunner(kernel)

    @property
    def elements(self):
        return self.kernel.elements

    def _node(self, node_id: str):
        return self._nodes([node_id])[0]

    def _nodes(self, node_ids) -> list:
        node_ids = list(node_ids)
        nodes = find_nodes(self.elements, node_ids)
        for node_id, node in zip(node_ids, nodes):
            if node is None:
                raise DesignError(
                    "That shape is no longer there. Select the shapes again.",
                    code="edit.staleElement",
                )
        return nodes

    def _target(self, element_ids, verb: str = "changed") -> list:
        """
        The nodes an edit acts on, emphasised for the engine — and never a locked one.

        Every transform in this class comes through here, which is why the lock is
        checked here and not three times over: a guard you have to remember is a guard
        that gets forgotten on the fourth transform somebody adds.
        """
        # Imported here and not at the top: locking.py takes DesignError from this
        # module, and a module-level import back would be a circle.
        from .locking import refuse_locked

        nodes = self._nodes(_ids(element_ids))
        refuse_locked(nodes, verb)
        self.elements.set_emphasis(nodes)
        return nodes

    # ------------------------------------------------------------ transforms

    def move(self, element_ids, dx_mm, dy_mm) -> dict:
        dx = _finite(dx_mm, "dx_mm")
        dy = _finite(dy_mm, "dy_mm")
        ids = _ids(element_ids)
        self._target(ids, "moved")
        self.runner.run(f"translate {_mm(dx)} {_mm(dy)}")
        return {"ids": ids, "moved": [dx, dy]}

    def resize(self, element_ids, x_mm, y_mm, width_mm, height_mm) -> dict:
        x = _finite(x_mm, "x_mm")
        y = _finite(y_mm, "y_mm")
        width = _positive(width_mm, "width_mm")
        height = _positive(height_mm, "height_mm")
        ids = _ids(element_ids)
        # With several elements the engine resizes their combined bounding box
        # and keeps their relative positions, like dragging a group.
        self._target(ids, "resized")
        self.runner.run(f"resize {_mm(x)} {_mm(y)} {_mm(width)} {_mm(height)}")
        return {"ids": ids, "bounds": [x, y, width, height]}

    def rotate(self, element_ids, angle_deg, absolute: bool = False) -> dict:
        """
        Rotate around the centre of the selection.

        With ``absolute`` the angle is a destination rather than a step, so the
        panel can offer an angle field whose value is a fact instead of a
        running total. The engine has its own ``rotate -a`` for this, but it is
        broken: it applies ``start - target`` where it means ``target - start``,
        so every call doubles the current angle (measured, noted for upstream).
        The delta is therefore computed here, which also keeps the selection
        rigid: one rotation around the shared centre rather than one per node.
        """
        angle = _finite(angle_deg, "angle_deg")
        ids = _ids(element_ids)
        nodes = self._target(ids, "rotated")
        if absolute:
            angles = [_visual_angle(node) for node in nodes]
            known = [value for value in angles if value is not None]
            if not known:
                raise DesignError(
                    "These shapes have no single angle to turn from. Use the steps of "
                    "1° or 90°.",
                    code="edit.mixedAngle",
                )
            spread = max(known) - min(known)
            if spread > 0.01:
                raise DesignError(
                    "These shapes stand at different angles. Turn them with the steps, "
                    "or make their angles equal first.",
                    code="edit.anglesDiffer",
                )
            angle -= known[0]
        angle %= 360.0
        if abs(angle) < 1e-6 or abs(angle - 360.0) < 1e-6:
            return {"ids": ids, "rotated": 0.0, "absolute": bool(absolute)}
        self.runner.run(f"rotate {angle:.4f}deg")
        return {"ids": ids, "rotated": angle, "absolute": bool(absolute)}

    # --------------------------------------------------------------- layers

    def assign(self, element_ids, operation_id: str) -> dict:
        """
        Put elements into an existing operation — a layer in the UI.

        Operations hold ReferenceNodes rather than the elements themselves, so
        this adds a reference; an element can legitimately sit in several
        operations at once.
        """
        operation = self._operation(operation_id)
        nodes = self._nodes(_ids(element_ids))

        added, refused = 0, []
        with self.elements.undoscope("Assign to operation"):
            for node in nodes:
                if self._referenced(operation, node):
                    continue
                operation.add_reference(node)
                # `add_reference` is not a promise. Every operation carries a list of the
                # element types it will take (`_allowed_elements`), and a dots operation
                # takes `("elem point",)` and nothing else (`core/node/op_dots.py:24`), so
                # a rectangle handed to it is dropped without a word. Measured before this
                # was counted: assigning a rectangle to a dots layer answered
                # `200 {"added": 1}` while the layer held nothing — and the user, who was
                # trying exactly that, was left with "it is impossible to add shapes to
                # that layer" and no reason anywhere on screen.
                if self._referenced(operation, node):
                    joins(operation, node)
                    added += 1
                else:
                    refused.append(node)
        self._refresh()
        if refused and not added:
            raise DesignError(
                "This layer cannot hold these shapes, so nothing was changed. Dots "
                "takes only points; Cut and Line engrave take no images. Choose "
                "another layer.",
                code="layer.takesOnly",
            )
        answer = {"operation_id": operation_id, "added": added}
        if refused:
            # Part of a selection landing and part not is not an error — the shapes that
            # fit are in — but it may not be silent either.
            answer["refused"] = len(refused)
            answer["why"] = _takes_only(operation, len(refused))
        return answer

    def unassign(self, element_ids, operation_id: str) -> dict:
        operation = self._operation(operation_id)
        nodes = self._nodes(_ids(element_ids))
        chosen = {id(node) for node in nodes}
        targets = chosen | {
            id(effect)
            for effect, inside in effects.holding(nodes)
            if len(inside) == len(effects.shapes_of(effect))
        }
        # A hatch burns all its shapes or none, so part of them cannot leave the layer.
        # Asked before anything moves, because "removed" would otherwise be untrue.
        for reference in operation.children:
            node = getattr(reference, "node", None)
            if node is None or id(node) in targets:
                continue
            if any(id(shape) in chosen for shape in shapes_burned_by(node)):
                raise DesignError(
                    "This shape shares a hatch or wobble with other shapes in this "
                    "layer. Select those as well, then try again.",
                    code="layer.sharedEffect",
                )

        removed = 0
        with self.elements.undoscope("Remove from operation"):
            for reference in list(operation.children):
                node = getattr(reference, "node", None)
                if node is not None and id(node) in targets:
                    reference.remove_node()
                    removed += 1
            effects.drop_idle(self.elements)
        self._refresh()
        return {"operation_id": operation_id, "removed": removed}

    # --------------------------------------------------------------- splitting

    def split(self, element_ids) -> dict:
        """
        Break paths into their subpaths — one shape per piece.

        A CAD export often holds a whole model in a single ``<path>``: 46
        panels, nothing selectable on its own. The engine has ``subpath`` for
        that. What it leaves behind is the problem: the original node is
        replaced by a group, but every operation that referenced it keeps its
        reference, now pointing at a node that is no longer in the tree.
        Measured in a bare kernel — an engrave layer with one child had three
        after splitting: the two new pieces plus the original. That layer would
        burn the whole path *and* its pieces, so the dead references go here.
        """
        ids = _ids(element_ids)
        nodes = self._nodes(ids)
        splitsbaar = [node for node in nodes if _subpath_count(node) > 1]
        skipped = len(nodes) - len(splitsbaar)
        if not splitsbaar:
            self.elements.set_emphasis(nodes)
            return {"ids": [], "count": 0, "skipped": skipped}

        before = {id(node) for node in self.elements.elems()}
        self.elements.set_emphasis(splitsbaar)
        self.runner.run("element subpath")
        self._drop_dead_references()
        self.elements.validate_ids()
        created = [node for node in self.elements.elems() if id(node) not in before]
        for node in created:
            if effects.wobbled(node):
                effects.leave_layers(node)
        self.elements.set_emphasis(created)
        self._refresh()
        return {
            "ids": [node.id for node in created],
            "count": len(created),
            "skipped": skipped,
        }

    def _drop_dead_references(self) -> int:
        """
        Removing references to elements that are no longer in the tree.

        Only `reference` children: an operation can also have a real child (`effect hatch`),
        and that is not a reference and may stay. And a reference to a hatch is alive as
        long as the hatch is in the tree: counted by the shapes alone, splitting any path
        took every hatch on the bed out of its layer, so it no longer burned.
        """
        levend = {id(node) for node in self.elements.elems()}
        # An effect and not a group: a split path comes back as one, and the layer refers to it.
        levend |= {
            id(node)
            for node in self.elements.elems_nodes()
            if str(node.type).startswith("effect ")
        }
        dropped = 0
        for operation in list(self.elements.ops()):
            for child in list(operation.children):
                if str(getattr(child, "type", "")) != "reference":
                    continue
                node = getattr(child, "node", None)
                if node is None or id(node) not in levend:
                    child.remove_node()
                    dropped += 1
        return dropped

    def apply_settings(
        self,
        operation_id: str,
        speed=None,
        power_percent=None,
        passes=None,
        dpi=None,
        overscan_mm=None,
        bidirectional=None,
        interval_mm=None,
    ) -> dict:
        """
        Write laser settings onto an operation — how a preset lands in the job.

        MeerK40t stores power on a 0–1000 scale, not as a percentage, so a
        preset of 65% becomes 650. Getting that wrong would be a factor of ten
        on a machine that burns.

        A preset for an area carries its line spacing, and the layer keeps that as a DPI.
        Tested at 0.1 mm and applied without it, a layer burned at the 500 dpi it happened
        to have: twice the lines, so twice the heat. A layer that does not fill an area has
        no DPI and leaves it alone.
        """
        operation = self._operation(operation_id)
        if interval_mm and str(operation.type) in FILLS_AN_AREA:
            # Before anything is written: a refusal halfway would leave the speed of one
            # setting beside the DPI of another.
            dpi = fill_dpi(interval_mm)
        applied = {}
        with self.elements.undoscope("Apply preset"):
            if speed is not None:
                operation.speed = _positive(speed, "speed")
                applied["speed"] = operation.speed
            if power_percent is not None:
                percent = _finite(power_percent, "power_percent")
                if not 0 < percent <= 100:
                    raise DesignError(
                        "Power must be above 0 and at most 100 percent.",
                        code="layer.powerRange",
                    )
                operation.power = percent * 10
                applied["power"] = operation.power
            if passes is not None:
                count = int(_positive(passes, "passes"))
                operation.passes_custom = True
                operation.passes = count
                applied["passes"] = count
            if dpi is not None:
                # DPI decides the line spacing of a raster engraving: too high costs hours,
                # too low gives stripes.
                value = _positive(dpi, "dpi")
                if not 10 <= value <= 2000:
                    raise DesignError(
                        "The DPI has to be between 10 and 2000.",
                        code="layer.dpiRange",
                    )
                set_layer_dpi(operation, value)
                applied["dpi"] = value
            if overscan_mm is not None:
                distance = _finite(overscan_mm, "overscan_mm")
                if not 0 <= distance <= 50:
                    raise DesignError(
                        "Overscan has to be between 0 and 50 mm.",
                        code="layer.overscanRange",
                    )
                # In the engine overscan is a length-with-unit, not a number.
                operation.overscan = f"{distance}mm"
                applied["overscan"] = operation.overscan
            if bidirectional is not None:
                operation.bidirectional = bool(bidirectional)
                applied["bidirectional"] = operation.bidirectional
        self._refresh()
        return {"operation_id": operation_id, "applied": applied}

    def _operation(self, operation_id: str):
        operation = self._node(operation_id)
        if not str(operation.type).startswith(("op ", "effect ")):
            raise DesignError(
                "This layer is no longer there. Choose another one.",
                code="layer.gone",
            )
        return operation

    @staticmethod
    def _referenced(operation, node) -> bool:
        return any(getattr(c, "node", None) is node for c in operation.children)

    def _refresh(self):
        """Tell the rest of the engine the tree changed, as the GUI does."""
        if getattr(self.runner, "document", None) is not None:
            self.runner.document.touch()
        self.elements.signal("rebuild_tree", "all")
        self.elements.signal("refresh_scene", "Scene")

    # -------------------------------------------------------------- history

    def undo(self) -> dict:
        self._adjust_the_stack()
        return self._history("undo", self.runner.run("undo"))

    def redo(self) -> dict:
        return self._history("redo", self.runner.run("redo"))

    def _adjust_the_stack(self) -> None:
        """
        One undo has to reverse one change (upstream #3258).

        The stack keeps, per change, the state **before** that change: `undoscope` calls
        `mark()` before anything happens. `Undo.undo()` computes its target as
        `_undo_index - 1` — and does that **before** it calls `validate()`. That is the
        fault, because `validate()` moves `_undo_index` in precisely the case where it goes
        wrong:

        1. It puts a "Last status" safety net on top of the stack and *raises* `_undo_index`
           when it was already at the top. That is exactly the state after a change, so on the
           first step back `undo()` computes with an index from before that rise: one step too
           far.
        2. If the stack thereby exceeds the twenty states it holds (`Undo.levels`), it throws
           the oldest out and **all** the indexes shift by one. The already computed target
           does not shift along, so it then points at the state *after* the one you meant —
           and undoing does nothing at all. Measured: after 25 changes, remove a shape and
           undo, and the shape stayed gone.

        Point 2 was the hole in our own detour. That computed an index itself and passed it as
        `undo <index>`, but ran into exactly the same shift: on a full stack that index pointed
        wrongly as well.

        The solution is one step earlier: call `validate()` ourselves *before* the command goes
        out. After that the safety net is already there, `validate()` inside `undo()` moves
        nothing any more, and `_undo_index - 1` *is* the state from before the last change — on
        a full stack just as much as on an empty one. So we no longer compute anything
        ourselves; we only make sure the engine computes with a stack that no longer shifts out
        from under its hands.
        """
        try:
            self.elements.undo.validate()
        except AttributeError:
            # If the engine changes its stack, we go back to doing it the way it does
            # itself: better one step too far than no undo.
            pass

    def _history(self, action: str, output: list[str]) -> dict:
        # The console reports exhaustion as text rather than an error.
        exhausted = any("No undo available" in line or "No redo" in line for line in output)
        return {
            "action": action,
            "applied": not exhausted,
            # After an undo the tree may predate id assignment, or have jumped
            # back further than one edit; treat held ids as stale either way.
            "ids_invalidated": not exhausted,
            "output": output,
        }
