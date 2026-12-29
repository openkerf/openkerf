# Design round, part 1: the Layers panel

Status: approved by the owner on 28 December 2026; being built.

## Why

The owner wants "a clean product that feels as if a large company made it". xTool is the
reference; LightBurn is a second one, for its overview and not for its intuition. Named
as wrong today: things that do not feel logical, a layers panel without overview, the
popups, the wording, and saving and opening.

The round has four parts, in this order, each with its own design: **1. the Layers
panel** (this document), 2. saving and opening, 3. wording, 4. the popups.

## The bar for the whole round

Agreed with the owner on 28 December 2026 as largely right. A reviewer fails a screen on
any of these, with a screenshot as evidence.

1. **First glance.** Within five seconds you can say what is going to happen and what the
   next step is.
2. **One main button** per screen.
3. **One word per concept**, from a fixed list, without technique ("server", "engine").
4. **A fixed place.** Editing happens in the panel. A window is only for a question or for
   a workspace of its own.
5. **Explanation is the exception.** A control that needs a paragraph is the wrong control.
6. **Nothing lost.** You always know whether your work is saved.
7. **Comparison.** An ordinary job takes no more steps than in xTool or LightBurn.

## What is wrong in this panel

Seen at 1440 × 900 in Dutch, with five layers:

- four lines of controls stand above the first layer (order note, List, List view, tidy-up);
- a layer takes 114 px, so five layers fill the panel; compact takes 46 px, but there the
  switch and the values no longer line up between rows;
- whether a layer cuts or engraves is only visible after opening it;
- a layer opens in the middle of the list and pushes the others away;
- the same act has several places: order has three, removing has two, the settings open
  from the name, the value line and the menu;
- "raster" in Dutch is a kind of layer, a test board and the snap grid.

## Approaches

- **A. A table with one edit area** (chosen). Every layer is one row with its values under
  each other; the chosen layer is edited in a fixed area at the bottom. LightBurn's
  overview, with xTool's material choice on top.
- **B. Grouped by operation, values hidden behind the material.** Easier for a beginner,
  slower for somebody who adjusts a lot, and it hides the burn order inside groups.
- **C. Tidy the present cards.** Cheapest, but opening in the middle of the list and the
  two densities stay, and those are the cause.

## The design

```
 Birch plywood, 3 mm                    Change
 ---------------------------------------------
     Layer               mm/s    %   ×   On  ⋯
 [1] Outline               12   65   3   (o)
     Cut
 [2] Caption              250   22   1   (o)
     Engrave lines
 [3] Fine lines           400   15   1   ( )
     Lines, off
 + Add layer
 ---------------------------------------------
 [1] Outline              2 shapes           ⋯
 [ Cut | Lines | Area | Dots ]
 Speed 12 mm/s   Power 65 %   Passes 3
 Tested on this material: 14 mm/s, 60 %    Use
 ▸ More settings
```

**Material line.** The material and thickness of the active sheet, with *Change*. Without a
material it is one button, *Choose material*. Both open the window that exists.

**The row.** Number chip in the layer's colour, name, kind under the name, speed, power,
passes, switch. Pressing a row chooses the layer; nothing unfolds. Pressing a value
chooses the layer and puts the cursor in that field, so adjusting still takes one press.
The second line always shows the kind, with the state behind it: "Cut, off" when the layer
does not burn, "Cut, empty" without shapes, "Cut, hidden" for a layer that burns but is not
on the canvas. The short "off" and not "does not burn": beside the kind that is up to 38 px
too wide for the name column on a tablet. A layer nobody named shows its kind as its name, in
the reader's language, and then the second line gives the number of shapes, or "empty".
A layer that is off uses muted ink, not opacity, so it stays readable.

**Order.** Drag the number chip, or focus it and use the arrow keys. *Burn earlier* and
*Burn later* stay in the menu. When a cut stands before an engraving, one line above the
list says so and offers *Put in burn order*. Nothing is reordered without that press.

**The edit area.** Fixed at the bottom, for the chosen layer; it scrolls by itself and is
at most half the panel. It holds the colour chip (opens the ten colours), the name (press
to rename), the number of shapes, the four kinds, the three values, and the setting known
for this material. *More settings* is one closed fold with only what this kind and this
machine can do: DPI, overscan and back-and-forth for an area; air assist; drop per pass.
Its summary shows what is set, for example "500 dpi".

**The known setting.** Looked up in the library for this machine, this material, exactly
this thickness and this kind of operation:

| What the library has | What the line says |
|---|---|
| a setting from a test grid | Tested on this material: 14 mm/s, 60 % · *Use* |
| a setting entered by hand, or a tested one that was changed | Your setting for this material: … · *Use* |
| an imported or estimated setting | Starting value, not tested here: … · *Use* |
| the layer already has these values | the same line, with a tick instead of *Use* |
| nothing, or no material chosen | no line; the menu still has *Choose a material setting…* |

