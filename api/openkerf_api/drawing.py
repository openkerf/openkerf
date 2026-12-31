"""
Drawing elements and managing layers.

The basics a laser app cannot do without: put a shape or a line of text on the
bed, remove it again, duplicate it, and create the operations that decide how it
is burned.

Everything goes through console commands so the engine stays the single source
of truth — including its automatic classification, which is wanted here: a new
red shape should land in the cut layer by itself.
"""

import colorsys
import math
import re
from contextlib import contextmanager
from copy import copy

from . import effects
from .commands import CommandRunner, plan_seconds, turning_seconds
from .design import _xy, effects_only, operation_label, outermost_group, shapes_in
from .edits import (
    FILLS_AN_AREA,
    SETTING_LAYERS,
    DesignError,
    _finite,
    _layer_kind,
    _positive,
    _takes_only,
    interval_to_dpi,
)
from .looking import LookingFonts, picture, wanted
from .palette import LOOKS_THE_SAME, colour_distance, normalise
from .photo_dpi import burned_dpi, joins, set_layer_dpi
from .picture import Photos
from .refusals import fault, note
from .series import require_known_columns
# `LABEL_LAYER` is re-exported through this module rather than merely imported:
# `api/tests/test_import_hygiene.py` reads it from here.
from .testgrid import BOARD_LAYERS, LABEL_LAYER  # noqa: F401

# What a shape needs, and the console command that draws it. Millimetres in,
# because that is what the user sees.
SHAPES = {
    "rect": ("x_mm", "y_mm", "width_mm", "height_mm"),
    # One spot, and the only thing a Dots layer will burn. Until this existed the app
    # offered a Dots layer that nothing in the app could ever fill: measured, `type:
    # "point"` answered 409 "Choose from circle, ellipse, line, rect, text" while the
    # layer kind sat in the list beside the other four.
    "point": ("x_mm", "y_mm"),
    "ellipse": ("cx_mm", "cy_mm", "rx_mm", "ry_mm"),
    "circle": ("cx_mm", "cy_mm", "r_mm"),
    "line": ("x1_mm", "y1_mm", "x2_mm", "y2_mm"),
    "text": ("x_mm", "y_mm"),
}

# Extras for text, all optional.
TEXT_OPTIONS = {
    "font": str,
    "font_size_mm": float,
    "spacing": float,
}

# Library operation names map onto MeerK40t's own console commands.
# Which element types a layer kind will hold, for the kinds whose list is narrower than
# "any shape". The engine is the authority — every operation class carries
# `_allowed_elements`, and `op dots` sets it to `("elem point",)`
# (`core/node/op_dots.py:24`) — but that list only exists once the node does, and this
# question is asked *before* the new layer is made. Kept to the one narrow kind on purpose:
# a table of everything would drift away from the engine without anybody noticing.
NARROW_LAYERS = {"dots": ("elem point",)}
# And the kinds that burn a hatch or a wobble: those are lines, and only these follow a line.
EFFECT_LAYERS = ("cut", "engrave")


def _may_hold(kind: str, node) -> bool:
    if str(getattr(node, "type", "")).startswith("effect "):
        return kind in EFFECT_LAYERS
    allowed = NARROW_LAYERS.get(kind)
    return allowed is None or str(getattr(node, "type", "")) in allowed


def _refuse_effects(kind: str, nodes) -> None:
    """A hatch or a wobble that would vanish from what burns, without a word."""
    if any(
        str(getattr(node, "type", "")).startswith("effect ") and not _may_hold(kind, node)
        for node in nodes
    ):
        raise DesignError(
            "This layer burns a hatch or wobble, and only Cut and Line engrave can do "
            "that. Choose one of those two.",
            code="layer.effectNeedsLines",
        )


OPERATIONS = {
    "cut": "cut",
    "engrave": "engrave",
    "raster": "raster",
    "image": "imageop",
    "dots": "dots",
}

# The node type that belongs to each layer kind — needed to find an existing layer of
# the requested kind again instead of creating another one.
_OPERATION_TYPES = {
    "cut": "op cut",
    "engrave": "op engrave",
    "raster": "op raster",
    "image": "op image",
    "dots": "op dots",
}


def _mm(value: float) -> str:
    return f"{value:.4f}mm"


#: A placeholder in a line of text: one opening brace, a name, one closing brace.
#: The engine's own pattern is `\{[^}]+\}` (`meerk40t/core/wordlist.py:_BRACKETS`), which
#: is why a doubled brace is not an escape: it matches the inner pair and leaves the outer
#: brace standing. This one refuses to look inside a second brace, so that a doubled brace
#: is left over for `_check_placeholders` to see.
_PLACEHOLDER = re.compile(r"\{([^{}]*)\}")


def _check_placeholders(text: str, columns=None) -> None:
    """
    Three ways a curly bracket in a line of text burns something nobody asked for.

    A brace marks a placeholder: the engine substitutes `{name}` out of its wordlist on
    every render (`meerk40t/extra/hershey.py:355` and `:504`) and again while the plan is
    being built (`core/cutplan.py:325`). That is a feature, and this function is not here
    to take it away. It is here for the two shapes of it that cannot come out right,
    because in both the machine burns something the screen never showed.

    **A brace that does not open and close once.** There is no escape in the engine's
    syntax, so a bracket cannot be asked for as a bracket. Measured on the engine's own
    `wordlist_translate`: `'a {{name}}'` renders `'a }'` and `'{{name}'` renders `''` —
    the inner pair is read as a key nobody has and deleted, and what is left of the outer
    braces is what gets engraved. A lone `'{name'` survives as itself, which is the same
    mistake pointing the other way: the reader meant a name from the list and gets three
    letters more than they meant. `'{}'` is the same story with nothing in it: the engine's
    pattern needs a character between the braces, so both brackets go on the workpiece.
    Refusing costs a user who really wants a bracket on the workpiece; letting it through
    costs a plate.

    **A placeholder that counts backwards.** `fetch_value` guards only the upper bound
    (`core/wordlist.py:263-269`), so a negative offset walks off the front of the list and
    into the list's own bookkeeping. Measured with a three-name list standing on its first
    row: `{name#-1}` engraves `2` (the row pointer) and `{name#-2}` engraves `1` (the type
    field), both as real geometry on a real node. One row further along it silently reads a
    different row instead, which is worse rather than better: there is no offset here that
    means what it says.

    **A placeholder the attached list cannot fill.** The rule for that one lives in
    `series.py`, because it is the list that knows: `columns` holds the column names of
    the attached list, or `None` when nobody can say. See `series.require_known_columns`
    for the measurement, and for why `None` lets a placeholder through — in short, a
    design may be drawn before the spreadsheet arrives.
    """
    # Take out every well-formed placeholder and see which braces are left standing.
    # Anything left is a brace that does not pair up, and the engine will either swallow
    # text around it or burn it as a literal bracket.
    remainder = _PLACEHOLDER.sub("", text)
    names = _PLACEHOLDER.findall(text)
    if "{" in remainder or "}" in remainder or any(not n.strip() for n in names):
        raise DesignError(
            "Curly brackets can only stand around a column name, once each. They "
            "cannot be burned as text.",
            code="draw.bracesInText",
        )
    for name in names:
        # The engine's own reading of the modifier, kept deliberately identical to
        # `core/wordlist.py:518-531`: a `#` after the first character, and a sign that
        # makes the number an offset from the current row rather than a row of its own.
        key = name.lower().strip()
        hash_at = key.find("#")
        if hash_at <= 0:
            continue
        modifier = key[hash_at + 1 :]
        if not modifier.startswith(("+", "-")):
            continue
        try:
            offset = int(modifier)
        except ValueError:
            # The engine reads an unparsable offset as zero, so it is not backwards.
            continue
        if offset < 0:
            raise DesignError(
                "A column in a text cannot count back. Use the current row or a later "
                "one.",
                code="draw.backwardsPlaceholder",
            )
    # Last, because the two above are about the text alone and hold whether a list is
    # attached or not. This one is an opinion of the list's, and a text that is malformed
    # is worth saying so about before its columns are looked up.
    require_known_columns(text, columns)


def _passes_of(node) -> int:
    """
    How many times the machine is really going to do this layer.

    Not the `passes` field but `implicit_passes`: the engine ignores the field as long as
    `passes_custom` is off (`core/parameters.py:401`), so a layer with `passes = 3` and
    that flag off burns once. Measured on a test board that had "2 passes" on its caption
    and did one — and the pre-flight and the panel both reported 2, because they read the
    field.
    """
    number = getattr(node, "implicit_passes", None)
    if number is None:
        number = getattr(node, "passes", None)
    try:
        return max(int(number), 1)
    except (TypeError, ValueError):
        return 1


def _left_out(node, refusal) -> dict:
    return {"id": node.id, "error": refusal}


def _said(left_out) -> list[dict]:
    """
    The shapes an edit leaves as they are, each with its reason.

    The reason comes with its code and values like a refusal, so that the interface can say
    it in the reader's language.
    """
    return [
        {
            "id": one["id"],
            "reason": str(one["error"]),
            "code": one["error"].code,
            "values": one["error"].values or {},
        }
        for one in left_out
    ]


