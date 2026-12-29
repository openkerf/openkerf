"""
Every refusal reaches its reader: with a code, a text in both catalogues, and its numbers.

Counted on 2026-12-28, before this was guarded: of the 609 refusals our own classes raised,
273 had no code and 130 had a code no catalogue knew, so 403 of them came out in English on
a Dutch screen. This walks the source instead of a list, because a list is what let it happen.
"""

import ast
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from openkerf_api import refusals
from openkerf_api.commands import CommandError
from openkerf_api.edits import DesignError
from openkerf_api.refusals import FIELDS, UNREACHABLE, Refusal, fault, scrubbed
from openkerf_api.server import ApiServer, refuse

SOURCE = Path(refusals.__file__).parent
CATALOGUES = SOURCE.parents[1] / "frontend" / "src" / "lib" / "i18n"

#: The classes that refuse. `fault` is the one function that makes one for us.
OURS = {
    "DesignError", "LibraryError", "MachineError", "CornerError", "TilingError",
    "ProjectError", "Refusal",
}  # fmt: skip

#: Where a code is not written out at the refusal, and the codes it can be there.
PASSED_ON = {
    # The same refusal again, one class up; the first one is counted where it is made.
    "drawing.py:_plan_corners": (),
    "tilerun.py:layout": (),
    # The state of the tile run says which of two.
    "tilerun.py:burn": ("tiles.sheetGone", "tiles.stale"),
    "tilerun.py:align": ("tiles.sheetGone", "tiles.stale"),
    # Which of the four numbers of a series it is about.
    "series.py:_whole_number": tuple(
        f"series.notAWholeNumber.{what}" for what in ("first", "last", "step", "padding")
    ),
    "ruida_upload.py:_interrupted": ("upload.stalled", "upload.interrupted"),
}

#: A placeholder the interface fills itself, from a value under another name.
FILLED_ON_SCREEN = {
    "upload.stalled": {"what"},
    "upload.interrupted": {"what"},
}


def _texts(language: str) -> dict[str, str]:
    """Every message of a catalogue, plural forms glued: enough to read placeholders from."""
    source = (CATALOGUES / f"{language}.ts").read_text(encoding="utf-8")
    source = re.sub(r"^\s*(//|/?\*).*$", "", source, flags=re.M)
    keys = list(re.finditer(r"^\t'([a-zA-Z0-9.]+)':", source, re.M))
    ends = [key.start() for key in keys[1:]] + [len(source)]
    return {
        key.group(1): source[key.end() : end] for key, end in zip(keys, ends, strict=True)
    }


def _name(call: ast.expr) -> str:
    return ast.unparse(call.func if isinstance(call, ast.Call) else call).split(".")[-1]


