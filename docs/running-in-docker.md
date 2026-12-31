# Running in Docker

OpenKerf is one process: MeerK40t headless, the API beside it, and the
interface served from the same port. The image on GHCR contains all three, plus OpenCV
for the camera over the bed. The box it is written for is a Linux machine in the same
network as the laser — a NAS, a mini-pc, a Raspberry Pi — and the two files below are
all it needs.

## The two files

Put these in a folder of their own on the box.

`compose.yml`:

```yaml
# OpenKerf beside a laser, on a Linux box in the same network.
#
#   cp .env.example .env      # and fill in OPENKERF_TOKEN
#   docker compose up -d
#
# Host networking is deliberate: the Ruida listens on UDP 50200 and answers from 40200,
# and finding a machine is a broadcast. Neither crosses a Docker bridge reliably, so the
# container is given the host's network and there is no `ports:` block — the app is on
# the host's OPENKERF_PORT directly. (Docker Desktop on Mac or Windows has no host
# network; there discovery does not work and the machine's address is typed by hand.)
services:
  openkerf:
    image: ghcr.io/openkerf/openkerf:latest
    container_name: openkerf
    network_mode: host
    restart: unless-stopped
    env_file: .env
    volumes:
      # Settings, the chosen machine, the layer list, the material library and the
      # projects all live under /data. Back it up and you have everything.
      - openkerf-data:/data
    devices:
      # The camera over the bed. `ls /dev/video*` on the host shows what is there; a
      # Pi camera often makes two nodes, and the even one carries the picture.
      - /dev/video0:/dev/video0
    # A laser on USB (a K40 and the like) is not covered by this version. This is the
    # line that would give the container the USB bus; untested here:
    # devices:
    #   - /dev/bus/usb:/dev/bus/usb

volumes:
  openkerf-data:
```

`.env`, copied from `.env.example` and with the access code filled in:

```
# Required. The API is reachable from the whole LAN, so anything that changes the design or
# moves the machine needs this token. Make one with:  openssl rand -base64 24
OPENKERF_TOKEN=

# Where the app listens on the host. Host networking: this is the host's port directly.
OPENKERF_PORT=8080
# The container's healthcheck talks to 127.0.0.1, so leave this at 0.0.0.0 (or otherwise
# include loopback) — binding to one LAN address only shows the container as unhealthy.
OPENKERF_BIND=0.0.0.0
```

Then:

```bash
docker compose up -d
```

The interface is on `http://<the box>:8080`. On the first start the image is pulled;
measured on the developer's Mac, the container answered on `/api/health` 2 s after start,
both with a plain `docker run` and under `docker compose up`.

## The access code

Bound to the whole network, the API asks for an access code for anything that changes the
design or moves the machine. Reading is free. Without `OPENKERF_TOKEN` the container
refuses to start and says so in its log:

```bash
docker compose logs openkerf
```

Make an access code with `openssl rand -base64 24`, put it in `.env`, start again. The
interface asks for the access code once and keeps it in the browser; the [Reference](reference.md)
says where it lives in the settings.

With `restart: unless-stopped` a missing access code is not one refusal but a loop: the
container exits, Compose starts it again, it refuses again, and so on until `.env` is
fixed. `docker compose ps` shows the container as restarting rather than stopped for as
long as this continues.

## Where the data lives

Everything MeerK40t remembers is on the volume, under `/data/.config/MeerK40t/` in the
container: `MeerK40t.cfg` (the chosen machine and its settings), `operations.cfg` (the
layer list), `openkerf-library.db` (the material library) and `openkerf-photos/` (the
test grid photographs) — the container's `HOME` is `/data`, and MeerK40t writes to
`~/.config/MeerK40t` as it always does. Beside it, `/data/projects/` holds one file per
project — a project of the handbook's design is about 23 KB — and in `.versions/` the
previous versions: the last of each project, and at most 500 MB of older ones. The open project saves itself there, and once
more when the container is stopped. Compose puts
that on a named volume, `openkerf-data`, so `docker compose down` and `up` keep it, and
so does an update. Measured on a local compose stack with the same image and volume
mechanism: a project saved through the API was still there, under `/data/projects`,
after `docker compose restart`, the same way a Ruida machine created through the API
was still the active machine after a restart.

A backup is the volume copied out:

```bash
docker run --rm -v openkerf-data:/data -v "$PWD":/backup alpine \
  tar czf /backup/openkerf-data.tgz -C /data .
```

## The camera

The compose file passes `/dev/video0` into the container. Find the right node on the
box with `ls /dev/video*`. A USB webcam is usually `video0`; a Pi camera often makes two
nodes, and the even one carries the picture. Change the line in `compose.yml` to match
and `docker compose up -d` again: a restart alone does not hand a device in, the
container has to be made anew. Measured on a ThinkCentre under Dockge: after editing
the line, Restart left the app saying that the device sees no camera at all, and
Deploy made the camera appear.

