"""
Where a layer's settings came from.

Until now the pre-flight derived the provenance from the numbers themselves: look in the
library for a preset with the same speed and the same power, and adopt its source. That
works as long as that combination is unique, and precisely where it matters it is not —
12 mm/s at 65% exists for birch *and* for acrylic. Then it says "measured" above a number
measured on another material.

So we remember the applying itself. Whoever puts a preset on a layer leaves a note here:
which preset, which material, which thickness, which source. That note survives closing the
library, and it is what the pre-flight needs to say "this layer carries a setting for 3 mm
birch, but this sheet is 5 mm acrylic".

The note is a snapshot, not a reference: if the preset changes later, what was put on the
layer stays. And if somebody changes the speed by hand, the note no longer holds — which is
why we record the values with it and keep quiet as soon as they deviate. Better no
provenance than a wrong one.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path

from .files import alone, write_whole

# More generous than a rounding difference, tighter than a deliberate adjustment. The
# engine keeps power in per mille, so 0.1% is the finest step there is.
SPEED_SLACK = 0.01
POWER_SLACK = 0.1


class Provenance:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        self._alone = threading.RLock()

    # ------------------------------------------------------------- opslag

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _write(self, data: dict) -> None:
        write_whole(self.path, json.dumps(data, indent=1, ensure_ascii=False))

    # ------------------------------------------------------------ noteren

    @alone
    def record(self, sheet_id: str | None, operation_id: str | None, preset: dict) -> None:
        """Remember that this preset was put on this layer of this sheet."""
        if not sheet_id or not operation_id:
            return
        data = self._read()
        data.setdefault(sheet_id, {})[operation_id] = {
            "preset_id": preset.get("id"),
            "material_id": preset.get("material_id"),
            "material_name": preset.get("material_name"),
            "thickness_mm": preset.get("thickness_mm"),
            "operation": preset.get("operation"),
            "source": preset.get("source"),
            "machine_id": preset.get("machine_id"),
            "machine_name": preset.get("machine_name"),
            # The values as they landed on the layer: with these we later see whether
            # somebody has turned them by hand.
            "speed_mm_s": preset.get("speed_mm_s"),
            "power_percent": preset.get("power_percent"),
            "passes": preset.get("passes"),
            "interval_mm": preset.get("interval_mm"),
            # Whether those numbers were burned on a board, at the moment of applying. The
            # setting may be edited afterwards; this layer still carries the burned ones.
            "tested": preset.get("tested"),
            "applied_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        self._write(data)

    @alone
    def forget_sheet(self, sheet_id: str) -> None:
        """
        A deleted sheet takes its notes with it.

        Necessary, not housekeeping: sheet numbers are reused, so without this a new
        "sheet-3" inherits the old one's provenance.
        """
        data = self._read()
        if data.pop(sheet_id, None) is not None:
            self._write(data)

    @alone
    def forget_layer(self, sheet_id: str | None, operation_id: str) -> None:
        """The next layer can get the id of one that is gone, and is not that layer."""
        data = self._read()
        if data.get(sheet_id or "", {}).pop(operation_id, None) is not None:
            self._write(data)

    @alone
    def clear(self) -> None:
        """
        All the notes gone — on a new project.

        For the same reason as `forget_sheet`: a new project starts at "sheet-1" again, and
        without this its first layer carries yesterday's work's provenance. A setting saying
        it comes from a test grid while nobody applied that preset is worse than no
        provenance.
        """
        self.path.unlink(missing_ok=True)

    # -------------------------------------------------------- the project file

    BUNDLE_NAME = "notes.json"

    def export_into(self, parts: dict, library: str | None) -> None:
        """
        The notes go with the project they are about.

        They lay beside the library only, one file for every project. Measured: a new
        project, and the one before had lost its notes for good; and opening B after A
        found the notes of A under the same sheet and layer names.
        """
        parts[self.BUNDLE_NAME] = json.dumps(
            {"library": library, "sheets": self._read()}, indent=1, ensure_ascii=False
        ).encode()

    @alone
    def import_from(self, bundle, library: str | None) -> None:
        """
        The notes of the project that is opened, and of no other.

        A note names a setting by its number in the library, so in another library it would
        be about something else: from there none are taken. A file from before the notes were
        in it has none, and gets none, after a restart either: what lies here can be about the
        project before it, and the next save would write that into this one for good.
        """
        try:
            theirs = json.loads(bundle.read(self.BUNDLE_NAME))
            sheets = theirs["sheets"] if library and theirs["library"] == library else {}
            whole = all(isinstance(n, dict) for sheet in sheets.values() for n in sheet.values())
        except (AttributeError, KeyError, ValueError, TypeError):
            sheets, whole = {}, False
        if sheets and whole:
            self._write(sheets)
        else:
            self.clear()

    # ------------------------------------------------------------ opzoeken

    def lookup(
        self,
        sheet_id: str | None,
        operation_id: str | None,
        speed=None,
        power_percent=None,
    ) -> dict | None:
        """
        This layer's note, if it still holds.

        If the layer now deviates from what the preset put on it, this is no longer that
        preset and we hand back nothing.
        """
        if not sheet_id or not operation_id:
            return None
        entry = self._read().get(sheet_id, {}).get(operation_id)
        if not entry:
            return None
        if not _same(entry.get("speed_mm_s"), speed, SPEED_SLACK):
            return None
        if not _same(entry.get("power_percent"), power_percent, POWER_SLACK):
            return None
        return entry


def _same(a, b, slack) -> bool:
    if a is None or b is None:
        # Without a value to compare against we do not compare; that is no proof of
        # equality, but no reason to throw the note away either.
        return True
    try:
        return abs(float(a) - float(b)) <= slack
    except (TypeError, ValueError):
        return False
