"""Where a job is, told by where its head is (`headclock.py`), on heads that are played."""

import bisect
import math
import random
import time

import pytest

from openkerf_api.headclock import HeadClock
from openkerf_api.link import EngineLink
from openkerf_api.status import StatusReader

from test_burn_path import a_square, client, server  # noqa: F401  (fixtures)
from test_ruida_link_job import (  # noqa: F401  (fixtures)
    BRIDGE_PAUSED,
    BRIDGE_RUNNING,
    connected,
    golden,
    line,
    peer,
    wait_for,
)
from meerk40t.ruida.rdjob import MEM_CURRENT_X, MEM_CURRENT_Y, MEM_MACHINE_STATUS


def to_machine(x, y):
    """A Ruida's own units: micrometres, with Y the other way round."""
    return x * 1000, 300_000 - y * 1000


class Plan:
    """Steps as `CutPath.of_a_burn` writes them."""

    def __init__(self):
        self.steps, self.seconds, self.here = [], 0.0, (0, 0)

    def cut(self, start, end, speed=10):
        arrives = self.seconds + math.dist(self.here, start) / 300
        done = arrives + math.dist(start, end) / speed
        self.steps.append(dict(k="cut", x0=start[0], y0=start[1], x1=end[0], y1=end[1],
                               t0=self.seconds, t1=arrives, t2=done))
        self.seconds, self.here = done, end

    def rect(self, x, y, w, h, speed=10):
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        for start, end in zip(corners, corners[1:]):
            self.cut(start, end, speed)

    def raster(self, x, y, w, h, speed=150):
        done = self.seconds + h * 10 * (w / speed + 0.058)
        self.steps.append(dict(k="raster", x0=x, y0=y, w=w, h=h, sx=x, sy=y, ex=x + w,
                               ey=y + h, t0=self.seconds, t1=self.seconds, t2=done))
        self.seconds, self.here = done, (x + w, y + h)

    def head(self, moment):
        step = next((s for s in self.steps if s["t2"] >= moment), self.steps[-1])
        part = max(0.0, (moment - step["t1"]) / (step["t2"] - step["t1"]))
        if step["k"] == "raster":
            sweep = abs(moment * 8 % 2 - 1)
            return step["x0"] - 5 + (step["w"] + 10) * sweep, step["y0"] + step["h"] * part
        return (step["x0"] + (step["x1"] - step["x0"]) * part,
                step["y0"] + (step["y1"] - step["y0"]) * part)


