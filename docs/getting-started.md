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
anything else. While it is still asking OpenKerf what exists, a single line
appears: "Looking for your machine…".

Then the welcome card:

![The welcome card in the middle of an empty window, headed "Set up your machine", with the four numbered steps Kind, Model, Name and Work area, the teal button "Set up machine", the line Then: Design → Show outline → Cut, and a text link "Continue without a machine".](images/01-welcome.png)

The heading is "Set up your machine." and the lead explains why this comes
first: "OpenKerf then knows how big your bed is. Five steps, about a minute. You
can change everything later."

Under it are the four things the wizard will ask — **Kind**, **Model**, **Name**
and **Work area** — so you know how far it goes before you start.

There are two ways on. **Set up machine** goes to the first question. **Continue
without a machine** opens the work area anyway, with the warning printed beside
it: "You can draw, but not burn. The bed size you see is then an example."
Looking around lasts for that session only; the next start asks again.

## Setting up the machine

The wizard has five screens and a step bar that counts them ("Step 4 of 5" in the
picture below). Each screen is its own address, so the back button, a bookmark and
a refresh all do what you expect.

**Kind.** "What kind of machine do you have?" Four kinds, in workshop language
rather than the names of control boards: "CO2 with Ruida or Newly" ("Large machine with a glass
tube, water cooling and usually a Z axis. K50, K60 and larger."), "K40 CO2",
"Diode laser with GRBL" and "Galvo, fiber or UV". Each carries a one-line
description of what it looks like.

![The wizard's first screen, "What kind of machine do you have?", with a "Search for machines" button above four cards for the machine kinds, each with a short description.](images/02-setup-kind.png)

If the laser is switched on and attached, you do not have to know the answer.
**Search for machines** looks over USB, serial and the network; while it runs it
counts ("Searching… 8 s") and explains that "OpenKerf looks at the USB and serial
ports and at your network. That takes a few seconds." Nothing is created by
looking: "Searching changes nothing and moves nothing."

What it finds is labelled with how sure it is — **Found** ("This machine
answered."), **Probably** ("The control chip is known, but the machine did not
answer.") or **Not sure** ("More kinds of machine use this chip. Check the model
yourself.") — each with an **Add this machine** button.

A Ruida is only ever found on the network: OpenKerf talks to a Ruida over the
network and not over USB, so one on a USB cable is not offered, and is not
supported.

> **When nothing is found.** The screen says "Nothing found" and then "Check that the machine is on and connected, or choose it below." Picking the kind by hand is not a fallback; it is the same road.

**Model.** "Which model?" — the list comes straight from MeerK40t ("This list
comes from MeerK40t.") and shows only the models that go with the kind you chose.
There is a search field, "Search by brand or model…", and a way out if your
machine is not there: **Show all models**.

**Name.** "Give the machine a name". When the model is known the lead names it — "You see this name at the top of the screen. The model is K50/K60-CO2-Laser (Ruida-Controller)." — and otherwise it is the short form, "You see this
name at the top of the screen." Anything you will recognise at a glance will do; the name in the pictures here is KH-5030 (they come from an emulated Ruida, which the top bar calls "KH-5030 (emulated)"; see [How to update these
pages](README.md#how-to-update-these-pages)). The buttons are **Back** and **Add machine**.

OpenKerf catches a name that is already taken before the machine is made. Under
the field it then says "There is already a machine
called “KH-5030”. You would not be able to tell them apart.", with a link beside
it that offers a name that is free — **Use "KH-5030 (2)"**.

![The wizard's naming screen: the heading "Give the machine a name", the lead naming the model, a text field holding KH-5030, and at the bottom the buttons "Back" and "Add machine".](images/03-setup-name.png)

**Set up.** The work area. "How big is the bed?" with the warning that matters most on this screen: "Measure how far the head can move and
enter the width and height." Width and height in millimetres, and a preview of the bed beside the fields.

![The wizard's fourth screen, "How big is the bed?", with Width (mm) 500 and Height (mm) 300 and a drop-down "Where is 0,0?" set to "As set in the machine"; under it the fieldset "The laser" with Kind of laser set to "CO2 with a glass tube", Tube power 80 W, the tick box "Power not known" and Lens 50.8 mm; then "What does this machine have?" with the boxes for a Z axis and Autofocus, a collapsed section "More settings for this machine", and the buttons "Skip" and "Save and finish".](images/04-setup-settings.png)

Then "Where is 0,0?" — the choices are "As set in the machine", "Top left", "Top
right", "Bottom left", "Bottom right" and "Centre", with the explanation "The
corner the head goes to with Home. If you do not know, choose “As set in the machine”."

Then **The laser**, which is two facts about the machine that are nowhere in MeerK40t
and that OpenKerf cannot work out for you:

What kind of light this machine makes, and how much of it. OpenKerf needs both to tell
which settings of other people would suit your laser.

**Kind of laser** arrives filled in — worked out from the model you picked a screen ago —
with the six answers "CO2 with a glass tube", "CO2 with an RF metal tube", "Diode",
"Fiber", "UV" and "Not known". How far to trust the prefill is behind the fold **Glass
tube or RF?**:

> Look in the specifications of your machine. The model name does not always tell you.
> If you are not sure, choose Not known.

**Tube power** in watts is the one nobody else can know. Why it matters waits behind
**Where to find this** under the tick box below the field:

> The number on the tube or on the invoice. It decides which settings can be a starting point for this laser: the same percentage on twice the power chars and burns through.

If you do not know it, say so. The tick box **Power not known** is a real answer, not a way of
skipping the question, and it says what it costs: "Without the power OpenKerf only
searches by kind of laser." Below 1 W or above 1000 the field is refused: *The tube power has to be between {min} and {max} watt.* **Lens** in mm is optional.

These two are what decide whether a setting somebody else measured can be a starting
point for your laser — see [The material
library](library.md#starting-points-from-the-shared-catalogue). You can fill them in later
in the material library, under the machine profile you are working on, but this is the
cheapest moment.

Then "What does this machine have?" with two boxes: "Z axis (the bed or the head moves up
and down)" and "Autofocus". Below that a folded section, "More settings for this
machine", holds MeerK40t's own fields; you only need those for a mirrored or rotated
machine, or to calibrate one. **X Scale Factor** and **Y Scale Factor** are the
calibration. Each multiplies every X (or Y) on its way to the machine, so burn lines a
known distance apart along the axis, measure centre to centre, and set the factor to what
you asked for divided by what you measured. Measured on the KH-5030: lines 240 mm apart
came out 242 mm apart on both axes, so both factors went to 240 / 242 = 0.9917, after
which the same lines measured 240 mm. Leave them at 1 until a measurement says otherwise,
and set them in one place only: a controller whose own step length is corrected as well
would be corrected twice. A Ruida is
always reached over the network, so there is no interface to choose. **Skip** and **Save
and finish** both go on.

For a Ruida there is one field more, right under the size of the bed: **Network address of
the Ruida**, numbers only, as in 192.168.1.100. OpenKerf cannot reach the machine without
it. "Numbers only. You find it in the network settings on the panel of the machine." An
address that cannot be right is refused here: "Fill in four numbers with dots between them, such as
192.168.1.100."

For a Ruida that is the machine in use, this screen ends with one more section,
**Settings in the controller**: press **Read settings** and it shows what the Ruida
itself holds — its model, the range of each axis, its speeds, the laser's limits, its
counters — and **Make a backup** saves all of it as a file. It only reads, and reads only
when you press; what each value means and which units are not yet measured is on [On the
machine](controller.md#what-the-controller-says).

**Done.** The last screen says "<machine> is ready". As long as a Ruida has no usable
network address it says "<machine> is added" and "First enter the network address of the Ruida. OpenKerf cannot
connect without it.", with **Enter address** back to the screen before. With an address it asks
the laser at once, which moves nothing: "The laser at 192.168.1.100 answers." When it does not,
it says so, with **Try again** and **Change address**. Then comes the sentence worth
following literally: "Press Show outline before your first job. The head moves
without burning, so you see if it goes right."

When the line to the laser is opened depends on the machine. A Ruida is not connected
by a job: OpenKerf tries once when it starts, and otherwise when you press **Connect**
(see [Burning](job.md#connect-and-disconnect)), and a job on a Ruida that is not
connected is refused rather than connecting it. Other lasers open their line when
work first goes to them.

The empty sheet a new project starts with gets the size of the new bed by itself. When there is
work on it, or you gave it a name, a size, a material or a thickness, it asks "Make your sheet as large as
this bed?" with **Keep sheet** or **Resize sheet**. Why the two may rightly differ — a
sheet is the piece of material you put in, not the bed itself — is behind **Why?**.

**And an offer, at the foot of the same screen.** A machine that has just been created has no settings,
so the last step says so and offers to fetch some that would suit it:

> This machine has no settings yet.

with the machine's name, the kind of laser and the tube power read back, a count of what
your library holds for it, and a **Show starting values** button. Nothing goes to the
network until you press it. **Stop asking** puts the offer away for good on this machine.

The same card is at the top of the material library, and the whole of it — what the
catalogue is, what the tags on a row mean, how the credit travels and how to take an import
back — is on [The material
library](library.md#starting-points-from-the-shared-catalogue). It is worth two minutes
here: the second step of the list above it is giving your drawing a speed and a power,
and this is where those can come from if you have not burned a test grid yet.

Out of the wizard: **To the design**, or **Add another machine**.

While a machine burns or receives a file you cannot go to another one: "This machine is still at work, and you could not stop it from another one. Wait until it is done, or press Stop first."

## Your sheet and its material

The work area opens with an empty bed, drawn to scale, with rulers in millimetres along
the top and the left, and its size printed in the corner ("bed 500 × 300 mm"). In the
middle it says "Empty bed" and, under that, "Choose what is in the laser first, then add a
design or draw with the tools on the left.", with the buttons **Choose material**, **Open…**
and **Add a design…**.

![The empty work area: the tool rail on the left, the action bar and the sheet bar above the bed, the bed drawn with millimetre rulers, and the words "Empty bed" in the middle with the buttons Choose material, Open… and Add a design…. In the panel on the right the question "What is in the laser?" with four materials to choose from.](images/05-canvas-empty.png)

### What is in the laser?

That is the first question, because the answer gives your layers their speed and power. The
panel on the right asks it on an empty bed, and so does **Choose material** beside the machine
name. Both lead to the page **What is in the laser?**:

1. **Pick the material.** What is in your own library stands first. Under **Common
   materials** are the ones OpenKerf has starting values for on a laser like yours; picking
   one puts those values in your library, and **Undo** takes them out again. Is yours not
   there, press **Add another material**.
2. **Pick the thickness.** A dot marks the thicknesses that have settings.

Under **Settings for this sheet** you then see what the library has for cutting, for lines and
for areas, and what each is worth: *tested*, *your own* or
*starting value, not tested*. That one was made on another laser, and when that one is stronger or weaker
than yours the page says so. Try it on a scrap piece first, or press **Make a test grid**.

Everything you draw or add after that starts with these settings. Layers that were there
already keep their own values until you press **Use on {n} layers**. One undo takes that back.

![The page What is in the laser? in the panel on the right: the chosen material and thickness at the top, and under Settings for this sheet what the library has for cutting, for lines and for areas, each with what it is worth.](images/58-in-the-laser.png)

You may skip all this. "New layers get their speed and power from it. You can also draw first
and choose later."

A **sheet** is the sheet you put in the machine, and a project can hold several. The
bar above the bed has one tab per sheet with its name and its size; the **+**
adds another.

![The sheet bar above the bed with three tabs — "Sheet 1 500×300", "Lid 300×200" and "Offcut 180×120" — and a plus button.](images/21-sheets.png)

Clicking the tab you are already on opens **Sheet settings** in the panel on the right:
**Name**, **Width** and **Height**, in millimetres, and the material. Set the width and height to the
piece of material actually lying on the bed, not to the bed — that is what the
shapes-outside-the-sheet warnings are measured against.

Sheets in full — their settings, moving work between them, what happens when you
remove one — are in [The bed](canvas.md#sheets).

The material belongs to the sheet: "For {sheet}, {size}. Every sheet has its own material."
Two sheets of the same project can be birch and acrylic. Without one, "Without a material the
library shows everything, and OpenKerf cannot check whether settings fit this sheet."

## Getting a design onto the bed

Two roads, and they can be mixed on one sheet.

**Draw it.** The tool rail on the left holds **Select**, **Nodes**, **Rectangle**,
**Ellipse**, **Line**, **Pen**, **Text** and **Measure**, one active at a time.
Pick a tool and click the bed. With **Select** you click a shape to select it,
drag a box to grab several (left to right takes what lies inside it, right to left
what it touches), drag the selection to move, its corners to scale, the handle
to rotate; the arrow keys move 0.1 mm, and 1 mm with shift held.

![The bed with a divided red rectangle, a red circle, two yellow squares, a green QR block and orange lettering, each carrying its layer number, and the colour strip along the bottom reading "Colour for new work".](images/06-canvas-drawn.png)

> **When a tool is greyed out.** Every tool except Select needs write access, and
> the tooltip then reads "{label}: enter the access code first". The access code is
> filled in on the Burn tab of the right-hand panel, under "Access code"; see [Use on a tablet](reference.md#use-on-a-tablet).

**Add a file.** **Add a design…**, on the empty bed and in the project menu, reads a
file into the sheet you are working on: SVG, DXF, RD, EGV, G-code, LBRN, EZD, XCS and the common image
formats. The top bar keeps the machine's verbs; what you do with files lives in
the project menu.

A file that does not go in says which of three things it is. A kind OpenKerf does not know:
"OpenKerf cannot open “{name}”. Use an SVG, DXF, PNG, JPG or RD file." A damaged one:
"“{name}” cannot be read. Check that it is an SVG, DXF, PNG, JPG or RD file and that it is
not damaged." And a drawing with nothing in it: "“{name}” holds no shapes. Look in the
drawing program whether everything stands on a hidden layer."

That **adds**. It does not empty the bed, and nothing you already drew is removed — a
sheet is a sheet, and a sheet holds more than one part. What arrived is selected straight
away so you can drag it into place, and the panel says how much came in: "4 shapes added as
one group. Drag them into place. Double-click a shape to pick only that one." So the drawing
stays together. **Ungroup** makes loose shapes of it, for instance to nest them. Every imported shape goes into one layer: into the
layer of its colour you already have, if there is one — a filled shape into your area
layer, a red outline into your red cut layer — and into a new layer only for a colour no
layer has yet. A group in the file that only gives its shapes a colour, or an Inkscape
layer, is not kept; a group that makes up one part is still a group after **Ungroup**.

![The bed just after an import: four shapes in one colour, selected inside a dashed selection box marked 150.0 × 90.0 mm, with the right-hand panel showing W 150.0, H 90.0, X 5.0, Y 5.0 and the note "4 shapes added as one group. Drag them into place. Double-click a shape to pick only that one."](images/22-import.png)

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

A project that starts with a file gets the name of that file; otherwise it is called **Untitled**. Press the name in the top bar to
change it. **Save** (⌘S) saves at once and keeps this moment as a previous version; the word **Saved** lights up for two seconds, so
you see that it worked. On a project without a name it asks for one first: "Give this project a name. After that it is saved
automatically."

A project without a name that you emptied leaves the list when you go on to other work. A line above the bed says so: "The project
without a name was empty, so it is no longer in the list. Its last drawing is kept." **Put the drawing back** opens it again; what
you were working on is saved first. The line stays, after a restart as well, until you choose that or **Remove the drawing**.

![The top bar with the name Kastje, the word Saved and an arrow, and its menu open underneath: New, Open…, Save, Save a copy…, Previous versions…, a line, Add a design… and Export.](images/48-topbar-project.png)

> **When it says "Not saved".** The project could not be written, for example because the
> disk is full. A notice under the top bar gives the reason, with **Try again**. OpenKerf
> keeps trying by itself. Only then does it ask before **New**, before opening another project
> and before you close the browser tab, because only then something can be lost. **Try
> again** in that question saves and then goes on with what you asked for; when it does not
> work it says "Saving still fails." and you choose again.

A name is also the name of a file, so some signs cannot be in it. They are left out while you
type, and a line under the field says which: "A name cannot contain {chars}".

On a window narrower than 880 px a small mark stands for the word: a check when it is saved,
three dots while it saves, a red exclamation mark when it is not. The name stands beside it
when there is room.

**Open…** (⌘O) shows every project with a picture, the last one you worked on first. Press one to
open it. Behind ⋯ are **Rename**, **Duplicate**, **Download** and **Delete**. After deleting:
"“{name}” is deleted. You can undo this until you close this window." **From this computer…**
opens a project file you downloaded earlier, or makes a new project from an SVG, DXF or image.
From twelve projects on there is a search field; Escape empties it first, and then closes the
window.

![The Open window with a card per project: a picture of the drawing, the name and when it was saved. One card carries the badge Open now.](images/47-projects.png)

**Save a copy…** (⇧⌘S) asks a name and goes on in the copy: "You continue in the copy. “{name}” stays as it is now."
Undo keeps working in the copy, also for what you did before you made it.

With OpenKerf open in two browsers you work on one bed. A change that was on its way while
the other browser opened something else is not made, and you read that: "This change was not made, because the work on the bed changed in the meantime.
Do it again if you still want it."

### Going back to a previous version

**Previous versions…** lists earlier moments of the project, each with a picture.
Two versions of the same minute show their seconds.
**Restore this version** puts it on the bed; what you had is kept as a version too, so you
can undo it in the same window. A notice above the bed says which version it is, until you
close it or open something else. **Open as a copy** leaves the project alone and makes a
new one.

A version is kept before your first change after opening, at most every ten minutes while
you work, each time you press **Save**, before the project becomes empty and before you go
back. The twenty newest stay, and the last one of each day for two weeks. The last one of
each project always stays; the older ones of all projects together take 500 MB at most. Over
that, the project that takes the most room gives up its oldest ones, so a project full of
photos does not cost another its history.

![The Previous versions window: a row per version with a small picture, the date and time, and the buttons Open as a copy and Restore this version.](images/55-versions.png)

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
the bed. With nothing selected it reads "Colour for new work": a click there is the
colour of what you draw next. With a selection it becomes "Selection to layer" and "Click a colour to move these 4 shapes to that layer".

If you do not know what speed and power your material wants, do not guess: burn
a [test grid](test-grid.md) first. A layer
switched off shows the tag "switched off", and so does the Edit tab under the name
of a shape that sits in it; a shape in no layer at all is labelled "This shape is
not burned".

Every setting a layer carries, and the four ways of getting a shape into one, are
in [Layers](layers.md). Burning squares at different settings to find those numbers is
in [Test grids](test-grid.md).

## The check

The check stands open the whole time. It is the **Burn** tab of the
right-hand panel, under the heading "Prepare", and it is the one screen that shows
everything the machine is about to do. You do not have to press anything to see
it, and it follows your drawing: change a shape and the estimate is worked out
again.

**Prepare job**, the one filled button on that tab, does not start anything. It
arms the job — see "Burning" below.

![The Burn tab before a burn: the material row, the box "Cutting comes before engraving." with "Sort by burn order", the line about three layers with settings that are not tested, the filled "Prepare job 3:26" with its arrow, the collapsed "Control the machine", the button "Preview", the four layers with their settings and the collapsed "Messages from the machine".](images/12-job-preflight.png)

From top to bottom it holds:

- **Material** — the sheet's material, or "not entered for this sheet";
- the zero point, when you have set one;
- the warnings, each in a tinted box with an icon;
- **Prepare job**, with the estimated time on it;
- **Control the machine**, folded;
- **Preview** and a table of the layers with their speed, power, passes and where those numbers
  came from;
- a line about anything that will be skipped, for example "2 shapes are in a layer that is off
  (Fine lines), so the machine skips them. They are drawn dashed.".

What it burns on and what is wrong with it come before the button; the evidence
you work down comes after it. A picture you can scroll to; a warning you cannot
afford to scroll past.

The list **Check before you start** — "Lid is closed", "Extraction and air
assist are on", "Material lies flat and cannot move" — comes up above the button
the moment you press **Prepare job**, directly above the **Start now** that
fires.

Read the source column. A setting that was not measured on a test grid says so,
and the panel adds it up: "3 layers have settings that are not tested. Try them
on scrap first."

Each part of the panel, and what it does while a job is running, is in
[Burning](job.md).

> **When there is nothing to burn.** Instead of the checklist you get "There is
> nothing to burn" and "Draw or add something, and put it in a layer that is on."
> There is no start button on that screen, because there is nothing to run
> through.

> **When something is already running.** The check tells you where you are in
> the row: "There are {n} jobs in the queue. This one comes after them."

## Burning

Three buttons, and the order matters.

**Show outline** sends the head around the outline of your work with the laser
off. Its own tooltip says what it does: "Moves the head around your work, without
burning". Use it every time; it costs seconds and it is the only check that
compares your drawing with the actual plank. The wizard's last screen puts the
reason plainly: "The head moves around your work, so you see if it fits."

The button sits in the top bar, where it is always within reach and never scrolls
away — armed or not, running or not.

> **When Show outline is off.** The tooltip says why: "The bed is empty",
> a job is running, or, when OpenKerf is unreachable, "This needs a
> connection to OpenKerf".

Then **Prepare job** on the Burn tab. That first press arms the job: the button
row becomes **Cancel** and **Start now**, and only **Start now** sends it. No
single click burns anything, and between the two presses the check stays on
screen to read.

**Stop** is in the top bar the whole time, running or not, and it answers to the
keyboard as well: ⌘ + . on a Mac, Ctrl + . elsewhere. Pressed with nothing
running its tooltip reads "Nothing is running right now". On a Ruida a stop pressed
then is not held over for the next job. Those keys work anywhere in the app, as
long as this window is in front. Learn where that button is before you press
**Start now**.

While it runs, the panel follows the job rather than the controls. "Burning" comes
with "Stay with the machine and keep the stop button within reach." **Pause** stops
the head without losing the job ("Stops the head; you can resume the job later");
**Resume** carries on where it left off. **Stop** aborts.

The trace of the head is drawn on the bed as it goes — measured, including the
jumps between shapes — so you can see what it has actually done, not what it was
supposed to do.

## When the machine is not connected

This is normal on the first day, and the app is explicit about it rather than
silent.

The bottom status bar reports **Machine unknown** when OpenKerf is unreachable,
**Machine not connected** when the controller connection is lost, **Connection unknown**
when the machine cannot report it, or **Connected to the laser** when confirmed.
Controller loss remains visible while a local job is running or paused. OpenKerf's own
connection is shown separately, on the far right, as **Connected to OpenKerf** or **No
connection to OpenKerf**. While the machine connection is not confirmed, the head
position beside it is set in slanted grey type with "last seen" after it: still
readable, but no longer a fact.

The machine chip also prioritises connection problems over local job activity.
It never uses a queued job as evidence that a controller is connected. Job progress
and pause/stop controls continue to describe the local job independently.

Clicking the chip takes you to the machine setup — except while a job is under
way. Then it is not a link, and says so: "You can set up the machine when the job
is done." The setup screens carry no stop button and no shortcut, so leaving the
work area during a job would take both off the screen at the one moment you might
need them.

A Ruida is connected **once**, when OpenKerf starts, if it has an address. If the
laser was off then, nothing tries again by itself: switch the laser on and press
**Connect** (see [Burning](job.md#connect-and-disconnect)). A Ruida talks to one program at a time. When the status bar reads **Connected,
but not alone**, another program — a second OpenKerf, LightBurn, MeerK40t — is
connected to the same controller; close it (see
[Burning](job.md#connect-and-disconnect)).

You can arm the check with **Prepare job** while disconnected. Final start is
off when the laser is not connected: "The machine is not
connected. Switch it on and connect it first." No job is promised to start
automatically after reconnection.

Some machines do not report whether they are connected. The strip then says "Connection
unknown", and hovering that text explains why: "OpenKerf cannot see whether the laser is
connected. Check that first."

> **When OpenKerf itself is gone.** A card appears: "No connection to OpenKerf"
> and "What you draw or set now does not arrive. The values you see are the last
> known ones." If a job was running, it adds the
> line that matters: "The machine carries on. Now you can only stop it
> with the button on the machine." There is a **Try again now** button, and it
> retries by itself as well.

> **Before you disconnect on purpose.** OpenKerf asks: "Disconnect from the laser?"
> During a job it says as well: "A job is running, and it goes on. You can then only stop it
> at the machine."

Connecting, disconnecting and the move controls beside them are covered in
[Burning](job.md#connect-and-disconnect).

Machine setup asks for the usable physical bed dimensions. Laser type and rated
power guide material-setting matching; **Glass tube or RF?** contains optional
identification help. An unknown laser type does not imply an inferred model default.
