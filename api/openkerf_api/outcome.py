"""
Did it come out well?

The one thing a laser cannot say, and the only thing that makes a setting tested. Until now
only a square of a test grid could: a setting that had cut twenty boards was still called
"not tested" on every screen.

So a burn keeps, next to its picture, which of its settings nobody has judged yet
(`asks`). When it is done the screen asks once per setting, and "yes" goes into the library
(`answer`): on the setting that is already there with these numbers, or as a new one.

What is judged is what was burned. The numbers are noted while the plan is made, and an
answer is about those, also when the layer has been changed in the meantime.
"""

from __future__ import annotations

from . import sheet_settings
from .edits import FILLS_AN_AREA, DesignError, interval_to_dpi
from .photo_dpi import burned_dpi

# The kind of setting a layer is judged as. A dots layer is not in here: what a dot gets is
# the time the head stands still, and a setting has no place for that.
JUDGED_AS = {
    "op cut": "snijden",
    "op engrave": "graveren-vector",
    "op raster": "graveren-raster",
    "op image": "graveren-raster",
}
# What the sheet is not: then the test was of something else.
ELSEWHERE = {"ander-materiaal", "andere-dikte"}


class Outcome:
    def __init__(self, drawing, commands, library, provenance, document, here):
        self.drawing = drawing
        self.commands = commands
        self.library = library
        self.provenance = provenance
        self.document = document
        #: The sheet, the machine and the settings that belong to both.
        self.here = here

    def asks(self) -> list[dict]:
        """
        What to ask when a burn of this drawing is done, before its plan is worked out:
        drawing goes on meanwhile. `burned` keeps what was in it.

        Nothing without a material and a thickness on the sheet: a setting is about those,
        so there would be nowhere to keep the answer. Nothing about a test grid either:
        that has its own question, which square is best.
        """
        sheet, machine, presets = self.here()
        if not sheet or machine is None or sheet.get("thickness_mm") is None:
            return []
        operations = {op.id: op for op in self.drawing.layers_in_the_list()}
        focused = {id(op) for op in self.commands._focus_layers()}
        found: dict[tuple, dict] = {}
        for layer in self.drawing.job_layers(self.library, self.provenance, sheet, machine):
            operation = operations.get(layer["id"])
            kind = JUDGED_AS.get(layer["type"])
            if operation is None or kind is None or not layer["burns"]:
                continue
            # A setting does not say at which height the head was, nor how far it went down
            # between the passes.
            if id(operation) in focused:
                continue
            if getattr(operation, "z_step_mm", None) and layer["passes"] > 1:
                continue
            if layer["tested"] and not ELSEWHERE & {w["code"] for w in layer["warnings"]}:
                continue
            speed, power = layer["speed_mm_s"], layer["power_percent"]
            interval = None
            if layer["type"] in FILLS_AN_AREA:
                dpi = burned_dpi(operation)
                if not dpi:
                    continue
                # Six decimals: with four, 800 dpi is 0.0318 mm and reads back as 799, and
                # the layer was never the one that was tested.
                interval = round(25.4 / float(dpi), 6)
            if not speed or not power:
                continue
            numbers = (kind, round(speed, 3), round(power, 2), layer["passes"], interval)
            named = {key: layer[key] for key in ("id", "label", "type")}
            if numbers in found:
                # Two layers with one setting are one question.
                found[numbers]["layers"].append(named)
                continue
            found[numbers] = {
                "layers": [named],
                "operation": kind,
                "speed_mm_s": speed,
                "power_percent": power,
                "passes": layer["passes"],
                "interval_mm": interval,
                "air_assist": getattr(operation, "coolant", None) != 2,
                "material_id": sheet["material_id"],
                "material_name": sheet.get("material_name"),
                "thickness_mm": float(sheet["thickness_mm"]),
                "machine_id": machine,
                "sheet_id": sheet["id"],
            }
        return list(found.values())

    @staticmethod
    def burned(asks: list[dict], path: dict) -> list[dict]:
        """The questions about layers that are in this job."""
        there = path.get("burned")
        if there is None:
            there = [one["id"] for one in path.get("layers") or []]
        left = []
        for ask in asks:
            layers = [one for one in ask["layers"] if one["id"] in there]
            if layers:
                left.append({**ask, **layers[0], "layers": [one["id"] for one in layers]})
        return left

    def answer(self, burn: str, layer: str, good: bool) -> dict:
        """
        One answer. "No" keeps nothing: the numbers were not good, and the library is a
        list of what works.

        Asked on every screen that follows the job, so the second answer to one question
        finds it gone, changes nothing and is told so.
        """
        # Two screens at once, or another project coming on the bed: one after the other.
        with self.document.lock:
            return self._answer(burn, layer, good)

    def _answer(self, burn: str, layer: str, good: bool) -> dict:
        path = self.commands.burn_path or {}
        if path.get("id") != burn:
            raise DesignError(
                "Another job was burned after this one, so this answer was not kept.",
                code="outcome.gone",
            )
        asks = path.get("asks") or []
        ask = next((one for one in asks if one["id"] == layer), None)
        if ask is None:
            raise DesignError(
                "This was already answered on another screen. That answer counts.",
                code="outcome.answered",
            )
        preset = self._keep(ask) if good else None
        path["asks"] = [one for one in asks if one is not ask]
        return {"preset": preset, "asks": path.get("asks") or []}

    def _keep(self, ask: dict) -> dict:
        same = next(
            (
                p
                for p in self.library.presets(ask["material_id"], machine_id=ask["machine_id"])
                if _is_this_one(p, ask)
            ),
            None,
        )
        if same is None:
            same = self.library.add_preset(
                **{
                    key: ask[key]
                    for key in (
                        "material_id", "machine_id", "thickness_mm", "operation",
                        "speed_mm_s", "power_percent", "passes", "interval_mm", "air_assist",
                    )
                }
            )
        preset = self.library.verify_preset(same["id"])
        self._note(ask, preset)
        return preset

    def _note(self, ask: dict, preset: dict) -> None:
        """The layers that still have these numbers have a tested setting from now on."""
        sheet, _, _ = self.here()
        # The names of sheets and layers start again in a next project, so the name alone
        # marked a layer on a sheet without a material as tested.
        if not sheet or any(
            sheet.get(here) != ask[there]
            for here, there in (
                ("id", "sheet_id"), ("material_id", "material_id"), ("thickness_mm", "thickness_mm")
            )
        ):
            return
        for operation in self.drawing.layers_in_the_list():
            if operation.id not in ask["layers"] or operation.type != ask["type"]:
                continue
            if sheet_settings.in_use(operation, preset):
                self.provenance.record(sheet["id"], operation.id, preset)
                self.document.touch()


def _is_this_one(preset: dict, ask: dict) -> bool:
    """Is this setting about what was burned, number for number?"""
    if preset.get("thickness_mm") is None or preset.get("machine_id") != ask["machine_id"]:
        return False
    # Marking is engraving a line: both names are used for it.
    if preset["operation"] != ask["operation"] and not (
        preset["operation"] == "markeren" and ask["type"] == "op engrave"
    ):
        return False
    mine, theirs = preset.get("interval_mm"), ask["interval_mm"]
    if (mine is None) != (theirs is None) and ask["type"] in FILLS_AN_AREA:
        return False
    if mine and theirs and interval_to_dpi(mine) != interval_to_dpi(theirs):
        return False
    return (
        abs(float(preset["thickness_mm"]) - ask["thickness_mm"]) <= 0.01
        and abs(float(preset["speed_mm_s"]) - ask["speed_mm_s"]) <= 0.01
        and abs(float(preset["power_percent"]) - ask["power_percent"]) <= 0.1
        and int(preset.get("passes") or 1) == ask["passes"]
    )
