# Design round, part 4: windows

Status: approved by the owner on 28 December 2026; built after part 3.
The bar for the whole round is in `2026-12-28-layers-panel-design.md`; points 2 (one main button) and
4 (a fixed place) are the subject here. The words are those of part 3.

## Why

A window lies over the work it is about. The owner chose on 28 December 2026: **adjusting happens in
the panel, with the result on the bed at once; a window is only for a workspace or a question.**

## What is wrong today, measured

Commit `e3dc799`, scratch server, 1440 × 900 and 1024 × 768. The app has 21 windows; 14 were opened.
Not opened: Offset, sending to the machine, *What burns*, camera calibration, the rotary question, and
the two that part 2 removes. The builder looks at those first.

- Corners and Stencil cover part of the shapes they change. Corners shows a sketch of one corner, the
  stencil only numbers; the result is visible after closing.
- With the text tool: click on the bed, type "Hallo", and the field stays empty. The field asks for the
  focus and `Dialog.svelte` takes it for the window itself, so this holds for every window.
- The material library has 49 controls, those behind its five folds included. Every setting has its own
  main button. The test grid has 60, and its second half, reading a burned board, starts below the edge.
- *Cut path* scrolls by 168 px on the desktop and 264 px on the tablet, so its numbers are cut off.
- Notifications is a window for one switch. Clearing up duplicates asks first, although undo exists.
- Seven icons in the rail open something and carry no name on the desktop. On the tablet they do.
- Good, and kept: what was typed in the text window is still there after a click beside it.

## Approaches

- **A. Adjust in the panel, windows for workspaces and questions** (chosen).
- **B. Keep every window, tidier.** Least work; the window stays over the drawing.
- **C. Everything in side panels, as xTool.** Calmest, but the largest rebuild, and the library and the
  test grid become cramped.

## Where everything goes

| Today a window | Then |
|---|---|
| Text, Corners, Offset, Stencil | a page in the Edit tab |
| Material of this sheet | a page in the panel, from the Layers tab and from the top bar |
| Notifications | a page in the panel, from the bell |
| Clear up duplicates | no window: it happens, and the message offers *Undo* |
| Library, test grid, generators, clipart, series, cut path, on the machine | window, tidied |
| What burns, camera calibration | window, only the shared rules below |
| Home with the rotary, name for sending to the machine | window: a question |
| Projects | as part 2 makes it |

## A page in the panel

```
 bed                               │ Edit    Layers    Burn
  ╭─────────────╮                  │ ‹ Corners
  │  changes    │                  │ [ Round ] [ Bevel ]
  │  with you   │                  │ Size     [ − 3 mm + ]
  ╰─────────────╯                  │
                                   │ [Cancel]      [Apply]
```

- The page takes the place of the tab's content. The back arrow and Escape do the same as *Cancel*.
- *Apply* and Enter do it, close the page and leave one step for undo. The two buttons stay in sight
  when the page scrolls.
- The first field has the focus, so typing works at once.
- The page works on what is selected, and follows when the selection changes. With nothing selected
  *Apply* is off and says why.
- Choosing another tab or tool closes the page without applying.

**The result on the bed.** While you change a value, the bed shows the new shape as a dashed line in
the accent colour and the present one faded. It appears within 300 ms for 50 simple shapes, measured.
An older answer never replaces a newer one. If it cannot be shown, the page says so and *Apply* follows
the same refusal.

It is only a picture: never saved, never in undo, never in the estimate and never burned. Opening the
Burn tab closes the page, so nobody sees a shape there that will not be burned.

The same calculation makes the picture and the change. Stencil already has a `preview` that measures
without writing; it also returns the lines. Corners, Offset and Text get the same.

**Text.** A click on the bed with the text tool opens the page and the text grows on the bed while you
type. Editing a text is the same page, by double-click or from the menu. The list of typefaces opens
from one line that shows the present one. What was typed stays until it is placed.

**Material of the sheet and notifications** apply at once and have only the back arrow. The notification
page keeps the sentence that OpenKerf does not watch for fire.

## A window

For all windows, solved once in `Dialog.svelte`:

- The first field has the focus; without a field, the first button. In a question it is the button that
  changes nothing.
- One main button, at the bottom right, always in sight. A window that only shows has none.
- One task at a time. A window never opens on top of a window.
- Escape, the cross and a click beside it close it. What was filled in stays until it is used or the
  page is reloaded.
- The stop button stays reachable, as now.

Per workspace:

- **Material library.** Materials on the left, the settings of one on the right. Choose a setting, then
  the one main button at the bottom: *Use for “Outline”*. *New setting* stands above the list. Starting
  values, import and export, and machine profiles move to a *More* menu, each as a view of its own in
  the same window with a way back. Reading a photo of a board moves to the test grid.
- **Test grid.** Two views at the top: *Make a test grid* and *Read a burned one*, each with one main
  button. After drawing the grid the window says what to do next.
- **Generators.** As now. A kind that needs a selection says so before you fill in numbers.
- **Cut path.** The drawing, the player and the numbers fit without scrolling at both sizes.
- **Series, clipart, on the machine.** Only the shared rules.

**The rail.** The seven that open a window get their name under the icon, on the desktop too. Where the
height is too small, the last ones go under *More*, as on the tablet.

## Limits

- Nothing a user can do today disappears; what moves is on a list with its old and new place.
- The menu, the action bar and the shortcuts keep leading to the same actions (`actions.ts`).
- The routes keep their conditions and refusals; new is only that they can answer without writing.
- The setup pages, the notices about the machine and the question in the Layers panel stay as they are.
- Not in this part: a new way of working in generators, series or clipart, and the repeat pattern on
  the bed.

## Done when

- Click with the text tool, type, Enter: the text stands on the bed, without another click.
- For Corners, Offset, Stencil and Text, the shape on the bed after *Apply* is the shape shown before,
  compared by coordinates for a rectangle, a circle, a path, a group and a rotated shape.
- Changing a value twenty times and pressing Escape leaves the design, the undo steps, the saved project
  and the estimate the same.
- After *Clear up duplicates*, one undo brings every shape back in its layer.
- The panel page covers nothing of the bed at 1440 × 900 and 1024 × 768; the drawing does not jump when
  the page opens.
- Every window: right first focus, one main button in sight, no window on a window, focus back where it
  came from. A test walks all of them.
- Everything works by keyboard and by touch, in both languages, with the contrast and target sizes of
  `DESIGN.md`.
- The rules for pages and windows are in `DESIGN.md`, "Where a new thing goes" in `CLAUDE.md` names the
  page, and the handbook and its pictures show the new places.
- The API and frontend suites pass; tests of the old windows guard the same in the new place.

## How it is built and judged

After part 3, in this order: the shared window rules, the panel page with Corners, then Offset, Stencil
and Text, then material and notifications, duplicates, the library, the test grid, cut path and rail.
One builder, then three reviewers who did not build it:

1. the seven-point bar, on the running app in Dutch;
2. function: everything the old windows could do, against the handbook in git, and trying to get a
   picture saved or burned that was never applied;
3. keyboard, screen reader names, contrast and touch.

The builder repairs what they prove; one more look checks the repairs.
