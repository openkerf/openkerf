# Shapes, text, images and generators

The drawing tools on the left give you a rectangle, a circle, a line and a pen path with curves in it. Everything else that puts geometry on the bed is on this page: text, images, clipart from public collections, and the eight generators that compute a shape out of a handful of numbers.

The second half covers what you do to geometry once it is there — combining, offsetting, splitting, rounding corners, filling, hatching and nesting. Those all live in the right-click menu on a shape, so they read as one set.

## Looking before you apply

**Corners**, **Offset**, **Make a stencil** and text are pages in the panel on the right, beside the bed. While you set the numbers, the bed shows the result as a dashed line and the shape it replaces stands faded under it. The line above the buttons says the same in words, for example `3 shapes get round corners of 5 mm.`

That line on the bed is a picture and nothing more. It is not in your project, not in the time and not in the job until you press **Apply** (or **Place** for a new text), and one undo takes it back after that.

- Enter in a field applies.
- **Cancel**, the back arrow, Escape, another tab and another tool all close the page and change nothing. The numbers you typed are there again the next time.
- Select another shape while the page is open and the picture moves to that one. With nothing selected **Apply** is off and the line reads `Select a shape first`.
- When a selected shape cannot be changed it stays as it is, and the page names it with the reason before you apply.
- A large selection can take a moment: the last picture stays, with `Working out the result…` under it.

## Text

Pick **Text** in the tool rail and click the bed. The page **Place text** opens in the panel, and where you clicked is where the text lands. A small cross marks the spot, and you can type at once. Click somewhere else to move it there.

![The page Place text in the panel on the right, with an arrow back beside its title: the field Text reading "Made on the 5030", Height (mm) 10, Letter spacing 1, Alignment on Left and a closed fold "Font: Default". On the bed the same words stand in the accent colour, larger than the lettering that is already there. At the foot of the page “Made on the 5030” comes at X 270.7 and Y 182.8 mm., with Cancel and Place.](images/20-text.png)

Under the text you choose what happens to it: **Engrave** or **Cut**. Engraving comes first, because letters that are cut fall out of the material, and the page says so when you choose it. The line under it says where the text goes, for example `Goes in Layer 2 · Name.` A layer that is on goes first; when only one that is off fits, the line says that the text does not burn. When there is no layer for it yet, one is made. After **Place** the text stays selected.

Four fields decide the shape:

- **Text** — one line. Enter places it straight away.
- **Height (mm)** — the letter height in millimetres, not a point size. The default is 10.
- **Letter spacing** — the space between the letters, as a factor. 1 is the font's own spacing.
- **Alignment** — **Left**, **Centred** or **Right**, relative to the point you clicked.

The font stands on a line of its own, for example `Font: Default`. Open it for the list, which is the useful part. The name sits on the left in the interface typeface and the sample on the right in the font itself, filled with your own text — so a symbol font or an alphabet you cannot read still shows a name you can find again. The heading counts what was found (`Font (188 available)` on the machine in the picture); the search box filters on name. Sixty rows show at a time, and below them the line `{n} more. Type to search.` **Default** at the top leaves the choice to MeerK40t.

Text is placed as geometry, but MeerK40t keeps the wording, so you can come back to it: double-click the text, or right-click it and choose **Edit text…**. The same page opens as **Edit text** with your values filled in, the bed shows the change, and the button reads **Apply** instead of **Place**.

### Variables in text

A text can take its wording from a list instead of from you. Put a column name in curly brackets — `{name}` — and that text reads a different value on every sheet the machine makes: fifty keyrings with fifty names on them is one drawing and fifty burns. The list is a CSV out of your spreadsheet, or a counted range of numbers for parts 001 to 250.

You do not have to type the brackets. Right-click the text and the menu offers **Insert column**, with a row per column of the list; with exactly one column that row *is* the column and reads **Insert {column}**. Without a list attached the row is greyed and says why: `Add a list in the Series window first`.

