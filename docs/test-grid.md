# Test grids: finding the settings for a material

A test grid is a set of small squares, each burned at a slightly different speed and
power. You burn one, look at which square came out right, and OpenKerf turns that square
into a saved setting for that material. This page follows the whole loop: planning the
test grid, what lands on the bed, burning it, photographing it, aligning the photo, and
reading off the square you want to keep.

## Why you burn one

Speed and power are not properties of a material, they are properties of your machine on
that material: the same 3 mm birch cuts at one setting on a tired tube and at another on
a fresh one. A number somebody else wrote down is a starting point, not an answer.

The test grid is also evidence. Two weeks later you no longer remember what "25 at 60" was
about, but a plank with the values engraved beside the squares still tells you. That is
why the caption is on by default, and why the photo stays attached to the setting it
produced.

## Opening the window

The **Test grid** window opens from the tool rail on the left, from the button of the same
name. Coming from the material library it opens with the material already filled in: each
material heading there carries a **Make a test grid** link, and the row menu of a single
setting has **Make a test grid for {material}**.

If the sheet you are working on already has a material and a thickness, both fields start
filled in — the test grid is about the plank that is in the machine, so those two are not a
question any more.

A sheet without a material gets the one of the test grid you draw on it, and its thickness.
A sheet that already has another thickness stays as it is.

You use it on two different moments, so it has two views, side by side at the top:

- **Make a test grid** — set it up and draw it on the bed.
- **Read a burned test grid** — tap the best square and keep it, with a photo if you like.

Beside them stand the four steps of the loop with the one you are at marked: **Set up**,
**Burn**, **Photo, if you like**, **Keep the best square**. Step 2 happens on the Burn tab. The
button at the bottom right is always the next thing to do, and what you filled in stays when
you look at the other view.

**Make a test grid** starts with the material, the kind of layer and the two ranges, with a
preview beside them. **Saved recipes** and **Layout and extras** are folds; the second one holds
the thickness, the squares, the passes, the position, the caption and the code, and its summary
says how they stand now.

![The Test grid window over the bed: at the top the choice between Make a test grid and Read a burned test grid, with the four numbered steps beside it, a one-line lead and a closed fold of saved recipes. On the left the form with Material, Kind of layer and the two ranges, Speed (mm/s) from 5 to 25 in 4 rows and Power (%) from 40 to 80 in 4 columns, and the closed fold "Layout and extras" with the thickness, square, gap and passes behind its name. On the right a preview of a four-by-four test grid with power percentages above it and speeds beside it. At the foot "Suggest range" and the button "Draw 16 squares, 55.6 × 50.5 mm".](images/16-testgrid.png)

**Without an access code.** A read-only session cannot draw a test grid. The window then says:

> Enter the access code to make a test grid.

## Which quantity on which axis

Three quantities can be swept: **Speed** (mm/s), **Power** (%) and **Line spacing** — the
interval, in mm. Two of them go on the axes, **Rows, from top to bottom** and **Columns,
from left to right**; the third stays the same over the whole test grid and gets a field of
its own, labelled for instance *Speed (same for all squares)*.

The default is speed down and power to the right. Picking for the rows what is already in
the columns swaps the two, rather than refusing the choice.

Line spacing only takes part when you engrave an area. With **Cut** and **Engrave lines**
the head lays one line and there is no spacing between lines, so the option is not offered
for those operations. If you switch the operation back to cutting while the interval was
on an axis, that axis falls back to speed or power on its own.

**Passes** is deliberately not an axis. It applies to the whole test grid — it multiplies the
burn time of everything on it, and a test grid where each column had a different number of
passes is not a test grid you can read back. It goes on the caption instead, so you can still
place the plank in two weeks.

## The ranges

Each axis has its own block: **from**, **to** and **Steps** (in rows, or in columns).
The first and last value are exactly what you typed — that is the range you want to sweep.
The values in between are nudged to tidy numbers, so the test grid does not end up with a row
at 11.667 mm/s that you will never type again. When rounding would produce two identical
rows, the raw numbers stay.

