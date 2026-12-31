# Layers: what the laser does with a shape

A shape on the bed is only a drawing. What the machine does with it — cut it
through, engrave a line, sweep an area away — is decided by the layer it sits in.
This page covers the Layers tab in the panel on the right, the colour strip under
the bed, and every setting a layer carries. Some of those settings only appear
when your machine can actually do them; that is said where it applies.

## What a layer is

A layer is one operation with settings of its own: a speed, a power, a number of
passes and a colour. There are four kinds:

| Kind | What it does |
|---|---|
| **Cut** | Follows the outline of your shape and goes through the material |
| **Engrave lines** | Follows the outline too, and stays on the surface |
| **Engrave area** | Sweeps the inside of the shape, line by line |
| **Dots** | Burns single points |

**Dots takes only points, and nothing else.** That is MeerK40t's rule, not ours:
a Dots layer burns one spot at a time, so a rectangle in it would have no meaning.
Put a shape in one and it says so rather than swallowing it, and the shape stays in
the layer it was in:

> This layer cannot hold these shapes, so nothing was changed.
> Dots takes only points; Cut and Line engrave take no images.
> Choose another layer.

The points themselves come from the **Point** tool in the rail; a fresh point lands
in a Dots layer of its own accord, because no other kind will hold it.

The same shape can sit in more than one layer. That is not a mistake in the
drawing — it means the shape is burned once per layer. On the bed the shape is
drawn in the colour of the topmost layer it belongs to.

A shape in no layer at all is drawn as a dotted grey outline, and the Edit tab
says **in no layer**, with the tooltip **This shape is not burned**. Nothing
happens to it during a job.

A shape whose layers are all switched off is a different case with a different way
out: switch the layer back on. The Edit tab keeps the layer chip, colours it amber
and puts **switched off** under the name — the same three words the layer's own row
carries, and the same three the check puts across that layer's row.

Before you have made any layer, the Layers tab is one sentence and one button:
**Nothing burns until you add a layer.** and **Add layer**.

## The layer list

![The Layers tab. At the top "Poplar plywood, 3 mm" with Change. Then a table under the headings Layer, mm/s, %, × and On: four numbered layers, each with its name and its kind, its numbers and a switch. "Fine lines" is grey, its switch is off and it says "Lines, off". Under the list "Add layer", and at the bottom the edit area of "Outline", the layer in the colour for new work.](images/09-layers.png)

The tab has three parts, from top to bottom: the material of the sheet, the list
of layers, and the settings of the layer you chose.

**The material** is what this sheet is made of and how thick it is, with
**Change** beside it. It is the same material as in the top bar. Without one it
reads **Choose material**.

**The list** is a table. Every layer is one row: its number in its own colour, its
name with the kind of layer under it, the speed in mm/s, the power in per cent, the
number of passes, and the switch that says whether it burns. The number is the
burn order: layer 1 goes to the machine first.

The line under the name is the kind of layer, with what is special about it behind
the kind:

- **Lines, off** — its switch is off, so it does not burn;
- **Area, empty** — there is no shape in it, so it will do nothing;
- **Cut, hidden** — it burns, but you do not see it on the bed.

A long name is shortened in the middle, so that both its beginning and its end stay in
sight. Hold the pointer on it for the whole name.

A layer you have not named goes by its kind: **Cut**, **Engrave lines**, in your own
language. Under that name stands the number of shapes in it. As soon as you type a
name, that name stays as you typed it.

On a tablet the column with the passes is not there. A layer with more than one
says so under its name: **Cut, 3×**.

**The edit area** at the bottom belongs to the row with the tint. Press a row to
choose it: the edit area changes and no row moves. Press a number in a row and the
cursor is in that field at once. With the keyboard, the arrow keys go from one name
to the next, and Enter on the row that is already chosen goes to its speed.

The row you choose is also **where your next drawing goes**: its colour becomes the colour
for new work in the strip under the bed, and a click in that strip chooses the layer in the
list. So there is one layer in hand, and both show the same one. Selecting shapes on the bed only
shows you their layer; when you let go of them the list goes back to the layer in hand. A
shape you draw with an **Area** layer in hand goes in that layer and gets a fill at once,
and so does a text. A line, or a text in a font of single lines, has no inside to fill and is
engraved as a line. When two layers share a colour, the one you chose last counts.
What a layer cannot hold goes in a layer of its own: a rectangle does not fit in a photo
layer or a Dots layer, so choosing one of those leaves the colour for new work as it was.

Right-clicking a row, or the **⋯** in the edit area, opens the menu of that layer:
**Select its shape**, **Put selection in layer**, **Burn this layer**, **Show on
the bed**, **Burn earlier**, **Burn later**, **Choose material setting…** and
**Remove layer**.

