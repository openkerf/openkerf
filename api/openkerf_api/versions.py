"""
Previous versions of a project: whole project files, set aside.

They live in `<projects>/.versions/<name>/`, one file per version, named after the moment
it was kept. Whole files and not differences: each opens by itself, also by hand
in Finder, and a damaged one costs one version and not all of them.

`Projects` decides *when* one is kept; this decides where, and which go.
"""

from __future__ import annotations

import filecmp
import os
import re
import shutil
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .edits import DesignError

SUFFIX = ".openkerf"
KEEP_NEWEST = 20
KEEP_DAYS = 14
KEEP_BYTES = 500 * 1024 * 1024

_ID = re.compile(r"^\d{8}T\d{6}-\d{6}(-\d+)?$")


def _kept_at(path: Path) -> datetime:
    """The moment in the name; a "-2" behind it is from before names were made unique."""
    return datetime.strptime(path.stem[:22], "%Y%m%dT%H%M%S-%f").replace(tzinfo=timezone.utc)


class Versions:
    def __init__(self, folder: Path, clock=time.time):
        self.folder = Path(folder)
        self.clock = clock

    def _of(self, name: str) -> Path:
        return self.folder / name

    def _files(self, name: str) -> list[Path]:
        """
        The one kept last first. The file name says when it was kept, and the time of the
        file when that state was saved. Those are not the same order: a project that comes
        back from a backup is kept now and may be years old.
        """
        folder = self._of(name)
        if not folder.is_dir():
            return []
        files = [p for p in folder.iterdir() if p.suffix == SUFFIX and _ID.match(p.stem)]
        return sorted(files, key=lambda p: p.stem, reverse=True)

    def keep(self, name: str, source: Path) -> str | None:
        """
        Set this project file aside as a version. `None` if nothing new.

        `source` is the file as it is now; its own time is the time of the version, because
        that is when the user had it like this.
        """
        source = Path(source)
        if not source.is_file():
            return None
        size = source.stat().st_size
        there = self._files(name)
        for known in there:
            if known.stat().st_size == size and filecmp.cmp(known, source, shallow=False):
                return None
        stamp = source.stat().st_mtime
        moment = datetime.fromtimestamp(self.clock(), tz=timezone.utc)
        if there:
            # Also after a clock that was set back this one is the last.
            moment = max(moment, _kept_at(there[0]) + timedelta(microseconds=1))
        wanted = moment.strftime("%Y%m%dT%H%M%S-%f")
        folder = self._of(name)
        folder.mkdir(parents=True, exist_ok=True)
        handle, staging = tempfile.mkstemp(prefix=".keeping-", dir=folder)
        os.close(handle)
        try:
            shutil.copyfile(source, staging)
            os.utime(staging, (stamp, stamp))
            os.replace(staging, folder / f"{wanted}{SUFFIX}")
        except BaseException:
            Path(staging).unlink(missing_ok=True)
            raise
        self.tidy(folder / f"{wanted}{SUFFIX}")
        return wanted

    def list(self, name: str) -> list[dict]:
        entries = []
        for path in self._files(name):
            stat = path.stat()
            entries.append(
                {
                    "id": path.stem,
                    "saved_at": datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).isoformat(),
                    "bytes": stat.st_size,
                }
            )
        return entries

    def path(self, name: str, id: str) -> Path:
        path = self._of(name) / f"{id}{SUFFIX}"
        if not _ID.match(id or "") or not path.is_file():
            raise DesignError(
                "This version is no longer there. Choose another one.",
                code="project.versionMissing",
            )
        return path

    def tidy(self, just_made: Path | None = None) -> None:
        """
        Of each project the 20 kept last, and of the ones before those the last of each day
        for 14 days. Then at most 500 MB of older versions over all projects.

        Over that, the project with the most of them gives up its oldest one, until it fits.
        So a project full of photos costs its own history and not that of the others: by
        age alone every version but the last went of a small project that had been left alone
        for a day (`test_a_project_full_of_photos_costs_only_its_own_history`). The last one of each project stays whatever it
        weighs and does not count, and so does the one that was just made: whoever asked for
        it is about to write over what it holds. Counted, one that may not go cost the others
        nine of their ten.
        """
        if not self.folder.is_dir():
            return
        today = datetime.fromtimestamp(self.clock()).date()
        #: Per project what may go of it, the newest first, and what that takes.
        taken: dict[str, int] = {}
        may_go: dict[str, list[tuple[int, Path]]] = {}
        for folder in self.folder.iterdir():
            if not folder.is_dir():
                continue
            days = set()
            taken[folder.name], may_go[folder.name] = 0, []
            for index, path in enumerate(self._files(folder.name)):
                size = path.stat().st_size
                day = _kept_at(path).astimezone().date()
                if index >= KEEP_NEWEST and path != just_made:
                    # Newest first, so the first one met of a day is the last of it.
                    if day in days or today - day >= timedelta(days=KEEP_DAYS):
                        path.unlink(missing_ok=True)
                        continue
                    days.add(day)
                if index and path != just_made:
                    taken[folder.name] += size
                    may_go[folder.name].append((size, path))
        while sum(taken.values()) > KEEP_BYTES:
            largest = max(taken, key=lambda name: taken[name])
            size, path = may_go[largest].pop()
            path.unlink(missing_ok=True)
            taken[largest] -= size

    def rename(self, old: str, new: str) -> None:
        source, target = self._of(old), self._of(new)
        if not source.is_dir():
            return
        if target.exists() and not target.samefile(source):
            # Left behind by a project that was removed by hand. Beside, not over it.
            for path in self._files(new):
                shutil.move(path, source / path.name)
            shutil.rmtree(target, ignore_errors=True)
        source.rename(target)

    def forget(self, name: str) -> None:
        shutil.rmtree(self._of(name), ignore_errors=True)