**Suggest range** fills from and to for speed and power from what the library already
knows about this material, thickness and operation. It then says what it based that on:

> Range suggested on the basis of 3 existing settings.

or, when there is nothing to go on:

> There are no settings for this yet, so the range is wide.

**When it goes wrong.** The test grid is refused, and the reason appears beside the preview:

- from higher than to — *The speed at 'to' has to be at least the speed at 'from'.*
- fewer than two steps — *The number of steps speed has to be at least 2 — otherwise you
  vary nothing.*
- power above 100 — *Power cannot go above 100 per cent.*
- a line spacing above 5 mm — *An interval above 5 mm is no longer an engraving.*
- too many squares — *25×20 cells is too many; keep it under 400.*

While you are typing, the range is briefly invalid — you raise "from" and it is higher
than "to" until you fix that too. The preview does not go blank then. The reason appears
above it with:

> Below you see the last test grid that was possible.

## The size of the test grid

**Square (mm)** is the side of one square, **Gap (mm)** the space between two of them, and
**Passes (× per square)** how many times the head goes over each square.

A square of 8 mm with a gap of 2 mm and four steps each way gives a grid of 38 × 38 mm.
The test grid itself is larger than that, because the labels and the border burn too — the
preview reports the whole thing and says what the difference is:

> The squares take 38 × 38 mm; the rest is caption and border.

## What else goes on the test grid

Under **Also on the test grid** there are two switches:

- **Engrave the caption and the values** — on by default. The axis values are engraved
  beside the rows and above the columns, and the caption goes above that. Switch it off
  and the hint says why you would rather not: *Without a caption and values you cannot
  read later what you burned.*
- **Border around the test grid** — a line around everything, caption included. Off
  by default. *The border helps to align the photo.*

The caption and the border are burned in a layer of their own, called **Test grid labels**, at
a speed and power you set yourself: **Caption: speed** and **Caption: power** (or *Border:* when only the border
is on). They start at 80 mm/s and 30%. That layer does not join the sweep — it has to stay
readable whatever the trial does — and on a material other than plywood the default can
burn straight through your test grid.

**Caption** is your own line, up to 48 characters, for instance *test back side*.
OpenKerf engraves it with the material, the thickness, the operation, which quantity is
on which axis, the fixed quantity, the number of passes when it is more than one, and the
date. What you have already said yourself is not repeated: type "3MM Acryl Engrave" and
it will not add *Acrylic (extruded) · 3 mm · engrave* behind it. The words on the wood are in
the language the screen has when you draw the test grid; names you typed yourself stay as they are.

The caption never makes the test grid wider than its squares plus the row labels. It shrinks
until it fits, and only breaks onto a second line when shrinking further would make it
unreadable.

## A test grid that says who it is, and a tile you can keep

Two more things a test grid can carry, and both are switches under **Also on the test grid**,
below the caption and the border: **Add a QR code with the name** and **Cut the test grid
out of the sheet**. Both start off, so a test grid that has always been squares and a caption
stays exactly that until you ask for more.

Neither has ever been burned: not one test grid with a code or a cut-out has come out of a
machine, on any material. The form says so where you switch them on, and this page says it
here. The numbers below are measured on pixels and on MeerK40t's own cut plan, not on wood.
Read them as a starting point, exactly the way you would read somebody else's speed and
power.

What each one costs is on the form before you press anything: the strip of plank the code
takes, the seconds it adds and the module size it comes out at; and for the cut-out the
setting it found in your library, the four bridges, the size the tile comes off the sheet at,
and the seconds of cutting. What cannot be done is refused there too — a quarter of a second
after the switch goes on, beside the field that has to change, rather than after the button
with a plank already in the machine.

