# CLAUDE.md — working on OpenKerf

House rules for this codebase. They are short because each one cost something to learn;
the reasoning behind them is in the working record — a private repository with the round
logs, the design system, the numbered decisions (`B1`, `L3`, `T4` …) and the screenshot
archive. It hangs in this checkout as `workshop/` (ignored here, `RECORD.md` is its
centre) and is not needed to work on the code. Older comments in the code point at documents that live there
(`DESIGN-SYSTEM.md`, `BESLISSINGEN.md`, `GAUNTLET-LOG.md`); the measurements they rely on
are repeated below.

## Pending hardware validation

A Ruida is driven over **our own line**, not the engine's: `api/openkerf_api/ruida/`
(transport, framing, session, monitor, link, encode) behind `MachineLink` in
`api/openkerf_api/link.py`. Validated on the KH-5030 (RDC6442S, UDP, no other client on
the controller), 11 October 2026:

- connect and status: 96 of 96 memory reads answered within 3–5 ms over 20 s, one
  probe; status words seen: idle 0 and 67072, moving 16975360, running 66561 and 66565,
  paused 66563;
- upload without starting: 433 bytes in one block, every packet acknowledged, the file
  on the panel;
- move, jog, frame and physical home; the panel agreed to 0.1 mm. The engine's jog
  clamp had the X sign wrong and is repaired in `ruida/encode.py`;
