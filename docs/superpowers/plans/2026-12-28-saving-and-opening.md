# Saving and opening Implementation Plan

> **For agentic workers:** one builder works this plan task by task; three reviewers who did
> not build it judge the result. Steps use checkbox (`- [ ]`) syntax. Start only when the
> layers panel (part 1) is finished: both change `en.ts`, `nl.ts` and `+page.svelte`.

**Goal:** A project saves itself, survives a restart, and has previous versions to go back to.

**Architecture:** `Document` gets a revision counter; a new `Keeper` decides when to write and
writes through `Projects`, which stays the only thing that touches project files. A new
`Versions` owns the history folder. The interface reads one state (`saving | saved | failed`)
from the design snapshot. `autosave.py` and its two dialogs go.

**Tech Stack:** Python 3.14, FastAPI, pytest; Svelte 5 runes, TypeScript, `node --test`, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-28-saving-and-opening-design.md` — read it whole
first; where this plan is silent, the spec decides.

## Global Constraints

- `CLAUDE.md` and `DESIGN.md` hold. Refusals are whole sentences with a code; messages are whole
  sentences with semantic keys in `en.ts` and `nl.ts`; a route needs a control on a screen.
- Work only in `/Users/jelle/git/openkerf-controller`. **Never commit, push or stash.** Leave
  `.nodeterm/` alone. No new dependency. Nothing in the engine.
- Tests never write where the user lives: every new path (versions folder, the file with the
  open project's name) derives from the projects folder the fixtures already replace.
- Only the scratch server with the emulated Ruida; never the real controller, never a job.
- Numbers from the spec: write 2 s after the last change, at least every 10 s during work, wait
  ten times the duration of a slow save; a version at most every 10 minutes; newest 20 plus the
  last of each day for 14 days; 500 MB for all; names at most 60 characters; search from 12
  projects.
- A project file is written through `Projects._place` (staging file, then `os.replace`).
- Never weaken a test to get it green. A test of a window that goes is rewritten to guard the
  promise behind it; say which and why.

## Review Focus

- A change made while a save is being written: *Saved* must not appear until that change is on
  disk too.
- Two orders at once (automatic save during Open, New, rename or delete): never the drawing of
  one project in the file of another.
- An existing user's first start: working sheets, a safety copy and saved projects are there;
  all of it is found back in the list.
- Undo right after going back to a version, and typing in the name field when a save lands:
  nothing jumps and nothing is lost.
- Names from a Mac ("é" as two characters), "Kastje" next to "kastje", a full disk, and a
  project file that is damaged: a sentence, never a crash or a silent overwrite.

---

### Task 1: No more lost work, and ordinary names

**Files:** Modify `api/openkerf_api/{document,projects,sheets,series,server}.py`,
`frontend/src/lib/projects.svelte.ts`, `frontend/src/lib/saving.ts`; Test
`api/tests/test_nothing_lost.py` (new), `test_projects.py`, `frontend/tests/projects.test.ts`

**Produces:**
```python
class Document:
    revision: int                      # goes up at every change
    saved_revision: int
    dirty: bool                        # property: revision != saved_revision
    def touch(self, command: str | None = None) -> None
    def clean(self, revision: int | None = None) -> None   # None: the present revision
class Projects:
    def reopen_last(self) -> str | None    # after a start: the project that was open, or None
def same_name(a: str, b: str) -> bool      # NFC and casefold
```

- [ ] **Step 1: Failing tests**
  - after a change to a saved project, `GET /api/project/export.openkerf` and
    `GET /api/design/export.svg` leave `dirty` true;
  - save with 2 shapes, draw a third, stop, start a new server on the same files: 3 shapes, the
    project's name; the same with the third shape on a second sheet, and that sheet active;
  - each of these makes `dirty` true: add, rename, resize, remove a sheet; change its material or
    thickness; change the series list. These do not: select, estimate, cut path, export;
  - `clean_name` keeps `Café`, `Doosje vóór Zoë`, `Naambord (2)`, `Kerst '26`, `日本`; it removes
    each of `/ \ : * ? " < > |`, control characters, a leading dot, a trailing dot or space;
    `CON` and `con.txt` are refused with `project.badName`; NFD input gives the NFC name;
  - saving "kastje" beside "Kastje" is refused with `project.exists`; renaming "Kastje" to
    "kastje" works, also on a file system that ignores capitals.
