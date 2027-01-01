# Reference: shortcuts, actions and settings

This page lists every keyboard shortcut, every operation OpenKerf can perform on
your work, and the settings that apply to the whole app rather than to one
design. It is meant for looking things up, not for reading through.

Operations are not repeated per place: one list feeds the right-click menu, the
action bar above the bed and the keyboard, so a name, a shortcut and the
reason something is greyed out are the same wherever you meet them. The last
column of each table gives the name OpenKerf uses internally — handy when you
report a problem, and ignorable otherwise.

## Keyboard shortcuts

The first notation is what a Mac shows, the second what Windows and Linux show.
OpenKerf writes the one that matches the keyboard you are on.

### History and clipboard

| Keys | What it does | |
|---|---|---|
| ⌘Z / Ctrl+Z | Undo | `undo` |
| ⌘⇧Z / Ctrl+Shift+Z | Redo | `redo` |
| ⌘X / Ctrl+X | Cut the selection | `cut` |
| ⌘C / Ctrl+C | Copy the selection | `copy` |
| ⌘V / Ctrl+V | Paste | `paste` |
| ⌘D / Ctrl+D | Duplicate the selection | `duplicate` |
| ⌫ / Del | Delete the selection | `delete` |

### Project

| Keys | What it does | |
|---|---|---|
| ⌘O / Ctrl+O | Open a project | `open` |
| ⌘S / Ctrl+S | Save now, and keep this moment as a previous version | `save` |
| ⌘⇧S / Ctrl+Shift+S | Save a copy under another name, and go on in it | `saveAs` |

The arrow beside the project name in the top bar opens these rows. Below 880 px wide the
same rows are under **More** on the tool rail; the bar keeps a mark that says whether the
project is saved, and the name when it fits.

| Row | What it does | |
|---|---|---|
| New | Puts away the open project and starts with an empty bed; the library stays | `project.new` |
| Open… | Opens the **Open** window with every project, newest first (⌘O) | `project.open` |
| Save | Saves now and keeps this moment as a previous version; asks a name when there is none (⌘S) | `project.save` |
| Save a copy… | Asks a name and goes on in the copy (⇧⌘S) | `project.saveAs` |
| Previous versions… | Opens the window **Previous versions of “{name}”** | `project.versions` |
| — line — | | |
| Add a design… | Reads a file into the sheet you are on — SVG, DXF, RD, G-code or an image — and adds it to what is there | `sheet.add` |
| Export → OpenKerf project | Downloads the whole project as one file | `project.download` |
| Export → This sheet as SVG | Downloads this sheet as SVG, for another program; no layers, material or machine | `sheet.export` |

Behind ⋯ on a card in the **Open** window are **Rename** (`project.rename`),
**Duplicate** (`project.duplicate`), **Download** (`project.fetch`) and **Delete**
(`project.delete`).

Nothing is asked first, because the open project is saved before another one opens. Only
when it cannot be saved does a window come, "The latest changes are not saved", with
**Cancel**, **Go on without saving** and **Try again**, which saves and then goes on with
what you asked for. If the work has changed again since the question, on another screen for
instance, **Go on without saving** asks once more, so nothing newer is lost.

### Selecting

| Keys | What it does | |
|---|---|---|
| ⌘A / Ctrl+A | Select all | `selectAll` |
| Esc | Deselect | `clearSelection` |
| Alt+click | Walk down a pile of overlapping shapes, one click deeper each time | — |
| ⌘L / Ctrl+L | Lock the selection, or unlock it when it is already locked | `lock` |

### Arranging

| Keys | What it does | |
|---|---|---|
| ⌘G / Ctrl+G | Group | `group` |
| ⌘⇧G / Ctrl+Shift+G | Ungroup | `ungroup` |
| ⌘U / Ctrl+U | Ungroup — the same operation on the key LightBurn uses | `ungroupAlt` |
| ⌘⇧H / Ctrl+Shift+H | Mirror horizontally, about the vertical axis | `mirrorH` |
| ⌘⇧V / Ctrl+Shift+V | Mirror vertically, about the horizontal axis | `mirrorV` |
| , | Rotate 90° anticlockwise | `rotateLeft` |
| . | Rotate 90° clockwise | `rotateRight` |

