# Burning: the check, the run, and the machine

Everything that puts light on material lives on the **Burn** tab of the
right-hand panel, and in the transport buttons at the right of the top bar. This
page walks that panel from top to bottom: what the check shows you before
anything moves, how to send the job to a Ruida's own memory instead of burning it
from here, the preview you can play through before pressing anything, what the
two taps that start a job do, what you can see and change while the machine is
burning, and the controls for moving the head when it is not.

## Where burning is operated

Three surfaces, and each keeps the same job all the time.

- **The top bar**, on the right: **Stop**, **Pause** / **Resume** and **Show
  outline** — the machine verbs. They never move, so the stop button is in the same
  place whether something is running or not. **Show outline** sits there and only
  there: the check used to carry a second copy of it and no longer does.
- **The Burn tab** in the right-hand panel: the check before, the progress
  during, and the machine controls under both. **Prepare job** lives here and only
  here, as the one filled button on the tab.
- **The status bar** at the bottom: the head position, your pointer position, how many elements the design holds, how much time is left, whether the machine is on the line, and
  **Connected to OpenKerf** for the separate connection from this page to OpenKerf. The machine connection is named beside the machine in the header. It is the same on every
  tab, so you never have to switch tabs to read the progress or the count.

**Prepare job** does not open a window. It arms the check that was standing
there anyway.

## The check

As long as nothing is in flight, the Burn tab is headed **Prepare** and shows the
preparation in full. You do not have to press anything to see it, and it follows
your drawing: change a shape and the estimate is worked out again about half a
second later.

It reads top to bottom the way you check a job: what it burns on (the material,
and the zero point or print-and-cut alignment when one is set), what is wrong with
it (the warnings, each in a tinted box with an icon), then **Prepare job** with the
time on it, and then what you may want to check first: the machine controls, folded, the
button **Preview** and the layer table. The button row stays put where it fits; should the warnings
ever run past the foot of the panel, it stops at the bottom edge rather than
scrolling away. Explanations that are reasons rather than instructions wait behind
a **Why?** fold, so they do not push the buttons down on a tablet.

![The Burn tab before a burn: the material row, the box "Cutting comes before engraving." with "Sort by burn order", the line about three layers with settings that are not tested, the filled "Prepare job 3:26" with its arrow, the collapsed "Control the machine", the button "Preview", the four layers with their settings and the collapsed "Messages from the machine".](images/12-job-preflight.png)

### Time, material and zero point