With a placeholder in it, the panel on the right shows two lines instead of one — the text as you typed it, and what it comes out as for the sheet that is next: `On the bed now: "Anna".`

Two brackets are refused as you type them, because neither can be burned: a bracket that does not open and close once around a name (`Curly brackets can only stand around a column name, once each. They cannot be burned as text.`) and one that counts backwards (`A column in a text cannot count back. Use the current row or a later one.`).

The whole of it — the list, the window, the run at the machine, and a jig that burns only on the first sheet — is on [Variable text](variable-text.md).

### Fonts the app cannot see

MeerK40t reads `.ttf` and keeps its list in a cache, so a freshly installed font — or an `.otf` — is not in the list. The link **Add a font** opens a second list of fonts that are on your computer but unseen, with the explanation: `OpenKerf can only use .ttf fonts. For these fonts on your computer it makes a copy that works.` Clicking one makes a usable copy and picks it. Fonts whose file has since been deleted are dropped from the list rather than shown, because they can only fail.

### When it goes wrong

- Empty text: `There is no text yet. Type something first.`
- Quotation marks in the text: `Straight quotation marks (") cannot be used in a text. Use curly ones (“ ”) instead.`
- No usable font at all on the machine: `There is no usable font on this computer. Add one in the font list.` If MeerK40t has no font support built in: `OpenKerf cannot draw text on this computer: the support for fonts is missing.`
- A font that draws nothing at this size: `This font cannot draw this text. Choose another font or another text.`

For text that follows a curve, see **Text on arc** under the generators.

## Images

**Place image** in the tool rail opens a file picker for `.png`, `.jpg`, `.jpeg`, `.gif`, `.bmp` and `.webp`, and drops the picture on the bed. **Add a design…** in the project menu does the same for the wider list of design files.

An image only burns in an area layer. What decides how it comes out of the machine is the fold **Image** in the panel on the right, which appears when an image is selected. It holds eight switches; the summary shows `{n} on` when any of them are, and **Remove all effects** puts the image back as it came
in.

What the switches do, in the order they sit in the panel:

- contrast and brightness, both on a scale from −127 to 127;
- gamma, as a factor between 0 and 5;
- automatic contrast, with a cutoff percentage;
- sharpening, with strength, radius and threshold;
- edge enhancement, on or off;
- halftone, with a sample size, an angle and an oversample factor;
- dithering, with a **kind** menu: Floyd-Steinberg, Atkinson, Jarvis-Judice-Ninke, Stucki, Burkes, Sierra3, Sierra2 and Sierra-2-4a;
- invert.

None of it touches the pixels you imported. The switches are a recipe that runs over the original again on every change, so pressing the same one twice does not do it twice, and switching something off really brings the image back. That is also why the panel can show you what is on.

Below the switches sits **DPI**, between 10 and 2000. It decides how finely an area layer scans the image, and with it the burn time — it is the one number here that changes the job and not the picture. The layer has the same field, and the number you set last is the one that burns: here for this image alone, on the layer for every image in it and every image you add to it later. An image in an ordinary area layer burns at the DPI of that layer, and the field here says so when you try. A material setting with a line spacing sets it on the layer.

### Cropping

Right-click the image and choose **Crop**. The menu says what happens next: `Then drag a box over the image`. Drag a box on the bed and the image is cut to it. There is no other hint on screen while crop mode is on, so if you were expecting a frame with handles, drag the box.

The crop is part of the same recipe, so it is reversible and a second crop computes from the original rather than from the already-cropped result. **Undo crop** appears in the menu once an image is cropped.

### Tracing to vector

Right-click the image and choose **Vectorise** — `Turns the image into paths`. That is what you want for a scanned drawing you intend to cut instead of engrave: the paths appear beside the image, which stays.

### When it goes wrong

