"""
The projects: a folder of .openkerf files, and which one is open.

Why a folder and not a table. The project file already exists — a zip with the design,
the sheets, the library context and the list a series burns from — and a folder of them
is something a person can look at, copy with the volume and put a file into by hand.
`list()` reads the folder every time for exactly that reason. Beside the projects live
three things whose names start with a dot, which is never a project: `.open.json` (what was
open, for after a restart), `.versions/` (`versions.py`) and `.removed/` (deleted while the
window that can undo it is still open).

This class is the only thing that touches project files, and everything in it that changes
what is on the bed or in the folder runs under `Document.lock`. *When* the work is written
is `keeper.py`'s decision.

The name is a file name. `clean_name` is the rule, `frontend/src/lib/projects.svelte.ts`
has the same rule in TypeScript, and `frontend/tests/projects.test.ts` runs the two
against each other so that what the field shows is what the folder gets.
"""
from __future__ import annotations

import json
import os
import re
import secrets
import shutil
import tempfile
import time
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

from .edits import DesignError
from .sheets import DEFAULT_SHEET_NAME, DEFAULT_TILING
from .versions import Versions

SUFFIX = ".openkerf"
MAX_NAME = 60
#: What a project is called on disk while it has no name of its own. The interface shows
#: the word in the reader's language, as long as the file says `untitled` and still has it.
UNTITLED = "Untitled"
#: A version at most this often while somebody works.
VERSION_SECONDS = 600.0

# What a file name cannot hold on one of the systems this runs on, plus what nobody can
# see: control characters, line separators and the marks that turn the direction of text.
_REFUSED = re.compile(
    '[/\\\\:*?"<>|\x00-\x1f\x7f-\x9f\u200e\u200f\u2028-\u202e\u2066-\u2069\ufeff\ud800-\udfff]'
)
# Names Windows keeps for itself, with or without something behind a dot.
_RESERVED = re.compile(r"^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]) *(\..*)?$", re.IGNORECASE)
_UNTITLED_NAME = re.compile(rf"^{UNTITLED}( \d+)?$")
_SHEET_ID = re.compile(r"^[\w-]+$")


class ProjectError(DesignError):
    """A refusal about a project, with a code the interface can say in its own words."""


def clean_name(raw: str) -> str:
    """
    What survives of a name: letters and digits of any language, spaces and ordinary signs;
    no dot at the start, no dot or space at the end; at most MAX_NAME characters. Written
    one way (NFC), because a Mac hands over "é" as two characters. `''` when nothing
    survives.
    """
    kept = _REFUSED.sub("", unicodedata.normalize("NFC", raw or ""))
    return kept.lstrip(". ").strip()[:MAX_NAME].rstrip(". ")


def same_name(a: str, b: str) -> bool:
    """One name to a person, and one file on a Mac: capitals and the way of writing é."""

    def folded(name: str) -> str:
        return unicodedata.normalize("NFC", unicodedata.normalize("NFC", name).casefold())

    return folded(a) == folded(b)


def _why(error: Exception) -> "ProjectError":
    """What went wrong while writing, as a sentence for the reader."""
    import errno

    number = getattr(error, "errno", None)
    if number in (errno.ENOSPC, errno.EDQUOT):
        return ProjectError(
            "The disk is full. Make some room; OpenKerf keeps trying.",
            code="project.diskFull",
        )
    if number in (errno.EACCES, errno.EPERM, errno.EROFS):
        return ProjectError(
            "OpenKerf may not write in the projects folder. Check the rights of that "
            "folder; OpenKerf keeps trying.",
            code="project.noRights",
        )
    return ProjectError(
        "The project file cannot be written. OpenKerf keeps trying.",
        code="project.notWritten",
    )


