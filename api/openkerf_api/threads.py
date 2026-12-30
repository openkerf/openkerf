"""
Work beside the loop, on a thread that is there for as long as OpenKerf runs.

Never a `ThreadPoolExecutor`, `run_in_executor` or `asyncio.to_thread`. Started as people
start it (`meerk40t --no-gui -d -e "openkerf ..."`) the main thread is done after the start
and the engine runs on in its other threads. To Python that is the end of the program, and
from there on every such pool refuses: "cannot schedule new futures after interpreter
shutdown". On 30 December 2026 Stop answered 500 that way, and so did every edit, while no
test saw it: a test and the scratch server keep their main thread. The threads of `anyio`,
which the routes run on already, do not have this. `tests/test_as_started.py` starts the
program as people do, and keeps those three out of the code.
"""

from __future__ import annotations

import functools

import anyio
import anyio.to_thread


async def beside(call, *args, turn: anyio.CapacityLimiter | None = None):
    """
    `call(*args)` on another thread, and its answer.

    Without `turn` it waits for nobody: not for the forty threads that the routes share.
    """
    return await anyio.to_thread.run_sync(
        functools.partial(call, *args), limiter=turn or anyio.CapacityLimiter(1)
    )