- [ ] **Step 2:** They fail. The first three rows of the spec's table fail for the reason it names.
- [ ] **Step 3:** Implement; `cleanName` in TypeScript follows, held by the existing test.
- [ ] **Step 4:** They pass, and so do the present project, sheet and series tests.

### Task 2: Saving by itself

**Files:** Create `api/openkerf_api/keeper.py`; remove `autosave.py` and its routes; modify
`server.py`, `projects.py`, `projects.svelte.ts`, `TopBar.svelte`, `ToolRail.svelte`,
`+page.svelte`; remove `UnsavedChanges.svelte` and the recovery dialog; Tests
`api/tests/test_keeper.py` (new, takes over every promise of `test_autosave.py`),
`frontend/tests/saved-state.test.ts` (new), `projects-flow`, `danger-rest`

**Produces:**
```python
class Keeper:
    def __init__(self, document, projects, clock=time.monotonic): ...
    def tick(self) -> None              # kernel job, interval 1.0 s; decides whether to write
    def save_now(self) -> dict          # used by Save, Open, New, stop
    def state(self) -> dict             # {"state": "saving"|"saved"|"failed", "reason": str|None}
```
The design snapshot's `project` becomes `{name, saved_at, untitled: bool, keeping: <state()>}`.
`project.json` in the bundle holds `{"version": 1, "untitled": bool}`.

- [ ] **Step 1: Failing tests**, with a fake clock:
  - nothing at 1.9 s after a change, a write at 2.0 s; changes every second give a write at 10 s;
    after a save of 3 s the next comes no sooner than 30 s later;
  - a change during a write leaves the state on `saving` until the next write;
  - a write that raises `OSError` gives `failed` with a sentence, keeps the old file whole, and
    recovers by itself when writing works again;
  - the first shape on an empty bed makes `Untitled`, then `Untitled 2`; adding `doosje.svg` to
    an empty bed makes `doosje`; an untitled project without shapes leaves no file;
  - opening a project and 60 s of ticks leave its file byte for byte the same;
  - Open and New during a pending change write that change to the old project first;
  - first start: working sheets without an open project become an untitled project, a different
    `openkerf-herstel.svg` becomes a second one, an equal saved project is simply open;
  - a server in a process of its own, killed with SIGKILL 10 s after the last change: all there.
- [ ] **Step 2:** They fail.
- [ ] **Step 3:** Implement. One lock in `Projects` covers save, open, new, rename, delete and
  adopt. The tree is only read on the thread that `Autosave.flush` used until now; its docstring
  says why.
- [ ] **Step 4:** Interface: *Saving…*, *Saved*, *Not saved* beside the name (`aria-live` polite,
  no layout shift between the three); the notice with *Try again*; the closing warning only when
  not saved. Browser tests for all three states, both languages, both sizes.
- [ ] **Step 5:** Measure saving 800 shapes (under 100 ms) and a design with a real 12-megapixel
  photo, while dragging in the browser. Write the numbers in the docstring. Visible stutter: stop
  and report before going on.

### Task 3: Previous versions

**Files:** Create `api/openkerf_api/versions.py`, `frontend/src/lib/components/Versions.svelte`;
modify `projects.py`, `keeper.py`, `server.py`, `actions.ts`; Test `api/tests/test_versions.py`,
`frontend/tests/versions.test.ts` (both new)

