"""
The picture of a project: a small SVG, drawn when the project is saved.

It is made from what the design snapshot already knows — the outline of every shape and
the layer it is in — and goes into the project file as `preview.svg`. The interface shows
it through `<img>`, where nothing in an SVG can run, whoever made the file.
"""

from __future__ import annotations

import base64
import math
import re
import zlib
from contextlib import contextmanager
from io import BytesIO

#: The longest side of a photo in the picture.
PHOTO_PX = 320
#: How much path data the picture carries. Past it a shape is drawn as its box: at the
#: size of a card nobody sees the difference, and the window has to draw them all.
PATH_BUDGET = 300_000

_NUMBER = re.compile(r"-?\d+\.\d+(?:e-?\d+)?")
_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")


class Photos:
    """
    The photos of a design as PNG, made once instead of at every save.

    The engine writes a photo into an SVG by compressing it anew each time, on its own
    thread: measured on a photo of 4000 x 3000 with grain, 0.74 s in which no edit gets
    through, every ten seconds of work. So `encode` does that beside the engine, once per
    state of a photo, and during the write `ready` answers with those bytes. Whether the
    photo is still the same is asked of its pixels, not of the clock.
    """

    def __init__(self):
        self._made: dict[int, tuple] = {}

    @staticmethod
    def _state(image, dpi) -> tuple:
        return image.mode, image.size, dpi, zlib.crc32(image.tobytes())

    def encode(self, nodes) -> None:
        made = {}
        for node in nodes:
            image, dpi = node.image, node.dpi
            if image is None:
                continue
            state = self._state(image, dpi)
            known = self._made.get(id(image))
            if known is None or known[0] != state:
                out = BytesIO()
                try:
                    image.save(out, format="PNG", dpi=(dpi, dpi))
                except (OSError, ValueError):
                    continue  # The engine has a road of its own for these.
                known = state, out.getvalue()
            made[id(image)] = known
        self._made = made

    @contextmanager
    def ready(self, nodes):
        """While this lasts, asking one of these for the PNG the engine wants is free."""
        lent = []
        try:
            for node in nodes:
                image, dpi = node.image, node.dpi
                state, png = self._made.get(id(image), (None, None))
                if image is None or png is None or self._state(image, dpi) != state:
                    continue
                self._lend(image, dpi, png)
                lent.append(image)
            yield
        finally:
            for image in lent:
                image.__dict__.pop("save", None)

    @staticmethod
    def _lend(image, dpi, png: bytes) -> None:
        real = type(image).save

        def save(target, format=None, **how):
            if format == "PNG" and how == {"dpi": (dpi, dpi)} and hasattr(target, "write"):
                target.write(png)
            else:
                real(image, target, format, **how)

        image.save = save


def _photo(node) -> str | None:
    """The photo as a small data address; `None` when it has no pixels."""
    image = getattr(node, "active_image", None) or getattr(node, "image", None)
    if image is None:
        return None
    # `draft`-free and `reducing_gap`: shrinks in whole steps first, so 12 megapixels cost
    # milliseconds.
    small = image.convert("RGBA") if image.mode in ("P", "1", "LA", "PA") else image
    scale = PHOTO_PX / max(small.size)
    if scale < 1:
        size = tuple(max(1, round(side * scale)) for side in small.size)
        small = small.resize(size, reducing_gap=2.0)
    out = BytesIO()
    if small.mode == "RGBA":
        small.save(out, "PNG")
        kind = "png"
    else:
        small.convert("RGB").save(out, "JPEG", quality=70)
        kind = "jpeg"
    return f"data:image/{kind};base64,{base64.b64encode(out.getvalue()).decode()}"


def draw(snapshot: dict, node_of) -> bytes | None:
    """
    The picture of what is on the bed, or `None` when nothing on it can be drawn.

    `snapshot` is `DesignReader.snapshot()`; `node_of(id)` finds the node of a photo.
    """
    layers = {op["id"]: op for op in snapshot["operations"]}
    x0 = y0 = math.inf
    x1 = y1 = -math.inf
    drawn = []
    budget = PATH_BUDGET
    for element in snapshot["elements"]:
        box = element.get("bounds")
        if not box or element.get("hidden"):
            continue
        left, top, right, bottom = box
        x0, y0, x1, y1 = min(x0, left), min(y0, top), max(x1, right), max(y1, bottom)
        width, height = right - left, bottom - top
        if element["type"] == "elem image":
            node = node_of(element["id"])
            address = _photo(node) if node is not None else None
            if address:
                drawn.append(
                    f'<image x="{left:.0f}" y="{top:.0f}" width="{width:.0f}" '
                    f'height="{height:.0f}" preserveAspectRatio="none" href="{address}"/>'
                )
            continue
        layer = layers.get(element.get("operation_id")) or {}
        colour = layer.get("color") or element.get("stroke") or element.get("fill") or ""
        if not _COLOUR.match(colour):
            colour = "#5b6470"
        # An area that is burned line by line is an area in the picture too.
        area = layer.get("type") == "op raster"
        paint = f'fill="{colour}"' if area else f'fill="none" stroke="{colour}"'
        path = _NUMBER.sub(lambda m: str(round(float(m[0]))), element.get("path") or "")
        if path and len(path) <= budget:
            budget -= len(path)
            drawn.append(f'<path {paint} d="{path}"/>')
        else:
            drawn.append(
                f'<rect {paint} x="{left:.0f}" y="{top:.0f}" '
                f'width="{width:.0f}" height="{height:.0f}"/>'
            )
    if not drawn:
        return None
    # Air around it, and never a box without width: a single straight line has none.
    side = max(x1 - x0, y1 - y0, 1.0)
    air = side * 0.04
    x0, y0 = x0 - air, y0 - air
    width, height = max(x1 - x0, side * 0.1) + air, max(y1 - y0, side * 0.1) + air
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} '
        f'{width:.0f} {height:.0f}" stroke-width="{side / 160:.0f}" '
        f'stroke-linejoin="round" fill-rule="evenodd">{"".join(drawn)}</svg>'
    ).encode()
