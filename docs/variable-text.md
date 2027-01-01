# Variable text: one design, many names

The Series window starts with the file or number inputs and a row preview. Placeholder instructions are available beside the data. The attach and detach actions stay in the window footer while the contents scroll.

Fifty keyrings with fifty different names on them is one drawing and fifty burns. You draw
the tag once, put `{name}` where the name goes, hand OpenKerf a list of names, and then press
one button per sheet. That is a **series**: one design, burned once per row of a list.

This page walks the whole of it — the list, the placeholder, the window you set it up in, the
run you work through standing at the machine, and the ways it goes wrong.

## Why you would

The work a laser gets asked for is rarely one of a thing. It is thirty name badges for a
conference, a hundred numbered parts for an assembly, twelve door signs for one building, the
same coaster with a different table number on it. Drawn by hand that is a hundred copies of
one drawing with one field edited, and the mistake it produces is always the same: two sheets
with the same name and one name missing, found after the material is cut.

A series takes the repetition out of the drawing and puts it in a list. The drawing stays one
tag. The list is a column of names. Which of them is on the bed right now is a number
OpenKerf keeps, and it keeps it in one place, so the sheet the machine burns is the sheet the
screen is showing.

Two things you should know before you start, because they shape everything below:

- **One sheet per press.** OpenKerf does not run the list unattended. You burn, take the
  sheet off, put the next one on, and press again. That is not a limitation waiting to be
  lifted — you have to swap the workpiece anyway, and a laser that carries on burning while
  nobody is watching it is not a thing this app will do.