The **⋯** in the heading of the list is about all layers at once: **Sort by burn
order**, **Remove empty layers** and **Remove all layers…**

**When it goes wrong.** Without an access code the panel does not edit anything. The table
is then plain text: there is no switch, only the words **not burned**, and there is
no edit area. The Edit tab says **Enter the access code to edit.**

## Getting a shape into a layer

There are four ways, and they are not the same verb.

- **The colour strip under the bed.** Select one or more shapes and click a
  colour: those shapes move to the layer of that colour, and out of the layers
  they were in. Without a selection the same click sets the colour for what you
  draw next, and chooses the layer of that colour in the list.

  The strip is the ten palette colours, and behind them any layer colour that is
  not one of the ten — a file you import brings its own colours along. Those extra
  swatches sit at the end, so a layer in an imported colour keeps its own swatch
  with its layer number on it, and the ten stay where you learned them.
  The layer of a photo, of filled areas or of points that comes with your work also gets
  a colour from outside the ten: so a click on red keeps meaning a layer for lines. A
  layer keeps its colour, whatever you add before it. A layer that cannot hold the
  selected shapes refuses them, and they stay where they were.
- **The edit area.** With something selected, the edit area has a button **Put
  selection in layer**. When the whole selection is already in it, the button reads
  **Take out the selection**. Putting in **moves**: the shapes leave the layers they
  were in, in one step that one undo takes back. What this layer cannot hold stays
  where it was, and the panel says so.
- **Right-click a shape → Layer.** The submenu lists the existing layers as
  checkmarks, because a shape may sit in several. A checkmark adds, so this is the
  way to burn one shape in two layers on purpose. Under them are three rows that do
  something different: **Cut layer only**, **Line layer only** and **Area layer
  only**. Those also take the shape out of every other layer.
- **Nothing at all.** An imported drawing arrives in the layers MeerK40t finds
  for it, by colour. A black line often lands in an area layer, which is why the
  "only in" rows exist.

After an "only in" row the Edit tab says what happened, for example
**3 shapes into a new layer “Cut”, taken out of 2 assignments.**

Select something on the bed and the list shows where it is: a tick at the end of a
row means the whole selection is in that layer, a dash means part of it. The edit
area goes along to the first of those layers.

The Edit tab always shows which layers the current selection sits in, as coloured
chips carrying the layer's number and its name, so it matches both the number beside
the shape on the bed and the number in the list here.

## Speed, power and passes

![The Layers tab with the last layer, "Outline", chosen. In the edit area its number and name, "3 shapes" and the ⋯, the four kinds Cut, Lines, Area and Dots with Cut chosen, and the fields Speed, Power and Passes. Under them: "Your setting for this material: 14 mm/s, 60%" with "Use".](images/10-layer-detail.png)

The three fields stand in the edit area: **Speed** in mm/s, **Power** as a
percentage up to 100, **Passes** as a whole number from 1. Type, and press Enter or
go somewhere else: that is all. A comma and a point both work as the decimal mark.
Escape puts the old number back. A field left empty, or with zero in it, keeps what
it had.

A number belongs to the layer you typed it for. Choosing another row right after
typing does not move it along. When the edit area goes to another layer by itself,
because something changed in another window, a number you had not finished is let go.

Changing speed or power also writes the memory for that layer's colour, so the
strip under the bed reports the new figures at once.

On a Ruida every layer burns at its own speed, the first one included. MeerK40t
wrote the first layer of a job at its default of 10 mm/s — measured in the file: all
465 cuts of a 150 mm/s engraved area at 10 mm/s — and OpenKerf now gives the
controller each layer's speed itself. An area burned at 150 mm/s on the KH-5030
afterwards came out evenly light.

### The setting your library knows

A new layer starts with the setting of the material on the sheet, when your library has one
for this kind of layer. A file that brings its own speeds and powers keeps those. After that
the values are yours: choosing another material changes no layer by itself. **Use on {n}
layers** on the page **What is in the laser?** does it for all of them at once.

When the sheet has a material and a thickness, and your material library has a
setting for exactly that — this machine, this material, this thickness, this kind of
layer — it stands under the fields with **Use** behind it. The first words say how
much it is worth:

- **Tested on this material:** measured on a test grid, or burned in a job that you said came
  out well, with exactly these numbers;
- **Your setting for this material:** you typed it in yourself, or changed a tested
  setting afterwards;
- **Starting value, not tested here:** imported or estimated. Test it on a scrap.

