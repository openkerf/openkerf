# OpenKerf

A modern interface for a laser cutter, built on top of the
[MeerK40t](https://github.com/meerk40t/meerk40t) engine.

![OpenKerf with a job on the bed: across the top the six panels of a finger-jointed box, below them a circle filled with a staggered field of hinge slits, the word OpenKerf as outlined lettering, and a QR code. On the right the Layers panel lists four layers in burn order — Code at 180 mm/s and 35%, Lettering at 300 mm/s and 25%, Score lines at 220 mm/s and 20%, and last Cut through at 12 mm/s and 70% — each with a switch, and under them the settings of the first one.](docs/images/00-openkerf.png)

MeerK40t drives the machine and does it well. OpenKerf is the part in front of it: a
browser interface for drawing, laying out and burning, and a small API layer that talks
to the engine through its `meerk40t.extension` entry point. The engine runs unpatched;
for a Ruida, OpenKerf has its own network line to the controller (UDP), and every other
laser is driven by the engine as it is.

The machine it was written for is a 5030 CO₂ laser with a Ruida controller, and that is
the machine it has cut and engraved on. Anything MeerK40t drives should work; only Ruida
has been used in earnest.

## What it does today

- **Draw and edit** on a bed that knows its own size: rectangles, circles, lines, points,
  a pen with curves, text as real geometry, node editing, measuring, snapping.
- **Layers** that are laser operations — cut, engrave lines, engrave area, dots — with speed, power,
  passes and burn order, and one tap to put a material setting on one.
- **A material library** on local SQLite: speed and power per material and thickness, with
  where each number came from and how far to trust it.
- **A test grid** you burn, photograph and read settings off — including a QR code on the
  board, so a photograph finds its own row, and an optional cut-out so the tile can be
  kept.
- **Generators**: repeats, boxes with finger joints, QR and barcodes, arc text, a living
  hinge that fills the shape you selected, a focus test on machines whose Z the software
  can move.
- **Work bigger than the bed**, in tiles, with two-point alignment.
- **Variable text from a list**: one design, one burn per row of a CSV.
- **A job you can inspect before it moves**: pre-flight, the cut path step by step, an
  estimate that is arithmetic on the real cut plan.

The handbook is in [`docs/`](docs/README.md), in English, and every screen in it is a
screenshot taken by a script so the pages cannot quietly drift from the app.

## Running it

You need Python 3.9+ (developed on 3.14) and Node 20+.

```bash
# the engine at the revision deploy/Dockerfile pins (MEERK40T_REV), unpatched
git clone https://github.com/meerk40t/meerk40t.git meerk40t
git -C meerk40t checkout 5f68a45
python3 -m venv .venv
.venv/bin/pip install -e meerk40t
.venv/bin/pip install -e 'api[dev]' 'Pillow>=10' 'ezdxf>=1.1'

# the API beside the engine, headless
.venv/bin/meerk40t --no-gui -d -e "openkerf -p 8080"

# the interface
cd frontend && npm install && npm run dev
```

The interface then runs on `http://localhost:5173` and talks to the API through a proxy.
For a tablet next to the machine there is a button in the app, when the engine
starts with the built interface (`npm run build`, then `-f frontend/build`); see
[Use on a tablet](docs/reference.md#use-on-a-tablet).

Only one program may talk to a Ruida at a time. Stop any other OpenKerf, LightBurn or
MeerK40t connected to the same controller before you connect this one; see
[Running in Docker](docs/running-in-docker.md#one-program-per-controller).

`openkerf -l <path>` gives the API a library file of its own, which is what you want for
anything experimental: the library lives beside the engine's settings and is shared by
every instance on the machine.

To run it in Docker instead — one image with the engine, the API and the interface, for
a Linux box beside the laser — see [Running in Docker](docs/running-in-docker.md).

## Tests

```bash
.venv/bin/python -m pytest api/tests -q      # about 1950 tests
cd frontend && npx svelte-check              # types
cd frontend && node --test tests/*.test.ts   # the promises the interface makes
```

The test suites are the argument, not the decoration. Where a test docstring quotes a
number, that number was measured on this machine and can be measured again.

## Licence

MIT, the same as the engine it is built on. See [LICENSE](LICENSE).

The settings catalogue is a separate repository under CC BY 4.0, because settings are data
somebody else measured and attribution travels with them.