- **The bed always shows the burn that is next.** Not the first one, not the one you
  imported: the one the machine will make when you press the button. That is the single
  promise this feature has to keep, and [Which burn you are on](#which-burn-you-are-on) says
  how it keeps it.

## The list

The rows come from one of two places, and the choice is at the top of the right-hand half of
the **Series** window, under **Get the rows from**: **A file** or **Numbers**.

### A file out of a spreadsheet

**Choose a file** takes a `.csv`, `.txt` or `.tsv` off your computer. The hint under it says
what shape it should be: "A CSV file from your spreadsheet, with a column for each thing
that changes."

That is the whole of what you have to get right. One column per thing that varies from sheet
to sheet, and a header row naming them, because those names are what you type between the
curly brackets:

```
name,room
Anna,1.04
Bram,1.05
Cees,2.11
```

What OpenKerf forgives, because your spreadsheet decides most of it and not you:

- **The encoding.** A file saved by a Dutch or German Excel is not UTF-8, and MeerK40t's own
  reader refuses it outright. OpenKerf tries the byte-order mark first, then UTF-8, then
  Windows code page 1252, so `René` and `Größe` come in as themselves.
- **The delimiter.** Commas, semicolons, tabs and vertical bars are all read. Which one it
  used is reported back to you as **Separated by** — "Commas", "Semicolons", "Tabs" or
  "Vertical bars" — beside **Character set**, which names the encoding.
- **A quotation mark in a cell.** A size column reading `5" pipe` imports. So does a cell with
  a comma in it, as long as your spreadsheet quoted it, which every spreadsheet does.
- **A ragged row.** A row with fewer cells than the header has columns is padded out with
  blanks rather than dropped, and the blank cells are counted for you.

One thing it deliberately does not guess in silence: **whether the first row holds the column
names**. It guesses, shows you the guess, and lets you overrule it. Under **The first rows of
the list** there is a switch, **The first row**, set to **Column names** or **Data**, with
the guess written out beneath it: "OpenKerf read the first row as column names. Change this
if it is data." Set it to Data and the columns are called `column_1`, `column_2` and so on,
and the row you were looking at becomes the first sheet.

The whole file is not shown — the first ten rows are, with "and {n} more rows." under
them. A list may hold at most 1000 rows and a file at most 5 MB; both are refusals, and
both are in [When it goes wrong](#when-it-goes-wrong).

### A counted range of numbers

For "parts 001 to 250" there is no spreadsheet worth making. Pick **Numbers** and fill in
five fields: **First number**, **Last number**, **Step**, **Digits** and **Column name**.

Digits is the padding: "With 3 digits, 1 becomes 001. Put {number} in a text to use the
number." Column name is what goes between the brackets, so with the default the text on
your sheet reads `{number}`.

Numbers are not a second kind of series. They fill the same rows in and go through the same
button; everything after this point reads the same whichever door you came through. There is
no counter in the design and no counter in MeerK40t, on purpose: a column of numbers does
the same job and you can see it, edit it, and start it halfway.

## Putting a column into a text

A placeholder is a column name in curly brackets, inside an ordinary text on the bed. Place a
text with the **Text** tool, or right-click one you already have and choose **Edit text…**,
and type `{name}` where the name belongs. Literal words around it are fine: `Room {room}`
burns `Room 1.04`.

You do not have to type it. Right-click a text and the menu has **Insert column** with one
row per column of the list, each labelled with the column's own name; picking one appends its
placeholder to the text. With exactly one column in the list there is no submenu — the row
*is* that column and reads **Insert {column}** — because one option is not a choice.

A second place on the same sheet that wants the *next* row uses `{name#+1}`. Third place,
`{name#+2}`, and so on. That is what a sheetful is made of; see [More than one on a
sheet](#more-than-one-on-a-sheet).

`{name#2}` — no plus sign — is different, and rarely what you want: it is row 2, always, on
every sheet. Use it for something that is the same on all of them and still comes out of the
list.

**What the panel tells you.** Select a text with a placeholder in it and the panel on the
right shows two facts, not one: the name of the shape is the text as you typed it, in
quotation marks — `Text “{name}”` — and under it stands what it comes out as, "On the bed
now: 'Anna'." Without the first you cannot see which column the tag reads; without the
second you cannot see what is about to be burned. A text too long for the name is cut short
there and then repeated in full on a line of its own.

Which column to put in is a *verb*, so it is in the right-click menu; what the text says now
is a *value*, so it is in the panel. That split is the app's rule and not a whim of this
page — see [Reference](reference.md#right-click-on-a-shape).

## The Series window

**Series** opens from the tool rail on the left, and from the right-click menu on the empty
bed as **Set up series** — "Give every copy its own text from a list". There is no keyboard
shortcut; none of the five workspace windows has one.

The window has two halves. On the left, what this list makes. On the right, where the rows
come from and what OpenKerf decided about them.

![The Series window over the bed. On the left a numbered burn list — 1 Anna, 2 Bram, 3 Cees, 4 Daan, 5 Eva — with a search box above it, the line "5 rows in this list, 5 burns in total." and the file it came from; burn 1 carries the badge "On the bed" and its row is tinted as the current one. On the right the two-way control for where the rows come from, set to A file rather than Numbers, with "Choose another file" and "File: names.csv" beside it; the block "The first rows of the list" with the first row read as Column names, "Separated by Commas", "Character set utf-8" and a five-row preview table of name and room; the table "Columns in this list", with a closed fold "Use columns in a text" above it, giving name with the placeholder {name} and the badge "In use" and room with none. The rest of the pane — the tick for empty rows, "Start at row" and the sheet — lies further down: the pane scrolls under an action row that stays put, with "Remove list" and "Use this list instead" in it.](images/35-series.png)

**On the left: the burns.** One numbered row per burn, in the order they will be made, with
what that burn engraves beside the number. Above them a search box, **Search in the names**,
for finding row forty of a hundred, and the count: "5 rows in this list, 5 burns in total."

Three marks appear on a row: **On the bed** on the one the bed is showing, **Burned** on the
ones a run has already made, and, on a sheetful whose last sheet is short, "One place on this
sheet stays empty, because the list has ended."

Clicking a row points the bed at it. Nothing burns from this window — that is deliberate, and
the reason is in [The run](#the-run). Each row also has a **⋯** menu, **More for this burn**,
with two entries: **Show this one on the bed**, and **Burn this one again**, which un-ticks a
burn a run has already made so it comes round again.

**On the right: the list.** Under the file or the numbers sits the preview described above,
and then **Columns in this list**: one row per column, with the column's own name, the
placeholder to type (**In a text**), how many rows are **Empty** in that column, and a badge
**In use** when a text on the bed reads it. That table is the quickest way to find a typo: a
column your drawing never mentions has no badge, and a placeholder your list has no column
for is in the block below.

**Texts that use a column this list does not have** is that block, and it exists because
those shapes are invisible. A text reading `{nope}` against a list without that column
renders as nothing, has no size the app can measure, and cannot be clicked on the bed — while
still counting as work in the job. The window says so and offers the way out: "These texts do
not burn and you cannot click them on the bed. Add the column or remove them." **Remove
text** does the second half.

At the foot of the right-hand half, three things and then the button:

- **Skip rows with an empty cell** — on by default. A row with no name in it is a sheet with
  a frame and no name, so it is passed over. Switch it off and blank rows burn as blanks.
- **Start at row** — "The first burn uses this row; the rest follow in order." For the
  afternoon you are carrying on from.
- **Use list**, or **Use this list instead** when one is already attached, and **Remove
  list** beside it.

**When it goes wrong.** While a run is going the list is locked, and the window says so at the
top: "Stop the series on the Burn tab before you change the list." Everything else still works
— you can look, search and point the bed at a row.

## More than one on a sheet

This is the part nobody guesses, so it is worth reading before you cut anything.

You can put twelve tags on one sheet. Give the first one `{name}`, the second `{name#+1}`,
the third `{name#+2}`, and so on up to `{name#+11}`. Then **one burn eats twelve rows**, a
list of fifty makes five burns and not fifty, and the window says so in as many words: "This
design uses 12 rows for each burn."

### Letting the app lay the sheet out

You do not have to place those twelve by hand. Draw the piece once — the outline and the text
that reads the list, grouped or not — and the Series window works out how many fit under **On
one sheet**:

> 16 pieces of 110 × 60 mm fit: 4 side by side and 4 below each other.

Above that sum stands the sheet it was measured against — "Sheet 1 is 500 × 300 mm" plus the
material when one is filled in — with the two numbers that make it: **Sheet width** and **Sheet
height** write straight to the sheet, and **Choose material** opens the same dialog the top bar
does. The sheet is still the one place those live; this is a second door to it, next to the sum
that depends on them. (The other door is the sheet tab: click the tab you are on and it opens
for editing.)

Two more numbers decide the layout, and both are about the material rather than the list: **Space between
the pieces** is the gap where two cuts would otherwise become one, and **Space at the edge** is the margin
where the clamps live. Press **Place 16 pieces** and the app moves the piece into the corner of that margin,
copies it across the sheet, and gives every copy the next row — copy two reads `{name#+1}`, copy sixteen
`{name#+15}`. It is one undo.

![A sheet the app has just laid out: sixteen rounded tags in four rows of four, from the corner
of the margin, each with a different name cut into it — Anna, Bram, Cees, Daan on the first row,
then Eva, Fien, Gijs, Hanna, and so on to Pim. The app counts "32 shapes": an outline and a
name for every place.](images/38-series-plate.png)

When the list is longer than the sheet holds, the app says what the rest becomes rather than
making more sheets:

> The list needs 2 of these sheets; the last one holds 7 pieces.

Those other sheets are **burns of this same sheet**, not new sheets — the same material going
back in the machine, counted by the run, with the same marks and the same redo. That is a
decision and not a shortcut: sheets full of copies would put a hundred versions of one drawing
in the document, they could not follow a list that changed afterwards, and a sheet has to name
its rows outright, which would leave the run's count of sheets and the sheets' own order
saying two different things about one job.

A few things it refuses, in these words: a piece bigger than the sheet (with both measurements in the sentence), a sheet that is already laid out ("This sheet has already been
filled"), a piece that reads nothing from the list, and a
piece that names a fixed row. And it will not lay out a piece that fills the sheet on its own:
"Only one of these fits on the sheet, so there is nothing to lay out. The series burns them
sheet by sheet."

Which means the last sheet is short. Fifty rows over twelve places leaves the fifth sheet with
two names on it and ten places empty. OpenKerf takes those ten shapes out of the job before it
goes to the machine, and says how many: "10 places on this sheet stay empty, because the list
has ended." That removal matters more than it sounds. Left alone, MeerK40t does not leave an
unfilled place blank — it engraves the placeholder, so the ply comes out with the nine
characters `{name#+2}` burned into it. That was measured, and it is the reason this exists.

Two consequences to keep in your head:

- **Blank rows cannot be skipped on a sheetful.** MeerK40t reads the rows for one sheet next
  to each other, so it cannot step over one in the middle. The tick is greyed with the reason:
  "Not possible here: one burn uses 12 rows that follow each other."
- **Changing the number of places re-partitions the burns.** Add a thirteenth tag halfway
  through and rows fall into different sheets than the ones you have already made. A run that
  has started notices, and refuses; see [The run](#the-run).

The other way to fill a plank is to lay the copies out yourself, in the rows and columns you
choose. Select the tag, open **Generators**, and on the **Repeat** tab tick **Each copy gets
the next name from the list** — then each copy gets the next row rather than a twelfth Anna.
That is a drawing operation and not a series setting; it is on [Shapes, text, images and
generators](shapes-and-generators.md#repeat).

## Which burn you are on

The bed shows the burn that is about to be made. Always — with a run going and without one,
after a page refresh, and after OpenKerf has been restarted. Point at row 3 in the window
and every text on the bed re-renders to row 3; the panel line under a selected text changes
with it.

That is the one thing this feature has to be trusted about, so it is worth saying what the
alternative looked like. Before this, the bed showed the name it happened to have rendered
with, the plan substituted again on its own while it was being built, and the spooler moved a
pointer of its own every time a job started. Three answers to one question, and the sheet in
your hand was the third. Now the row lives in one place, the register in MeerK40t is written
before every burn and never read back, and what you see is what the head cuts.

Where the number is said, and each of these reads the same one:

- the **On the bed** badge in the burn list;
- the panel line under a selected text, "On the bed now: 'Anna'.";
- the heading in the Burn tab, "Burn 3 of 5".

One honest exception, and it is MeerK40t's own: `{date}` and `{time}` are not columns. MeerK40t answers those itself, from the computer's clock, in its own format — `08/23/26`, month
first, whatever language the interface is in. A column *called* `date` cannot fix it, which
is why one is refused; see [What a column may be
called](#what-a-column-may-be-called). If you want a date on the sheet in your own order, put
it in a column of the spreadsheet and it becomes ordinary text.

![The bed with a keyring tag on it: a rounded rectangle with a hole and the word Anna engraved in the middle. The name itself is the selected shape, and in the panel on the right the Edit tab shows its size and position, the text quoted as "{name}", and under that the line "On the bed now: 'Anna'."](images/36-series-text.png)

## Burning only once

A jig is cut once and then holds fifty pieces in turn. So is the pocket the pieces sit
in, and the outline you burn round the plank to find the edge again.

Right-click the shape and choose **First sheet only** — "Burns only on the first sheet of a
series, like a jig". The same row reads **Burn on every sheet** on a shape already marked, so
it is one row with two wordings, like the fill row above it.

Two details worth knowing:

- **"First" means the first sheet of this run,** not row one of the list. Start a run at row
  12 and the jig goes on the bed with sheet 12, because that is the sheet you are making now.
- **The mark belongs to the drawing.** It travels in the project file, it can be set before a
  list is attached, and outside a series it withholds nothing — an ordinary burn cuts a shape
  marked "burn only once" like any other.

## The run

Burning is not done from the Series window. It is done from the **Burn** tab, by somebody
standing next to the machine, and the reason is one you will recognise: a second place to
press the button is a second answer to which sheet is coming.

With a list attached and nothing going yet, the Burn tab carries a block above the ordinary
controls: "5 burns are ready. Nothing has been burned yet." with "The first one engraves
Anna." under it and one button, **Start series**. That button sends nothing to the machine,
and its tooltip says so: "Nothing burns yet. You start every burn yourself."

Once it is going, the block is the run.

![The Burn tab with a series running. At the top the block headed "Burn 3 of 5" with a "Stop series" link on its right, the line "This one engraves Cees.", a progress bar with "2 of 5 burns done." under it, and the two buttons "Burn this one" and "Burned, next one". Below the block the ordinary check, in that order: the material, the size of the work, the box "Cutting comes before engraving." with "Sort by burn order", the button "Prepare job 0:25", grey because the series is burned with the buttons above, the line "This time is for the sheet on the bed. The 3 burns still to go take about 1:14 together.", the button "Preview" and the two layers with their settings.](images/37-series-run.png)

- The heading counts the sheets: "Burn 3 of 5".
- Under it, what this one puts on the material — "This one engraves Cees." — or, on a sheet
  whose row is empty, "This one is empty; nothing burns."
- A bar and, in words under it, "2 of 5 burns done.", because a bar cannot be read out and a
  colour cannot be counted.
- **Burn this one** sends the sheet to the machine and ticks it off. It answers "Burn 3 has
  been sent to the machine."
- **Burned, next one** moves on without burning: "Nothing burns. The next one appears on the
  bed." Use it when you have made a sheet some other way, or want to skip one.
- **Stop series** ends the count and keeps the list: "The list stays; OpenKerf forgets what
  has been burned." Stopping and starting again is therefore not a way to resume — starting
  writes an empty count.

When the last one is done: "Everything in this list has been burned. The series is
done."

**The check below it counts the afternoon, not the sheet.** The clock on the start button
is one sheet. Under it, when there is more than one to go, stands the rest: "This time is for
the sheet on the bed. The 3 burns still to go take about 1:14 together." Both numbers come off
the same estimate, so they cannot disagree with each other. See
[Burning](job.md#time-material-and-zero-point).

### A sheet that came out wrong

It happens. The tape lifted, the focus was off, the name was misspelt in the spreadsheet.

Open the Series window, find the row, and take **Burn this one again** from its **⋯** menu.
That un-ticks the burn and points the bed at it. Go back to the Burn tab and press **Burn this
one**.

You do not have to do it there and then, and you do not have to remember where you were.
Freeing rows 12 to 14 and burning them puts the pointer back to where the list had got to —
to row 20 and not to row 15 — because "next" means the earliest burn that is not done, and
not the one after this. Nothing is typed and nothing has to be remembered.

Pressing **Burn this one** on a sheet the run has already made asks first: "This one is already burned. Burning again goes over the same work: only
do that when the last attempt failed. Confirm to go on." A second press, on
**Burn this one again**, goes ahead.

### What stops a run

Three things, and each says which of them it is.

- **The drawing changed.** A run is a count of sheets made from *this* drawing, so the run
  block turns amber and the burn button goes off. The reason is one of two sentences, because
  the punishment differs: "The drawing has changed since this series started.", or "The number
  of pieces on a sheet changed since this series started." Under either: "Stop the series and
  start again to use the drawing as it is now. What is burned stays burned."
- **The other run.** A tile run and a series both decide what the next burn is, so neither
  starts under the other. Both directions are refused, and each names the one to stop.
- **Opening a project.** Replacing the drawing while a series is going is refused rather than
  quietly ended, because the count is yours and a click is cheaper than losing it.

The plain **Prepare job** button in the check is off during a series too, and so is **Start
now** after arming: pressing either would burn one sheet and count nothing. OpenKerf refuses
it as well, so nothing gets round it by coming from another tab.

## A series with print and cut, and not with tiles

**Print and cut goes with a series.** A series changes what a text says; it does not move
anything on the bed. So a sheet you have measured with the two-mark alignment burns at the
measured pose, and every sheet of the series after it does too — the alignment is applied
while the job is planned, in the same place it always was. A zero point works the same way.
See [Burning](job.md#print-and-cut).

**A tile run does not.** Tiling cuts one design into tiles and keeps a count of
which piece is next; a series keeps a count of which sheet is next. Two counts of "what comes
after this" is one too many, and whichever you start second is refused, naming the first. If
you really need both — a poster-sized sheet of numbered parts — burn the tiles of one sheet,
stop the tile run, and move the series on by hand.

## When it goes wrong

Every refusal below is what the app actually says, and the four at the top are the ones you
will meet first.

**A placeholder no column fills.** You typed `{naam}` and the column is called `name`, or you
swapped the list for one that does not have it. Refused when you type it and refused again at
the burn: "There is no column “naam” in the list, so this text would burn nothing.
Change the text, or import a list that has the column." This one
is worth a refusal because the failure without it is silent: the shape renders as nothing,
disappears off the bed, and still counts as work in the job — a sheet with a frame and no
name, and not a word said.

**A placeholder before there is a list.** "A text uses a column, but there is no list. Import a list in the Series
window, or change the text."

**A placeholder counting backwards.** `{name#-1}` looks like it should read the row before
this one. It does not — it reads the list's own bookkeeping and engraves a number out of it.
Refused where you type it: "A column in a text cannot count back. Use the current row or a later one."

**A bracket that is not a placeholder.** There is no way to engrave a curly bracket as a
bracket; MeerK40t treats every one of them as the start of a name. So a stray or doubled
bracket in a text is refused — "Curly brackets can only stand around a column name, once each. They cannot
be burned as text." — and so is a bracket in one of your
cells: "Row 7 has a curly bracket in the column “name”, and that cannot be burned.
Take it out of the file and import it again."

Reading the file:

- Nothing OpenKerf can decode: "This file is not a list OpenKerf can read. Save it in your spreadsheet
  as CSV UTF-8 and try again."
- An empty file: "This file is empty. Save your list from the spreadsheet again and choose
  it once more."
- Names and nothing under them: "This file has column names but no rows below them. Add rows and import it again."
- Too many rows: "This list has 1200 rows, and a series takes at most 1000. Split the list."
- Too large a file: "This file is bigger than 5 MB, too big for a list of names. Check that
  it is the right file."
- A file you picked before OpenKerf was restarted: "That list is no longer there. Choose the file again."

Counting numbers:

- No column name: "A numbered list needs a name for its column. Fill one in."
- A step of nothing: "With a step of zero the counting never ends. Use 1, or another step."
- A range that makes nothing: "Counting from 250 to 1 in steps of 1 gives no rows. Turn the step around,
  or swap the first and last number."
- Silly padding: "A number of 20 digits is not possible. Use 0 for no zeros in front, or
  at most 12."

Attaching and starting:

- "This list has no rows, so there is nothing to burn. Import another list."
- A column the design reads that is blank all the way down: "The column “name” is empty in every row, so there is nothing to burn. Fill
  the column in and import the list again."
- Nothing on the bed reads the list, so every sheet would be identical: "No text on the bed uses the list, so every burn would be the same. Put
  a column in a text first."
- Every row skipped: "Every row misses a value and empty rows are skipped, so nothing burns.
  Fill in the list, or do not skip empty rows."
- Starting past the end: "This list has 5 rows, so it cannot start at row 40. Choose an earlier row."
- Starting a second one: "A series is already going. Starting again would lose which sheets have
  been burned, so stop it first."

While it runs:

- The plain Burn button: "A series is going. Press “Burn this one”, or stop the series."
- Changing the list: "A series is going, so the list stays as it is. Stop the series before you
  change the list."
- Opening a project: "A series is going, and it belongs to the design you have open. Stop the
  series before you open another design."
- A tile run: "A series is going, and tiles cannot run at the same time. Finish or stop
  the series first." And the other way round: "A tile run is going, and a series cannot run at the same time. Finish or
  stop the tile run first."
- Burning with nothing going: "There is no series going. Start one first."
- A row the run has no burn for: "There is no burn for row 51 in this series. Choose another row."

And one that comes back from a project file rather than from you: "The list in this project cannot be read, so the project was opened without
it. Import the list again."

## What a column may be called

Three rules, and all three are refused at import rather than discovered on material.

**Not a name MeerK40t keeps.** `date`, `time`, `version`, and anything beginning with `op_`
belong to MeerK40t. It answers them itself before it ever looks at your list, so a column
of that name would be accepted and then silently ignored. "A column cannot be called date, time or version, or start with op_. Rename
it in your file and import it again." A column that is already in your list under such a name is marked
in the columns table with the badge **Name not allowed** and the reason: "OpenKerf cannot use
this name. Rename the column and import again."

**No curly brackets in the name.** "A column name cannot hold a curly bracket. Rename the column in your file
and import it again."

**Case does not distinguish two columns.** MeerK40t folds every name to lower case, so
`Name` and `name` are one column to it. Your own spelling is what the window shows and what
the menu offers; only the matching is case-blind.

## What this cannot do yet

Said plainly, because the alternative is finding out on material.

- **Nobody has burned a series on real hardware.** Everything on this page is measured against
  MeerK40t and the cut plan — which is as far as a computer without a laser goes. Single
  jobs have burned on a Ruida over OpenKerf's own line, but fifty sheets is fifty jobs, each
  a file sent to the machine, and that run has not been made. So make the first one **four
  rows on scrap**, watch the connection, and only then put customer stock in the machine.
- **One sheet per press, by design.** There is no unattended chaining and no queue of fifty.
- **Burn order across pieces is not optimised.** One job per row means the pieces burn in row
  order, which is what you want when you press stop — whole pieces done and a known row to
  resume from — but MeerK40t no longer reorders travel across them. What the machine's own
  within-layer ordering does with a scattered sheetful has not been measured.
- **OpenKerf does not lay fifty pieces out on a plank for you.** Repeat with **Each copy gets
  the next name from the list** gives each copy the next row and you place them, which is also
  the only way to lay tags around a knot in the wood.
- **The window is a desktop window.** It stacks on a narrow screen and it works. The run block
  in the Burn tab is the part you need standing at the machine, and that one is built for a
  small screen.
- **A project file carries the list.** Mailing a project mails the names in it, which is what
  makes a project openable at the other end — and worth remembering when the names are
  somebody's customers. What does not travel is the run: the receiver gets the list, not your
  half-finished afternoon.