def _walk():
    """Each module with, for every node, the function it stands in."""
    for path in sorted(SOURCE.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        inside: dict[ast.AST, str] = {tree: "<module>"}
        nodes = [tree]
        for node in nodes:
            for child in ast.iter_child_nodes(node):
                named = isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                inside[child] = child.name if named else inside[node]
                nodes.append(child)
        yield path.relative_to(SOURCE).as_posix(), nodes, inside


def _refusals():
    """Every refusal in the source: where, its code (None when not written out), its values."""
    for name, nodes, inside in _walk():
        for node in nodes:
            if not (isinstance(node, ast.Call) and _name(node) in OURS):
                continue
            given = {word.arg: word.value for word in node.keywords}
            code = given.get("code")
            values = given.get("values")
            keys = None
            if values is None:
                keys = set()
            elif isinstance(values, ast.Dict):
                keys = {key.value for key in values.keys if isinstance(key, ast.Constant)}
            yield {
                "at": f"{name}:{inside[node]}",
                "line": node.lineno,
                "code": code.value if isinstance(code, ast.Constant) else None,
                "written": code is not None,
                "values": keys,
                "node": node,
            }


def test_every_refusal_has_a_code_with_a_text_or_a_reason_why_not():
    texts = {language: _texts(language) for language in ("en", "nl")}
    wrong = []
    for one in _refusals():
        where = f"{one['at']} (line {one['line']})"
        if not one["written"]:
            wrong.append(f"{where}: no code")
            continue
        codes = (one["code"],) if one["code"] else PASSED_ON.get(one["at"])
        if codes is None:
            wrong.append(f"{where}: a code nobody can read here; see PASSED_ON")
            continue
        for code in codes:
            missing = [lang for lang, held in texts.items() if f"api.{code}" not in held]
            if missing and code not in UNREACHABLE:
                wrong.append(f"{where}: {code} has no text in {', '.join(missing)}")
            if not missing and code in UNREACHABLE:
                wrong.append(f"{where}: {code} has a text and stands in UNREACHABLE")
    assert not wrong, "\n".join(wrong)


def test_whatever_else_is_raised_is_named_with_a_reason():
    """An exception that is no refusal becomes a 500, unless something above it catches it."""
    makers = {"fault", "refuse", "refuse_and_report"}
    for _, nodes, _ in _walk():
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                back = [n.value for n in ast.walk(node) if isinstance(n, ast.Return) and n.value]
                if any(isinstance(b, ast.Call) and _name(b) in OURS for b in back):
                    makers.add(node.name)
    raised, wrong = set(), []
    for name, nodes, inside in _walk():
        for node in nodes:
            if not isinstance(node, ast.Raise) or node.exc is None:
                continue
            if _name(node.exc) in OURS | makers:
                continue
            where = f"{name}:{inside[node]}"
            raised.add(where)
            if where not in UNREACHABLE and where not in KEPT:
                wrong.append(f"{where} (line {node.lineno}): {ast.unparse(node.exc)[:80]}")
    assert not wrong, "\n".join(wrong)
    stale = {key for key in UNREACHABLE if ":" in key} - raised
    assert not stale, f"no longer raised: {sorted(stale)}"


#: A refusal that was made earlier and is raised here.
KEPT = {
    "projects.py:_tell": "the trouble `_why` made of what the disk said",
    "machine.py:_idle": "`burning` is one of the functions that make the refusal",
    "drawing.py:_plan_offset": "the refusal of the first shape it leaves out, made there",
    "drawing.py:make_stencil": "the refusal of the first shape it leaves out, made there",
    "looking.py:check": "stops a preview nobody waits for; its route catches it",
    "offsetting.py:_outlines": "`Drawing._plan_offset` makes the refusal of it",
    "offsetting.py:_filled": "`Drawing._plan_offset` makes the refusal of it",
    "offsetting.py:_filled_together": "`Drawing._plan_offset` makes the refusal of it",
    "offsetting.py:_arranged": "tried again a hair beside it, and then OffsetFailed",
    "offsetting.py:_joined": "tried again a hair beside it, and then OffsetFailed",
}


def test_every_reason_says_something_and_is_still_needed():
    raised = {one["code"] for one in _refusals()}
    for key, reason in UNREACHABLE.items():
        assert len(reason.split()) >= 5 and reason.endswith("."), f"{key}: {reason!r}"
        if ":" not in key:
            assert key in raised, f"{key} is raised nowhere"


@pytest.mark.parametrize("language", ["en", "nl"])
def test_every_placeholder_is_among_the_values_the_refusal_sends(language):
    texts = _texts(language)
    wrong = []
    for one in _refusals():
        text = texts.get(f"api.{one['code']}")
        if text is None or one["values"] is None:
            continue
        asked = set(re.findall(r"\{(\w+)\}", text))
        missing = asked - one["values"] - FILLED_ON_SCREEN.get(one["code"], set())
        if missing:
            wrong.append(f"{one['at']} (line {one['line']}): {one['code']} lacks {missing}")
    assert not wrong, "\n".join(wrong)


@pytest.mark.parametrize("language", ["en", "nl"])
def test_every_note_has_a_text_that_asks_nothing_it_does_not_bring(language):
    """A warning in an answer is read on the same screen as a refusal."""
    texts = _texts(language)
    wrong, seen = [], 0
    for name, nodes, _ in _walk():
        for node in nodes:
            if not (isinstance(node, ast.Call) and ast.unparse(node.func) == "note"):
                continue
            seen += 1
            text = texts.get(f"api.{node.args[0].value}")
            asked = set(re.findall(r"\{(\w+)\}", text or ""))
            missing = asked - {word.arg for word in node.keywords}
            if text is None or missing:
                wrong.append(f"{name} (line {node.lineno}): {node.args[0].value} {missing}")
    assert seen and not wrong, "\n".join(wrong)


def test_a_note_says_its_values_in_english_as_well():
    said = refusals.note("x.y", "{names} are {size} mm.", names=["A", "B"], size=2.0)
    assert said == {
        "code": "x.y",
        "text": "A, B are 2 mm.",
        "values": {"names": ["A", "B"], "size": 2.0},
    }


def _camel(name: str) -> str:
    first, *rest = name.split("_")
    return first + "".join(part.capitalize() for part in rest)


def test_every_field_has_a_name_in_both_languages():
    """`length_mm` on a screen is our name for it, not the reader's."""
    asked = set()
    for name, nodes, _ in _walk():
        for node in nodes:
            if isinstance(node, ast.Call) and _name(node) in {"_positive", "_finite"}:
                said = node.args[1] if len(node.args) > 1 else None
                if isinstance(said, ast.Constant):
                    asked.add((said.value, name))
    unknown = {(field, name) for field, name in asked if field not in FIELDS}
    assert not unknown
    for language in ("en", "nl"):
        texts = _texts(language)
        missing = [name for name in FIELDS if f"api.field.{_camel(name)}" not in texts]
        assert not missing, f"{language}: {missing}"


# ------------------------------------------------------------------- the headers


@pytest.mark.parametrize("name", ["Één", 'a "b" c', "line\nbreak", "日本", "x\r\nX-Other: 1"])
def test_a_name_survives_the_header_exactly_as_typed(name):
    """A header is one line of Latin-1; a layer or a file is called what somebody called it."""
    answer = refuse(DesignError("No.", code="draw.emptyText", values={"name": name}))
    sent = answer.headers["X-OpenKerf-Error-Values"]
    assert sent.isascii() and "\n" not in sent and "\r" not in sent
    assert json.loads(sent) == {"name": name}


def test_a_refusal_without_a_code_sends_no_header():
    assert refuse(Refusal("No.")).headers is None


# ------------------------------------------------------------- a fault of our own


class _Listener:
    def __init__(self, server):
        self.heard = []
        server.bridge.publish_threadsafe = self.heard.append


def _app(kernel, monkeypatch, action):
    server = ApiServer(kernel, token="s3cret-code")
    listener = _Listener(server)
    monkeypatch.setattr(server.drawing, "delete", action, raising=False)
    client = TestClient(
        server.build_app(),
        headers={"Authorization": "Bearer s3cret-code"},
        raise_server_exceptions=False,
    )
    return client, listener


def _cause(client):
    return client.post("/api/design/elements/delete", json={"ids": ["x"]})


def test_a_command_that_fails_is_the_one_general_refusal(kernel, monkeypatch):
    """The words of the console are for a report: with the machine's messages, no sentence."""

    def broken(*args, **kwargs):
        raise CommandError("element delete", ["Traceback in /Users/me/work/box.svg s3cret-code"])

    client, listener = _app(kernel, monkeypatch, broken)
    answer = _cause(client)
    assert answer.status_code == 409
    assert answer.headers["X-OpenKerf-Error"] == "internal"
    assert answer.json()["detail"] == str(fault(""))
    told = [event for event in listener.heard if event.get("code") == "internal"]
    assert len(told) == 1 and told[0]["type"] == "signal"
    assert told[0]["args"] == ["element delete: Traceback in …/box.svg …"]


def test_what_nobody_foresaw_stays_a_500_with_a_sentence(kernel, monkeypatch):
    def broken(*args, **kwargs):
        raise KeyError("bounds")

    client, listener = _app(kernel, monkeypatch, broken)
    answer = _cause(client)
    assert answer.status_code == 500
    assert answer.headers["X-OpenKerf-Error"] == "internal"
    assert "bounds" not in answer.text
    assert [e["args"] for e in listener.heard if e.get("code") == "internal"] == [
        ["KeyError: 'bounds'"]
    ]


def test_an_ordinary_refusal_is_not_among_the_messages(kernel, monkeypatch):
    def no(*args, **kwargs):
        raise DesignError("No.", code="draw.emptyText")

    client, listener = _app(kernel, monkeypatch, no)
    assert _cause(client).headers["X-OpenKerf-Error"] == "draw.emptyText"
    assert not [event for event in listener.heard if event.get("type") == "signal"]


@pytest.mark.parametrize(
    ("said", "shown"),
    [
        ("cannot open /Users/me/My Work/box.svg", "cannot open …/My Work/box.svg"),
        ("C:\\Users\\me\\box.svg is gone", "…/box.svg is gone"),
        ("150 mm/s at 15 %", "150 mm/s at 15 %"),
        ("either/or", "either/or"),
        ("code abc123 refused", "code … refused"),
    ],
)
def test_technical_text_shows_no_folders_and_no_access_code(said, shown):
    assert scrubbed(said, secrets=("abc123",)) == shown


def test_the_home_folder_goes_even_with_a_space_in_it(monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: Path("/Users/Jan Jansen"))
    assert "Jansen" not in scrubbed("open '/Users/Jan Jansen/Desktop/a.svg'")
