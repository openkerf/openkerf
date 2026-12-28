# Design round, part 2: saving and opening

Status: approved by the owner on 28 December 2026; built after part 1.
The bar for the whole round is in `2026-12-28-layers-panel-design.md`.

## Why

Saving and opening does not feel made for a consumer: a menu of eight orders with Open,
Upload and Import side by side, a "server" in the texts, and warnings about unsaved work.
Worse, work can be lost without a word. The owner chose on 28 December 2026: **saving
happens by itself, with previous versions to go back to.**

This replaces two decisions of `2026-09-04-server-projects-design.md`: the autosave as only a
safety net, and "no history or versions".

## What goes wrong today, measured

On the API in an isolated test, with a restart imitated by a new server on the same files:

| What you do | What happens |
|---|---|
| Save with 2 shapes, draw a third, restart | The bed shows 2 shapes and no project name. The safety copy holds 3, but is only offered on an empty bed, so never. The next change overwrites it. |
| Change a saved project, then Download or Export as SVG | The project counts as saved. Opening another one asks nothing; the project on disk misses the change. |
| Name a project "Café" or "Doosje vóór Zoë" | It becomes "Caf" and "Doosje vr Zo". |

Time of one save: 4 ms with 6 shapes, 11 ms with 200, 32 ms with 800 (25 KB). With a 3000 ×
2250 photo of pure noise, the worst case, 2.8 s and 37 MB.

## Approaches

- **A. Saves by itself, with previous versions** (chosen). Nothing to remember and no
  warnings; it needs versions, because an accident is saved too.
- **B. Saving by hand with a good safety net.** Familiar and less work, but the user keeps
  carrying it and the warnings stay.

## The design

```
 [ Monitor list · Saved  v ]        New                         Open
                                    Open…            ⌘O         [From this computer…]
                                    Save             ⌘S         +------+ +------+ +------+
                                    Save a copy…    ⇧⌘S         | pic  | | pic  | | pic  |
                                    Previous versions…          +------+ +------+ +------+
                                    ---------------------       Monitor   Toolbox  Coasters
                                    Add a design…               list
                                    Export                 >    Today     Yesterday 12 Dec
```

### Saving by itself

- Everything a project file holds counts as a change: shapes, layers, sheets with their size,
  name and material, and the list of a series. Looking, selecting, zooming, estimating,
  exporting and burning do not.
- A change is written 2 seconds after the last one, and at least every 10 seconds while work
  goes on. After a slow save the next waits ten times as long as that save took, so a large
  photo does not make the app stutter. Stopping OpenKerf writes first.
- Beside the name stands *Saving…*, *Saved* or *Not saved*. *Saved* only when the file on disk
  holds the latest change; a change made during a save counts as not saved yet.
- When writing fails (disk full, no rights), *Not saved* stands there in the danger colour, a
  notice says what is wrong and offers *Try again*, and OpenKerf keeps trying. Only then does
  closing the tab, New or Open still warn.
- The windows "Unsaved changes" and "Work from a previous session" go.

### A project always has a place

- The first change on an empty bed makes the project. When that is an added file, it takes the
  name of the file; otherwise it is called *Untitled*, *Untitled 2*. The file remembers that
  it has no name of its own yet, so each reader sees the word in their own language.
- An untitled project without shapes is not kept. A named project that is emptied is kept, and
  its last filled state becomes a version.
- After a restart the project that was open is open again, with all its sheets and the sheet
  you were on.

### Names

- Pressing the name in the top bar makes it a field; the arrow opens the menu.
- *Save* on an untitled project asks for a name, in one small window with one field.
- Allowed: letters and digits of any language, spaces and ordinary signs. Not allowed, because
  a name is a file name: `/ \ : * ? " < > |`, control characters, a dot at the start, a dot or
  space at the end, and the names Windows keeps for itself. At most 60 characters.
- "Kastje" and "kastje" are the same name, also with accents written in another way. Changing
  only the capitals of a name is possible.
- The rule stays the same in Python and TypeScript, held together by the test that exists.

### Previous versions

- A version is kept: before the first change after opening, at most every 10 minutes while you
  work, at *Save* (⌘S), before a named project is emptied, and before going back to a version.