![The lower part of the test-grid form: the block Also on the test grid, with four switches. Engrave the caption and the values is on, Border around the test grid is off, and both Add a QR code with the name and Cut the test grid out of the sheet are on. Under the code switch: a Why? fold that says why it is there, the line naming the test grid (the name is minted per test grid, so it differs from yours), a Size of the code field reading 18, and what it costs — a strip of 20 mm below the squares, about 14 s of burning, dots of 0.62 mm. Under the cut-out: the rim is cut at 12 mm/s and 65%, 1× from the library; the cut runs 4 mm outside everything else with four bridges of 2 mm; about 23 s of burning. At the bottom, that no test grid with a code or a cut-out has been burned yet on any material.](images/43-board-extras.png)

### The code, and what it is for

Every test grid has a name of its own — eight characters, minted when the test grid is planned, kept
for as long as the row exists. Test grids that predate this round were given one too, so every
test grid in your library already has a name whether or not it is burned on the plank.

That name can be burned on the test grid as a QR code saying `OK1:7X4MQB2K`. When it is, the
same name goes on the end of the caption line in a form a person can read — `7X4M QB2K` —
so a test grid whose code is scuffed or badly lit can still be identified by eye.

The reason is a repair, not a feature. Of the thirty-two test grids in the author's own library,
**eleven are physically indistinguishable from another one** — same material, same square
size, same sweep, burned minutes apart. By the time the wood is off the machine, filing the
photograph is guesswork, and guessing wrong writes somebody else's numbers into a setting
that then carries the wrong photograph as its evidence. A test grid that says who it is takes
the guess out: photograph it, and the picture finds its own row.

The characters are Crockford's base32 — the alphabet without I, L, O and U, because those
are precisely the ones somebody mistypes off a plank, and the line printed in the caption is
meant to be read back by a person.

### How big it has to be, and why

**Size of the code** on the form is that number, and its default is **18 mm** square,
quiet zone included. That is not a round number picked for looks:

- A test grid name is always 21 modules of QR, **29 with the four-module quiet zone** the
  standard asks for — measured over 300 minted names, always exactly that, so the footprint
  of a code never changes.
- 18 mm over 29 modules is a **0.62 mm module**, which clears the rule of thumb that a
  module wants to be at least three kerfs wide.
- Of those 18 mm, 4.97 mm is quiet zone and the pattern itself is 13.03 mm. That margin is
  what keeps the caption, the squares and the rim out of the pattern — and it is not what
  makes the code readable in a photo, which an earlier version of this page claimed. On a
  simulated photograph of a code with **nothing** around it, no quiet zone never decoded
  (0 of 20 at 3, 6 and 12 pixels per module) while two modules and four both read 20 of 20;
  on a photograph of the same code **on a plank**, even no quiet zone read 20 of 20,
  because the unburned wood around it is the quiet zone.

How big it has to be in the *photograph* was measured on a simulated one: the code rendered
from the millimetres the laser gets, stamped on a 300 mm plank with the test grid's own sixteen
squares beside it, turned 5°, blurred, speckled and saved as JPEG at quality 85 — forty
different names at each size, read back through the same two decoders and the same retry the
app uses. Rendering it instead through the 167 dpi bitmap the machine really rasterises
moves none of the rows.

| The photograph is | Pixels per module | Names decoded |
| --- | --- | --- |
| 1200 px across | 2.5 | 0 of 40 |
| 1600 px across | 3.3 | 16 of 40 |
| 2000 px across and up | 4.1 and up | 40 of 40 |

Any phone takes a 2000 px picture. What does *not* work is the 1600 px copy that travels
with a contribution — so a code is read off the upload, never off a downsized copy.

The blur is what decides those bottom two rows: leave it out and 1200 px decodes as well.
That is worth saying because an earlier version of this page printed a far kinder pair for
them (34 and 36 of 40), measured without it — which describes a screen and not a plank.