class Projects:
    def __init__(self, folder: Path, *, drawing, library, sheets, document, clock=time.time):
        self.folder = Path(folder)
        self.drawing = drawing
        self.library = library
        self.sheets = sheets
        self.document = document
        self.clock = clock
        self.lock = document.lock
        self.versions = Versions(self.folder / ".versions", clock=clock)
        self.current: str | None = None
        #: Draws the picture of what is on the bed; set by the server, which has the reader.
        self.picture = None
        #: Runs what reads the element tree; the keeper puts it on the engine's thread.
        self.on_tree = lambda read: read()
        #: Writes what is not in its file yet, and raises when that fails. The keeper takes
        #: this over, so that a failure there and a failure here are one state.
        self.settle = self.write
        #: Called when the bed is emptied for new work (the notes about the layers go).
        self.on_empty = lambda: None
        #: Called when other work has come on the bed; what the keeper knew was about the old.
        self.on_other_work = lambda: None
        # The file as we last wrote or read it. Another one there now came from outside.
        self._stamp = None
        # Nothing changed since opening: the first change makes a version first.
        self._untouched = False
        self._kept_at = 0.0
        self._was_filled = False
        self._peeked: dict = {}
        #: What puts back the drawings of untitled projects that were emptied and left; the
        #: last one at the end.
        self._emptied: list[str] = []
        #: Whether the safety copy of the version before this one has had its place.
        self._adopted = False
        sheets.on_switch = self.remember

    # ------------------------------------------------------------------ names
    def _find(self, name: str) -> Path | None:
        """
        The project with this name, however it is written.

        By looking through the folder and never by building a path from what was asked, so
        no name can point outside it.
        """
        if not self.folder.is_dir():
            return None
        there = [p for p in self.folder.iterdir() if self._is_project(p)]
        for test in (
            lambda p: p.stem == name,
            lambda p: self._name_of(p) == name,
            lambda p: same_name(p.stem, name),
        ):
            found = next(filter(test, there), None)
            if found is not None:
                return found
        return None

    def _path(self, name: str) -> Path:
        """The file of this name: the one that is there, or where it is going to be."""
        return self._find(name) or self.folder / f"{name}{SUFFIX}"

    @staticmethod
    def _is_project(path: Path) -> bool:
        # A name starting with a dot is never a project of ours: it is the staging file
        # `_place()` writes, and a save that died mid-flight can leave one behind.
        return path.suffix == SUFFIX and not path.name.startswith(".") and path.is_file()

    @staticmethod
    def _name_of(path: Path) -> str:
        return unicodedata.normalize("NFC", path.stem)

    def _valid(self, raw: str) -> str:
        name = clean_name(raw)
        asked = unicodedata.normalize("NFC", raw or "").strip()
        if not name or name != asked or _RESERVED.match(name):
            raise ProjectError(
                f"A project name has at most {MAX_NAME} characters, no dot at the start "
                "or end, none of / \\ : * ? \" < > | and is no Windows name like CON.",
                code="project.badName",
                values={"max": MAX_NAME},
            )
        return name

    def _known(self, raw: str) -> Path:
        """
        A project that is there, by the name the list gives it.

        `clean_name` is for new names. A file that was put in the folder by hand, or that an
        earlier version made ("Kast v1."), keeps the name it has.
        """
        path = self._asked(raw)
        if path is None:
            name = unicodedata.normalize("NFC", raw or "")
            raise ProjectError(
                f"There is no project called “{name}” any more.",
                code="project.missing",
                values={"name": name},
            )
        return path

    def _asked(self, raw: str) -> Path | None:
        name = unicodedata.normalize("NFC", raw or "")
        return self._find(name) or self._find(name.strip())

    def _is_open(self, raw: str) -> bool:
        """
        Whether this is the project on the bed: the same file, and not only the same name.
        Where a disk keeps capitals apart, "Mine" and "mine" are two projects.
        """
        if self.current is None:
            return False
        path = self._asked(raw)
        if path is None:
            # Nothing has been written yet.
            return same_name((raw or "").strip(), self.current)
        return path == self._path(self.current)

    def _exists(self, name: str) -> ProjectError:
        return ProjectError(
            f"A project called “{name}” already exists. Choose another name.",
            code="project.exists",
            values={"name": name},
        )

    def _free(self, wanted: str) -> str:
        """`wanted`, or the first of "wanted 2", "wanted 3" that no project has."""
        base = clean_name(wanted)
        if not base or _RESERVED.match(base):
            base = "Project"
        # "Kastje 2" becomes "Kastje 3" and not "Kastje 2 2"; the number has to fit.
        name, n = base, 2
        numbered = re.match(r"^(.*\S) (\d{1,3})$", base)
        # But "Lampenkap 38" without a "Lampenkap" is somebody's own number, not a count.
        if numbered and self._taken(base) and self._taken(numbered[1]):
            base, n = numbered[1], int(numbered[2]) + 1
        while self._taken(name):
            name = f"{base[: MAX_NAME - 5].strip()} {n}"
            n += 1
        return name

    def _taken(self, name: str) -> bool:
        if self.current is not None and same_name(self.current, name):
            return True
        # Versions without a project are of one that was removed by hand. A new project
        # does not get the history of another one.
        return self._path(name).exists() or bool(self.versions.list(name))

    # ------------------------------------------------------------------ reading
    def _peek(self, path: Path) -> dict:
        """What the list wants to know of a file: whether it has a name, and a picture."""
        stamp = self._stamp_of(path)
        known = self._peeked.get(path.name)
        if known and known[0] == stamp:
            return known[1]
        about = {"untitled": False, "picture": False, "empty": False}
        try:
            with zipfile.ZipFile(path) as bundle:
                names = bundle.namelist()
                about["picture"] = "preview.svg" in names
                if "project.json" in names:
                    kept = json.loads(bundle.read("project.json"))
                    about["untitled"] = bool(kept.get("untitled"))
            if not about["picture"]:
                sheets = _sheets_in(path)
                about["empty"] = bool(sheets) and all(map(_holds_nothing, sheets.values()))
        except (OSError, ValueError, AttributeError, zipfile.BadZipFile):
            pass
        self._peeked[path.name] = (stamp, about)
        return about

    def _entry(self, path: Path) -> dict:
        stat = path.stat()
        name = self._name_of(path)
        about = self._peek(path)
        return {
            "name": name,
            "saved_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
            "bytes": stat.st_size,
            "current": name == self.current,
            "untitled": about["untitled"] and bool(_UNTITLED_NAME.match(name)),
            "picture": about["picture"],
            "empty": about["empty"],
        }

    def list(self) -> list[dict]:
        if not self.folder.exists():
            return []
        entries = []
        for path in self.folder.iterdir():
            try:
                if self._is_project(path):
                    entries.append(self._entry(path))
            except FileNotFoundError:
                continue  # renamed or removed while we looked
        return sorted(entries, key=lambda e: e["saved_at"], reverse=True)

    def state(self) -> dict:
        """
        The open project: its name, when it was last written, and whether that name is its
        own. `name` is `None` while there is nothing to keep, and `saved_at` is `None` for
        as long as there is no file.
        """
        name = self.current
        saved = None
        if name is not None:
            try:
                saved = self._entry(self._path(name))["saved_at"]
            except FileNotFoundError:
                pass
        return {
            "name": name, "saved_at": saved, "untitled": self.untitled,
            "emptied": self._emptied[-1] if self._emptied else None,
        }

    @property
    def untitled(self) -> bool:
        return self.current is None or bool(self._nameless and _UNTITLED_NAME.match(self.current))

    _nameless = False

    def preview(self, raw: str, version: str | None = None) -> bytes:
        path = self._known(raw)
        if version is not None:
            path = self.versions.path(self._name_of(path), version)
        try:
            with zipfile.ZipFile(path) as bundle:
                return bundle.read("preview.svg")
        except (OSError, KeyError, zipfile.BadZipFile) as e:
            raise ProjectError(
                "This project has no picture yet.",
                code="project.noPicture",
            ) from e

    def file_of(self, raw: str) -> Path:
        """The file of a project, with everything in it when that is the open one."""
        with self.lock:
            path = self._known(raw)
            if self._name_of(path) == self.current:
                self._settle()
            return path

    # ------------------------------------------------------------------ writing
    @staticmethod
    def _stamp_of(path: Path):
        try:
            stat = path.stat()
        except OSError:
            return None
        return (stat.st_mtime_ns, stat.st_size, stat.st_ino)

    def _place(self, source: Path, target: Path) -> None:
        """
        Get `source` to `target` across a filesystem boundary that may or may not exist.

        Every caller hands this a file that was written somewhere outside `self.folder`, and
        that directory is not necessarily on the same filesystem as `self.folder`. In the
        deployed image the projects folder is a mounted volume and the system temp directory
        is the container's own filesystem, and `os.replace` only renames, it does not copy,
        so a move straight across that boundary raises `OSError(EXDEV)` instead of the
        whole-sentence refusal a user would get from anything else going wrong here. So
        the file is copied into a staging file *inside* `self.folder` first — a
        `shutil.copyfile`, which does cross filesystems — and only the final step,
        staging file to target, is an `os.replace`; same directory, so always a rename,
        never a copy across devices. The staging file is flushed to the disk before that,
        so a power cut leaves the old file or the new one and never half of one.
        """
        self.folder.mkdir(parents=True, exist_ok=True)
        handle, staging = tempfile.mkstemp(prefix=".saving-", suffix=SUFFIX, dir=self.folder)
        os.close(handle)
        try:
            shutil.copyfile(source, staging)
            with open(staging, "rb+") as written:
                os.fsync(written.fileno())
            os.replace(staging, target)
        except BaseException:
            Path(staging).unlink(missing_ok=True)
            raise

    def _bundle(self, target: Path, untitled: bool) -> None:
        """The work on the bed as a project file at `target`."""

        def draw():
            try:
                return self.picture() if self.picture is not None else None
            except Exception:  # A picture is no reason not to save.
                return None

        # Three short turns on the engine's thread instead of one long one; between them
        # an edit gets through. What changes meanwhile is a change that is saved next.
        self.drawing.photos.encode(self.on_tree(self.drawing.photo_nodes))
        parts = self.on_tree(
            lambda: self.drawing.gather_project(self.library, self.sheets, untitled)
        )
        drawn = self.on_tree(draw)
        if drawn:
            parts["preview.svg"] = drawn
        if "preview.svg" not in parts and self.sheets.filled() and self.current:
            # An empty sheet is on the bed and there is work on another one: the picture
            # that was there still says more than none.
            try:
                parts["preview.svg"] = self.preview(self.current)
            except ProjectError:
                pass
        self.drawing.write_bundle(parts, target)

    def write(self) -> bool:
        """
        Put the work on the bed into the file of the open project, and make that project
        when there is none yet. Hands back whether a file was written.

        An empty bed without a project is nothing to keep.
        """
        with self.lock:
            revision = self.document.revision
            filled = self.sheets.filled()
            if self.current is None and not filled:
                self.document.clean(revision)
                return False
            name = self.current if self.current is not None else self._free(UNTITLED)
            nameless = True if self.current is None else self._nameless
            target = self._path(name)
            self._keep_what_goes(name, target, filled)
            scratch = Path(tempfile.mkdtemp(prefix="openkerf-keeping-"))
            try:
                self._bundle(scratch / "project", nameless)
                self._place(scratch / "project", target)
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
            if self.current is None:
                self._kept_at = self.clock()
            self.current, self._nameless = name, nameless
            self._stamp = self._stamp_of(target)
            self._untouched = False
            self._was_filled = filled
            self.document.clean(revision)
            self.remember()
            return True

    def _keep_what_goes(self, name: str, target: Path, filled: bool) -> None:
        """
        A version of the file that is about to be written over, at the moments that ask one.

        Failing to keep one stops the save only where the old file is the last place that
        holds something: changed from outside, or about to become empty.
        """
        if not target.exists():
            return
        only_copy = self._stamp_of(target) != self._stamp or (self._was_filled and not filled)
        if only_copy or self._untouched or self.clock() - self._kept_at >= VERSION_SECONDS:
            self._keep(name, target, must=only_copy)

    def _keep(self, name: str, target: Path, must: bool = False) -> None:
        try:
            self.versions.keep(name, target)
        except OSError:
            if must:
                raise
        self._kept_at = self.clock()

    def remember(self) -> None:
        """Which project is open and on which sheet, for after a restart."""
        kept = {
            "name": self.current, "sheet": self.sheets._active, "adopted": self._adopted
        }
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            staging = self.folder / ".open.json.new"
            staging.write_text(json.dumps(kept, ensure_ascii=False), encoding="utf-8")
            os.replace(staging, self.folder / ".open.json")
        except OSError:
            # The project itself goes into the same folder, and that failure is told.
            pass

    # ------------------------------------------------------------ leaving a project
    def _vet(self) -> None:
        """A running series refuses first, before anything is written or replaced."""
        if self.drawing.series is not None:
            self.drawing.series.vet_new_design()

    def _settle(self, discard: bool | str = False) -> None:
        """
        The present work is in its file, or whoever asks knows that it goes.

        `discard` is `True`, or the change the question was about (the `change` of the
        refusal). What was drawn after that question, on another screen, was in nobody's
        answer, so then it is asked again.
        """
        # Also when the file is not the one we wrote: somebody put another one there, and
        # what is on the bed is then in no file. Writing keeps theirs as a version.
        here = self.current is None or (
            self._stamp is not None and self._stamp_of(self._path(self.current)) == self._stamp
        )
        if here and not self.document.dirty:
            return
        try:
            self.settle()
        except Exception as e:
            change = f"{self.document.bed}.{self.document.revision}"
            if discard is True or discard == change:
                return
            raise ProjectError(
                "The latest changes cannot be saved, so they would be lost. Solve that "
                "first, or go on without them.",
                code="project.notSaved",
                values={"change": change},
            ) from e

    def _empty_untitled(self) -> str | None:
        """The open project when it has no name and nothing in it: no place in the list."""
        if self.current is None or not self.untitled or self.sheets.filled():
            return None
        return self.current

    def _last_drawing(self, name: str) -> Path | None:
        """The last version of it with a shape in it."""
        for version in self.versions.list(name):
            path = self.versions.path(name, version["id"])
            if any(_shapes_in(svg) is not None for svg in _sheets_in(path).values()):
                return path
        return None

    def _drop(self, name: str | None) -> None:
        """
        An empty project without a name out of the list.

        Emptied is not the same as empty: "select all, delete" needs a way back. So a project
        with a drawing in its versions goes where a deleted one goes, and its file is that
        drawing from then on: what is put back is the drawing and not the empty bed. It waits
        there until somebody says what to do with it, also through a restart.
        """
        if name is None:
            return
        try:
            drawing = self._last_drawing(name)
            if drawing is None:
                self._path(name).unlink(missing_ok=True)
                self.versions.forget(name)
                return
            self._place(drawing, self._path(name))
            self._emptied.append(self._put_away(name, "open", "emptied"))
        except OSError:
            # Then it stays in the list. The other work is on the bed already, and what
            # comes after this makes that a project.
            pass

    def _still_emptied(self) -> list[str]:
        """The drawings that wait since before this start, the last one at the end."""
        marks = sorted(
            (self.folder / ".removed").glob("*/emptied"), key=lambda m: m.stat().st_mtime_ns
        )
        return [m.parent.name for m in marks if any(m.parent.glob(f"*{SUFFIX}"))]

    def _opened(self, path: Path, revision: int, same_work: bool = False) -> None:
        """
        `path` is on the bed, as it was at `revision`.

        With `same_work` it was there already and only got another name (*Save a copy*):
        then the undo steps are still about what is on the bed, so they stay.
        """
        self.current = self._name_of(path)
        self._nameless = self._peek(path)["untitled"]
        self._stamp = self._stamp_of(path)
        self._untouched = True
        self._kept_at = self.clock()
        self._was_filled = self.sheets.filled()
        if not same_work:
            self.drawing.fresh_history()
        self.document.clean(revision)
        self.on_other_work()
        self.remember()

    def _empty(self) -> None:
        """Nothing on the bed, one empty sheet, and no project."""
        revision = self.document.revision
        self.document.bed += 1
        with self.document.quiet():
            self.drawing.elements.clear_all()
            self.drawing.user_operations.clear()
            self.sheets.reset()
            series = self.drawing.series
            if series is not None and series._read() is not None:
                # The list belongs to the project that is left, and is in its file.
                series.detach()
        self.drawing.fresh_history()
        self.current, self._nameless, self._stamp = None, False, None
        self._untouched = self._was_filled = False
        self.document.clean(revision)
        self.on_other_work()

    def _load(self, path: Path, reopening: bool = False) -> dict:
        """
        The project in `path` on the bed. What cannot be read leaves the bed as it was.

        First the file is looked through without touching anything. Should the engine still
        stumble over it, what was on the bed is put back from a file of its own.
        """
        look_through(path)
        back = None if reopening else self._way_back()
        try:
            with self.document.quiet():
                result = self.drawing.import_project(
                    str(path), self.library, self.sheets, reopening=reopening
                )
            self.document.bed += 1
            return result
        except DesignError as e:
            if str(e.code or "").startswith("series."):
                # Only the list was refused; the drawing is in (`import_project`).
                self.document.bed += 1
                self._trouble = e
                return {"imported": True}
            self._put_back(back)
            raise
        except Exception as e:
            self._put_back(back)
            raise _damaged() from e
        finally:
            if back is not None:
                shutil.rmtree(back.parent, ignore_errors=True)

    _trouble: DesignError | None = None

    def _way_back(self) -> Path | None:
        folder = Path(tempfile.mkdtemp(prefix="openkerf-back-"))
        mine = self._path(self.current) if self.current is not None else None
        try:
            if mine is not None and not self.document.dirty and mine.exists():
                shutil.copyfile(mine, folder / "back")
            else:
                self._bundle(folder / "back", self._nameless)
            return folder / "back"
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            return None

    def _put_back(self, back: Path | None) -> None:
        if back is None:
            return
        with self.document.quiet():
            self.drawing.import_project(str(back), self.library, self.sheets, reopening=True)
        self.drawing.fresh_history()

    def _tell(self) -> None:
        trouble, self._trouble = self._trouble, None
        if trouble is not None:
            raise trouble

    # ------------------------------------------------------------------ the orders
    def save(self, raw: str) -> dict:
        """
        The work under this name, and on with it under this name.

        A project without a name of its own gets this one. A project that has one stays as
        it is, and this is a copy.
        """
        with self.lock:
            name = self._valid(raw)
            there = self._path(name)
            mine = self._path(self.current) if self.current is not None else None
            if there.exists() and there != mine:
                raise self._exists(name)
            if self.current is None:
                self._start(name)
            elif there == mine and there.exists():
                self._settle()
                if name != self.current:
                    self.rename(self.current, name)
            elif self.untitled or mine is None or not mine.exists():
                self._settle()
                self.rename(self.current, name)
            else:
                self._settle()
                # The file and not the bed is copied, so what counts as saved is what
                # that write said and nothing newer.
                saved = self.document.saved_revision
                self._copy(mine, name)
                self._opened(self._path(name), saved, same_work=True)
            self._settle()
            path = self._path(name)
            self._keep(name, path)
            self._untouched = False
            return self._entry(path)

    def keep_now(self) -> dict:
        """*Save* (⌘S): in the file now, and as a version."""
        with self.lock:
            self._settle()
            if self.current is not None and self._path(self.current).exists():
                self._keep(self.current, self._path(self.current))
                self._untouched = False
            return self.state()

    def _start(self, name: str, nameless: bool = False) -> None:
        """What is on the bed is this project from now on; the next write makes its file."""
        self.current, self._nameless, self._stamp = name, nameless, None
        self._untouched = self._was_filled = False
        self._kept_at = self.clock()

    def _copy(self, source: Path, name: str) -> Path:
        target = self.folder / f"{name}{SUFFIX}"
        self._place(source, target)
        return target

    def open(self, raw: str, discard: bool | str = False) -> dict:
        with self.lock:
            path = self._known(raw)
            self._vet()
            self._settle(discard)
            leaving = self._empty_untitled()
            revision = self.document.revision
            result = self._load(path)
            self._opened(path, revision)
            if leaving != self.current:
                self._drop(leaving)
            self._tell()
            return {**(result or {}), "project": self._entry(path)}

    def new(self, discard: bool | str = False) -> None:
        with self.lock:
            self._vet()
            self._settle(discard)
            leaving = self._empty_untitled()
            self._empty()
            self.on_empty()
            self._drop(leaving)
            self.remember()

    def rename(self, old_raw: str, new_raw: str) -> dict:
        with self.lock:
            open_one = self._is_open(old_raw)
            if open_one:
                self._settle()
            source, new = self._known(old_raw), self._valid(new_raw)
            old = self._name_of(source)
            target = self._path(new)
            if new == old or (target.exists() and target != source):
                raise self._exists(new)
            target = self.folder / f"{new}{SUFFIX}"
            source.rename(target)
            self.versions.rename(old, new)
            if open_one:
                self.current = new
                self._stamp = self._stamp_of(target)
                self.remember()
            return self._entry(target)

    def duplicate(self, raw: str) -> dict:
        with self.lock:
            path = self._known(raw)
            if self._name_of(path) == self.current:
                self._settle()
            return self._entry(self._copy(path, self._free(self._name_of(path))))

    def adopt(self, path: Path, wanted: str, discard: bool | str = False) -> dict:
        """
        An uploaded project file becomes a project: moved in under a free name, then opened.

        `path` is staged by the route under its own directory — not under `self.folder` —
        so this crosses the same filesystem boundary `_place()` documents. A file that
        cannot be opened does not stay behind in the list.
        """
        with self.lock:
            look_through(path)
            self._vet()
            self._settle(discard)
            target = self._copy(path, self._free(Path(wanted).stem))
            Path(path).unlink(missing_ok=True)
            try:
                self.open(self._name_of(target), discard)
            except DesignError:
                if self.current != self._name_of(target):
                    target.unlink(missing_ok=True)
                raise
            return self._entry(target)

    def begin(self, wanted: str, bring_in, discard: bool | str = False) -> dict:
        """
        Another file as a new project: an empty bed, `bring_in()` puts the drawing on it,
        and it is called after the file.
        """
        with self.lock:
            self._vet()
            self._settle(discard)
            leaving = self._empty_untitled()
            before = (self.current, self._nameless, self._stamp, self._untouched,
                      self._was_filled, self._kept_at)
            behind = self.document.dirty
            back = self._way_back()
            try:
                self._empty()
                with self.document.quiet():
                    result = bring_in()
            except Exception:
                self._put_back(back)
                (self.current, self._nameless, self._stamp, self._untouched,
                 self._was_filled, self._kept_at) = before
                if behind:
                    self.document.touch()
                raise
            finally:
                if back is not None:
                    shutil.rmtree(back.parent, ignore_errors=True)
            self.on_empty()
            self._drop(leaving)
            self.name_after(wanted)
            try:
                self.settle()
            except Exception:
                pass  # It is on the bed; that it is not saved is the keeper's to say.
            return result

    def name_after(self, filename: str, bed: int | None = None) -> None:
        """
        What is on the bed came out of this file, and so did its name.

        With `bed` only when it is still the work that was there when the file was asked
        for, and still without a name of its own: reading a file takes a while.
        """
        with self.lock:
            if bed is not None and (bed != self.document.bed or not self.untitled):
                return
            name = self._free(Path(filename).stem)
            if self.current is None:
                self._start(name)
            else:
                mine = self._path(self.current)
                if mine.exists():
                    self.rename(self.current, name)
                self.current, self._nameless = name, False
            self.document.touch()

    def takes_a_name(self) -> bool:
        """Whether an added file gives the project its name: nothing on the bed yet."""
        return not self.sheets.filled() and self.untitled

    # ------------------------------------------------------------------ deleting
    def delete(self, raw: str) -> str:
        """
        Out of the list, with its versions. Hands back what undoes it.

        Deleting the open project empties the bed: left there, the next change would put
        the same drawing back in the list under another name.
        """
        with self.lock:
            open_one = self._is_open(raw)
            if open_one:
                self._vet()
                self._settle()
            path = self._known(raw)
            name = self._name_of(path)
            token = self._put_away(name, *(["open"] if open_one else []))
            if open_one:
                self._empty()
                self.on_empty()
                self.remember()
            return token

    def _put_away(self, name: str, *marks: str) -> str:
        """Out of the list with its versions, until the next start; hands back the token."""
        token = secrets.token_hex(8)
        box = self.folder / ".removed" / token
        box.mkdir(parents=True)
        # First what it is, then the work: broken off halfway it is still known as that.
        for mark in marks:
            (box / mark).touch()
        self._path(name).rename(box / f"{name}{SUFFIX}")
        history = self.versions._of(name)
        if history.is_dir():
            history.rename(box / "versions")
        return token

    def _box(self, token: str) -> Path:
        box = self.folder / ".removed" / token
        if not re.fullmatch(r"[0-9a-f]{16}", token or "") or not box.is_dir():
            raise ProjectError(
                "This project has been removed for good.",
                code="project.gone",
            )
        return box

    def undo_delete(self, token: str) -> dict:
        with self.lock:
            box = self._box(token)
            kept = next(p for p in box.iterdir() if p.suffix == SUFFIX)
            # Under the name it had, also when that is one a new project may not have.
            name = self._name_of(kept)
            name = self._free(name) if self._taken(name) else name
            target = self.folder / f"{name}{SUFFIX}"
            kept.rename(target)
            if (box / "versions").is_dir():
                self.versions.folder.mkdir(parents=True, exist_ok=True)
                (box / "versions").rename(self.versions._of(name))
            was_open = (box / "open").exists()
            shutil.rmtree(box, ignore_errors=True)
            if token in self._emptied:
                self._emptied.remove(token)
            if was_open and self.current is None and not self.sheets.filled():
                self.open(name)
            return self._entry(target)

    def delete_for_good(self, token: str) -> None:
        with self.lock:
            shutil.rmtree(self._box(token), ignore_errors=True)
            if token in self._emptied:
                self._emptied.remove(token)

    # ------------------------------------------------------------------ versions
    def history(self, raw: str) -> list[dict]:
        return self.versions.list(self._name_of(self._known(raw)))

    def restore(self, raw: str, version: str, discard: bool | str = False) -> dict:
        """
        The open project as it was in this version.

        The present state is kept first, so that going back can be undone the same way.
        """
        with self.lock:
            path = self._known(raw)
            name = self._name_of(path)
            if name != self.current:
                raise ProjectError(
                    "Open this project first; then you can go back to a version of it.",
                    code="project.notOpen",
                )
            source = self.versions.path(name, version)
            self._vet()
            self._settle(discard)
            # The version may be the oldest one, and keeping the present state may push it
            # out of the folder.
            scratch = Path(tempfile.mkdtemp(prefix="openkerf-version-"))
            try:
                kept = scratch / "version"
                shutil.copyfile(source, kept)
                self._keep(name, path, must=True)
                revision = self.document.revision
                self._load(kept)
                try:
                    self._place(kept, path)
                except OSError:
                    # It is on the bed, and the file still holds the state from before.
                    # The keeper goes on trying, and says so.
                    self._opened(path, revision)
                    self.document.touch()
                    return self._entry(path)
            finally:
                shutil.rmtree(scratch, ignore_errors=True)
            self._opened(path, revision)
            self._tell()
            return self._entry(path)

    def copy_version(self, raw: str, version: str, discard: bool | str = False) -> dict:
        """A version as a project of its own, and on with that one."""
        with self.lock:
            name = self._name_of(self._known(raw))
            source = self.versions.path(name, version)
            self._vet()
            self._settle(discard)
            target = self._copy(source, self._free(name))
            self.open(self._name_of(target), discard)
            return self._entry(target)

    # ------------------------------------------------------------------ starting up
    def wake(self, safety: Path | None = None) -> None:
        """
        After a start: the project that was open is open again.

        On the first start with a version that saves by itself, what the previous version
        left lying about gets a place in the list: the sheets on the bed, and `safety`, the
        copy it used to make of the work. That it has one is written down afterwards and on
        its own. A start that is broken off halfway does it again, and finds what it had
        done already.
        """
        with self.lock:
            self._emptied = self._still_emptied()
            for box in (self.folder / ".removed").glob("*"):
                if box.name not in self._emptied:
                    shutil.rmtree(box, ignore_errors=True)
            for left in self.folder.glob(".saving-*") if self.folder.is_dir() else ():
                left.unlink(missing_ok=True)
            if any(True for _ in self.drawing.elements.elems()):
                # Started with a drawing on the command line: that is what somebody wants.
                self.document.touch()
                return
            self._adopted = bool(self._remembered().get("adopted"))
            if self.reopen_last() is None:
                self._adopt_the_bed()
            if not self._adopted:
                self._adopted = self._adopt_safety(safety)
            self.remember()

    def _remembered(self) -> dict:
        try:
            kept = json.loads((self.folder / ".open.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return kept if isinstance(kept, dict) else {}

    def reopen_last(self) -> str | None:
        """The project that was open when OpenKerf stopped, or `None`."""
        kept = self._remembered()
        name, sheet = kept.get("name"), kept.get("sheet")
        if not name:
            return None
        path = self._path(name)
        if not path.exists():
            return None
        try:
            self._load(path, reopening=True)
        except DesignError:
            return None
        self._trouble = None
        self._opened(path, self.document.revision)
        # Undo starts empty, and so does "first change since opening": the version of
        # before this session is worth having.
        if sheet and any(s["id"] == sheet for s in self.sheets._read()):
            self.sheets.activate(sheet)
            self.document.clean(self.document.revision)
        leaving = self._empty_untitled()
        # Emptied just before the stop: open as it was, with its versions.
        if leaving is not None and self._last_drawing(leaving) is None:
            self._empty()
            self._drop(leaving)
            return None
        return self.current

    def _adopt_the_bed(self) -> None:
        """The sheets in the working folder, that no project speaks for."""
        with self.document.quiet():
            self.sheets.state()
        self.document.clean(self.document.revision)
        if not self.sheets.filled():
            return
        parts = self.drawing.gather_project(self.library, self.sheets)
        for entry in self.list():
            path = self._path(entry["name"])
            if _same_work(parts, path):
                self._opened(path, self.document.revision)
                return
        self.document.touch()
        try:
            self.settle()
        except Exception:
            pass

    def _adopt_safety(self, safety: Path | None) -> bool:
        """
        The copy the previous version made of the sheet it was on. `False` when it could not
        be given a place, and has to be offered again.
        """
        if safety is None or not Path(safety).is_file():
            return True
        try:
            svg = Path(safety).read_bytes()
        except OSError:
            return False
        drawing = _shapes_in(svg)
        if drawing is None:
            return True
        for path in [self._path(e["name"]) for e in self.list()]:
            if any(_alike(_shapes_in(data), drawing) for data in _sheets_in(path).values()):
                return True
        width, height = self.sheets._bed()
        sheet = {
            "id": "sheet-1", "name": DEFAULT_SHEET_NAME, "width_mm": width,
            "height_mm": height, "material_id": None, "thickness_mm": None,
            "tiling": dict(DEFAULT_TILING),
        }
        scratch = Path(tempfile.mkdtemp(prefix="openkerf-safety-"))
        try:
            self.drawing.write_bundle(
                {
                    "design.svg": svg,
                    "sheets.json": json.dumps({"active": "sheet-1", "sheets": [sheet]}).encode(),
                    "series.json": b"null",
                    "project.json": json.dumps({"version": 1, "untitled": True}).encode(),
                },
                scratch / "project",
            )
            target = self._copy(scratch / "project", self._free(UNTITLED))
            stamp = Path(safety).stat().st_mtime
            os.utime(target, (stamp, stamp))
        except OSError:
            return False
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        if self.current is None:
            # Nothing on the bed, so this is the work of last time.
            try:
                self.open(self._name_of(target))
            except DesignError:
                pass
        return True

    def stop(self) -> None:
        """Before the process ends: written, and nothing empty left in the list."""
        with self.lock:
            leaving = self._empty_untitled()
            # What can be put back is gone after a start, so an emptied one stays open.
            if leaving is not None and self._last_drawing(leaving) is None:
                self._drop(leaving)
                self.current = None
                self.remember()


def _damaged() -> ProjectError:
    return ProjectError(
        "This project file is damaged and cannot be opened. What you had open is still "
        "there.",
        code="project.damaged",
    )


def look_through(path: Path) -> None:
    """
    Refuse what is not a whole project file, before anything makes room for it.

    Every part is read (which checks its checksum) and every drawing parsed: a file that
    fails here has cost nothing, and one that fails halfway in the engine costs the bed.
    """
    if not zipfile.is_zipfile(path):
        raise ProjectError(
            "This is not an OpenKerf project.",
            code="project.notOurs",
        )
    try:
        with zipfile.ZipFile(path) as bundle:
            names = bundle.namelist()
            if "design.svg" not in names:
                raise ProjectError(
                    "There is no design in this project.",
                    code="project.noDesign",
                )
            for name in names:
                data = bundle.read(name)
                if name.endswith(".svg") and name != "preview.svg":
                    ElementTree.fromstring(data)
                elif name.endswith(".json") and name != "series.json":
                    held = json.loads(data)
                    if name in ("sheets.json", "vellen.json"):
                        for sheet in held.get("sheets") or []:
                            if not _SHEET_ID.match(str(sheet["id"])):
                                raise ValueError(sheet["id"])
    except ProjectError:
        raise
    except Exception as e:
        raise _damaged() from e


def _sheets_in(path: Path) -> dict[str, bytes]:
    """The drawing of every sheet in a project file, by sheet id."""
    try:
        with zipfile.ZipFile(path) as bundle:
            names = bundle.namelist()
            index = next((n for n in ("sheets.json", "vellen.json") if n in names), None)
            active = json.loads(bundle.read(index)).get("active") if index else "sheet-1"
            found = {
                Path(n).stem: bundle.read(n)
                for n in names
                if n.startswith(("sheets/", "vellen/")) and n.endswith(".svg")
            }
            found[active or "sheet-1"] = bundle.read("design.svg")
            return found
    except (OSError, KeyError, ValueError, AttributeError, zipfile.BadZipFile):
        return {}


# What the engine fills in for a layer nobody gave a speed. It writes the value only after
# a load, so a sheet from the working folder has it and the project file may not.
_SPEEDS = {"op cut": 12.0, "op engrave": 35.0, "op raster": 150.0, "op image": 150.0,
           "op dots": 150.0}


def _holds_nothing(svg: bytes) -> bool:
    """A sheet that can be read and has no shape. One that cannot be read may hold work."""
    try:
        ElementTree.fromstring(svg)
    except ElementTree.ParseError:
        return False
    return _shapes_in(svg) is None


def _shapes_in(svg: bytes):
    """
    A drawing as something to compare: the engine's own defaults filled in and its file
    group taken off. `None` when it holds no shape or no XML.
    """
    try:
        root = ElementTree.fromstring(svg)
    except ElementTree.ParseError:
        return None

    def shape(node):
        held = dict(node.attrib)
        kind = held.get("type", "")
        if kind.startswith("op "):
            held.setdefault("frequency", "30")
            if kind in _SPEEDS:
                held.setdefault("speed", str(_SPEEDS[kind]))
            if kind == "op raster":
                held.setdefault("dpi", "500")
        else:
            held.setdefault("transform", "matrix(1, 0, 0, 1, 0, 0)")
            for own in ("stroke_scale", "stroke-linecap"):
                held.pop(own, None)
        return node.tag, held, [shape(child) for child in node]

    drawn: list = []
    for child in root:
        whole_file = (
            child.tag.endswith("}g") and not child.get("type") and not child.get("id")
        )
        drawn += [shape(part) for part in child] if whole_file else [shape(child)]
    if all(part[1].get("type", "").startswith("op ") for part in drawn):
        return None
    return drawn


_NUMBER = re.compile(r"-?\d+(?:\.\d+)?(?:e-?\d+)?")


def _alike(a, b) -> bool:
    """
    Whether two drawings are one drawing that went through a file and back.

    The engine moves a drawing a little the first time it loads its own file: measured,
    0.41 units, which is 0.0002 mm. So a position may differ by 3 units, and nothing else
    may differ. Wrongly "different" costs an extra project in the list; wrongly "the same"
    would cost work.
    """
    if a is None or b is None:
        return a is b
    if len(a) != len(b):
        return False
    for (tag, held, inside), (other_tag, others, other_inside) in zip(a, b):
        if tag != other_tag or held.keys() != others.keys():
            return False
        for key, value in held.items():
            other = others[key]
            if value == other:
                continue
            mine, theirs = _NUMBER.findall(value), _NUMBER.findall(other)
            if _NUMBER.sub("#", value) != _NUMBER.sub("#", other):
                return False
            for at, (x, y) in enumerate(zip(mine, theirs)):
                place = key in ("bounds", "paint_bounds") or (key == "transform" and at > 3)
                if abs(float(x) - float(y)) > (3 if place else 0.001):
                    return False
        if not _alike(inside, other_inside):
            return False
    return True


def _same_work(parts: dict, path: Path) -> bool:
    """Whether a saved project holds exactly these sheets."""
    try:
        with zipfile.ZipFile(path) as bundle:
            theirs = json.loads(bundle.read("sheets.json"))["sheets"]
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        return False
    index = json.loads(parts["sheets.json"])
    for sheet in theirs:
        # Files from before these existed; `Sheets` fills them in the same way.
        sheet.setdefault("tiling", dict(DEFAULT_TILING))
        sheet.setdefault("thickness_mm", None)
    if index["sheets"] != theirs:
        return False
    mine = {
        Path(name).stem: data
        for name, data in parts.items()
        if name.startswith("sheets/") and name.endswith(".svg")
    }
    mine[index["active"]] = parts["design.svg"]
    saved = _sheets_in(path)
    ids = set(mine) | set(saved)
    return all(
        _alike(_shapes_in(mine.get(i, b"")), _shapes_in(saved.get(i, b""))) for i in ids
    )
