# Burning on a cylinder: the rotary

A rotary is a chuck or a pair of rollers that stands in the bed and turns the
workpiece under the head. Y stops being a distance across the bed and becomes
rotation around the object — and the *number* stays the same. That is the whole
convention of this page, and it is worth reading twice, because the other
convention exists too and is a good way to ruin a mug:

> "A rotary turns a round object under the head. What you draw 30 mm tall is
> 30 mm tall on it."

So the bed on your screen does not become one revolution. A 30 mm logo is 30 mm of
surface, whatever the diameter, and the ruler, the context panel and the
check all keep saying 30 mm. What the diameter is for is the check in the
other direction: how far round does 30 mm get you, and does a design that is
taller than the circumference burn over its own beginning.

> **Nothing on this page has been driven on a rotary.** There is none on the
> computer these pages were written on. Everything that could be measured without
> the hardware has been — the scale really does reach the cutcode, homing really
> is refused, the settings really do survive a restart — and it is listed at the
> foot of the page, separately from the part that is still a written expectation.
> The numbered list under [At the machine](#at-the-machine-the-first-ring) is that
> expectation: an order of work with the number to expect at each step.

## Where it lives

A rotary is bolted into one particular bed, so it belongs to the machine and not
to the design: **Machine → Your machines**, and then **Rotary** on the row of the
machine it is fitted to. Same row as **Settings** and **Export profile**.

**Remove** on that row asks first: "Remove KH-5030?" It takes the bed size, the address and
the other settings with it for good; your material settings stay. **Export profile** beforehand
makes a file you can put it back from.

Nothing on this page changes anything until you press **Save rotary**. Typing a
diameter puts nothing in the next job; the sentences under the fields tell you
what *would* happen.

![The Rotary page, whose settings belong to the machine in the pictures, "KH-5030 (emulated)". "Burn on a round object" is ticked, with the amber line that homing asks for confirmation while rotary mode is on; under "Kind of rotary" the choice is "Chuck, by diameter" with a diameter of 80 mm and the line "Once round is 251.33 mm."; under "Y scale" the choice is "Enter a factor" with 1.036269, "Y is sent to the machine multiplied by 1.036." and "A shape of 100 mm tall becomes 103.6 mm around the object."; then a "Save rotary" button and the block "Calculate the factor from a burned line" with 100 mm asked for, an empty measurement, and the note that it was last calibrated on 100 mm asked for and 96.5 mm measured. At the foot two closed folds: one with coordinate help and controller settings, and "The first time at the machine", the checklist.](images/30-rotary.png)

**On a machine that has its own rotary** the page says one sentence instead of a
form: "This machine uses the rotary settings of MeerK40t. Change them in the
settings of the machine." That is not a limitation but a rule: MeerK40t hangs
its own rotary on a lhystudios, grbl, balor, newly or moshi device, and two
rotaries correcting the same axis is worse than one. On a Ruida MeerK40t's
rotary is never loaded, and that is the machine this was built for.

The page keeps the activation precaution and homing restriction beside the switch.
**Coordinates and settings of the controller** and **The first time at the
machine** expand when needed; calibration fields and feedback remain directly
available. These settings affect job output, not controller firmware.

## The settings

**Burn on a round object** is the switch. Under it: "Switch this on when the
rotary is in place and the object turns freely." Switch it on when the rotary is
really there, not in advance — while it is on, OpenKerf refuses to home, and that
refusal is the point.

**Kind of rotary** is a question about what you can measure, not about the
hardware:

| Choice | What it asks for | Why |
|---|---|---|
| **Chuck, by diameter** | "Diameter of the object" | "Measure it where the design goes. A mug is not the same width everywhere." |
| **Rollers, by circumference** | "Circumference of the object" | "Draw a line, roll the object round once and measure the distance. That is more exact than the diameter." |

Either way the page answers with the one number you will need at the machine:
"Once round is 251.33 mm." for a chuck of 80 mm. That is π × d, and it is what
tells you whether a design fits round the object.

**Y scale** is a *calibration*, not a conversion. Three sources:

| Source | When |
|---|---|
| **No correction, the controller converts it** | The normal case on a Ruida whose own rotary page is set up. Leave it here. |
| **Enter a factor** | Something is a percent or two out, and you have measured it. |
| **Calculated from the two motors** | You know the steps per millimetre of the flat bed and of the rotary, and want the ratio worked out. |

The reason the first one is the default waits behind **Why?** under the heading: "The scale
corrects a rotary that turns too far or not far enough. Leave it at 1 if the controller
already converts Y to rotation, or it is corrected twice." A controller that already
converts *and* a factor of 1.036 here is a job that is 3.6% out and looks fine on screen.

Whatever the source, the page says what it means in two ways — as the factor, "Y
is sent to the machine multiplied by 1.036.", and in the terms of the thing you
drew, "A shape of 100 mm tall becomes 103.6 mm around the object." The second
one is the one to read: 1.0363 says nothing on its own.

**When it goes wrong.**

- A factor far from 1 is not a calibration any more, and the machine refuses it:
  "Use a factor between 0.5 and 2. The machine refuses anything else."
- A chuck without a diameter, or rollers without a circumference, are refused with
  what to do about it: "A chuck needs the diameter of the object. Measure it with calipers and
  fill it in." and "Rollers need the circumference of the object. Mark a line, roll it round
  once, measure, and fill it in."
- "The Y scale needs two numbers: the steps per mm of the flat bed and of
  the rotary. Fill in both."
- With no machine chosen there is nothing to set up: "There is no active machine, so no rotary can be set up. Choose a machine
  first."

## Calibrating from a burned line

The block **Calculate the factor from a burned line** is the honest way to a
factor: burn a line of a length you know, measure what came out, and let the
page do the division.

> "Burn a line of a known length around the object, measure it and enter both.
> Repeat to refine it."

Fill in **Length you drew** and **Length you measured**; the page previews the
result ("This gives a factor of 1.0363.") before you press **Use this factor**.
100 mm asked for and 96.5 mm measured gives 1.0363 — the burn came out short, so Y
has to go in a little larger.

That it *builds on* what is set is the part worth remembering. Calibrate again on
a factor of 1.0363 with 100 mm asked for and 99.5 mm measured and you get 1.0415,
not 1.005: the second measurement was made through the first correction. What was
used last stays on the page — "Last time: 100 mm drawn, 96.5 mm measured, factor
1.036." — so a factor is never a number without a story.

**When it goes wrong.** One length on its own is not a measurement:
"Fill in both lengths: what was asked, and what you measured."

## What changes on the machine

Four things, and the page lists them where you set the rotary because they are
consequences and not settings.

- **Homing asks first.** "While the rotary is on, Home first asks whether the bed is clear." A chuck stands
  exactly where the gantry wants to go. Pressing **Home** in the Burn tab opens the question **Home with the
  rotary in place?** instead of moving anything — see [Burning](job.md#homing-with-a-rotary-in-the-bed).
- **The outline means something else.** "Show outline moves the head over the width of the
  work and turns the object for the height." So **Show outline** still works, and it no longer tells
  you whether the work fits *across* the bed.
- **The check says so.** "The check before the start says that the rotary is
  on and how Y is scaled." One line above the start button, every time.
- **The scale counts from the machine zero.** "Put your work at the top of the
  sheet, and burn the calibration line in the same place." This is MeerK40t's
  own arithmetic, not ours: the whole coordinate system is scaled, so a shape at Y
  = 200 mm moves by 200 × (factor − 1), and a shape at Y = 10 mm hardly moves at
  all.

## What this deliberately does not do

> "These settings only change what OpenKerf sends. The rotary settings in the controller itself stay as they are."

There is no rotary opcode in the Ruida job format at all, so this could not be
sent to the controller even if we wanted it. Which is why the order of work below
starts on the controller's own panel: that conversion is its job, and ours is the
correction on top of it.

The feeder, dual laser and galvo mode are outside this page’s scope.

Neither is cylinder correction — burning on a cone or correcting for the curve of
a flat-ish surface. That is a different transformation and it is not built.

## At the machine: the first ring

This is the list to work through the first time, and it is in the app as well as
here: the same ten steps stand at the foot of the Rotary page, because the person
who needs them is standing at the laser with that screen open, not reading a
handbook on another floor.

> "OpenKerf has not been tested with a real rotary yet. Follow these steps and
> compare what you see."

Whether a burned ring comes out round and the right size cannot be tested without
the hardware. The list gives the order to work in, and the number to expect at each
step.

Before you start: the workpiece must turn **freely**, with nothing touching the
head or the bed; have calipers and a flexible tape or a strip of paper to measure
the circumference with; and work at low power. Every step below is a measurement,
not a product.

1. **Fit the rotary**, put a straight-sided tumbler in it, and switch the laser
   off at the key. Move the head by hand to the middle of the object.
   *Expected:* the object turns freely and the head touches nothing.
2. **Set the rotary up on the Ruida's own panel** — pulse per rotation and
   diameter. *Expected:* the controller converts Y to rotation. Ours stays at 1 as
   long as it does the work; two corrections multiply.
3. **In OpenKerf:** switch **Burn on a round object** on, fill in the diameter,
   leave the scale at *No correction*. *Expected:* the page reports the
   circumference — at d = 80 mm that is **251.33 mm**.
4. **Press Home** in the Burn tab. *Expected:* the question **Home with the rotary
   in place?** appears and nothing moves. Choose **Do not home**. This is the
   safety part of the feature: without the question the head drives into the
   chuck.
5. **Draw a rectangle 100 mm tall and 10 mm wide**, put it in a cutting layer at
   low power, and read the check. *Expected:* "The rotary is on: a chuck of
   80 mm, Y scaled by 1." above the start button.
6. **Burn it.** Then measure with a flexible tape how far the burned line runs
   *around* the object. *Expected:* something near 100 mm. More than 10% out and
   you stop here: the controller's own setting is wrong, and calibrating on top of
   a wrong conversion only hides it.
7. **Calibrate:** 100 asked for, what you measured. *Expected:* a factor of 100
   divided by your measurement — 96.5 mm gives **1.0363** — and the page then says
   "Y is sent to the machine multiplied by 1.0363." and "A shape of 100 mm tall
   becomes 103.6 mm around the object."
8. **Burn the same rectangle again and measure again.** *Expected:* within half a
   millimetre of 100 mm. Worse than that, calibrate once more; it builds on the
   first factor.
9. **Burn a ring all the way round:** a rectangle as tall as the circumference the
   page reported (251.33 mm at d = 80). *Expected:* the end meets the beginning. A
   gap or an overlap means the **diameter** is wrong, not the factor — the factor
   was proved in step 8.
10. **Write the factor down beside the machine**, with the diameter next to it. It
    belongs to this rotary with this object; a different diameter is a different
    measurement.

### When the ring comes out wrong

| What you see | What it points at |
|---|---|
| A spiral: the end lies beside the beginning instead of on it | The object is not straight in the rotary, or it tapers. Measure the diameter at the height the design goes. |
| Everything is short or long by the same proportion | The factor. Step 7. |
| Short *and* skewed | The object is slipping in the chuck or on the rollers. Clamp first, measure after. |
| The head drives into the rotary | Something homed. Switch the rotary on in the app the moment it goes into the bed; then Home asks first. |
| The right size, in the wrong place | The scale counts from the machine zero, so a shape further up the drawing lands further along. Lay the work where you burned the calibration line. |
| Corrected twice as much as it should be | Double compensation: the controller converts *and* our factor is not 1. Set the scale to *No correction* and calibrate again. |

## What is proved, and what is not

The line between the two is the point of this page, so here it is as a table.

| Proved without a rotary | How |
|---|---|
| The scale reaches the cutcode the spooler gets — not just the drawing | A rectangle 30 × 20 mm at 10,10 with factor 1.036269: Y goes from 10000…30000 to 10363…31088 native units (a height ratio of 1.036250; the rest is rounding to whole units at 2580.118 per mm) while X stays 10000…40000 |
| Switching it on and off is visible in the cut path | Over real HTTP: the path came out at y 10.0…30.0 mm, with the rotary on 10.36…31.09 mm, and 10.0…30.0 again after switching off |
| Homing is refused, `physical_home` included, and `force` is the way through | The API answers 409 with the code `rotary.homeWhileActive` |
| The settings survive a restart of OpenKerf | They are written to the machine's own configuration at once, not at shutdown |
| The check says it before every start, with the diameter and the factor in the sentence | |
| Calibrating builds on what is set | 100 / 96.5 gives 1.036269, and 100 / 99.5 after that gives 1.041477 — not 1.005 again |

| Not proved, and not claimed |
|---|
| That a burned ring comes out round and to size |
| That one calibration factor also holds for a second diameter |
| Whether counting the scale from the machine zero is a nuisance in practice |

Those three are what the ten steps above are for. Until somebody has run them on
a real machine, this feature is honest arithmetic with an untested end.
