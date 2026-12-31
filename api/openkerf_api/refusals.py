"""
What every refusal of this layer has in common.

A refusal is a whole English sentence, a code, and the values the sentence needs. The code
and the values travel in two headers (`server.refuse`), so the interface says the same thing
in the reader's language with the numbers in the reader's notation. A client without a
catalogue — curl, a script, a log — shows the sentence.

`api/tests/test_refusals.py` walks the source and holds every refusal to that: a code with a
text in both catalogues, or a place in `UNREACHABLE` with the reason why no screen can cause it.

Nothing of ours is imported at the top: every module that refuses imports this one.
"""

import re
from pathlib import Path


class Refusal(RuntimeError):
    """
    No, in the user's own terms.

    `technical` is what the machine or a library said about it. It never goes into the
    sentence: `server.refuse` puts it with the machine's messages, where a report is made of.
    """

    def __init__(
        self,
        message: str,
        code: str | None = None,
        values: dict | None = None,
        technical: str | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.values = values
        self.technical = technical


def fault(technical: str) -> Refusal:
    """
    The one refusal for what went wrong inside OpenKerf itself.

    Nobody at a laser can act on "the engine drew nothing", so the reader is told that
    it went wrong, where the technical text is, and to look: a command that breaks off halfway
    may have done part of its work.
    """
    from .edits import DesignError

    return DesignError(
        "Something went wrong in OpenKerf. Check whether this was done. The technical "
        "text is on the Burn tab, under “Messages from the machine”.",
        code="internal",
        technical=technical,
    )


def note(code: str, text: str, **values) -> dict:
    """
    Something to say in an answer that is not a refusal: a warning, what was left out.

    The same three parts as a refusal, in the body because an answer may carry several.
    `text` names its values as `{name}`, exactly as the catalogue does.
    """

    def written(value):
        if isinstance(value, (list, tuple)):
            return ", ".join(map(str, value))
        return f"{value:g}" if isinstance(value, float) else value

    said = {name: written(value) for name, value in values.items()}
    return {"code": code, "text": text.format(**said), "values": values}


#: What the interface calls a field, by the name the API has for it. The interface has the
#: same names under `api.field.*`; a value called `field` is looked up there.
FIELDS = {
    "length_mm": "Length",
    "positions_percent": "Position",
    "count": "Number",
    "bridge_mm": "Width of a bridge",
    "corner_radius_mm": "Corner radius",
    "font_size_mm": "Text height",
    "spacing": "Letter spacing",
    "distance_mm": "Distance",
    "size_mm": "Size",
    "speed": "Speed",
    "speed_mm_s": "Speed",
    "power": "Power",
    "power_percent": "Power",
    "passes": "Passes",
    "z_step_mm": "Z step",
    "dpi": "DPI",
    "overscan_mm": "Overscan",
    "point": "Point",
    "x_mm": "X",
    "y_mm": "Y",
    "dx_mm": "Distance in X",
    "dy_mm": "Distance in Y",
    "width_mm": "Width",
    "height_mm": "Height",
    "depth_mm": "Depth",
    "angle_deg": "Angle",
    "margin_mm": "Margin",
    "overlap_mm": "Overlap",
    "marker_size_mm": "Size of a mark",
    "origin_x_mm": "Start in X",
    "origin_y_mm": "Start in Y",
    "piece": "Size of the piece",
    "sheet": "Size of the sheet",
    "gap_mm": "Gap",
    "gap_x_mm": "Gap in X",
    "gap_y_mm": "Gap in Y",
    "quiet": "Quiet zone",
    "border": "Quiet zone",
    "columns": "Columns",
    "rows": "Rows",
    "repeats": "Copies",
    "corners": "Corners",
    "radius_mm": "Radius",
    "inner_radius_mm": "Inner radius",
    "start_deg": "Start angle",
    "end_deg": "End angle",
    "cx_mm": "Centre in X",
    "cy_mm": "Centre in Y",
    "slit_mm": "Slit length",
    "row_mm": "Row distance",
    "thickness_mm": "Thickness",
    "finger_mm": "Finger width",
    "kerf_mm": "Kerf",
    "interval_mm": "Line spacing",
    "focus_offset_mm": "Focus offset",
    "lens_mm": "Lens",
    "bed_width_mm": "Bed width",
    "bed_height_mm": "Bed height",
    "power_watt": "Tube power",
    "result_kerf_mm": "Kerf",
    "cell_mm": "Square size",
    "code_size_mm": "Code size",
    "label_speed_mm_s": "Speed of the text",
    "label_power_percent": "Power of the text",
    "speed_from": "Lowest speed",
    "speed_to": "Highest speed",
    "power_from": "Lowest power",
    "power_to": "Highest power",
    "interval_from": "Smallest line spacing",
    "interval_to": "Biggest line spacing",
    "manual_scale_y": "Factor",
    "commanded_mm": "Length asked",
    "measured_mm": "Length measured",
    "z_from_mm": "Range from",
    "z_to_mm": "Range to",
    "mark_mm": "Mark length",
    "x1_mm": "Start in X",
    "y1_mm": "Start in Y",
    "x2_mm": "End in X",
    "y2_mm": "End in Y",
    "r_mm": "Radius",
    "rx_mm": "Radius in X",
    "ry_mm": "Radius in Y",
    "diameter_mm": "Object diameter",
    "circumference_mm": "Object circumference",
    "flat_steps_per_mm": "Steps per mm of the bed",
    "rotary_steps_per_mm": "Rotary steps per mm",
}


def field_label(name: str) -> str:
    """A field as a reader knows it; a name we do not know stays as it is."""
    return FIELDS.get(str(name), str(name))


#: A path with at least two parts: /Users/me/x.svg, ~/x/y, C:\\Users\\me\\x.svg.
_PATHS = re.compile(r"(?:[A-Za-z]:\\|~?/)[^\s'\"<>|:,;()\[\]]+(?:[/\\][^\s'\"<>|:,;()\[\]]*)+")


def scrubbed(text, secrets=()) -> str:
    """
    Technical text as it may stand on a screen: no paths and no access code.

    Of a path the file name stays, because that is what a report needs. The home folder goes
    first and whole, because a folder name may hold a space and the pattern stops there.
    """
    said = str(text)
    for secret in secrets:
        if secret:
            said = said.replace(str(secret), "…")
    home = str(Path.home())
    if len(home) > 1:
        said = said.replace(home, "~")
    return _PATHS.sub(lambda m: "…/" + re.split(r"[/\\]", m.group().rstrip("/\\"))[-1], said)


#: The refusals no screen can cause, with the reason. Each was looked up in the interface:
#: the control sends a fixed choice, or the route is never read for its refusal. Keyed by
#: code, and by `file:function` for what is raised below the layer that refuses.
UNREACHABLE = {
    "camera.badCorner": (
        "The corners are points that are dragged over the image; the window sends their "
        "pixels."
    ),
    "clipart.notSecure": (
        "The search window sends the address its own search gave; there is no field to "
        "type one in."
    ),
    "clipart.unknownAddress": (
        "The same address from OpenKerf's own search, and every source gives addresses of "
        "its own site."
    ),
    "clipart.unknownSource": (
        "The sources are three switches with fixed names, and with none of them on all "
        "three are searched."
    ),
    "corners.unknownStyle": (
        "The Corners window sends 'round' or 'chamfer' and nothing else "
        "(`edits.corners`)."
    ),
    "draw.badAxis": (
        "Mirroring is two buttons, and each sends its own axis (`edits.mirror`, typed as "
        "those two)."
    ),
    "draw.pointShape": (
        "The pen builds every point itself, from two numbers and at most two handles "
        "(`penShape` in `Canvas.svelte`)."
    ),
    "draw.unknownAlign": "The align buttons and menu rows send a fixed name from `actions.ts`.",
    "draw.unknownBoolean": "The combine rows send a fixed name from `actions.ts`.",
    "draw.unknownEffect": "The effect rows send a fixed name from `actions.ts`.",
    "draw.unknownShape": (
        "The drawing tools send one of the fixed shape names of `Canvas.svelte`; nobody "
        "types one."
    ),
    "font.noPreview": (
        "The app draws a sample with this file only for fonts the list marks as "
        "previewable, and reads no refusal."
    ),
    "font.outsideFolders": (
        "The list of fonts to add is made from the font folders themselves "
        "(`Fonts.importable`)."
    ),
    "font.previewGone": (
        "A sample of a font is a file the browser fetches for itself; the app never reads "
        "its refusal."
    ),
    "font.previewUnknown": "The same fetch, with a name from the list OpenKerf gave.",
    "font.wrongKind": (
        "The list of fonts to add holds only files with those endings "
        "(`Fonts.importable`)."
    ),
    "gen.arcTooShort": (
        "The window has no fields for the start and end of the circle, so it is always "
        "the full 360 degrees."
    ),
    "gen.badPanelGap": "The Box tab has no field for this gap; the built-in value is used.",
    "gen.quietZone": (
        "No form has a field for the quiet zone; both windows use the built-in value."
    ),
    "gen.unknownBarcode": "The kind is a list in the window, with a fixed choice of names.",
    "gen.unknownKind": "Every tab of the Generators window sends its own fixed name.",
    "gen.unknownPattern": "The pattern is a list with the names OpenKerf itself gives.",
    "image.cropNotNumbers": (
        "The crop box is dragged over the image; there is no field to type it in."
    ),
    "image.noTracer": (
        "The Trace row sends 'vectrace', which is a part of MeerK40t itself and is always "
        "there."
    ),
    "image.unknownAdjustment": (
        "The Edit tab lists the adjustments OpenKerf gives and sends the name of the row."
    ),
    "image.unknownDither": (
        "The kind is a list in the Edit tab, filled with the names OpenKerf gives."
    ),
    "image.unknownValue": (
        "The sliders are made from the values OpenKerf gives with each adjustment."
    ),
    "image.valueRange": (
        "The adjustments are sliders that run from the lowest to the highest value."
    ),
    "layer.badColor": (
        "Colours come from the palette and the browser's colour picker, which both give "
        "#rrggbb."
    ),
    "layer.moveDirection": (
        "`edits.moveLayer` is typed as 'up' or 'down' and the two buttons send those."
    ),
    "layer.moveIndex": (
        "The place comes from the row a layer is dropped on, always a whole number "
        "(`edits.dropLayerAt`)."
    ),
    "layer.moveNeedsOne": (
        "`edits.moveLayer` sends a direction and `edits.dropLayerAt` an index, never both "
        "or neither."
    ),
    "layer.unknownType": (
        "The kind menus send one of the four kinds of `LAYER_KINDS`; nobody types one."
    ),
    "library.bundle.unknownConflict": (
        "The import window sends one of its fixed choices for a clash."
    ),
    "library.bundle.unknownMode": "The import window sends one of its two fixed choices.",
    "library.grid.badAlignment": (
        "The four corners are dragged over the photo; the panel sends all four with both "
        "numbers."
    ),
    "library.grid.codeUnreadable": (
        "Every caller passes a name that `mint_uid` made or `parse` accepted; the form "
        "sends back the one it got."
    ),
    "library.grid.foreignCell": (
        "The squares are the drawn ones of this same test grid (`TestGridResult.svelte`)."
    ),
    "library.grid.markOutside": (
        "The square comes from a tap on the drawn squares of this same grid."
    ),
    "library.grid.unknownAnchor": "The place of the test grid is a choice of two in the form.",
    "library.grid.unknownAxis": (
        "Both axes are a list with the three fixed names in the test grid form."
    ),
    "library.grid.unknownCell": (
        "The square comes from a tap on the drawn squares of this same test grid."
    ),
    "library.grid.unknownField": (
        "The test grid form sends the names of its own fields, which are the ones the API "
        "lists."
    ),
    "library.grid.unknownOperation": (
        "The operation is a choice from a fixed list in the test grid form."
    ),
    "library.import.needsBatch": (
        "The undo button sends the name of the import it stands beside "
        "(`library.undoImport`)."
    ),
    "library.machine.nothingToUpdate": (
        "Every form that changes a machine sends the field it changes "
        "(`library.updateMachine`)."
    ),
    "library.machine.unknownStarterState": (
        "The offer sends one of the fixed answers of `library.starter`; there is no field "
        "for it."
    ),
    "library.material.nothingToUpdate": (
        "Every form that changes a material sends the field it changes "
        "(`library.updateMaterial`)."
    ),
    "library.photo.badSquare": (
        "The address of a cut-out is made by the panel from the row and column of a drawn "
        "square."
    ),
    "library.photo.none": (
        "The app asks for the photo only when the test grid says it has one, as an image "
        "and not as a request."
    ),
    "library.preset.charring": "The edge is a list with those three answers in the share form.",
    "library.preset.fixedField": (
        "The edit form of a setting shows only the values that may change."
    ),
    "library.preset.needsLayer": (
        "The library always sends the layer it was opened for (`library.apply`)."
    ),
    "library.preset.unknownOperation": "The operation is a list with fixed names in the form.",
    "library.preset.unknownSource": (
        "The source is filled in by OpenKerf itself, never by a field."
    ),
    "library.recipe.emptySettings": (
        "The form always sends its own fields along, and those are the ones that are "
        "kept."
    ),
    "library.recipe.needsSettings": (
        "The form always sends its own fields along (`TestGrid.svelte`, saving a recipe)."
    ),
    "machine.adjustNothing": (
        "The two sliders each send their own factor (`control.adjust`), never an empty "
        "request."
    ),
    "machine.kindMissing": "The add form cannot be sent without a kind (`machines.add`).",
    "machine.nameMissing": (
        "No screen calls this route: a machine gets its name when it is added "
        "(`machines.create`)."
    ),
    "machine.unknownSetting": (
        "The form shows the settings OpenKerf listed for this machine and sends their own "
        "names back."
    ),
    "nodes.needsNumber": (
        "The canvas works out the place of a node from the pointer; there is no field to "
        "type one in."
    ),
    "nodes.noSuchHandle": (
        "The canvas draws the handles and sends the number of the one that is dragged: 1 "
        "or 2."
    ),
    "nodes.unknownKind": (
        "`edits.setSegmentKind` is typed as line, quad or cubic, and the node toolbar "
        "sends those."
    ),
    "presetariat.share.badResult": "The share form sends its answers together as one block.",
    "printcut.badIndex": (
        "The two buttons in the Print and cut fold send 0 and 1 and nothing else."
    ),
    "sheet.tilingShape": "The tile fields are sent together as one block (`SheetTabs.svelte`).",
    "tiles.needsCorner": (
        "The Here button is the only way to send a point, and it always sends one "
        "(`TileRun.svelte`)."
    ),
    "tiles.needsTwoMarks": (
        "The panel sends the marks when it has taken both of them, never earlier "
        "(`TileRun.svelte`)."
    ),
    "tiles.noRoom": (
        "`tilerun._marks`, the only caller, catches it and says between which two tiles "
        "(`tiles.noRoomForMarks`)."
    ),
    # Raised below the layer that refuses, and turned into a refusal or a state above it.
    "commands.py:run": (
        "What the console answered; `act` and `manage` in server.py turn it into "
        "`internal`."
    ),
    "commands.py:_finish_the_plan": (
        "What the engine says when a plan cannot be made, as the console would answer it; "
        "`act` and `manage` in server.py turn it into `internal`."
    ),
    "commands.py:_give_way": (
        "The signal that a job needs the plan; `cutpath` catches it and answers that a "
        "burn is going on."
    ),
    "keeper.py:_on_the_engine": (
        "Passes on what was raised on the thread of MeerK40t, with its own code."
    ),
    "link.py:send_file": (
        "Only a Ruida takes files, and `ruida_upload` refuses every other machine before "
        "this."
    ),
    "link.py:start_job": (
        "Only a Ruida takes a job as a file; `CommandRunner` sends every other machine a "
        "plan."
    ),
    "link.py:ruida_ports": "Two settings for tests and development, read when OpenKerf starts.",
    "projects.py:look_through": "Caught four lines further on, as `project.damaged`.",
    "series.py:_whole_number": "Caught in the same function, as `series.notAWholeNumber.*`.",
    "tilerun.py:digit_geometry": (
        "It gets the digits of a number OpenKerf counts itself, so 0 to 9."
    ),
    "ruida/closed.py:write": (
        "The session of MeerK40t is closed on purpose; no route of OpenKerf writes to it."
    ),
    "ruida/closed.py:install": (
        "At the start of OpenKerf only, when MeerK40t is another version than the pinned "
        "one."
    ),
    "ruida/link.py:lock": (
        "A Ruida's line; `refused_to_start` and `on_the_line` in link.py turn it into a "
        "refusal with a code."
    ),
    "ruida/link.py:unlock": (
        "A Ruida's line; `refused_to_start` and `on_the_line` in link.py turn it into a "
        "refusal with a code."
    ),
    "ruida/link.py:_refuse_unless_connected": (
        "A Ruida's line; `refused_to_start` and `on_the_line` in link.py turn it into a "
        "refusal with a code."
    ),
    "ruida/link.py:start_job": (
        "A Ruida's line; `refused_to_start` and `on_the_line` in link.py turn it into a "
        "refusal with a code."
    ),
    "ruida/link.py:_claim_line": (
        "A Ruida's line; `refused_to_start` and `on_the_line` in link.py turn it into a "
        "refusal with a code."
    ),
    "ruida/link.py:_settle": (
        "A Ruida's line; `refused_to_start` and `on_the_line` in link.py turn it into a "
        "refusal with a code."
    ),
    "ruida/link.py:_send": (
        "A Ruida's line; `refused_to_start` and `on_the_line` in link.py turn it into a "
        "refusal with a code."
    ),
    "ruida/link.py:trace": (
        "A Ruida's line; `on_the_line` in link.py turns it into a refusal with a code."
    ),
    "ruida/link.py:stop": (
        "A Ruida's line; `stop_on_the_line` in link.py turns it into "
        "`machine.stopUnconfirmed`."
    ),
    "ruida/link.py:send_file": (
        "A Ruida's line; `ruida_upload._send` turns it into `upload.stalled`, "
        "`upload.interrupted` or `upload.lineInUse`."
    ),
    "ruida/link.py:_until_clear": (
        "A Ruida's line; `ruida_upload._send` turns it into `upload.stalled`, "
        "`upload.interrupted` or `upload.lineInUse`."
    ),
    "ruida/link.py:_send_one": (
        "A Ruida's line; `ruida_upload._send` turns it into `upload.stalled`, "
        "`upload.interrupted` or `upload.lineInUse`."
    ),
    "ruida/link.py:_stream": (
        "A Ruida's line; raised and caught on the thread of the job, whose end then says "
        "so."
    ),
    "ruida/link.py:_read": (
        "A Ruida's line; `controller._read` turns it into one of the `controller.*` "
        "refusals."
    ),
    "ruida/link.py:_clear_for_read": (
        "A Ruida's line; `controller._read` turns it into one of the `controller.*` "
        "refusals."
    ),
    "ruida/link.py:_ask": (
        "A Ruida's line; `controller._read` turns it into one of the `controller.*` "
        "refusals."
    ),
    "ruida/memory.py:wire": (
        "A setting of the controller that cannot be read; the reading shows that row as "
        "unreadable."
    ),
    "ruida/memory.py:decode": (
        "A setting of the controller that cannot be read; the reading shows that row as "
        "unreadable."
    ),
    "ruida/session.py:_check": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/session.py:open": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/session.py:write": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/session.py:_exchange": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/transport.py:send": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/transport.py:receive": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/transport.py:__init__": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/transport.py:open": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
    "ruida/transport.py:drain": (
        "Below a Ruida's line: `RuidaLink` and the session catch it and pass on what a "
        "caller is told."
    ),
}
