# The material library

The library is where you keep what your own laser does to your own material: a speed
and a power per material and per thickness, with the photo of the test grid they came
off. It is the difference between working out 3 mm birch again every time and tapping
it once.

This page covers what a setting is worth, how you find one and put it on a layer, where
its numbers came from, why a setting belongs to one machine, how you rename, merge and
remove what is in the library, how you move a whole library to another computer, and how
you take a starting point from the catalogue other people share.

## What a setting is, and what it is not

A setting is a statement about one laser on
one material at one thickness for one operation: cut, engrave lines, engrave area
or mark. It holds a speed in mm/s, a power in per cent, the number of passes, the line
spacing for engraving an area, air assist, and a note. It also holds where it came from and
which machine it was made on, because that is what decides how far you may trust it.

Two things in OpenKerf look like settings and are not.

The colour memory in the layer panel is one. Each layer colour remembers what you last
did with it on this machine, so the next layer in that colour starts from those numbers, unless
the library has a setting for the material on the sheet: that goes first.
The colour strip under the bed marks those numbers **last used**, and hovering says what
they are:

> What you last used with this colour, not a tested material setting

The other is the power and speed slider that appears while a job runs. It scales what
the machine is doing at this moment; the layer keeps its own setting.

## Telling the sheet what is in the machine

The library works best when the sheet knows what it is. In the top bar, beside the
machine, sits the material chip — **Choose material** when nothing is filled in.
It opens the page **What is in the laser?** in the panel on the right, which says:

> For {sheet}, {size}. Every sheet has its own material.

**Your materials** is what the library holds, the last used one first. **Common materials**
are the ones there are starting values for on a laser like yours and that your library does not
hold yet. They are on this computer, so this works without a network. Picking one puts its
settings in the library, marked as imported:

> {n} starting values added to your library.

with **Undo** behind it, as long as no other sheet lies on that material. A starting value you
change becomes your own, and **Undo** leaves it. A material you already have settings for on this machine never gets
others mixed in. As long as OpenKerf does not know the kind and power of your laser it asks for
them here, because without those it cannot tell which values suit you. For a laser without any
it says "There are no starting values for your laser yet. Add your material and burn a test grid."

Thickness is a row of chips — 1, 2, 3, 4, 5, 6, 8 and 10 mm, and whatever else the material
has settings for — plus the field **Another thickness in millimetres** for anything else. A
dot marks a thickness with settings. Tapping the chip that is already on switches it off again.

Underneath stand the **Settings for this sheet**, one for each kind of layer, with *tested*,
*your own* or *not tested* behind them. When a value comes from a laser with another power than
yours, the page says both:

> Not tested, and meant for a laser of {theirs} W. Yours has {mine} W, so cuts may stop halfway. Try a scrap piece first.

OpenKerf does not convert such a value. What a weaker laser needs depends on the material, and
a number that looks worked out would be trusted more than it deserves.

New layers start with these settings. **Use on {n} layers** puts them on the layers that are
there already, and one undo takes that back.

Everything here takes effect at once; the back arrow or Escape brings back the tab you came from.

With a material and a thickness but no settings:

> No settings for this material and thickness yet. You make them with a test grid.

Leaving it empty is allowed. An offcut of unknown material should not need a name and a
number before you can work.

## Finding a setting

The tool rail on the left opens the window **Material library**. Materials are the list
on the left, with the number of settings behind each name; the settings for the material
you pick are on the right, thin to thick, and within a thickness the measured ones first.

Above the list stand the search field, the filters, **New setting** and **More**. Under
**More** is what you need now and then, so that the list keeps the window:

- **Find starting values** — see [Starting points from the shared catalogue](#starting-points-from-the-shared-catalogue).
- **Read a photo of a test grid** — opens the Test grid window at **Read a burned test grid**.
- **Import and export the library** — see [Moving a library](#moving-a-library-export-and-import).
- **Machine profiles ({n})** — see [Machine profiles](#machine-profiles-and-why-a-setting-belongs-to-one-machine).

Each of these but the photo is a view of its own inside the window, with **Back to the library**
at the top.

![The Material library window. Across the top a search field, the button New setting and a button More; under them the ticked box "Only settings for KH-5030 (emulated)". On the left the materials, each with the number of settings and a ⋯ button: Acrylaat (geëxtrudeerd) 3, Berkentriplex 5, MDF 2, and several at 0. On the right the settings with their thickness, material and kind, speed, power and a badge each: green Tested, grey Entered by you, amber Calculated, amber Imported. The engrave rows carry a small amber "other kind", because the layer they would land on cuts. At the foot "Use for" with "Layer 1 · Outline", the line "Choose a setting first" and the greyed-out button Use for “Outline”.](images/14-library.png)

Two checkboxes narrow the list, and both are starting points rather than walls: **Only settings for
{machine}** shows the settings of the laser that is switched on now, and **Only settings for {material}**
— with the reason *This is the material of this sheet.* under it — jumps to the material lying in the
machine. The material of the current sheet is also marked in the list on the left with the tag **on the
sheet**.

The first row of the material list is **Recently used**: what you burned yesterday is at
the top today. Within one material, when there is more than one thickness, a row of
chips appears — **All thicknesses** and then each thickness the material really has.

The search field, **Search by material, thickness or kind**, searches the whole row:
name, thickness, operation, note, machine and the badge word.

**When it goes wrong.** Search that matches nothing gives a way back rather than a dead
end: *Nothing found for "{query}"*, with

> The library has {materials}. Search for the name only: "birch" finds more than "birch
> 3mm cut".

and a **Clear search** button. A material with no settings yet says

> No settings for this material yet. Burn a test grid and keep the best square as a setting.

and a thickness filter with nothing behind it says *No setting for {thickness} mm.
Choose another thickness, or burn a test grid for it.* A brand-new library skips the
filters altogether and shows the invitation **No materials yet** instead. Under **Common materials**
stand the ones OpenKerf has starting values for on your laser: tap one and it is in your
library. **Add your first material** makes one of your own.

## Where the numbers come from

Every row carries one badge, and the badge is the whole point of the library. Its
tooltip spells the meaning out, and where there is risk it adds what to do about it.

| Badge | What it means | What it adds |
| --- | --- | --- |
| **Tested** | Burned and judged on a test grid, or burned in a job that you said came out well | — |
| **Changed since the test** | From a test grid, but with numbers that were not burned there | Try it on scrap material first. |
| **Entered by you** | Entered by you, not measured | — |
| **Calculated** | Calculated from another thickness — never burned | Try it on scrap material first; start lower in power. |
| **Imported** | From someone else's machine | Another laser, another result — treat this as a starting value. |

The badge is not just a colour: each kind has its own icon and its own word, so a row
does not lose its warning while you scroll. It is the only place the source is shown —
there is no coloured stripe down the side of the row as well.

After a job OpenKerf asks about the settings in it that were not tested yet (see
[When it is done](job.md#when-it-is-done)). Say that one came out well and it is kept here as
**Tested**, for the material and the thickness on the sheet. Its evidence line says so: *It came
out well in a job, on 31 December.* Change its numbers afterwards and it is **Entered by you** again.

A setting off a test grid counts as **Tested** for as long as its speed, power, passes,
thickness and line spacing are those of the square it came from. Change one of them, or
file the setting under another machine, and the badge says so; put it back and it is
**Tested** again.

Without the grid there is nothing left to compare with, so removing one settles it. A setting
that still has the numbers of its square stays **Tested**: it was burned. One that was
changed becomes **Entered by you**, and so does a verified setting whose numbers you change after
its grid is gone. A setting that comes in with a project file is **Imported**, unless the
grid it came from is in this library: a project brings neither the grids nor the machine
they were burned on.

## Applying a setting to a layer

Click a row to choose the setting, then press the one main button at the bottom right:
**Use for “{layer}”**. It puts the speed and the power on that layer and closes the window. With
more than one layer, the list **Use for** at the bottom left decides which layer that is:
**Layer {n} · {label}**. Until a row is chosen the button is off: *Choose a setting first*.

The list holds the layers you draw in, numbered exactly as the Layers tab numbers
them. A test grid's cells are layers to MeerK40t but not layers you draw in, so
they are not offered here and they do not count towards the number either: on a bed
with a 4 × 4 test grid the layer the panel calls **Layer 5** is **Layer 5** here too.

A setting only goes to a layer of its own kind: 12 mm/s at 65% does something very different
from 250 mm/s at 20%. A row of another kind has a small tag **other kind**, with the reason in
its tooltip:

> This setting is for: {operation}. Layer {n} is another kind: {layerKind}.

With such a row chosen the button is off, and so is the row in its menu: *This setting is for
another kind of layer*. Choose another layer under **Use for**, or change the kind of the layer
on the Layers tab first.

**When it goes wrong.** With no layers in the project there is nothing to apply to. The
window says once, not on every row:

> There is no layer yet to use a setting for. Add one on the Layers tab first.

and the menu item is greyed out with the reason **Add a layer on the Layers tab first**.
Without a valid access code the editing actions are off as well, tooltip **Enter the access
code first**.

## Provenance and evidence

The **⋯** button at the end of a row — or a right-click on the row — opens its menu:
**Use for layer {n}**, **Source and photo**, **Change the values**, **Make a test
grid for {material}**, **Share in the catalogue** and **Remove setting**.

**Source and photo** unfolds under the row: **Source**, **Machine**, **Test grid** with
its number and when it was burned, the **Note**, whether **Air assist** was on, and
when it was **Last used**. Beside that, the photo of the grid with the square these
numbers came off ringed, captioned:

> These values come from the marked square: row {row}, column {column}.

![The Material library with Berkentriplex chosen on the left and one of its settings unfolded. Above the rows the name of the material, "Make a test grid" and a choice of thickness: All thicknesses, 3 mm and 6 mm. The unfolded row reads 3 mm Cut, 16 mm/s, 75%, badge Tested. Under it Source "Tested" and "Burned and judged on a test grid", Machine KH-5030 (emulated), Test grid with its number, when it was burned and the square that was picked, and Air assist on. To the right "There is no photo of this test grid yet." with "Add a photo" and "Share in the catalogue". Below it four more settings for the same material.](images/15-library-preset.png)

The circle follows the alignment of the photo. If that alignment was never set, the
caption admits it: *The mark is approximate, because this photo is not aligned.
Align it for an exact mark.*

**When it goes wrong.** Three different absences, three different sentences, because
they mean different things.

No photo of a grid that does exist:

> There is no photo of this test grid yet.

with an **Add a photo** button — a tablet beside the machine is fine.

A setting whose badge says measured, but with no grid behind it any more:

> This setting is marked as tested, but its test grid is missing, for example after an import.

And a setting that was never measured at all:

> There is no test grid: these values were entered, not measured.

with **Make a test grid** beside it.

A setting that came in on an import carries two more lines in the same fold. **Measured on**
names the laser it was measured on — *CO2 with a glass tube, 80 W* — or, when the import did
not say, *Unknown. This setting was imported without saying which laser it was measured on.*
**Made by** names whoever wrote the numbers down, because the catalogue they come from is
shared under CC BY and the credit is a condition of the copy, not a courtesy. Under those
sits **Undo this import** — see [Taking an import back](#taking-an-import-back).

Removing a setting asks under the row it concerns — *Remove {thickness}{operation}
of {material}?* — with **Keep** and **Remove setting**. When the setting was
measured, the question adds **It was measured on a test grid.**

## What the check does with it

Applying a setting leaves a note on that layer of that sheet: which setting, which
material, which thickness, which source, and the numbers as they landed. Before a job,
the layer table in the Burn tab has a **Source** column that reads that note back (the
table itself is described in [Burning](job.md#the-layer-table)) — *tested*, *changed
since the test*, *not tested*, *entered by you*, *calculated, not tested*, *from
someone else's machine*, *other kind of layer*, *other machine*.

Two of those entries are not about trust but about the wrong material, and they take
precedence: **other material** and **other thickness**, spelled out under the table as
*This setting is for {material}; this sheet is {material}.* and *This setting is for
{n} mm; this sheet is {n} mm.*

![The Burn tab in the check. Under the row "Material" reading "not entered for this sheet" stand a box "Cutting comes before engraving." with the button "Sort by burn order" and the line "3 layers have settings that are not tested. Try them on scrap first.", then a green "Prepare job 3:26" with a narrower arrow button joined to its right, a "Show cut path" button and the table of layers with their speed, power and passes and a Source column reading "not tested". Below the table a thumbnail of the sheet.](images/12-job-preflight.png)

The summary underneath counts them:

> {n} layers have settings that are not tested. Try them on scrap first.

The note is a snapshot, not a link. Change the speed of that layer by hand and OpenKerf
stops claiming a source for it — no provenance is better than a wrong one. A layer that
does not burn is left out of the count, so the number matches what is about to happen.

## Entering a setting yourself

**New setting**, above the list, opens the view **Enter a setting yourself**: material,
operation, thickness, speed, power and passes, and the line spacing when you engrave an area.
It starts with the kind of the layer you are working on, and with the material and thickness
you chose in the library or else those of the sheet. **Save** is off until the speed is above
0 and the power is above 0 and up to 100%, and the line beside it says which of the two is
wrong. Close the window halfway and what you typed is still there the next time. For a
material you have settings for, they stand beside it under **Start from a setting you have**:
tap one and its values are in the form, ready to change. After saving you are back in the
library with the new setting chosen. The view is honest about what that produces:

> Values you enter yourself are not measured. The setting shows that.

Adjusting an existing setting works through **Change the values** in its menu: speed,
power, line spacing (for engraving an area), passes, thickness, note and machine profile.
Material, operation and source stay fixed — those are the identity of the setting, not
values on it. Changing a number does not turn a hand-typed setting into a measured one,
and it takes the badge **Tested** off one that was.

**When it goes wrong.** A material name that is already in use is refused. Adding one
says *Material '{name}' already exists.*; renaming one to a name another material has says
*There is already a material of that name. Merge the two instead of giving them the same
name.*, which is the repair rather than the complaint.

## Changing the library itself

A library nobody can tidy fills up. This one held both *Multiplex berken* and
*Berkentriplex* for the same material, because adding a material was for a long time the only
thing you could do to one.

Every material row in the list on the left now carries the same **⋯** the setting rows have,
in the same place, and a right-click on the row opens the same menu. Its rows, in order:

| Row | What it does |
| --- | --- |
| **Show only this material** | The same narrowing as the checkbox in the header |
| **Make a test grid** | Opens the test grid window with this material filled in |
| **Rename material…** | The name, and the other names it answers to |
| **Merge with another material…** | Moves everything onto another material |
| **Remove material** | Red, last, and it counts before it acts |

![The Material library with the ⋯ menu open on the material Berkentriplex. The menu shows "Show only this material" and "Make a test grid", then "Rename material…" and "Merge with another material…", and at the bottom in red "Remove material". Above the list "Only settings for KH-5030 (emulated)" is not ticked, so rows that belong to no machine are in the list too. On the right the settings of the first materials with their four kinds of badge: Imported, Entered by you, Calculated and, on the two rows that came off a test grid, Tested.](images/40-material-verbs.png)

**Adding one** is at the foot of the list of materials, where you are already looking:
**New material**, which turns into a field in the same place. It used to be a button at the
far right of the search bar that summoned a field at the far left of the window, a thousand
pixels away, so pressing it looked as though nothing had happened.

### Rename

**Rename material…** opens two fields on the right, under the material's own heading and
above its settings — where you read the name is where you change it. **Name of this
material** is the one on screen. **Other names** is the rest: the names other people use for
the same material, separated by commas.

> Other names for this material, separated by commas. An import that uses one of them
> ends up here.

That second field is what stops the next import making a duplicate. Escape closes the field
and nothing else; the caret starts in it, so you can type straight away.

A name that another material already has is refused: *There is already a material of that
name. Merge the two instead of giving them the same name.*

### Merge

**Merge with another material…** is the repair for the two names you already have.

> All settings, test grids, recipes and photos of {material} move along. Its name is kept as another name.

Pick the target under **Merge with** — the list starts on **— choose a material —** — and
press **Merge**. The name you merged away is kept as an alias on the material you merged
into, so an import or a project that still uses the old name lands in the right place instead
of recreating it.

With only one material in the library the row is greyed out, reason **There is only one
material to merge**. A material cannot go into itself: *A material cannot be merged with itself. Choose another one.*

### Remove, after counting

Removing a material takes its settings, its recipes and its test grids with it, and the
photographs of those test grids are files that no database rule can reach. So the question is
asked in the same place, and the counting happens before the question rather than after the
answer:

> {material} has {what}. You lose all of that, including the photos.

where *{what}* is the tally — *6 settings, 2 test grids, 1 recipe, 2 photos*. A material with
nothing behind it says so instead: **{material} has no settings or test grids, so you lose
no work.** And a sheet in your project that names this material is mentioned separately,
because that link is cleared and the sheet stays: *2 sheets use this material. The sheets
stay, but without a material.*

The buttons are **Keep** and, when there is something to lose, **Remove material and
everything in it** — which is the one that says out loud what it does. With nothing hanging
off the material it is simply **Remove**.

> **Why the counting matters.** Measured on a copy of this library, removing
> *Berkentriplex* without a guard took six settings — two of them measured, with their
> photographs — left two test grids without a material and reported nothing but the number
> six.

### Settings that belong to no machine

A setting with no machine on it turns up under every machine, because that is how the query
reads. When there are any, a strip appears at the top of the window with the count — *4
settings belong to no machine, so they turn up whatever machine you are on.* and, where
there are test grids too, *11 test grids belong to no machine either.*

Attaching them is a claim, so it stays a button and never runs by itself:

> Only do this if they were measured on {machine}.

The button is **Add to {machine}**.

## Machine profiles and why a setting belongs to one machine

A setting is only reusable if you know which laser made it. That is why the machine
stands apart from the setting, under **More** in the view **Machine profiles ({n})**.

Behind the **Why?** fold at the top of it:

> A setting only works on the laser it was made on. That is why each setting belongs to a machine profile.

Each profile shows its name, its wattage where known, and what hangs off it in settings
and test grids. There is no form here for making one up: a profile with a wattage and no
machine behind it is exactly how a phantom called *5030 CO2* — the app's own example name —
came to hold twenty-seven settings for a laser nobody owns.

The profile of the machine you are working on can be described here instead, under **The
laser**: **Kind of laser**, **Tube power** in watts and **Lens** in mm. Those are the same
three fields the wizard asks on its **Set up** screen and they write the same place, so this
is the door for anybody who is already past the wizard. What they are for is under [Starting
points from the shared catalogue](#starting-points-from-the-shared-catalogue).

The library sits beside MeerK40t and does not follow along when a machine is
removed, and the two ways that can happen now read differently, because the answers differ:

- **machine not here** — *No machine in OpenKerf belongs to this profile now.* It may
  come back.
- **no machine** — *This profile has no machine. Merge it with the right one.* It will
  not.

An empty profile that is not the active machine gets a **Remove** button. A profile
carrying settings or test grids is evidence and stays — but when it points at no machine,
**Merge into {machine}** joins it to the laser you are on:

> Moves the settings and test grids to {machine} and removes this profile

That is not offered between two profiles that both have a machine behind them: *Both of
these profiles belong to a machine that exists. Two lasers are not one, and merging them
would file one machine's measurements under the other.*

This is also what the **Only settings for {machine}** checkbox in the header is narrowing on.
Switch it off to see the settings of your other lasers.

## Moving a library: export and import

Under **More** is **Import and export the library**:

> One file with your materials, settings, machine profiles and photos, as a backup or for another computer.

**Export library** downloads that one file. **Import library…** takes one back in and
accepts a `.openkerf-lib` file or a zip.

Nothing happens on the way in until you have seen what it would do. The whole window is
taken over by **This will happen**: the file name, when it was exported, what is in it
(materials, settings, machine profiles, test grids, photos) and, beside it, *Your library
now: … · … · …* so those numbers are a ratio and not five loose figures.

Then two choices, side by side, each with its consequence:

- **Merge** — *What you have stays. What is new is added.*
- **Replace** — *This file takes the place of your current library.*

Under **Merge** you get the tally in advance: new materials by name, how many were
recognised, how many settings would be added, how many are identical, which test grids
come along **with their photos**, and which machine profiles are new. If there is
nothing to do it says so: *Nothing is added: you already have everything in this file.*

### Same material, different name

"Birch plywood" and "plywood, birch" are one material, and merging them for you would be a
guess with someone else's numbers on your material. So OpenKerf points it out instead,
under **Same material, other name?**:

> These materials look like ones you already have. Merge them, or you will have both.

Each proposal is a tick box — **Merge {name} with {match}** — with the reason why they
look alike on a line of its own under it. Ticking one recomputes the tallies above, so the numbers keep up with your
choices.

### When two settings clash

Same material, same cut, different numbers. The preview lists them with your values and
theirs side by side, and one choice covers the lot: **Keep your own values** or
**Use the values from the file**.

> Choose which values to keep. Your own values are from your own machine.

Keeping your own is the safe rule, and OpenKerf says when the rule beats the evidence:
a clash where their side was burned on a test grid and yours was not is flagged with
*The values in the file were tested on a test grid; yours are {source}.*

### Replace

Replace spells out the damage before you can confirm it, under **You lose your
current library**:

> {materials}, {settings} and {grids} are removed, with their photos. You cannot undo
> this.

Next to that, an offer you can act on without leaving the screen — *Export your
library first if you want to keep it* with **Export first** — and a tick box you have
to set: **Yes, replace the library with this file.** The button then reads **Replace
library**.

Afterwards the outcome is reported in the same words as the preview — *Library merged*
or *Library replaced*, with how many settings were added, updated or left unchanged, and
how many test grids came along.

**When it goes wrong.** "4 settings added" while the screen does not change is a riddle,
not reassurance, so OpenKerf checks whether what arrived is actually visible and adds:

> Some settings are for another machine. Switch off "Only settings for {machine}" to see
> them.

With an empty library **Export library** is off, tooltip *There is nothing to export
yet*.

## Starting points from the shared catalogue

The shared catalogue holds settings other people wrote down, and anybody can add one. It is
called the Presetariat and lives in a public repository,
[openkerf/presetariat](https://github.com/openkerf/presetariat), under the Creative Commons
licence **CC-BY-4.0** — free to use, on the condition that the credit travels with the
numbers. OpenKerf reads a *tagged release* of that repository rather than whatever is on its
main branch, so a row reaches you only after somebody merged it and then decided it was worth
shipping. Fifty-four starting points also travel inside OpenKerf itself, 27 for a laser of 80
W and 27 for one of 50 W, so the offer works on a laptop with no network and on a day when the
repository has no release yet.

It is not a window and it has no button on the tool rail. It used to be both. Both are
gone: browsing other people's speeds adds nothing to a drawing, and a catalogue you
consult once per machine has no business sitting beside Rectangle. What is left is one
card, in two places — under **More** as **Find starting values** in this window, and on the last
screen of the machine wizard.

### What the card says

The card is for one moment: a laser has just been described and there is not one setting
for it. Then the heading is

> This machine has no settings yet.

with the machine's name under it and two values read back, **Kind of laser** and **Tube
power**, so you can see what the match is being made on. A value nobody has filled in reads
**not known**. Under those, what your library holds for this laser — *None of the 20
materials in the library has a setting for it.*, or *3 of the 20 materials in the library
have a setting for it.*

Nothing is fetched while the card sits there. **Show starting values** is what goes to
the network, and the line beside it says why it waits for you:

> OpenKerf only searches when you press the button.

While it is fetching the button stays where it is and reads **Searching…**. Once the list
is up the button is gone and the way back out, **Hide list**, sits at the end of that line
about your own materials — one line rather than a row of its own, which is what that row
was: a control at the far right of an otherwise empty band.

**Stop asking** puts the card away for good on this machine — the tooltip says so: *Hides
this for good for this machine.*

![The page Find starting values inside the Material library, with "Back to the library" at its top left. The card reads "This machine has no settings yet." with "Stop asking" beside it; under it the machine name, KH-5030 (emulated), Kind of laser "CO2 with a glass tube" and Tube power 80 W, and the line "None of the 20 materials in the library has a setting for it." with "Hide list" at its end. The list is open: where it comes from, the date of this copy and the CC-BY credit, the sentence that someone typed these values, "Starting values for 2 materials.", and then one block per material: "Berkentriplex" with an "Add" button and the rows "3 mm · Cut", "15 mm/s at 70%" and "3 mm · Engrave area", "400 mm/s at 25%", then "MDF" with its own "Add" and one row.](images/39-starter.png)

### When the machine has not said what it is

Without the kind of laser and the tube power nothing can be matched, so the card asks. The
heading is **How much power does this laser have?** when the kind is already filled in from
the model you picked in the wizard, and **What kind of laser is this?** when it is not. The
reason is behind the **Why?** fold above the fields:

> OpenKerf needs both to find settings that fit. A CO2 setting does not work on a diode laser, and the same percentage on twice the power burns too deep.

Two fields, **Kind of laser** and **Tube power**, and two buttons. **Save and search**,
in this window at the bottom right, records them and fetches in one go. **Power not known** is the other honest answer:

> Without the power OpenKerf only searches by kind of laser.

Both buttons need the kind. Without it they are greyed out with the reason *Choose the kind
of laser first.* — because an unknown kind matches nothing, and a fetch that then reports
an empty catalogue would be lying about the catalogue.

The same two fields are in the wizard, on the **Set up** screen, under **The laser** — see
[Getting started](getting-started.md#setting-up-the-machine). Both write the same place, so
filling one in fills the other.

> **This is why a machine that used to see everything now sees nothing.** Before this,
> the match skipped the power test whenever either side was silent, which is how an 80 W
> catalogue came to show all twenty-six of its rows to a machine nobody had described. A
> laser that has not said how strong it is now matches nothing at all until you fill the
> tube power in, or say you are not sure.

### When there are settings, but nothing has been burned

A machine can be full of settings and still have nothing to show for it, because every one
of them came out of a catalogue. Then the heading is

> Nothing has been tested on this machine yet.

with *Its 27 settings come from a catalogue and are not tested here.* and
the only answer that helps:

> Settings from a catalogue come from other people’s lasers. Burn a test grid to know what works on yours.

The button is **Burn a test grid**, not another fetch. On the last screen of the wizard that
sentence stands on its own, because the test grid window is not reachable from there.

### Fetching, one material at a time

The list is grouped by material, with an **Add** button per material and no button for all
of it. That is deliberate: one bulk tick-list is what put fourteen unwanted materials into
this library, every one of them bound to a machine nobody runs. The tooltip says what one
press does — *Adds the settings for {material} to the library, for this machine.*

Each row under a material shows the thickness and the operation, the values as
*16 mm/s at 55%*, and how much it is worth:

| Tag | What it means |
| --- | --- |
| **burned** | Somebody burned a test grid and read this off it |
| **starting value** | Somebody typed it. Nothing was measured. |
| **power not compared** | One of the two lasers never said how strong it is, so only the kind was compared |

Which rows are on offer at all is decided by the strength of the two tubes, and the band is
deliberately lopsided: up to **twice** your wattage, but no lower than **0.7** of it. A
setting off a stronger laser under-burns, and that costs you a sheet. One off a weaker laser
puts the same percentage into more energy than it was measured with, and that is char,
burn-through and flame.

When the catalogue has the same cut for more than one power, you get the one closest to yours:
a 60 W laser gets the 50 W value, an 80 W laser the 80 W one. A setting that somebody burned
goes before a starting point. When the power of your laser is not known, you get the value that
puts the least energy in. What you already have stays as it is and is not offered again; remove
a setting to be offered the closer one.

Where every row on offer is a guess, the warning is said once above the list rather than
tagged onto every row:

> Someone typed these values; they were not measured on a test grid. Burn a test grid
> before you trust them.

That is the honest state of the catalogue today: **no setting in it has been measured by
anybody.** All of them are starting points, looked up in tables that makers and workshops
publish. The note of each setting names them, and says so when there was none for that power.

When the machine has answered "Power not known" to the tube power, the same thing happens with the
power tag — said once, above the list: *The power of this laser is not known, so these only
match the kind of laser.*

### Where the rows come from, and who gets the credit

Above the list, one line says which of the two sources you are looking at, and it never
guesses:

- **These starting values come with OpenKerf.** — the set inside the app. You also see this when
  your copy of the catalogue is older than the app and has nothing for your power.
- *From the shared catalogue, downloaded on 22 Aug 2026.* — a copy fetched from the release.
- **The shared catalogue cannot be reached. These starting values come with OpenKerf.** —
  it tried and failed, and fell back.

A copy older than a month says **This copy is more than a month old.** with a **Download
again** button beside it. That is a button and not something the app decides for you:
going to the network costs up to ten seconds.

On the same line stands the credit, because CC BY means the credit is a condition of the
copy and not a footnote:

> Shared by {who} under {license}.

The names in it are the handles on the rows themselves — every entry in the catalogue
carries the handle of whoever wrote it down. That handle comes along on the way in: an
imported setting keeps it, and you can read it back in **Source and photo** under **Made
by**. Attribution dropped on the way in cannot be given back afterwards, and nobody can
see that it was dropped.

An entry OpenKerf does not understand is skipped and counted rather than thrown at you:
*2 entries in this catalogue could not be read and are left out.*

### Taking an import back

Every press of **Add** is stamped as one import, and every import can be undone. Right after
the press the card says what came in — *4 settings added for Berkentriplex.* — with
**Undo** beside it. Later, the same way out is in the provenance fold of any imported
setting: **Undo this import**, with

> Removes the settings from this import, and the materials from it that nothing else uses.

Afterwards the window reports both halves — *4 settings removed, with the materials from the same import.* and, where a material had to stay, *2 materials stay, because they are
still in use.*

An import you can undo is not a dump, and that is the whole reason a one-press fetch is
offered at all.

### When there is nothing to offer

A machine with settings it measured itself gets no card — and then, with the old window
gone, there would be no way to the catalogue at all. So one quiet line stays at the top of
this window:

**Search the shared catalogue**, with *See what others measured on a laser like {machine},
per material.* beside it. Pressing it opens the same list, with the same per-material
buttons. It is a door and not the offer coming back: nothing is fetched until you press, and
a card you waved away stays away.

### Offering one of your own

**Share in the catalogue** in a setting's menu goes the other way. It opens a panel under
the row, and the panel is the point: what goes into the catalogue is a public claim under
your own name, so you see it before anybody else does. When you press **Open proposal on
GitHub** it fills in a proposal in a new tab — *This opens a filled-in proposal in a new
tab. Nothing is shared until you send it.*

**Your handle, once.** Every entry in the catalogue names who offered it, and the panel
asks for that the first time, with the reason behind its **Why?** fold:

> The catalogue is shared under CC BY 4.0, so everyone who uses it must be able to name
> who made it. OpenKerf asks this once and keeps it on this computer.

`@yourname`, `yourname` and the address of your profile page are all read as the same
handle. It is kept beside the library and not in it, so a library you hand to a colleague
does not offer their settings under your name; afterwards the panel says *Shared as {by}.*
with **Use another name** beside it. Without a handle there is nothing to open: the tab
would hold a file the catalogue's own checks refuse.

**One of two labels, and never the wrong one.** The first line of the panel says which:

> This is shared as measured, from test grid {board}.

or

> This is shared as a starting value, not as measured.

A measurement needs a test grid with a name, burned on *this* machine, with an outcome
written down. Anything else is a starting point — a real answer, and the catalogue holds
both — and the panel says which of the reasons applies:

| The line you get | What it means |
|---|---|
| *These values do not come from a test grid.* | You typed them, or extrapolated them. |
| *These values come from the catalogue itself, from {id}.* | An imported setting, adjusted. See below. |
| *The result is not written down yet, so others cannot judge these values.* | The one question the app cannot answer for you. |
| *The test grid behind this setting is gone, so nobody can check the measurement.* | The test grid was removed after the setting was read off it. |
| *The test grid of this setting was burned on another laser.* | The setting was moved to another machine profile. |

**What came out of the material.** When the test grid is there and the outcome is not, the
panel asks for it in three fields — **The edge** (*Clean, not charred*, *Lightly charred*
or *Heavily charred*), **Cut through** and **Kerf** — and then this goes in as a
measurement:

> Fill this in to share it as measured. You only do this once per setting.

It is kept on the setting, so a second offer of the same row asks nothing, and it travels
in an exported library along with the test grids and their photographs.

**Nothing that came out of the catalogue goes back in as evidence.** A starting point you
fetched and then adjusted is still somebody else's guess, and moving it onto another
machine profile does not make it a measurement of that machine. Such a setting is offered
as a starting point that names the entry it leans on, whatever else is recorded about it.
Without that rule an 80 W guess, re-parented to a 60 W profile, would arrive in the shared
catalogue as a fresh entry for a laser nobody had ever measured.

It is refused when the machine behind the setting is not described:

> This setting belongs to a machine whose tube power is not recorded, so nobody else can tell whether it applies to theirs.

> This setting belongs to a machine whose kind of laser is not recorded, and a CO2 setting is not a starting point for a diode.

Which is the point: a speed and a power without the tube they were measured on — its
strength and its kind — is not usable by anybody else. Both are filled in under
**Machine profiles** in this window, or at the end of the setup wizard.

### When it goes wrong

The catalogue lives on the internet, and the fallbacks are stacked: the copy on this
computer first, the set inside OpenKerf after that. Only when there is neither does it
refuse:

> The shared catalogue could not be fetched, and there is no earlier copy on this computer. Check the internet connection.

A file that is not a catalogue at all gives *That file does not look like a setting
catalogue.*, and one written by a newer OpenKerf gives *The shared catalogue is made for a newer version of OpenKerf. Update OpenKerf
first.* — refused whole rather than half understood.

A laser that has said nothing about itself gets told so by name: *OpenKerf does not know how
powerful {machine} is, so it cannot tell which settings would suit it. Fill in the tube
power, or say you are not sure and see everything for this kind of laser.* And when the kind
is what is missing: *OpenKerf does not know what kind of laser {machine} is. A CO2 setting
on a diode is not a starting point.*

With nothing on offer for this laser the list says so plainly: **The catalogue has no
starting values for this laser yet.**