- *Previous versions…* shows them with picture, date and time. *Go back to this version* first
  keeps the present state, so going back can be undone the same way. *Open as a copy* leaves
  the project alone.
- Kept: the newest 20 of a project, and of older ones the last of each day for 14 days. All
  versions together take at most 500 MB; the oldest go first, but each project keeps its
  newest version. They live in a hidden folder inside the projects folder.
- Renaming takes the versions along. Deleting a project deletes them.
- A project file that was changed from outside OpenKerf while it was open becomes a version
  before it is written over.

### Opening

- One window with a picture, name and date per project, newest first, the open one marked. One
  press opens. A search field appears from 12 projects.
- *⋯* on a project: *Rename*, *Duplicate*, *Download*, *Delete*. Deleting asks first, and can be
  undone until the window closes.
- *From this computer…* takes an OpenKerf project, or an SVG, DXF or image. A project gets a
  place among your projects; another file becomes a new project with its name.
- The picture is drawn when saving, in the colours of the layers, and travels in the project
  file. A project from before this has a plain icon until it is saved once.
- Nothing yet: one sentence and the button *From this computer…*.
- The empty bed gets two buttons, *Open…* and *Add a design…*, instead of a reference to a menu.

### Adding and exporting

- *Add a design…* puts a file on this sheet, as *Import* does now.
- *Export* has two rows: *OpenKerf project* (now *Download*) and *This sheet as SVG*. Exporting
  never changes whether something is saved.

### Words

| Now (Dutch) | English | Dutch |
|---|---|---|
| Opslaan als… | Save a copy… | Kopie opslaan… |
| Uploaden… | From this computer… | Van deze computer… |
| Downloaden | Export › OpenKerf project | Exporteren › OpenKerf-project |
| Importeren… | Add a design… | Ontwerp toevoegen… |
| bewaard, bewaren | saved, save | opgeslagen, opslaan |
| op deze server | (left out) | (weggelaten) |

*Save a copy…* makes the copy and goes on in the copy, which the window says.

## The first start with this version

Nothing on disk is thrown away. What is on the bed becomes an untitled project, unless it is
equal to a saved project; then that one is open. A safety copy that differs from it becomes a
project of its own. Existing project files and names stay valid.

## Limits

- The project file stays readable by an older OpenKerf: what is new is added beside what there
  is. Writing stays atomic, through the staging file that `projects.py` uses.
- A running series still refuses New, Open and going back to a version.
- The engine stays untouched. No cloud, accounts, folders or sharing between users.
- One project is open at a time, for every device that looks along, as now.
- Without a token you see the name and the state; the orders are off, with the reason.
- `actions.ts` stays the one place for the menu, the keyboard and the tool rail's menu.

## Done when

- The three rows under "What goes wrong today" are tests that fail now and pass then.
- A test kills the server process hard in the middle of work: at most the last 10 seconds are
  missing on a design without a photo, on every sheet, and the project file always opens.
- Each kind of change named above is tested to be saved; opening a project and doing nothing
  leaves its file byte for byte the same.
- Saving 800 shapes holds up the app for less than 100 ms. A design with a real 12-megapixel
  photo is measured, and the number is in the handbook. If dragging visibly stutters, that goes
  back to the owner before this is called done.
- A failed write never shows *Saved*.
- Opening a recent project takes at most three presses from any tab (name, *Open…*, project), or
  ⌘O and one press.
- Everything works by keyboard and touch, in both languages, at 1440 × 900 and 1024 × 768.
- The API and frontend suites pass; tests of the old windows are rewritten to guard the new
  promise. Handbook and pictures change with it.

## Order of building

1. The two ways to lose work, and names: exports leave the saved state alone, a restart brings
   back the newest work and its project. Useful by itself.
2. Saving by itself, with the state beside the name.
3. Previous versions.
4. Opening with pictures, the menu, the empty bed, words and handbook.

Built and judged as in part 1: one builder, three reviewers who did not build it, one second
look at the repairs. It starts after part 1 is finished, because both change the same texts.

## Left to the builder

Names of routes and files, how the picture is drawn, how the save is kept off the drawing
thread, and how the search field looks, within `DESIGN.md`.
