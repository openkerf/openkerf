"""
Which setting of the library belongs to a layer on this sheet.

Asked in three places: a new layer starts from it, the colour strip says what a new layer
would get, and one button puts it on every layer there is. The interface asks it a fourth
time, for the line under a layer (`knownSetting` in `layers.ts`); both sides are held to
the same table of cases, `api/tests/known_settings.json`.

Strict on purpose. A setting for another thickness, another laser or no laser in particular
is not this sheet's, and a sheet without a thickness has none.
"""

from __future__ import annotations

from .edits import FILLS_AN_AREA, SETTING_LAYERS, interval_to_dpi
from .photo_dpi import burned_dpi

THICKNESS_SLACK = 0.01
RANK = {"tested": 0, "own": 1, "starting": 2}


def worth(preset: dict) -> str:
    """
    Burned on a test grid, somebody's own numbers, or carried over from elsewhere.

    An area setting that never noted its line spacing cannot say how densely it was burned.
    """
    complete = preset.get("operation") != "graveren-raster" or preset.get("interval_mm")
    if preset.get("tested") and complete:
        return "tested"
    return "own" if preset.get("source") in ("handmatig", "testraster") else "starting"


def setting_for(layer_type: str, sheet: dict | None, machine_id, presets) -> dict | None:
    """The best setting for this kind of layer, or None. Of two alike the last used one."""
    sheet = sheet or {}
    material, thickness = sheet.get("material_id"), sheet.get("thickness_mm")
    if machine_id is None or material is None or thickness is None:
        return None
    fitting = [
        preset
        for preset in presets
        if preset.get("material_id") == material
        and preset.get("machine_id") == machine_id
        and preset.get("thickness_mm") is not None
        and abs(float(preset["thickness_mm"]) - float(thickness)) <= THICKNESS_SLACK + 1e-9
        and layer_type in SETTING_LAYERS.get(preset.get("operation"), ())
    ]
    # Two sorts, the last one leading: Python keeps the order of what is equal.
    fitting.sort(key=lambda p: p.get("last_used_at") or "", reverse=True)
    fitting.sort(key=lambda p: RANK[worth(p)])
    return fitting[0] if fitting else None


def in_use(layer, preset: dict) -> bool:
    """Does this layer already have these numbers?"""
    speed, power = getattr(layer, "speed", None), getattr(layer, "power", None)
    if speed is None or power is None:
        return False
    interval = preset.get("interval_mm")
    if interval and str(layer.type) in FILLS_AN_AREA:
        dpi = burned_dpi(layer)
        if dpi is None or round(float(dpi)) != interval_to_dpi(interval):
            return False
    return (
        abs(float(speed) - float(preset["speed_mm_s"])) <= 0.01 + 1e-9
        and abs(float(power) / 10 - float(preset["power_percent"])) <= 0.1 + 1e-9
        and int(getattr(layer, "passes", 0) or 1) == int(preset.get("passes") or 1)
    )