### Bridges

| Keys | What it does | |
|---|---|---|
| ⌘⇧B / Ctrl+Shift+B | Add bridges to the selection, four of 2 mm; on a shape that already has them, remove them | `bridges` |

Chrome uses this combination for its bookmarks bar, and unlike ⌘0 it does hand it
over: with the bed focused the bar stays as it was and the bridges land on the
selection.

### The node tool

These work while the Nodes tool has a node in hand — click a knot on the shape, or
tab to it and press Enter.

| Keys | What it does | |
|---|---|---|
| ⇧I / Shift+I | Add a node halfway along the piece after this one | `nodeAdd` |
| ⇧U / Shift+U | Make that piece a curve | `nodeCurve` |
| ⇧L / Shift+L | Make that piece straight again | `nodeCorner` |
| ⌫ / Del | Remove the node — not the shape | `nodeRemove` |

Shift+U and Shift+L are Inkscape's own keys for the same two operations. Inkscape
adds a node with Insert; a Mac keyboard has none, so it is Shift+I here.

### Moving with the arrow keys

| Keys | What it does |
|---|---|
| ← ↑ → ↓ | Move the selection 0.1 mm |
| Shift + arrow | Move the selection 1 mm |

Both need something selected and a session that may write.

### Zooming

Bare digits, because the browser keeps ⌘0, ⌘+ and ⌘− for its own page zoom and
will not hand them over. Binding those would rescale the page instead of the
bed.

| Keys | What it does | |
|---|---|---|
| 1 | 100% (actual size) | `zoomHundred` |
| 2 | Show the selection | `zoomSelection` |
| 3 | Zoom to your work | `zoomAll` |
| 0 | Show the whole bed | `zoomBed` |
| ⇧1 | Zoom to your work — the older key, still working | `zoomAllOld` |
| ⇧2 | Show the selection — the older key, still working | `zoomSelectionOld` |
| ⌘⇧A / Ctrl+Shift+A | Show the selection — LightBurn's key | `zoomSelectionLightburn` |
| + | Zoom in a step | `zoomIn` |
| − | Zoom out a step | `zoomOut` |

### Before a job runs

| Keys | What it does | |
|---|---|---|
| ⌥P / Alt+P | Open the **Preview**: what burns, the order, the travel and the clock | `cutPath` |

Alt+P is LightBurn's own key for its preview, and the browser hands it over — with
the bed focused the window opens and nothing else moves.

### While a job runs

| Keys | What it does |
|---|---|
| ⌘ + . / Ctrl + . | Stop: abort the job right away (on a Ruida: see below). |
| Pause | Pause the job, and press again to resume. |

While the cursor is in a field only **Save**, **Save a copy** and Stop still work; a
full stop without ⌘ or Ctrl is then a decimal point. While a window is open the
shortcuts do nothing to the drawing behind it, and Stop still works.