Without a camera device the rest of the app runs; measured, the container starts,
becomes healthy and `/api/health` still answers. The camera panel says that no camera
was found. If you run it this way on purpose, delete the `devices:` line rather than
overriding it: a second compose file with `devices: []` does not remove it, since
Compose merges lists — `devices: !override []` does.

If the node exists but the picture stays black, the container's user is in the `video`
group already — check the device's group on the host with `ls -l /dev/video0`.

## Which engine the image runs

The Dockerfile installs MeerK40t from upstream git at revision `5f68a45` (version string
0.9.9040), not from PyPI: no PyPI release contains modules this code imports, and
against PyPI 0.9.9100, 193 of 1625 API tests fail. The revision is the `MEERK40T_REV`
build argument in `deploy/Dockerfile`. Bumping it is a deliberate step taken together
with this repository's working copy, not something to do on its own.

MeerK40t is installed as it is upstream, **without a patch**. Until October 2026
the build applied a patch to MeerK40t's Ruida session; that is gone, because a Ruida
no longer goes through MeerK40t's connection at all.

**The line to a Ruida is OpenKerf's own.** MeerK40t still designs, plans and turns a
job into the controller's bytes; OpenKerf sends them, over UDP — it sends to port
50200 on the controller and listens on 40200 — and reads the machine's state back
the same way. MeerK40t's own Ruida connection is switched off when OpenKerf loads, so
it never opens those ports. Every other kind of laser is still driven by MeerK40t.
Two consequences for the machine settings:

- **The address is a numeric IP**, such as `192.168.0.4`. A host name is not looked
  up: connecting refuses it and says the address must be a numeric IPv4 address.
- **There is no interface to choose.** A Ruida is always reached over the network; a
  Ruida on USB is not supported.

At start-up OpenKerf makes **one** attempt to connect, in the background, when the
active machine is a Ruida with an address. If the laser was off at that moment the
status bar says the machine is not connected, and it stays that way: press
**Connect** once the laser is on. See [Burning](job.md#connect-and-disconnect).

## One program per controller

A Ruida can only talk to one program at a time. Before you start this container,
stop everything else that may be connected to the same controller: another OpenKerf
(an older container, a copy on a laptop), LightBurn, MeerK40t.

What two of them do to each other was measured on the KH-5030: with an older OpenKerf
container on another host polling the same controller, only about 60 % of the questions
got an answer, and every acknowledgement took 30 to 440 ms. With that container stopped,
96 of 96 were answered, each within 3 to 5 ms. OpenKerf watches for this: when 5 or more
of its last 20 acknowledged status questions go unanswered, the status bar reads
**Connected, but not alone**, with a band just above it saying "Another program seems to
use this laser" and to close the other program. The warning goes by itself a few seconds
after the other program lets go.

Before using a new image beside the machine, keep the old image's digest so you can
go back to it. Then check, with the lid open and no material in the bed: the status
bar stays connected while the machine idles, Disconnect and Connect do what they
say, a move goes where you sent it, and a file sent to the machine's memory arrives
on its panel without starting.

## Updating

```bash
docker compose pull
docker compose up -d
```

`up -d` replaces the running container with one from the new image; the old one is
stopped before the new one starts, and the volume carries over. Two things to watch,
both because of [one program per controller](#one-program-per-controller):

- If the new image runs under another container or project name — a second compose
  folder, a test image beside the real one — the old container is *not* replaced and
  keeps talking to the laser. Stop it first: `docker stop <name>`.
- After the update the new container connects once at start-up. If the laser was off,
  press **Connect** in the interface.

The image is rebuilt on every change to `main`; `latest` is only published after the
build has proved that the interface, the API and OpenCV are inside it. A tagged
release is also published under its number, `ghcr.io/openkerf/openkerf:0.1.0` and so
on, for a box that should not move on its own; none has been tagged yet. A pull downloads 221 MB on arm64 and 246 MB
on amd64, read from the registry's manifest for `latest` and the same to the megabyte
as a local build of the Dockerfile. Unpacked on disk, once the image has run, it takes
about 910 MB on arm64 and about 990 MB on amd64, measured on the developer's Mac. A clean
build takes about 40 s on the developer's Mac; the CI run that builds both
architectures and smoke-tests the image took 9 min 2 s.

## Two limits

**Docker Desktop on Mac or Windows has no host network in the way Linux gives it.**
OpenKerf finds a Ruida by broadcast and talks to it on UDP 50200 and 40200, and neither
crosses Docker Desktop's network the way it does on Linux. Measured on the developer's
Mac: machine discovery does not work there, and the interface itself was not reachable
from the browser at all, even with a plain nginx container run the same way. Because of
that, every measurement on this page taken on the Mac came from inside the container —
`docker exec` and the container's own health status — not from a browser talking to it.
The Linux box beside the laser is the setup this page is for.

**A laser over USB is not covered in this version.** The compose file has the line
that would hand the USB bus to the container, commented out, and it has not been tested.
A Ruida over the network is what this image has run against, and the only way
OpenKerf reaches a Ruida: a Ruida on USB is not supported, in Docker or outside it.