Which decoder matters as much as the size: on the same photograph the plain OpenCV detector
read 1 of 20 where the Aruco detector read 19 of 20, so OpenKerf asks Aruco first and keeps
the plain one as the fallback for an older OpenCV. It is the photograph that defeats the
plain detector and not the test grid's own dark squares — take the sixteen squares out of the
picture and it reads no better; take the blur, the tilt and the JPEG out and it reads every
one.

Below 14 mm the code is drawn with a warning — *A 13 mm code has 0.45 mm modules;
photograph the test grid from close by, or make the code bigger.* — and below 12 mm it is
refused outright:

> A board code smaller than 12 mm cannot be read back; 11 mm was asked for.

A code that cannot be read is not a smaller version of the feature; it is burn time and a
test grid that still cannot say who it is.

### Where it goes on the test grid, and what it costs

Bottom right, outside the squares, in a strip the test grid grows for it: the code plus a 2 mm
gap, so 20 mm of extra test grid at the default size. Growing the test grid rather than fitting the
code inside it is what makes the bed check, the outline and the cut-out cover the code without
being told about it. Bottom right because the caption and both sets of axis labels are up in the
top-left corner, which makes it the only corner with nothing else burning near the quiet
zone, and because it is outside the block of squares you drag the four alignment handles
onto.

It burns in an area layer of its own, called **Test grid code**, at 167 dots per inch and at the
caption layer's own speed. Both of those are pinned rather than settable, and the reason is
arithmetic: at MeerK40t's default 500 dpi the same code costs 46.4 s, which nearly doubles
a small test grid. At 167 dpi — 0.15 mm a line, about four overlapping lines across a 0.62 mm
module — it is 15.8 s.

It has to be an area layer. A line layer traces outlines and never looks at a fill, so
the same 212 filled modules come out of the machine as 212 little outlines with unburned
wood inside each one, and nothing on earth reads that. Measured through MeerK40t's own
plan: one raster object against 848 cut objects. Where nothing can turn an area into laser lines, the
code is refused rather than drawn:

> This engine cannot burn a raster layer, so it cannot burn a board code either. Leave the code off, or install a rasteriser.

Measured on a four-by-four test grid through the real cut plan: **56.9 s and 17 layers** plain,
**73.8 s and 18 layers** with the code.

A test grid of small squares can run out of room for it, and that is said while the numbers are
still on screen rather than after the button:

> A 18 mm code does not fit beside 12 mm of board; use bigger or more squares, or a smaller code.

### Reading it back off a photograph

With a code on the test grid, a photograph does not need to be told which test grid it is of. There
is a route that takes a picture with no test grid named — it decodes the code and files the
picture against the test grid it names. And the ordinary per-grid upload now refuses a
photograph whose code names a *different* test grid of your library:

> The code in this photograph says board 7X4M QB2K; you picked R8KA C1HX. File it under 7X4M QB2K, or pick that board here.

That is the mix-up the whole thing exists for, and it is the one mistake that cannot be
repaired later: the picture would sit under a row it is not of, and every setting drawn from
it would carry it as evidence.

Three more answers, because each sends you somewhere else: no code in the picture — *No code
was found in this photograph. Choose the test grid it belongs to yourself, or photograph the code
more squarely.*; a code this library does not know — *The code in this photograph says test grid
7X4M QB2K, and this library holds no test grid of that name. It belongs to another library, or
the picture caught a code that is not a test grid.*; and two test grids in one photo — *This
photograph holds the codes of more than one test grid (7X4M QB2K and R8KA C1HX). Photograph one
test grid at a time, so the picture is evidence for the test grid it is filed under.*

Reading a code needs OpenCV, which is not part of MeerK40t's own installation. Without it
the test grid still burns its code and everything else still works; only the reading back is
gone, and it says so: *Reading codes from photographs needs OpenCV. Install it beside the
engine with 'pip install opencv-python-headless'. Choose the test grid yourself for now…*

A code that reads back but names nothing in this library is deliberately left alone: eight
characters of that alphabet is not a rare thing for a stranger's QR sticker to survive, and
blocking a perfectly good picture over one in the corner of the photo would be worse than
ignoring it.