On a Ruida, Stop ends a running job, but it does not halt a move, **Show outline** or a move
that is already under way, and with nothing running it is not held over for the
next job: it goes to the controller at once and that is all. For a moving head the
stop button on the machine is the stop; see
[Burning](job.md#what-stop-does-on-a-ruida).

While a job runs the machine refuses everything that would move the head, and
releasing the motors is refused with it: letting go mid-burn takes the drive out
from under a head that is following a path, and the job is lost. Stop the job
first, then release them. Stopping itself is never refused.

The pen tool has keys of its own while a line is under construction, and they are
its alone: Enter or a double-click finishes the line, Backspace takes back the
last point, and Escape cancels the line.

## The action bar above the bed

The strip between the top bar and the drawing. Four groups of icon buttons,
separated by thin dividers, with a "More" button at the end and, on the right,
what is selected — "Select a shape on the bed", "1 shape selected" or "{n}
shapes selected".

![The OpenKerf window with a circle selected. Above the bed the action bar shows undo and redo, then two groups of four alignment icons, then group, ungroup and the two mirror buttons, a More button, and on the right the words "1 shape selected". The right-hand panel is on the Edit tab and gives width, height, X, Y and angle of the ellipse, and under Bridges the unticked "Leave bridges in the cut".](images/07-selection.png)

| Button | What it does | |
|---|---|---|
| Undo | Step back one edit | `undo` |
| Redo | Put back what you undid | `redo` |
| Align left | Line the selection up on its leftmost edge | `align-left` |
| Centre horizontally | Line up the horizontal centres | `align-centerh` |
| Align right | Line the selection up on its rightmost edge | `align-right` |
| Distribute horizontally | Equal gaps left to right | `align-spaceh` |
| Align top | Line the selection up on its topmost edge | `align-top` |
| Centre vertically | Line up the vertical centres | `align-centerv` |
| Align bottom | Line the selection up on its bottom edge | `align-bottom` |
| Distribute vertically | Equal gaps top to bottom | `align-spacev` |
| Group | The shapes move together from now on | `group` |
| Ungroup | Undo a group, so the shapes move on their own again | `ungroup` |
| Mirror horizontally | Left becomes right. Click again to undo it. | `mirrorH` |
| Mirror vertically | Top becomes bottom. Click again to undo it. | `mirrorV` |
| More | Opens the menu a right-click would open in the same state: the selection's rows when something is selected, the design's rows when nothing is. Its tooltip reads "All actions. You can also right-click a shape" | — |

The eight alignment buttons also sit together in the right-click menu, under
"Align and distribute" (`align`), as two rows of four.

## Right-click on a shape

The order is the order of every desktop application: the clipboard first, then
arranging, then the shape itself, then where it belongs, and only at the bottom
what removes it. A misplaced click here hits "Copy", not "Remove".

### Under the pointer

| Row | What it does | |
|---|---|---|
| Under the pointer | Appears only when more than one shape lies under the click. Lists them by name, size and stacking order, with a tick on the one you have; picking a row selects exactly that shape. | `under-pointer` |

![The window with a numbered list headed "Under the pointer" over the bed, naming the overlapping shapes with their sizes in millimetres.](images/08-under-pointer.png)

### Clipboard

| Row | What it does | |
|---|---|---|
| Cut | Take the selection off the bed onto the clipboard | `cut` |
| Copy | Put a copy of the selection on the clipboard | `copy` |
| Duplicate | A copy straight onto the bed | `duplicate` |

### Arranging and rotating

| Row | What it does | |
|---|---|---|
| Align and distribute | The eight buttons above, as a grid of icons | `align` |
| Group | The shapes move together from now on | `group` |
| Ungroup | The shapes move on their own again | `ungroup` |
| Mirror horizontally | About the vertical axis | `mirrorH` |
| Mirror vertically | About the horizontal axis | `mirrorV` |
| Rotate | Submenu with the three turns below | `rotate` |
| 90° anticlockwise | A quarter turn to the left | `rotate-left` |
| 90° clockwise | A quarter turn to the right | `rotate-right` |
| 180° | Upside down | `rotate-180` |

### Combining shapes

Under "Combine" (`combine`). The result is one path; the shapes that went into
it disappear.

| Row | What it does | |
|---|---|---|
| Union | One outline around everything | `bool-union` |
| Subtract | The later shapes taken out of the first | `bool-difference` |
| Intersection | Only what all of them cover | `bool-intersection` |
| Exclude | Everything except where they overlap | `bool-xor` |

### Editing the path

Under "Edit path" (`path`).

| Row | What it does | |
|---|---|---|
| Offset… | A new path beside the existing one, at a distance you type; the original stays. A page in the panel, with the result on the bed | `path-offset` |
| Simplify | Fewer points for the same line | `path-simplify` |
| Nest | Pack the selection close together to save material | `path-nest` |
| Split into separate shapes | Break one path into its loose pieces. When it can, the row counts them: "Split into 4 shapes". | `path-split` |
| Hatch | Fill the shape with lines to burn, in a layer of their own | `path-hatch` |
| Wobble | Make the line curl as it burns, and move it to a layer of its own | `path-wobble` |
| Remove duplicates | Removes shapes that lie exactly on top of another one and says how many went, with Undo beside it | `path-duplicates` |

### The shape itself

| Row | What it does | |
|---|---|---|
| Corners… | Round or chamfer. A page in the panel, with the result on the bed | `corners` |
| Make a stencil… | Finds the parts a cut-out would set loose — the inside of an O — and bridges them to the sheet. Two settings on a page in the panel, with the result on the bed, and it says how many islands it found and how far the shortest bridge has to reach | `stencil` |
| Add bridges (4 × 2 mm) | Leaves small gaps in the cut, so the part stays in place | `bridges` |
| Remove bridges | The same row on a shape that has them: the cut closes again and the part comes loose | `bridges` |
| Fill | An area layer then burns the whole area instead of just the outline | `fill` |
| Remove fill | The same row on a shape that already has a fill: without a fill an area layer burns only the outline | `fill` |
| Edit text… | Only on text: change the words, the font and the size. A double-click on the text does the same | `text` |
| Insert column | Only on text: a submenu with a row per column of the attached list, each labelled with the column's own name; picking one appends its placeholder to the text. With exactly one column there is no submenu and the row is that column, reading "Insert {column}". Greyed without a list. | `insert-column` |
| First sheet only | In a series this shape burns on the first sheet only — a jig, or the pockets the pieces sit in | `burn-once` |
| Burn on every sheet | The same row on a shape already marked: it goes onto every sheet of the series again | `burn-once` |
| Crop | Only on an image: then drag a box over the image | `crop` |
| Undo crop | Only on an image you cropped: the whole picture back | `uncrop` |
| Vectorise | Only on an image: turns the image into paths | `vectorise` |
| Lock | Protects the shape from moving, sizing and deleting (⌘L) | `lock` |
| Unlock | The same row on a locked shape: it can be dragged again | `lock` |

### Where it belongs

| Row | What it does | |
|---|---|---|
| Layer | Submenu with a tickable row per existing layer — a shape may sit in more than one — and the three rows below | `layer` |
| Cut layer only | Put it in the cut layer and take it out of the others | `layer-only-cut` |
| Line layer only | The same, for engraving lines | `layer-only-engrave` |
| Area layer only | The same, for engraving an area | `layer-only-raster` |
| Move to another sheet | Submenu of the project's other sheets; only there when the project has more than one | `sheet` |

### At the bottom

| Row | What it does | |
|---|---|---|
| Remove | Off the bed. Red, and never the first row. | `delete` |

## Right-click on the bed

This menu is about the view and the whole design, not about one shape.

| Row | What it does | |
|---|---|---|
| Paste here | Paste at the point you right-clicked: "The top left corner lands where you clicked". Away from a click point the row simply reads "Paste". | `paste` |
| Select all | Everything on this sheet | `selectAll` |
| Deselect | Nothing selected any more (Esc) | `clearSelection` |
| Zoom to your work | Under the heading "View" | `zoom-all` |
| Show the selection | Zoom to what is selected | `zoom-selection` |
| Show the whole bed | Zoom to the bed, whether there is work on it or not | `zoom-bed` |
| 100% (actual size) | A millimetre on screen is a millimetre on the bed | `zoom-hundred` |
| Snap | On or off; the explanation reads "To the grid and other shapes. Hold Alt to skip it once" | `snap` |
| Show layer numbers | On or off; the small numbers beside each shape | `layerNumbers` |
| Show the material | On or off; on, the bed looks like the material; off, it shows the colours of the layers | `asMaterial` |
| Move design to bed | Moves the whole design back inside the bed, in one piece as long as it fits, "Also what lies off screen, where you cannot click it" | `rescue` |
| Preview | Opens the window **Preview**: what burns, in what order the machine burns, where it travels without burning, and how the time builds up (⌥P) | `cut-path` |
| Files on the machine | Opens the **Files on the machine** window: the files a Ruida keeps in its own memory, read from the controller. Read-only; a stored file is started on the machine's panel. See [On the machine](controller.md) | `controller-files` |
| Set up series | Opens the **Series** window: "Give every copy its own text from a list". The same door as the button on the tool rail; no shortcut. See [Variable text](variable-text.md) | `series` |
| Remove duplicates | The same operation as in the shape menu, over the whole sheet | `canvas-duplicates` |

## Right-click on a node

With the Nodes tool active, a right-click on one of the shape's own points. It is
a menu about one point of one shape, so it has reasons of its own — see the table
of greyed-out reasons below.

| Row | What it does | |
|---|---|---|
| Add node | Halfway along the piece after this node. A double-click on the line puts one exactly where you click. | `node-add` |
| Make this a curve | The line stays put and gets a handle to bend it | `node-kind` |
| Make this straight | The same row on a piece that is already curved | `node-kind` |
| Remove node | Red, and at the bottom. It removes the point, not the shape. | `node-remove` |

## Right-click on a layer

The same menu opens from the **⋯** beside the name of the chosen layer, at the bottom of the
Layers tab.

![The Layers tab: a table of four layers — Logo area, Fine lines, Caption and Outline — each with its number in its colour, its kind, speed, power, passes and a switch. "Fine lines" is grey, its switch is off and it says "Lines, off". Under the list the edit area of "Outline", the layer in the colour for new work.](images/09-layers.png)

| Row | What it does | |
|---|---|---|
| Select its 3 shapes | Selects them on the bed, so you can see what is in the layer. The row counts them, and reads "Select its shape" when there is one. | `layer-select` |
| Put selection in layer | Adds what is selected to this layer; on a selection already in it the row reads "Take out the selection" | `layer-put` |
| Burn this layer | On or off; the explanation reads "When this is off, the layer is not burned" | `layer-burns` |
| Show on the bed | Show or hide the layer while drawing; the explanation reads "Changes only what you see, not what burns" | `layer-visible` |
| Burn earlier | One place up in the burn order | `layer-up` |
| Burn later | One place down in the burn order | `layer-down` |
| Choose material setting… | Opens the material library with this layer as the target of **Use for**: "Pick a speed and power from the material library for this layer." | `layer-material` |
| Remove layer | Red. "The shapes stay on the bed." | `layer-remove` |

## Right-click on a row in the material library

The **Material library** window has two lists and both of them carry the same **⋯** at the
end of a row, opening the same menu a right-click on the row does. They are not bed
operations, so they are not in `actions.ts` and have no shortcuts; they are here because
this page is where you look up what a menu holds. The whole of it is on
[The material library](library.md).

On a setting:

| Row | What it does |
|---|---|
| Use for layer {n} | Puts this speed and power on that layer, like the main button of the window. Reads "Use" when there is no layer to name, and is off when the setting is for another kind of layer. |
| Source and photo | Unfolds where the numbers came from, with the photo of the test grid — explanation "Where these values come from" |
| Change the values | Speed, power, line spacing, passes, thickness, note and machine profile. Material, operation and source stay fixed. |
| Make a test grid for {material} | Opens the test grid window with this material filled in |
| Share with Presetariat | Unfolds what this setting would go into the catalogue as — a measurement or a starting point, and why — asks for your GitHub handle the first time, and then opens a pre-filled proposal in a new tab |
| Remove setting | Red, and at the bottom. Asks under the row, and says when the setting was measured. |

On a material:

| Row | What it does |
|---|---|
| Show only this material | The same narrowing as the checkbox in the header |
| Make a test grid | Opens the test grid window with this material filled in |
| Rename material… | The name, and the other names it answers to |
| Merge with another material… | Moves the settings, test grids, recipes and photographs onto another material |
| Remove material | Red, and at the bottom. Counts what would go before it asks. |

## When an operation is greyed out

A grey button always says why, in its tooltip — and that is now true of every control in
the app and not only of the rows in the menus. It was true of 91 of the 180 before this
round; the other 89 went pale and said nothing, which the code itself calls a riddle.

Two of the reasons below carry most of them: "OpenKerf is still busy with something
else" while an edit is on its way back, and "Enter the access code first" for a session
that may not write. These are all of them:

| Message | What to do |
|---|---|
| Enter the access code first | Fill in the access code in the Burn tab — see below |
| OpenKerf is still busy with something else | Wait a moment; the previous edit has not come back yet |
| Select a shape first | Nothing is selected |
| Select at least two shapes | Aligning, grouping and combining need something to work between |
| Select at least three shapes | Two shapes have no gap to spread |
| The selection is not in a group | Nothing to ungroup |
| This shape is one piece | There is nothing to split |
| The clipboard is empty | Copy or cut something first |
| Nothing is selected | For clearing the selection and zooming to it |
| The bed is empty | For select all, fit in view and putting everything on the bed |
| This layer is empty | There are no shapes in it to select |
| This layer already burns first | It cannot move up |
| This layer already burns last | It cannot move down |
| This layer belongs to a test grid | A test grid's layers are evidence; they are locked |
| A line, text or image cannot have bridges | Bridges work on a rectangle, an ellipse, a polyline or a path |
| Add a list in the Series window first | Inserting a column needs a list to take it from — attach one first, see [Variable text](variable-text.md#the-list) |
| Click a node first | The node operations act on one point; click a knot to take it in hand |
| This is the last node; nothing comes after it | The end of an open line has nothing leaving it to bend or divide |
| A closed shape needs three nodes | Removing this one would leave no shape behind |
| A line needs two nodes | The same, for an open line |
| Add a layer on the Layers tab first | Applying a setting needs a layer to put it on |
| No connection to OpenKerf, so this button does nothing now | The page cannot reach OpenKerf. Everything that would write is off until it is back; selecting, dragging a node, measuring and zooming keep working, because they need nothing from it |
| Type a name first | The field above it is empty |
| Type a text first | A QR code, a barcode and arc text are made out of a text |
| Type at least two letters | For the clipart search |
| Choose a material first | Merging needs the material to merge into |
| There is nothing here yet | The list, the choice or the picture it works on is still empty |
| OpenKerf is still reading the photo | The test grid is being looked up from its code |
| Nothing has been read yet | The answer this button acts on has not come back |
| Enter a speed and a power first | A setting you enter yourself needs both numbers |
| Nothing falls out of this shape, so it needs no bridges | For the page **Make a stencil** |
| There is only one material to merge | Merging needs a second material to merge into |
| Not possible while a job is running | The machine is busy; sending it a file has to wait until the job is done or stopped |
| This machine cannot keep files in its memory. Only a Ruida can. | Sending a job to the machine's memory is something only a Ruida controller does |
| This only works with a Ruida controller | The active machine is not a Ruida, so it has no files or settings to read — see [Files on the machine](controller.md) |
| Connect to the laser first | Reading the controller needs the line; connect in the Burn tab |
| There is nothing to burn | Nothing is in a layer that burns, so there is no job to start or to send |

A refusal that only shows up after you press is a different thing, and it is a
whole sentence rather than a tooltip. The ones for sending a job to the machine's
memory — a transfer that stops halfway, and what is then left on the panel to
delete — are written out in [Burning](job.md#sending-the-job-to-the-machine).

On the tool rail the same rule applies with its own wording: a tool you cannot
use reads "{name}: enter the access code first", and every tool except Select is
off without one.

## Numbers with a comma or a point

A number field shows the decimal mark of your language, 3.5 in English and 3,5 in Dutch, and
takes both when you type. `1.250` can mean two things. When only one of them is possible in that
field, the field takes that one; when both are, it asks: "This can be {one} or {other}. Type one
of the two."

## Language

The globe button at the right-hand end of the top bar, with the two-letter code
beside it. It opens a short menu headed "Language":
English and Nederlands, each spelled in its own tongue, with a tick on the one
you are in.

![The window with the language menu open at the top right: the heading LANGUAGE, a ticked "English" and below it "Nederlands".](images/25-language.png)

The choice takes effect at once and is remembered in this browser. Without a
choice OpenKerf follows the browser's own list of preferred languages and falls
back to English, which is the source language and therefore always complete.

Numbers and dates change with it: 3,5 mm in Dutch, 3.5 mm in English. Names of
materials, layers and sheets do not — those are your words and stay as you typed
them.

## Notifications

The bell beside the panel tabs on the right. It carries its own state: crossed
out means off or blocked, so you can see it without clicking. Its tooltip reads
"Notifications are on" or "Notifications are off". Clicking it opens the
page **Notifications** in the panel; clicking it again, the back arrow or Escape closes it.

On the page:

- A switch, "Notify when a job is done or gets stuck", with the line "Also when
  this tab is in the background."
- What the browser makes of it, in one sentence: "You have not given permission
  yet.", "This browser may show notifications.", "This browser blocks
  notifications from OpenKerf." or "This browser cannot show notifications."
- The button "Give permission" while the browser has not been asked, and "Send
  test notification" once permission is there.
- The last notification, with the time it was sent, and the note "(not shown,
  because the screen was on or notifications are off)" when the browser kept it
  to itself.

OpenKerf asks the first time there is something to report — while a job is
running, not before — with the question "Get a message when this job is done?"
and the buttons "Not now" and "Turn on notifications". Saying no here costs
nothing: the browser is only asked after a yes, and you can turn it on later in
the Notifications page.

What arrives: the job is done, the job went away long before its time was up ("The job has
stopped", as when somebody presses stop on the laser itself), the connection dropped during a job, and the
progress counter has stopped moving. The page ends with the limit, in the
app's own words: "OpenKerf cannot see fire or smoke and does not stop the
machine. Stay near a running job."

**When it goes wrong.** If you once refused the browser's question, the switch
stays off and cannot be moved, and the page says what to do: "Click the icon
to the left of the address, allow notifications and reload this page. On a
tablet, look in the browser’s site settings." A notification the browser then
swallows is reported as "The browser did not show the notification. Closing
OpenKerf and opening it again often helps."

## Use on a tablet

The tablet button at the right of the top bar, on the computer OpenKerf runs on. Press
**Let a tablet in**, point the camera of the tablet at the QR code and open the link: the
tablet has the address and the access code at once. The tablet has to be on the same
network as this computer.

![The window Use on a tablet: a QR code on the left; beside it "Point the camera of the tablet at the code and open the link.", the address http://192.168.1.20:8080/ and the access code K7QM-4XRB. Under it the buttons New access code, Stop letting tablets in and Close.](images/60-tablet.png)

It stays on when OpenKerf starts again, with the same code. **New access code** shuts out
every tablet that had the old one; **Stop letting tablets in** closes it altogether. Whoever
has the access code can change your design and start the laser. Without it, others on the
network can still look, at your design, your library and the camera. So do not leave it open on
a network you share with strangers. The line to the tablet is not encrypted.

**When it goes wrong.** "This computer is not on a network. Connect it to the Wi-Fi the
tablet is on, and try again." When the link does not open on the tablet, it is mostly on
another network, such as one for guests, or the firewall of the computer holds it back: on a
Mac, allow Python under System Settings, Network, Firewall. With a VPN on, try it without.

The button is not there in a window narrower than 1024 pixels, on the tablet itself, nor when OpenKerf was started with a code of
your own (`-t`, Docker) or without the built interface (`-f`). Behind a web server of your own on
the same computer, always start it with `-t`: then whoever comes in through it needs that code.
Without `-t` OpenKerf refuses a name that could be a website, for a website could use one
to look in: "OpenKerf does not answer to this name." An address, `localhost` and names of a
home network, such as `mymac.local`, do work. Started with `-b 0.0.0.0` it shows the code and cannot be closed.

## The access code

When OpenKerf is reachable from your network it asks for an access code
before anything may change or move. Until it has one, the app is read-only:
drawing tools are off, edits are refused, and the machine will not budge.

On the computer OpenKerf runs on itself you never need it. A tablet that scans the QR
code gets it by itself; see [Use on a tablet](#use-on-a-tablet). Otherwise the field is in
the Burn tab, at the top, labelled "Access code", with the hint "On the computer OpenKerf
runs on, press “Use on a tablet” at the top. The code is in that window." Capitals and the
dash do not matter. Press Save, and the tools come to life.

![The Burn tab before a burn: the material row, the box "Cutting comes before engraving." with "Sort by burn order", the line about three layers with settings that are not tested, the filled "Prepare job 3:26" with its arrow, the collapsed "Control the machine", the button "Preview", the four layers with their settings and the collapsed "Messages from the machine".](images/12-job-preflight.png)

**When it goes wrong.** An access code OpenKerf does not accept turns the label into
"This access code is not right". The field stays, so you can put a different one in.
With a code that was given at the start, as in Docker, the hint reads "It is the code
OpenKerf was started with. Ask whoever set it up."
Elsewhere a blocked edit reads "The access code is missing or wrong, so you
cannot edit."; the machine buttons say "Enter the access code first"; the tool
rail says "{name}: enter the access code first".

## The rotary

Not an app-wide setting but a machine-wide one, and this is where people look for
it: **Machine → Your machines → Rotary**, per machine. It holds the switch **Burn
on a round object**, the kind of rotary with its diameter or circumference, the Y
scale, a calibration from a burned line, and the ten steps to work through at the
laser. While it is on, homing is refused and the check says the rotary is on
before every start. The whole of it is on [The rotary](rotary.md).

## What kind of laser it is, and how strong

Machine-wide as well, and asked once: **Machine → Your machines → Settings**, under the
fieldset **The laser**. It holds **Kind of laser** — "CO2 with a glass tube", "CO2 with an
RF metal tube", "Diode", "Fiber", "UV" or "Not known" — the **Tube power** in watts, with
the tick box "Power not known" as a real answer, and the **Lens** in mm. The wizard asks
all three on its **Set up** screen; the material library offers the same three for the
machine you are on.

They decide one thing: which settings measured on somebody else's laser can be a starting
point for yours. Without them nothing matches at all. See [Getting
started](getting-started.md#setting-up-the-machine) and [The material
library](library.md#starting-points-from-the-shared-catalogue).

## The camera

Only there when a camera is attached: a pill at the bottom left of the bed,
reading "Camera". Clicking it starts the picture and lays it over the bed;
clicking it again stops it. Two more controls appear while it is running:

- A slider, "Visibility of the camera view", from a faint overlay to the full
  picture.
- "Align", or "Align again" once it has been calibrated before.

With more than one camera attached, the calibration window has a **Camera**
drop-down at the top: choosing another one switches the picture over. With one
camera there is no chooser, because a choice of one is not a choice.

Calibrating opens the window "Align the camera" over the raw picture: "Drag the
four points to the corners of the bed. Start top left and go clockwise."
Buttons: "Cancel", "Remove camera alignment" and "Save".

The camera needs an access code like every other write action; without one the pill is
off and its tooltip reads "Enter the access code first". A camera that will not
start reports the reason in its own line above the pill, which you can dismiss.