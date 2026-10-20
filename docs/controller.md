# On the machine: the Ruida's files and settings

A Ruida controller keeps things of its own: the files you sent it, and the settings
whoever built the machine put into it — how far each axis may travel, how fast it may
go, the limits of the laser. OpenKerf can read both and show them. It only reads.
Nothing on these screens starts a file, deletes one or changes a setting on the
controller, and nothing on them moves the head.

This is for a Ruida only. Other lasers keep no files and have no controller memory
OpenKerf can reach, so for them neither screen appears.

## Every read talks to the machine

Reading the controller is a burst of questions over the network to the Ruida — about
seventy for its settings, two for each stored file. While it runs it holds the line to
the machine, so a job, a file being sent or a move pressed at the same moment is
refused, and the other way round: a read is refused while one of those holds the line,
with a sentence that says which. "The Ruida is burning a job; its controller can be
read when the job is done or stopped. Nothing was asked."

That is why neither screen reads by itself on a timer. The window reads once when you
open it and again when you press **Read again**; the settings are read only when you
press the button for it. On the emulated Ruida a read takes milliseconds. How long it
takes on a real controller has not been measured yet.

A read needs the connection. Without it the answer is "There is no connection to the
Ruida, so its controller cannot be read. Connect first." — see
[Burning](job.md#connect-and-disconnect). Off the computer the engine runs on, it also
needs the token, like everything that talks to the machine.

## The files on the machine

The window **On the machine** lists what the controller holds. It opens from the tool
rail, beside the material library and the test grid — that button is only there when the
active machine is a Ruida — and from the right-click menu on the canvas. With the line
down, or without a token, the button is greyed out and says why: "Connect to the Ruida
first".

At the top it says how many files there are and when it read them, in your own date and
time notation. Below that, one row per file: its number, its name on the machine and its
stored run time. The rows are not buttons. A file is started where it always was:

> A stored file is started from the machine’s own panel, not from here.

Why the window does not start or delete is behind the fold **Why can it not be started or
deleted here?** Starting from here would skip the pre-flight and the estimate OpenKerf
makes before every burn. And the form of the controller's delete command is not certain
enough to risk on your files.

When the controller holds nothing, the window says "The controller holds no files" and
how a file gets there: **Send to the machine** in the Job tab (see
[Burning](job.md#sending-the-job-to-the-machine)).

**The run time is the controller's own number.** It is probably milliseconds, but nobody
has checked that on a real controller yet, so the column says **Unit not measured** and
shows the number as it came instead of turning it into minutes that might be wrong by a
factor of a thousand.

A controller can hold more files than OpenKerf asks after; past 255 the window lists the
first 255 and says so: "The controller reports {count} files; only the first {cap} are
listed here."

## What the controller says

On the machine-setup page — the **Set up** screen of the wizard, which for an existing
machine is its **Settings** button in the list of machines — a Ruida that is the active
machine (the one marked **In use**) gets one more section: **What the controller says**. It reads nothing when the page opens. Press **Read
from the controller** and it shows the controller's identity, then its values in groups:

- **Controller**: the model, the card ID as the controller reports it, and the mainboard
  version;
- **Work area**: the range of each axis;
- **Laser 1**: the PWM frequency and the minimum and maximum power;
- **Moving without the laser**: the speed and acceleration of a move with the beam off, and
  the homing speed;
- **Panel and user settings**: focus depth, the jog distance and the panel's jog speeds;
- **Counters**: power-on time, work time, jobs run and the distance each axis has
  travelled.

The four axes, the second laser and the rotary as the controller knows it are folded
away below those, so the page stays one you can scan; each opens with one press.

A value whose unit is known is shown the way you read it at the machine: a range in
millimetres, a speed in mm/s, numbers in your own notation. Two quiet markers say where
that stops:

- **Unit not measured** — the value is the controller's own number, not converted,
  because what it counts in has not been checked on a machine yet. Hover over the marker
  to see what it might be. The laser's power limits are the example that matters: the
  sources disagree whether they count in per cent or per mille, and a converted number
  would be wrong by a factor of ten.
- **Address not verified** — the sources agree on where this value lives in the
  controller's memory by name only; nobody has read it on a controller to confirm it.

A value that did not come back is a dash, with the reason beside it: **No answer** (the
controller acknowledged the question and sent nothing), **Not asked** (it had stopped
answering, so the rest was left out), **Out of time** (the read reached its limit first)
or **Not readable** (an answer came, in a form OpenKerf could not decode).

### Make a backup

**Make a backup** reads everything again — identity, values and the list of files — and
saves it as one JSON file on this computer, under a name with the model and the date in
it. Keep it beside the machine: it is the record of what the controller held on that day.
It is a record to read, not one to load back: OpenKerf has no way to write a value to the
controller.

## When another program is on the line

Only one program may talk to a Ruida at a time. When a large share of the questions are
acknowledged and never answered, that is what a second program on the same controller
looks like, and both screens say so above what they read:

> Another program seems to be talking to this Ruida: 12 of 70 questions were acknowledged but not answered. Close the other program and read again.

What came back is still shown, with a dash and **No answer** where a value is missing.

## Not yet measured on a real controller

Everything on this page was built and tested against the emulated Ruida. These have not
been measured on the KH-5030 yet, and the screens do not claim them:

- the run-time unit of a stored file (probably milliseconds);
- the units of the laser's power limits (per cent or per mille) and of its PWM frequency
  (Hz or kHz);
- the form in which the controller answers with its mainboard version and with a file
  name;
- the order in which the controller numbers its stored files;
- how long a read takes on the machine.