**How long it takes** stands on the start button, under the warnings, and nowhere
else: "Prepare job 3:26". After the first press it stands on **Start now** as well. It is the
time of the cut plan itself: the same one the [preview](#what-the-clock-does-and-does-not-promise)
shows and the running job counts against. While OpenKerf works it out, the last known time stays where it is, at the contrast it
always has, with a small ellipsis after it: "Prepare job 3:26…". The button keeps
its width through that, so nothing moves under your cursor, and a screen reader
hears the sentence "Calculating the time…" Hiding the number made the button change
width on every edit, and a second copy of it higher up the panel put the same
minutes on the screen twice, 400 px apart.

**With a series attached** the time on the button is one sheet, and the line under it counts
the afternoon: "This time is for the sheet on the bed. The 3 burns still to go take about
1:14 together." Both numbers come off the same estimate, so the two cannot drift apart,
and the line only appears when there is more than one sheet to go — with one it would say
the same number twice. It also describes the sheet that is coming and not the drawing as
it stands: on the last sheet of a sheetful, the places the list has no rows left for are
already taken out of it. See [Variable text](variable-text.md#the-run).

**Material** shows the material and thickness of the sheet you are burning on, or
*not entered for this sheet*. It is a button: press it to choose the material. The line is always there, because saying nothing
reads as "not needed" — and then you run a birch setting on acrylic.

**Size of the work** is the width and height of everything that burns. That is the number to
hold against your offcut.

**Zero point** only appears when one is set, with its coordinates in
millimetres. A zero point moves your work on the bed, and this is the last screen
before it burns.

**When it goes wrong.** If the estimate is slow the panel says: "Calculating the
time takes a while for a big design. You can start without it." When a design is too big for
the plan to be worked out beforehand, the time comes from the lengths and areas in the
drawing and has a wave in front of it: "~3:26".

### The layer table

One row per layer, with a coloured chip carrying the layer number — the same
number and colour as on the bed and in the Layers tab. Then the four things a
laser cutter checks before putting material in the machine: **mm/s**, **%**,
the passes (**×**) and **Source**.

Source says where those numbers came from, in a few words: *tested*, *not tested*,
*calculated, not tested*, *entered by you*, *starting value, not tested*, or *changed
since the test* when a verified setting, or the passes or the DPI of this layer, are no
longer what was burned on the test grid. That last one counts as unverified, and so do
*other kind of layer*, for a cut setting put on lines, and *other machine*, when you
chose another laser afterwards. If the setting was verified but on different material, it says *other material* or *other thickness* instead — because "tested" above a number
that was measured on something else reassures where it should not.

Where the numbers came from is kept in the project, so it is still there when you open it
again. In a project from another computer it is left out: that library has other settings.

Numbers you typed yourself can be the same as those of a verified setting. That counts as
*tested* only when everything else is the same too: this machine, the material and the
thickness of this sheet, this kind of layer, the passes and, for an area, the DPI. On a
sheet without a material it is *not tested*, whatever the numbers are.

A layer OpenKerf cannot carry out shows *not burned* across the whole row
instead of speed and power. So does a layer you switched off yourself: it is in
the table, with its number and colour, and with those same three words where its
speed and power would be. It used to be left out of the table altogether, which
made a layer full of shapes look like no layer at all.

With the warnings above the start button, a compact confidence note identifies unverified layers: "3 layers have settings that are not tested. Try them on scrap first." Each affected row
keeps its source label.

A layer at **100% power** that is not tested gets a box of its own, by number and name: "Layer 1 · Cut
burns at 100% power, and that is not tested." That is what a new layer starts with. With it come
three ways on: **Choose material**, which gives the layers the values that belong to it,
**Look at the layers**, and **Make a test grid** to find the power your material wants. You can
still start.

When something is cut loose before it is engraved, the same words as on the Layers tab stand
here: "Cutting comes before engraving." followed by "A piece that is cut loose can shift before it is
engraved." **Sort by burn order** puts it right on the spot.

Beside it, the objections, in one amber box: one line per layer, heaviest first, and
when the top one really outweighs the bottom one it carries the badge **Burns
first**.

**When it goes wrong.** OpenKerf cannot burn every layer on every installation. The check says so before you start: "The layer “Logo area” will not burn and its
time is not counted. Make it a line or cut layer."

### With a rotary fitted

A rotary changes the shape of what comes out, so it is said out loud on the one
screen you read before burning. Above the start button: "The rotary is on: a chuck
of 80 mm, Y scaled by 1.036." — or, on rollers, "The rotary is on: 251.3 mm
around, Y scaled by 1.036." And if the work is taller than the object is round, a
second line: "The work is 300 mm tall, but the object is 251.3 mm around. The end
will burn over the beginning."

Everything about setting one up, calibrating it and the order to do it in is on
its own page: [The rotary](rotary.md).

### Work outside the bed

The head cannot get there, so the job does not start. Above the start button stands in a red
box "Outside the bed." followed by, for one shape, "One shape is outside the reach of the machine, which is
500 × 300 mm. Move it or make it smaller.", and **Prepare job** and **Start now** are off.
**Move design to bed** in the same box moves all of it at once, by the shortest way and without
changing the distances between the shapes. Work that is larger than the bed cannot stay together:
then its parts are laid side by side, and a message says so, with **Undo**. When a zero point is what puts the work there, the
box offers to take that away instead. OpenKerf
refuses the job as well, whichever button or program asks for it, and it refuses to send it to
the machine's memory. It counts where the work really lands: with the zero point, or with
the sheet as print and cut measured it. A shape that does not burn may lie beside the bed.

On a sheet that is larger than the bed it is no mistake. The box then says "This sheet is
larger than the bed, so it does not burn in one go." with the button **Burn in tiles?**; see
[Sheets larger than the bed](tiling.md). While the tiles are going, the ordinary start stays off
and each tile starts from its own block at the top of the tab.

### Work the machine leaves out

Two things are said in words, each with the button **Show them**, which selects the shapes on
the bed. Work outside the *bed* is not among these: it stands [above the start
button](#work-outside-the-bed), because it keeps the job from starting.

- "One shape is outside Sheet 1. There is no material there, so it burns into
  the honeycomb or your bench." In an amber box above the start button. You lose the
  workpiece, not the machine.
- "One shape is in no layer that burns, so the machine skips it. It is drawn
  dashed." Grey, under the layers; a statement, not a warning.
- "2 shapes are in a layer that is off (Fine lines), so the machine skips them.
  They are drawn dashed." Grey as well, and a separate sentence because the
  way out of it is another one: the shapes have a layer, the layer has its switch
  off.

### The checklist

Three lines under the heading **Check before you start**: *Lid is closed*,
*Extraction and air assist are on*, *Material lies flat and cannot move*. There
is nothing to tick. A checklist you get used to ticking off protects nobody.

You meet it on the tap that arms the burn. Press **Prepare job** and the button
row grows the three lines, directly above the **Start now** that fires — the
moment between the two taps is the moment you walk round the machine. Cancel, and
the row is the two buttons again.

### Sending the job to the machine

The start button has a second part: a narrower, plain button with a downward arrow,
joined to its right-hand end. It opens a small menu with one line in it, **Send to the
machine**, and that line does the other thing you can do with a job that is ready:
instead of burning it from here, it puts it in the machine's own memory as a file and
leaves it standing there. The arrow itself does nothing to the machine, and the start
button beside it keeps its two taps.

The line opens a window of the same name. At its top it says what will happen, and the same
sentence is the tooltip on the button that does it: "Nothing burns yet. Start the job on the panel of the
machine."

That is the point of it. Once the file is in the machine, nothing has to stay
attached while it burns — no laptop on a stool beside the machine, no cable to
trip over, no sleeping screen halfway through an hour of engraving. You walk to
the machine, pick the file on its panel and press start there.

This is a Ruida thing. On any other machine the line in the menu is greyed out and
its tooltip says why: "This machine cannot keep files in its memory. Only a Ruida can."

> **The app sends. The app does not start.** There is no route in OpenKerf that
> begins a job in the machine's memory, deliberately. Whatever is sent waits until
> a hand on the machine's own panel starts it — which is also why this is one tap
> and starting is [two](#starting-two-taps-never-one). Sending sets nothing in
> motion, so a confirmation in front of it would only teach you to click through
> confirmations.

**Name on the machine.** The field in the window is filled with the name of the
sheet and you can type over it. What the machine keeps of a name is short:
**at most eight characters, capitals, letters and digits only**. The field applies
that rule as you type rather than afterwards, so what stands in the box is exactly
what will stand on the panel. Type `kastje-groot` and the box reads `KASTJEGR`;
`my box` becomes `MYBOX`. Accented letters, punctuation and spaces do not arrive
at all — a character that never appears is one keystroke to notice, where a name
silently changed on the way is not. Under the field stands the rule: "At most eight letters or digits, without spaces." With the
field empty the button is off and says "Type a name first".

Press **Send**, or Enter in the field, and it reads *Sending…* while it goes. When it is done a green line
appears under the field, with the name the machine confirmed rather than the one
that was typed: "{name} is in the machine. Start it on the panel of the machine."
That line goes as soon as the name in the field changes, because it is about one
file under one name. Close the window with **Close** or with Escape; the file
stays where it is.

![The window Send to the machine, with a close cross at the top right. Under the title the line "Nothing burns yet. Start the job on the panel of the machine.", then the field Name on the machine holding SHEET1 and the line "At most eight letters or digits, without spaces." At the bottom right the buttons Cancel and Send.](images/46-job-upload.png)

#### When it will not go

Two things stop it before you can press at all, and the greyed-out line in the menu
says which in its tooltip: **while a job is running or paused** ("Not possible while a
job is running" — the file would go down the same cable the machine is burning
from), and **on a machine that is not a Ruida** ("This machine cannot keep files in its memory. Only a Ruida can"). The same for an empty bed and when OpenKerf
cannot be reached.

One thing you can press and it will still refuse, because the screen cannot see it:
another file of yours is already on its way to the same machine. "A file is already being sent to this machine, so this one was not sent.
Wait until that is done, then try again." Two at once interleave into one file made of two jobs.

While the file goes out, OpenKerf stops asking the machine for its status, so
nothing of its own lands between two packets of the file. A command already on its
way finishes first; nothing is dropped to make room. If the line cannot be had
within two seconds, the request refuses before anything is sent.

Each packet waits for the controller's acknowledgement before the next one goes,
the last one included. An acknowledgement says the controller took the packet, not
that anything burned. A packet that is not acknowledged stops the transfer, and the
sentence says what is then on the panel; OpenKerf never sends that packet a second
time, and never carries on with the rest of the file after reconnecting.

Sending needs a connected machine. A line that is reconnecting by itself — after a
short silence of the controller — is waited for, up to eight seconds; a machine
that is simply not connected is refused at once, because nothing is going to
connect it: "There is no connection to the machine, so the file was not sent. Connect
first." Press **Connect** and send again.

The refusal for a job on the machine is written out as a whole sentence as well — "There is a job on this machine, burning or waiting, so the file was not
sent. Wait until it is done, or stop it." — but you will meet it through the API rather than on this screen,
because the button is already grey by then. It is the same answer, said to whoever
asked. It names the queue as well as the burning, because a job that has been handed
to the machine and not yet begun is about to use that same connection.

The other direction has a sentence too, and you can meet it on any screen: press
anything that talks to the machine while a file is going out — a move arrow, Burn,
Pause — and you get "A file is on its way to the machine, and this would end up in the middle
of it. Wait until the file is there." Stopping is the one exception and stays available throughout:
a stop that first argues about the connection is not a stop. It does spoil the file
that was on its way, so delete that one from the panel before burning it.

One more can only turn up after you have pressed, because nothing on the screen can
see it coming: "One command in this job is 1201 bytes, and the machine takes at most 1000.
It would burn incomplete, so nothing was sent." The job travels in blocks, and a block is never cut through the middle of
a command — so one command longer than a whole block cannot be sent without the
machine quietly keeping the front of it and dropping the rest. On the designs
this app makes the longest command is 16 bytes, so this is a guard rather than a
thing you meet; if you do meet it, the job needs simplifying and nothing was sent.

#### When it stops halfway

The job goes over in blocks, and a machine that stops taking them or stops
answering breaks off the transfer: "The machine stopped taking the file after 3 of
6 blocks." or "The machine stopped answering after 3 of 6 blocks." Behind that
number comes the part you act on, and it is not the number that decides which of
the four you get but what actually went down the line:

- nothing had gone out yet — "Nothing was sent, so there is nothing to clean up.
  Send it again."
- the name went out and no more — "Only the name was sent, nothing of the job. If
  the panel shows an empty file, remove it there." The machine opens the file on
  the name, so there can be an empty one under it.
- part of the job went out — "The file on the panel is incomplete. Remove it
  there before you burn anything."
- all of it went out and only the last acknowledgement did not come back — "The end
  of the file is not confirmed and may be missing. Check the panel; if unsure, send
  it again."

The first two both say "0 of 6 blocks" and ask for opposite things, which is why
they are two sentences and not one.

#### What has been tried on a real machine

On the KH-5030 (a Ruida RDC6442S on the network), with no other program connected
to it: a 20 × 10 mm rectangle under the name `OKTEST` went over in one block of 433
bytes, every packet acknowledged within 0.02 s, the laser did not start, and the
panel listed the file under that name.

Before that the conversation was built and measured against MeerK40t's own Ruida
emulator, where the file arrives byte for byte identical to the job OpenKerf built
for it — minus `SET_FILE_SUM`, which the emulator answers itself instead of keeping:
measured on one build, 5462 bytes sent and 5455 kept. There is no `.rd` file to
compare against; OpenKerf does not export one.

Not tried on the machine yet: a large file of many blocks, and a transfer cut off
halfway by a pulled cable. Until then, the sentences under
[When it stops halfway](#when-it-stops-halfway) are what the emulator showed.

### Nothing to burn

On an empty bed there is no clock, no checklist and no start button — only
**There is nothing to burn** with: "Draw or add something, and put it in a layer
that is on."

## The preview

The layer table says *what* burns. The preview shows what it will look like, *in what
order* it burns, *where the head goes without burning*, and *how the time adds up*. It is a
workspace you look at and compare in, so it opens in a window of its own.

Three ways in, and they are the same window:

- **Preview** above the layer table on the Burn tab — the moment you actually want it, just
  before pressing start.
- The same row in the right-click menu on the empty bed, for while you are still
  drawing.
- **⌥P** (Alt+P on Windows and Linux), from anywhere on the bed.

The drawing takes the left of the window, with **Play** and the scrubber under it. The time,
the distances, the order as a list and the legend stand to the right of it, so that the
numbers and the drawing are in sight together. In a narrow window they stand under it.

All three carry the same explanation: "What burns, in what order, and where the head moves
in between".

![The window Preview. On the left the work, drawn as large as fits: a red square with a smaller red square inside it, a second red square to its right, an engraved bar below them, dashed grey lines running from one to the next, and the numbers 1, 2, 3 and 4, with the 1 on the inner square and the 2 on the one around it. The first two are drawn in solid red, the other two faint; a filled dot sits on the left edge of square 2. Under it a Play button, a scrubber at 0:35 of 1:09, a button Whole bed and the line "The replay runs 3 times faster than the machine." On the right Time 1:09, Burning 1.23 m, Moving 359.7 mm · 5% and Contours 4, the closed fold with the order as a list, the two layers with their speed and power and the closed fold "How exact is this?"](images/29-cutpath.png)

The picture shows the work as large as it goes. **Whole bed** shows it where it lies, with
the way the head travels to it.

### What the picture means

The bed is the plain rectangle, the sheet the dashed one — the same two rectangles
the bed draws, so you can find yourself. Everything else is the job as the
machine has been given it:

- **A contour in its layer colour.** The same colour as on the bed and in the
  Layers tab, so a third scheme does not have to be learned. Faint is still to
  come; solid is already burned at the moment the scrubber is on.
- **An engraved area as what it leaves on the material:** the letters or the photo
  themselves, as a smaller picture of what the machine gets. That is also the one distinction
  that decides whether the head sweeps for six minutes or cuts for six seconds,
  and a filled rectangle looks exactly like a cut-out one otherwise.
- **The numbers are the order.** Numbers rather than arrows: an arrow gives a
  direction, and the question is which one comes *first*. A small shape inside a
  large one should be number 1 — if it is not, the part falls out of the sheet
  before its own edge is cut.
- **The dot is the head.** Solid while it burns, hollow while it travels: two
  signals for one state, because on a busy path a colour alone gets lost.

Numbers that would land on top of each other are folded into one: "'7+3' means
contour 7 and three more that start in the same place. The list below names them
all." And past a certain crowd they are left off altogether: "240 contours are
too many to number in the drawing. Press Play to see the order."

That list is **The order as a list (4 contours)**, folded shut under the figures.
One sentence per contour — "1: Outline, 30 × 30 mm, starts at 65, 65." — with
"walked 3 times" on the end when the layer has passes. It is the only form of the
answer a screen reader can read, and on a crowded drawing it is the readable one
for everybody.

### Travel moves

The dashed grey lines are the head moving with the laser off, from the end of one
contour to the start of the next. The legend calls them "Moving without burning".

They are the reason to open this window at all. Travel costs time and produces
nothing, and the figure to watch is beside the millimetres: **Moving 359.7 mm ·
5%** — the share of the clock spent not burning. A third of the clock spent
travelling is an ordering problem, and no drawing says that as quickly as one
percentage.

The order itself comes from MeerK40t's own optimisation, not from OpenKerf, and
this window does not change it. What it does is let you see it before the machine
does — and what it shows is the job the spooler is handed, step for step and in the
same order, not a separate drawing that resembles it.

### Playing it back

The window opens on the finished work. **Play** starts from the beginning and runs the head
along the path; the scrubber and the clock go with it, and
dragging the scrubber goes anywhere in the job. For a job under twenty seconds the clock shows
tenths. A replay lasts about twenty
seconds however long the job lasts, and the line under it says by how much that is
cheating: "The replay runs 4 times faster than the machine." — or, on a job of
about twenty seconds, "The replay runs at about the speed of the machine."

### What the clock does and does not promise

Four figures under the drawing: **Time**, **Burning** (the length with the laser
on), **Moving** (the length and the percentage) and **Contours**. A length of a metre or more is given in metres.

The order and the movements are exact. The clock is not, and the window says so in
its own words, in a fold headed **How exact is this?**:

> "The order and the movements are exactly what the machine gets. The time is
> calculated; your machine can be slower, for example in corners."

It is the same time as on the start button, and the one a running job counts against.

In an area the head turns at the end of every line, and on a fine one that is a third of
the time. The sum counts those turns. How long one takes comes from a single burn that was
timed on a KH-5030, so on another machine a large area can take longer or shorter. A
corner in a line is not counted.

This window is not free. It builds the whole cut plan, and on a heavy design that is seconds.
The Burn tab has it built as soon as you open it, so it is often ready.

One thing has not been checked against a machine, and it is worth knowing which:
that the head really walks the contours in the order the numbers give. The order
in the window is measured against the cutcode the spooler gets, which is as far as
a computer without a laser can go.

### When it goes wrong

- While it is working: "Making the preview…", and on a big design a second line,
  "This takes a while for a big design. You can already start the job." That is
  not a promise but a design decision: MeerK40t has one cut plan, and a job that
  arrives always wins. Measured at the heaviest design this window accepts: a
  start pressed while it was building answered after two to three and a half
  seconds, and the preview usually still finished on its own.
- When a job does take it: "The preview waits while OpenKerf prepares the job. It
  comes back by itself."
- With nothing that burns: "Nothing will burn, so there is nothing to show."
- Too heavy to walk through beforehand, refused before any work is done: "This
  design is too big to show its path: 8100 segments, and the limit is 8000.",
  followed by "Switch off a layer or spread the work over more sheets to see the
  rest."
- A job with more steps than can be drawn at once still gives its totals: "This
  job has 24000 steps. This window can draw 20000 at most." with "The totals are
  for the whole job: 12:30 and 4.2 m without burning."
- With OpenKerf away: "There is no connection to OpenKerf, so there is no
  preview."
- And if MeerK40t refuses the plan: "The preview cannot be shown. Technical
  message: …"

## Starting: two taps, never one

No single click burns anything.

1. **Prepare job** (with the estimated time in it) arms the check. Nothing
   goes off the screen.
2. The button pair changes to **Cancel** and **Start now**. **Start now** sends
   the job. While it goes it reads *Working…*.

**Start now** is about the work you prepared, and about nothing else. When something
changes on the bed between the two taps — a shape you move, or another project that
somebody opens in a second browser — the pair goes back to **Prepare job** with "The work
on the bed has changed since you pressed Prepare job. Look at it and prepare it again."
The panel shows what is there now. Saving, and giving the project another name, change
nothing about the work and leave it armed.

**Show outline** is in the top bar, armed or not: it sends the head round the
outline of your work with the laser off. That is the last check that the work is on
the material and the clamp is not in the way. With a rotary fitted it means something
else, and the check says so on the line about the rotary, naming where the
button is: "Show outline moves the head sideways and turns the object."

**When it goes wrong.**

- Without an access code nothing can be written. The panel then shows a field, **Access
  code**, with where to find it. A refused access code says **This access code is not
  right**. See [The access code](reference.md#the-access-code).
- A known disconnected machine blocks **Start now**, including a connection lost after preparation. The check says: "The machine is not connected. Switch it on and connect it first."
  An unknown connection state still lets you start, because some lasers connect only then. Failed sends are not promised to restart automatically after reconnection.
- When other work came on the bed a moment before you pressed, and this screen did not show
  it yet: "The work on the bed has changed since you looked at it, so nothing was
  sent. Look at what is there now, then try again." The same goes for
  **Show outline**, a tile, a sheet of a series, and sending the job to the memory of the
  machine.
- With no connection to OpenKerf, the start button is off and its tooltip reads
  "No connection to OpenKerf, so this will not arrive". Wi-Fi that drops does so without a
  word, so a page that has heard nothing for eight seconds counts the connection as lost and
  tries again at once. A running job then reads as last known.
- **Show outline** is off when there is nothing to go around; the top bar's tooltip then
  says "The bed is empty"; during a job it says that, and with
  OpenKerf away, "This needs a connection to OpenKerf".
- The machine itself can refuse the outline: "The outline is 295 × 176 mm and falls outside
  the bed of 500 × 300 mm. The head was not moved. Move the work first."

When the job goes out, one flash crosses the bed with the words **Job started**.
That happens once, and only when something really starts.

**A test grid starts here too.** **Go to the check** in the Test grid window opens this tab
with the check already armed for it: "Test grid #33 is on the bed. Check it and start it
here." When part of the grid lies outside the bed, **Start now** is off, because a grid with
squares missing tells you nothing. Once it has burned, the tab reads "Test grid #33 is burned.
Now choose the best square." with the button **Read the test grid**, which
opens the window at that grid. A grid you stopped does not offer that.

In the layer table a test grid is one row, as on the Layers tab: **Test grid 1**, "16 squares",
and the lowest and highest speed and power of those squares.

## A series: one sheet per press

When a list is attached — one design burned once per row, the keyrings with fifty
names on them — a block appears at the head of the Burn tab, above the check
and everything under it. It is the only place a series is burned from: the Series window sets
the list up, and this is where somebody standing at the machine works it.

Before the first sheet it reads "5 burns are ready. Nothing has been burned yet."
with "The first one engraves Anna." under it and one button, **Start series**.
That button sends nothing anywhere — "Nothing burns yet. You start every burn
yourself."

Once it is going the block is the run: the heading "Burn 3 of 5", what this one
engraves, a bar with "2 of 5 burns done." spelled out under it, and three controls.

- **Burn this one** sends this sheet to the machine and ticks it off.
- **Burned, next one** moves the bed on without burning — "Nothing burns. The
  next one appears on the bed."
- **Stop series** ends the count and keeps the list: "The list stays; OpenKerf
  forgets what has been burned."

**When it goes wrong.** The ordinary **Prepare job** button in the check is off
while a series is going, and so is **Start now** after arming, both with the same
reason on them: "A series is going. Press “Burn this one”, or stop the series."
OpenKerf refuses the same thing whatever sends it, so a second tab or a script
does not get past it either. A drawing that has changed since the
run began turns the block amber and takes the burn button off until you stop and
start again. A tile run and a series refuse each other, in both directions.

Everything else — the list, the placeholder, a sheet that came out wrong, a jig
that burns only once — is on [Variable text](variable-text.md).

## While it runs

The heading changes from GETTING READY to **THE JOB**, and the block at the top
is named after the phase, not after the buttons:

| Phase | What it says under it |
|---|---|
| **In the queue** | "The machine has not taken the job yet. If this lasts longer than a few seconds, check the connection." |
| **Burning** | "Stay with the machine and keep the stop button within reach." |
| **Paused** | "The head stands still. Resume to go on where it stopped." |
| **Done** | "The work is finished. It stays in the queue until you clear it." |

Under the phase: a bar, the percentage in large figures, the step count
("410 / 577 steps"), the pass ("pass 2 of 3") when there is more than one, and
two times — "1:04 elapsed" on the left and "0:15 left" on the right. The same
remaining time is in the status bar on every tab, next to the total.

**Stop** also counts while a job is still being prepared. A large design takes a few
seconds between your press on start and the first movement; press Stop in that time and
nothing burns: "You pressed Stop before the job had started, so it was not started."

You can go on drawing while a job is being prepared, also when that takes a minute. OpenKerf
has copied the drawing by then: the job burns what was there when you pressed **Start now**.

On a Ruida, Stop does not wait for an earlier message that gets no answer: it goes out
after a tenth of a second at most. When the line has just dropped it is tried again at
once, and Stop goes first. When nothing confirms it, it is sent once more; when that is
not confirmed either you read "The machine did not confirm the stop. Press the stop button
on the machine itself." Do that at once.

Directly under the figures, two buttons: **Stop** on the left and, well away from
it on the other side of the row, **Pause**. The distance is on purpose; a bad tap
here costs the workpiece — and stop stands where it stands in the top bar, not on
the spot the filled **Prepare job** had a moment earlier. Both are at least 44
pixels tall on a tablet, and they stand above the phase's own sentence, so on a
1024 by 768 screen the bar, Stop and Pause are on screen without scrolling. Their
keyboard shortcuts are on the buttons themselves, as the second line of their
tooltip: "This key works everywhere in OpenKerf while this window is in front."
(On a Mac, ⌘ + . instead of Ctrl + .) At 1199 px and below the same sentence
stands as a line under the two buttons, because there is no hover to read a
tooltip with.

### On the bed

At a desk the drawing on the bed follows the job. What still has to come is faint, what is
burned is dark, and the line the head is on stands in the accent colour. A line in the corner says what
the picture goes by: "What is dark is burned." when the machine reports its position, and
"What is dark is burned, going by the clock of the job." when it does not. You can go on
drawing meanwhile: once the drawing changes, or another sheet is in front, the bed is an
ordinary drawing again, because what you see is then no longer what burns. It is that from the
start when a zero point, tiles or a series has the machine burn somewhere else. The Burn tab and
the burn screen always follow the job itself.

### When it is done

A message at the top of the bed says how the job ended, on every tab: that it is done or was
stopped, and after how long. It stays until you close it or start the next job. **Show burn
screen** in it shows the work once more.

### The burn screen

![The burn screen on a tablet: on the left the work, dark where it is burned and pale where it still has to be; on the right "Burning", a large percentage with a bar, the time left, and two large buttons, Stop in red and Pause](images/57-burn-screen.png)

On a tablet, of any size, the job takes the whole work area as soon as it begins: the work in large,
the percentage and the time left in figures you can read from the other side of the
machine, and **Stop** and **Pause** at the size of a glove. The top bar stays where it is,
with its own Stop. At a desk it does not open by itself; there the bed itself shows how far the
job is, and the button **Show burn screen** in the Burn tab opens the large one. **Back to the drawing** closes it, and so does Escape; the
job goes on.

Dark is burned and pale is still to come. A Ruida does not say how far a job is, only where
its head stands. OpenKerf looks up that place in the job, and the picture, the percentage and
the time left go by it: "Black is burned. OpenKerf follows the head of the laser for this."
A laser that is slower or faster than the estimate is then still drawn where it is.

That takes some ten seconds of burning, and a head that moves. Until then, and when the head is
nowhere on the path of the job, it goes by the clock, and the screen says so: "Black is burned,
by the clock. The machine does not report how far it is." Then the picture runs ahead or behind
on a laser that is slower or faster. The last bit stays pale until the machine says it is done.
The teal dot is where the machine says its head is.

What it draws is the job itself, in the order in which it burns: the zero point, the tile or
the sheet of a series that is on the machine now. A job of more than 20,000 pieces is not
drawn ("This job is too large to draw here."); the figures and the buttons are there.

When the job is over the screen stays, and says how it ended: **Done**, **Stopped** with
the work as far as it came, or **The job broke off** with the reason. After a test grid the
button to read it stands there as well. A machine does not say that a job was finished, only
that it stands still, also after a stop on its own panel. So **Done** is only said when at
least 80% of the estimated time has passed. Before that the screen says: "OpenKerf did not hear how it ended. Look at the work in the laser."

#### Did it come out well?

When the job had settings in it that were not tested yet on this material, OpenKerf asks about
them, one at a time, on the burn screen and in the line above the bed:

> How did “Cut” come out?

with the speed, the power and the material under it. **Well, keep as tested** keeps them in the
material library as a tested setting, and the layer no longer says "not tested". **Not well** keeps
nothing: "Nothing is kept. A test grid shows which values do work." You can also leave the
question alone. It is only asked when the sheet has a material and a thickness, and after a job
that ran to its end.

![The burn screen on a tablet after a job: "Done", 100%, and under it the question how one layer came out, with its speed, power and material, and two large buttons, Well, keep as tested and Not well](images/59-came-out.png)

An answer after another job has gone out is not kept, because it would be about the wrong work:
"Another job was burned after this one, so this answer was not kept."

### The rest of the panel

**Clear queue (2)** appears as soon as there is anything in the queue — on a machine
that has a queue; a Ruida has none (see below).

**When the machine is not answering.** The job keeps its state when the link to the
controller drops, but then its figures are a memory rather than a report. The block
says so: the phase heading becomes "Last known state: Burning, 42%." in muted ink
instead of the accent, the bar stands still in grey, and where the app knows when it
last heard, a line under the buttons says "The machine last reported 2 minutes ago."
The kerf line on the job in the queue stops moving for the same reason — it means
"the laser is working now", and that is exactly what is not known. **Stop** stays
exactly as available as it was: whether it can be pressed does not depend on this.

**When it goes wrong.**

- Not every machine has a pause. The button is then off with the note "OpenKerf
  cannot pause this machine. Use the button on the machine."
- With OpenKerf unreachable, the stop button loses its red, and its label
  becomes **Stop on the machine**. Its tooltip: "Use the emergency stop on the machine; this
  button cannot stop it".
- A job that is finished but not signed off by MeerK40t sits at 99.8%. The
  panel shows it as full and as **Done**, and the job stays in the queue until you
  clear it.

### On a Ruida

A job on a Ruida goes to the machine as one file, streamed over OpenKerf's own line,
and the controller burns it as it arrives. That changes a few things in the block
above.

- **The bar, the percentage and the time left are an estimate.** The controller
  takes the file in far faster than it burns it — on the KH-5030 a raster of
  12,177 bytes was in within 0.1 s and then burned for 77 s — and it does not say
  how far the job is, so the packets it has acknowledged count for nothing.
  What the bar shows first is the time the burn has run against the time the
  job's own cut plan said it would take, worked out when you press start. The
  clock starts when the file is in, and it stands still while the job is paused,
  so a pause does not eat into the time left. The block says so under the figures:
  "This percentage is an estimate based on time. The machine does not report how
  far it is." After some ten seconds OpenKerf has found the head on the path of the
  job. From then on the bar and the time left go by where the head is and by how fast
  this job really goes: "This percentage is an estimate. OpenKerf follows the head of
  the laser for it." When it loses the head, the clock takes over again at that same
  pace. Tried with a head that was played, not yet on a laser. The times read
  "~0:57 left (estimate)" here and "estimate 1:17" beside it in the status bar. There
  is no step count, because what the line counts is packets.
- **A burn slower than its estimate waits at 99%.** It is not called done until
  the machine says so (next point), and instead of "0:00 left" the time reads
  "taking longer than the estimate of 1:17". The estimate counts the turns at the
  end of each line of an area, with a figure from one burn that was timed: a filled
  20 × 10 mm at 150 mm/s that took the KH-5030 77 s. A machine that brakes and
  pulls up more slowly takes longer than it says.
- **No alarm for a bar that stands still.** The alarm for a job that stops making
  progress watches counts the machine reports; this bar is a clock, and a clock
  waiting at 99% says nothing about the head. How a Ruida job ended — done,
  stopped or failed — comes from the line itself.
- **Pause and Resume work as on any machine**, from the top bar and from the
  block, and the phase reads **Paused** from what the controller reports.
- **No Clear queue.** A Ruida holds one job at a time, on the line and not in a
  queue, so the button is not there; **Stop** is what ends the job. Asking anyway
  is refused with "This machine has no queue: it holds one job at a time. Press Stop to end
  that job."
- **Done means the machine said so.** A job counts as finished when the
  controller reports that it is idle again, not when the last packet went out —
  an acknowledged packet is not yet burned — and it does not linger in the queue
  waiting to be cleared. After a job the KH-5030 drives the head back to 0,0 by
  itself.
- **A job that ends badly says why.** A transfer that breaks off, or a line that
  goes while the machine has the job, ends the job with a sentence saying how many
  packets went and what the machine may have burned; a notification says "The job
  did not finish". The alarm on the screen also says which stop works when OpenKerf's own
  may not arrive: "If the head still moves, press the emergency stop on the machine."
- **A job started on the machine's own panel** shows as **Started on the machine**, with
  "This job was started on the panel of the machine, so OpenKerf does not know how far it is."
  There is no percentage, and moving the head is off until the machine is done.

![The Burn tab during a burn on a Ruida. The block "The job" reads "Burning" beside the job's name, a bar a little under two thirds full, "63%", "1:15 elapsed" and "~0:45 left (estimate)", then the sentence that the percentage is an estimate, a red Stop and, on the other side, Pause. The top bar reads "Busy" under the machine name with a filled red Stop; the status bar at the foot reads 63%, "~0:45 left (estimate)" and "total ~2:00", and on the bed a ring around the head at 0,0 shows the same figure. The job is the documentation server's simulation — 75 s burned of an estimated 120 s — and not a real burn; everything drawn around it is the app's own.](images/53-job-running.png)

A second job cannot start while one is on the machine: "A job is already on this machine, so nothing was sent. Wait until it is
done, or stop it."

Right after connecting to a Ruida, a start or a move waits for the first answer from the
machine, because a job started on its panel may be running. Without an answer in 1.5 s
nothing goes out: "The machine has not said yet what it is doing, so nothing was sent. Wait a moment, then try again."
**Stop** never waits.

#### What Stop does on a Ruida

Measured on the KH-5030: **Stop ends a running job.** Burning a 40 × 40 mm square,
a stop pressed 1.55 s in was acknowledged in 6 ms; the first side was whole, the
second just begun, and then the head went to 0,0. The rest of the file is not sent.
**Pause** and **Resume** in the middle of a 20 × 20 mm square left no dark spot and
no visible gap.

**Stop does not stop the head on a plain move.** A move, **Show outline**, a saved position
or **Home** that is already under way runs on to its end: a move to (200, 100) mm
with Stop pressed 0.3 s in arrived at (200, 100) all the same. Stop does keep
anything not yet sent from going, but for a head that is moving, the stop button on
the machine is the stop.

When the machine does not confirm a stop, the screen says so rather than assuming
it: "The machine did not confirm the stop. Press the stop button on the machine
itself."

### Adjusting while it burns

Some machines can be turned up or down mid-job. When yours can, **Adjust during
the job** appears with a row for **Power** and one for **Speed**, each reading
*same as the layer* until you touch it, then +10%, −1% and so on. Buttons:
−10%, −1%, +1%, +10% and **Reset**.

Behind **Why?** under it: "This only changes the running job. The layer keeps its own
setting."

**When it goes wrong.** Most machines cannot do this, and the
block is simply absent. Asking anyway is refused with: "The speed and power of this machine cannot be changed during a job. Stop the job, change
the layer and start again."

## The queue

Below the job block, **Queue** — but only when there is something to say. Each job
waiting shows its name, its state as a badge (**In the queue**, **Busy**,
**Paused**, **Done**; a paused job's card is tinted amber with the badge in the same
tone) and **Total** — how long it will take. The bar, the percentage, the step
count, **Elapsed** and **Passes** appear when it starts running: five figures about
not having started read as a job that is stuck. Above the list: "2 more jobs after
this one, in this order."

Three kinds of emptiness get three different sentences, because they do not mean
the same thing:

- "Without a connection OpenKerf cannot see the queue. This is the last state it
  knew."
- "This machine does not report a queue. You can start, but you will not see the
  progress."
- Nothing at all — then the block is not there.

At the bottom of the tab, collapsed, sits **Messages from the machine** with the
number of them beside its title, and shut it says nothing else. Open it and it
lists what MeerK40t reported — not the signs that your drawing changed, which come
with every edit — or, with nothing to list, "No messages yet." and
"Technical messages. You only need them to find a fault."

## Operate machine

![The machine section open in an isolated UI test: move controls followed by collapsed position, zero point and print-and-cut groups.](images/49-machine-controls.png)

Under the start button, and during a job under the progress, stands **Control the machine**, collapsed. Open it when positioning the head or
setting up the work. It closes when a job begins and stays closed when the job ends, with
*not during a job* shown beside its title while work is in flight. Opening the section does
not issue a machine command.

Inside, the move pad, the step size and **Move the head to** are immediately available.
**Saved positions**, **Zero point of the work**, **Print and cut** and, where supported, speed/power
adjustments each have their own fold. Open the group you need. A set zero point or
print-and-cut setup opens its group and remains identified in the summary when you
collapse it. The Burn tab is slightly wider on desktop to give warnings and values
more space; job warnings and the start checklist remain outside these setup folds. A
set zero point or print-and-cut alignment is a tinted group with its value as a badge
in the summary line. Active speed or power corrections are shown above the job, even
while machine controls are closed.

**Move** is an inverted T of arrows, laid out like the arrow keys on a keyboard,
with **Home** beside it. On a machine with a Z axis there are two more buttons in
the same pad, **Z ↑** and **Z ↓**, for focusing. Every button follows the **Step
size** below the pad: 0.1 mm, 1 mm, 10 mm or 50 mm.

On a Ruida a move goes out over OpenKerf's own line and the machine's panel agrees
with the screen to the tenth of a millimetre (measured: a move to 50, 30 mm reads
49.9 / 29.9 on the panel). Two things to know there. The Stop button does not halt
a move that is under way — see [What Stop does on a Ruida](#what-stop-does-on-a-ruida);
keep a hand near the machine's own stop when you move the head. And **Z ↑** and
**Z ↓** send the controller's focus command, which carries no distance: what a
given controller does with it has not been measured yet, so try it the first time
with nothing in the bed.

**Unlock** releases the motors so you can push the head by hand, and **Hold motors**
takes them back — the pair, so laying material down by hand does not end in homing
the machine to make it hold again. Both are only there when the machine reports it
can do them; hovering says what each one does.

### Homing with a rotary in the bed

A chuck stands in the bed exactly where the gantry wants to go, so homing with one
fitted drives the head into it. While the rotary is switched on, **Home** does not
move anything: it opens the question **Home with the rotary in place?** with "The
head moves across the bed and can hit the rotary. Go on only if its way is free."
The buttons say what they do — **Home, bed is clear** and **Do not home** — rather
than OK and Cancel.

The refusal is in the machine and not only in this window, because a second tab, a
phone or a script comes straight past a greyed-out button: "The rotary is switched on, and homing drives the head into it. Take the
rotary out first, or confirm that the way is clear."

Moving in Y is deliberately *not* refused — that turns the workpiece, which is
awkward at worst. See [The rotary](rotary.md#what-changes-on-the-machine).

**Move the head to** is for going somewhere rather than in a direction. It has two buttons
side by side, each with its own coordinates under it, because they are two different places:
**Corner of the bed** is 0, 0 of the bed, and **Zero point** is the zero point of your work.
With no zero point set that button is off and *not set* stands under it.

**Saved positions** holds the places this machine remembers, each as a chip with its name and
its coordinates — move to the corner of your jig once, press **Save this position**, type a
name, and it is there next session. The × on a chip forgets it.

**Zero point of the work** is the other half of that. **Set zero point here** records
where the head is now as 0,0 for your drawing: "What you draw at 0,0 burns here. The
sheet moves along." When one is set, **Zero point** under **Move the head to** goes there and **Remove zero point**
puts it back to the machine's own zero. With none set the line reads **Off**, and the
opened block says what that means: "The work burns where you drew it." Print and cut
says its own **Off** the same way: "Cuts along an existing print. Select two marks that
are also on your material."

### Print and cut

**Print and cut** is the zero point's bigger brother, and it sits right under it. A
zero point can shift the work; it cannot turn it. Material that comes in printed —
a sheet of stickers, a printed label, a sheet somebody else engraved — lies where it
lies: a couple of millimetres off *and* a fraction of a degree askew, and at kerf
scale both matter. Two points can measure that, and one cannot.

It works in three steps.

1. **Point out the marks.** Select on the bed the two shapes in your drawing that
   are also on the material — the printed crosses, two drilled holes, an engraved
   corner — and press **Use the selected shapes**. Exactly two: with one there is no
   angle, and with three there is no agreement. The button stays dead with anything
   else selected and says why: "Select exactly two shapes on the bed first". On a
   desk that reason is the button's tooltip; at 1199 px and below, where a touch
   screen cannot hover, it stands under the button as a line.
2. **Drive to them.** Move the head over the first mark and press **Mark 1 is here**;
   then over the second and **Mark 2 is here**. After the first, the line reads "One
   mark is measured. Move the head over the other one and press its button." Doing
   one over is the ordinary correction — the buttons then read **Measure mark 1
   again** — and the answer is recomputed from both.
3. **Burn.** With both points in, the block reads back what was measured: how far
   mark 1 moved — `2.5, 1.2 mm` — and "Mark 1 lies this far off. The sheet is turned
   0.3°." It shows the movement of mark 1 rather
   than the internal offset because that is a number you can check with a ruler.

![The Burn tab with Control the machine open. Under the closed Zero point of the work stands the block Print and cut, open, with "2.5, 1.2 mm · 0.3°" on its heading, then "Mark 1 lies this far off. The sheet is turned 0.3°.", a closed fold Why? and the buttons Measure mark 1 again, Measure mark 2 again and Remove alignment. At the top of the tab the same numbers stand beside "Print and cut".](images/34-printcut.png)

While an alignment is on, the zero point stays out of it — the **Why?** under the
measurement says so: "The job follows the marks. The zero point is not used while
this is on." Nothing happens to your drawing — it stays where you drew it, on
screen and in the file. The pose is applied once while the job is being planned, in
exactly the same place as the zero point and the rotary correction.

**Remove alignment** puts it back to an ordinary job. It also lapses by itself in the
two cases where it has quietly stopped being true, and says which: one of the two
marks is no longer in the drawing, or you have switched machine — a pose is a pair of
machine coordinates, and on another bed it is a shift into nowhere. It is never
written to disk either, because a pose says where a sheet lies *now*.

Two refusals, and both mean *one of these is not the mark I think it is*:

- The distance between the two points must match the distance between the two shapes,
  within 2 mm. "The distance between the two points differs 6.0 mm from the drawing, so
  one of them is not the right mark. Drive to both again." Scale is checked
  and never adopted: adopt it and one slip of the aim stretches the whole job.
- More than 3° out is refused: "The sheet would lie 5.1° askew, so the marks were
  probably swapped. Lay the sheet straight and drive to both marks again."

Marks closer together than 10 mm are refused when you point them out, for the same
reason in reverse: a millimetre of aiming error over 10 mm is already several
degrees. Pick two marks as far apart as the sheet allows.

This is the same measurement a tile of a large job uses, where the sheet has to go
back in the machine between tiles — see [Bigger than the bed](tiling.md).

It also goes with a series. A series changes what a text says and moves nothing on
the bed, so a measured pose applies to every sheet of it exactly as it does to any
other job — unlike a tile run, which keeps a count of its own and is refused while
a series is going. See [Variable text](variable-text.md#a-series-with-print-and-cut-and-not-with-tiles).

**When it goes wrong.**

- Everything here is off during a job, also while it is paused and also when it was
  started at the panel of the machine, with the tooltip "Not possible while a job
  is running". The machine refuses it too, whatever sends the command: "A job is running, and moving the head now would ruin it. Stop the job first."
- With no connection: "No connection to OpenKerf, so the head will not move".
- A machine that reports no position cannot save a spot or a zero point: "This
  machine does not report its position, so you cannot save it" and "This machine
  does not report its position, so you cannot set this".
- A zero point off the bed is refused: "The point 520, 40 mm lies outside the bed
  of 500 × 300 mm. Choose a zero point on the bed."
- More than twelve saved positions: "There are already 12 saved positions.
  Remove one first."
- A Z axis in the machine profile that the machine cannot drive says so: "OpenKerf
  cannot move the head of this machine up or down. Set the focus by hand."
- Autofocus is not started from here: "Start autofocus on the machine itself."
- Focus steps are capped: "More than 100 mm at once is too far for the focus. Use
  smaller steps."
- Print and cut needs a machine that says where its head is: "This machine does
  not report where its head is".

## Connect and disconnect

The status bar reports the controller connection independently of the local job:

- **Machine unknown** — the page cannot reach OpenKerf.
- **Machine not connected** — OpenKerf is reachable but the controller is not confirmed connected.
- **Connection unknown** — the machine does not report its connection.
- **Connected to the laser** — the machine reports a confirmed connection.
- **Connected, but not alone** — a Ruida that answers, while another program seems
  to be talking to it as well; see below.

Connection loss is shown immediately in the next status snapshot, even with a running
or paused job. There is no eight-second green grace period. The job's progress and
pause/stop controls remain separate; a local spooler entry is not proof of a working
connection. Head coordinates are marked as last seen while the connection is unconfirmed.

**Connect** opens the line to the machine. **Disconnect** closes it, and it stays
closed until you press **Connect** again. It asks first: "It can change while
disconnected, so check it before you connect again." During a job it adds that you can then
only stop the machine with its own button. Stop and inspect the machine itself if you cannot confirm its state
through the connection.

**On a Ruida.** When OpenKerf starts and the active machine is a Ruida with an
address, it tries to connect **once**, in the background. It does not try again: if
the laser was off at that moment, the bar says the machine is not connected, and
it stays that way until you switch the laser on and press **Connect**. Pressing it
waits a few seconds for the controller's first answer; if none comes, the attempt
is given up and the reason names the address that stayed silent. Once connected,
a controller that goes quiet for a moment is reconnected by itself, but never
after you disconnected on purpose.

Only one program can talk to a Ruida at a time. If another OpenKerf, LightBurn or
MeerK40t is connected to the same controller, the two lose each other's answers.
OpenKerf notices that the controller acknowledges its status questions but leaves too
many of them unanswered — 5 or more of the last 20 — and the status bar then reads
**Connected, but not alone** instead of **Connected to the laser**, with a band just
above it: "Another program seems to use this laser". Close the other program; the
warning clears by itself a few seconds later, once 1 or fewer of the last 20 go
unanswered. Questions the controller does not acknowledge at all, as while it homes, do
not count. See [Running in Docker](running-in-docker.md#one-program-per-controller).

![The work area with the warning band in a strip of its own under the bed and its colour strip, just above the status bar, the bed having moved up to make room for it: "Another program seems to use this laser", then the count, 6 of the last 20 status questions without an answer, with the advice to close the other program, and a line about how long the controller took to respond. In the status bar, in amber, "Connected, but not alone". The lost answers come from the documentation server's emulator, which drops two of every five, as a KH-5030 did with a second program on it.](images/54-second-client.png)

**When it goes wrong.**

- Some lasers open their own connection and have no button: "This machine has no
  separate connection to open or close: that happens by itself when work goes to it."
- A Ruida that does not answer: "The connection to the Ruida failed. Is the machine on, and is the address
  in the machine settings right?" — or the same
  opening followed by the reason, such as the address that stayed silent or an
  address that is not a numeric IP. The address goes in the machine's settings as
  digits, `192.168.0.4`; a Ruida is always reached over the network, so there is no
  interface to choose.
- On any other laser a failed attempt reports what MeerK40t said, or, when it
  says nothing: "The connection to the machine did not change as asked. Is the machine on,
  and is the address in the machine settings right?" The connection has
  not been confirmed.
- On the far right of the status bar, **Connected to OpenKerf** or **No connection to
  OpenKerf** — the line between this page and OpenKerf, which can break on its own.
- If OpenKerf restarts while the page is open: "OpenKerf has restarted" and "This page
  still shows the design from before. Reload to see what is open now.", with a **Reload**
  button. OpenKerf has opened your project again, up to the last time it was saved.