- burning: three squares on 3 mm plywood at 15 %, each whole;
- a raster burn (filled 20 × 10 mm, 150 mm/s, 15 %): 12,177 bytes in 13 blocks of up
  to 1010 bytes (the engine's block rule, `ruida/framing.py`), all acknowledged within
  about 0.1 s, burn about 77 s, evenly light — so the first-layer speed repair
  (`ruida_speed.py`) holds on the machine, and blocks just over 1000 bytes are
  accepted. Streaming is not the bottleneck. "Done" came 0.6 s after the controller
  read idle;
- pause and resume during a job: no dark spot, no visible gap;
- stop (`D8 01`) during a job: acknowledged in 6 ms, the burn ends there. It does
  **not** stop a plain move, jog or frame already under way — a move to (200, 100) mm
  ran on to the end after a stop acknowledged in 7 ms. For a move, the machine's own
  stop is the stop, and the interface must not suggest otherwise;
- **Stop** on the screen during a real job, 1 January 2027: the user at the machine saw it
  end at once. Afterwards: acknowledged, queue empty, line still connected. The stop past
  a lost answer (see the ACK row below) was not part of it;
- progress on the bed during a real job, the same day: the user saw it keep up with the
  head, working from a tablet beside the machine;
- the height, 1 January 2027, read only: **the controller does not drive the bed of this
  machine.** The buttons on its side move the bed past the controller (Z stayed 3000 mm,
  status 0). Z move on the panel changed `MEM_CURRENT_Z` (0x0441, in µm, as on the display)
  by more than 130 mm within about 1.3 s and the bed stood still. So Z and autofocus stay off in its
  profile. The count is no height: it read 3000 mm with the range set to 650. Autofocus
  stands in the panel's menu all the same; do not start it, it looks for a sensor with
  a motor that is not there.

Not yet measured, and not to be claimed until it is:

- moving the height of a Ruida that does drive its Z: `D9 02 02 <dz>` has the form of the
  jog in X and Y and was never sent. `D8 2E` (the engine's `focusz`) carries no distance
  and may start the controller's autofocus routine, so the interface does not offer it;
- a cable pulled mid-job, and mid-upload (the "N of M blocks" sentence on hardware);
- the 3.9–4.6 s idle silences cited in `status.py` (`StatusReader.connection`) were
  measured while a second client was probably on the controller. Re-measure with one
  client before they stay as a property of the controller.

## One program per Ruida controller

Only one program may talk to a Ruida at a time: this OpenKerf, *or* another OpenKerf,
LightBurn or MeerK40t — never two. Measured on the KH-5030 from the Mac while an older
OpenKerf container on another host polled the same controller every 0.2 s: about 60 %
of reads answered, 1 of 12 at a 2 s interval, ACKs taking 30–440 ms. With that container
stopped: 32 of 32 reads on a bare socket and 96 of 96 through `RuidaLink`, ACK and
answer within 3–5 ms. The symptom is acknowledged reads that never get their answer —
not a dead line, so the session fails only that read (`ruida/session.py`), and
`ruida/monitor.py` (`SecondClient`) turns it into a warning: 5 or more of the last 20
acknowledged status reads unanswered raises `ruida.secondClient`, 1 or fewer clears it;
reads without an ACK (homing) do not count. The status bar then reads "Connected, but
not alone". Therefore a
deploy stops the old container before the new one starts, and every measurement on the
machine is taken with all other clients stopped.

## What this is

A browser interface and an API layer **beside** the MeerK40t engine.
OpenKerf loads through `meerk40t.extension`, against the **unpatched** engine at the
revision `deploy/Dockerfile` pins (`MEERK40T_REV`, `5f68a45`). The engine designs,
plans and encodes. For a Ruida the bytes it makes go out over OpenKerf's own UDP line
(`ruida/`, ports 50200/40200, a numeric IPv4 address only), and the engine's own Ruida
session is replaced by an inert one at plugin register (`ruida/closed.py`) so it never
opens the port. There is no switch per machine: a Ruida always uses our line, and every
other laser runs through the engine as before (`EngineLink`). A Ruida over USB is not
supported. Keep generic engine fixes reviewable for upstream submission.

- `api/openkerf_api/` — FastAPI routes and the engine seam. Refusals are whole sentences
  with a code (`DesignError("...", code="draw.emptyText")`); the code travels in the
  `X-OpenKerf-Error` header so the interface can say it in the reader's language.
- `frontend/` — SvelteKit 2 with Svelte 5 runes, TypeScript, static adapter.
- `docs/` — the handbook, in English, with screenshots taken by `frontend/gauntlet/`.

## Language

**English is the source language**, in the interface and in the code. Translations sit on
top of it; Dutch is the first. `frontend/src/lib/i18n/README.md` explains how to add one.

- Keys are semantic (`job.phase.queued.title`), never the English text.
- **A message is a whole sentence.** Gluing two halves together in the markup only works
  between languages with the same word order, and the test refuses a message that is a
  bare conjunction or starts with a space.
- Numbers and dates go through `Intl`, not through the catalogue: 3,5 mm against 3.5 mm is
  the difference between two values to somebody at a laser.
- Values in the database and in the API stay as they are (`snijden`, `graveren-raster`):
  they are users' data, not text for users. They never reach a screen as a key.

## Where a new thing goes

- a **value** you set and read back → the context panel on the right
- an **adjustment with a result on the bed** (corners, offset, text) → a page in the context
  panel (`PanelPage.svelte`), with the result as a picture on the bed until it is applied
- a **verb on the selection** → the right-click menu (and a shortcut)
- a **frequent verb** (align, group, mirror, undo) → also the action bar
- a **mode** (what the next click does) → the tool rail
- **document- or machine-wide** → the top bar
- a **workspace where you search and compare** → a window of its own, unless you visit it
  once per machine, in which case it belongs at the moment it is needed

Handlings are described **once**, in `frontend/src/lib/actions.ts` — name, shortcut, and
the reason something cannot be done now — and the menu, the action bar and the keyboard all
read from there. `frontend/tests/actions.test.ts` guards that.

The same pattern holds wherever more than one surface must know one thing: `jobPhase` in
`api.ts` decides the phase of a running job, `offerState` in `library.svelte.ts` decides
what the catalogue card says, `Series.burn_mutators()` decides what the next burn leaves
out, `Drawing.bounds_report` decides what lies outside the bed (the screen and the refusal
of a start), and `plan_seconds` is the one time of a job. Add the third reader to the function, not a second copy of the rule.

## A route without a caller is not a feature

Twice in one round the engine side was finished — route, columns, refusals, tests, handbook
page — and no control existed on any screen. Both times a user found it. So at every new
route: grep the new field names and paths in `frontend/src` and require at least one hit
that is not a type or a comment. Nothing is not a loose end to tidy later; it is the
feature not existing.

The hiding place: the handbook can write the gap up neatly and make it invisible. A page
that says "this is not on the form yet" is a finding, not a text.

## Measure, do not read

The rule that has found the most: when the answer matters, measure it. Not "the code says
it clips to the outline" but 160 slits in the box against 132 in the circle. Test
docstrings carry the numbers, and a docstring that names a number nobody measured is worse
than one that says nothing.

Two corollaries learned the hard way:

- **A measurement taken too early is a wrong measurement.** Reading the DOM 2 s after a
  click showed a stale preview and nearly became a second bug report; the answer landed at
  7.8 s. Wait for the answer, not for a guess about how long it takes.
- **Tests and scripts must not write where the user lives.** The material library and the
  engine's layer list are keyed to the kernel name, not to the profile, so `-P/--profile`
  does not isolate them. `api/tests/conftest.py` has autouse fixtures that fence both off;
  do not remove them. A script that measures the app may only press what it measures.

- **A test does not start the program as people do.** `Start OpenKerf.command` lets the main
  thread end, and from there on Python refuses work for every `ThreadPoolExecutor`,
  `run_in_executor` and `asyncio.to_thread`. Stop answered 500 on somebody's screen while
  2838 tests were green. Use `threads.beside`, and put what must never fail in
  `api/tests/test_as_started.py`, which starts the real command in a home folder of its own.

- **A file that one thread writes and another reads goes through `files.write_whole`.**
  `Path.write_text` empties it first. The page asked for the list of sheets just then, got
  "none", and one empty sheet was written over three. For months it showed only as a test
  that failed now and then: an unexplained failure is a finding, not noise.

## The handbook moves with the screen

Whoever changes a feature updates its page **in the same commit**. A page that is a week
behind is worse than no page, because the reader trusts it. `frontend/tests/docs.test.ts`
checks that every screenshot a page names exists, that every sentence a page quotes is in
`en.ts` word for word, and that every action and window is named somewhere.

Screenshots are refreshed with `node gauntlet/docs-shots.mjs` (see
`frontend/gauntlet/README.md`); each shot seeds its own state through the API, so a rerun
gives the same picture.

Development and tests only: `OPENKERF_RUIDA_SEND_PORT` / `OPENKERF_RUIDA_LISTEN_PORT`
(read by `Links._make`, `link.ruida_ports`) point a Ruida link at an emulator on 127.0.0.1
instead of 50200/40200; `scratch_server.py --ruida-emulator` sets them. Never set them for a real controller.

## Engine findings, measured

The engine is good and it has bugs, and a few of its limits shape our code. Each row below
was measured on this project's working copy (MeerK40t 0.9.9040, Python 3.14) and is worked
around **in our layer**, never in `meerk40t/`. Comments in the code point here by name.
Generic fixes belong upstream as pull requests, not in this repository.

| What | Where | What goes wrong, and what we do |
|---|---|---|
| **The rasteriser lives in the wxPython GUI** | `gui/plugin.py:79` registers `render-op/make_raster`; `core/node/op_raster.py:468` looks it up | Headless it is absent, and then `OpRasterNode.preprocess` takes the `strip_rasters` branch: the layer **removes its own children** and yields no cutcode. Measured: a design with nine raster layers estimated 0.0 s over 0 parts. So every raster engraving would come out of the machine blank. `api/openkerf_api/rasterizer.py` registers a Pillow rasteriser from our plugin, and only if nothing else has — with the GUI running, theirs wins. After it: 323.5 s over 1 part for a filled 60×40 mm area. |
| **`Geomstr.Clip` drops arcs** | `core/geomstr.py:5784` ([#3262](https://github.com/meerk40t/meerk40t/issues/3262)), `:6088` ([#3263](https://github.com/meerk40t/meerk40t/issues/3263)) | `_arc_position` recurses on the whole array instead of the row, so asking for midpoints in one go — which `Clip.inside` does — raises `RecursionError` on two or more arcs. And `split` has no arc branch, so `polycut` loses a quarter of a circle that does not even cross the boundary. Upstream's own test only clips lines. We clip ourselves in `api/openkerf_api/tiling.py`: `clip_geometry` against a rectangle, `clip_to_outline` against a shape, splitting on the parameter so an arc stays an arc. |
| **Undo steps back two edits, and does nothing at all once the stack is full** | `core/undos.py:140` vs `:258` ([#3258](https://github.com/meerk40t/meerk40t/issues/3258)) | The stack keeps the state *before* each change but `undo()` restores `_undo_index - 1`, one too far; and it computes its target *before* calling `validate()`, which shifts every index when the stack overflows. Measured: after 25 changes, deleting a shape and pressing undo left it deleted. `edits.py` computes the target itself and calls `validate()` first. |
| **A job never reaches 100% and stays in the queue** | `core/laserjob.py` (`calc_steps` vs `execute`) | `calc_steps` counts one step more than `execute` runs — measured 576/577 — so progress tops out at 0.998 and the job sits as `Waiting`. Our UI would read a finished job as stalled, which is the one thing you must not show under a job that is done. |
| **The chosen machine only survives a tidy shutdown** | `device/basedevice.py:322` writes `activated_device` at `preshutdown` | Kill a headless engine and it restarts on `lhystudios` — a K40 driver where a Ruida belongs. Measured: choose the machine, restart, active device is the stand-in. `machines.py:_remember_active` writes the same key at the moment of activation. |
| **`-P/--profile` is parsed and never used** | `main.py:107` defines it; `:227-230` passes `APPLICATION_NAME` as the profile | Every instance writes the same `MeerK40t.cfg`, silently. For us that meant parallel test servers seeing each other's machines, and `-X` wiping the config of every other instance. What *does* isolate: a port of its own and `openkerf -l <path>`. |
| **The library and the layer list are keyed to the kernel name** | `library.default_path`; `core/elements/elements.py:764` | Neither `-P` nor `ignore_settings` reaches them, so a test kernel reads and writes the developer's real files. Measured: twelve `ApiServer(kernel)` calls in seven test files opened the real library; one run of the test-grid tests took the real `operations.cfg` from 3 sections to 20. Two autouse fixtures in `api/tests/conftest.py` fence both off. Do not remove them. |
| **A layer the engine makes has no colour to show** | `core/elements/elements.py` (`classify`, the default operations) | Transparent (`#ff000000`) for a cut or dots layer, black for a raster. The screen then filled one in by the place in the list, so it changed with every layer before it: a red line from a file stood in a green layer, after a photo in a teal one, after a point in a yellow one. `Drawing.settle_colours` gives each layer one colour after every change and leaves it at that; the engine's 200 empty layers do not count as using one. |
| **Every pass becomes an extra layer in an RD file** | `core/cutplan.py` (`_blob_convert`) → `ruida/rdjob.py:1434` | In copy mode — which Ruida needs, since its driver never reads `cutobject.passes` — each pass gets its own settings dict, and the RD writer groups layers by that dict's identity. Measured on the real stream: a 4-cell board went from 4 layers to 8 with two passes; a 16-cell board from 17 to 33, and then the controller says "file invalid" and stands still. `CommandRunner._share_pass_settings` lets the copies share one dict after `blob`. |
| **`save_job` writes a 4-byte file** | `ruida/device.py:603` → `ruida/rdjob.py:627` | The driver's commands land in the RDJob's own buffer, and that buffer is only drained when the RDJob itself is executed. `save_job` redirects `controller.write` to a file and never runs it. Measured on a 40×20 mm rectangle in a cut layer: 4 bytes through `controller.write`, 623 still in the buffer — a complete job, ending in `SET_FILE_SUM` and `END_OF_FILE`. |
| **A Ruida cannot be handed a job to keep in memory** | `ruida/rdjob.py:2030` | `document_file_upload` exists and has **no callers** anywhere in the engine — the opcodes are there, the conversation is not. So "send the file, start it from the panel" is not available. |
| **The Ruida's send thread writes on a closed connection** | `ruida/controller.py:128` | `_data_sender` drains its queue without checking the session, so a connection lost with data still queued kills the thread with `ConnectionError` in the user's log. **No longer in our path:** a Ruida's bytes go over our own line (`ruida/session.py`: one worker owns the socket, every packet has a Future), and the engine's session is replaced by an inert one (`ruida/closed.py`), so its send thread never runs. |
| **The coolant method "popup" blocks the laser thread on stdin** | `extra/coolant.py:275` → `kernel/kernel.py:4217` | Outside the wxPython GUI `kernel.yesno` is a plain `input()`. On a Ruida `popup` is the only claimable method, so setting air assist puts `coolant_on` in the plan and the spooler thread waits for a key nobody presses. `Drawing.LOZE_COOLANTS` refuses it. |
| **`copy(op_node)` gives a layer with no children** | `core/node/` | Measured: one child before the copy, none after. A copied layer in a plan burns nothing, and you find that out on material. Putting the same node in the plan list twice does work — `blob` makes fresh cutcode per place — and that is the route our Z-step-per-pass uses. |
| **Copied shapes keep the original's bounding box** | `core/elements/grid.py:240,360`; `core/elements/clipboard.py:127` | `copy(node)` followed by a raw `matrix *=` tells the node nothing, so `bounds` points at the old place while `as_geometry()` gives the new one: you click a copy, it gets its selection frame, and the handles appear around the original. We ask the nodes to forget their bounds (`generators.py:_recalculate_bounds`, `drawing.py:clipboard_paste`). |
| **`rotate <angle> --absolute` turns the wrong way** | `core/elements/shapes.py:2160` | The branch computes `start - target` where `target - start` is meant, so every call doubles the angle: 60° → `rotate 0deg -a` → 120° → 240°. Measured over four steps: `new = 2·old − target`. `edits.py` works out the difference itself. |
| **`subpath` leaves a reference to a path that is gone** | `core/elements/branches.py:1927` | The original is replaced by a group, and every operation that referred to it keeps referring — to a node no longer in the tree. Measured: an engrave layer with one child had three after splitting, so it would burn the whole path *and* the pieces. `DesignEditor._drop_dead_references()` after every split. |
| **`linetext` inherits the last font anybody chose** | `extra/hershey.py:895`, set at `:487` | Without `-f` it falls back to `context.last_font`, and *every* text placement writes that setting. Choose a font once and every caption on every test board after it is in that font — found with a test grid in Apple Chancery. We pass an explicit font and put `last_font` back. |
| **A counter runs on every read** | `extra/hershey.py:355` vs `core/wordlist.py:584` | `update_linetext` translates with the default `increment=True`, while its callers use `increment=False` to decide whether anything changed. Measured with a counter at 1: placing the text put it at 2, and every re-render gave 3, 4, 5. A counter is therefore incompatible with an app that shows what will burn before it burns; our numbers come from a column instead. |
| **A clock in the design eats the undo stack** | `extra/hershey.py:389` | Every re-render ends in `node.altered()`, which pushes a state. `{time}` changes per second, so "is this stale?" is always yes: measured, one `Element altered` per second in an app where nobody is doing anything, and with `Undo.levels` = 20, forty seconds of idling pushes out the user's last twenty real edits. We only ask texts that really read from a list. |
| **The CSV reader refuses any Dutch Excel export** | `core/wordlist.py:809` → `extra/encode_detect.py:17` | `ENCODING_CP1252` is declared and returned from no branch, so a file with semicolons and an accent — exactly what a Dutch Excel writes — loads as `(0, 0, [])` with the only explanation on a channel no screen shows. Its delimiter is sniffed rather than counted (a one-column list of numbers crashes on `bad delimiter value`), one quotation mark anywhere throws the whole file away, and `has_header` is a silent coin flip. We read the rows ourselves in `series.py`. |
| **`{name# +1}` means something other than `{name#+1}`** | `core/wordlist.py:526-533` | The branch tests `startswith("+")` on the unstripped string and then calls `int()`, which strips. One space turns a relative step into an absolute row, and nothing says so. Measured on five names with the pointer on row 3: `{name#+1}` → the next row, `{name# +1}` → row 2, always. `series.placeholders()` reproduces the quirk deliberately, because a preview that reads it differently from the burn is worse than no preview. |
| **An offset past the end burns its own syntax** | `core/wordlist.py:597`, `:263-269` | Beyond the last row the placeholder is simply left in place and rendered as text: `{name#+9}` comes out as those nine characters, at cutting power. Below the first row `fetch_value` counts into the row's own header fields. `series.OverrunMutator` takes the places with no row out of the plan. |
| **A text with no geometry makes a project file unreadable** | `extra/hershey.py` writes it; `core/svg_io.py:981` reads it back | A text whose whole content is a placeholder renders nothing, is written as `<path d="">`, and comes back as an `elem point` with `nan` bounds and no `mk` attributes. `nan` is not JSON, so our snapshot answered **500** and the canvas could not be drawn at all — with the shape at fault unreachable. `design.py:_finite()` turns such a box into `null` and flags the element `broken`. |
| **A Dots layer takes only points, silently** | `core/node/op_dots.py:24` | `_allowed_elements` is `("elem point",)` and `add_reference` drops anything else without a word. That is correct, but it means our layer has to say it: `edits.assign` checks afterwards and refuses with a sentence, and a layer holding shapes will not change into Dots at all. |
| **`*N` bridges spread over the perimeter, not the sides** | `fill/fills.py:563-575` | `"*4"` puts the tabs at 12.5/37.5/62.5/87.5 % of the *path length*. On a 100.2×36.4 mm rim the second lands 2.25 mm past a corner, with the edge of a 2 mm tab 1.25 mm from it — the weakest possible bridge in the corner of the tile you wanted to keep. `testgrid._side_middles` computes the four side middles instead. |
| **An `op engrave` never looks at `fill`** | `core/node/op_engrave.py:358+` | Not a bug, but the limit that decides a design: filled squares in an engrave layer come out as outlines, one per square, and no scanner reads that. The board code is therefore a raster layer at a fixed dpi. |
| **`image brightness` never does anything** | `image/imagetools.py:1228` | It reads its factor as `args[1]`, which is the command name, so every call lands in the `except` and prints the usage line. `contrast` and `sharpness` beside it do it correctly. |
| **`path "<d>"` scales the d-string** | `core/elements/` | A `d` in Tats comes out about 725× too large. To place a path in real units, hang a `Geomstr` on `elem_branch` directly. |
| **The grbl mock swallows every other move** | `grbl/mock_connection.py` + `grbl/controller.py` | With `interface = mock` the first move lands and the next snaps the position back to home, strictly alternating; after a few commands nothing moves at all. Usable to see whether a command arrives, not to replay a sequence of moves. |
| **The font list remembers files that are gone** | `extra/hershey.py` | The list is built once and refreshed on request, so a deleted typeface stays in it. Our picker showed the row, fetched the file for a preview and got a 409. `drawing.fonts` drops rows whose absolute path does not exist — only absolute ones, because the engine's own Hershey fonts are listed as bare names. |
| **The engine's Ruida session: two owners of one socket** | `ruida/ruidasession.py`, `ruida/controller.py` | The monitor and the session could both reconnect and read, stale polls queued up, UDP binds were not retried. We carried a 1,276-line patch for it until phase 6 of the own-line plan; now the engine runs **unpatched** and a Ruida never touches this code: `ruida/closed.py` swaps in an inert session at plugin register. Our own `ruida/session.py` keeps the patch's semantics — one worker owns all I/O, explicit disconnect stays disconnected, a Future per write, a NAK resent a bounded number of times, a missing ACK never replayed, a file pinned to one session generation. |
| **Ruida UDP ACKs have no transaction identifier** | the protocol; `api/openkerf_api/ruida/session.py` | A very late duplicate ACK cannot be told from a fresh one. Our session keeps one packet in flight and throws away what is waiting before each new one; offline tests prove ordering and failure handling, not exactly-once execution by a physical controller. The one exception is a stop: it goes out past a packet without an answer after 0.1 s, and once more when it is not confirmed. Measured on the emulator with the status read before it lost: before that the stop never went out (0 of 2). Not yet tried on the KH-5030. The address must be a numeric IPv4 (`ruida/transport.py` refuses a host name): no resolver on the worker that also owns shutdown. |
| **A Ruida jog to the right from X = 0 disappears** | `ruida/driver.py:339-355` (`RuidaDriver.move_rel`, its `confined` clamp) | The clamp computes the new X as `x - dx` where `+dx` is `+X`. Measured on the KH-5030: at (0, 0) a +10 mm X jog became `C9 02` and no move; from (50, 30) the same jog took the panel from 49.9 to 59.9. Y is right. `ruida/encode.confine` repeats the clamp with the sign repaired; the engine's own path still has it. |
| **Every cubic goes looking for scipy** | `core/geomstr.py:6070` (`_cubic_length_via_quad`) | `Geomstr.length` imports `scipy.integrate` per curve and falls back when that fails. We do not install scipy, and Python does not remember a failed import, so every curve costs a search through the disk: 0.1 ms each. `bridges.segment_lengths` computes the engine's fallback (49 chords) for all curves at once. |
| **`find_node` walks the whole tree for one id** | `core/elements/elements.py:4914` | Looking up a selection id by id costs the square of the design. Measured on moving 800 shapes: 966,000 nodes visited, 397 ms of CPU; in one walk (`edits.find_nodes`) 22 ms. Use that for more than one id. |
| **The same SVG gets another burn order each time** | `core/elements/elements.py:3376` (`classify`, `hits`) | Shapes are gathered per layer in a `set()`, so their order in the layer follows memory addresses; importing, duplicating and pasting all go through it. Measured: one file, six processes, equal shapes and equal layers, and four different RD files (290,357 to 290,369 bytes). `burn_order.py` puts what `classify` added back in the order of the drawing, installed from our plugin; after it six of six files are equal. |
| **Stretching an arc makes another circle of it** | `core/geomstr.py:6914` (`Geomstr.transform`), `:3414` (`rect`) | An arc is kept as three points and `transform` moves those three, so stretched in one direction it is a circle again where an ellipse belongs. Measured: a path of 80×70 mm with corners of 22 mm, made 160 mm wide, came out 71.75 mm high and changed shape again after save and open; an SVG with `rx="60"` on 80×50 mm lay 0.53 mm over the edge. `stretching.py` turns arcs into cubics before a stretch, installed from our plugin; after it 70.00 mm. |
| **The box of a curve misses its furthest point** | `core/geomstr.py:5751` (`_cubic_local_extremes`), `:5552` (`_bbox_segment`) | In a nearly symmetric cubic the formula divides one rounding error by another and the top is left out; of some arcs the furthest point is missed too. Resize, position, align and the check on the bed all go by that box. Measured on imported shapes: an arch asked 40 mm high became 40.8, a slot asked 40 mm wide 40.5, a half circle 42.1. `stretching.box_of` computes the box itself; after it each is 40.0. |
| **A turned rounded rectangle gets the wrong box from a file** | `core/svg_io.py:1264` | The SVG reader takes the four sharp corners through the matrix, not the outline. Measured: turned 25°, the box is 2 mm too large on each side and a resize ends up to 6 mm off. Project files hold the box as well, so `commands.py` lets every outline measure itself again on opening. |
| **The length of a nearly straight quad fails** | `core/geomstr.py:5899` | The formula takes the logarithm of 0 or divides by it; one such piece in a line of Bradley Hand answered a stencil with a 500. `bridges.segment_lengths` takes a quad as the cubic it equals and does not use that formula. |
| **The engine's offset cuts a corner and turns inside out** | `core/elements/offset_mk.py` | It cuts a piece off the corner a contour starts in: 0.19 mm on a rectangle 2 mm inwards. Past the middle of a turned rectangle or a ring the outline comes back inside out, and beside an open line it came too near in 257 of 400 cases. It is slow as well: 8 s for 60 ellipses. `offsetting.py` works the outline out itself and checks it before anybody gets it; what it cannot make for certain is refused. |
| **The time of a raster leaves out the turns** | `core/cutcode/cutcode.py:242` (`duration_cut`) | The engine counts the lines and not the head turning round between them. Measured: a filled 20 × 10 mm at 150 mm/s was estimated at 57 s and burned in 77. `commands.turning_seconds` adds 58 ms per line at that speed, worked out as an acceleration of 5200 mm/s² from that one burn; another laser may turn faster or slower. |
| **A photo burns at its own DPI, whatever the layer says** | `core/node/op_image.py:63,405` (`overrule_dpi`, off by default) | The layer's `dpi` is only used when that flag is on, and we never set it. Measured on a photo of 200 lines at 96 dpi under a tested setting of 0.1 mm: the layer said 254 dpi and the plan held 200 lines, where it now holds 529. `photo_dpi.py` writes the layer's number on its photos and on each photo that joins (`joins`); every place that shows or counts a DPI asks `burned_dpi`. |
| **A wobble hides its shape** | `core/node/effect_wobble.py:126,169` (`autohide`) | The engine marks the shape hidden so that only the wobble burns, and that mark is lost or left behind on every road. Measured on 40×20 mm: after save and open the shape burned nothing, a copy was invisible and burned nothing, a tile burned the plain outline too, and the cut layer said "1 shape" and cut nothing. `effects.settle` does not hide: the shape stays visible, leaves its own layer and burns in the layer of the wobble. |
| **Repeating on a grid or a circle burns a plain shape twice** | `core/elements/grid.py:248,380,510` | The originals go through `classify` again together with the copies, and land in a layer of the engine's own beside the one they were in. We put original and copies back in the layers of the original (`test_effect_layers.py` holds it for every way of copying). |

Not the engine's bugs, but worth knowing:

- **`segno.make` returns a Micro QR for a short payload, and no scanner reads it.**
  Measured: `make("OK1:7X4MQB2K", error="m")` gives `M4-Q`, and both OpenCV detectors read
  nothing off a clean render; `make_qr` gives `1-Q` and both read it. Use `make_qr`.
- **Which OpenCV detector you pick matters more than the resolution, on a photograph.**
  On synthetic board photographs (5° rotation, blur, noise, JPEG 85) the plain
  `QRCodeDetector` read 1 of 10 where `QRCodeDetectorAruco().detectAndDecodeMulti` read
  9 of 10. Without the photograph the order reverses, so measure with noise and
  compression or you are measuring a render.

## Safety

This drives a laser. Never start a job to test something; never move the head to see if a
route works. The pre-flight, the estimate and the cut-path window all exist so that a
mistake is found before the material is in the machine, and none of them touch the machine.

## Mac runtime decision — 2026-09-16

User chose native Mac operation and stopped Debian network investigation.
Use the existing Mac KH-5030 profile and library; do not migrate Docker data.
See docs/running-on-mac.md and Start OpenKerf.command. Its `.venv` holds the
unpatched engine at the pinned revision; the Ruida line is OpenKerf's own (see
"Pending hardware validation"). Mac and Docker host must not both be connected to
the KH-5030 (see "One program per Ruida controller").
Do not resume Debian experiments without a new request.