![The bed with a test grid drawn on it: four rows of four squares with the power percentages above the columns and the speeds beside the rows, and the caption across the top — "Cut trial", the material, the thickness, the operation, which way the two axes run, the date, and on its own last line the test grid name 7X4M QB2K. Below the squares, at the bottom right of the test grid, a QR code.](images/41-board-code.png)

### Cutting the tile loose

The other thing a test grid can carry is a cut around itself, so the finished test grid comes out of
the sheet as a tile you keep — flat, photographable, filable in a drawer beside the others.

What it draws is one rectangle **4 mm outside everything else on the test grid**, in a cut layer
of its own called **Test grid cut-out**. Four millimetres and not the two the engraved
border uses, because the engraved border *is* the test grid's outer box — a cut at the border's
own padding would run along that border. Four is also a rim you can hold, and one that survives
the char of its own cut.

That margin is what *does the test grid fit on the bed?* is now measured on. It has to be: on the
default form the test grid's own left edge sits 0.4 mm from the edge of the bed, so a cut-out
asked for there would run 3.6 mm off the bed while every number on the form said the test grid
fitted. Without a cut-out the two rectangles are the same and nothing changes.

**The tile hangs on four tabs until you snap it out.** Four gaps of 2 mm, one in the middle
of each side, through MeerK40t's own bridge mechanism — so the cut plan, the time estimate
and the stream to the machine all get the gaps for free. They are not optional, and that is
the point of the layer order: a tile that comes free while the sweep is still running
shifts, and the rest of the squares then burn on a moving target. That is a test grid you cannot
read and material you cannot get back.

For the same reason the cut layer is created **last**, so it burns last — and it is moved to
the end again every time another test grid asks for one, because creation order alone gets a
*second* test grid wrong: test grid one's tile would come free while test grid two is still being
engraved.

The rim is cut with a cut setting from your own library, for this material, this thickness
and this machine — the one you used most recently. It is refused when there is none, rather
than guessed:

> There is no cut setting for this material

with the thickness named when there is one, and the thicknesses you *do* have listed after
it. Guessing here would cut the rim at a speed nobody has ever burned, on the very plank
whose purpose is to find out what that speed is. A cut setting for another thickness is not
offered either: half-cutting the rim leaves the tile in the sheet with a crack line through
it, which is worse than not cutting at all. Cutting loose also needs a material at all:
*Cutting the tile loose needs a material, so its cut setting can be looked up.*

Measured on the same four-by-four test grid: **109.9 s and 19 layers** with both the code and
the cut-out, against 73.8 s with the code alone and 56.9 s with neither. A rim is not free.

One thing worth knowing before you use it. On a loose tile the most obvious rectangle in the
photograph is the tile's own edge, roughly 20 mm outside the squares — and dragging the four
alignment handles onto *that* puts every square in the wrong place without a word of
complaint. So a test grid you intend to cut loose is a test grid that wants a code on it.

![The bed with a test grid drawn on it and a rectangle around the whole test grid, four millimetres clear of it, with a small gap in the middle of each of its four sides. In the Layers tab beside it the test grid with its 16 squares, chosen, and then three layers, in burn order: "Test grid labels" with the caption and the values, then "Test grid code", and last "Test grid cut-out" at 12 mm/s and 65% — the cut setting looked up from the library rather than guessed.](images/42-board-tile.png)

## Where the test grid lies

**Measure the position from** offers **The top left corner of the test grid** or **The
centre of the test grid**. On a fresh sheet the corner is handier; on an offcut you know
where the middle of your piece of wood is, not where the corner of a grid you have not
seen yet should go. The two fields below it change name with the choice: **Start X** /
**Start Y**, or **Centre X** / **Centre Y**.

Both refer to the whole test grid, captions included. That matters, because the row labels are
engraved to the left of the squares and are as wide as their longest value — at
three-digit speeds a good 17 mm.