The line names the passes as soon as the setting or the layer has more than one.
For an area it also names the DPI, when the setting has a line spacing of its own.
**Use** puts all of that on this layer. When the layer already has those values there
is a tick instead. No line means that the library has
nothing for this thickness; it does not offer you the setting of another one.

To look further, **Choose material setting…** in the **⋯** menu opens the material
library with **Use for** already pointing at this layer, so finding the setting
and pressing **Use** is all that is left. The other direction works too, and is
the one to use when you are comparing: open the library yourself and pick the
layer there.

## Name, colour and kind

The name in the edit area is a field: press it and type. The number beside it opens
the ten colours a layer can have. They are the colours of the strip under the bed.

The four buttons under the name change the kind of layer: **Cut**, **Lines**,
**Area** and **Dots**. The shapes, the speed, the power and the passes stay, and so
does the layer's place in the order. You do not have to remove the layer and assign everything
again.

A kind that cannot hold what is in the layer is grey, with the reason in the tooltip:

- **This layer has shapes. A Dots layer burns only separate points.**
- **This layer has points. Points can only be burned as dots.**
- **This layer has an image. An image can only be burned as an area.**

So emptying a layer stays your decision. An empty layer can become any kind, since
there is nothing to lose.

## More settings

**More settings** in the edit area holds what you need less often, and only what
this kind of layer can do on this machine. When there is nothing, it is not there: a
cut layer on a Ruida has no more settings. Closed, it shows the most important ones,
such as **500 dpi**.

### Engraving an area

- **DPI** — how close the lines of the sweep are, between 10 and 2000, 500 by
  default. Raising it costs time in direct proportion. A photo has a DPI of its own as
  well; the number you set last, here or on the photo, is the one that burns. Set here it
  holds for every photo in the layer, and for each one you add later. When they differ, the field is empty and says so:
  **The DPI differs per image. A number here applies to all.**
- **Overscan** in mm — how far the head runs past the edge before it turns,
  between 0 and 50, 0.5 by default.
- **Engrave back and forth** — burn on the return sweep as well.

One thing to know about these layers: a shape with no fill only burns its outline
there. A closed shape you draw in an area layer has a fill already. For the others, a drawing
from a file for example, the right-click menu has **Fill**, explained as **An area layer
then burns the whole area, not only the outline**. The estimated time does not
change when you fill a shape — the head sweeps the box around it either way —
which is exactly why a shape without a fill is easy to overlook.