The word "tested" is only ever used for a test grid, and only while the numbers are the ones
of its cell. When in doubt it is not tested: a changed setting whose board is removed becomes
the user's own, and the Job tab calls numbers without a note tested only when machine, material,
thickness, kind, passes and line spacing are all those of the board. A setting for an area with a line spacing names the DPI, and *Use* sets it. *Use* goes through the existing apply
route, so the pre-flight keeps knowing where the values came from.

**With shapes selected.** The edit area follows the layer of the selection. Rows that hold
the selection carry a tick, or a dash when they hold part of it. The edit area gets one
button, *Put selection in this layer* or *Take selection out*. Putting it in **moves** it: the
shapes leave the layers they were in (owner, 28 December 2026, after the review). Burning a shape in
two layers on purpose stays possible with the right-click menu, *Layer*. The *into this* button on
every row goes. The colour strip under the bed stays the one-press way.

**The list menu** (⋯ in the header): *Put in burn order*, *Clear out empty layers*,
*Remove all layers…*. **The layer menu** (⋯ in the edit area, and right-click on a row)
stays as it is, without *Settings…*, which has nothing left to open.

**Questions.** Removing a layer or all layers asks in the edit area, with the same words
and choices as now, including moving the shapes to another layer.

**Test grids.** One row, "Test grid 1, 20 cells", at its place in the burn order. With some
cells off it reads "18 of 20 cells", with all of them off "does not burn". Choosing it shows the cells in the edit
area, with the switch per cell and *Remove grid from the design*.

**Empty panel.** One sentence and one button, *Add layer*, which offers the four kinds. A
new layer is chosen at once.

**Without a token.** The table is there, with values as text; no edit area.

**Words**, changed in the whole app and the handbook at the same time:

| Now | English | Dutch |
|---|---|---|
| Cut | Cut | Snijden |
| Engrave | Engrave lines (short: Lines) | Lijn graveren (kort: Lijn) |
| Raster | Engrave area (short: Area) | Vlak graveren (kort: Vlak) |
| Dots | Dots | Punten |

In Dutch "raster" then only means the test grid and the snap grid. Stored values and API
values do not change.

## What goes

The compact and roomy views with their switch, the "1 → 5" note, the tidy-up line, the
paragraph about what a colour remembers (the memory itself stays), *About operation
types*, the *Earlier* and *Later* buttons, *Remove layer…* in the fold, and the help
sentence under the list. Every function behind them keeps one place, named above.

## Limits

- No change in the engine, in the API or in what is burned. If the known-setting lookup
  turns out to need the API, that is a question for the owner first.
- One accent colour, light theme, IBM Plex, the tokens and shared components of
  `DESIGN.md`. A new kind of control only where it makes the interface clearer; the switch per row is
  one (owner, 28 December 2026).
- Desktop panel 360 px; tablet 280–324 px. There the passes column goes and passes above 1
  stand in the second line ("Cut, 3×").
- The panel code moves out of `DesignPanel.svelte` (3,335 lines) into its own component.
- Not in this part: the material window itself, the material button in the top bar, the
  colour strip, the Job tab.

## Done when

Measured on the running app, in both languages, at 1440 × 900 and 1024 × 768 (touch):

- eight layers are visible with the edit area open at 1440 × 900, five at 1024 × 768;
- numbers and switches line up exactly in all rows, also in rows that are off or empty;
- no layer name is narrower than 90 px on the desktop or 66 px on the tablet (with a speed of
  four digits and two decimals in the list 84 and 61 px: the number goes first);
- every number up to four digits and two decimals can be read in the edit area, and the numbers
  of a row stand at least 6 px apart, also at 720 px wide;
- a change is sent without waiting for the list to be read again;
- choosing another layer moves no row;
- changing a speed takes one press and typing; choosing a layer's known setting takes two
  presses at most;
- every function in `docs/layers.md` has a place, checked one by one;
- everything works by keyboard, text contrast is at least 4.5 : 1, touch targets are 44 px;
- the frontend tests, `svelte-check` and the API suite pass. Tests that guard the old form
  (`one-fold`, `compact-layer-names`, `merge-layer`) are rewritten to guard the new one and
  are not dropped;
- `docs/layers.md`, the other pages that quote these words, and the screenshots change in
  the same commit.

## How it is built and judged

One builder. Then three reviewers who did not build it and get only this document, the
running app on the emulator and its screenshots: one on the bar above, one on function
(nothing lost against `docs/layers.md`), one on keyboard, contrast and touch. The builder
repairs what they prove; a second look checks only the repairs. No reviewer touches the
real machine.