**When it goes wrong.** If the test grid starts off the bed on the left or the top, the
preview says so, with the numbers you need to fix it:

> The test grid starts at -3, 20 mm. That is outside the bed. The labels of the rows need
> about 17 mm on the left. Move the start point to the right or down, or switch off the
> caption.

A grid does not go on top of what is there. As long as you typed no place yourself, it looks
for a free spot on the sheet, beside your drawing or the grid before it, and says so:

> It goes on a free spot, beside the other work.

A place you typed is left as it is. When something lies there already the preview warns, with
the button **Find a free spot** below it:

> This lies on top of other work on the sheet, and both would burn.

On a sheet that is full there is no such button, and it adds: "There is no free spot of this
size on the sheet."

And if the test grid runs off the bed to the right or below, drawing is refused outright — the
head cannot get there at all.

## Reading the preview

The panel on the right shows the test grid as it will come out: the number of squares, the
size of the whole test grid, the burn time, and a picture with the axis values where they will
be engraved. The decimal mark is that of your language, on the screen and on the wood.

Darker means more burning. The legend underneath names the axes, the fixed value, and
which corner goes deepest — worked out from the values, not assumed, because with freely
chosen axes it can be any corner:

> Rows: speed in mm/s. Columns: power. Darker burns more; top right burns deepest.

The burn time is worth a look before you press the button:

> Burning takes about 3 min 20 s, without the captions.

With line spacing on an axis that number can multiply quietly: a row at 0.05 mm lays six
times as many lines as a row at 0.3 mm, and nothing else on the form shows that.

## Recipes: settings you keep

Two ways of not filling the same form in every week.

**Last time.** Choose a material and OpenKerf fills the form with the settings of your
previous test grid for that material:

> These are the settings of your last test grid for this material (20 Aug, #32). You can
> change them.

**Recipes**, at the top of the window, are named settings — for the case where one material
needs two of them, cutting beside engraving. Pick one from the **Recipe** list and the form
fills; **Save recipe…** opens a name field (*Name, for example birch 3 mm cut*) and
**Remove** removes the chosen one. A recipe holds everything on the form except the
caption, which belongs to one test grid. With a material chosen it belongs to that material and
a recipe of the same name is overwritten; without one it becomes a recipe for all
materials.

## Drawing it, and burning it

The main button names what it is about to do: **Draw 16 squares, 57.9 × 58.3 mm**.

Without a material it reads **Draw without a material**, with the warning above it. It stays
the highlighted button — it is still the step's way forward — and its own words say what you
give up:

> You can draw without a material, but you need one to save a setting.

The warning also closes the gap: a field beside it (*New material, for example birch
plywood*) and **Add and choose** add the material without leaving the window.

Once the test grid is drawn the window says what comes next, in the order you do it:

> Test grid #33 (7X4M QB2K) is on the bed
>
> 16 squares, as one group. This is what comes next:

1. "Put the material in the machine."
2. "Show the outline, to see where the test grid lands." The button **Show outline** beside it
   sends the head round the test grid with the laser off, and not round what else is on the bed.
3. "Go through the check on the Burn tab and start there."
4. "Come back here when it is burned, and tap the best square."

The number is what OpenKerf calls the grid; the eight characters are its name on the wood. Both
stand wherever a grid is named.

> The head is tracing the outline. Is your sheet in the right place?

**Go to the check** closes the window and opens the Burn tab with the check for this test grid.
Nothing burns until you press **Start now** there, the same as for any other job.

A job is everything on the bed, so the check also counts what is not the grid: "There are 5
other shapes on the bed, and they burn too." **Leave the others out** switches the layers of
those shapes off. They stay on the bed, and **Switch them on** in the same check brings them back;
so does one undo.
A shape that shares its layer with a grid is counted and cannot be left out this way.

When it has burned, that tab offers **Read the test grid**, which brings you back here at step 3 with this
test grid open. See [Burning](job.md#starting-two-taps-never-one).

**Set up another one**, a quiet button at the bottom left, puts you back at the settings for the
next test grid. It does not draw straight away, and it finds a spot beside the first.

What you filled in stays when you close the window, until the grid is drawn or the page is
loaded again.

**When it goes wrong.** Starting is refused when part of the test grid is off the bed:

> 2 shapes lie outside the bed. Set Start X or Start Y higher and draw the test grid
> again.

Off the sheet is a warning in the check rather than a block — the head gets there, there is
simply no material.

## What lands on the bed

The test grid is one group on your sheet, with each square in a layer of its own — that is what
makes the sweep possible, because every square needs its own speed and power.

![The bed with a burned-in test grid drawn on it: four rows of four red squares, the power percentages 40%, 55%, 75% and 90% engraved above the columns, the speeds 8, 12, 16 and 20 mm/s beside the rows, and above it the caption: the material, the operation, which way the two axes run, and the date the test grid was drawn](images/17-testgrid-board.png)

In the **Layers** tab the whole test grid is one row, **Test grid 33**, with *16 squares*
underneath. Choose that row and the edit area under the list shows the squares, each with its
own tick box and its speed and power, so you can leave part of the test grid out of the job.
**Remove test grid** takes the group and all its layers off the sheet; the stored grid
stays, with its photo and everything that came out of it. Removing all layers leaves
the test grid alone as well — the confirmation says *Test grids stay.*

## Reading it from the wood in your hand

Choose the test grid under **Read a burned test grid**, and its squares stand on the screen as
they lie on the material, with the speed and the power along the edges:

> Hold the test grid as it lay in the laser, and tap the best square.

The squares are drawn darker where more is burned. That is a drawing to find your way by and not
a prediction: the wood in your hand decides. **Save as setting** keeps the square you tapped. A
photo is not needed for that. **Add a photo** is there when you want to see later what the numbers
come from.

![A test grid without a photo: the squares as they lie on the material, with the power along the top and the speed down the side, and one square chosen, with its speed and power in a chip under it.](images/44-board-readback.png)

When the grid was drawn without a material or a thickness, the page asks for it first, because a
setting belongs to both: *What did you burn it in? A setting belongs to a material and a thickness.*
Wrong choice? **Change** beside it puts it right, until a square is saved as a setting.

## Photographing the test grid, and finding it back

With several planks on the bench the photograph finds the right one by itself. The button is
**Read a photo**:

> Take a photo straight from above, with the code in view. OpenKerf then
> finds the right test grid.

Hand over the picture and that is the whole of it: the code says which plank it is, the
photograph is filed against that test grid, and the test grid opens with its corners ready to be
aligned. It answers by name, so you can see it took the one you meant:

> This is test grid {name}. The photo is saved with it.

The same door stands in the material library, under **More** as **Read a photo of a test grid**, because that is where
somebody with a freshly burned plank goes first, looking for the settings it was burned
for.

**When there is no code to read.** A test grid burned before this existed, a code photographed
too small, or an installation without OpenCV: then pick the test grid under **Or choose it from the list**, and the
refusal on screen says which of those it was and adds *Choose the test grid from the list
instead.* Each line in that list leads with the test grid's own name when it has one, followed
by the date, the material and the operation, and then *· with photo* or *· no photo yet*.
Type into the box above it to narrow the list — the name off the caption, the material,
the thickness or the date all work, and a name is the quickest of the four: *7X4M* is
enough. Nothing matching says so — *No test grid matches walnut.* — and the test grid you have
open stays in the list even while the filter would hide it.

**Add a photo** takes one from the camera or from a file. On a tablet it opens
the camera straight away, so the shot can be taken at the machine.

**When it goes wrong.** An empty file or a failed upload gives *Saving the photo failed.*
Taking another shot is **Another photo**, which replaces the one that is there.

## Aligning the photo on the test grid

A photo of a plank is never a tidy crop — you stand at an angle over the machine, and the
test grid is half in view. So the overlay of squares has to be told where the test grid is:

> Drag the four corners to those of the test grid

Four round handles sit on the photo, one per corner. Drag them onto the corners of the
burned grid — the outermost corners of the squares, which is where the border comes in
handy. The overlay follows the perspective, so a test grid photographed at an angle still gets
its squares in the right place. The handles also take the arrow keys, in small steps, and
shift for larger ones.

**Alignment is done**, the button at the bottom right, puts the overlay to work. **Align photo**
at the bottom left goes back to the corners. The alignment is stored with the test grid and
not with the browser, so you can align on the desktop and point out the best square on the
tablet beside the machine. A fresh photo starts in aligning mode, because that is the first
thing that has to happen.

**When it goes wrong.** *The alignment was not saved.* — or, with OpenKerf unreachable,
*The alignment was not saved: there is no connection.* The corners are then still where you
put them on screen, but they are not stored.

## Reading off the best square on a photo

With the overlay in place, the readout in the corner of the photo says:

> Tap the best square

Point at a square and it tells you what you are looking at — *row 2, column 3 · 12 mm/s ·
75%* — so you never choose blind. Tapping picks it; tapping again lets it go. Picked
squares appear as chips under the photo, and **No square chosen yet** stands there while
there are none.

**Save as 2 settings** saves them. One square gives **Save as setting**.

> 2 settings saved with Acrylaat (geëxtrudeerd), in the material library.

The squares a setting has already come out of stay marked on the photo, with the line **Saved
as setting:** and a chip with a check per square beside it. Pointing at a chip lights the
square up on the photo, and the line under the chips says so: *Point at one to see its
square on the photo.*

**When it goes wrong.** **Save as setting** stays off as long as the material or the thickness of
the test grid is not known; the page asks for them at the top. A failure on the way out gives *Making the setting failed.*

## What the setting carries with it

The setting that comes out of a square is not a bare speed and power. It carries the
material, the thickness, the operation, the machine it was burned on, the number of passes
and the line spacing — burn it again with one pass where the square had two and you notice
that on material.

It also carries where it came from. In the material library it wears a green **Tested**
badge, and its detail lines read *Tested. Burned and judged on a test grid.*, the machine
it was made on, and the test grid itself: its number, when it was burned, and which square was
picked. Beside that sits the photo of that test grid with the square outlined:

> These values come from the marked square: row 2, column 2.

If the test grid was never aligned, the outline is a guess and says so: *The mark is
approximate, because this photo is not aligned. Align it for an exact mark.* Without a
photo there is nothing to show: *There is no photo of this test grid yet.*

![The Material library with a setting of Berkentriplex unfolded: 3 mm, Cut, 16 mm/s, 75%, a green Tested badge, the lines Source "Tested" and "Burned and judged on a test grid", Machine KH-5030 (emulated), Test grid with its number and the square that was picked, and Air assist on. To the right the line "There is no photo of this test grid yet." with "Add a photo" under it.](images/15-library-preset.png)

The other badges say the opposite in one word, and what each of them means is in
[The material library](library.md#where-the-numbers-come-from). That is the point
of the whole loop: to end up with the green one.

## An area grid where OpenKerf cannot burn areas

Sweeping the line spacing means engraving an area, and that means turning it into laser
lines. MeerK40t on its own cannot always do that: its converter lives in its
desktop interface, and without it the shapes of an area layer are silently dropped during
planning. The test grid then comes out of the machine blank — not faint,
blank — and the time estimate for it reads zero.

OpenKerf carries its own converter for exactly this reason, so nearly always such a
test grid burns. Where it is missing, the wording is:

> OpenKerf cannot burn area layers here, so a test grid of areas stays blank. Choose
> Engrave lines or Cut.

A sentence like it appears in the check of the Burn tab for an ordinary design, naming
the layers it applies to — see [Burning](job.md#the-layer-table). If you meet it, either
sweep speed against power in **Engrave lines** or **Cut**, or burn that particular test grid
from the wxPython interface.
