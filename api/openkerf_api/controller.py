"""
Reading a Ruida controller: who it is, its settings, the files it keeps. Read-only.

The routes `GET /api/controller/identity`, `/parameters`, `/files` and `/backup` come
here; the line is `RuidaLink.read_*` (`ruida/link.py`), the address table
`ruida/memory.py`. Nothing in this module or below it writes to the controller, deletes
or selects a stored file or starts one: starting a stored file stays on the machine's
own panel.

What the reader is refused, each as one sentence with its code (`X-OpenKerf-Error`):

- not a Ruida (`controller.notRuida`), no active machine (`controller.noMachine`);
- not connected (`controller.notConnected`);
- the line holds something else: a job (`controller.busyBurning`), a file going out
  (`controller.busyUploading`), a move (`controller.busyMoving`), another read
  (`controller.busyReading`) — the link refuses at once, it never waits;
- the line failed under the read (`controller.interrupted`): nothing is returned.

A read that went through but where some questions got no answer is *not* a refusal:
those items carry `missing`, and a large share of them adds `warning`
(`controller.secondClient`), because that is how a second program on the controller
shows (CLAUDE.md, "One program per Ruida controller").
"""

from __future__ import annotations

from datetime import datetime

from .edits import DesignError
from .link import is_ruida, link_for


class ControllerReader:
    def __init__(self, kernel):
        self.kernel = kernel

    # -- what the interface may offer -------------------------------------------------

    def capabilities(self) -> dict:
        """True only for a Ruida, whose line is ours; connected or not."""
        ruida = is_ruida(getattr(self.kernel, "device", None))
        return {"files": ruida, "parameters": ruida}

    # -- the reads ----------------------------------------------------------------------

    def identity(self) -> dict:
        return self._stamped(self._read(lambda link: link.read_identity()))

    def parameters(self) -> dict:
        return self._stamped(self._read(lambda link: link.read_parameters()))

    def files(self) -> dict:
        return self._stamped(self._read(lambda link: link.read_files()))

    def backup(self) -> tuple[dict, str]:
        """The whole controller as one JSON document, and its file name."""
        now = datetime.now().astimezone()
        answer = self._read(lambda link: link.read_controller())
        device = self.kernel.device
        identity = answer["identity"]
        document = {
            "format": "openkerf-ruida-backup",
            "version": 1,
            "read_only": True,
            "read_at": now.isoformat(timespec="seconds"),
            "machine": {
                "label": str(getattr(device, "label", "") or ""),
                "address": str(getattr(device, "address", "") or ""),
            },
            **answer,
        }
        card = identity.get("model") or identity.get("card_id_hex") or "unknown"
        card = "".join(c for c in str(card) if c.isalnum()) or "unknown"
        return document, f"ruida-{card}-{now:%Y%m%d-%H%M}.json"

    # -- inside -------------------------------------------------------------------------

    @staticmethod
    def _stamped(answer: dict) -> dict:
        answer["read_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
        return answer

    def _link(self):
        device = getattr(self.kernel, "device", None)
        if device is None:
            raise DesignError(
                "There is no active machine, so there is no controller to read.",
                code="controller.noMachine",
            )
        if not is_ruida(device):
            raise DesignError(
                "This machine is not a Ruida; only a Ruida controller can be read "
                "from here.",
                code="controller.notRuida",
            )
        link = link_for(self.kernel, device)
        if link.connection().get("state") != "connected":
            raise DesignError(
                "There is no connection to the Ruida, so its controller cannot be "
                "read. Connect first.",
                code="controller.notConnected",
            )
        return link

    def _read(self, call) -> dict:
        from .ruida.link import LineBusy, ReadInterrupted

        link = self._link()
        try:
            return call(link)
        except LineBusy as busy:
            # Each code written out where it is raised: `i18n.test.ts` finds them there.
            if busy.use == "burning":
                raise DesignError(
                    "The Ruida is burning a job; its controller can be read when the "
                    "job is done or stopped. Nothing was asked.",
                    code="controller.busyBurning",
                ) from busy
            if busy.use == "uploading":
                raise DesignError(
                    "A file is being sent to the Ruida; its controller can be read "
                    "when the file has gone out. Nothing was asked.",
                    code="controller.busyUploading",
                ) from busy
            if busy.use == "reading":
                raise DesignError(
                    "The controller is already being read. Wait for that to finish.",
                    code="controller.busyReading",
                ) from busy
            raise DesignError(
                "The head is being moved; the controller can be read when the move "
                "has been sent. Nothing was asked.",
                code="controller.busyMoving",
            ) from busy
        except ReadInterrupted as error:
            raise DesignError(
                "The line to the Ruida failed while its controller was being read, "
                "so nothing is shown. Nothing on the machine was changed; read it "
                "again when the connection is steady.",
                code="controller.interrupted",
            ) from error
        except ConnectionError as error:
            raise DesignError(
                "There is no connection to the Ruida, so its controller cannot be "
                "read. Connect first.",
                code="controller.notConnected",
            ) from error
