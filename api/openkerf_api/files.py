"""
Small files that one thread writes while another reads them.

`Path.write_text` empties the file first and fills it after that. Whoever reads in between
gets an empty file, and for the list of sheets that meant "there are no sheets yet": a new
list with one empty sheet was written over the real one. Measured with three sheets and
three readers: two sheets gone at the second change. On the screen it showed as a material
that did not take, in 17 of 158 presses.
"""

from __future__ import annotations

import functools
import os
import threading
from pathlib import Path

#: Held from reading the list of sheets up to writing it. `Sheets` and `Library` both change
#: that list. Whoever needs `document.lock` as well takes that one first.
SHEET_LIST = threading.RLock()


def alone(method):
    """
    One at a time, for a method that reads its file, changes it and writes it back.

    Two notes at the same moment each read the old file, and the last one written was the
    only one left: of 200 notes made four at a time, 150 were lost. The object carries the
    lock as `_alone`, and takes nothing else while it holds it.
    """

    @functools.wraps(method)
    def held(self, *args, **kwargs):
        with self._alone:
            return method(self, *args, **kwargs)

    return held


def write_whole(path: Path, text: str, private: bool = False) -> None:
    """
    Write `text` to `path`: a reader gets the old file or the new one, never half of one.

    `private` keeps it from the other people on this computer, from the first byte.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    # Of this thread alone, and beside the file: a rename does not cross a disk.
    staging = path.with_name(f".{path.name}.{threading.get_ident()}.new")
    try:
        opener = (lambda name, flags: os.open(name, flags, 0o600)) if private else None
        with open(staging, "w", opener=opener) as written:
            written.write(text)
            written.flush()
            # On the disk before the name points at it, or a power cut leaves the new name on
            # an empty file. No slower than without: both 0.18 ms for 5 kB on the Mac.
            os.fsync(written.fileno())
        os.replace(staging, path)
    except BaseException:
        staging.unlink(missing_ok=True)
        raise