def _number(value):
    """A number, or nothing. The engine sometimes hands a string or numpy here."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class Drawing:
    def __init__(self, kernel, runner: CommandRunner | None = None):
        self.kernel = kernel
        self.runner = runner or CommandRunner(kernel)
        # Layers made by hand, so that they stay visible while they are empty.
        self.user_operations: set[str] = set()
        self.photos = Photos()
        self._looking_fonts = LookingFonts()
        # A callable that hands back the operations of test grids; those are locked
        # because their values *are* the sweep.
        self.grid_operations = lambda: {}
        # What a palette colour did on this machine before (decision B2). The server
        # hangs the real memory in here; tested in isolation there is nothing.
        self.color_memory = lambda color: None
        # The setting of the material in the machine, for a kind of layer; and what puts it
        # on one. The server hangs both in here.
        self.setting_for = lambda layer_type: None
        self.use_setting = lambda operation_id, preset: None
        # The user's zero point (gap J12). The server hangs `MachineControl.origin` in
        # here; without it there is no zero point and nothing changes about where the work
        # goes.
        self.origin = lambda: None
        # Was there a whole group on the clipboard? See `clipboard_paste`.
        self._clipboard_group = False
        # The list a series burns from. Bound by the server after both exist, because
        # `ApiServer` builds this object first — the `Series` spools through the command
        # runner this one already owns, so a constructor argument would mean building the
        # two in the other order and handing the runner around twice.
        #
        # `None` is a working state and not a missing dependency: a `Drawing` on its own
        # has no opinion about which columns exist, which is exactly the answer a text
        # with a placeholder in it should get from a layer that cannot know. Every test
        # that builds a bare `Drawing` therefore keeps working, and so does an OpenKerf
        # embedded somewhere that never wires a series up.
        self.series = None
        #: Where the numbers of a layer came from (`provenance.py`); in the project file too.
        self.provenance = None

    @property
    def elements(self):
        return self.kernel.elements

    def _columns(self):
        """
        The columns a placeholder may name, or None when this layer cannot say.

        Both doors into a text — `_command` when one is placed, `update_text` when one is
        edited — ask here, so there is one answer and not two that agree today.
        """
        return None if self.series is None else self.series.columns()

    # --------------------------------------------------------------- elements

    def create_path(self, points, closed: bool = False, label=None) -> dict:
        """
        A free path from separate points — the pen.

        A point's numbers describe the segment *arriving* at it, exactly as SVG path data
        does, so there is never a question which of the two segments at a point a handle
        belongs to:

        - `[x, y]` — a straight corner.
        - `[x, y, cx, cy]` — a quadratic curve through one control point.
        - `[x, y, c1x, c1y, c2x, c2y]` — a cubic, `c1` leaving the previous point and `c2`
          arriving at this one. A pen drag makes two handles and not one, so without this
          form the pen could only draw quads, and then a dragged handle at both ends of a
          segment had nowhere to go.

        With `closed` the first point's own numbers describe the closing segment — it is
        the only segment that arrives at point one.

        The geometry goes straight into the element tree. The engine's `path` command
        scales its d-string, and then a path of 10 cm draws itself tens of metres wide.
        """
        from meerk40t.core.geomstr import Geomstr
        from meerk40t.core.units import UNITS_PER_MM

        cleaned = []
        for point in points or []:
            if not isinstance(point, (list, tuple)) or len(point) not in (2, 4, 6):
                raise DesignError(
                    "A point is [x, y], [x, y, cx, cy] or [x, y, c1x, c1y, c2x, c2y].",
                    code="draw.pointShape",
                )
            cleaned.append([_finite(value, "point") for value in point])
        if len(cleaned) < 2:
            raise DesignError(
                "A path needs at least two points.",
                code="draw.needsTwoPoints",
            )

        def at(values, index=0):
            return complex(
                values[index] * UNITS_PER_MM, values[index + 1] * UNITS_PER_MM
            )

        geometry = Geomstr()
        pairs = list(zip(cleaned, cleaned[1:]))
        if closed:
            pairs.append((cleaned[-1], cleaned[0]))
        for start, end in pairs:
            if len(end) == 6:
                geometry.cubic(at(start), at(end, 2), at(end, 4), at(end))
            elif len(end) == 4:
                geometry.quad(at(start), at(end, 2), at(end))
            else:
                geometry.line(at(start), at(end))

        self.stand_apart()
        before_ops = {id(o) for o in self.elements.ops()}
        with self.elements.undoscope("Draw path"):
            node = self.elements.elem_branch.add(
                geometry=geometry,
                type="elem path",
                stroke=self.elements.default_stroke,
                stroke_width=self.elements.default_strokewidth,
                label=label,
            )
            self.elements.validate_ids()
            # A drawn shape lands in a layer, and a pen path is a drawn shape. It did not:
            # measured, a pen path came back with `operation_ids []` and the "no layer"
            # stroke #e5484d, so it drew itself grey-dotted on the bed and burned nothing.
            # Inside the same undoscope, for the same reason as in `create`: laying down a
            # shape is one step, so one undo.
            self._file_drawn(node, before_ops, closed=closed)
        self.elements.set_emphasis([node])
        self._refresh()
        return {"ids": [node.id], "type": node.type}

    def create(self, kind: str, **fields) -> dict:
        if kind not in SHAPES:
            raise DesignError(
                f"Unknown shape: {kind}. Choose from {', '.join(sorted(SHAPES))}.",
                code="draw.unknownShape",
                values={"kind": kind, "known": ', '.join(sorted(SHAPES))},
            )
        values = {}
        for name in SHAPES[kind]:
            positive = name.startswith(("width", "height", "r", "rx", "ry"))
            values[name] = (
                _positive(fields.get(name), name)
                if positive
                else _finite(fields.get(name), name)
            )
        # Before anything is drawn: a refusal leaves the bed as it was.
        if kind == "text" and fields.get("burn") is not None:
            self._text_kinds(fields["burn"])

        self.stand_apart()
        before = {id(n) for n in self.elements.elems()}
        before_ops = {id(o) for o in self.elements.ops()}
        # Drawing *and* putting it in a layer within the same action: laying down a
        # shape is one step, so one undo. If finding the layer fell outside it, the first
        # `undo` would only remove that layer and the shape would stay.
        with self.elements.undoscope(f"Draw {kind}"), self._keep_last_font():
            row = self._command(kind, values, fields)
            if row is None:
                self._add_point(values)
            else:
                self.runner.run(row)
            created = [n for n in self.elements.elems() if id(n) not in before]
            if created:
                self.elements.validate_ids()
                into = None
                if kind == "text" and fields.get("burn") is not None:
                    into = self._layer_for_text(fields["burn"], created[0].as_geometry())
                    # Made with the values of its own kind; what the colour did before was
                    # perhaps cutting.
                    before_ops.add(id(into))
                for node in created:
                    self._file_drawn(
                        node, before_ops, closed=kind in ("rect", "ellipse", "circle"), into=into
                    )
                self._seed_from_memory(before_ops)
        if not created:
            raise fault("The engine drew nothing.")

        self.elements.set_emphasis(created)
        self._refresh()
        return {"ids": [n.id for n in created], "type": created[0].type}

    def _add_point(self, values: dict) -> None:
        """
        One point on the bed, as a node, because the engine has no command for it.

        `elem point` is what a Dots layer burns, and the engine's own writer and reader
        both know the type (`core/elements/element_types.py:31`, `core/svg_io.py`), so a
        point saves and reopens like any other shape. It carries a stroke for one reason:
        the layer a fresh shape lands in is decided on its stroke colour
        (`_own_layer`), and a point without one would land nowhere.
        """
        from meerk40t.core.units import UNITS_PER_MM

        self.elements.elem_branch.add(
            type="elem point",
            x=values["x_mm"] * UNITS_PER_MM,
            y=values["y_mm"] * UNITS_PER_MM,
            stroke=self.elements.default_stroke,
            stroke_width=self.elements.default_strokewidth,
        )

    @contextmanager
    def _keep_last_font(self):
        """
        Placing one text must not decide what the next one is set in.

        `create_linetext_node` writes the typeface it used into `context.last_font`
        unconditionally (`meerk40t/extra/hershey.py:492`), and a `linetext` without `-f`
        reads that setting back (`hershey.py:894`). So one text placed in a chosen font
        becomes the app-wide default for every text after it, in this document and in the
        next one. Measured before this guard: with `last_font` standing on NewYork.ttf a
        text without a font came out in NewYork.ttf; after one text placed with
        `-f "meerk40t.jhf"` the very same request came out in meerk40t.jhf. That is how a
        test board once came out in Apple Chancery.

        Same guard and same reason as `testgrid.py:_text`, with one difference worth
        stating: there the font is ours and obviously nobody's preference, here it is the
        user's own choice. Restoring it is still right, because the choice belongs to the
        text they made it on. A request that names no font should get the document's font,
        not a souvenir of the last shape somebody drew.
        """
        root = self.kernel.root
        root.setting(str, "last_font", "")
        previous = root.last_font
        try:
            yield
        finally:
            root.last_font = previous

    def current_layer(self):
        """
        The layer new work goes to: the one that was chosen, as long as it is there in the
        colour for new work, and otherwise the first one in that colour.

        Two layers can share a colour. Measured with an area layer chosen beside a cut layer
        in the same red: the row of the area was in hand, and the rectangle was cut.
        """
        try:
            colour = normalise(str(self.elements.default_stroke.hexrgb))
        except (AttributeError, TypeError, ValueError):
            return None
        same = [op for op in self.layers_in_the_list() if self._usable_color(op) == colour]
        return next((op for op in same if op.id == self._layer_chosen), same[0] if same else None)

    #: What a new text may be for, and the kinds of layer that do that.
    TEXT_LAYERS = {"engrave": ("op raster", "op engrave"), "cut": ("op cut",)}

    def _text_kinds(self, burn) -> tuple:
        if burn not in self.TEXT_LAYERS:
            raise DesignError(
                f"Unknown choice for a text: {burn}. Choose from "
                f"{', '.join(sorted(self.TEXT_LAYERS))}.",
                code="draw.textBurn",
                values={"kind": str(burn), "known": ", ".join(sorted(self.TEXT_LAYERS))},
            )
        return self.TEXT_LAYERS[burn]

    def _text_layer(self, burn, geometry):
        """
        Where a new text goes: the layer, or None when there is none yet, and its kind.

        A text in the layer in hand was cut whenever that layer cuts: measured, "Hallo Jan"
        in a drawing with one cut layer landed there at 12 mm/s and 75 %, and the letters fall
        out of the sheet. So the text says what it is for. The layer in hand stays when it does
        that; otherwise the first one that does. Letters with an inside look for an area layer
        first, because their outline alone is seldom what somebody means by engraving; those
        of a single-line font have nothing to fill. A layer that is on goes before one that is
        off: in an off one the text does not burn, and the page then says so.
        """
        from .nodes import Nodes

        kinds = self._text_kinds(burn)
        if burn == "engrave" and not Nodes(self.kernel).closed(geometry):
            kinds = ("op engrave",)
        fit = [op for kind in kinds for op in self.layers_in_the_list() if op.type == kind]
        current = self.current_layer()
        if current is not None and current.type in kinds:
            fit.insert(0, current)
        layer = next((op for op in fit if op.output), fit[0] if fit else None)
        return (layer, layer.type) if layer is not None else (None, kinds[0])

    def _layer_for_text(self, burn, geometry):
        """The layer of `_text_layer`, made when it is not there: engraving before the first cut."""
        layer, kind = self._text_layer(burn, geometry)
        if layer is not None:
            return layer
        layer = self._operation(self.create_operation(kind.replace("op ", "", 1))["id"])
        if burn == "engrave":
            cut = next((op for op in self.layers_in_the_list() if op.type == "op cut"), None)
            if cut is not None and layer.parent is cut.parent:
                cut.insert_sibling(layer, below=False)
        return layer

    def _file_drawn(self, node, before_ops: set, closed: bool = False, into=None) -> None:
        """
        A shape that was just drawn, in the current layer when that can hold it; or `into`
        the layer that was asked for.

        The engine only looks for a line layer. Measured with an area layer in the colour
        for new work, where the strip says "Your next drawing goes on" that layer: a
        rectangle got a new line layer beside it, in the same colour. In an area layer a
        closed shape is filled as well (see `fill`): without it only its outline burns, and
        nobody draws in an area layer for that. A text counts as closed when its letters
        have an inside; those of a single-line font do not.
        """
        from meerk40t.svgelements import Color

        from .nodes import Nodes

        current = into or self.current_layer()
        if current is None or node.type not in getattr(current, "_allowed_elements", ()):
            self._single_layer(node)
            return
        if effects.wobbled(node):
            effects.leave_layers(node)
            return
        if [r.parent for r in getattr(node, "_references", []) if r.parent] == [current]:
            return
        effects.leave_layers(node)
        current.add_reference(node)
        if into is not None and self._usable_color(into):
            # The colour of its layer, or the next classification moves it.
            node.stroke = Color(self._usable_color(into))
        if current.type == "op raster" and node.type in self.FILLABLE:
            if closed or Nodes(self.kernel).closed(node.as_geometry()):
                node.fill = Color(self._shape_color(node))
        for op in list(self.elements.ops()):
            if id(op) not in before_ops and not op.children:
                op.remove_node()

    def _single_layer(self, node) -> None:
        """
        A fresh shape should land in one layer, not in two — and never in a test board's
        layer.

        The engine's classification looks at the stroke colour, and several operations can
        claim the same colour. Then the same rectangle is in a cut *and* an engrave layer,
        and burns twice — the second time often at 100%. Exactly the trap that caught the
        test grid earlier. Putting an element in several layers stays possible, but then
        because somebody chooses it.

        A test board's layers do not count as candidates. The label layer carries the
        engine's default colour (#0000ff) and is *not* in the palette strip under the
        canvas, so a shape that lands in it is work that disappears: invisible in the
        strip, and burned at 80 mm/s @ 30% because that is a caption's setting. Measured:
        in a document where the user had thrown their own layers away, *every* new shape
        fell into "Grid labels".
        """
        references = [
            reference
            for reference in list(getattr(node, "_references", []))
            if reference.parent is not None
        ]
        if effects.wobbled(node):
            effects.leave_layers(node)
            return
        own = [r for r in references if not self._is_board_layer(r.parent)]
        # Only board layers? Then this shape does not belong there anyway, and there is
        # no alternative among the references either: strip them all, and through its own
        # stroke colour the shape gets a real layer.
        keep = own[:1]
        for extra in references:
            if extra not in keep:
                extra.remove_node()
        if not keep:
            self._own_layer(node)

    def settle_import(self, before_ops: set, before_nodes: set, own_settings=True) -> dict:
        """
        Every shape a file brought in in exactly one layer, and no layer twice.

        The engine's classification does two things on an import that a user never wants.
        It classifies the file's `<g>` groups as well as their shapes, and a group matches
        no layer, so it gets a fresh one from the defaults (pass 3 of `Elements.classify`)
        — unless a layer of that type, colour *and speed* already exists. Once the user has
        set their own speed that check fails, and a second "Standard-Raster" at 150 mm/s
        or "Cut" at 1 mm/s appears. From then on every filled shape lands in every raster
        layer and every red one in every red cut layer, because those classifications do
        not stop at the first match.

        So: a layer the import made beside an existing one of the same kind and colour is
        folded into that one; then each new shape keeps one layer (`_single_layer`); a
        layer the import made and left empty goes. What still has no layer is classified
        once more, and what even then has none is reported by id — the canvas already
        draws such a shape as burning nothing.

        `own_settings`: the file says how its layers burn. Otherwise the numbers of a layer
        it made are the engine's, and the material on the sheet knows better.
        """
        ops = list(self.elements.ops())
        old = [
            op
            for op in ops
            if id(op) in before_ops
            and str(op.type).startswith("op ")
            and not self._is_board_layer(op)
        ]
        # The layers the user sees first, the engine's empty reserve after.
        old.sort(key=lambda op: 0 if self._plain_layer(op) else 1)
        fresh = [op for op in ops if id(op) not in before_ops]
        for op in fresh:
            twin = next((o for o in old if self._same_layer_kind(op, o)), None)
            if twin is None:
                continue
            for reference in list(op.children):
                if reference.type != "reference":
                    continue
                node = reference.node
                reference.remove_node()
                if twin not in self._layers_of(node):
                    twin.add_reference(node)

        shapes = [
            node
            for node in self.elements.elems()
            if id(node) not in before_nodes and str(node.type).startswith("elem ")
        ]
        for node in shapes:
            self._single_layer(node)
        loose = [
            node
            for node in shapes
            if not self._layers_of(node) and not effects.wobbled(node)
        ]
        if loose and getattr(self.elements, "classify_new", True):
            self.elements.classify(loose)
            for node in loose:
                self._single_layer(node)

        for op in fresh:
            if op.parent is not None and not op.children:
                op.remove_node()
        if not own_settings:
            self.elements.validate_ids()
            for op in fresh:
                if op.parent is not None and str(op.type).startswith("op "):
                    self.start_from_the_material(op)
            for node in shapes:
                for op in self._layers_of(node):
                    joins(op, node)
        return {
            "unassigned": [
                n.id for n in shapes if not self._layers_of(n) and not effects.wobbled(n)
            ]
        }

    def dissolve_colour_groups(self, before_nodes: set) -> int:
        """
        Take away the groups a file only used to colour its shapes; keep real groups.

        The engine reads every `<g>` into a group, and a selection takes a whole group.
        Drawing programs and scripts often wrap all shapes of one colour in a single
        `<g fill="#0000ff">` or `<g stroke="#ff0000">` — the user's lasercut files do
        exactly that, two per file — and then clicking one letter selected all 94 letters
        on the sheet, and a window drawn around one part selected nothing.

        Telling the two apart: a colour wrapper carries a colour of its own (the engine
        keeps the `<g>`'s fill and stroke on the group node) and holds only shapes, no
        further groups; an Inkscape layer (`inkscape:groupmode="layer"`) is never a part
        either. A group with no colour of its own, or one that holds groups, is kept: that
        is how a drawing program writes a part made of several shapes.
        """
        groups = [
            node
            for node in self.elements.elems_nodes()
            if node.type == "group"
            and id(node) not in before_nodes
            and node.parent is not None
            and (self._is_layer_group(node) or self._is_colour_wrapper(node))
        ]
        if not groups:
            return 0
        with self.elements.node_lock:
            # Innermost first, so a layer's colour wrappers go before the layer does.
            for group in reversed(groups):
                group.insert_siblings(list(group.children), below=False, fast=True)
                group.remove_node()
        self.elements.signal("rebuild_tree", "elements")
        return len(groups)

    @staticmethod
    def _is_layer_group(group) -> bool:
        """An Inkscape layer, by the attribute the engine keeps from the `<g>`."""
        return any(
            str(key).endswith("groupmode") and str(value) == "layer"
            for key, value in vars(group).items()
        )

    def _is_colour_wrapper(self, group) -> bool:
        """A group with a colour of its own around nothing but shapes."""
        own_colour = any(
            self.elements._valid_color(getattr(group, side, None))
            for side in ("fill", "stroke")
        )
        children = list(group.children)
        return (
            own_colour
            and bool(children)
            and all(str(child.type).startswith("elem ") for child in children)
        )

    @staticmethod
    def _layers_of(node) -> list:
        """The layers a shape is in."""
        return [r.parent for r in getattr(node, "_references", []) if r.parent is not None]

    def _same_layer_kind(self, made, existing) -> bool:
        """
        Would a user call these two the same layer? Same type and the same colour.

        A raster layer's colour decides nothing unless `classify_fill` is on: every filled
        shape goes to every raster layer. So two raster layers are the same kind whatever
        their colour, and folding the import's one into the user's is what keeps the
        user's speed and power on the new shapes.
        """
        if made.type != existing.type:
            return False
        if made.type in ("op raster", "op image") and not getattr(
            self.elements, "classify_fill", False
        ):
            return True
        colour = normalise(str(getattr(made, "color", "") or "")[:7])
        return colour is not None and colour == normalise(
            str(getattr(existing, "color", "") or "")[:7]
        )

    def start_from_the_material(self, operation) -> bool:
        """
        A new layer starts at what the library knows for the material on this sheet.

        Before what its colour did last time: that is habit, and it may have been on
        something else. A setting that cannot be put on it leaves the layer as it is.
        """
        try:
            preset = self.setting_for(str(operation.type))
            if preset is None:
                return False
            self.use_setting(operation.id, preset)
        except DesignError:
            return False
        return True

    def _own_layer(self, node) -> None:
        """
        Give a shape without a layer one, on its own stroke colour.

        A point is the exception, and not for tidiness: `op cut._allowed_elements` does not
        list `elem point` (`core/node/op_cut.py:46`) and neither does engrave or raster, so
        the colour route can only ever hand a point to a layer that drops it. Measured
        before this: a fresh point ended with `operation_ids []` beside a brand-new cut
        layer holding nothing — a shape on the bed that no layer would take and nothing
        said so. A Dots layer is the only kind that burns one, so that is where it goes.
        """
        if str(getattr(node, "type", "")) == "elem point":
            self._dots_layer().add_reference(node)
            return
        colour = normalise(str(getattr(node, "stroke", "") or "")[:7])
        if colour is None:
            return
        try:
            # The same memory as with the palette swatch (decision B2): a fresh layer
            # starts at what this colour did on this machine before.
            remembered = None
            try:
                remembered = self.color_memory(colour)
            except Exception:
                pass
            layer = self.layer_for_color(colour, remembered)
        except DesignError:
            return
        self._operation(layer["id"]).add_reference(node)

    def _dots_layer(self):
        """The Dots layer to put points in — the first one there is, or a new one."""
        for operation in self.elements.ops():
            if str(getattr(operation, "type", "")) == "op dots" and not self._is_board_layer(
                operation
            ):
                return operation
        made = self.create_operation("dots")
        return self._operation(made["id"])

    def _is_board_layer(self, operation) -> bool:
        """
        A layer that belongs to a test board rather than to the user.

        Two kinds: the cells (each with its own sweep setting) and the layers every board
        shares — the captions, the board code and the cut-out (`testgrid.BOARD_LAYERS`).

        The list and not just the caption layer, and that is measured rather than tidy:
        with only the caption layer in here, `delete_all_operations` took the code's own
        raster layer away and left the code shape with no references at all — on the canvas,
        and burning nothing. That is the same fault this method was written for the first
        time, when clearing the layers left every board's captions and frame without a
        layer on a board where nothing else looked wrong.
        """
        if operation is None:
            return False
        if getattr(operation, "label", None) in BOARD_LAYERS:
            return True
        return self._is_grid_cell(operation, getattr(operation, "id", "") or "")

    def _command(self, kind: str, v: dict, fields: dict) -> str:
        if kind == "rect":
            row = (
                f"rect {_mm(v['x_mm'])} {_mm(v['y_mm'])} "
                f"{_mm(v['width_mm'])} {_mm(v['height_mm'])}"
            )
            # Rounded corners while drawing: the command has `-x`/`-y` for it, and the
            # engine does the rest. One number, because a corner with two different radii
            # is a designer's thing nobody asks for at a machine.
            radius = fields.get("corner_radius_mm")
            if radius not in (None, ""):
                size = _positive(radius, "corner_radius_mm")
                half = min(v["width_mm"], v["height_mm"]) / 2
                if size > half:
                    raise DesignError(
                        f"A corner radius of {size:g} mm does not fit in a rectangle of "
                        f"{v['width_mm']:g} × {v['height_mm']:g} mm. Use at most "
                        f"{half:g} mm.",
                        code="draw.radiusTooBig",
                        values={
                            "size": size,
                            "width": v['width_mm'],
                            "height": v['height_mm'],
                            "max": half,
                        },
                    )
                row += f" -x {_mm(size)} -y {_mm(size)}"
            return row
        if kind == "point":
            # There is no `point` console command in the engine (checked: no
            # `console_command("point"` anywhere in `core/elements/`), so this one kind is
            # made as a node. `_command` still owns the decision, and `create` sees a node
            # appear either way.
            return None
        if kind == "circle":
            return f"circle {_mm(v['cx_mm'])} {_mm(v['cy_mm'])} {_mm(v['r_mm'])}"
        if kind == "ellipse":
            return f"ellipse {_mm(v['cx_mm'])} {_mm(v['cy_mm'])} {_mm(v['rx_mm'])} {_mm(v['ry_mm'])}"
        if kind == "line":
            return f"line {_mm(v['x1_mm'])} {_mm(v['y1_mm'])} {_mm(v['x2_mm'])} {_mm(v['y2_mm'])}"
        text = str(fields.get("text") or "").strip()
        if not text:
            raise DesignError(
                "There is no text yet. Type something first.",
                code="draw.emptyText",
            )
        if '"' in text:
            raise DesignError(
                "Straight quotation marks (\") cannot be used in a text. Use curly "
                "ones (“ ”) instead.",
                code="draw.quotesInText",
            )
        _check_placeholders(text, self._columns())
        # linetext, not text: bitmap text has no geometry and is therefore invisible on
        # the canvas and cannot be positioned.
        parts = ["linetext", _mm(v["x_mm"]), _mm(v["y_mm"])]
        font = str(fields.get("font") or "").strip()
        if font:
            # The name goes between quotes on the console line, so a quotation mark in it
            # ends the argument halfway through and the rest of the name becomes commands.
            if '"' in font:
                raise DesignError(
                    "A font name cannot hold a quotation mark. Choose the font from "
                    "the list.",
                    code="draw.badFontName",
                )
            parts += ["-f", f'"{font}"']
        size = fields.get("font_size_mm")
        if size is not None:
            parts += ["-s", _mm(_positive(size, "font_size_mm"))]
        spacing = fields.get("spacing")
        if spacing is not None:
            parts += ["-g", f"{_positive(spacing, 'spacing'):g}"]
        parts.append(f'"{text}"')
        return " ".join(parts)

    #: How a line of text sits against its own anchor point. These are the engine's own
    #: `mkalign` values, and the refusal below names all three so that a client without a
    #: catalogue — curl, a script — reads what it may send.
    ALIGNMENTS = ("start", "middle", "end")

    def update_text(self, element_id: str, **fields) -> dict:
        """
        Updating existing vector text: contents, font, height, spacing or alignment.

        The engine keeps the source on the node and re-renders, so text does not have to
        be deleted and placed again.

        The new contents pass the same check as a text being placed. A placeholder that
        the machine cannot read right is no better for having been typed into an existing
        shape, and this is the second of the two doors: `_command` is the other.
        """
        from meerk40t.core.units import UNITS_PER_MM

        node, registry, text, values = self._plan_text(element_id, fields)
        with self.elements.undoscope("Change text"):
            for name, value in values.items():
                setattr(node, name, value)
            registry.update_linetext(node, text)
        self.elements.validate_ids()
        self._refresh()
        return {"id": node.id, "text": node.mktext}

    def _plan_text(self, element_id: str, fields: dict):
        """
        What a change to a text writes: the node, its new words and its new values.

        Asked in full before anything is written. A bad alignment used to be refused after
        the typeface beside it had already been changed.
        """
        from meerk40t.core.units import UNITS_PER_MM

        node = self._nodes([element_id], protect="changed")[0]
        if getattr(node, "mktext", None) is None:
            raise DesignError(
                "This shape is not a text you can edit.",
                code="draw.notText",
            )
        registry = self._fonts()
        text = node.mktext
        values = {}
        if fields.get("text") is not None:
            text = str(fields["text"]).strip()
            if not text:
                raise DesignError(
                    "There is no text yet. Type something first.",
                    code="draw.emptyText",
                )
            _check_placeholders(text, self._columns())
        if fields.get("font"):
            values["mkfont"] = str(fields["font"])
        if fields.get("font_size_mm") is not None:
            size = _positive(fields["font_size_mm"], "font_size_mm")
            values["mkfontsize"] = size * UNITS_PER_MM
        if fields.get("spacing") is not None:
            values["mkfontspacing"] = _positive(fields["spacing"], "spacing")
        if fields.get("align") is not None:
            values["mkalign"] = str(fields["align"])
            if values["mkalign"] not in self.ALIGNMENTS:
                raise DesignError(
                    "Text aligns to the left, the middle or the right.",
                    code="draw.badAlign",
                )
        return node, registry, text, values

    def _fonts(self):
        registry = getattr(self.kernel.root, "fonts", None)
        if registry is None:
            raise DesignError(
                "OpenKerf cannot draw text on this computer: the support for fonts is "
                "missing.",
                code="draw.noFonts",
            )
        return registry

    def preview_text(self, element_id=None, check=wanted, burn=None, **fields) -> dict:
        """
        The text as it will stand on the bed, without putting it there.

        With an `element_id` what `update_text` would make of that text, without one what
        `create("text")` would place at `x_mm`, `y_mm`. Refused for the same reasons, and
        drawn by the engine's own two functions (`LookingFonts`). With `burn` also the layer
        it goes to; without an `id` in it that layer is still to be made.
        """

        from meerk40t.core.units import Length

        check()
        if element_id is not None:
            node, registry, text, values = self._plan_text(element_id, fields)
            likeness = copy(node)
            for name, value in values.items():
                setattr(likeness, name, value)
            self._looking_fonts.draw(
                registry, lambda fonts: fonts.update_linetext(likeness, text)
            )
        else:
            at = {name: _finite(fields.get(name), name) for name in SHAPES["text"]}
            self._command("text", at, fields)  # Refuses what cannot be placed.
            registry = self._fonts()
            size = fields.get("font_size_mm")
            spacing = fields.get("spacing")

            def place(fonts):
                return fonts.create_linetext_node(
                    float(Length(_mm(at["x_mm"]))),
                    float(Length(_mm(at["y_mm"]))),
                    str(fields["text"]).strip(),
                    str(fields.get("font") or "").strip() or None,
                    float(Length("20px" if size is None else _mm(float(size)))),
                    1 if spacing is None else float(f"{float(spacing):g}"),
                )

            likeness = self._looking_fonts.draw(registry, place)
        shapes = []
        layer = None
        if likeness is not None and likeness.geometry.index:
            geometry = likeness.as_geometry()
            shapes = picture([(element_id, geometry)])
            if burn is not None:
                there, kind = self._text_layer(burn, geometry)
                layer = {"id": there.id if there is not None else None, "type": kind}
        return {"shapes": shapes, "left_out": [], "layer": layer}

    #: The default bridge: four of two millimetres.
    #:
    #: Two millimetres is the engine's own default length (`mktablength` starts at
    #: `2 * 65535 / 2.54 / 10` = 5160.236 units, which is 2.000 mm), and four is what the
    #: right-click row puts on in one go — one per side of a rectangle, so a cut part hangs
    #: in the sheet on four corners instead of tipping on one.
    DEFAULT_COUNT = 4
    DEFAULT_LENGTH_MM = 2.0

    def set_bridges(
        self, element_ids, count=None, length_mm=None, positions_percent=None
    ) -> dict:
        """
        Leave gaps in the cut so the part stays in the sheet.

        Either a count — then they are spread evenly and stay spread when the shape is
        resized — or an explicit list of percentages along the path. The length is one
        bridge, in millimetres; the engine keeps it in its own units.

        Each of the three is optional and what is left out stays as it is. That is what makes
        the panel's two fields independent: typing a length must not silently reset the count
        to four. Measured before this: with six bridges on the shape, changing the length to
        30 mm was refused with "4 bridges of 30 mm" — a sentence about a number the user had
        not asked for.

        The refusals are ours, because the engine has none worth the name. It checks only
        `len(positions) * tablen < total_length` and says nothing either way: measured on a
        200 mm perimeter, four bridges of 49.9 mm pass that check and leave 0.15 mm of cut
        in the whole contour, and `"*100"` of 2 mm fails it and hands back an *empty*
        geometry — no cut at all, no message.
        """
        from meerk40t.core.units import UNITS_PER_MM

        from .bridges import (
            MAX_COUNT,
            MAX_FRACTION,
            TAB_TYPES,
            format_positions,
            parse_positions,
            path_length,
        )

        if length_mm is not None:
            length = _finite(length_mm, "length_mm")
            if length <= 0:
                raise DesignError(
                    "A bridge needs a length greater than zero.",
                    code="bridges.needsLength",
                )
        else:
            length = None

        if positions_percent is not None:
            if not isinstance(positions_percent, (list, tuple)) or not positions_percent:
                raise DesignError(
                    "Choose at least one bridge, or remove the bridges.",
                    code="bridges.needsCount",
                )
            spots = [_finite(value, "positions_percent") for value in positions_percent]
            for value in spots:
                if not 0 <= value <= 100:
                    raise DesignError(
                        "The place of a bridge is between 0 and 100 percent of the "
                        "outline.",
                        code="bridges.percentRange",
                    )
            if len(spots) > MAX_COUNT:
                raise DesignError(
                    "That is too many bridges for one outline. Use at most "
                    f"{MAX_COUNT}.",
                    code="bridges.tooMany",
                    values={"max": MAX_COUNT},
                )
            text = format_positions(None, spots)
        elif count is not None:
            wanted = int(_finite(count, "count"))
            if wanted <= 0:
                raise DesignError(
                    "Choose at least one bridge, or remove the bridges.",
                    code="bridges.needsCount",
                )
            if wanted > MAX_COUNT:
                raise DesignError(
                    "That is too many bridges for one outline. Use at most "
                    f"{MAX_COUNT}.",
                    code="bridges.tooMany",
                    values={"max": MAX_COUNT},
                )
            spots = None
            text = format_positions(wanted, None)
        else:
            # Neither: only the length changes, and every shape keeps the bridges it has.
            spots = None
            text = None

        nodes = self._nodes(element_ids)
        targets = [node for node in nodes if node.type in TAB_TYPES]
        skipped = len(nodes) - len(targets)
        if not targets:
            raise DesignError(
                "Bridges only fit on a rectangle, an ellipse, a polyline or a path. "
                "Select one of those.",
                code="bridges.notSupported",
            )

        # What each shape ends up with, worked out per shape: leaving a field out means
        # keeping what is there, and two shapes can hold different bridges.
        plan = []
        for node in targets:
            final_text = text if text is not None else (getattr(node, "mktabpositions", "") or "")
            if not final_text:
                final_text = format_positions(self.DEFAULT_COUNT, None)
            final_length = length
            if final_length is None:
                try:
                    final_length = float(getattr(node, "mktablength", 0) or 0) / UNITS_PER_MM
                except (TypeError, ValueError):
                    final_length = 0.0
                if final_length <= 0:
                    final_length = self.DEFAULT_LENGTH_MM
            number = len(parse_positions(final_text))
            if not number:
                # The stored string says nothing readable — an old project, or a hand-edited
                # SVG. Then there is nothing to keep, so the default lands rather than a
                # write that would leave the shape with no bridges and no message.
                final_text = format_positions(self.DEFAULT_COUNT, None)
                number = self.DEFAULT_COUNT
            plan.append((node, final_text, final_length, number))

        # Per shape, because the bound is the shape's own contour: a 2 mm bridge is nothing
        # on a 200 mm perimeter and everything on a 10 mm one. Refusing here rather than
        # skipping the shape: whoever asks for bridges and gets none on one shape of twenty
        # would find that out on the material.
        #
        # And every shape is measured before the refusal, not just up to the first that
        # fails. Measured before this with three rectangles selected (contours 200, 200 and
        # 12 mm): the sentence named "a contour that is 12.0 mm long" and nothing else, so
        # on a nested sheet of forty parts the offending one could not be found.
        too_tight = []
        for node, _final_text, final_length, number in plan:
            total = path_length(node.as_geometry()) / UNITS_PER_MM
            if number * final_length > total * MAX_FRACTION:
                too_tight.append((node, final_length, number, total))
        if too_tight:
            node, final_length, number, total = min(too_tight, key=lambda row: row[3])
            fine = len(plan) - len(too_tight)
            if len(plan) > 1:
                # Which one it is, by where it lies: a shape has no name on the screen
                # unless somebody gave it one, and its X and Y are always there.
                x, y, _, _ = node.bounds
                raise DesignError(
                    f"These bridges fit on {fine} of {len(plan)} shapes. The outline at "
                    f"X {x / UNITS_PER_MM:.1f}, Y {y / UNITS_PER_MM:.1f} is too short "
                    f"({total:.1f} mm). Use fewer or shorter bridges.",
                    code="bridges.tooMuchOfSome",
                    values={
                        "fine": fine,
                        "total": len(plan),
                        "x": round(x / UNITS_PER_MM, 1),
                        "y": round(y / UNITS_PER_MM, 1),
                        "length": round(total, 1),
                    },
                )
            raise DesignError(
                f"An outline of {total:.1f} mm is too short for {number} bridges of "
                f"{final_length:g} mm: at most half may be bridge. Use fewer or shorter "
                "bridges.",
                code="bridges.tooMuch",
                values={"n": number, "size": final_length, "length": round(total, 1)},
            )

        with self.elements.undoscope("Bridges"):
            for node, final_text, final_length, _number in plan:
                node.mktablength = final_length * UNITS_PER_MM
                node.mktabpositions = final_text
                # A raw assignment reports nothing to the node, so the cached bounds and the
                # scene would keep the version without gaps.
                node.altered()
        self._refresh()
        return {
            "ids": [node.id for node, *_ in plan],
            "bridged": len(plan),
            "skipped": skipped,
            # The count and the length as they now stand on the first shape: with a mixed
            # selection the rest can differ, and the notice says how many shapes it was.
            "count": plan[0][3],
            "length_mm": plan[0][2],
            "positions_percent": spots,
        }

    #: How wide a bridge is when nobody says. Three millimetres holds a cardboard island
    #: and still lets a spray edge look deliberate — but it is a starting point and not a
    #: measurement: no stencil out of this app has been cut yet.
    STENCIL_BRIDGE_MM = 3.0

    #: Two per island, because one is a hinge: an island on a single bridge swings aside
    #: under the air assist and under a spray can. A third is offered and rarely needed.
    STENCIL_PER_ISLAND = 2

    def make_stencil(
        self, element_ids, bridge_mm=None, per_island=None, preview=False, check=wanted
    ) -> dict:
        """
        Bridge the parts of a cut-out shape that would otherwise fall out.

        A spray stencil is the design cut *out* of a sheet, so the inside of an **O** is an
        island of material floating in the opening. `stencil.plan_stencil` finds those by
        nesting depth and picks the shortest crossings; here they are turned into the same
        `mktabpositions` an ordinary bridge uses, so the plan, the burn time and the RD
        stream need nothing new.

        `preview=True` measures and draws without writing, which is what the page beside the
        bed reads while you turn the two numbers.
        """
        from meerk40t.core.units import UNITS_PER_MM

        from .bridges import MAX_FRACTION, path_length
        from .stencil import MIN_BRIDGE_MM, TAB_TYPES_NOTE, plan_many

        width = self.STENCIL_BRIDGE_MM if bridge_mm is None else _positive(bridge_mm, "bridge_mm")
        count = self.STENCIL_PER_ISLAND if per_island is None else int(per_island)
        if count < 1:
            raise DesignError(
                "A stencil needs at least one bridge per island, or the island falls "
                "out.",
                code="stencil.needsBridge",
            )
        if width < MIN_BRIDGE_MM:
            raise DesignError(
                # `mm` and not `n`: `n` is the plural selector on the interface side and is
                # the one value that deliberately does not go through `Intl`, so a
                # millimetre figure called `n` reaches a Dutch reader as 0.2 beside a canvas
                # that writes 0,2.
                f"A bridge of {width:g} mm burns away with the cut, and the island "
                f"falls out. Use at least {MIN_BRIDGE_MM:g} mm.",
                code="stencil.bridgeTooThin",
                values={"mm": width, "min": MIN_BRIDGE_MM},
            )

        nodes = self._nodes(element_ids)
        shapes, left_out = [], []
        for node in nodes:
            if str(node.type) in TAB_TYPES_NOTE:
                shapes.append(node)
                continue
            refusal = DesignError(
                "No stencil can be made of these shapes. Choose a closed shape, or "
                "text in an outline font.",
                code="stencil.nothingToDo",
            )
            left_out.append(_left_out(node, refusal))
        if not shapes:
            raise left_out[0]["error"]

        # The whole selection at once, and that is not a nicety: nesting is a property of
        # the drawing and not of one shape. Measured on three rectangles drawn inside one
        # another — an outer rounded square, an inner one and a little square in the middle
        # — each shape on its own has one contour at depth 0 and no island, so per-shape
        # analysis answered "nothing would fall out" for a design that is nothing but
        # islands. Whether that is one path with three contours or three shapes on top of
        # each other is a drawing decision, not a stencil one.
        pairs = [(node.id, node.as_geometry()) for node in shapes]
        plan = plan_many(pairs, width, count, UNITS_PER_MM, check)

        if plan["islands"] == 0:
            # The commonest way to arrive here is a single-stroke typeface, and that is a
            # different problem from a shape that simply has no holes — so it gets its own
            # sentence rather than a shrug. Measured: 'Stencil' in the engine's own Hershey
            # font is ten contours of which nine are open; in Arial it is nine closed ones.
            if plan["open_contours"]:
                raise DesignError(
                    f"{plan['open_contours']} of these outlines are open lines, so "
                    "nothing can fall out of them. Choose closed shapes, or text in an "
                    "outline font.",
                    code="stencil.singleStroke",
                    values={"n": plan["open_contours"]},
                )
            raise DesignError(
                "Nothing falls out of this shape, so it needs no bridges.",
                code="stencil.noIslands",
            )

        # The same bound the ordinary bridges use, and for the same reason: a contour that is
        # more gap than cut is not a cut.
        for key, geometry in pairs:
            gaps = len(plan["per_shape"].get(key) or [])
            if not gaps:
                continue
            length = path_length(geometry) / UNITS_PER_MM
            taken = gaps * width
            if taken > length * MAX_FRACTION:
                # `gaps` and `width` travel too. Without them the catalogue could not
                # say how many bridges of what width, so its sentence opened "The gaps
                # would take" while the English one counted them — two halves of one
                # refusal telling the reader different amounts of the same thing, and
                # which you saw depended on whether your client knew the code.
                # One gap is reachable — `if not gaps: continue` above rules out only
                # zero — and the catalogue says it with `{one, other}`. This half stays
                # one plural sentence, the way `stencil.singleStroke` does a few lines
                # up: an f-string has no plural, and branching here would hide the
                # sentence from the guard that pairs it with `en.ts` (it reads literal
                # `DesignError(...)` calls). So a client with no catalogue reads "1 gaps"
                # in that one case, and every client that knows the code — which is what
                # the app is — reads "1 gap of 3 mm takes".
                raise DesignError(
                    f"{gaps} bridges of {width:g} mm take {taken:g} mm of an outline of "
                    f"{length:.1f} mm. At most half may be bridge, so use fewer or "
                    "narrower bridges.",
                    code="stencil.tooMuchBridge",
                    values={
                        "n": gaps,
                        "width": width,
                        "taken": taken,
                        "length": round(length, 1),
                    },
                )

        answer = {
            "ids": [node.id for node in shapes],
            "islands": plan["islands"],
            "bridges": plan["bridges"],
            "bridge_mm": width,
            "per_island": count,
            "skipped": len(left_out),
            "left_out": _said(left_out),
            # What the bridge has to span. Worth reporting because it is the number that
            # decides whether the setting is sane: on 40 mm Arial the stroke of an 'O' is
            # 3.2 mm, so a 3 mm bridge is very nearly the whole thickness of the letter.
            "shortest_mm": plan["shortest_mm"],
            # An island that got no bridge falls out, and that is the one thing here that
            # cannot be seen on the drawing: the shape looks finished. A gap has to fit
            # inside its own contour (see `stencil._room`), so a counter smaller than about
            # two bridge widths has nowhere to put one.
            "unbridged": plan["unbridged"],
        }
        # Written as geometry and not as the engine's tab attributes, and that is the whole
        # difference between a stencil that works and one that only looks like it. A tab can
        # take a piece *out* of a contour; it cannot add the two cuts across the opening
        # that make the sides of the bridge, and those belong to no contour. Measured on the
        # attribute version: zero segments ran from the outer contour to the inner one, so
        # the ring between them stayed attached to the sheet at one gap and to the island at
        # the other and nothing came out at all. The user found that on the first shape they
        # tried.
        from meerk40t.svgelements import Matrix

        from .stencil import stencil_paths

        cuts = stencil_paths(pairs, plan, width * UNITS_PER_MM, check)
        if preview:
            drawn = [(key, cuts[key]) for key, _g in pairs if cuts[key].index]
            return {**answer, "shapes": picture(drawn)}
        with self.elements.undoscope("Stencil"):
            fresh = []
            for node in shapes:
                cut = cuts.get(node.id)
                if cut is None or cut.index == 0:
                    fresh.append(node)
                    continue
                # Any tabs the shape carried go with the old node, which is right: the gaps
                # are in the path now, and applying both would take them out twice.
                fresh.append(
                    node.replace_node(
                        type="elem path",
                        geometry=cut,
                        matrix=Matrix(),
                        stroke=getattr(node, "stroke", None),
                        fill=getattr(node, "fill", None),
                        label=getattr(node, "label", None),
                    )
                )
        self.elements.validate_ids()
        self._refresh()
        answer["ids"] = [node.id for node in fresh]
        return answer

    def clear_bridges(self, element_ids) -> dict:
        """
        Take the bridges away — the cut closes again.

        An empty position string is the engine's own off state: `final_geometry` applies
        tabs only `if tablen and numtabs`. The length stays on the node, so switching them
        back on offers the length that was there.
        """
        from .bridges import TAB_TYPES

        nodes = self._nodes(element_ids)
        targets = [
            node
            for node in nodes
            if node.type in TAB_TYPES and getattr(node, "mktabpositions", "")
        ]
        with self.elements.undoscope("Remove bridges"):
            for node in targets:
                node.mktabpositions = ""
                node.altered()
        self._refresh()
        return {"ids": [node.id for node in targets], "cleared": len(targets)}

    def update_line(self, element_id: str, **fields) -> dict:
        """Move one end of a line, without drawing it again."""
        from meerk40t.core.units import UNITS_PER_MM

        node = self._nodes([element_id], protect="changed")[0]
        if node.type != "elem line":
            raise DesignError(
                "This shape is not a line.",
                code="draw.notALine",
            )

        # The client gives points as they lie on the bed; the node keeps them *before*
        # its matrix. Without converting back, a rotated line would jump as soon as you
        # move an end point.
        matrix = getattr(node, "matrix", None)
        inverse = ~matrix if matrix is not None else None

        def to_raw(x_mm, y_mm):
            point = (x_mm * UNITS_PER_MM, y_mm * UNITS_PER_MM)
            if inverse is None:
                return point
            return _xy(inverse.point_in_matrix_space(point))

        current = {
            "x1_mm": float(node.x1) / UNITS_PER_MM,
            "y1_mm": float(node.y1) / UNITS_PER_MM,
            "x2_mm": float(node.x2) / UNITS_PER_MM,
            "y2_mm": float(node.y2) / UNITS_PER_MM,
        }
        if matrix is not None:
            for index, prefix in ((0, "1"), (1, "2")):
                px, py = _xy(
                    matrix.point_in_matrix_space(
                        (float(getattr(node, f"x{prefix}")), float(getattr(node, f"y{prefix}")))
                    )
                )
                current[f"x{prefix}_mm"] = px / UNITS_PER_MM
                current[f"y{prefix}_mm"] = py / UNITS_PER_MM

        wanted = dict(current)
        for name in ("x1_mm", "y1_mm", "x2_mm", "y2_mm"):
            if fields.get(name) is not None:
                wanted[name] = _finite(fields[name], name)

        with self.elements.undoscope("Adjust line"):
            node.x1, node.y1 = to_raw(wanted["x1_mm"], wanted["y1_mm"])
            node.x2, node.y2 = to_raw(wanted["x2_mm"], wanted["y2_mm"])
            node.altered()
        self._refresh()
        return {"id": element_id}

    ALIGNMENTS_2D = (
        "top", "bottom", "left", "right", "center", "centerh", "centerv",
        "spaceh", "spacev",
    )

    def align(self, element_ids, mode: str) -> dict:
        if mode not in self.ALIGNMENTS_2D:
            raise DesignError(
                f"Unknown alignment: {mode}. Choose from "
                f"{', '.join(self.ALIGNMENTS_2D)}.",
                code="draw.unknownAlign",
                values={"mode": mode, "known": ', '.join(self.ALIGNMENTS_2D)},
            )
        nodes = self._nodes(element_ids, protect="aligned")
        if len(nodes) < 2:
            raise DesignError(
                "Select at least two shapes for this.",
                code="draw.needsTwo",
            )
        self.elements.set_emphasis(nodes)
        with self.elements.undoscope("Align"):
            self.runner.run(f"align {mode}")
        self._refresh()
        return {"aligned": [n.id for n in nodes], "mode": mode}

    def group(self, element_ids) -> dict:
        nodes = self._nodes(element_ids)
        if len(nodes) < 2:
            raise DesignError(
                "Select at least two shapes for this.",
                code="draw.needsTwo",
            )
        with self.elements.undoscope("Group"):
            self.gather(nodes)
        self.elements.validate_ids()
        self._refresh()
        return {"grouped": [n.id for n in nodes]}

    def one_group(self, nodes) -> None:
        """
        What came in from one file is one thing: a click takes all of it.

        One shape out of it is a double-click away (`Canvas.svelte`), and *Ungroup* gives the
        shapes, or the groups the file itself had, back.
        """
        shapes = [n for n in nodes if str(n.type).startswith("elem ") and n.parent is not None]
        around = {id(outermost_group(node)) for node in shapes}
        # One shape, or a file that already is one group.
        if len(shapes) < 2 or (len(around) == 1 and outermost_group(shapes[0]) is not None):
            return
        self.gather(shapes)

    def gather(self, nodes) -> None:
        """One group round these shapes; a hatch or a wobble goes into it as a whole."""
        units = effects.with_their_effects(nodes)
        if units is None:
            raise DesignError(
                "One of these shapes shares a hatch or wobble with a shape that is not "
                "selected. Select that one too, then group them.",
                code="draw.groupSplitsEffect",
            )
        self.elements.set_emphasis(units)
        self.runner.run("group")
        self.elements.set_emphasis(nodes)

    def ungroup(self, element_ids) -> dict:
        """
        Ungroup. The elements stay; only the wrapper disappears.
        """
        nodes = self._nodes(element_ids, protect="ungrouped")
        groups = []
        for node in nodes:
            # The one a click takes; a group inside it is a step of its own.
            group = outermost_group(node)
            if group is not None and group not in groups:
                groups.append(group)
        if not groups:
            raise DesignError(
                "These shapes are not in a group.",
                code="draw.notInGroup",
            )
        self.elements.set_emphasis(groups)
        with self.elements.undoscope("Ungroup"):
            self.runner.run("ungroup")
        self.elements.validate_ids()
        self._refresh()
        return {"ungrouped": len(groups)}

    BOOLEAN = ("union", "difference", "intersection", "xor")

    def mirror(self, element_ids, axis: str) -> dict:
        """
        Mirroring about the centre of the selection.

        There is no `mirror` command; the engine does this with a negative scale
        factor.
        """
        if axis not in ("horizontal", "vertical"):
            raise DesignError(
                "The mirror axis has to be 'horizontal' or 'vertical'.",
                code="draw.badAxis",
            )
        nodes = self._nodes(element_ids, protect="mirrored")
        self.elements.set_emphasis(nodes)
        factors = "-1 1" if axis == "horizontal" else "1 -1"
        with self.elements.undoscope("Mirror"):
            self.runner.run(f"scale {factors}")
        self._refresh()
        return {"mirrored": [n.id for n in nodes], "axis": axis}

    def boolean(self, element_ids, operation: str) -> dict:
        """
        Uniting, subtracting, intersecting or excluding shapes.

        The commands come from `extra/cag.py` and work on a chain, not on their own:
        `element union` takes the emphasis selection. The result is one new path;
        de oorspronkelijke shapes verdwijnen.
        """
        if operation not in self.BOOLEAN:
            raise DesignError(
                f"Unknown operation: {operation}. Choose from "
                f"{', '.join(self.BOOLEAN)}.",
                code="draw.unknownBoolean",
                values={"operation": operation, "known": ', '.join(self.BOOLEAN)},
            )
        nodes = self._nodes(element_ids, protect="combined")
        if len(nodes) < 2:
            raise DesignError(
                "Select at least two shapes to combine.",
                code="draw.needsTwoToCombine",
            )
        before = {id(n) for n in self.elements.elems()}
        self.elements.set_emphasis(nodes)
        with self.elements.undoscope(operation):
            self.runner.run(f"element {operation}")
        created = [n for n in self.elements.elems() if id(n) not in before]
        if not created:
            raise DesignError(
                "Combining left nothing over, so nothing was changed. Do the shapes "
                "overlap?",
                code="draw.booleanEmpty",
            )
        self.elements.validate_ids()
        self.elements.set_emphasis(created)
        self._refresh()
        return {"ids": [n.id for n in created], "operation": operation}

    EFFECTS = {"hatch": "effect-hatch", "wobble": "effect-wobble"}

    def _plan_offset(self, element_ids, distance_mm, check=wanted) -> dict:
        """The outlines `offset` makes, as `(source, geometry)`, and what makes none."""
        from meerk40t.core.geomstr import Geomstr

        from .offsetting import OffsetFailed, hang_together, offset_geometry

        distance = _finite(distance_mm, "distance_mm")
        if distance == 0:
            raise DesignError(
                "An offset of zero changes nothing. Fill in a distance.",
                code="draw.offsetZero",
            )
        units = distance * self._units_per_mm()
        made, left_out = [], []
        nodes = self._nodes(element_ids, protect="offset")
        lines = [self._lines_of(node, box=True) for node in nodes]
        colours = [str(getattr(node, "stroke", None)) for node in nodes]
        for group in hang_together(lines, colours):
            check()
            # Loose lines that make up one outline get one outline beside them.
            node, geometry = nodes[group[0]], lines[group[0]]
            if len(group) > 1:
                geometry = Geomstr()
                for k in group:
                    if geometry.index:
                        geometry.end()
                    for row in lines[k].segments[: lines[k].index]:
                        geometry.append_segment(*row)
            refusal = DesignError(
                "No outline is left at this distance. Try a smaller one.",
                code="draw.noOffset",
            )
            outline = None
            try:
                if geometry is not None:
                    outline = offset_geometry(geometry, units, check)
            except OffsetFailed:
                refusal = DesignError(
                    "This outline cannot be drawn accurately at this distance. "
                    "Try another distance.",
                    code="draw.offsetFailed",
                )
            if outline is None:
                left_out += [_left_out(nodes[k], refusal) for k in group]
            else:
                made.append((node, outline))
        if not made:
            raise left_out[0]["error"]
        return {"distance_mm": distance, "made": made, "left_out": left_out}

    def offset(self, element_ids, distance_mm, preview=False, check=wanted) -> dict:
        """
        A parallel contour at a distance — for kerf compensation or a border.

        The engine's `offset` does the same with its own outline (see `offsetting.py` for
        the one used here), and what it puts beside it is repeated: its name, and no layer.
        """
        from meerk40t.core.node.node import Linejoin
        from meerk40t.core.units import UNITS_PER_PIXEL

        plan = self._plan_offset(element_ids, distance_mm, check)
        answer = {
            "distance_mm": plan["distance_mm"],
            "left_out": _said(plan["left_out"]),
        }
        if preview:
            return {
                "ids": [],
                **answer,
                "shapes": picture((None, outline) for _node, outline in plan["made"]),
            }
        created = []
        with self.elements.undoscope("Offset"), self.elements.node_lock:
            for node, outline in plan["made"]:
                fresh = self.elements.elem_branch.add(
                    type="elem path",
                    geometry=outline,
                    stroke=getattr(node, "stroke", None),
                )
                fresh.stroke_width = UNITS_PER_PIXEL
                fresh.linejoin = Linejoin.JOIN_ROUND
                name = node.id if node.label is None else node.display_label()
                fresh.label = f"Offset of {name}"
                created.append(fresh)
        self.elements.validate_ids()
        self.elements.set_emphasis(created)
        self._refresh()
        return {"ids": [n.id for n in created], **answer}

    def _lines_of(self, node, box: bool = False):
        """
        The lines of a shape, or None for one that has none, such as a picture.

        With `box`, a picture answers with its frame.
        """
        from meerk40t.core.geomstr import Geomstr

        if hasattr(node, "as_geometry"):
            geometry = node.as_geometry()
            return geometry if geometry.index else None
        bounds = getattr(node, "bounds", None) if box else None
        if not bounds:
            return None
        x0, y0, x1, y1 = bounds
        return Geomstr.rect(x0, y0, x1 - x0, y1 - y0)

    def _plan_corners(self, element_ids, style: str, size_mm, check=wanted) -> dict:
        """
        What `corners` makes of every shape, and which it leaves as they are.

        All of it before anything is written: a circle beside a rectangle used to refuse
        the whole edit after the rectangle had been rounded.
        """

        from .corners import STYLES, CornerError, corner_geometry

        if style not in STYLES:
            raise DesignError(
                f"The corner style “{style}” does not exist. Choose round or chamfer.",
                code="corners.unknownStyle",
                values={"style": style},
            )
        size = _positive(size_mm, "size_mm")
        units = size * self._units_per_mm()

        rounded, paths, left_out, skipped = [], [], [], 0
        for node in self._nodes(element_ids, protect="changed"):
            check()
            if style == "round" and str(getattr(node, "type", "")) == "elem rect":
                try:
                    radii = self._corner_radii(node, size)
                except DesignError as e:
                    left_out.append(_left_out(node, e))
                    continue
                likeness = copy(node)
                likeness.rx, likeness.ry = radii
                rounded.append((node, likeness.as_geometry(), radii))
                continue
            try:
                geometry = self._lines_of(node)
                if geometry is None:
                    raise CornerError(
                        "No corner can be changed: there are no straight sides, or the "
                        "size is too big for them. Choose a smaller size.",
                        code="corners.none",
                    )
                fresh, _changed, missed = corner_geometry(geometry, units, style)
            except CornerError as e:
                left_out.append(_left_out(node, e))
                continue
            skipped += missed
            paths.append((node, fresh))
        if not rounded and not paths:
            # Of several rectangles the smallest: its largest size fits them all.
            first = min(
                (one["error"] for one in left_out),
                key=lambda error: (error.values or {}).get("max", math.inf),
            )
            raise DesignError(str(first), code=first.code, values=first.values)
        return {
            "size_mm": size,
            "rounded": rounded,
            "paths": paths,
            "left_out": left_out,
            "skipped": skipped,
        }

    def _corner_radii(self, node, size: float) -> tuple[float, float]:
        """
        `rx` and `ry` for corners of this size in mm, however the rectangle was stretched.

        The engine draws any radius it is given. On a rectangle of 80 x 50 mm the outline ran
        back over itself from 26 mm, and at 60 mm it was a bow tie of 80 x 70 mm that burned.
        Its radii are in the measure from before the stretching: after making 80 x 50 into
        160 x 50, corners of 10 mm came out 20 mm long and stuck out 0.4 mm.
        """
        matrix = node.matrix
        wide = math.hypot(matrix.a, matrix.b)
        high = math.hypot(matrix.c, matrix.d)
        per_mm = self._units_per_mm()
        width = abs(node.width) * wide / per_mm
        height = abs(node.height) * high / per_mm
        half = min(width, height) / 2
        largest = round(half, 3)
        if size > half + 0.001 or not half:
            raise DesignError(
                f"A corner radius of {size:g} mm does not fit in a rectangle of "
                f"{round(width, 2):g} × {round(height, 2):g} mm. Use at most {largest:g} mm.",
                code="draw.radiusTooBig",
                values={
                    "size": size,
                    "width": round(width, 2),
                    "height": round(height, 2),
                    "max": largest,
                },
            )
        units = min(size, half) * per_mm
        return units / wide, units / high

    def corners(self, element_ids, style: str, size_mm, preview=False, check=wanted) -> dict:
        """
        Hoeken afronden of afschuinen.

        Two routes, and which one it is the engine decides, not us:

        - **Rounding a rectangle** sets `rx`/`ry` on the node. It *stays* a rectangle:
          width and height keep working, the radius can be changed later, and the SVG
          round-trip holds. The engine already draws that.
        - **Chamfering, or rounding anything else**, becomes geometry we make, and the
          result is a path. That is one-way: a path no longer has a width and height
          field. The engine decides that an `elem rect` always ends *round*, so a
          chamfered rectangle *cannot* stay there — see the head of `corners.py`.
        """
        from meerk40t.svgelements import Matrix

        plan = self._plan_corners(element_ids, style, size_mm, check)
        answer = {
            "skipped": plan["skipped"],
            "style": style,
            "size_mm": plan["size_mm"],
            "left_out": _said(plan["left_out"]),
        }
        if preview:
            made = [(node, geometry) for node, geometry, *_ in plan["rounded"] + plan["paths"]]
            return {
                "rounded": [node.id for node, *_ in plan["rounded"]],
                "paths": [node.id for node, _geometry in plan["paths"]],
                **answer,
                "shapes": picture((node.id, geometry) for node, geometry in made),
            }
        paths = []
        with self.elements.undoscope("Corners"):
            for node, _geometry, radii in plan["rounded"]:
                node.rx, node.ry = radii
                # A raw assignment reports nothing to the node, so it would otherwise carry
                # its old bounding box — the same pitfall as with `grid`/`radial` (see
                # CLAUDE.md).
                node.set_dirty_bounds()
                node.altered()
            for node, geometry in plan["paths"]:
                # `replace_node` hands back the *new* node; the old one is disconnected
                # after that and its id says nothing any more.
                paths.append(
                    node.replace_node(
                        type="elem path",
                        geometry=geometry,
                        matrix=Matrix(),
                        stroke=getattr(node, "stroke", None),
                        fill=getattr(node, "fill", None),
                    )
                )

        self.elements.validate_ids()
        self._refresh()
        return {
            "rounded": [node.id for node, *_ in plan["rounded"]],
            "paths": [n.id for n in paths],
            **answer,
        }

    def simplify(self, element_ids) -> dict:
        """Fewer nodes, same shape — saves time on complicated paths."""
        nodes = self._nodes(element_ids, protect="simplified")
        self.elements.set_emphasis(nodes)
        with self.elements.undoscope("Simplify"):
            self.runner.run("simplify")
        self._refresh()
        return {"simplified": [n.id for n in nodes]}

    #: Speed in mm/s and power in the engine's thousandths for a hatch or a wobble that has
    #: no layer to take them from. Weak on purpose: the engine starts at 20 mm/s and 100 %.
    WEAK_START = (100.0, 200.0)

    def _effect_start(self, nodes) -> tuple[float, float]:
        """
        Speed and power for the layer of a new effect: those of the shape's own layer.

        Only a line-engrave or an area layer tells how this material takes a line; a cut
        layer goes through it. Of several shapes the weakest counts.
        """
        found = []
        for node in nodes:
            own = [
                op
                for op in effects.layers_of(node)
                if op.type in ("op engrave", "op raster") and op.speed and op.power
            ]
            found.append((float(own[0].speed), float(own[0].power)) if own else self.WEAK_START)
        return min(found, key=lambda one: one[1] / one[0])

    def add_effect(self, element_ids, effect: str) -> dict:
        """
        Fill the selection with a hatch, or let its line wobble.

        In MeerK40t an effect is not a property of the shape but a container in the drawing
        that a layer refers to. See `effects` for what it burns, and what of the shape's own
        layer is left.
        """
        command = self.EFFECTS.get(effect)
        if command is None:
            raise DesignError(
                f"Unknown effect: {effect}. Choose from "
                f"{', '.join(sorted(self.EFFECTS))}.",
                code="draw.unknownEffect",
                values={"effect": effect, "known": ', '.join(sorted(self.EFFECTS))},
            )
        nodes = self._nodes(element_ids, protect="changed")
        if any(node.type in ("elem image", "elem point", "elem text") for node in nodes):
            raise DesignError(
                "A hatch or wobble needs a shape with an outline. Leave photos and points "
                "out of the selection.",
                code="effect.noOutline",
            )
        # Two at once burn nothing at all: the engine skips an effect inside another.
        if any(effects.effect_of(node) is not None for node in nodes):
            raise DesignError(
                "A shape can have one hatch or wobble, and this one has one already. Remove "
                "that layer first, then try again.",
                code="effect.already",
            )
        speed, power = self._effect_start(nodes)
        self.elements.set_emphasis(nodes)
        before = {id(op) for op in self.elements.ops()}
        known = {id(node) for node in self.elements.elems_nodes()}
        with self.elements.undoscope(f"Add {effect}"):
            self.runner.run(command)
            made = next(
                node
                for node in self.elements.elems_nodes()
                if id(node) not in known and effects.is_effect(node)
            )
            layer = self._effect_layer(made, before, speed, power)
            effects.settle(self.elements)
        self.elements.validate_ids()
        self._refresh()
        return {
            "effect": effect,
            "ids": [n.id for n in nodes],
            # The numbers it burns with, because nobody typed them.
            "layer": {
                "id": layer.id,
                "label": operation_label(layer),
                "speed_mm_s": float(layer.speed),
                "power_percent": round(float(layer.power) / 10, 2),
                "created": id(layer) not in before,
            },
        }

    #: Where a copy of a shape finds what its original burns; the engine copies it along.
    _MARK = "_openkerf_burns"

    @contextmanager
    def _marked(self, nodes):
        """Every copy the engine makes in here knows the layers and effect of its original."""
        turns = {id(op): turn for turn, op in enumerate(self.elements.ops())}
        kept: dict[int, tuple] = {}

        def layers_of(node) -> list:
            """Each with its turn, and a copy of it for a sheet where it is not."""
            return [
                kept.setdefault(
                    id(op), (turns.get(id(op), 0), op, copy(op), effects_only(op))
                )
                for op in effects.layers_of(node)
            ]

        packs = {}
        for effect, chosen in effects.holding(nodes):
            layers = layers_of(effect)
            if layers:
                pack = (copy(effect), layers)
                packs.update((id(node), pack) for node in chosen)
        for node in nodes:
            setattr(node, self._MARK, (id(node), layers_of(node), packs.get(id(node))))
        try:
            yield
        finally:
            for node in nodes:
                node.__dict__.pop(self._MARK, None)

    def _unpack(self, before: set) -> None:
        """
        A copy burns like the original: in the same layers, with a hatch or wobble like it.

        The engine puts copies in layers by their colour, and makes one when none fits. After
        a repeat on a Ruida, a rectangle in a cut layer was in that layer *and* in a fresh
        "Engrave" at 35 mm/s and 100 %, original and copies alike. One in an area layer at
        101 mm/s and 21 % came on another sheet as that "Engrave", and one in two layers
        was in one there. And a shape in no layer, which burns nothing, was put in a layer.

        On another sheet it goes into a layer that burns the same, or into a copy of the one
        it had. Per copy an effect of its own, so that one of them can go elsewhere.
        `before` are the layers there were.
        """
        marks = []
        for node in list(self.elements.elems()):
            mark = node.__dict__.pop(self._MARK, None)
            if mark is not None:
                marks.append((node, *mark))
        there = self._layers_again(
            entry
            for _node, _original, layers, pack in marks
            for entry in (*layers, *(pack[1] if pack else ()))
        )
        packs: dict[tuple, list] = {}
        seen: dict[int, int] = {}
        for node, original, layers, pack in marks:
            if not any(self._is_board_layer(op) for _turn, op, _like, _only in layers):
                self._only_in(node, [there[id(op)] for _turn, op, _like, _only in layers])
            if pack is not None:
                seen[original] = seen.get(original, 0) + 1
                packs.setdefault((id(pack[0]), seen[original]), []).append((node, pack))
        for copies in packs.values():
            like, layers = copies[0][1]
            effect = effects.alike(like, [node for node, _pack in copies])
            for _turn, op, _like, _only in layers:
                there[id(op)].add_reference(effect)
            effects.take_the_place(effect)
        for op in list(self.elements.ops()):
            if id(op) not in before and not op.children:
                op.remove_node()

    def _layers_again(self, kept) -> dict:
        """
        For each of these layers the one to use here, by the `id` of the layer it was.

        The layer itself where it still is. Otherwise one that burns the same, if possible in
        the same colour; and if there is none a copy, in the order the layers had.
        """
        ops = list(self.elements.ops())
        here = {id(op) for op in ops}
        there = {}
        for _turn, was, like, only in sorted(
            {id(entry[1]): entry for entry in kept}.values(), key=lambda entry: entry[0]
        ):
            if id(was) in here:
                there[id(was)] = was
                continue
            equal = [
                op
                for op in ops
                if effects_only(op) == only
                and not self._is_board_layer(op)
                and self._burns_the_same(op, like)
            ]
            equal.sort(key=lambda op: str(op.color) != str(like.color))
            if equal:
                there[id(was)] = equal[0]
                continue
            fresh = copy(like)
            fresh.id = None
            self.elements.op_branch.add_node(fresh)
            if only:
                self._set_color(fresh, self._effect_colour())
            there[id(was)] = fresh
        self.elements.validate_ids()
        return there

    @staticmethod
    def _burns_the_same(one, other) -> bool:
        """The same kind of layer with the same settings, whatever its name and colour."""

        def settings(op) -> dict:
            found = {}
            for key, value in vars(op).items():
                if key.startswith("_") or key in ("id", "label", "lock", "color", "settings"):
                    continue
                # A file leaves out what is off, and brings numbers back as text.
                if value in (None, False, 0, "", "None", "False") or isinstance(
                    value, (list, dict)
                ):
                    continue
                try:
                    found[key] = round(float(value), 6)
                except (TypeError, ValueError):
                    found[key] = str(value)
            return found

        return settings(one) == settings(other)

    @staticmethod
    def _only_in(node, layers) -> None:
        """In these layers and no other; where it is already, it keeps its turn to burn."""
        wanted = {id(op) for op in layers}
        for reference in list(getattr(node, "_references", [])):
            if reference.parent is not None and id(reference.parent) not in wanted:
                reference.remove_node()
        there = {id(op) for op in effects.layers_of(node)}
        for op in layers:
            if id(op) not in there:
                op.add_reference(node)

    @contextmanager
    def copying(self, nodes):
        """Around an engine command that copies these shapes; see `_unpack`."""
        before = {id(op) for op in self.elements.ops()}
        own = [(node, effects.layers_of(node)) for node in nodes]
        with self._marked(nodes):
            yield
        self._unpack(before)
        for node, layers in own:
            self._only_in(node, layers)

    def cut(self, nodes) -> None:
        """These shapes, emphasised, to the clipboard and off the bed; see `pasted`."""
        with self.elements.undoscope("Clipboard cut"):
            with self._marked(nodes):
                self.runner.run("clipboard cut")
            effects.drop_idle(self.elements)

    def delete(self, element_ids) -> dict:
        nodes = self._nodes(element_ids, protect="deleted")
        self.elements.set_emphasis(nodes)
        with self.elements.undoscope("Delete"):
            # `delete` on its own does not exist on the base context; `element delete`
            # works on the emphasis selection.
            self.runner.run("element delete")
            effects.drop_idle(self.elements)
        self._refresh()
        return {"removed": [n.id for n in nodes]}

    def duplicate(self, element_ids) -> dict:
        nodes = self._nodes(element_ids)
        before = {id(n) for n in self.elements.elems()}
        self.elements.set_emphasis(nodes)
        whole = self._whole_group(nodes)
        with self.elements.undoscope("Duplicate"):
            with self.copying(nodes):
                self.runner.run("copy")
            created = [n for n in self.elements.elems() if id(n) not in before]
            if not created:
                raise fault("The engine duplicated nothing.")
            if whole:
                self.one_group(created)
        # The engine copies the lock along with everything else, and then the copy of a
        # locked jig cannot be dragged into place — the opposite of what duplicating is
        # for. Measured before this line: duplicate a locked rectangle and the new one
        # came out locked too.
        for node in created:
            if getattr(node, "lock", False):
                node.lock = False
        self.elements.validate_ids()
        self.elements.set_emphasis(created)
        self._refresh()
        return {"ids": [n.id for n in created]}

    # ----------------------------------------------------------------- klembord
    #
    # The engine has a complete clipboard (`core/elements/clipboard.py`:
    # `clipboard copy | cut | paste | clear`). We only set the emphasis and read the state
    # back, so that the engine's clipboard stays the only truth — even when somebody is at
    # it through the console at the same time.
    #
    # One thing we do catch: `clipboard paste` puts more than one shape into a new group
    # ("Group", id "Copy"). A paste that silently groups is a surprise you only notice
    # when you want to drag one shape and three come along. If we asked for that group
    # ourselves, we take it off again. Anybody who copied a *real* group pastes one node
    # and keeps their group — the engine only wraps for more than one.

    def _clipboard_nodes(self) -> list:
        buffer = getattr(self.elements, "_clipboard", None) or {}
        key = getattr(self.elements, "_clipboard_default", "0")
        return list(buffer.get(key) or [])

    def _clipboard_bounds(self):
        from meerk40t.core.units import UNITS_PER_MM

        vakken = [n.bounds for n in self._clipboard_nodes() if getattr(n, "bounds", None)]
        if not vakken:
            return None
        x0 = min(v[0] for v in vakken) / UNITS_PER_MM
        y0 = min(v[1] for v in vakken) / UNITS_PER_MM
        x1 = max(v[2] for v in vakken) / UNITS_PER_MM
        y1 = max(v[3] for v in vakken) / UNITS_PER_MM
        return {
            "x_mm": x0,
            "y_mm": y0,
            "width_mm": max(0.0, x1 - x0),
            "height_mm": max(0.0, y1 - y0),
        }

    def clipboard_state(self) -> dict:
        return {"count": len(self._clipboard_nodes()), "bounds": self._clipboard_bounds()}

    def _whole_group(self, nodes) -> bool:
        """
        Is this exactly one complete group?

        That decides whether the wrapper the engine makes on pasting may stay. Whoever
        copies a group expects a group back; whoever copies three separate shapes expects
        three separate shapes.
        """
        around = outermost_group(nodes[0]) if nodes else None
        if around is None:
            return False
        members = {id(n) for n in around.flat() if str(n.type).startswith("elem ")}
        return members == {id(n) for n in nodes}

    def clipboard_copy(self, element_ids) -> dict:
        nodes = self._nodes(element_ids)
        self._clipboard_group = self._whole_group(nodes)
        self.elements.set_emphasis(nodes)
        with self._marked(nodes):
            self.runner.run("clipboard copy")
        return self.clipboard_state()

    def clipboard_cut(self, element_ids) -> dict:
        nodes = self._nodes(element_ids, protect="cut")
        self._clipboard_group = self._whole_group(nodes)
        self.elements.set_emphasis(nodes)
        # The engine puts an undo scope around the deletion itself.
        self.cut(nodes)
        self._refresh()
        return self.clipboard_state()

    def clipboard_paste(self, x_mm=None, y_mm=None, offset_mm: float = 5.0) -> dict:
        """
        Pasting, with or without a target place.

        Without `x_mm`/`y_mm` the work comes to lie `offset_mm` beside the original:
        pasting exactly on top looks like "nothing happened", and then you
        accidentally drag the original away. With a target place that is the top-left
        corner of what gets pasted — which is what "paste here" in a context menu
        promises.
        """
        count = len(self._clipboard_nodes())
        if not count:
            raise DesignError(
                "There is nothing to paste. Copy or cut a shape first.",
                code="edit.clipboardEmpty",
            )
        box = self._clipboard_bounds()
        if x_mm is not None and y_mm is not None and box is not None:
            dx = _finite(x_mm, "x_mm") - box["x_mm"]
            dy = _finite(y_mm, "y_mm") - box["y_mm"]
        else:
            dx = dy = float(offset_mm)

        before = {id(n) for n in self.elements.elems()}
        groepen_voor = {id(n) for n in self._alle_groepen()}
        with self.elements.undoscope("Clipboard paste"):
            layers = {id(op) for op in self.elements.ops()}
            self.runner.run(f"clipboard paste -x {_mm(dx)} -y {_mm(dy)}")
            pasted = [n for n in self.elements.elems() if id(n) not in before]
            if not pasted:
                raise fault("The engine pasted nothing.")

            # The same trap as with `grid`/`radial`: `clipboard paste` shifts its copies with
            # a raw `node.matrix *= matrix`, and that assignment reports nothing to the node.
            # So the bounding box stayed in the original's place while the shape was drawn
            # elsewhere — you click the copy and the handles appear around the original. See
            # the upstream list in CLAUDE.md.
            for node in pasted:
                marker = getattr(node, "set_dirty_bounds", None)
                if marker is not None:
                    marker()

            # Remove the wrapping group the engine put around it — with the engine's own
            # `ungroup`, so that the tree is rebuilt the same way as when the user does it
            # themselves. Unless a whole group was copied: then that wrapper is exactly what
            # you wanted back.
            if count > 1 and not getattr(self, "_clipboard_group", False):
                wikkels = [
                    n
                    for n in self._alle_groepen()
                    if id(n) not in groepen_voor and getattr(n, "id", None) == "Copy"
                ]
                if wikkels:
                    self.elements.set_emphasis(wikkels)
                    self.runner.run("ungroup")
            self._unpack(layers)

        self.elements.validate_ids()
        self.elements.set_emphasis(pasted)
        self._refresh()
        return {"ids": [n.id for n in pasted], "count": len(pasted)}

    def paste_here(self) -> None:
        """What `cut` took, in the same place on the sheet that is there now."""
        with self.elements.undoscope("Clipboard paste"):
            layers = {id(op) for op in self.elements.ops()}
            self.runner.run("clipboard paste")
            self._unpack(layers)

    def _alle_groepen(self) -> list:
        return [n for n in self.elements.elem_branch.flat() if n.type == "group"]

    def set_locked(self, element_ids, locked: bool) -> dict:
        """
        Lock or unlock shapes.

        The flag is the engine's own (`node.lock`), so a design locked here opens
        locked in the wxPython interface too. Not guarded against locked shapes for
        obvious reasons: unlocking is the one verb a lock may not refuse.
        """
        # No check on an empty selection here: `_nodes` refuses that one line down, in
        # the same words every other edit uses.
        nodes = self._nodes(element_ids)
        want = bool(locked)
        changed = []
        with self.elements.undoscope("Lock" if want else "Unlock"):
            for node in nodes:
                if bool(getattr(node, "lock", False)) != want:
                    node.lock = want
                    changed.append(node.id)
        self._refresh()
        return {
            "ids": [node.id for node in nodes],
            "locked": want,
            "changed": len(changed),
        }

    def once(self, element_ids, once: bool = True) -> dict:
        """
        Burn this shape only once in a series, or on every plate again.

        What it is for: a jig frame, or the pockets that hold the pieces. You cut those
        into the board once and then fifty pieces go through them in turn. Outside a
        series the flag does nothing at all — an ordinary Burn sends the whole design —
        and that is deliberate: the mark belongs to the drawing, and which burn leaves
        it out is a decision of the run (`series.OverrunMutator`).

        The attribute name is load-bearing and the `mk` prefix is the whole of it.
        MeerK40t's SVG writer emits every non-underscore attribute of scalar type in one
        generic loop (`core/svg_io.py:457-473`), while the reader restores only the ones
        beginning with `mk` (`check_for_mk_path_attributes`, `core/svg_io.py:872-899`).
        Verified both ways in a fresh kernel: `mkonce` came back as `'1'` and a
        `burnonce` beside it was written to the file and silently dropped on reload. So
        this rides `design.svg`, every sheet and the project file
        without one line of export code.

        Switching it off **deletes** the attribute and never writes a falsy value, and
        that is not tidiness. The reader hands back whatever string the writer put there,
        so `mkonce = False` comes back as the four characters `"False"` — measured — and
        every shape ever switched off would read as "burn only once" for the rest of its
        life. There is no way back from that inside a saved file.

        Not guarded against a locked shape, for the reason locking.py gives in words: a
        lock is there to stop an accident with the geometry, and this changes none.
        """
        nodes = self._nodes(element_ids)
        want = bool(once)
        changed = []
        with self.elements.undoscope("Burn only once" if want else "Burn every time"):
            for node in nodes:
                if bool(getattr(node, "mkonce", None)) == want:
                    continue
                if want:
                    node.mkonce = "1"
                else:
                    try:
                        del node.mkonce
                    except AttributeError:  # pragma: no cover - never set on this node
                        pass
                changed.append(node.id)
        self._refresh()
        return {
            "ids": [node.id for node in nodes],
            "once": want,
            "changed": len(changed),
        }

    def _nodes(self, element_ids, protect: str | None = None):
        """
        The nodes these ids point at.

        `protect` names the verb of an edit that changes geometry or takes a shape
        away; those refuse a locked shape. It is opt-in and not the default because
        the same funnel serves the edits that a lock deliberately allows — a layer,
        a colour, a fill, bridges — and a lock that stopped those would stop you
        working instead of stopping an accident. The list of which is which is in
        locking.py, in words.
        """
        from .edits import _ids, find_nodes

        ids = _ids(element_ids)
        nodes = find_nodes(self.elements, ids)
        for node_id, node in zip(ids, nodes):
            if node is None:
                raise DesignError(
                    "That shape is no longer there. Select the shapes again.",
                    code="edit.staleElement",
                )
        if protect is not None:
            from .locking import refuse_locked

            refuse_locked(nodes, protect)
        return nodes

    # ------------------------------------------------------------- operations

    # A layer without a name got a label from the engine like
    # "Cut defaultmm/s @default #ff0000" — machine language in the place where you have to
    # recognise your own work.
    LAYER_NAMES = {
        "cut": "Cut",
        "engrave": "Engrave",
        "raster": "Raster",
        "image": "Image",
        "dots": "Dots",
    }

    def create_operation(self, kind: str, label=None, speed=None, power_percent=None) -> dict:
        command = OPERATIONS.get(kind)
        if command is None:
            raise DesignError(
                f"Unknown kind of layer: {kind}. Choose from "
                f"{', '.join(sorted(OPERATIONS))}.",
                code="layer.unknownType",
                values={"kind": kind, "known": ', '.join(sorted(OPERATIONS))},
            )
        parts = [command]
        if speed is not None:
            parts += ["-s", f"{_positive(speed, 'speed'):g}"]
        if power_percent is not None:
            percent = _finite(power_percent, "power_percent")
            if not 0 < percent <= 100:
                raise DesignError(
                    "Power must be above 0 and at most 100 percent.",
                    code="layer.powerRange",
                )
            # The console expects the engine's 0-1000 scale.
            parts += ["-p", f"{percent * 10:g}"]

        from_material = False
        before = {id(o) for o in self.elements.ops()}
        # All of it in one step: with the material's values outside, the first undo left the
        # same layer at 10 mm/s and 100 %.
        with self.elements.undoscope("Add layer"):
            self.settle_colours()
            self.runner.run(" ".join(parts))
            created = [o for o in self.elements.ops() if id(o) not in before]
            if not created:
                raise DesignError(
                    "OpenKerf could not make a layer. Try again.",
                    code="draw.noLayer",
                )
            operation = created[0]
            # A name you recognise, instead of "Cut defaultmm/s @default".
            operation.label = str(label) if label else self.LAYER_NAMES.get(kind, kind)
            # A colour of its own from the start. The engine gives raster layers black and
            # dot layers transparent; as a layer colour those are both nothing — on the canvas
            # *and* in the list you cannot see which layer you are looking at.
            # A layer that takes no lines stays out of the palette: see `settle_colours`.
            self._set_color(
                operation,
                self._next_color(self.EFFECT_COLOURS if kind in ("dots", "image") else None),
            )
            # The engine sets passes to 0 for "not set". That reads as "cut zero times", and
            # that is the number a laser operator looks at.
            if not getattr(operation, "passes", 0):
                operation.passes = 1
            self.elements.validate_ids()
            self.user_operations.add(operation.id)
            if speed is None and power_percent is None:
                from_material = self.start_from_the_material(operation)
        self._refresh()
        return {"id": operation.id, "type": operation.type, "from_material": from_material}

    # What you may still change about a grid layer.
    GRID_EDITABLE = {"output"}

    def move_operation(self, operation_id: str, direction=None, index=None) -> dict:
        """
        Move a layer in the burn order.

        The order of the children under `branch ops` *is* the order in which the machine
        burns — engrave before cut, otherwise you drop the workpiece out of the sheet
        before the caption is on it. Grid cells are skipped: they belong to one test board
        and have no order of their own among themselves.

        Two ways, one route: `direction` is one step (the ↑/↓ buttons), `index` is a
        destination (dragging, gap L1). When dragging, the list knows exactly where the
        layer has to go and not how many steps that is — converting that into steps would
        go wrong at every intervening grid cell.
        """
        if (direction is None) == (index is None):
            raise DesignError(
                "Give one of the two: 'direction' or 'index'.",
                code="layer.moveNeedsOne",
            )
        if direction is not None and direction not in ("up", "down"):
            raise DesignError(
                "The direction has to be 'up' or 'down'.",
                code="layer.moveDirection",
            )
        operation = self._operation(operation_id)
        parent = operation.parent
        if parent is None:
            raise fault("This layer is not in its own branch of the operations tree.")

        siblings = list(parent.children)
        try:
            here = siblings.index(operation)
        except ValueError:  # pragma: no cover - the tree is already inconsistent then
            raise fault("This layer is not in its own branch of the operations tree.")

        # The list counts in layers, we count in children of `branch ops`. To the user
        # "place 3" is the third *layer*, not the third node; with a test grid or an empty
        # default layer in between that is not the same number. Both ways therefore
        # compute in this list.
        plain = [node for node in siblings if self._plain_layer(node)]

        if direction is not None:
            step = -1 if direction == "up" else 1
            # One step is one visible layer further, not one node. If this stepped over
            # nodes, the layer would move past an invisible neighbour and the screen would
            # stay the same — the fault this repair fixes.
            try:
                spot = plain.index(operation)
            except ValueError:
                # Not a visible layer (a grid cell): then the old route counts.
                spot = None
            if spot is None:
                target = here + step
            else:
                buur = spot + step
                if not 0 <= buur < len(plain):
                    return {"id": operation_id, "moved": False, "index": here}
                target = siblings.index(plain[buur])
            below = direction == "down"
        else:
            try:
                wanted = int(index)
            except (TypeError, ValueError):
                raise DesignError(
                    "The index has to be a whole number.",
                    code="layer.moveIndex",
                )
            if not 0 <= wanted < len(plain):
                raise DesignError(
                    "The list of layers has changed since you started dragging. Try "
                    "again.",
                    code="layer.moveOutside",
                )
            anchor = plain[wanted]
            if anchor is operation:
                return {"id": operation_id, "moved": False, "index": here}
            target = siblings.index(anchor)
            # Moving down means: come *below* the layer that is there now. Up: above it.
            # Otherwise the layer keeps landing one place beside it and while dragging the
            # list runs a place behind.
            below = target > here
        if not 0 <= target < len(siblings):
            return {"id": operation_id, "moved": False, "index": here}

        with self.elements.undoscope("Reorder layers"):
            # `swap_node` looks like the right move here but *also* swaps both nodes'
            # children, so the references to the shapes move along and on balance nothing
            # changes. `insert_sibling` moves only the node itself — which is what "move a
            # layer up" means.
            siblings[target].insert_sibling(operation, below=below)
        self._refresh()
        return {"id": operation_id, "moved": True, "index": target}

    # How the machine should work: first what touches the surface, then what goes
    # through it. Cutting last, because a cut-out workpiece lies loose in the bed and
    # shifts under the next operation — or falls out.
    BURN_ORDER = {
        "op image": 0,
        "op raster": 1,
        "op engrave": 2,
        "op dots": 3,
        "op cut": 4,
    }

    def _plain_layer(self, node, cells=None) -> bool:
        """
        A layer as the user sees it.

        Three requirements, and the third is the one that was missing. It has to be an
        operation, it must not be a cell of a test grid, *and* it has to be on screen: **a
        fresh tree contains well over two hundred empty default layers** the engine keeps
        in reserve, and `DesignReader` leaves those out — an operation without shapes is
        not a layer, unless the user has just created it themselves (`user_operations`).

        Without that third requirement the moving computed in a list of two hundred while
        the panel showed two. What you see then: pressing "burn later" moves the layer
        neatly one place — past an invisible default layer. The API reports `moved: true`,
        the order on screen does not change, and dragging lands on a place that does not
        exist in the list you dragged from. Measured with two layers: ten empty `op cut`
        layers in between, every press of the button a feint.
        """
        if not str(getattr(node, "type", "")).startswith("op "):
            return False
        if self._is_grid_cell(node, getattr(node, "id", "") or "", cells):
            return False
        # The same rule as in `DesignReader.snapshot`: shapes in it, or just created by
        # the user. If those two drift apart, the moving goes wrong again on layers nobody
        # sees.
        if shapes_in(node):
            return True
        return (getattr(node, "id", "") or "") in self.user_operations

    def sort_operations(self) -> dict:
        """
        Engrave before cut, in one action (gap L2).

        LightBurn has `Sort Cuts Last` for this, and that is one click for the most
        expensive mistake there is: the workpiece falls out of the sheet before the caption
        is on it. A stable sort, so that two cut layers keep their order relative to each
        other — the user chose that themselves.

        Within the same kind the strength counts too (gap L7). Two cut layers are not
        interchangeable: a light score line at 5% and a through-cut at 80% belong in that
        order, because as soon as the workpiece is loose it no longer lies still for the
        rest. LightBurn sorts on that too, only the other way round — their strongest goes
        first and then the Line layers to the back; we keep one rule that does the same
        thing for every kind.

        Grid cells stay where they are: their order *is* the sweep.
        """
        parent = self.elements.op_branch
        children = list(parent.children)
        layers = [node for node in children if self._plain_layer(node)]
        if len(layers) < 2:
            return {"sorted": False, "order": [node.id for node in layers]}

        wanted = sorted(
            layers,
            key=lambda node: (
                self.BURN_ORDER.get(str(node.type), 99),
                self._sterkte(node),
            ),
        )
        if wanted == layers:
            return {"sorted": False, "order": [node.id for node in wanted]}

        with self.elements.undoscope("Engrave before cut"):
            # The first layer stays where the first layer was; the rest queues up behind
            # it in order. That way a test grid in between keeps its own place and only
            # what we sort moves.
            previous = wanted[0]
            for node in wanted[1:]:
                previous.insert_sibling(node, below=True)
                previous = node
        self._refresh()
        return {"sorted": True, "order": [node.id for node in wanted]}

    def _sterkte(self, node) -> float:
        """
        How deep this layer goes, as one number (gap L7).

        Power divided by speed times the number of passes: that is the energy per
        millimetre, and it is exactly the quantity a laser operator goes by when they say
        "heavier". It is a ranking, not physics — it only has to tell two layers of the
        same kind apart.

        A layer without a speed or a power gets 0 and therefore stays at the front;
        sorted() is stable, so among themselves those keep their order.
        """
        power = _number(getattr(node, "power", None)) or 0.0
        speed = _number(getattr(node, "speed", None)) or 0.0
        passes = float(_passes_of(node))
        if speed <= 0 or power <= 0:
            return 0.0
        return (power / speed) * max(passes, 1.0)

    # Settings a layer keeps when it changes kind. Deliberately not `dpi`/`overscan`:
    # those belong to rastering and are pointless on a cut layer — the engine gives the
    # new layer its own default for those.
    # `passes_custom` beside `passes`: without it the engine reads one pass whatever the
    # number says (`_passes_of`), and a layer of three passes burned once after the change.
    TYPE_KEEP = (
        "label", "speed", "power", "passes", "passes_custom", "output", "coolant"
    )

    def change_operation_type(self, operation_id: str, kind: str) -> dict:
        """
        Turning a cut layer into an engrave layer, with the shapes in it (gap L3).

        The engine knows no "change the type of this operation": the type is in the node's
        class. What *is* possible is making a new operation, moving the references and
        removing the old one — exactly what you would do by hand, but without losing the
        assignments. All within one undo scope, so one undo puts it back.
        """
        if kind not in OPERATIONS:
            raise DesignError(
                f"Unknown kind of layer: {kind}. Choose from "
                f"{', '.join(sorted(OPERATIONS))}.",
                code="layer.unknownType",
                values={"kind": kind, "known": ', '.join(sorted(OPERATIONS))},
            )
        old = self._operation(operation_id)
        if self._is_grid_cell(old, operation_id):
            raise DesignError(
                "This layer is one square of a test grid, so its kind is part of the "
                "test and stays as it is.",
                code="layer.gridCell",
            )
        if str(old.type) == f"op {kind}" or (
            kind == "image" and str(old.type) == "op image"
        ):
            return {"id": operation_id, "type": old.type, "changed": False}

        parent = old.parent
        siblings = list(parent.children)
        here = siblings.index(old)
        colour = self._usable_color(old)
        kept = {
            name: getattr(old, name, None)
            for name in self.TYPE_KEEP
            if getattr(old, name, None) is not None
        }
        # A layer still called "Cut" because it was born that way should be called
        # "Engrave" after the conversion — otherwise there is a cut layer in the list that
        # engraves. A name the user gave *themselves* stays: that says what the layer is
        # for and not what it does.
        default = {f"op {k}": v for k, v in self.LAYER_NAMES.items()}
        if kept.get("label") == default.get(str(old.type)):
            kept["label"] = self.LAYER_NAMES.get(kind, kind)
        shapes = [
            reference.node
            for reference in list(old.children)
            if getattr(reference, "node", None) is not None
        ]
        # Not every kind takes every shape, and the ones it will not take are dropped by
        # `add_reference` without a word. Measured before this refusal existed: a cut layer
        # holding one rectangle, changed to Dots, answered `200 {"elements": 1}` — claiming
        # it had carried the rectangle over — and the new layer held nothing. The shape was
        # not lost (it stays on the bed, layerless), but the answer was untrue and the
        # screen said nothing, so the reader was left with an empty layer that refuses
        # everything and a preview saying there is nothing to burn. That is where this
        # question came from.
        #
        # Refusing rather than dropping, because emptying somebody's layer is not a side
        # effect: they can take the shapes out themselves, and then it is their decision.
        _refuse_effects(kind, shapes)
        unwanted = [node for node in shapes if not _may_hold(kind, node)]
        if unwanted:
            raise DesignError(
                f"{len(unwanted)} shapes in this layer are not points, and a Dots layer "
                "takes only points. Move everything else to another layer first.",
                code="layer.typeWontHold",
                values={"n": len(unwanted)},
            )

        with self.elements.undoscope("Change layer type"):
            before = {id(o) for o in self.elements.ops()}
            self.runner.run(OPERATIONS[kind])
            created = [o for o in self.elements.ops() if id(o) not in before]
            if not created:
                raise DesignError(
                    "OpenKerf could not make a layer. Try again.",
                    code="draw.noLayer",
                )
            fresh = created[0]
            for name, value in kept.items():
                setattr(fresh, name, value)
            if colour:
                self._set_color(fresh, colour)
            for node in shapes:
                fresh.add_reference(node)
            # In the old one's place: the burn order is the reason the list has an order,
            # and that must not jump because you adjust the kind.
            old.insert_sibling(fresh, below=False)
            old.remove_node()

        self.elements.validate_ids()
        self.user_operations.discard(operation_id)
        self.user_operations.add(fresh.id)
        if self._layer_chosen == operation_id:
            self._layer_chosen = fresh.id
        self._refresh()
        return {
            "id": fresh.id,
            "type": fresh.type,
            "changed": True,
            "replaced": operation_id,
            "index": here,
            "elements": len(shapes),
        }

    # ------------------------------------------------------- air assist (B11)
    #
    # The engine puts air assist per operation in `coolant`: 0 is "leave it", 1 is on,
    # 2 is off. `cutplan` translates that into `coolant_on`/`coolant_off` — but *only* when
    # the device has claimed a method. If it has not, the engine writes a complaint on the
    # console channel and nothing else happens. A switch that silently does nothing is
    # worse than no switch, so we only show it when the driver knows it (decision B11).
    COOLANT_ON = 1
    COOLANT_OFF = 2

    # Methods that can be claimed but do nothing to the machine.
    #
    # Gap L8. The engine knows three: `gcode_m7` and `gcode_m8` (grbl-only, which really
    # switch something) and `popup` — "Warnmessage". That third sends no signal at all to
    # the laser; it calls `kernel.yesno`, and outside the wxPython GUI that is an `input()`
    # on stdin (kernel.py:4217). We run headless, so then the spooler thread sits waiting
    # for a key nobody presses — nobody is looking at that terminal, the UI is a browser —
    # or it falls over with EOFError as soon as stdin closes.
    #
    # Offering a switch that leaves the job hanging is worse than no switch. On a Ruida
    # `popup` is the only claimable method (the other two carry `constraints="grbl"`), and
    # so air assist is not something we can promise there. See the finding at L8.
    LOZE_COOLANTS = {"popup"}

    def air_assist_supported(self) -> bool:
        """Does the active machine have a command that really switches the blower?"""
        coolant = getattr(getattr(self.kernel, "root", None), "coolant", None)
        device = getattr(self.kernel, "device", None)
        if coolant is None or device is None:
            return False
        try:
            if coolant.get_device_function(device) is None:
                return False
            chosen = coolant.get_device_coolant(device) or {}
            return str(chosen.get("id", "")) not in self.LOZE_COOLANTS
        except Exception:  # pragma: no cover - a driver that does not co-operate
            return False

    # Dropping more than 20 mm between two passes is no longer a cutting pass but a
    # mistyped number, and a Z axis that runs that far knocks against the head.
    Z_STEP_LIMIT_MM = 20.0

    def z_step_supported(self) -> bool:
        """
        Can this machine move the Z axis between two passes?

        Two requirements, and both are needed. The driver has to **have** a Z axis
        (`supports_z_axis`, a setting only the GRBL device knows) and there has to be a
        `z_move` command registered that moves it. On a Ruida there is neither: that driver
        does not know the word, so this field should not be on the screen there either
        (decision B11).
        """
        device = getattr(self.kernel, "device", None)
        if device is None or not getattr(device, "supports_z_axis", False):
            return False
        # The same question the console parser asks, so the same answer.
        return bool(self.kernel.find("command", "None", "z_move$"))

    def switch_operations(self, operation_ids, on: bool) -> dict:
        """
        Several layers on or off as one step, so that one undo brings them all back.

        `ids` are the ones that are that way now. A layer that is gone by then is not in it:
        whoever puts back what was left out must not fail over one that was removed.
        """
        if not isinstance(operation_ids, list) or not isinstance(on, bool):
            raise DesignError(
                "Say which layers, and whether they burn.", code="draw.switchLayers"
            )
        wanted = {str(one) for one in operation_ids}
        found = [op for op in self.elements.ops() if op.id in wanted]
        if any(bool(op.output) != on for op in found):
            with self.elements.undoscope("Switch layers on" if on else "Switch layers off"):
                for operation in found:
                    operation.output = on
            self._refresh()
        return {"ids": [op.id for op in found], "output": on}

    def update_operation(self, operation_id: str, **fields) -> dict:
        operation = self._operation(operation_id)
        if self._is_grid_cell(operation, operation_id):
            blocked = sorted(
                k for k, v in fields.items() if v is not None and k not in self.GRID_EDITABLE
            )
            if blocked:
                raise DesignError(
                    "This layer is one square of a test grid, so its values are the "
                    "test. You can only switch it on or off.",
                    code="layer.gridCellValues",
                )
        applied = {}
        with self.elements.undoscope("Change layer"):
            if "label" in fields and fields["label"] is not None:
                # A layer with no name is a layer you cannot point at. The library
                # refuses the same act for a material (`library.add_material`), and the
                # panel's own list would show a nameless row you can only tell from its
                # neighbour by the number on its chip. Measured before this: PATCH with
                # "   " answered 200 and left the layer without a name (P12).
                name = str(fields["label"]).strip()
                if not name:
                    raise DesignError(
                        "A layer needs a name.",
                        code="layer.needsName",
                    )
                operation.label = name
                applied["label"] = operation.label
            if fields.get("speed") is not None:
                operation.speed = _positive(fields["speed"], "speed")
                applied["speed"] = operation.speed
            if fields.get("power_percent") is not None:
                percent = _finite(fields["power_percent"], "power_percent")
                if not 0 < percent <= 100:
                    raise DesignError(
                        "Power must be above 0 and at most 100 percent.",
                        code="layer.powerRange",
                    )
                operation.power = percent * 10
                applied["power"] = operation.power
            if fields.get("passes") is not None:
                operation.passes_custom = True
                operation.passes = int(_positive(fields["passes"], "passes"))
                applied["passes"] = operation.passes
            if fields.get("z_step_mm") is not None:
                # Dropping per pass: in thick material you cut in layers and the focus
                # goes down with every pass. The engine does not know this — to it a pass
                # is a counter on one cutcode object, and so all the passes literally share
                # one settings dict. So we build it up in the plan (see
                # CommandRunner.start_job) and only store what the user chose here.
                step = _finite(fields["z_step_mm"], "z_step_mm")
                if step and not self.z_step_supported():
                    raise DesignError(
                        "OpenKerf cannot move a Z axis on this machine. Switch on the "
                        "Z axis in the machine settings, or leave this field empty.",
                        code="layer.noZAxis",
                    )
                if abs(step) > self.Z_STEP_LIMIT_MM:
                    raise DesignError(
                        "That is too far for one pass. Fill in at most "
                        f"{self.Z_STEP_LIMIT_MM:g} mm, up or down.",
                        code="layer.zStepRange",
                        values={"max": self.Z_STEP_LIMIT_MM},
                    )
                # 0 is "off", not "drop zero millimetres": without that difference a
                # switched-off step would still produce the split plan.
                operation.z_step_mm = step or None
                applied["z_step_mm"] = operation.z_step_mm
            if fields.get("output") is not None:
                operation.output = bool(fields["output"])
                applied["output"] = operation.output
            if fields.get("color") is not None:
                # A layer colour is identification, not a setting: it decides how the
                # shapes are drawn on the canvas and what the user recognises their layer
                # by. The engine wants a Color, not a string.
                applied["color"] = self._set_color(operation, fields["color"])
            if fields.get("dpi") is not None:
                # The line spacing of a raster engraving; too high costs hours.
                dpi = _positive(fields["dpi"], "dpi")
                if not 10 <= dpi <= 2000:
                    raise DesignError(
                        "The DPI has to be between 10 and 2000.",
                        code="layer.dpiRange",
                    )
                set_layer_dpi(operation, dpi)
                applied["dpi"] = dpi
            if fields.get("overscan_mm") is not None:
                distance = _finite(fields["overscan_mm"], "overscan_mm")
                if not 0 <= distance <= 50:
                    raise DesignError(
                        "Overscan has to be between 0 and 50 mm.",
                        code="layer.overscanRange",
                    )
                # The engine wants a length *with* a unit, not a bare number.
                operation.overscan = f"{distance}mm"
                applied["overscan"] = operation.overscan
            if fields.get("bidirectional") is not None:
                operation.bidirectional = bool(fields["bidirectional"])
                applied["bidirectional"] = operation.bidirectional
            if fields.get("air_assist") is not None:
                # Off is explicitly off (2), not "leave it" (0): a layer that burns
                # *after* a layer with air assist has to really shut the blower. With 0 it
                # stays on and the user thinks it is off because the switch says so.
                if not self.air_assist_supported():
                    raise DesignError(
                        "OpenKerf cannot switch the air assist of this machine. Choose "
                        "in the machine settings first how it is switched.",
                        code="layer.noAirAssist",
                    )
                aan = bool(fields["air_assist"])
                operation.coolant = self.COOLANT_ON if aan else self.COOLANT_OFF
                applied["air_assist"] = aan
        self._refresh()
        return {"id": operation_id, "applied": applied}

    # ---------------------------------------------------------------- palet

    def layer_for_color(self, color: str, memory: dict | None = None) -> dict:
        """
        The layer with this palette colour, freshly created if need be (decision B2).

        For us colour is a layer's identity, so "the layer of red" is an unambiguous
        question: there is at most one. Test grid cells do not count — those belong to a
        test board and their values are fixed.

        A fresh layer starts at what that colour did on this machine before. That is the
        whole point of the memory: a layer that starts blank forces you to think up two
        numbers every time.
        """
        wanted = self._valid_color(color)
        self.elements.validate_ids()
        for op in self.elements.ops():
            # Only real operations: an effect carries a colour too, but it is a container
            # in the element tree and not a layer.
            if not str(op.type).startswith("op "):
                continue
            # A test board's layers do not count: the cells because their values *are*
            # the trial, the label layer because it carries the engine's blue default
            # colour and so would casually turn out to be the layer "of blue".
            if self._is_board_layer(op):
                continue
            if self._usable_color(op) == wanted:
                return {"id": op.id, "type": op.type, "created": False}

        memory = memory or {}
        kind = str(memory.get("type") or "cut")
        if kind not in OPERATIONS:
            kind = "cut"
        if self.setting_for(f"op {kind}") is not None:
            memory = {}
        made = self.create_operation(
            kind,
            speed=memory.get("speed_mm_s"),
            power_percent=memory.get("power_percent"),
        )
        operation = self._operation(made["id"])
        # create_operation hands out the next free palette colour; here the colour is
        # precisely the reason the layer exists.
        self._set_color(operation, wanted)
        self._refresh()
        return {
            "id": operation.id,
            "type": operation.type,
            "created": True,
            "from_material": made["from_material"],
        }

    def _seed_from_memory(self, before_ops: set) -> None:
        """
        Putting a layer the classification creates itself onto the material or the memory.

        Whoever picks a palette colour and then draws has the engine make a layer — not
        us. Without this it starts at the factory setting, while the user has just chosen a
        colour they *know* what they did with. B2 promises that a fresh layer does not start
        blank; this is the other half of that promise.
        """
        for op in self.elements.ops():
            if id(op) in before_ops or not str(op.type).startswith("op "):
                continue
            colour = self._usable_color(op)
            if colour is None:
                # The classification gives such a fresh layer the drawing colour *with*
                # alpha zero ("#0090ff00"). That is the same colour and yet not a colour:
                # on the canvas the layer fell back on the first palette colour, so you
                # drew in blue and got red. Taking the alpha off is the whole repair
                # here.
                colour = normalise(str(getattr(op, "color", ""))[:7])
                if colour is None:
                    continue
                self._set_color(op, colour)
            if self.start_from_the_material(op):
                continue
            try:
                remembered = self.color_memory(colour) or {}
            except Exception:
                continue
            if remembered.get("speed_mm_s"):
                op.speed = float(remembered["speed_mm_s"])
            if remembered.get("power_percent"):
                op.power = float(remembered["power_percent"]) * 10

    def paint(self, element_ids, color: str, memory: dict | None = None) -> dict:
        """
        Put the selection in the layer of this colour — moving, not adding.

        One click on a palette swatch, where through the layers panel it took three actions
        (tab, find the layer, "into this"). Moving and not adding, because that is what a
        user means by "make this red": a shape that is in two layers afterwards burns
        twice.

        The shape's stroke colour goes along. In MeerK40t the stroke colour *is* what the
        classification works on, so without that the shape jumps back to its old layer when
        an SVG is reloaded.
        """
        from meerk40t.svgelements import Color

        wanted = self._valid_color(color)
        nodes = self._nodes(element_ids)
        with self.elements.undoscope("Move to layer"):
            layer = self.layer_for_color(wanted, memory)
            operation = self._operation(layer["id"])
            # What this layer cannot hold stays where it is. It used to leave its own layer and
            # was in none after that: an outline sent to a photo layer burned nothing.
            takes = getattr(operation, "_allowed_elements", ())
            nodes = [node for node in nodes if node.type in takes]
            if not nodes:
                raise DesignError(
                    "This layer cannot hold these shapes, so nothing was changed. Dots "
                    "takes only points; Cut and Line engrave take no images. Choose "
                    "another layer.",
                    code="layer.takesOnly",
                )

            through = self._effects_to(nodes, operation)
            for node in nodes:
                effects.leave_layers(node)
                if id(node) not in through:
                    operation.add_reference(node)
                    joins(operation, node)
                if hasattr(node, "stroke"):
                    node.stroke = Color(wanted)
                    # As the engine does it itself in `element_stroke`: no altered(),
                    # because that throws the cached geometry away.
                    node.translated(0, 0)
        self.elements.signal("element_property_reload", nodes)
        self._refresh()
        return {
            "operation_id": operation.id,
            "created": layer["created"],
            "from_material": layer.get("from_material", False),
            "ids": [n.id for n in nodes],
        }

    def _effects_to(self, nodes, target) -> set:
        """
        The hatch or wobble of these shapes to the layer they go to. Before the shapes.

        "Into one layer, and into no other" is the promise of both ways to move a shape, and
        a hatch left behind kept the shape burning in its old layer. Of an effect that holds
        more shapes than these, only their part goes. A layer that fills or dots an area
        cannot hold one; then the layer does the filling and the effect is gone.

        Hands back the shapes that a wobble burns there, so that their outline does not.
        """
        kind = str(target.type).replace("op ", "", 1)
        through = set()
        for effect, chosen in effects.holding(nodes):
            layers = effects.layers_of(effect)
            if len(chosen) < len(effects.shapes_of(effect)):
                effect = effects.alike(effect, chosen)
            if not layers or not _may_hold(kind, effect):
                effects.dissolve(effect)
                continue
            effects.leave_layers(effect)
            target.add_reference(effect)
            if effect.type == effects.WOBBLE:
                through |= {id(node) for node in chosen}
        return through

    def set_default_color(self, color: str, layer_id: str | None = None) -> dict:
        """
        De colour waarin fresh work getekend wordt.

        `default_stroke` is the colour the engine gives every new shape, so this is
        exactly LightBurn's "clicking without a selection sets the colour for new work" —
        no bookkeeping of our own beside it.
        """
        from meerk40t.svgelements import Color

        wanted = self._valid_color(color)
        self.elements.default_stroke = Color(wanted)
        self._colour_chosen = normalise(wanted)
        self._layer_chosen = layer_id
        return {"color": wanted}

    #: The colour somebody took for new work, as opposed to one we moved to.
    _colour_chosen: str | None = None
    #: The layer that was chosen with it, for when another one has that colour too.
    _layer_chosen: str | None = None

    def default_color(self) -> str | None:
        """
        The colour new work is drawn in: one of the palette, or of a layer somebody chose.

        The engine starts at `#0000ff`, and that colour is in none of the ten swatches
        under the canvas. That produced a strip in which no swatch was on while a colour
        *was* active, and — worse — the layer that turned out to be "of blue" was the test
        grid's label layer: `Grid labels`, at 80 mm/s @ 30%. The bottom edge then blithely
        reported "layer 1 · Grid labels" as the layer of your next shape.

        So we shift once to the first palette colour. Only when the engine is on a colour
        the palette does not know: if the user has chosen a swatch themselves, that choice
        stays.
        """
        try:
            colour = normalise(str(self.elements.default_stroke.hexrgb))
        except (AttributeError, TypeError, ValueError):
            colour = None
        palet = {normalise(c) for c in self.PALETTE}
        if colour == self._colour_chosen:
            # A layer with a colour of its own can be in hand too: a photo's area layer, or
            # one of an imported file. For as long as it is there.
            palet |= {self._usable_color(op) for op in self.layers_in_the_list()}
        if colour is not None and colour not in palet:
            self._shift_default(self.PALETTE[0])
        return self.stand_apart() or colour

    def stand_apart(self) -> str | None:
        """
        The colour for new work, moved away from a layer it looks like. Before every shape.

        Measured: an SVG with a cut line in #ff0000, and a rectangle drawn after it got our
        own red: 0.069 apart, the same on the bed, and one cut while the other engraved. A
        colour somebody took themselves stays, and so does one that is not in the palette.
        """
        try:
            colour = normalise(str(self.elements.default_stroke.hexrgb))
        except (AttributeError, TypeError, ValueError):
            return None
        if colour == self._colour_chosen or colour not in {normalise(c) for c in self.PALETTE}:
            return colour
        shown = [c for c in (self._usable_color(op) for op in self._shown_layers()) if c]
        if colour not in map(normalise, shown) and any(
            colour_distance(colour, one) < LOOKS_THE_SAME for one in shown
        ):
            return self._shift_default(self._next_color()) or colour
        return colour

    def _shift_default(self, colour: str) -> str | None:
        try:
            wanted = self.set_default_color(colour)["color"]
        except (AttributeError, DesignError, TypeError, ValueError):
            return None
        # Ours, and not what somebody chose: it may move on again.
        self._colour_chosen = None
        return wanted

    @staticmethod
    def _valid_color(color) -> str:
        wanted = normalise(color)
        if wanted is None:
            raise DesignError(
                "The colour has to be a #rrggbb value.",
                code="layer.badColor",
            )
        return wanted

    def delete_operation(self, operation_id: str) -> dict:
        operation = self._operation(operation_id)
        with self.elements.undoscope("Remove layer"):
            # Only the operation disappears; the elements themselves stay, because they
            # can be in several layers.
            operation.remove_node()
            effects.drop_idle(self.elements)
        self.user_operations.discard(operation_id)
        self._refresh()
        return {"removed": operation_id}

    def merge_operation(self, operation_id: str, target_id: str) -> dict:
        """
        One layer's shapes into another, and the emptied layer gone — one undo step.

        Why: an import that makes two layers of one colour leaves the user cleaning up,
        and removing a layer alone leaves its shapes in no layer — on the bed, burning
        nothing. Moving them first by hand meant selecting the layer's shapes, putting
        them in the other layer, then removing; three steps for what is one thought.

        Refused before anything moves, so a refusal leaves both layers as they were:
        merging a layer into itself, a cell of a test grid on either side (its settings
        are the test), and a target that will not take some of the shapes (a dots
        layer takes points only — `add_reference` would drop the rest without a word).
        """
        source = self._operation(operation_id)
        target = self._operation(target_id)
        if source is target:
            raise DesignError(
                "A layer cannot be merged with itself. Choose another layer.",
                code="layer.mergeSelf",
            )
        for node, node_id in ((source, operation_id), (target, target_id)):
            if self._is_grid_cell(node, node_id):
                raise DesignError(
                    "This layer is one square of a test grid. Its shapes and values "
                    "are the test, so it cannot be merged.",
                    code="layer.mergeGridCell",
                )
        shapes = [
            reference.node
            for reference in list(source.children)
            if getattr(reference, "node", None) is not None
        ]
        kind = str(target.type).replace("op ", "", 1)
        _refuse_effects(kind, shapes)
        unwanted = [node for node in shapes if not _may_hold(kind, node)]
        if unwanted:
            n = len(unwanted)
            # One plural sentence, the way `stencil.singleStroke` does it; the catalogue
            # says the one-shape case with `{one, other}`.
            raise DesignError(
                f"{n} shapes do not go into “{operation_label(target)}”: that layer "
                "takes only points. Choose another layer.",
                code="layer.mergeWontHold",
                values={"n": n, "label": operation_label(target)},
            )
        moved = 0
        with self.elements.undoscope("Merge layer"):
            for node in shapes:
                if any(getattr(c, "node", None) is node for c in target.children):
                    continue
                target.add_reference(node)
                joins(target, node)
                moved += 1
            source.remove_node()
        self.user_operations.discard(operation_id)
        self._refresh()
        return {
            "removed": operation_id,
            "into": target_id,
            "moved": moved,
            "already_there": len(shapes) - moved,
        }

    # Shapes that have an inside. A line and a point have none, and the engine would set
    # the fill but never do anything with it — a button that switches on and does
    # nothing.
    FILLABLE = ("elem rect", "elem ellipse", "elem path", "elem polyline")

    def fill(self, element_ids, filled: bool = True, color=None) -> dict:
        """
        Giving a shape a fill, or taking it off again.

        Why this is needed: our rasteriser fills what has a `fill` and only draws a line
        around what has none (`rasterizer.py`). A square you draw in OpenKerf has none, so
        in a raster layer it burned its outline. Measured on a 100×100 pixel image: 8%
        black before, over 90% after.

        Watch out when reading an estimate: the **time** does not change because of this.
        A raster layer scans the bounding box line by line, filled or not — measured on a
        30 mm square: 123.7 s in both cases. Only the outcome differs, and that is exactly
        why an empty raster layer is so easy to overlook.

        By default the colour follows the shape's own stroke. In MeerK40t the colour *is*
        what the classification works on; a fill in another colour can make the shape land
        in a different layer from its own stroke at the next classification.
        """
        nodes = self._nodes(element_ids)
        wanted = self._valid_color(color) if color is not None else None

        kan = [n for n in nodes if str(getattr(n, "type", "")) in self.FILLABLE]
        skipped = len(nodes) - len(kan)
        filled_count = 0
        cleared = 0
        with self.elements.undoscope("Fill" if filled else "Remove fill"):
            for node in kan:
                self.elements.set_emphasis([node])
                if not filled:
                    self.runner.run("fill none")
                    cleared += 1
                    continue
                colour = wanted or self._shape_color(node)
                self.runner.run(f"fill {colour}")
                filled_count += 1
        self.elements.set_emphasis(nodes)
        self._refresh()
        return {
            "ids": [n.id for n in nodes],
            "filled": filled_count,
            "cleared": cleared,
            "skipped": skipped,
        }

    def _shape_color(self, node) -> str:
        """The stroke colour of the shape, or else the colour for new work."""
        stroke = getattr(node, "stroke", None)
        hex_value = getattr(stroke, "hexrgb", None) or getattr(stroke, "hex", None)
        if hex_value:
            return str(hex_value)[:7]
        return self.default_color() or "#000000"

    def single_layer(self, element_ids, kind: str = "cut", operation_id=None) -> dict:
        """
        Everything in the selection into one layer, and into no other.

        What an import costs without this action: a drawing comes in in the layer the
        engine finds for it — for a black line that is a raster layer, because
        `classify_black_as_raster` is on — and anybody who wants to cut it first throws away
        the layers they do not want, makes a cut layer and assigns everything again.

        The detaching is the core of it, not the assigning. An element may be in several
        layers (operations hold references, not elements), so assigning alone leaves the
        shape in its old layer and burns it twice.

        This is the same move as `paint`, with a different address: `paint` asks for a
        **colour** (the strip under the canvas), this for a **kind**. That difference is the
        whole point — "this has to be cut" is what somebody means, and which swatch in the
        strip is the cut layer they do not know. The stroke colour goes along for the same
        reason as there: in MeerK40t the stroke colour is what the classification works on,
        so without it the shape jumps back to its old layer at the next classification.
        """
        from meerk40t.svgelements import Color
        nodes = self._nodes(element_ids)

        if operation_id is not None:
            target = self._operation(operation_id)
            created = False
        else:
            wanted = _OPERATION_TYPES.get(kind)
            if wanted is None:
                raise DesignError(
                    f"Unknown kind of layer: {kind}. Choose from "
                    f"{', '.join(sorted(OPERATIONS))}.",
                    code="layer.unknownType",
                    values={"kind": kind, "known": ', '.join(sorted(OPERATIONS))},
                )
            bestaand = [
                op
                for op in self.elements.ops()
                if str(op.type) == wanted and not self._is_board_layer(op)
            ]
            created = not bestaand
            target = (
                bestaand[0]
                if bestaand
                else self._operation(self.create_operation(kind)["id"])
            )

        colour = getattr(target, "color", None)
        # Ask before anything is taken out. `add_reference` drops what a kind will not hold
        # without a word, so a rectangle sent to a Dots layer left the layer it was in and
        # arrived nowhere: still on the bed, and in no layer at all.
        moving = [node for node in nodes if target.valid_node_for_reference(node)]
        refused = len(nodes) - len(moving)
        if refused and not moving:
            raise DesignError(
                "This layer cannot hold these shapes, so nothing was changed. Dots "
                "takes only points; Cut and Line engrave take no images. Choose "
                "another layer.",
                code="layer.takesOnly",
            )

        assigned = 0
        removed = 0
        with self.elements.undoscope("Into one layer"):
            through = self._effects_to(moving, target)
            for node in moving:
                # The node knows itself which layers it hangs in; that is shorter than
                # walking all the layers, and it is how `paint` does it too.
                for reference in list(getattr(node, "_references", [])):
                    if reference.parent is None:
                        continue
                    if reference.parent is target:
                        continue
                    reference.remove_node()
                    removed += 1
                if id(node) in through:
                    assigned += 1
                elif not any(getattr(c, "node", None) is node for c in target.children):
                    target.add_reference(node)
                    joins(target, node)
                    assigned += 1
                if colour is not None and hasattr(node, "stroke"):
                    node.stroke = Color(colour)
                    # As the engine does it in `element_stroke`: no altered(), because
                    # that throws the cached geometry away.
                    node.translated(0, 0)
        self.elements.signal("element_property_reload", nodes)
        self.elements.set_emphasis(nodes)
        self._refresh()
        answer = {
            "operation_id": target.id,
            "type": str(target.type),
            "assigned": assigned,
            "removed": removed,
            "created": created,
        }
        if refused:
            # The same shape of answer as `edits.assign`: what fits has moved, what does
            # not is still where it was, and that may not be silent.
            answer["refused"] = refused
            answer["why"] = _takes_only(target, refused)
        return answer

    def prune_operations(self) -> dict:
        """
        Empty layers gone.

        An empty project has twelve of them before you have done anything — at startup
        the engine creates a raster layer, two engrave layers and nine cut layers, one per
        palette colour. Anybody classifying a drawing keeps half of those as empty rows in
        the list.

        A layer with only dead references counts as empty: after splitting a path a layer
        keeps a reference to the vanished original, and that layer means nothing any more.
        A test board's layers stay, empty as well: they belong to a board and go out as a
        whole.
        """
        levend = {id(node) for node in self.elements.elems()}

        def heeft_werk(operation) -> bool:
            return any(id(shape) in levend for shape in shapes_in(operation)) or any(
                str(getattr(child, "type", "")) != "reference"
                for child in operation.children
            )

        doomed = [
            op
            for op in self.elements.ops()
            if str(op.type).startswith("op ")
            and not self._is_board_layer(op)
            and not heeft_werk(op)
        ]
        if not doomed:
            return {"removed": 0, "ids": []}

        ids = [op.id for op in doomed]
        with self.elements.undoscope("Clear out empty layers"):
            for op in doomed:
                op.remove_node()
        for operation_id in ids:
            self.user_operations.discard(operation_id)
        self._refresh()
        return {"removed": len(ids), "ids": ids}

    def delete_all_operations(self) -> dict:
        """
        Every ordinary layer gone in one action.

        Per layer that costs three clicks (expand, delete, confirm), so anybody wanting
        to reclassify an imported SVG with ten colours clicks thirty times. Here it is once,
        with the same promise as for one layer: **the shapes stay.** Afterwards they are in
        no layer at all and the canvas draws them dotted — visible work without a
        destination, exactly what you want to see before you reclassify.

        A test grid's layers do not count: they belong to one board and go out as a whole
        ("Remove the grid from the design"). Throwing them away separately would leave half
        a test result behind — and that also held for the label layer, which *did* die
        here: every board's captions and border frame were left behind without a layer and
        so no longer burned, on a board where nothing else looked wrong.
        """
        doomed = [
            op
            for op in self.elements.ops()
            if str(op.type).startswith("op ") and not self._is_board_layer(op)
        ]
        if not doomed:
            raise DesignError(
                "There are no layers to remove.",
                code="layer.noneToRemove",
            )
        ids = [op.id for op in doomed]
        with self.elements.undoscope("Remove all layers"):
            for op in doomed:
                op.remove_node()
            effects.drop_idle(self.elements)
        for operation_id in ids:
            self.user_operations.discard(operation_id)
        self._refresh()
        # The number of shapes with it, because that is the promise: they are still there.
        return {"removed": ids, "kept_elements": sum(1 for _ in self.elements.elems())}

    # The same ten as `--layer-1..10` in tokens.css and LAYER_COLORS in the frontend.
    # They are here a second time because a new layer has to get its colour from the
    # engine, not only from whichever panel happens to show it. In design system v3.3
    # layer 4 went from #46A758 to #0F9B32: under red-green blindness the old green could
    # not be separated from layers 9 and 10.
    PALETTE = (
        "#E5484D", "#F76B15", "#FFC53D", "#0F9B32", "#12A594",
        "#0090FF", "#8E4EC6", "#E93D82", "#8D6E63", "#607D8B",
    )

    @staticmethod
    def _usable_color(op) -> str | None:
        """
        A layer's colour, or nothing when the engine gave none.

        A cut layer gets red, but a raster layer black and a dot layer fully transparent.
        As a layer colour those last two are not a colour: invisible on the canvas and
        indistinguishable in the list.
        """
        color = getattr(op, "color", None)
        if color is None:
            return None
        if getattr(color, "alpha", 255) == 0 or getattr(color, "value", None) is None:
            return None
        text = str(getattr(color, "hexrgb", "") or "").lower()
        return None if text in ("", "#000000") else text

    #: The colours of a layer for a hatch or a wobble; none of them is in the palette, so
    #: that no shape drawn in a palette colour ends up in such a layer.
    EFFECT_COLOURS = (
        "#84CC16", "#C026D3", "#06B6D4", "#4338CA", "#A16207", "#FB7185", "#166534", "#7F1D1D",
    )

    def _effect_layer(self, effect, before: set, speed, power):
        """
        The layer that burns this hatch or wobble, and no other.

        The engine puts it with the first lines of its colour, blue: in its own spare layer,
        at 20 mm/s and 100 % and with a name like every other, or with the blue lines of the
        drawing. Instead it gets a layer of its own, behind that one. Which stays as it was,
        and goes on taking the shapes of its colour.

        A second hatch goes with the first, with the speed and power it has by now.
        """
        landed = effects.layers_of(effect)
        effects.leave_layers(effect)
        # Not a layer somebody made: that one has a colour of the palette.
        palette = {normalise(c) for c in self.PALETTE}
        others = [
            op
            for op in self.elements.ops()
            if effects_only(op)
            and normalise(str(getattr(op, "color", "") or "")[:7]) not in palette
        ]
        joins = [op for op in others if effects_only(op) == effect.type]
        if joins:
            layer = joins[0]
        else:
            branch = self.elements.op_branch
            behind = others[-1:] or [op for op in landed if id(op) in before][:1]
            place = branch.children.index(behind[0]) + 1 if behind else None
            layer = branch.add(type="op engrave", pos=place, speed=speed, power=power)
            layer.label = None
            self._set_color(layer, self._effect_colour())
        layer.add_reference(effect)
        for op in landed:
            if id(op) not in before and not op.children:
                op.remove_node()
        return layer

    def _effect_colour(self) -> str:
        """A colour that no layer and no shape has, so that this layer takes no shape by it."""
        taken = {normalise(c) for c in self.PALETTE}
        for node in [*self.elements.ops(), *self.elements.elems()]:
            for side in ("color", "stroke", "fill"):
                taken.add(normalise(str(getattr(node, side, None) or "")[:7]))
        for candidate in self.EFFECT_COLOURS:
            if normalise(candidate) not in taken:
                return candidate
        step = 0
        while True:
            red, green, blue = colorsys.hls_to_rgb((step * 0.618) % 1, 0.45, 0.7)
            candidate = "#%02x%02x%02x" % tuple(round(255 * v) for v in (red, green, blue))
            if normalise(candidate) not in taken:
                return candidate
            step += 1

    def _next_color(self, first=None) -> str:
        """
        A palette colour that no layer on the screen has, nor one that looks like it.

        Only the layers on the screen: the engine keeps over two hundred empty ones, and with
        those counted the palette was always full and two layers got the same colour. Is it
        full for real, then the colour that differs most from all of them.
        """
        return self._free_colour(
            [c for c in (self._usable_color(op) for op in self._shown_layers()) if c], first
        )

    def _free_colour(self, used, first=None) -> str:
        for candidate in first or self.PALETTE:
            if all(colour_distance(candidate, one) >= LOOKS_THE_SAME for one in used):
                return candidate
        spread = [
            "#%02x%02x%02x" % tuple(round(255 * v) for v in colorsys.hls_to_rgb(h / 24, light, 0.7))
            for light in (0.45, 0.3, 0.62)
            for h in range(24)
        ]
        return max(
            [*self.PALETTE, *spread],
            key=lambda one: min(colour_distance(one, other) for other in used),
        )

    def layers_in_the_list(self) -> list:
        """The layers somebody sees and may change: no test board, no empty reserve."""
        return [op for op in self._shown_layers() if not self._is_board_layer(op)]

    def _shown_layers(self) -> list:
        # The boards once, and not per layer: with 100 squares on the bed and 32 boards in the
        # library that took 205 ms after every change.
        cells = self.grid_operations()
        return [
            op
            for op in self.elements.ops()
            if (op.children or op.id in self.user_operations) and self._plain_layer(op, cells)
        ]

    def settle_colours(self) -> None:
        """
        Give every layer on the screen a colour of its own, once, and leave it at that.

        The engine makes a layer with a transparent or a black colour. The screen filled one
        in by the place in the list, so it changed with every layer that came before it:
        measured, a red line from a file was in a green layer, after a photo in a teal one
        and after a point in a yellow one. After every change (`gate.Passing`) and on opening.

        The colour under the transparency is kept: that is the one the lines were drawn in.
        """
        if not any(
            (op.children or op.id in self.user_operations) and self._usable_color(op) is None
            for op in self.elements.ops()
            if str(op.type).startswith("op ")
        ):
            return
        layers = self._shown_layers()
        used = [c for c in map(self._usable_color, layers) if c]
        left = []
        for op in layers:
            if self._usable_color(op) is not None:
                continue
            drawn = normalise(str(getattr(op, "color", "") or "")[:7])
            # Two layers of one kind can have been made for one colour; the second one then
            # gets another, or they could not be told apart.
            if drawn in (None, "#000000", "#ffffff") or drawn in used:
                left.append(op)
                continue
            self._set_color(op, drawn)
            used.append(drawn)
        # After those, so that none of them looks like a colour somebody drew in. Areas,
        # photos and points stay out of the palette: a click on its red would otherwise put an
        # outline in the layer of a photo, where it burns nothing, instead of in a cut layer.
        for op in left:
            lines = op.type in ("op cut", "op engrave")
            self._set_color(op, self._free_colour(used, None if lines else self.EFFECT_COLOURS))
            used.append(self._usable_color(op))

    @staticmethod
    def _set_color(operation, value) -> str:
        """Put a `#rrggbb` on the layer; we leave the alpha out, because a transparent
        layer colour is no longer a colour on the canvas."""
        from meerk40t.svgelements import Color

        text = str(value).strip()
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", text):
            raise DesignError(
                "The colour has to be a #rrggbb value.",
                code="layer.badColor",
            )
        operation.color = Color(text)
        return text

    def _is_grid_cell(self, operation, operation_id: str, cells=None) -> bool:
        """The same verification as the snapshot: id and settings both have to match."""
        cell = (self.grid_operations() if cells is None else cells).get(operation_id)
        if not cell:
            return False
        try:
            return (
                abs(float(operation.speed) - float(cell["speed_mm_s"])) <= 0.01
                and abs(float(operation.power) - float(cell["power_percent"]) * 10) <= 0.1
            )
        except (TypeError, ValueError):
            return False

    def _operation(self, operation_id: str):
        node = self.elements.find_node(operation_id)
        if node is None:
            raise DesignError(
                "This layer is no longer there. Choose another one.",
                code="layer.gone",
            )
        if not str(node.type).startswith(("op ", "effect ")):
            raise DesignError(
                "This layer is no longer there. Choose another one.",
                code="layer.gone",
            )
        return node

    def fonts(self) -> list[dict]:
        """
        Beschikbare vectorfonts.

        The Hershey plugin registers both its own fonts and the system TTFs; names
        beginning with a dot are hidden system fonts.

        Files that no longer exist drop out. The engine keeps its list in a cache that does
        not notice a deleted file, and such a row can only fail: the picker shows it,
        fetches the file for the preview and gets a 409 back. Measured with two deleted
        fonts — two rows in the list, two failed requests, and not a word on the screen
        about what was going on.
        """
        from pathlib import Path

        registry = getattr(self.kernel.root, "fonts", None)
        if registry is None:
            return []
        found = []
        for entry in registry.available_fonts() or []:
            path = entry[0] if len(entry) > 0 else None
            display = entry[1] if len(entry) > 1 else None
            if not path or not display or str(display).startswith("."):
                continue
            # Only test absolute paths. The engine puts its own Hershey fonts in the list
            # as a bare name (`meerk40t.jhf`) and those are perfectly usable — it is even
            # the font we set the captions on a test board in.
            place = Path(str(path))
            if place.is_absolute() and not place.is_file():
                continue
            # The engine only keeps the file name on the node, so that is what we pass
            # along — otherwise the UI cannot see which font is active.
            found.append(
                {
                    "file": str(path),
                    "name": str(display),
                    "basename": str(path).rsplit("/", 1)[-1],
                }
            )
        found.sort(key=lambda f: f["name"].lower())
        return found

    def estimate(
        self, library=None, provenance=None, sheet=None, exact=False, machine_id=None
    ) -> dict:
        """
        How long this job is going to take, before you start it.

        By default computed on the geometry and the layer settings, not on the built cut
        plan. Building that plan was the reason this route cost minutes on a heavy design
        (gap J1): `plan copy` copies the cutcode once per pass, and the optimisation after
        it scales quadratically in the number of pieces. Sixty passes over two hundred
        shapes is twelve thousand objects of which we ultimately only use the total length.

        Length per shape times the number of passes, divided by the layer's speed, plus the
        jumps in between — that is exactly what `duration_cut` and `duration_travel` add up
        to, only without making the plan first. The order the optimisation chooses is not in
        it, so the travel time is an upper bound; the burn time is exactly the same sum.

        `exact=True` builds the full plan after all. Only meant for calibrating the fast
        route against the old one — not for the UI.
        """
        seconds, pieces = (
            self._plan_estimate() if exact else self._geometry_estimate()
        )
        return {
            "seconds": round(seconds, 1),
            # How many shapes get burned. Zero means the machine would do nothing, and
            # that is what the pre-flight hangs its "there is nothing to burn" on.
            "parts": pieces,
            "method": "plan" if exact else "geometry",
            # What is being burned into belongs with what is being burned: without the
            # sheet's material, "a setting for 3 mm birch" is a statement without a
            # counterpart.
            "sheet": sheet,
            "layers": self.job_layers(library, provenance, sheet, machine_id),
            # What hangs off the bed or off the sheet (gap C2). Here and not only on the
            # canvas: on a tablet the canvas may not be beside it, and this is the last
            # screen before burning.
            "bounds": self.bounds_report(sheet),
            "engine": self.engine_report(),
        }

    def engine_report(self) -> dict:
        """
        What *this* engine can do with a kind of layer.

        One thing for now: rastering. Without the rasteriser a raster layer comes out of
        the machine blank (see `raster_supported`), and that must not be a surprise you only
        discover *after* burning.
        """
        from .testgrid import raster_supported

        return {"raster": raster_supported(self.kernel)}

    # Half a millimetre of tolerance. Lying exactly on the edge is not a mistake — that
    # is a shape filling the sheet — and measurement noise in the bounding box must not
    # produce a red outline on work that simply fits.
    EDGE_SLACK = 0.5

    def bed_mm(self) -> tuple[float, float] | None:
        """The bed size of the active machine in millimetres."""
        device = getattr(self.kernel, "device", None)
        view = getattr(device, "view", None)
        try:
            from meerk40t.core.units import Length

            return (
                float(Length(view.width).mm),
                float(Length(view.height).mm),
            )
        except Exception:
            return None

    # ----------------------------------------------- user origin (J12)

    def shift_in_plan(self, origin) -> list:
        """
        The zero point as a step of the plan: what you draw at 0,0 burns at the zero point.

        On the copies `plan copy` made, and never on the drawing (gap J12). It did move the
        drawing and put it back, and whoever looked meanwhile saw it in the wrong place: with
        a zero point of 50 mm a shape at 10 mm was read at 60 during a start. The files
        are the same byte for byte (40 random designs on a Ruida, old road against new).
        """
        dx = float((origin or {}).get("x_mm") or 0.0)
        dy = float((origin or {}).get("y_mm") or 0.0)
        if not dx and not dy:
            return []
        units = self._units_per_mm()

        def shift(steps):
            seen: set[int] = set()
            for step in steps:
                stack = list(getattr(step, "children", None) or [])
                copies = []
                while stack:
                    node = stack.pop()
                    if id(node) in seen:
                        continue
                    seen.add(id(node))
                    copies.append(node)
                    stack.extend(getattr(node, "children", None) or [])
                self._move_copies(dx * units, dy * units, copies)
            return list(steps)

        shift.only_moves = True
        return [shift]

    def _move_copies(self, dx: float, dy: float, nodes) -> None:
        """Move these copies along by a fixed amount, in engine units."""
        from meerk40t.svgelements import Matrix

        matrix = Matrix.translate(dx, dy)
        for node in nodes:
            try:
                node.matrix *= matrix
                node.translated(dx, dy)
            except AttributeError:
                # A node without a matrix (they exist) we leave alone; it is then in its
                # own place and we do not report that as an error.
                continue

    def bounds_report(self, sheet=None, placed=True) -> dict:
        """
        What falls outside the bed or outside the sheet (gap C2).

        Two different mistakes, and the difference counts: off the bed the machine
        *cannot* go — there the head runs into its end stop or the driver skips the
        movement. Off the sheet the machine *can* go, but there is no material there; then
        it burns into the honeycomb or into your worktop. Both cost material and time, and
        both are currently only visible by looking carefully.

        The ids that come out of this have to be the same as those in `/api/design`,
        otherwise the drawing in the pre-flight can do nothing with them — and then it
        redoes the measurement after all. `validate_ids()` hands them out; anybody skipping
        it gets empty strings back for everything that came from an SVG (measured).

        `placed=False` leaves the zero point and the measured sheet out: a file for the
        machine's memory is made of the drawing as it stands.
        """
        self.elements.validate_ids()
        units = self._units_per_mm()
        bed = self.bed_mm()
        sheet_mm = None
        if sheet and sheet.get("width_mm") and sheet.get("height_mm"):
            sheet_mm = (float(sheet["width_mm"]), float(sheet["height_mm"]))

        # The zero point *does* count for the bed and does *not* for the sheet (gap J12).
        #
        # That is not sloppiness but what the zero point means: you put it on the corner of
        # the material lying on the bed. So the sheet moves along — the work stays on it
        # just as you drew it — while the bed stays where it is, because that is the
        # machine. Without this distinction every zero point set would produce an "off the
        # sheet" warning, and everybody learns to ignore alarms that always go off (see
        # C2). That is why the canvas also draws the sheet in its new place.
        origin = (self.origin() or None) if placed else None
        ox = float((origin or {}).get("x_mm") or 0.0)
        oy = float((origin or {}).get("y_mm") or 0.0)

        # Only what burns can be outside: a shape parked beside the bed in no layer, in a
        # layer that is off or hidden sends the head nowhere, and this report blocks a start.
        burning = self._burning_shapes()
        pose = self.pose() if placed and self.pose is not None else None
        # Round an object the Y axis turns and has no end: only X can run off the bed.
        rotary = getattr(self.runner, "rotary", None)
        turns = bool(rotary is not None and rotary.settings().get("active"))

        off_bed: list[str] = []
        off_sheet: list[str] = []
        x0 = y0 = float("inf")
        x1 = y1 = float("-inf")
        for node in self.elements.elems():
            box = getattr(node, "bounds", None)
            if not box:
                continue
            a, b, c, d = (float(v) / units for v in box)
            x0, y0 = min(x0, a), min(y0, b)
            x1, y1 = max(x1, c), max(y1, d)
            if id(node) not in burning:
                continue
            name = getattr(node, "id", None) or ""
            if pose is not None:
                # Print and cut says where the work goes; the zero point stays out of it.
                left, top, right, bottom = self._posed_box(node, (a, b, c, d), pose)
            else:
                left, top, right, bottom = a + ox, b + oy, c + ox, d + oy
            if turns:
                top = bottom = 0.0
            if bed and self._outside(left, top, right, bottom, bed):
                off_bed.append(name)
            if sheet_mm and self._outside(a, b, c, d, sheet_mm):
                off_sheet.append(name)

        work = None
        if x1 > x0:
            work = {
                "x_mm": round(x0, 2),
                "y_mm": round(y0, 2),
                "width_mm": round(x1 - x0, 2),
                "height_mm": round(y1 - y0, 2),
            }
        # Where the work lands as soon as a zero point is set. Without this number the
        # pre-flight would show a frame in the place where you drew, while the machine
        # burns somewhere else — and that is exactly the mistake the zero point is meant to
        # prevent.
        burned = work
        if work and (ox or oy):
            burned = {
                **work,
                "x_mm": round(work["x_mm"] + ox, 2),
                "y_mm": round(work["y_mm"] + oy, 2),
            }

        return {
            "bed": None if not bed else {"width_mm": round(bed[0], 2), "height_mm": round(bed[1], 2)},
            "sheet": None if not sheet_mm else {"width_mm": sheet_mm[0], "height_mm": sheet_mm[1]},
            "work": work,
            "origin": origin,
            "burns_at": burned,
            "outside_bed": len(off_bed),
            "outside_sheet": len(off_sheet),
            "outside_bed_ids": off_bed,
            "outside_sheet_ids": off_sheet,
        }

    #: The pose print and cut measured, as a function; the server puts it here.
    pose = None

    def _burning_shapes(self) -> set[int]:
        """The shapes the next burn sends the head to, as `id(node)`."""
        found: set[int] = set()
        for operation in self.elements.ops():
            if not getattr(operation, "output", True):
                continue
            stack = list(operation.children)
            while stack:
                node = stack.pop()
                target = getattr(node, "node", None) or node
                if getattr(target, "hidden", False) or id(target) in found:
                    continue
                found.add(id(target))
                # A hatch or a wobble holds the shape it is made of.
                stack.extend(getattr(target, "children", None) or [])
        return found

    def _posed_box(self, node, box, pose) -> tuple[float, float, float, float]:
        """
        Where a shape lies on the bed once the sheet has been measured, in millimetres.

        From the lines themselves: the box of a turned box is larger than the turned shape,
        and that difference would refuse work that fits.
        """
        from meerk40t.core.geomstr import Geomstr

        from .stretching import box_of
        from .tiling import pose_matrix

        units = self._units_per_mm()
        matrix = pose_matrix(pose, units)
        try:
            geometry = Geomstr(node.as_geometry())
            geometry.transform(matrix)
            found = box_of(geometry.segments[: geometry.index])
            if all(v == v for v in found):
                return tuple(float(v) / units for v in found)
        except Exception:
            # An image has no lines; its corners do.
            pass
        a, b, c, d = (v * units for v in box)
        corners = [matrix.point_in_matrix_space(p) for p in ((a, b), (c, b), (a, d), (c, d))]
        across = [float(p[0]) / units for p in corners]
        down = [float(p[1]) / units for p in corners]
        return min(across), min(down), max(across), max(down)

    def refuse_outside_the_bed(self, sheet=None, placed=True) -> None:
        """
        No burn that sends the head past its end stops.

        The same report the check before burning shows, so the button and the refusal
        cannot disagree. A tile burn does not pass here: it has its own (`_check_bed`).
        """
        from .edits import DesignError

        report = self.bounds_report(sheet, placed)
        bed = report["bed"]
        if not report["outside_bed"] or not bed:
            return
        values = {"width": round(bed["width_mm"]), "height": round(bed["height_mm"])}
        width, height = values["width"], values["height"]
        board = report["sheet"]
        if board and self._outside(
            0, 0, board["width_mm"], board["height_mm"], (bed["width_mm"], bed["height_mm"])
        ):
            raise DesignError(
                f"This sheet is larger than the bed, which is {width} × {height} mm, so "
                "nothing was sent. Burn it in tiles.",
                code="job.sheetNeedsTiles",
                values=values,
            )
        raise DesignError(
            f"Part of the work lies outside the bed, which is {width} × {height} mm, so "
            "nothing was sent. Move it or make it smaller.",
            code="job.outsideBed",
            values=values,
        )

    @classmethod
    def _outside(cls, x0, y0, x1, y1, frame) -> bool:
        tolerance = cls.EDGE_SLACK
        return (
            x0 < -tolerance
            or y0 < -tolerance
            or x1 > frame[0] + tolerance
            or y1 > frame[1] + tolerance
        )

    def _units_per_mm(self) -> float:
        from meerk40t.core.units import UNITS_PER_MM

        return float(UNITS_PER_MM)

    def _plan_estimate(self) -> tuple[float, int]:
        """
        The old route: build the whole plan and add up the duration from it.

        Under `claim_plan` since the cut-path preview exists: that builds the same
        kernel-global plan in a thread of its own, and two pipelines interleaving
        leave both with half a plan. Claiming also tells the preview to give way,
        which is right — this one is answering a request.
        """
        with self.runner.claim_plan(), self.runner.rotary_applied():
            # With a rotary on, Y is scaled on its way to the machine, so the exact
            # estimate has to be measured on the scaled plan or it would report a job
            # other than the one that burns.
            return self._plan_estimate_locked()

    def _plan_estimate_locked(self) -> tuple[float, int]:
        self.runner.run("plan clear copy preprocess validate blob preopt optimize")
        planner = getattr(self.kernel, "planner", None)
        try:
            plan = getattr(planner, "default_plan", None)
            return plan_seconds(getattr(plan, "plan", []), self.kernel.device)
        finally:
            self.runner.run("plan clear")

    # Moving without burning. The engine computes with 100 mm/s as soon as a device
    # states nothing else (core/parameters.py:314).
    RAPID_MM_S = 100.0

    def _geometry_estimate(self) -> tuple[float, int]:
        """Burn time and travel time from the element tree, without a plan."""
        seconds = 0.0
        pieces = 0
        rapid = self._rapid_mm_s()
        rasters = self.engine_report()["raster"]
        for operation in self.elements.ops():
            kind = str(operation.type)
            if not kind.startswith("op ") or not getattr(operation, "output", True):
                continue
            # Do not compute time for work this engine does not execute. Without a
            # rasteriser `OpRasterNode.preprocess` throws the layer's children away and
            # produces no cutcode; we *did* compute seconds for it. Measured on one filled
            # area of 60×40 mm: our sum 385.5 s against 70.0 s in the real plan — 315 s
            # promised for a blank plate. The layer still counts as a part: it is on the
            # bed, and the message about it belongs in the pre-flight and not in a zero.
            if kind == "op raster" and not rasters:
                pieces += len(self._burnable(operation))
                continue
            shapes = self._burnable(operation)
            pieces += len(shapes)
            if not shapes:
                continue
            passes = _passes_of(operation)
            if kind == "op dots":
                # A dot costs its dwell time, not its length.
                dwell = _number(getattr(operation, "dwell_time", None)) or 0.0
                seconds += passes * len(shapes) * dwell / 1000
                continue
            speed = _number(getattr(operation, "speed", None))
            if not speed or speed <= 0:
                continue
            if kind in ("op raster", "op image"):
                burn_mm, turns = self._scan_mm(operation, shapes)
                travel_mm = 0.0
                seconds += passes * turning_seconds(speed, turns, self.kernel.device)
            else:
                burn_mm = sum(self._length_mm(node) for node in shapes)
                travel_mm = self._travel_mm(shapes)
            seconds += passes * (burn_mm / speed + travel_mm / rapid)
        return seconds, pieces

    def _rapid_mm_s(self) -> float:
        device = getattr(self.kernel, "device", None)
        value = _number(getattr(device, "rapid_speed", None))
        return value if value and value > 0 else self.RAPID_MM_S

    def _burnable(self, operation) -> list:
        """
        The shapes under a layer, references resolved.

        A layer contains `ReferenceNode`s that point at the element, and an effect (hatch,
        wobble) is itself a container with geometry of its own. What is hidden is not burned
        and therefore does not count here.
        """
        found = []
        stack = list(operation.children)
        depth = 0
        while stack and depth < 5000:
            depth += 1
            node = stack.pop()
            target = getattr(node, "node", None) or node
            if getattr(target, "hidden", False):
                continue
            if hasattr(target, "as_geometry") or getattr(target, "type", "") == (
                "elem image"
            ):
                found.append(target)
            else:
                stack.extend(getattr(target, "children", []) or [])
        return found

    @staticmethod
    def _length_mm(node) -> float:
        """
        The length of the path in mm.

        Two routes, because the first can fall over on valid geometry. Found in a real
        project: text in Chalkduster, 474 contours and 10,026 segments, on which the
        engine's `Geomstr.length()` gives up with "expected a positive input, got -inf" (a
        degenerate segment in the log). We caught that with a 0 — the `except` was there for
        images, which have no path — and so the estimate computed zero seconds for precisely
        the shape that took the longest. Now we measure it ourselves along the points
        instead: measured 0.68 m, where it was 0.0.
        """
        from math import hypot

        from meerk40t.core.units import UNITS_PER_MM

        try:
            geometry = node.as_geometry()
        except Exception:
            # An image has no path; that falls under the raster sum.
            return 0.0
        try:
            length = float(geometry.length()) / UNITS_PER_MM
            # `nan` is contagious: one shape with no geometry made the whole sum `nan`,
            # and `nan` seconds is not JSON — see `_center_mm` for how such a shape is
            # made and what it cost.
            if length == length:
                return length
        except Exception:
            pass
        try:
            total, previous = 0.0, None
            for point in geometry.as_interpolated_points(interpolate=20):
                if point is None:
                    previous = None
                    continue
                if previous is not None:
                    total += hypot(point.real - previous.real, point.imag - previous.imag)
                previous = point
            total = total / UNITS_PER_MM
            return total if total == total else 0.0
        except Exception:
            return 0.0

    @staticmethod
    def _center_mm(node) -> tuple[float, float] | None:
        import math

        from meerk40t.core.units import UNITS_PER_MM

        bounds = getattr(node, "bounds", None)
        if not bounds:
            return None
        x0, y0, x1, y1 = bounds
        # A shape can have a box of nan: a text whose whole content is a placeholder has
        # no geometry while no list is attached, and that is a state this app makes on
        # every detach. One nan poisons the whole nearest-neighbour sum, and the answer
        # then leaves here as `nan` seconds — which FastAPI cannot serialise, so
        # `/api/job/estimate` answered **500** and the pre-flight showed no time at all
        # while logging two failed requests per refresh. A shape nobody can see is a
        # shape the head does not travel to.
        if not all(math.isfinite(float(v)) for v in (x0, y0, x1, y1)):
            return None
        return (x0 + x1) / 2 / UNITS_PER_MM, (y0 + y1) / 2 / UNITS_PER_MM

    def _travel_mm(self, nodes) -> float:
        """
        The jumps between the shapes, in nearest-first order.

        The engine's optimisation does the same (nearest-neighbour) but on cut pieces
        instead of on whole shapes, so this is a rough upper bound. With many shapes it
        becomes too expensive to do exactly, and it is the smallest term in the sum.
        """
        points = [p for p in (self._center_mm(n) for n in nodes) if p]
        if len(points) < 2:
            return 0.0
        import numpy as np

        # As complex numbers, just like the engine's geometry: then the distance to *all*
        # the remaining points is one numpy operation. Per point in Python this would cost
        # seconds with a thousand shapes, and then we are back at the problem we are
        # solving.
        rest = np.array([complex(x, y) for x, y in points])
        here = rest[0]
        rest = np.delete(rest, 0)
        travel = 0.0
        while rest.size:
            afstanden = np.abs(rest - here)
            index = int(afstanden.argmin())
            travel += float(afstanden[index])
            here = rest[index]
            rest = np.delete(rest, index)
        return travel

    @staticmethod
    def _scan_mm(operation, nodes) -> tuple[float, float]:
        """
        How many millimetres the head travels to raster this layer, and how often it turns.

        Line by line across every shape, with the line spacing from the dpi and the
        overscan on both sides. One-way traffic doubles it: then the head drives back empty
        on every line.

        Per shape, not across the whole layer's bounding box: two areas in opposite corners
        do not raster the empty middle between them.

        With or without a fill: an area layer goes over the whole box of a shape that only has
        a line. Measured on 40 x 20 mm at 100 mm/s: 164.8 s in the real plan for both, where
        this said 161.4 s with a fill and 0.0 s without.
        """
        from meerk40t.core.units import UNITS_PER_MM

        overscan_mm = 0.0
        raw = getattr(operation, "overscan", None)
        if raw is not None:
            try:
                from meerk40t.core.units import Length

                overscan_mm = float(Length(raw).mm)
            except Exception:
                overscan_mm = 0.0

        scan = turns = 0.0
        for node in nodes:
            bounds = getattr(node, "bounds", None)
            if not bounds:
                continue
            width = (bounds[2] - bounds[0]) / UNITS_PER_MM
            height = (bounds[3] - bounds[1]) / UNITS_PER_MM
            # Per shape: photos in one layer can each have their own.
            dpi = _number(burned_dpi(operation, node)) or 500.0
            lines = max(1.0, height * dpi / 25.4)
            scan += lines * (width + 2 * overscan_mm)
            turns += lines
        if not getattr(operation, "bidirectional", True):
            return scan * 2, turns * 2
        return scan, turns

    def job_layers(
        self, library=None, provenance=None, sheet=None, machine_id=None
    ) -> list[dict]:
        """
        Wat de machine straks gaat dóén, per layer.

        The pre-flight only showed the time and the number of parts. Anybody who has
        worked with a laser for ten years looks at something else before starting: which
        speed, which power, how many passes — and where those numbers came from. An
        extrapolated setting on acrylic is a different conversation from a measured one.
        """
        library = library or getattr(self, "library", None)
        presets = []
        if library is not None:
            try:
                presets = library.presets()
            except Exception:
                presets = []

        def as_burned(setting, operation, passes) -> bool:
            """The two numbers beside speed and power that change what the material gets."""
            if int(setting.get("passes") or 1) != int(passes):
                return False
            if str(operation.type) not in FILLS_AN_AREA:
                return True
            interval = setting.get("interval_mm")
            dpi = burned_dpi(operation)
            return bool(
                interval
                and dpi is not None
                and round(float(dpi)) == interval_to_dpi(interval)
            )

        def of_this_kind(setting, operation) -> bool:
            return str(operation.type) in SETTING_LAYERS.get(setting.get("operation"), ())

        def on_this_sheet(preset, operation) -> bool:
            """
            Is this setting about this kind of layer, on this laser, in this material?

            Without a note the numbers are all that ties a layer to a setting, and 12 mm/s
            at 65 % exists for more than one material. So everything has to be known and
            equal; a sheet without a material fits nothing.
            """
            on = sheet or {}
            return (
                of_this_kind(preset, operation)
                and machine_id is not None
                and preset.get("machine_id") == machine_id
                and on.get("material_id") is not None
                and preset.get("material_id") == on["material_id"]
                and on.get("thickness_mm") is not None
                and preset.get("thickness_mm") is not None
                and abs(float(preset["thickness_mm"]) - float(on["thickness_mm"])) <= 0.01
            )

        def by_its_numbers(operation, speed, power, passes):
            """The setting a layer without a note seems to have, and what speaks against it."""
            if speed is None or power is None:
                return None, None
            alike = [
                p
                for p in presets
                if abs(float(p["speed_mm_s"]) - float(speed)) <= 0.01
                and abs(float(p["power_percent"]) * 10 - float(power)) <= 0.1
            ]
            here = [p for p in alike if on_this_sheet(p, operation)]
            for preset in here:
                if preset["tested"] and as_burned(preset, operation, passes):
                    return preset, None
            if here:
                return here[0], "changed"
            return (alike[0] if alike else None), "unknown"

        def by_its_note(note, operation, passes):
            """
            Why the numbers this layer was given are not what a machine burned, or None.

            `source` alone cannot say so: it stays `testraster` when the setting is edited
            (`library._tested`). The passes and the line spacing are the layer's own, and
            turning either changes what the material gets.
            """
            if not of_this_kind(note, operation):
                return "kind"
            if (
                machine_id is not None
                and note.get("machine_id") is not None
                and note["machine_id"] != machine_id
            ):
                return "machine"
            if note.get("tested") is None:
                # A note from before the passes, the spacing and the answer were written
                # down. The setting knows them, as long as it is still the one this layer
                # got: gone, or edited since, and nobody can say any more.
                kept = next((p for p in presets if p["id"] == note.get("preset_id")), None)
                if (
                    kept is None
                    or abs(float(kept["speed_mm_s"]) - float(note["speed_mm_s"])) > 0.01
                    or abs(float(kept["power_percent"]) - float(note["power_percent"])) > 0.01
                ):
                    return "unknown"
                note = kept
            elif not note["tested"]:
                # Not tested when it was put here, and it came out well in a job since.
                kept = next((p for p in presets if p["id"] == note.get("preset_id")), None)
                # On another thickness or another laser since, and it says nothing about
                # this layer: a 3 mm sheet was called tested for a burn on 5 mm.
                if (
                    kept
                    and all(
                        kept.get(key) == note.get(key)
                        for key in ("material_id", "thickness_mm", "machine_id")
                    )
                    and abs(float(kept["speed_mm_s"]) - float(note["speed_mm_s"])) <= 0.01
                    and abs(float(kept["power_percent"]) - float(note["power_percent"])) <= 0.01
                ):
                    note = kept
            if not note.get("tested") or not as_burned(note, operation, passes):
                return "changed"
            return None

        sheet_id = (sheet or {}).get("id")
        rasters = self.engine_report()["raster"]

        layers = []
        for operation in self.elements.ops():
            if not str(operation.type).startswith("op "):
                continue
            if not getattr(operation, "output", True):
                continue
            children = len(shapes_in(operation))
            if not children:
                continue
            speed = getattr(operation, "speed", None)
            power = getattr(operation, "power", None)
            passes = _passes_of(operation)
            percent = None if power is None else round(float(power) / 10, 2)
            operation_id = getattr(operation, "id", None)
            # This layer's own note beats guessing from the numbers: it also knows
            # *which* material those numbers belonged to.
            entry = (
                provenance.lookup(sheet_id, operation_id, speed, percent)
                if provenance is not None
                else None
            )
            if entry:
                setting, untested = entry, by_its_note(entry, operation, passes)
            else:
                setting, untested = by_its_numbers(operation, speed, power, passes)
            layers.append(
                {
                    # Without an id the pre-flight cannot look up the layer colour, and
                    # two operations of the same type are both called "Engrave".
                    "id": operation_id,
                    "label": operation_label(operation),
                    "type": operation.type,
                    "speed_mm_s": None if speed is None else float(speed),
                    "power_percent": percent,
                    "passes": int(passes),
                    "elements": children,
                    # Does this layer actually burn? A raster layer does not on an engine
                    # without a rasteriser, and then the table must not show a speed and a
                    # power as if something is going to happen.
                    "burns": not (str(operation.type) == "op raster" and not rasters),
                    "source": (setting or {}).get("source"),
                    # What the pre-flight claims or warns about; `source` is only where the
                    # numbers came from.
                    "tested": setting is not None and untested is None,
                    # Why not, for a setting that does come from a board: `changed` since
                    # the test, tested on another `kind` of layer or `machine`, or
                    # `unknown`. Not a verdict on a setting that never was on a board.
                    "untested": untested,
                    "preset_id": (entry or {}).get("preset_id"),
                    "material_id": (entry or {}).get("material_id"),
                    "material_name": (entry or {}).get("material_name"),
                    "thickness_mm": (entry or {}).get("thickness_mm"),
                    "warnings": _layer_warnings(entry, sheet, untested is None),
                }
            )
        return layers

    def export_svg(self, filename: str = "ontwerp.svg"):
        """
        Write the design out as an SVG.

        MeerK40t's own writer, including its namespace, so operations and settings come back
        along on reload. The file goes to a temporary directory; the browser fetches it as a
        download.
        """
        import tempfile
        from pathlib import Path

        safe = Path(filename).name or "ontwerp.svg"
        if not safe.lower().endswith(".svg"):
            safe += ".svg"
        target = Path(tempfile.mkdtemp(prefix="openkerf-export-")) / safe
        # The engine's `save` puts the name of the file on the document, and that name comes
        # back as the job name in the spooler: every job was called after our own file, and
        # two jobs with one name cannot be told apart at a laser. So it is put back.
        # `basename` is a property without a setter; `_filename` is what `save` sets.
        name_before = getattr(self.elements, "_filename", None)
        try:
            self.runner.run(f'save "{target}"')
        finally:
            self.elements._filename = name_before
        if not target.is_file():
            raise fault("The engine wrote no SVG file.")
        return target

    def export_project(self, library, filename: str = "project.openkerf", sheets=None):
        """
        A project file: the design plus the library context.

        An SVG keeps the shapes and operations, but not which material or which test grid
        belonged with it — those live in the local database. So a project is a zip with the
        SVG and a JSON beside it.

        The list a series burns from goes in as well, through `Series.export_into`. It has
        no argument here the way `library` and `sheets` do, because it is bound on this
        object for the refusal at the text field and one collaborator reached two ways is
        one way too many. Nothing is written when no series is wired at all, which leaves
        exactly the bundle this method wrote before.
        """
        import tempfile
        from pathlib import Path

        safe = Path(filename).name or "project.openkerf"
        if not safe.lower().endswith(".openkerf"):
            safe += ".openkerf"
        target = Path(tempfile.mkdtemp(prefix="openkerf-project-")) / safe
        self.write_bundle(self.gather_project(library, sheets), target)
        return target

    def gather_project(self, library, sheets=None, untitled: bool = False) -> dict:
        """
        What goes into a project file, by its name in the bundle.

        Separate from the writing, because this half reads the element tree and the other
        half compresses: with a photo that is most of the time, and it needs nothing of the
        engine.
        """
        import json
        import shutil

        with self.photos.ready(self.photo_nodes()):
            written = self.export_svg("design.svg")
        try:
            design = written.read_bytes()
        finally:
            shutil.rmtree(written.parent, ignore_errors=True)
        context = {
            "version": 1,
            "materials": library.materials(),
            "presets": library.presets(),
            "machines": library.machines(),
            "test_grids": library.test_grids(),
        }
        parts = {
            # design.svg is the active sheet, so that an older OpenKerf can still open the
            # project: then you miss the other sheets, but not your work.
            "design.svg": design,
            "library.json": json.dumps(context, indent=1, default=str).encode(),
            # Beside what was there, so an older OpenKerf passes it over. `layers`: which
            # empty layers are the user's own; without it a layer that holds no shape yet
            # is gone from the list after opening.
            "project.json": json.dumps(
                {
                    "version": 1,
                    "untitled": untitled,
                    "layers": [
                        op.id
                        for op in self.elements.ops()
                        if op.id and op.id in self.user_operations
                    ],
                }
            ).encode(),
        }
        if self.series is not None:
            self.series.export_into(parts)
        if self.provenance is not None:
            self.provenance.export_into(parts, library.uid())
        if sheets is not None:
            index = sheets.export_into(parts, design)
            parts["sheets.json"] = json.dumps(
                {"active": sheets.active_id, "sheets": index}, indent=1, ensure_ascii=False
            ).encode()
        return parts

    def photo_nodes(self) -> list:
        return [n for n in self.elements.elems() if n.type == "elem image"]

    @staticmethod
    def write_bundle(parts: dict, target) -> None:
        import zipfile

        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
            for name, data in parts.items():
                bundle.writestr(name, data)

    def out_of_the_file_node(self) -> None:
        """
        What was just loaded, directly on the drawing instead of in the engine's file node.

        `load` hangs everything under a node of type `file`, and saving writes that node as
        a group. So each round of opening and saving put one more group around the whole
        drawing; measured on a project opened four times: shapes four groups deep.
        """
        branch = self.elements.elem_branch
        for node in [n for n in branch.children if n.type == "file"]:
            branch.append_children(list(node.children))
            node.remove_node()

    def import_project(self, path, library, sheets=None, reopening: bool = False) -> dict:
        """
        Opening a project: replacing the design and filling in missing library data.

        Existing materials and presets stay; we only fill in what is not there, so that
        opening a project does not overwrite somebody else's work.

        The list a series burns from comes out of the bundle too, and it comes out last:
        loading an SVG does not re-render a text that reads from a list — measured, the
        node came back carrying the geometry that was in the file and no translation at
        all — so the list has to arrive while the new texts are already in the tree. See
        `Series.import_from` for what an absent `series.json` means and why it is not the
        same as an empty one.

        `reopening` is for the project that was open when OpenKerf stopped: a series that
        was going is then still about this drawing, so it neither refuses nor is replaced
        by the list in the file.
        """
        import json
        import shutil
        import tempfile
        import zipfile
        from pathlib import Path

        source = Path(path)
        if not zipfile.is_zipfile(source):
            raise DesignError(
                "This is not an OpenKerf project.",
                code="project.notOurs",
            )
        # Before one shape is touched: a series counts plates made from *this* drawing,
        # and this method replaces the drawing. Asked here rather than beside the list
        # below, because a refusal that arrives after the sheets are in leaves a project
        # half opened.
        if self.series is not None and not reopening:
            self.series.vet_new_design()
        with zipfile.ZipFile(source) as bundle:
            names = set(bundle.namelist())
            if "design.svg" not in names:
                raise DesignError(
                    "There is no design in this project.",
                    code="project.noDesign",
                )
            svg = bundle.read("design.svg")
            context = (
                json.loads(bundle.read("library.json")) if "library.json" in names else {}
            )
            # `vellen.json` is what this index was called before the interface became
            # English; a project from that version still opens.
            index_name = next(
                (n for n in ("sheets.json", "vellen.json") if n in names), None
            )
            if sheets is not None and index_name:
                index = json.loads(bundle.read(index_name))
                sheets.import_from(
                    bundle, index.get("sheets") or [], index.get("active")
                )

            about = json.loads(bundle.read("project.json")) if "project.json" in names else {}
            scratch = Path(tempfile.mkdtemp(prefix="openkerf-open-")) / "design.svg"
            try:
                scratch.write_bytes(svg)
                self.elements.clear_all()
                self.user_operations.clear()
                self.runner.load_our_own(scratch)
            finally:
                shutil.rmtree(scratch.parent, ignore_errors=True)
            # Our storage, not a document the user named; see `Sheets._load`.
            self.elements._filename = None
            self.out_of_the_file_node()
            self.elements.validate_ids()
            mine = set((about or {}).get("layers") or ())
            for operation in self.elements.ops():
                if operation.id in mine:
                    self.user_operations.add(operation.id)
            self._refresh()
            added = self._merge_library(context, library)
            if self.provenance is not None:
                self.provenance.import_from(bundle, library.uid())

            # Inside the bundle and last, for the reason in the docstring: what this one
            # refuses is only the list, and then everything else is in.
            if self.series is not None and not (reopening and self.series.holds(bundle)):
                self.series.import_from(bundle)

        return {"imported": True, "library": added}

    def fresh_history(self) -> None:
        """
        Forget the undo steps: other work is on the bed now.

        The engine keeps them across a load, so without this one undo after opening put
        the shapes of the previous project back — and by now that is saved under the name
        of the new one.
        """
        undo = getattr(self.elements, "undo", None)
        try:
            with undo._lock:
                undo._undo_stack.clear()
                undo._undo_index = -1
            undo.mark("init")
        except AttributeError:  # pragma: no cover - an engine with another stack
            pass

    @staticmethod
    def _merge_library(context: dict, library) -> dict:
        known = {m["name"] for m in library.materials()}
        materials = 0
        mapping = {m["name"]: m["id"] for m in library.materials()}
        for material in context.get("materials", []):
            if material.get("name") and material["name"] not in known:
                created = library.add_material(material["name"], material.get("synonyms"))
                mapping[created["name"]] = created["id"]
                materials += 1

        existing = {
            (p["material_name"], p["operation"], p["speed_mm_s"], p["power_percent"])
            for p in library.presets()
        }
        # A project names the boards of the library it came from and does not bring them.
        # `testgrid:12` over there is another board here, unless it carries the same name.
        named = {g["id"]: g.get("uid") for g in context.get("test_grids", [])}
        boards = {g["uid"]: g["id"] for g in library.test_grids() if g.get("uid")}
        presets = 0
        for preset in context.get("presets", []):
            key = (
                preset.get("material_name"),
                preset.get("operation"),
                preset.get("speed_mm_s"),
                preset.get("power_percent"),
            )
            material_id = mapping.get(preset.get("material_name"))
            if key in existing or material_id is None:
                continue
            source = preset.get("source") or "geimporteerd"
            origin = preset.get("origin_id")
            if str(origin or "").startswith("testgrid:"):
                over_there = str(origin).split(":", 1)[1]
                board = boards.get(
                    named.get(int(over_there)) if over_there.isdigit() else None
                )
                origin = f"testgrid:{board}" if board else None
            if source == "testraster" and not origin:
                # Burned perhaps, but on which laser? The setting comes in without its
                # machine, and once adopted by the one that is here it read as tested on
                # it. With the board in this library there is something to compare with
                # (`library._tested`); without it these are imported numbers.
                source = "geimporteerd"
            library.add_preset(
                material_id=material_id,
                thickness_mm=preset.get("thickness_mm"),
                operation=preset.get("operation"),
                speed_mm_s=preset.get("speed_mm_s"),
                power_percent=preset.get("power_percent"),
                passes=preset.get("passes") or 1,
                interval_mm=preset.get("interval_mm"),
                source=source,
                origin_id=origin,
                note=preset.get("note") or "",
            )
            presets += 1
        return {"materials": materials, "presets": presets}

    def _refresh(self):
        if getattr(self.runner, "document", None) is not None:
            self.runner.document.touch()
        self.elements.signal("rebuild_tree", "all")
        self.elements.signal("refresh_scene", "Scene")


# The difference in thickness at which a setting is still "from the same board". Half a
# millimetre covers the spread of sheet material; above that it is a different thickness
# and therefore a different cut.
THICKNESS_SLACK = 0.51


# How heavily an objection weighs. Not all warnings are equally bad, and showing them
# with equal weight leaves the user to work out what has to come first — exactly at the
# moment they do not feel like it.
#
# A measured setting for the wrong material is the worst: those numbers *are* true, but
# about something else, and nothing on screen contradicts them. A different thickness of
# the same material is a gradation of that. A calculated value on the right material is
# the mildest: it *may* be right, it has simply never been proven.
ERNST = {"ander-materiaal": 3, "andere-dikte": 2, "nooit-gebrand": 1}


def _layer_warnings(entry: dict | None, sheet: dict | None, tested=False) -> list[dict]:
    """
    Why you should look at this layer once more before starting.

    Three things, in order of how hard they can land: the setting comes from a *different*
    material, from a different thickness, or from nobody — it was calculated or adopted and
    never actually burned.
    """
    if not entry:
        return []

    warnings = []
    sheet = sheet or {}
    vel_materiaal = sheet.get("material_id")
    vel_naam = sheet.get("material_name") or "this sheet"
    vel_dikte = sheet.get("thickness_mm")

    van = entry.get("material_name") or "another material"
    if (
        vel_materiaal is not None
        and entry.get("material_id") is not None
        and entry["material_id"] != vel_materiaal
    ):
        warnings.append(
            note(
                "layer.otherMaterial",
                "This setting is for {material}; this sheet is {sheet}.",
                material=van,
                sheet=vel_naam,
            )
            | {"code": "ander-materiaal", "note": "layer.otherMaterial"}
        )
    elif (
        vel_dikte is not None
        and entry.get("thickness_mm") is not None
        and abs(float(entry["thickness_mm"]) - float(vel_dikte)) >= THICKNESS_SLACK
    ):
        warnings.append(
            note(
                "layer.otherThickness",
                "This setting is for {material_mm} mm; this sheet is {sheet_mm} mm.",
                material_mm=float(entry["thickness_mm"]),
                sheet_mm=float(vel_dikte),
            )
            | {"code": "andere-dikte", "note": "layer.otherThickness"}
        )

    if tested:
        pass
    elif entry.get("source") == "geextrapoleerd":
        warnings.append(
            note(
                "layer.calculated",
                "This setting was calculated from another thickness and never burned.",
            )
            | {"code": "nooit-gebrand", "note": "layer.calculated"}
        )
    elif entry.get("source") == "geimporteerd":
        warnings.append(
            note(
                "layer.imported",
                "This setting comes from another machine and is not tested on yours.",
            )
            | {"code": "nooit-gebrand", "note": "layer.imported"}
        )

    # The heaviest objection at the top, so that the reader does not have to weigh them.
    for warning in warnings:
        warning["ernst"] = ERNST.get(warning["code"], 1)
    warnings.sort(key=lambda w: -w["ernst"])
    return warnings