- A crop box dragged to nothing: `The crop box needs a width and a height.`
- A crop box beside the picture instead of over it: `The crop box falls outside the image.`
- A value outside a switch's range is refused by name, for example that contrast has to be between −127 and 127; DPI outside 10–2000 is refused the same way.
- Tracing depends on plugins that can be absent from an installation. When the tracer is missing, the refusal names which ones are available — and if the answer is none, tracing is not possible on that machine.

## Clipart from public collections

**Search clipart** in the tool rail opens a search across three collections: Iconify, Wikimedia Commons and Openclipart. Icons are the most usable material on a laser — closed outlines, no gradients — which is why Iconify comes first.

![The Search clipart window: a search field holding "star", a Width (mm) field set to 60 and a Search button, three ticked source boxes for Iconify, Wikimedia Commons and Openclipart, a warning line saying Openclipart gave an answer OpenKerf cannot read, with "You do see the other results.", and a grid of star thumbnails. Each carries its title and licence — here "Apache 2.0 · source".](images/19-clipart.png)

Type at least two letters and press Enter or **Search**. **Width (mm)** is the size the drawing gets when you insert it; the tooltip on a result reads `Add it, {width} mm wide`. Clicking a thumbnail fetches it, scales it to that width and puts it on the bed.

Every result carries its licence, or `licence unknown`, plus a **source** link to the page it came from. The window says why that matters up front: `Searches public collections. The licence beside each result says whether you may sell what you make with it.`

At the bottom, `{n} results` with **More results** beside it, or `that is all` when a collection has run out.

### What does not survive the trip

An SVG can hold things a laser has no notion of. The check runs at insert time, not at search time, and it reports rather than refuses. You get a note naming what is dropped — gradients, filters, masks, text (which does not become a path) and embedded pixels — and the drawing goes in without them.

A second note warns about weight: a drawing built from more than 400 separate paths makes a long job, and that is worth knowing before the machine starts rather than after.

### When it goes wrong

- A search that returns nothing: `No clipart found`, with `English words often give more results.` Before you have searched at all: `Type a word above and press Enter.`
- One collection down while the others answer: `{reason} You do see the other results.` — in the picture above, `{source} gave an answer OpenKerf cannot read.`
- An SVG MeerK40t cannot read at all is refused, with the notes about what it contained appended to the reason.
- Only the three collections are fetched. An address pasted from elsewhere is refused, with the advice to pick a drawing from the search window instead.

## Generators

**Generators** in the tool rail opens one window with eight tabs. Every tab is a small form on the left and, beside it, the shape that form makes.

![The Generators window over the bed, on the Repeat tab. Eight tabs across the top: Repeat, In a circle, Polygon, Box, QR code, Barcode, Text on arc, Living hinge. The form holds Columns 4, Rows 3, Space between columns (mm) 5 and Space between rows (mm) 5, and a closed fold "Use names from a series". To the right a preview panel shows the selected rectangle repeated in a 4 by 3 grid, with "175 × 100.0 mm 12 pieces" under it. At the foot of the window the size, 175 × 100.0 mm, and a teal button reading "Make 12 copies".](images/18-generators.png)

### The preview

The picture beside the form is not a drawing of the idea — it is the result. MeerK40t runs the same calculation it will run for the real work and sends back the outlines in millimetres, so what you see is what gets burned, including where it lands on the sheet. It refreshes as you type, with a fifth of a second of rest so it is not recomputed per keystroke.

Under the shape sits its size as `{width} × {height} mm`, and the count in the unit that fits the thing: pieces for a repeat, panels for a box, modules for a QR code, bars for a barcode, slits and rows for a living hinge. If anything sticks out past the sheet edge you get `This is outside the sheet.` — on a laser that is not a detail.

Two things it deliberately does not do. It does not blank out while you are halfway through typing a number: the last valid shape stays up with the reason above it (`Fill in the empty fields first.` and `Below you see the last shape that was possible.`). And for **Repeat** and **Circle**, which need to know what they are repeating, it falls back to a sketch of the fields marked `Sketch, not to scale` for as long as it does not have the shapes you picked, rather than repeating an invented shape that looks like yours and is not.