**Produces:**
```python
class Versions:                        # folder: <projects>/.versions/<name>/
    def keep(self, name: str) -> str | None        # copies the project file; None if nothing new
    def list(self, name: str) -> list[dict]        # {id, saved_at, bytes}, newest first
    def path(self, name: str, id: str) -> Path
    def tidy(self) -> None
    def rename(self, old: str, new: str) -> None
    def forget(self, name: str) -> None
```
Routes: `GET /api/projects/{name}/versions`, `POST …/versions/{id}/restore`,
`POST …/versions/{id}/copy`, `GET …/versions/{id}/preview.svg`.

- [ ] **Step 1: Failing tests:** each of the five moments in the spec makes a version and a sixth
  save within 10 minutes does not; restore keeps the present state first and can be reversed;
  copy leaves the project's file untouched; `tidy` keeps exactly the set the spec names, at 500 MB
  drops the oldest first and never a project's newest; rename moves them, delete removes them; a
  file changed from outside becomes a version before it is written over; an id with `../` is
  refused; a running series refuses restore.
- [ ] **Step 2:** They fail. **Step 3:** Implement. **Step 4:** They pass.
- [ ] **Step 5:** The window: picture, date, time, *Go back to this version*, *Open as a copy*;
  keyboard and touch; the browser test goes back and forth once and counts the shapes.

### Task 4: Opening, the menu, the empty bed and the words

**Files:** Rewrite `Projects.svelte`; create `NameProject.svelte` (the window with one field);
modify `projects.py` (`preview.svg` in the bundle, `duplicate`), `server.py`, `actions.ts`
(`projectActions`), `TopBar.svelte`, `ToolRail.svelte`, `Canvas.svelte`, `+page.svelte`, `en.ts`,
`nl.ts`; Tests `projects-flow`, `projects`, `danger-rest`, `empty-bed-sentence`, `actions`,
`import-adds`, `project-window.test.ts` (new)

- [ ] **Step 1: Failing tests:**
  - the menu holds exactly New, Open…, Save, Save a copy…, Previous versions…, then Add a design…
    and Export with its two rows; the tool rail's menu on a narrow screen holds the same;
  - ⌘O and one press opens a project; Enter and the arrow keys do too;
  - rename (in the top bar and in the window), duplicate, download, delete with undo until the
    window closes; after closing the file is gone;
  - *From this computer…* opens a `.openkerf` as a project, an `.svg` as a new project with its
    name; a damaged file gives a sentence and leaves the open project alone;
  - search at 12 projects, not at 11; a project without a picture shows the icon;
  - the empty bed has *Open…* and *Add a design…*, and both work;
  - no visible message in either language holds "server" where saving or opening is meant, and
    no Dutch one holds "bewaard" or "bewaren" for saving.
- [ ] **Step 2:** They fail. **Step 3:** Implement. `preview.svg` is drawn from what the snapshot
  already knows, in layer colours, images as a picture of at most 320 px; it is shown through
  `<img>` only, so nothing in it can run. **Step 4:** They pass.

### Task 5: Handbook, pictures and the whole suite

**Files:** `docs/getting-started.md`, `reference.md`, `running-in-docker.md`,
`running-on-mac.md` and every page that names the old orders; `docs-shots.mjs`; `DESIGN.md` and
`CLAUDE.md` where they describe the old way

- [ ] **Step 1:** Go through "Keeping the work" and the old menu order by order and write down
  where each one lives now. An order without a place is a fault: repair it.
- [ ] **Step 2:** Rewrite the pages, retake and look at the pictures.
- [ ] **Step 3:** Whole API suite, `npm run check`, `npm run build`, all frontend tests against the
  scratch server. Compare failures with the state before this part before calling one old.
- [ ] **Step 4:** Report: files, rewritten tests and why, commands and results, the numbers for each
  line of "Done when", the list of step 1, deviations, and what was not checked.

## Review

Three fresh reviewers, read-only on the source, each with the spec, the constraints and the running
app: (1) the seven-point bar; (2) losing work — they try to, with restarts, kills, full disks,
two browsers and strange names; (3) keyboard, contrast, touch and both languages. Every finding
needs a screenshot, measurement or `file:line`. The builder repairs what is proven; one more look
checks the repairs. The owner decides about committing.
