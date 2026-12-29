# Getting started

This page walks the road from a fresh installation to the first burn: telling
OpenKerf which laser stands in your workshop, saying what is lying on the bed,
getting a drawing onto it, giving that drawing a speed and a power, and checking
the last screen before the head moves.

Read it in order. Every step here is one you actually have to walk; nothing is
skipped and nothing is out of sequence. It ends with what to do when the machine
is not answering, because on the first day that is the most likely thing to
happen.

## First start

A fresh installation has no machine yet, and OpenKerf says so before it shows you
anything else. While it is still asking the server what exists, a single line
appears: "Just checking which machine is there…".

Then the welcome card:

![The welcome card in the middle of an empty window, headed "No machine has been set up yet.", with the four numbered steps Kind, Model, Name and Work area, the teal button "Set up a machine", the line reading After that: Design → Show frame → Cut, and a text link "Look around without a machine".](images/01-welcome.png)

The heading is "No machine has been set up yet." and the lead explains why this
comes first: "Without a machine the canvas does not know how big your bed is.
Four steps, about a minute — and everything can still be changed later."

Under it are the four things the wizard will ask — **Kind**, **Model**, **Name**
and **Work area** — so you know how far it goes before you start.

There are two ways on. **Set up a machine** goes to the first question. **Look
around without a machine** opens the work area anyway, with the warning printed
beside it: "Drawing works, burning does not — the bed sizes and the status are
then those of a default device the engine invents itself." Looking around lasts
for that session only; the next start asks again.

## Setting up the machine

The wizard has five screens and a step bar that counts them ("Step 4 of 5" in the
picture below). Each screen is its own address, so the back button, a bookmark and
a refresh all do what you expect.