Two other lines you will meet there: `Type something to see it here` before you have typed anything, `Calculating…` while it is being worked out, and `OpenKerf cannot draw this.` when the answer comes back empty.

The primary button carries the outcome, so you can read what is coming before you commit: **Make 12 copies**, **Place around**, **Draw**, **Make panels**, **Make living hinge** or **Place**, with the size or piece count beside the button in a fixed footer. The footer remains visible while the form scrolls.

### Repeat

Copies the selection in rows and columns. Select the shapes first; without a selection the tab says `First select what you want to repeat.`

Fields: **Columns**, **Rows**, **Space between columns** and **Space between rows**. The spacing is the gap *between* the shapes, not the pitch from one to the next — `The distance is the space between the shapes, because that is where the cut goes.`

Open **Use names from a series** for **Each copy gets the next name from the list**. Repeating a tag that reads `{name}` gives you twelve identical Annas otherwise, because a copy is a copy. With this on, copy one reads the next row, copy two the one after that, in reading order — which is how you fill a plank with twelve different tags and lay them out yourself. It needs a list; without one the tick is greyed with the reason, and asking anyway comes back as `There is no list yet. Import one in the Series window first.` With a list but nothing variable in what you picked: `No text in these shapes uses a column, so the copies would all be the same. Put a column in a text first.` See [Variable text](variable-text.md#more-than-one-on-a-sheet).

### Circle

Copies the selection around a centre point. Fields: **Count** (at least two), **Radius**, and the tick **Rotate the copies along**, which turns each copy to face outward instead of keeping
it upright.

The centre lies one radius to the left of the selection, so the original itself sits on the circle.

### Polygon

A regular polygon, and no selection needed. Fields: **Corners** (at least three), **Radius**, **Inner radius**, **Centre X** and **Centre Y**.

**Inner radius for a star (optional)** is the one worth knowing: leave it empty and you get a plain polygon, fill it in and the same corner count becomes a star. **Corners** counts the corner points, not the star's points, so a five-pointed star is five corners and
not ten.

### Box

Loose panels for a finger-jointed box, laid out on the sheet. Fields are grouped into **Size** (Width, Depth, Height), **Material and cutting** (Material thickness, Finger, Kerf), and **Result**, with two ticks: **With a lid** and **Use more sheets if it does not fit**.

Three things the tab tells you and that are easy to get wrong: the three sizes are **outside** sizes; the kerf is added to the teeth, because the laser takes material off both sides of the cut; and when the panels do not fit on one sheet the rest goes to a next sheet rather than off the bed. The output summary then reads `{parts} on this sheet, {sheets} sheets` instead of `{parts} pieces, fits on this sheet`. **Making it fit** explains kerf and the scrap test.

With a lid ticked, the walls get teeth along their top edge for the lid to engage; without it, the top edge is straight.

### QR code

Fields: **Content** and **Size**. The code is made as filled areas, not as a picture, and the tab starts with **Makes a QR code of a text or a link**. The preview draws it solid, because nobody can read a QR code made of separate little outlines.

### Barcode

Fields: **Content**, **Kind**, **Width** and **Height**. Seven types are offered: `code128`, `code39`, `ean13`, `ean8`, `upca`, `itf` and `issn`. Like the QR code it comes out as areas.

For EAN and UPC, a note beside Content asks for digits and explains that the preview checks the required length. Invalid content still reports the existing validation error.

### Text on arc

Text bent along a circle, for a round sign or a lid. Fields: **Text**, **Centre X**, **Centre Y**, **Radius**, **Letter height**, the tick **Along the underside**, and a **Font** row that starts collapsed showing `Default` — open it and you get the same font picker as the text window, with the sample line in your own words.

One thing to know before you use it: the result is a path and no longer text. The visible note says **The result is a path, so you cannot change the text afterwards.** So set the words right first; afterwards you edit it as
geometry.

### Living hinge

A field of slits that lets rigid sheet material bend. Cut enough short slits across a piece of plywood and the strips of material left between them twist instead of snapping, and the sheet rolls. The tab says **This pattern bends from top to bottom**. **Direction and strength** opens the fuller explanation and advice to test on a scrap. There is no direction field, because a rotation already exists.

![The Generators window on the Living hinge tab: the Pattern chooser set to Staggered rows, Slit length 8 mm, Space in a row 3 mm and Space between rows 2 mm, a closed fold "Direction and strength", the area fields, and a preview of a dense field of short slits captioned with its size and the count of slits and rows.](images/28-hinge.png)

**Pattern** picks the slit shape: **Straight slits**, **Staggered rows** or **Wavy slits**. Staggered is the one to start with — every other row is shifted half a pitch, so the bridge in one row sits opposite a slit in the next and the sheet bends evenly instead of hinging on a few lines. Wavy slits put more cut length in the same span and bend more easily; the slit becomes two curves rather than a straight line.

Then three numbers, and they are the whole design of a hinge:

- **Slit length** — how long one slit is.
- **Space in a row** — the material between two slits in the same row.
- **Space between rows** — the distance from one row of slits to the next.

Inside **Direction and strength**, the current spacing is explained: `Between two slits 3.0 mm of material stays, and between two rows 2.0 mm. Too little breaks when it bends.` It says no more than that on purpose. How thin a bridge may be depends on the material, the thickness and how far you want to bend it, and a generator that pretends to know that is guessing with your plywood.

The area comes from one of two places. Tick **Fill the area of the selected shape** and the slits fill that shape — inside its outline, not inside the box around it. On a circle that means a round field of slits; on a rectangle the two are the same thing. Select a shape and a hole in it, and the hole stays empty, the way a fill would leave it. The tick reads **Select a shape first to fill its area** when there is nothing selected. Untick it and you get four fields instead — **Left**, **Top**, **Width** and **Height** — and the field is placed on the bed where you
say.

The count then comes out lower than the width and the pitch would predict, and the preview says why: `Slits outside the outline of the shape are left out: 62.` Measured on a circle 60 mm across with 6 mm slits, 2 mm gaps and 3 mm rows: 160 slits fill its box, 132 fill the circle.

Two things to know about it. The outline is followed as a polygon approximation of whatever curve is really there — on a circle of 60 mm that is within a few hundredths of a millimetre of the arc, which is less than the width of the cut that follows it. And the field is geometry once it is drawn: resize or reshape the outline afterwards and the slits stay where they were put, exactly as they do when you type the area yourself.

Rows are laid out from the middle of the area outwards, so no row lands exactly on the boundary: a slit on the edge weakens the edge and hinges nothing. Along the row the field is tiled from the left and then clipped to the area, and the half slits that leaves at the edge of a staggered row are meant to be there — without them the stagger stops at the edge.

The result is one shape in a cut layer, named after the pattern it was made with, with every slit as a loose piece of it. It moves as one thing, and the laser cuts each slit once. The count under the preview reads `{n} slits in {rows} rows`; measured on a 60 × 40 mm area with a slit of 8 mm, a gap of 3 mm and 2 mm between rows: 120 slits in 20 rows for straight and staggered, 114 in 19 for wavy, which needs a little height for its crests.

### Focus test

Only on a machine whose Z axis the software can move. Elsewhere the tab is not there at all, and that is not tidiness: a focus board on a machine that cannot move its head would burn every mark at the same height — ten identical marks that look like an answer. The same flag decides this and **Lower the head per pass** in the layer panel, so a machine cannot offer one and refuse
the other.

The focal point of a lens is a plane a few tenths of a millimetre thick, and where it lies depends on the lens, the nozzle, the material thickness and whatever the last person to touch the machine did. The board answers it by measurement: the same short line burned at a series of heights, with the height written under each one. Burn it, look for the thinnest and darkest mark, and set the head at the height beside it.

![The Generators window on the Focus test tab: Lowest value -2, Highest value 2 and Marks 9, the
line about which way a plus moves the head, the mark size and position fields, the ticked "Burn the height under each mark", a closed fold "How to read the result",
and a preview of nine short lines side by side captioned with the board size and the step in
height.](images/33-focus.png)

Three numbers make the sweep — **Lowest value**, **Highest value** and **Marks** — and beside them stands what they come to per mark: `0.5 mm between two marks, over a sweep of 4.0 mm.` That step is the thing you are really setting and it is in none of the three fields, which is why it is spelled out; a board whose marks are a tenth of a millimetre apart cannot answer its own question, and you find that out after
burning it.

Which way is which is written under the fields: `From the starting height: + lowers the head, − raises it.` Afterwards the head goes back to where it began. They are offsets and not machine coordinates, because the height the head starts at is the one thing the software cannot know. The sign is the same convention as the drop per pass — one rule, not two.

Then **Length of a mark** and **Space between marks** for the size of the board, **Left** and **Top** for where it lands, and **Burn the height under each mark**, which is what makes the board readable a week
later.

Every mark becomes a layer of its own. That is not tidiness either: MeerK40t keeps one settings dict per layer, so a height per mark has nowhere else to live. What actually moves the head is a console step in the job between the marks, and it moves by the *difference* with the previous mark, with one move at the end that brings the head back to where it started.

Refused, in these words: fewer than two marks ("One mark compares nothing"), both ends the same, a sweep further than 20 mm, more than 30 marks, and steps closer together than 0.05 mm: "The marks are only 0.02 mm apart in height, too little to see. Use fewer marks or a bigger difference in height." A board that would fall off the bed is refused with both measurements in the sentence.

### When it goes wrong

The refusals come from the same calculation as the preview, so what you read while setting up is what you read if you press the button anyway.

- Repeat or In a circle with nothing selected: `Select what has to be repeated first.`
- A grid of one cell, a negative gap, fewer than two copies for a circle, fewer than three corners for a polygon, or an inner radius that is not smaller than the radius — each refused in those words.
- Box, material too thick for the sizes: `The material is too thick for these outside sizes: the walls would touch. Make the box bigger.`
- Box, finger too narrow: `A finger narrower than the material is thick snaps off.` followed by the minimum in millimetres. Too wide: `The fingers are too wide: three of them have to fit on every edge. Make them narrower.`
- Box, a panel wider than the sheet: the message gives both measurements and asks for smaller outside sizes. A kerf outside 0–2 mm is refused as well.
- QR code without content, or too much of it: `This text is too long for a readable QR code. Make it shorter.`
- Text on arc that would wrap onto itself: `This text runs over itself at this radius. Use a bigger radius or smaller letters.`
- QR codes and barcodes lean on packages that can be missing from an installation. Then you get `This computer misses the software for QR codes (segno). Install it, then start OpenKerf again.` or `This computer misses the software for barcodes (python-barcode). Install it, then start OpenKerf again.`
- Living hinge, a slit as long as the area is wide: `A slit of 60 mm is as long as the 60 mm area is wide: that cuts the piece in two instead of bending it. Shorten the slit.`
- Living hinge, an area that has no room for two rows: `This area is 40 mm high; at 30 mm between rows that is not two rows of slits. Make the area taller or the rows closer together.` One row of slits is a row of slits, not a hinge.
- Living hinge, more slits than the cut plan can carry: `This comes to about 80400 slits; above 4000 the cut plan takes longer than the burn. Choose a bigger gap or fewer rows.`
- Living hinge with the area from a selection, but nothing selected: `Select the shape that has to be filled with slits first.` And if the clipping leaves nothing at all: `No slit fits inside this area. Make the area bigger or the slits shorter.`
- Not a refusal but a warning under the preview, because whether it is fatal depends on your material: a gap of 0.4 mm or less gets `Only {gap} mm stays between two slits, and a cut already takes {least} to {most} mm. It burns away and the hinge falls apart.` Pieces of slit at the edge shorter than half a millimetre are left out and counted in a second line: that short, a cut frees nothing.

## Working on the geometry: the path operations

Right-click a shape and the middle of the menu holds everything that reshapes it. The same list feeds the **More** button in the action bar above the bed, so you can reach it without the right mouse button. A greyed row always carries its reason in the tooltip — `Select a shape first`, `Select at least two shapes`, `OpenKerf is still busy with something else`, `Enter the access code first`.

### Combine

The submenu **Combine** holds **Union**, **Subtract**, **Intersection** and **Exclude**. It needs at least two shapes, and the tooltip states the price: `Makes one path out of the separate shapes`.

When it goes wrong: `Combining left nothing over, so nothing was changed. Do the shapes overlap?`

### Offset

**Edit path → Offset…** opens a page in the panel with one field, **Distance**, in millimetres. `A negative distance goes inward. The shape itself stays.` The bed shows the new path, and the line above the buttons says which side it is on: `A new path, {mm} mm outside the shape.` or `A new path, {mm} mm inside the shape.`

`The new path burns once you put it in a layer.` After **Apply** it is the selection, so one click on a colour under the bed does that.

This is the operation for kerf compensation and for a border round a shape. An empty or zero distance shows `Enter a distance other than 0 mm`. Further inward than the middle of the shape there is nothing left: `No outline is left at this distance. Try a smaller one.`

The distance is measured from the filled shape. Parts that overlap or touch each other count as one, and get one path around the whole. A line that is in the path twice counts once. A part is a hole only when it lies wholly inside another; its edge then moves the other way. A line that is not closed gets a line beside it, on one side.

Some drawing programs write a rectangle as four loose lines. Lines whose ends lie on each other, within 0.01 mm, count as one outline here, also when each of them is a shape of its own of the same colour: select them together. Where three or more lines meet in one place they stay loose, because nobody can say which go on in which.

Every new path is checked against the shape before you get it: nothing nearer than the distance, no part left out. A shape for which that does not work out gets no path, and the page names it: `This outline cannot be drawn accurately at this distance. Try another distance.`

### Simplify

**Edit path → Simplify** takes nodes out of a path without changing its shape. Worth doing on a traced image or a CAD export, where the point count can make a job much slower than the geometry deserves.

### Split

**Edit path → Split into separate shapes** takes a path made of several loose pieces apart. When there is something to split the row counts it — `Split into {n} shapes` — and for an imported path the panel on the right says the same thing in full: `This shape has {pieces} separate pieces. Split it to select them one by one.`

The panel keeps quiet about a typed text and about a shape a generator made, because for those the count is not news: a caption is one outline per letter and a QR code is one square per module, and neither came out of a CAD program. The menu row still counts them and still splits them if that is really what you want.

Afterwards you get `{n} separate shapes made.` A single-piece shape refuses with `This shape is one piece`, and if you get that far anyway: `This shape is one piece, so there is nothing to split.`

### Corners

**Corners…** opens a page in the panel, and the bed shows the corners at their real size, because "5 mm" tells you nothing about how round that corner becomes.

Two styles, **Round** and **Chamfer**, plus a **Size** in millimetres. Which style you pick changes what the shape *is* afterwards, and the page says so:

- Round on a rectangle: `It stays a rectangle, so you can change the radius later.`
- Chamfer, or round on anything else: `The shape becomes a path: you can then no longer change width and height separately. You can undo this.`

The line above the buttons names both the count and the size: `{n} shapes get round corners of {mm} mm.`

The largest radius that fits on a rectangle is half its short side. A larger one is refused with the largest that does fit: `A corner radius of {size} mm does not fit in a rectangle of {width} × {height} mm. Use at most {max} mm.` With several shapes selected, the ones it fits on do change and the others are named.

When it goes wrong: corners it cannot do are skipped and counted, on the page before you apply and in the **Edit** tab afterwards: `{n} corners were skipped: a side is too short, or an arc meets there.` Shapes with no corner to change are named: `Not changed, because the sides are not straight or are too short: {shapes}.` When not one of them can be done: `No corner can be changed: there are no straight sides, or the size is too big for them. Choose a smaller size.`

### Fill

**Fill** gives a shape an inside. Without it, a shape in an area layer burns only its outline: `Without a fill, an area layer burns only the outline`. With it: `An area layer then burns the whole area, not only the outline`. The row flips to **Remove fill** once the shape is filled.

Afterwards: `{n} shapes filled. An area layer now burns the whole area.` A line has nothing to fill and is skipped with `{n} were skipped: a line has no inside.`

One thing an estimate will not tell you: filling does not change the time. An area layer scans its bounding box line by line whether the shape is filled or not — only the result differs, which is exactly why an empty area layer is so easy to miss.

### Hatch and wobble

**Edit path → Hatch** fills a shape with lines the head follows; **Wobble** makes the cut wander along its path. Both behave differently from the rest of this list: they are not a property of the shape but an effect that refers to it. A shape that is part of one says so in the panel: `Part of the effect {label}`.

The lines get a layer of their own, called **Hatch** or **Wobble**. The tooltip says so: `Fills the shape with lines, in a layer of their own.` When the shape is in a line engrave or area layer, the new layer starts at the speed and power of that one; with shapes in several of those, at the weakest. Otherwise it starts at 100 mm/s and 20%, which is weak on purpose. The **Edit** tab says which it became: `The hatch is in its own layer “{layer}”: {speed} mm/s, {power}%.` or `The wobble is in its own layer “{layer}” and replaces the outline: {speed} mm/s, {power}%.` Set both on the **Layers** tab before you burn. The layer has a colour of its own, is in the table on the **Burn** tab, and you can switch it off or remove it like any other.

- A **hatch** comes beside the outline: the shape stays in its own layer and burns there too.
- A **wobble** takes the place of the outline: the shape moves to the Wobble layer and no longer burns in its old one. If a wobbled piece has to come loose, cut it with a second shape.

A second hatch goes into the layer of the first, with the speed and power that has by then. A copy of a shape takes its hatch or wobble along, also to another sheet. In a group with other shapes only the shape itself keeps it. When two shapes were hatched together, they go into a group together: `One of these shapes shares a hatch or wobble with a shape that is not selected. Select that one too, then group them.` A shape can have one of the two: `A shape can have one hatch or wobble, and this one has one already. Remove that layer first, then try again.`

Removing the layer removes the effect. A hatched shape is then as it was before. A wobbled one is in no layer after that, so put it back in one.

The bed shows the lines as they burn, in the colour of their layer, and so does the drawing on the **Burn** tab. With a wobble the plain outline is not drawn, because it does not burn. A click on the lines selects the shape. Above 40,000 pieces of line for one shape, such as a wobble round more than about 4 metres of outline, the bed shows only the outline and the **Edit** tab says: `These are too many lines to draw on the bed. They do burn.` In a shape too small or too narrow for a line, and in one without an inside, the hatch burns nothing: the **Edit** tab then says `There is no room for a line in this shape, so this effect burns nothing.`

### Nest

**Edit path → Nest** slides the selected shapes close together to save material — `Puts the shapes close together to save material`. It needs at least two: `Select at least two shapes to nest.`

Two honest limits. It computes on bounding rectangles rather than real outlines, so two round shapes can end up further apart than strictly necessary — never overlapping, just not optimal. And a group counts as one thing, a drawing you added included (**Ungroup** it to nest its parts): whatever belongs together moves as a whole and keeps its internal spacing exactly. That last one is not tidiness. A test grid is a measuring instrument, and once its squares have been shuffled relative to each other, "row 3, column 5" means nothing.

The bed menu has a related entry, **Move design to bed**, which nests the whole design — including what lies off screen and cannot be clicked.