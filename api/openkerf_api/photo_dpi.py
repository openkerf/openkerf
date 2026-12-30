"""
The DPI a layer really burns at.

A photo has a DPI of its own and so has its layer, and the engine takes the photo's unless
the layer says `overrule_dpi`. Measured with a photo of 200 lines at 96 dpi in a layer with
a tested setting of 0.1 mm: the layer said 254 dpi, "Tested on this material", and the plan
held 200 lines. Now it holds 529.

So there is one truth, the number on the photo, and a layer that is given a number writes it
there: on the photos it has, and on every photo that joins it later (`photo_dpi` on the
layer). What somebody sets last is what burns, and every place that shows or counts a DPI
asks it here. An area layer (`op raster`) draws everything in it at its own DPI, a photo too.
"""

from __future__ import annotations


def _is_photo(node) -> bool:
    return str(getattr(node, "type", "")) == "elem image"


def _is_photo_layer(layer) -> bool:
    return str(getattr(layer, "type", "")) == "op image"


def _photos(layer) -> list:
    found = [getattr(child, "node", None) or child for child in getattr(layer, "children", ())]
    return [node for node in found if _is_photo(node)]


def _layers(photo) -> list:
    layers = [getattr(ref, "parent", None) for ref in getattr(photo, "references", ())]
    return [layer for layer in layers if str(getattr(layer, "type", "")).startswith("op ")]


def _overrules(layer) -> bool:
    """Only in a file from MeerK40t itself: we write the number on the photos instead."""
    return bool(getattr(layer, "overrule_dpi", False) and getattr(layer, "dpi", None))


def _write(photo, value: float) -> None:
    if getattr(photo, "dpi", None) != value:
        photo.dpi = value
        photo.altered()


def burned_dpi(layer, photo=None) -> float | None:
    """For one photo in this layer, or for all of it: None when its photos differ."""
    if not _is_photo_layer(layer) or _overrules(layer):
        return getattr(layer, "dpi", None)
    if photo is not None:
        return getattr(photo, "dpi", None)
    own = {getattr(node, "dpi", None) for node in _photos(layer)}
    if not own:
        return getattr(layer, "dpi", None)
    return own.pop() if len(own) == 1 else None


def photo_dpi(photo) -> float | None:
    """What a photo burns at, wherever it lies."""
    layers = _layers(photo)
    for layer in layers:
        if _is_photo_layer(layer):
            return burned_dpi(layer, photo)
    return burned_dpi(layers[0]) if layers else getattr(photo, "dpi", None)


def layer_decides(photo) -> bool:
    """In an area layer and no photo layer a number on the photo itself does nothing."""
    layers = _layers(photo)
    return bool(layers) and not any(_is_photo_layer(layer) for layer in layers)


def set_layer_dpi(layer, value: float) -> None:
    layer.dpi = value
    if _is_photo_layer(layer):
        layer.photo_dpi = value
        layer.overrule_dpi = False
        for photo in _photos(layer):
            _write(photo, value)


def set_photo_dpi(photo, value: float) -> None:
    """For this photo alone: the others in its layer keep what they had."""
    for layer in _layers(photo):
        if _is_photo_layer(layer) and _overrules(layer):
            set_layer_dpi(layer, layer.dpi)
    _write(photo, value)


def joins(layer, node) -> None:
    """A photo that comes into a layer with a number takes that number."""
    value = getattr(layer, "photo_dpi", None)
    if value and _is_photo(node) and _is_photo_layer(layer):
        _write(node, float(value))