**When it goes wrong.** If OpenKerf cannot turn areas into laser lines, the Burn
tab says so before you start, with the layer's name and the advice to make it a line
or cut layer. The clock then counts zero for that layer. The full wording is in
[Burning](job.md#the-layer-table).

### Drop per pass — needs a Z axis

**Lower the head per pass** only appears when your machine has a Z axis MeerK40t
can move. On a Ruida controller it is not there, because it would do nothing. It
takes a value in mm, in steps of 0.1, between -20 and 20; positive is lower,
negative higher.

Underneath it says what will happen. With the field at zero: **Every pass is at
the same height.** With more than one pass: **{passes} passes, each {step} mm
lower. Afterwards the head goes back to its starting height.**

**When it goes wrong.** Set a drop on a layer that burns a single pass and the
line reads **This only works with two or more passes.** If the machine has no
movable Z axis at all, the field is absent, and an attempt from outside the app
is refused with **OpenKerf cannot move a Z axis on this machine. Switch on the Z axis in
the machine settings, or leave this field empty.**

### Air assist — needs a command on the machine

**Air assist for this layer** also appears only when your machine really has a
command that switches the blower. Where it is missing, the machine has no method
set up that drives one; a Ruida has none, so it is not there. When it is on, the
closed line says **air**.

Off means off, not "leave it": a layer that burns after a layer with air assist
really shuts the blower.

**When it goes wrong.** Refused from outside the app with **OpenKerf cannot switch the air assist of this machine. Choose in the machine
settings first how it is switched.**

## Order, and why it matters

The list is the burn order, top first. Engrave before you cut: cut the outline first
and the workpiece can drop out of the sheet before the lettering is on it.

When a layer that cuts stands above one that engraves, a line above the list says
so: **Cutting comes before engraving.** with **Sort by burn order** beside it.
That puts the areas first, then the lines, then the dots, and cutting last. Layers
that are empty or do not burn do not count.

To change the place of one layer:

- drag its number up or down. The list scrolls along at the edges;
- or put the focus on the number and press the arrow keys;
- or use **Burn earlier** and **Burn later** in the menu of the layer.

**When it goes wrong.** The rows in the menu switch off with the reason in the
tooltip: **This layer already burns first**, **This layer already burns last**, and
for the whole list **The layers are already in burn order**.

## Burn along, and hiding a layer

These are two different things, and the panel keeps them apart.

**On** in the list is the switch that decides whether a layer burns; the menu calls
it **Burn this layer**, explained as **When this is off, the layer is not burned**.
Switched off, the row turns grey and says **off** behind its kind, and the shapes are
drawn dashed and faint. This is part of the job: it stays with the document.

**Show on the bed**, in the menu of the layer, is only a way of looking. Its
explanation says **Changes only what you see, not what burns**. A hidden layer
keeps burning; the row says **hidden** so you cannot mistake one for the other.
Keeping an alignment box on screen without burning it needs both switches, which
is why there are two.

Visibility is not remembered between designs. Layer numbers are handed out per
document and reused, so a stored list could hide the wrong layer next time.

## Test grid layers

A test grid does not appear as a stack of ordinary layers. It gets one row, **Test grid {id}**, at the place
where it burns among the layers. Under the name stands the number of cells, **3 of 4 squares** when some are
off, and **switched off** when all of them are. Choose it and the edit area shows every cell with its own speed
and power, and a checkbox for burning it; the tooltip adds its row and column. Under the cells sits **Remove
test grid**.

How a test grid gets there is in [Test grids](test-grid.md).

**When it goes wrong.** Speed, power and the kind of layer cannot be changed on a
cell — they are the test. A change from outside is refused with **This layer is one square of a test grid, so its kind is part of the test
and stays as it is.** Only burning along can be switched
per cell.

## Making a layer

Under the list, **Add layer** opens a short menu with the four kinds: Cut, Engrave
lines, Engrave area and Dots. The new layer starts from what its colour has
remembered on this machine, if anything, and is chosen at once, so you can type its
name and its numbers.

## Clearing up

An empty layer burns nothing but takes a line in the list, and a fresh project can
arrive with a whole stack of them. **Remove {n} empty layers** in the **⋯** of the
list takes them away, explained as **Your shapes and the other layers stay**. With
nothing to clear, the row is off with **There are no empty layers**.

**Remove layer** in the menu of a layer asks first, in the edit area. An empty layer
asks **Remove "{label}"? The shapes stay, the settings do not.** A layer that still
holds shapes — the usual case when tidying up after an import that split one colour
over two layers — asks **Remove "{label}"? Move its {n} shapes to another layer
first, so that they still burn** with **Move to** already pointing at the other
layer of the same kind and colour. **Move and remove** puts the shapes there and
removes the layer in one step (one undo puts both back). **Remove layer only**
removes the layer and leaves the shapes on the bed; when some of them are in no
other layer the question says so first: **If you only remove the layer, {n} shapes
will not burn.** Moving square shapes into a Dots layer is refused, and nothing
moves.

**Remove all layers…** in the **⋯** of the list asks **Remove all {n} layers and
their settings?** in the same place, and says in the same breath what stays: the
shapes on the bed, in no layer after this, and any test grids.

![The Layers tab with the question about "Fine lines" in the edit area: "Remove 'Fine lines'? Move its 2 shapes to another layer first, so that they still burn", a "Move to" list with "Caption" chosen — the other line layer, since no layer has the same colour — and the buttons "Cancel" and "Move and remove". Under a rule: "If you only remove the layer, 2 shapes will not burn." and a red "Remove layer only".](images/52-layer-remove.png)

## The colour strip and its memory

![The colour strip under the bed: ten swatches, the used ones carrying their layer number, and beside them the layer that colour belongs to with its speed and power.](images/11-palette.png)

Ten fixed colours sit under the bed. A swatch that a layer already uses carries
that layer's number and is drawn at full strength; a colour with no layer yet is
faint and shows a dot. The heading above the strip says what a click will do
right now: **Selection to layer** when something is selected, **Colour for new
work** when nothing is.

To the right of the swatches the strip says what the colour you are pointing at
means. Either the layer that carries it — its number and its name — with its speed
and power and the word **in use**, or, when no layer has that colour yet, the
figures a new layer would start with. When your library has a setting for the material on
this sheet they carry the words **from the material**, or **starting value, not tested** when nobody burned
it on your laser. **last used** means they are what the colour had last time. When there is nothing at all it says **nothing used yet**.

That memory hangs on the machine and the colour: what you last set for red on
this laser. Make a new layer in that colour, on a sheet without settings for its material, and
it starts from those numbers instead of blank.

The memory is habit — what you last did. A setting from the material library is
about a material and a thickness, and says where it came from. The strip never says
that something was tested.

On a tablet the strip is one row as long as the colours fit, so the bed gets the rest of the
height: the heading and the swatches, without the line of figures beside them.
