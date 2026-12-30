"""
Sheets: more than one piece of material in one project.

Like the plates of a 3D slicer, with one difference that matters for a laser:
**a sheet is a piece of material, not a copy of the bed.** It has a size of its
own — often smaller than the bed — and one material, so that the presets and the
time estimate are right per sheet.

Every sheet is a **document of its own**. Switching means: save the current
sheet, empty the element tree, load the other sheet. That was chosen deliberately
over one tree with sheet labels: what you see is then always exactly what gets
burned. With one shared tree that depends on a filter at the moment of spooling,
and a mistake in that filter costs material — or worse.

The price is that undo works per sheet and that switching takes a moment. That
does not outweigh burning the wrong sheet by accident.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .edits import DesignError, _finite, _positive, find_nodes
from .files import SHEET_LIST, write_whole

MAX_SHEETS = 20

# The name a first sheet gets when no client supplied one. English, like the rest
# of this layer: our own web app sends the name it wants in the reader's language,
# and anything else gets the source language.
DEFAULT_SHEET_NAME = "Sheet 1"

DEFAULT_TILING = {
    "enabled": False,
    "margin_mm": 10.0,
    "overlap_mm": 25.0,
    "marker_size_mm": 8.0,
}


class Sheets:
    def __init__(self, kernel, drawing, document, directory: Path | str):
        self.kernel = kernel
        self.drawing = drawing
        self.document = document
        self.directory = Path(directory)
        self._active: str | None = None
        # Whether the active sheet has actually been put on the table this run.
        # Zie `_materialiseer`.
        self._loaded = False
        #: Called after another sheet came on the bed: which one that is survives a
        #: restart, without being a change to the project (`Projects.remember`).
        self.on_switch = None

    # ------------------------------------------------------------- opslag

    @property
    def index_path(self) -> Path:
        return self.directory / "vellen.json"

    def _read(self) -> list[dict]:
        try:
            data = json.loads(self.index_path.read_text())
        except (FileNotFoundError, ValueError):
            # Only "there is no list" is no sheets. A disk that refuses is told: an empty
            # answer here has a new list written over the real one.
            return []
        for sheet in data if isinstance(data, list) else []:
            sheet.setdefault("tiling", dict(DEFAULT_TILING))
        return data if isinstance(data, list) else []

    def _write(self, sheets: list[dict]) -> None:
        write_whole(self.index_path, json.dumps(sheets, indent=1, ensure_ascii=False))

    def _file(self, sheet_id: str) -> Path:
        return self.directory / f"{sheet_id}.svg"

    def _layers_file(self, sheet_id: str) -> Path:
        return self.directory / f"{sheet_id}.layers.json"

    # ------------------------------------------------------------ layers

    def _keep_layers(self, sheet_id: str) -> None:
        """
        A new sheet starts with the layers of the sheet it was added from.

        Without this a new sheet started with no layers at all, and the first import
        got the engine's defaults — "Standard-Raster" at 150 mm/s @ 100% and "Cut" at
        1 mm/s @ 100% — while the user had just set up their black and red layers on the
        sheet before. Same material, same machine, same habits: the layers come along,
        empty, with their kind, colour, label, speed, power and passes.

        Kept as the engine writes an operation into a sheet file (`SVGWriter`), so the
        layers come back through the same attributes a saved sheet uses. In a file of
        their own, because a sheet file is only written once there are shapes in it.
        """
        try:
            from xml.etree.ElementTree import Element

            from meerk40t.core.svg_io import SVGWriter

            layers = []
            for op in self.kernel.elements.ops():
                if not self.drawing._plain_layer(op) or self.drawing._is_board_layer(op):
                    continue
                holder = Element("g")
                SVGWriter._write_operation(holder, op, "default")
                written = holder[0]
                attrs = {
                    k: v for k, v in written.attrib.items() if k not in ("references",)
                }
                layers.append(attrs)
        except Exception:  # pragma: no cover - the engine must not break adding a sheet
            return
        if not layers:
            return
        self.directory.mkdir(parents=True, exist_ok=True)
        self._layers_file(sheet_id).write_text(json.dumps(layers, indent=1))

    def _seed_layers(self, sheet_id: str) -> None:
        """Put the kept layers of a sheet without shapes on the table (`_keep_layers`)."""
        try:
            layers = json.loads(self._layers_file(sheet_id).read_text())
        except (OSError, ValueError):
            return
        elements = self.kernel.elements
        for attrs in layers if isinstance(layers, list) else []:
            attrs = dict(attrs)
            node_type = attrs.pop("type", None)
            node_id = attrs.pop("id", None)
            if not str(node_type or "").startswith("op "):
                continue
            # As the engine's own SVG reader makes an operation (`svg_io.py`).
            try:
                op = elements.op_branch.add(type=node_type, **attrs)
                if hasattr(op, "validate"):
                    op.validate()
                op.id = node_id
            except (AttributeError, ValueError):
                continue
        elements.validate_ids()
        for op in elements.ops():
            if getattr(op, "id", None):
                self.drawing.user_operations.add(op.id)

    # ------------------------------------------------------------ state

    def state(self) -> dict:
        sheets = self._ensure()
        return {
            "active": self._active,
            "sheets": [
                {**sheet, "active": sheet["id"] == self._active} for sheet in sheets
            ],
        }

    @property
    def active_id(self) -> str | None:
        self._ensure()
        return self._active

    def active(self) -> dict | None:
        """The sheet being worked on now — including its material."""
        sheets = self._ensure()
        for sheet in sheets:
            if sheet["id"] == self._active:
                return dict(sheet)
        return None

    def _ensure(self) -> list[dict]:
        """
        There is always at least one sheet.

        That saves an empty state nobody understands: a project without a sheet
        does not exist, no more than a laser without a bed.
        """
        with SHEET_LIST:
            sheets = self._list()
        # Not under that lock: the status asks for the list on the loop that Stop needs too,
        # and loading a sheet can take seconds.
        self._materialiseer()
        return sheets

    def _list(self) -> list[dict]:
        sheets = self._read()
        if not sheets:
            if self.index_path.exists():
                # It is there and cannot be read: kept beside it, not written over.
                self.index_path.replace(self.index_path.with_suffix(".unreadable"))
            width, height = self._bed()
            sheets = [
                {
                    "id": "sheet-1",
                    "name": DEFAULT_SHEET_NAME,
                    "width_mm": width,
                    "height_mm": height,
                    "material_id": None,
                    "thickness_mm": None,
                    "tiling": dict(DEFAULT_TILING),
                }
            ]
            self._write(sheets)
        elif any("thickness_mm" not in sheet for sheet in sheets):
            # Thickness came later (decision B1). Sheets from an older project are
            # missing the key; without this line the top bar trips over it.
            for sheet in sheets:
                sheet.setdefault("thickness_mm", None)
            self._write(sheets)
        if self._active is None or all(s["id"] != self._active for s in sheets):
            self._active = sheets[0]["id"]
        return sheets

    def _materialiseer(self) -> None:
        """
        Load the active sheet on the first question after startup.

        Without this the sheet bar said "Sheet 1" after a restart while the canvas
        was empty: the file was there, but nobody had loaded it. Worse than the
        empty look was what happened next — switching away sees an empty tree, reads
        that as "the user emptied this sheet", and throws `sheet-1.svg` away. One
        click, everything gone.

        Only when the tree is empty: if there is work in it already (something
        drawn before the first question), that wins.
        """
        if self._loaded:
            return
        self._loaded = True
        if any(True for _ in self.kernel.elements.elems()):
            return
        if self._active and self._file(self._active).is_file():
            with self.document.quiet():
                self._load(self._active)

    def _bed(self) -> tuple[float, float]:
        from meerk40t.core.units import Length

        device = getattr(self.kernel, "device", None)

        def side(name, fallback):
            try:
                return round(float(Length(getattr(device, name)).mm), 1)
            except Exception:
                return fallback

        return side("bedwidth", 500.0), side("bedheight", 300.0)

    def _find(self, sheets, sheet_id):
        for sheet in sheets:
            if sheet["id"] == sheet_id:
                return sheet
        names = ", ".join(f"'{s['name']}'" for s in sheets) or "none"
        raise DesignError(
            "That sheet is no longer there. Choose one from the sheets above the bed.",
            code="sheet.unknown",
        )

    # ------------------------------------------------------------ beheren

    def add(
        self,
        name=None,
        width_mm=None,
        height_mm=None,
        material_id=None,
        thickness_mm=None,
    ) -> dict:
        with self.document.lock, SHEET_LIST:
            return self._add(name, width_mm, height_mm, material_id, thickness_mm)

    def _add(self, name, width_mm, height_mm, material_id, thickness_mm) -> dict:
        sheets = self._ensure()
        if len(sheets) >= MAX_SHEETS:
            raise DesignError(
                f"A project holds at most {MAX_SHEETS} sheets. Remove one first, or "
                "start a new project.",
                code="sheet.tooMany",
                values={"max": MAX_SHEETS},
            )
        bed_width, bed_height = self._bed()
        # The next sheet is usually cut from the same board: asked for while on a
        # birch sheet of 3 mm, it starts as birch of 3 mm, as it starts with that
        # sheet's layers (`_keep_layers`). A material or thickness asked for wins.
        current = self.active() or {}
        if material_id is None and thickness_mm is None:
            material_id = current.get("material_id")
            thickness_mm = current.get("thickness_mm")
        number = max(
            (int(s["id"].rsplit("-", 1)[-1]) for s in sheets if s["id"][-1].isdigit()),
            default=0,
        )
        # Keeping names unique: two boxes one after another used to give two
        # sheets both called "Box 2", and then you cannot tell which is which.
        wanted = str(name or f"{DEFAULT_SHEET_NAME.rstrip('1')}{number + 1}").strip()[:40]
        taken = {s["name"] for s in sheets}
        unique, suffix = wanted, 2
        while unique in taken:
            unique = f"{wanted} ({suffix})"
            suffix += 1

        sheet = {
            "id": f"sheet-{number + 1}",
            "name": unique,
            "width_mm": self._side(width_mm, bed_width, "width_mm"),
            "height_mm": self._side(height_mm, bed_height, "height_mm"),
            "material_id": material_id,
            "thickness_mm": self._thickness(thickness_mm),
            "tiling": dict(DEFAULT_TILING),
        }
        sheets.append(sheet)
        self._write(sheets)
        self._keep_layers(sheet["id"])
        self.document.touch()
        return self.state()

    def _thickness(self, value):
        """
        The thickness of this piece of material, or nothing.

        Empty is a valid answer: someone putting an offcut of unknown thickness in
        the machine should not have to invent a number first. A preset without a
        thickness has to be possible — forcing one would turn the top bar into a
        formulier veranderen.
        """
        if value is None or value == "":
            return None
        thickness = _positive(value, "thickness_mm")
        if thickness > 500:
            raise DesignError(
                "A sheet cannot be thicker than 500 mm.",
                code="sheet.tooThick",
            )
        return round(thickness, 2)

    def _side(self, value, fallback, label):
        if value is None:
            return fallback
        size = _positive(value, label)
        if not 5 <= size <= 5000:
            raise DesignError(
                "The width and height of a sheet have to be between 5 and 5000 mm.",
                code="sheet.sideRange",
            )
        return round(size, 1)

    def _tiling(self, current, asked) -> dict:
        """
        The tile settings of this sheet, checked for coherence.

        Margin, overlap and marker size hang together: if no marker fits in the
        overlap strip, there is nothing to align on. That has to stop here and not
        only at burning time — by then you are already standing there with a plate
        in the machine.
        """
        block = dict(DEFAULT_TILING)
        block.update(current or {})
        if not isinstance(asked, dict):
            raise DesignError(
                "The tiles of a sheet are set with a block of settings.",
                code="sheet.tilingShape",
            )
        block["enabled"] = bool(asked.get("enabled", block["enabled"]))
        for key in ("margin_mm", "overlap_mm", "marker_size_mm"):
            if asked.get(key) is not None:
                block[key] = round(_positive(asked[key], key), 1)

        slack = 4.0
        if block["overlap_mm"] < block["marker_size_mm"] + slack:
            raise DesignError(
                f"A mark of {block['marker_size_mm']:g} mm does not fit in an overlap "
                f"of {block['overlap_mm']:g} mm. Make the overlap at least "
                f"{block['marker_size_mm'] + slack:g} mm.",
                code="sheet.overlapTooSmall",
                values={
                    "mark": block['marker_size_mm'],
                    "overlap": block['overlap_mm'],
                    "min": block['marker_size_mm'] + slack,
                },
            )
        if block["margin_mm"] > 100:
            raise DesignError(
                "A margin of more than 100 mm leaves no room on the bed. Make it "
                "smaller.",
                code="sheet.marginTooBig",
            )
        return block

    def update(self, sheet_id: str, **fields) -> dict:
        with self.document.lock, SHEET_LIST:
            return self._update(sheet_id, **fields)

    def _update(self, sheet_id: str, **fields) -> dict:
        sheets = self._ensure()
        sheet = self._find(sheets, sheet_id)
        if fields.get("name") is not None:
            name = str(fields["name"]).strip()[:40]
            if not name:
                raise DesignError(
                    "A sheet needs a name.",
                    code="sheet.needsName",
                )
            sheet["name"] = name
        for key in ("width_mm", "height_mm"):
            if fields.get(key) is not None:
                sheet[key] = self._side(fields[key], sheet[key], key)
        if "material_id" in fields:
            sheet["material_id"] = fields["material_id"]
        if "thickness_mm" in fields:
            sheet["thickness_mm"] = self._thickness(fields["thickness_mm"])
        if fields.get("tiling") is not None:
            sheet["tiling"] = self._tiling(sheet.get("tiling"), fields["tiling"])
        self._write(sheets)
        self.document.touch()
        return self.state()

    def remove(self, sheet_id: str) -> dict:
        # Not under SHEET_LIST as a whole: it may load another sheet (`_ensure`).
        with self.document.lock:
            return self._remove(sheet_id)

    def _remove(self, sheet_id: str) -> dict:
        sheets = self._ensure()
        if len(sheets) == 1:
            raise DesignError(
                "The last sheet stays: a project has at least one.",
                code="sheet.needsOne",
            )
        sheet = self._find(sheets, sheet_id)
        if sheet["id"] == self._active:
            # Away from the sheet that is disappearing first, otherwise the contents
            # of a removed sheet stay on the canvas.
            other = next(s for s in sheets if s["id"] != sheet_id)
            self.activate(other["id"])
        self._file(sheet_id).unlink(missing_ok=True)
        self._layers_file(sheet_id).unlink(missing_ok=True)
        with SHEET_LIST:
            self._write([s for s in self._read() if s["id"] != sheet_id])
        self.document.touch()
        return self.state()

    def reset(self) -> dict:
        """
        Back to one empty sheet — what "new project" does to the sheets.

        The saved sheets go with it. They sit beside the database and would
        otherwise survive the new project: you start clean and still find
        yesterday's boxes in the sheet bar.
        """
        self.directory.mkdir(parents=True, exist_ok=True)
        for old in self.directory.glob("*.svg"):
            old.unlink(missing_ok=True)
        for old in self.directory.glob("*.layers.json"):
            old.unlink(missing_ok=True)
        with SHEET_LIST:
            self.index_path.unlink(missing_ok=True)
            self._active = None
        # There is nothing to load and the tree has just been emptied; without this
        # `_ensure` would still want to fetch the sheet we just threw away.
        self._loaded = True
        return self.state()

    # ------------------------------------------------------------ wisselen

    def activate(self, sheet_id: str) -> dict:
        # Under the lock: a project file written halfway through would hold the shapes of
        # the new sheet under the id of the old one. Quiet: looking at another sheet is
        # not a change.
        with self.document.lock, self.document.quiet():
            sheets = self._ensure()
            sheet = self._find(sheets, sheet_id)
            if sheet["id"] == self._active:
                return self.state()

            self.save_active()
            self._load(sheet["id"])
            self._active = sheet["id"]
            # Undo works per sheet, as the head of this file says. The engine keeps its
            # steps across a load, so one undo here put the shapes of the other sheet on
            # this one.
            self.drawing.fresh_history()
            if self.on_switch is not None:
                self.on_switch()
            return self.state()

    def filled(self) -> bool:
        """Whether there is a shape on any sheet."""
        if any(True for _ in self.kernel.elements.elems()):
            return True
        return any(
            self._file(sheet["id"]).is_file()
            for sheet in self._read()
            if sheet["id"] != self._active
        )

    def save_active(self) -> None:
        """Write out the current sheet. Happens on every switch."""
        if self._active is None:
            return
        target = self._file(self._active)
        self.directory.mkdir(parents=True, exist_ok=True)
        if not any(True for _ in self.kernel.elements.elems()):
            # An empty sheet: no file, otherwise coming back looks as if something
            # broke.
            target.unlink(missing_ok=True)
            # Its layers do stay: they come back the way a new sheet gets them.
            self._layers_file(self._active).unlink(missing_ok=True)
            self._keep_layers(self._active)
            return
        written = self.drawing.export_svg("sheet.svg")
        try:
            shutil.copyfile(written, target)
        finally:
            shutil.rmtree(written.parent, ignore_errors=True)

    def _load(self, sheet_id: str) -> None:
        self.kernel.elements.clear_all()
        self.drawing.user_operations.clear()
        source = self._file(sheet_id)
        if source.is_file():
            self.drawing.runner.load_our_own(source)
            self.drawing.out_of_the_file_node()
            self.kernel.elements.validate_ids()
            # Mark the layers of this sheet as "the user's" again. A fresh tree has well
            # over two hundred empty default operations; without this marking the layers you
            # made yourself cannot be told apart from that noise and they disappear from the
            # list.
            for operation in self.kernel.elements.ops():
                if getattr(operation, "id", None):
                    self.drawing.user_operations.add(operation.id)
            # `load` puts the file name on the document, and that name comes back as
            # the job name in the spooler: every job was called `sheet-2.svg` while the
            # user sees "Test piece" on their tab — the same mistake as
            # in `Drawing.export_svg`. This file is our storage, not a document the user gave a
            # name, so the document stays nameless and the sheet bar decides the name.
            try:
                self.kernel.elements._filename = None
            except Exception:  # pragma: no cover - the engine must not break us
                pass
        else:
            self._seed_layers(sheet_id)
        self.kernel.elements.signal("rebuild_tree", "all")
        self.kernel.elements.signal("refresh_scene", "Scene")

    # ------------------------------------------------------- verplaatsen

    def move_selection(self, ids, sheet_id: str) -> dict:
        """
        Move the selection to another sheet.

        Via the engine's clipboard: that lives on the elements service and therefore
        survives switching sheets. Cut before the switch, paste after — exactly the
        order in which nothing falls between the two.
        """
        sheets = self._ensure()
        self._find(sheets, sheet_id)
        if sheet_id == self._active:
            raise DesignError(
                "These shapes are already on this sheet. Choose another sheet.",
                code="sheet.sameSheet",
            )

        ids = list(ids or [])
        nodes = find_nodes(self.kernel.elements, ids)
        for element_id, node in zip(ids, nodes):
            if node is None:
                raise DesignError(
                    "That shape is no longer there. Select the shapes again.",
                    code="edit.staleElement",
                )
        if not nodes:
            raise DesignError(
                "Select first what has to go to the other sheet.",
                code="sheet.nothingSelected",
            )

        # One piece: between the cut and the paste the shapes are on neither sheet.
        with self.document.lock:
            self.kernel.elements.set_emphasis(nodes)
            self.drawing.cut(nodes)
            self.activate(sheet_id)
            self.drawing.paste_here()
            self.kernel.elements.validate_ids()
            self.kernel.elements.signal("rebuild_tree", "all")
            self.document.touch()
        return {**self.state(), "moved": len(nodes)}

    # -------------------------------------------------------- projectbestand

    def export_into(self, parts: dict, active_svg: bytes) -> list[dict]:
        """
        Put the sheets into the parts of a project file; returns the index.

        The active sheet is `design.svg` in there and is not put in twice: with a photo
        on it that was half the file and half the time. An older OpenKerf reads the active
        sheet from `design.svg` as well (measured with the version of 28 December 2026).
        """
        sheets = self._ensure()
        for sheet in sheets:
            source = self._file(sheet["id"])
            if sheet["id"] != self._active and source.is_file():
                parts[f"sheets/{sheet['id']}.svg"] = source.read_bytes()
            layers = self._layers_file(sheet["id"])
            if layers.is_file():
                parts[f"sheets/{sheet['id']}.layers.json"] = layers.read_bytes()
        # Our own working copy goes along, so the folder is never older than the file. An
        # empty sheet has none, as in `save_active`.
        if self._active and any(True for _ in self.kernel.elements.elems()):
            self.directory.mkdir(parents=True, exist_ok=True)
            self._file(self._active).write_bytes(active_svg)
        elif self._active:
            self._file(self._active).unlink(missing_ok=True)
        return sheets

    def import_from(self, bundle, sheets: list[dict], active: str | None = None) -> None:
        """Restore sheets from a project file; replaces what was there."""
        if not sheets:
            return
        self.directory.mkdir(parents=True, exist_ok=True)
        for old in self.directory.glob("*.svg"):
            old.unlink(missing_ok=True)
        for old in self.directory.glob("*.layers.json"):
            old.unlink(missing_ok=True)
        names = set(bundle.namelist())
        for sheet in sheets:
            if f"sheets/{sheet['id']}.layers.json" in names:
                self._layers_file(sheet["id"]).write_bytes(
                    bundle.read(f"sheets/{sheet['id']}.layers.json")
                )
            # `vellen/` is where these lived before the interface became English; a project
            # from that version still opens.
            for name in (f"sheets/{sheet['id']}.svg", f"vellen/{sheet['id']}.svg"):
                if name in names:
                    self._file(sheet["id"]).write_bytes(bundle.read(name))
                    break
        with SHEET_LIST:
            self._write(sheets)
            self._active = (
                active if any(s["id"] == active for s in sheets) else sheets[0]["id"]
            )
        # The design itself follows from the same file; nothing left to fetch.
        self._loaded = True