def grid():
    plan = Plan()
    for n in range(25):
        plan.rect(10 + n // 5 * 22, 10 + n % 5 * 22, 18, 18)
    return plan


def passes():
    plan = Plan()
    for n in range(3):
        for _ in range(3):
            plan.rect(10 + n * 50, 10, 40, 30, 20)
    return plan


def raster_and_cut():
    plan = Plan()
    plan.raster(20, 20, 60, 15)
    plan.rect(10, 10, 80, 60, 8)
    return plan


def play(plan, pace=1.0, corner=0.0, head=None, clock=None):
    """
    Burn it on a machine that is slower (`pace`) and brakes in corners (`corner` seconds),
    read as the monitor reads: status word, X, Y, one every 0.2 s. Gives how far this and
    the plain clock are from the truth, in seconds of plan, from 12 s on.
    """
    chance = random.Random(1)
    clock = clock or HeadClock(plan.steps, plan.seconds, to_machine)
    real, moments = [0.0], [0.0]
    for step in plan.steps:
        real.append(real[-1] + (step["t2"] - step["t0"]) / pace + corner)
        moments.append(step["t2"])

    def truth(ran):
        i = max(1, min(len(real) - 1, bisect.bisect_left(real, ran)))
        part = min(1.0, (ran - real[i - 1]) / (real[i] - real[i - 1]))
        return moments[i - 1] + (moments[i] - moments[i - 1]) * part

    followed, plain, ran, turn, fitted = [], [], 0.0, 0, 0.0
    while ran < real[-1]:
        turn = (turn + 1) % 3
        if turn:
            place = (head or plan.head)(truth(ran))
            clock.note(turn - 1, to_machine(*place)[turn - 1] + chance.gauss(0, 300), ran)
        if ran - fitted >= 1:
            fitted = ran
            clock.fit()
        if ran > 12:
            followed.append(abs(clock.at(ran) - truth(ran)))
            plain.append(abs(min(ran, plan.seconds) - truth(ran)))
        ran += 0.2 + chance.random() * 0.03
    return max(followed), max(plain), clock, ran


@pytest.mark.parametrize("plan", [grid, passes])
@pytest.mark.parametrize("pace, corner", [(1, 0), (0.7, 0), (0.85, 0.2), (1.1, 0)])
def test_a_machine_slower_or_faster_than_its_plan_is_followed(plan, pace, corner):
    """Within 0.2 s; the clock alone was up to 55 s off. Passes go the same way thrice."""
    off, plain, clock, ran = play(plan(), pace, corner)
    assert off < 0.3
    assert clock.followed(ran)
    if pace == 0.7:
        assert plain > 15


@pytest.mark.parametrize("pace, corner", [(1, 0), (0.7, 0), (0.85, 0.2), (1.1, 0)])
def test_a_raster_is_followed_line_by_line(pace, corner):
    """Along the lines nothing can be read; from line to line it is 5 s at the most."""
    off, plain, _, _ = play(raster_and_cut(), pace, corner)
    assert off < 6


def test_a_head_that_is_not_on_the_plan_leaves_it_to_the_clock():
    """Whether the KH-5030 moves its numbers during a job is not known; if not, this is it."""
    for head in (lambda at: (5, 5), lambda at: (250 - at / 3, 200 - at / 4)):
        off, plain, clock, ran = play(grid(), 0.8, head=head)
        assert not clock.seen and not clock.followed(ran)
        assert off == plain


def test_a_wrong_reading_now_and_then_does_not_throw_it_off():
    plan, chance = grid(), random.Random(3)
    off, _, _, _ = play(
        plan, 0.8, head=lambda at: (0, 0) if chance.random() < 0.1 else plan.head(at))
    assert off < 0.5


def test_a_head_that_is_lost_runs_on_at_the_pace_it_had():
    plan = grid()
    _, _, clock, _ = play(plan, 0.7, head=lambda at: plan.head(at) if at < 60 else (5, 5))
    seen = clock._fit[0]
    assert clock.at(seen + 10) - clock.at(seen) == pytest.approx(7, abs=0.4)
    assert clock.followed(seen + clock.LOST) and not clock.followed(seen + clock.LOST + 1)


def test_the_time_left_goes_by_the_pace_of_this_job():
    """At half way 91 s were left by the clock, and 130 s by the machine."""
    plan = grid()
    half = plan.seconds / 2
    clock = HeadClock(plan.steps, plan.seconds, to_machine)
    chance = random.Random(2)
    ran = 0.0
    while ran * 0.7 < half:
        for axis in (0, 1):
            clock.note(axis, to_machine(*plan.head(ran * 0.7))[axis] + chance.gauss(0, 100), ran)
            ran += 0.2
        clock.fit()
    assert clock.left(ran) == pytest.approx(half / 0.7, rel=0.02)


def test_the_plan_of_a_real_job_lies_where_the_machine_reports(client, server, kernel):  # noqa: F811
    """Through the plan, the path in millimetres and the view, back to controller units."""
    kernel.console("service device start ruida -i\n")
    a_square(client)
    built = server.commands.build_job_bytes()
    assert built.head is not None and built.head.seconds == built.path["seconds"]
    view = kernel.device.view
    step = next(s for s in built.path["steps"] if s["k"] == "cut")
    units = 65535 / 25.4
    there = view.position(step["x0"] * units, step["y0"] * units)
    assert min(math.dist(there, place) for place in built.head._places) < 20
    assert built.head.mm == pytest.approx(1000, rel=0.01)


def test_nothing_to_follow_is_no_clock(kernel):
    device = kernel.device
    assert HeadClock.of(None, device) is None
    assert HeadClock.of({"state": "limited", "steps": [], "seconds": 9}, device) is None
    assert HeadClock.of({"steps": [{"k": "console", "t1": 0}], "seconds": 9}, device) is None


# ------------------------------------------------------------- on the line


def test_the_link_tells_the_clock_where_the_head_is(line, peer):  # noqa: F811
    """X and Y as the monitor reads them, each once, and none from a pause."""
    noted = []

    class Clock:
        seen = False

        def note(self, axis, value, ran):
            noted.append((axis, value, ran))

        def fit(self):
            self.seen = True

        at = left = followed = lambda self, ran: 5.0

    connected(line, peer)
    line.FOLLOW_SECONDS = 0.1
    line.start_job(golden("cut_rect_circle"), estimate_seconds=60, head=Clock())
    peer.memory[MEM_CURRENT_X], peer.memory[MEM_CURRENT_Y] = 12_000, 34_000
    peer.memory[MEM_MACHINE_STATUS] = BRIDGE_RUNNING
    wait_for(lambda: line.job()["head"] is not None)
    assert (0, 12_000) in {n[:2] for n in noted} and (1, 34_000) in {n[:2] for n in noted}
    assert all(n[2] >= 0 for n in noted)
    peer.memory[MEM_MACHINE_STATUS] = BRIDGE_PAUSED
    wait_for(lambda: line.job()["phase"] == "paused")
    time.sleep(0.15)
    held = len(noted)
    time.sleep(0.3)
    assert len(noted) == held
    line.stop()


def test_a_clock_that_breaks_does_not_take_the_job_along(line, peer):  # noqa: F811
    class Broken:
        seen = False

        def note(self, *args):
            raise ValueError("no")

    connected(line, peer)
    line.start_job(golden("cut_rect_circle"), estimate_seconds=60, head=Broken())
    peer.memory[MEM_MACHINE_STATUS] = BRIDGE_RUNNING
    wait_for(lambda: line._job.head is None)
    # The word itself has to be seen, or idle is only believed after ten seconds.
    time.sleep(0.3)
    peer.memory[MEM_MACHINE_STATUS] = 0
    wait_for(lambda: line.job()["phase"] == "done")


def test_the_status_says_the_moment_and_what_is_left(kernel):
    reader = StatusReader(kernel)
    job = {"name": "Lid", "phase": "running", "sent": 4, "total": 4, "running_seconds": 80.0,
           "estimate_seconds": 100.0, "head": None}
    plain = reader.line_job_snapshot(job)
    assert (plain["progress"], plain["progress_basis"], plain["plan_seconds"]) == (0.8, "estimate", None)
    head = {"plan_seconds": 40.0, "left_seconds": 120.0, "followed": True}
    seen = reader.line_job_snapshot({**job, "head": head})
    assert (seen["progress"], seen["progress_basis"]) == (0.4, "head")
    assert (seen["plan_seconds"], seen["estimate_seconds"], seen["elapsed_seconds"]) == (40, 200, 80)
    lost = reader.line_job_snapshot({**job, "head": {**head, "followed": False}})
    assert (lost["progress"], lost["progress_basis"]) == (0.4, "estimate")
    end = reader.line_job_snapshot({**job, "head": {**head, "plan_seconds": 100.0}})
    assert end["progress"] == 0.99


def test_an_engine_line_takes_the_same_words():
    with pytest.raises(ConnectionError):
        EngineLink(None).start_job(b"", head=None)