**Kind.** "What kind of machine is it?" Four kinds, in workshop language rather
than board names: "CO2 with Ruida or Newly" ("Large cabinet, glass tube, water
cooling, usually a Z axis. K50/K60 and up."), "K40 CO2", "Diode on GRBL" and
"Galvo — fibre or UV". Each carries a one-line description of what it looks like.

![The wizard's first screen, "What kind of machine is it?", with a "Search for machines" button above four cards for the machine kinds, each with a short description.](images/02-setup-kind.png)

If the laser is switched on and attached, you do not have to know the answer.
**Search for machines** looks over USB, serial and the network; while it runs it
counts ("Searching… 8s") and explains that "USB and serial ports are checked in a
moment; the network costs a few seconds, because every address in your subnet gets
one question." Nothing is created by looking: "Searching only looks. Nothing is
created and no command goes to a machine until you press add below."

What it finds is labelled with how sure it is — **Answered** ("This device
answered by itself."), **Probably** ("Recognised by the control chip, but the
device said nothing back.") or **Guess** ("This chip sits on more than one kind of
machine. Check the model yourself.") — each with an **Add this one** button.

A Ruida is only ever found on the network: OpenKerf talks to a Ruida over the
network and not over USB, so one on a USB cable is not offered, and is not
supported.

> **When nothing is found.** The screen says "Nothing found" and then "Is the
> machine on and the cable in? Otherwise pick it below yourself — that works just
> as well." Picking the kind by hand is not a fallback; it is the same road.

**Model.** "Which model?" — the list comes straight from the engine ("This list
comes from MeerK40t itself.") and shows only the models that go with the kind you
chose. There is a search field, "Search by brand or type…", and a way out if your
machine is not there: **Show all models**.

**Name.** "Give the machine a name". When the model is known the lead names it —
"This is how you recognise it in the top bar: “K50/K60-CO2-Laser
(Ruida-Controller)”." — and otherwise it is the short form, "This is how you
recognise it in the top bar." Anything you will recognise at a glance will do; the
name in the pictures here is KH-5030 (they come from an emulated Ruida, which the top bar calls "KH-5030 (emulated)"; see [How to update these pages](README.md#how-to-update-these-pages)). The buttons are **Back** and **Create**.

OpenKerf catches a name that is already taken before the machine is made. The
picture below is that moment: under the field it says "There is already a machine
called “KH-5030”. In the top bar they cannot be told apart.", with a link beside
it that offers a name that is free — **Make it “KH-5030 (2)”**.

![The wizard's naming screen: the heading "Give the machine a name", the lead naming the model, a text field holding KH-5030, and under it the warning "There is already a machine called “KH-5030”. In the top bar they cannot be told apart." with the link "Make it “KH-5030 (2)”". At the bottom the buttons "Back" and "Create".](images/03-setup-name.png)

**Set up.** The work area. "How big is the bed?" with the warning that matters
most on this screen: "Measure the usable physical bed and enter its width and height." Width and height in millimetres, and a preview of the
bed beside the fields.

![The wizard's fourth screen, "How big is the bed?", with Width (mm) 500 and Height (mm) 300 and a drop-down "Where is 0,0?" set to "As the machine says itself"; under it the fieldset "The laser itself" with Kind of laser set to "CO2 with a glass tube", Tube power 80 W, the tick box "I am not sure how powerful my tube is" and Lens 50.8 mm; then "What does this machine have?" with the boxes for a Z axis and Autofocus, a collapsed section "More of this machine", and the buttons "Skip" and "Save and finish".](images/04-setup-settings.png)

Then "Where is 0,0?" — the choices are "As the machine says itself", "Top left",
"Top right", "Bottom left", "Bottom right" and "Centre", with the explanation "The
corner the head goes to when you send it home. If you do not know, leave what the
machine says itself."

Then **The laser itself**, which is two facts about the machine that are nowhere in the
engine and that OpenKerf cannot work out for you:

> What kind of light this machine makes, and how much of it. OpenKerf needs both before it can tell which presets other people have measured would suit your laser.

**Kind of laser** arrives filled in — worked out from the model you picked a screen ago —
with the six answers "CO2 with a glass tube", "CO2 with an RF metal tube", "Diode",
"Fibre", "UV" and "I do not know". How far to trust the prefill is behind the fold
**Glass tube or RF?**:

> Check the machine specifications for a glass CO₂ tube or an RF metal tube. The model alone may not distinguish them; choose unknown if you are unsure.

**Tube power** in watts is the one nobody else can know. Why it matters waits behind
**Why?** under the tick box below the field:

> The number on the tube or on the invoice. It decides which settings can be a starting point for this laser: the same percentage on twice the power chars and burns through.

If you do not know it, say so. The tick box **I am not sure how powerful my tube is**
is a real answer, not a way of skipping the question, and it says what it costs:
"Then OpenKerf matches on the kind of laser alone, and says so on every preset it offers
you." Below 1 W or above 1000 the field is refused: *A tube power between {min} and {max} watt,
please.* **Lens** in mm is optional.

These two are what decide whether a preset somebody else measured can be a starting
point for your laser — see [The material
library](library.md#starting-points-from-the-shared-catalogue). You can fill them in later
in the material library, under the machine profile you are working on, but this is the
cheapest moment.

Then "What does this machine have?" with two boxes: "A Z axis (height-adjustable
bed or head)" and "Autofocus". Below that a folded section, "More of this
machine", holds the engine's own fields; you only need those for a mirrored or
rotated machine, or to calibrate one. **X Scale Factor** and **Y Scale Factor** are
the calibration. Each multiplies every X (or Y) on its way to the machine, so burn
lines a known distance apart along the axis, measure centre to centre, and set the
factor to what you asked for divided by what you measured. Measured on the KH-5030:
lines 240 mm apart came out 242 mm apart on both axes, so both factors went to
240 / 242 = 0.9917, after which the same lines measured 240 mm. Leave them at 1 until
a measurement says otherwise, and set them in one place only: a controller whose own
step length is corrected as well would be corrected twice. For
a Ruida the connection is only its **Address**: it is always reached over the
network, so there is no interface to choose. **Skip** and **Save and finish** both go on.

For a Ruida that is the machine in use, this screen ends with one more section, **What
the controller says**: press **Read from the controller** and it shows what the Ruida
itself holds — its model, the range of each axis, its speeds, the laser's limits, its
counters — and **Make a backup** saves all of it as a file. It only reads, and reads only
when you press; what each value means and which units are not yet measured is on [On the
machine](controller.md#what-the-controller-says).

**Done.** The last screen says "<machine> is ready." and then the sentence worth
following literally: "Do the first job with the lid open and without a workpiece —
then you see whether the head moves as you expect without anything being able to
burn."

When the line to the laser is opened depends on the machine. A Ruida is not connected
by a job: OpenKerf tries once when it starts, and otherwise when you press **Connect**
(see [Burning](job.md#connect-and-disconnect)), and a job on a Ruida that is not
connected is refused rather than connecting it. Other lasers open their line when
work first goes to them.

If the sheet you have does not match the new bed, it asks "Does your sheet come
along to this bed?" with **Leave it** or **Set the sheet to the bed size**. Why the two
may rightly differ — a sheet is the piece of material you put in, not the bed itself —
is behind **Why?**.

**And an offer, on the same screen.** A machine that has just been created has no settings,
so the last step says so and offers to fetch some that would suit it:

> This machine has no settings yet.

with the machine's name, the kind of laser and the tube power read back, a count of what
your library holds for it, and a **Show what would suit this laser** button. Nothing goes to
the network until you press it. **Not now** puts the offer away for good on this machine.

The same card is at the top of the material library, and the whole of it — what the
catalogue is, what the tags on a row mean, how the credit travels and how to take an import
back — is on [The material
library](library.md#starting-points-from-the-shared-catalogue). It is worth two minutes
here: the second step of the list below this one is giving your drawing a speed and a power,
and this is where those can come from if you have not burned a board yet.

Out of the wizard: **Another machine** or **To the work area**.

## Your sheet and its material

The work area opens with an empty bed, drawn to scale, with rulers in millimetres
along the top and the left, and its size printed in the corner ("bed 500 × 300
mm"). In the middle it says "Empty bed" and, under that, "Open a project, add a design, or
pick a shape on the left and click the bed.", with the two buttons **Open…** and
**Add a design…**.

![The empty work area: the tool rail on the left, the action bar and the sheet bar above the canvas, the bed drawn with millimetre rulers, and the words "Empty bed" in the middle with the buttons Open… and Add a design….](images/05-canvas-empty.png)

A **sheet** is the plate you put in the machine, and a project can hold several. The
bar above the canvas has one tab per sheet with its name and its size; the **+**
adds another.

![The sheet bar above the canvas with three tabs — "Sheet 1 500×300", "Lid 300×200" and "Offcut 180×120" — and a plus button.](images/21-sheets.png)

Clicking the tab you are already on opens its fields: **Name**, **Width** and
**Height**, in millimetres, plus a row showing the material. Set the width and height to the
piece of material actually lying on the bed, not to the bed — that is what the
shapes-outside-the-sheet warnings are measured against.

Sheets in full — the editor, moving work between them, what happens when you
remove one — are in [The bed](canvas.md#sheets).

The material is chosen once, in the top bar. The chip beside the machine name
reads **Choose material** while nothing is filled in; clicking it opens the window
"Material of this sheet". It states what it applies to — "Applies to {sheet} —
{size}. Every sheet keeps its own material, so thin and thick can be in one
project." — and takes a material and a thickness in millimetres.

Fill it in. Without it, "Without a material the library shows everything and the
preflight cannot see whether a preset belongs to this sheet." If the library has
nothing for that material yet it says so: "No presets in the library for this
material yet. A test grid is the shortest way there."

## Getting a design onto the bed

Two roads, and they can be mixed on one sheet.

**Draw it.** The tool rail on the left holds **Select**, **Nodes**, **Rectangle**,
**Circle**, **Line**, **Pen**, **Text** and **Measure**, one active at a time.
Pick a tool and click the bed. With **Select** you click a shape to select it,
drag a box to grab several (left to right takes what lies inside it, right to left
what it touches), drag the selection to move, its corners to scale, the handle
to rotate; the arrow keys move 0.1 mm, and 1 mm with shift held.

![The bed with a divided red rectangle, a red circle, two yellow squares, a green QR block and orange lettering, each carrying its layer number, and the colour strip along the bottom reading "Colour for new work".](images/06-canvas-drawn.png)

> **When a tool is greyed out.** Every tool except Select needs write access, and
> the tooltip then reads "{label} — requires a token". The token is filled in on
> the Job tab of the right-hand panel, under "Token for write actions"; the engine
> prints it in its own window when the API starts.

**Add a file.** **Add a design…**, on the empty bed and in the project menu, reads a
file into the sheet you are working on: SVG, DXF, RD, EGV, G-code, LBRN, EZD, XCS and the common image
formats. The top bar keeps the machine's verbs; what you do with files lives in
the project menu.

That **adds**. It does not empty the bed, and nothing you already drew is
thrown away — a sheet is a plate, and a plate holds more than one part. What
arrived is selected straight away so you can drag it into place, and the panel
says how much came in: "4 shapes imported and selected — drag them into place."
Every imported shape goes into one layer: into the layer of its colour you already
have, if there is one — a filled shape into your area layer, a red outline into your
red cut layer — and into a new layer only for a colour no layer has yet.
A group in the file that only gives its shapes a colour, or an Inkscape layer, is not
kept, so each shape can be picked on its own; a group that makes up one part stays a group.

![The bed just after an import: four black shapes selected inside a dashed selection box marked 150.0 × 90.0 mm, with the right-hand panel showing W 150.0, H 90.0, X 5.0, Y 5.0 and the note "4 shapes imported and selected — drag them into place."](images/22-import.png)

**Open…** is the other thing entirely: it puts away the project you are in and opens
another — design, sheets and material together.

### Your work is saved by itself

The first thing you draw or add makes a project, and from then on it saves itself: two
seconds after your last change, and at least every ten seconds while you keep working.
Beside its name in the top bar stands **Saving…** or **Saved**. After a restart, or a
power cut, OpenKerf opens the same project on the same sheet. What you did in the last
ten seconds before a power cut can be gone; everything before that is there.

A large photo makes that slower: with one of 4000 × 3000 pixels the project is a file of
13 MB, and saving it took 1.8 seconds. You can go on working during that time.

A project that starts with a file gets the name of that file; otherwise it is called
**Untitled**. Press the name in the top bar to change it. **Save** (⌘S) saves at once and
keeps this moment as a previous version; the word **Saved** lights up for two seconds, so
you see that it worked. On a project without a name it asks for one first: "Give this project a name. After that it saves by itself."

![The top bar with the name Kastje, the word Saved and an arrow, and its menu open underneath: New, Open…, Save, Save a copy…, Previous versions…, a line, Add a design… and Export.](images/48-topbar-project.png)

> **When it says "Not saved".** The project could not be written, for example because the
> disk is full. A notice under the top bar gives the reason, with **Try again**. OpenKerf
> keeps trying by itself. Only then does it ask before **New**, before opening another project
> and before you close the browser tab, because only then something can be lost. **Try
> again** in that question saves and then goes on with what you asked for; when it does not
> work it says "Saving still fails." and you choose again.

On a window narrower than 880 px a small mark stands for the word: a check when it is saved,
three dots while it saves, a red exclamation mark when it is not. The name stands beside it
when there is room.

**Open…** (⌘O) shows every project with a picture, the last one you worked on first.
Press one to open it. Behind ⋯ are **Rename**, **Duplicate**, **Download** and
**Delete**. After deleting: "“{name}” is deleted. You can undo that until you close this window."
**From this computer…** opens a project file you downloaded earlier, or makes a new
project from an SVG, DXF or image. From twelve projects on there is a search field; Escape
empties it first, and then closes the window.

![The Open window with a card per project: a picture of the drawing, the name and when it was saved. One card carries the badge Open now.](images/47-projects.png)

**Save a copy…** (⇧⌘S) asks a name and goes on in the copy: "You go on in the copy.
“{name}” stays as it is now."

With OpenKerf open in two browsers you work on one bed. A change that was on its way while
the other browser opened something else is not made, and you read that: "Other work came on
the bed while this change was on its way, so it was not made. Do it again if you still want
it."

### Going back to a previous version

**Previous versions…** lists earlier moments of the project, each with a picture.
**Go back to this version** puts it on the bed; what you had is kept as a version too, so
you can undo it in the same window. A notice above the bed says which version it is, until
you close it or open something else. **Open as a copy** leaves the project alone and makes
a new one.

A version is kept before your first change after opening, at most every ten minutes while
you work, each time you press **Save**, before the project becomes empty and before you go
back. The twenty newest stay, and the last one of each day for two weeks. Together the
versions of all projects take 500 MB at most; then the oldest go first.

![The Previous versions window: a row per version with a small picture, the date and time, and the buttons Open as a copy and Go back to this version.](images/55-versions.png)

### Taking work to another place

**Export → OpenKerf project** downloads the whole project as one file, for another
computer or as a copy of your own: "Design, sheets, materials and machine profiles in one
file." There, open it with **Open… → From this computer…**. **Export → This sheet as SVG**
is one sheet as a drawing for another program, without layers, material or machine.

## Giving the shapes a layer

A shape on the bed does not burn until it sits in a layer. The **Layers** tab of
the right-hand panel says it plainly when there are none: "Nothing burns until you
add a layer."

![The Layers tab with four layers in a table — Logo area, Fine lines, Caption and Outline — and at the bottom the edit area of Outline, the one that is chosen: its name, the four kinds Cut, Lines, Area and Dots, and the fields Speed, Power and Passes.](images/10-layer-detail.png)

**Add layer** offers the four kinds: **Cut**, **Engrave lines**, **Engrave area** and
**Dots**. Each layer is a row with its speed in mm/s, its power in per cent, its
number of passes and a switch. Press a row and its settings stand at the bottom of
the panel; press a number and you can type over it at once.

The number in front of a layer is the burning order: 1 goes first. If cutting stands
above engraving, the panel says "Cutting comes before engraving." and puts it right
with one press.

The quickest way to put shapes in a layer is the colour strip along the bottom of
the canvas. With nothing selected it reads "Colour for new work" and "Click a
colour: what you draw next lands in it". With a selection it becomes "Selection to
layer" and "Click a colour: those 4 shapes move to that layer".

If you do not know what speed and power your material wants, do not guess: the
wizard's own advice is "Not sure of the material? Burn a test grid first." A layer
switched off shows the tag "does not burn", and so does the Edit tab under the
name of a shape that sits in it; a shape in no layer at all is labelled "This
shape does not burn".

Every setting a layer carries, and the four ways of getting a shape into one, are
in [Layers](layers.md). Burning a board of test squares to find those numbers is
in [Test grids](test-grid.md).

## The pre-flight

The pre-flight stands open the whole time. It is the **Job** tab of the
right-hand panel, under the heading "Getting ready", and it is the one screen that
shows everything the machine is about to do. You do not have to press anything to
see it, and it follows your drawing: change a shape and the estimate is worked out
again.

**Prepare job**, the one filled button on that tab, does not start anything. It
arms the job — see "Burning" below.

![The Job tab: the row "Material" reading "not filled in for this sheet", the line "3 unverified layers · test on a scrap first.", then the filled "Prepare job 1:19" with a plain arrow button joined to its right-hand end, and under it a "Show cut path" button, the table of layers with mm/s, %, passes and source, and a small picture of the sheet with "Sheet 1 500 × 300 mm" and "work 295 × 176 mm" under it](images/12-job-preflight.png)

From top to bottom it holds:

- **Material** — the sheet's material, or "not filled in for this sheet";
- the zero point, when you have set one;
- the warnings, each in a tinted box with an icon;
- **Prepare job**, with the estimated time on it;
- **Show cut path** and a table of the layers with their speed, power, passes and where those numbers
  came from;
- a picture of the sheet with your work on it, its size, and the size of the work
  itself — plus a note about anything that will be skipped, for example "2 shapes
  are in a layer that is switched off (Fine lines) — dashed grey above. The
  machine skips them.".

What it burns on and what is wrong with it come before the button; the evidence
you work down comes after it. A picture you can scroll to; a warning you cannot
afford to scroll past.

The list **Run through this** — "Lid closed", "Extraction and air assist on",
"Workpiece is clamped and flat" — comes up above the button the moment you press
**Prepare job**, directly above the **Start now** that fires.

Read the source column. A preset that was not measured on a test grid says so,
and the panel adds it up: "3 unverified layers · test on a scrap first."

Each part of the panel, and what it does while a job is running, is in
[Burning](job.md).

> **When there is nothing to burn.** Instead of the checklist you get "There is
> nothing to burn" and "The bed is empty, or everything on it sits in a layer that
> does not burn. Draw or add something, give it a layer, and come back here."
> There is no start button on that screen, because there is nothing to run
> through.

> **When something is already running.** The pre-flight tells you where you are in
> the row: "There are already {n} jobs in the queue; this one goes behind them."

## Burning

Three buttons, and the order matters.

**Show frame** sends the head around the outline of your work with the laser off.
Its own tooltip says what it does: "Send the head around the outline of your work,
without burning". Use it every time; it costs seconds and it is the only
check that compares your drawing with the actual plank. The wizard's last screen
puts the reason plainly: "The head traces the outline without burning. That is how
you see whether your workpiece is in the right place."

The button sits in the top bar, where it is always within reach and never scrolls
away — armed or not, running or not.

> **When the frame is refused.** The tooltip says "Nothing is on the bed, or this
> machine cannot move", or, when the server is unreachable, "Running the frame has
> to wait until the server is back."

Then **Prepare job** on the Job tab. That first press arms the job: the button
row becomes **Cancel** and **Start now**, and only **Start now** sends it. No
single click burns anything, and between the two presses the pre-flight stays on
screen to read.

**Stop** is in the top bar the whole time, running or not, and it answers to the
keyboard as well: ⌘ + . on a Mac, Ctrl + . elsewhere. Pressed with nothing
running its tooltip reads "Nothing is running right now". On a Ruida a stop pressed
then is not held over for the next job. Those keys work anywhere in the app, as
long as this window is in front. Learn where that button is before you press
**Start now**.

While it runs, the panel follows the job rather than the controls. "Burning" comes
with "Stay with it and keep the stop button within reach." **Pause** stops the head
without losing the job ("Stop the head without losing the job"); **Resume** carries
on where it left off. **Stop** aborts.

The trace of the head is drawn on the canvas as it goes — measured, including the
jumps between shapes — so you can see what it has actually done, not what it was
supposed to do.

## When the machine is not connected

This is normal on the first day, and the app is explicit about it rather than
silent.

The bottom status bar reports **Machine unknown** when OpenKerf is unreachable,
**Machine not connected** when the controller connection is lost, **Connection unknown**
when the driver cannot report it, or **Connected to the laser** when confirmed.
Controller loss remains visible while a local job is running or paused. The server's
own connection is shown separately, on the far right, as **Server connected** or
**Server offline**. While the machine connection is not confirmed, the head position
beside it is set in slanted grey type with "last seen" after it: still readable, but
no longer a fact.

The machine chip also prioritises connection problems over local job activity.
It never uses a queued job as evidence that a controller is connected. Job progress
and pause/stop controls continue to describe the local job independently.

Clicking the chip takes you to the machine setup — except while a job is under
way. Then it is not a link, and says so: "The machine is burning. The setup opens
once the job is done — the stop button stays here." The setup screens carry no
stop button and no shortcut, so leaving the work area during a job would take both
off the screen at the one moment you might need them.

A Ruida is connected **once**, when OpenKerf starts, if it has an address. If the
laser was off then, nothing tries again by itself: switch the laser on and press
**Connect** (see [Burning](job.md#connect-and-disconnect)). A Ruida talks to one program at a time. When the status bar reads **Connected,
but not alone**, another program — a second OpenKerf, LightBurn, MeerK40t — is
connected to the same controller; close it (see
[Burning](job.md#connect-and-disconnect)).

You can arm the pre-flight with **Prepare job** while disconnected. Final start
is disabled when the driver reports a disconnected machine: "Machine disconnected.
Switch it on and reconnect before starting." No job is promised to start automatically
after reconnection.

Some drivers do not report whether anything is listening. The strip then says
"Connection unknown", and hovering that text explains why: "The engine is running,
but this driver does not report whether a machine is attached. Check the machine before starting."

> **When OpenKerf itself is gone.** A card appears: "No connection to OpenKerf"
> and "The server is not responding. What you draw or set now does not arrive, and
> the values below are the last ones we saw." If a job was running, it adds the
> line that matters: "The machine carries on. Stopping is only possible with the
> button on the machine itself now." There is a **Try again now** button, and it
> retries by itself as well.

> **Before you disconnect on purpose.** OpenKerf asks: "Disconnect from the machine?
> Its physical state may change while disconnected; check it before reconnecting."

Connecting, disconnecting and the jog controls beside them are covered in
[Burning](job.md#connect-and-disconnect).

Machine setup asks for the usable physical bed dimensions. Laser type and rated
power guide material-preset matching; **Glass tube or RF?** contains optional
identification help. An unknown laser type does not imply an inferred model default.
