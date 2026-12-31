import { sheetLabel } from './sheet-name.ts';
import { number, t, type MessageKey } from './i18n/core.ts';
/** Types mirroring the openkerf-api snapshot (api/openkerf_api/status.py). */

import type { CurrentProject } from './projects.svelte';
import type { TileRun } from './tiling.svelte';
import type { SeriesState } from './series.svelte';

export type Position = {
	native: [number, number] | null;
	mm: [number, number] | null;
	state: unknown[] | null;
};

export type Job = {
	label: string;
	type: string;
	status: string | null;
	priority: number | null;
	running: boolean | null;
	/**
	 * Is this job standing still because Pause was pressed?
	 *
	 * It comes from `driver.paused` and not from `status`: that field knows only four
	 * values and "pause" is not among them (meerk40t/core/laserjob.py:66). See
	 * `StatusReader.paused` in api/openkerf_api/status.py.
	 */
	paused?: boolean | null;
	steps_done: number | null;
	steps_total: number | null;
	progress: number | null;
	/**
	 * What `progress` is made of. "steps": the engine counted what it executed, a
	 * measurement. "estimate": burning time over the cut plan's estimate — a Ruida's,
	 * whose controller says nothing of how far the job is. "head": the same, put right by
	 * where the head is seen on the plan (`StatusReader.line_job_snapshot`, `HeadClock`). Absent from a server older than the field.
	 */
	progress_basis?: 'steps' | 'estimate' | 'head' | null;
	/** Where in its plan the job is, in seconds, once the head was seen on it. */
	plan_seconds?: number | null;
	loops_executed: number | null;
	loops: number | null;
	elapsed_seconds: number | null;
	estimate_seconds: number | null;
};

/**
 * How the last job on a line that carries jobs (a Ruida, phase 5) ended, when it ended
 * without a "done". The engine's spooler drops a job once it is through, whichever way,
 * so for every other laser this is `null`. `detail` is the line's own sentence, in
 * English; `code` with `values` is the same in the reader's language, where it has one.
 */
export type JobEnded = {
	name: string | null;
	phase: 'stopped' | 'failed';
	detail: string | null;
	code?: string | null;
	values?: Record<string, unknown> | null;
	/** `time.time()` on the server, seconds; what tells one ending from the next. */
	finished: number | null;
};

export type Spooler = {
	present: boolean;
	idle: boolean | null;
	queue_length: number;
	jobs: Job[];
	ended?: JobEnded | null;
};

export type Bed = { width_mm: number | null; height_mm: number | null };

/**
 * Is a machine really attached? "unknown" is an honest answer for families where
 * the engine has no source for it; it is *not* a reason to
 * "verbonden" te tonen.
 */
export type Connection = {
	/** 'connecting': a Ruida on OpenKerf's own line, between asking and knowing. */
	state: 'connected' | 'connecting' | 'disconnected' | 'unknown';
	detail: string | null;
	/** How long this reading has read the same, in milliseconds. Absent from a server
	 *  older than the field. Diagnostic only; it does not hide connection loss. */
	held_ms?: number;
	/** Beside a working line: something is wrong with it that the state does not say.
	 *  Present only while it stands (`api/openkerf_api/ruida/monitor.py`, `SecondClient`). */
	warning?: ConnectionWarning;
};

/** A warning about a working line, with the code that says it in the reader's language. */
export type ConnectionWarning = {
	/** 'ruida.secondClient': another program talks to the same controller. */
	code: string;
	/** The server's English sentence, said as it is for a code this page does not know. */
	message: string;
	unanswered?: number;
	asked?: number;
	/** Median ACK time over the same reads, in milliseconds; null before any. */
	ack_ms?: number | null;
};

export type Device = {
	label: string | null;
	path: string | null;
	active: boolean;
	laser_status: string | null;
	/**
	 * What a Ruida's controller says it is doing. `laser_status` has one word for a head
	 * that travels and a job that burns; this has two, and it knows about a job that was
	 * started on the panel. `null` or absent: nobody said, which is not "idle".
	 */
	activity?: 'idle' | 'moving' | 'running' | 'paused' | null;
	/** Pause pressed? `null` when this driver does not say. */
	paused?: boolean | null;
	connection?: Connection;
	/**
	 * What the flow control sees on the line to a Ruida, or `null` without a session.
	 *
	 * Instrumentation, and deliberately without a screen: a stalled upload says "the
	 * machine stopped taking the file" for two different faults — packets still
	 * queued, or a flag left standing — and from outside the engine's process they
	 * look the same. These are the fields `RuidaUpload._line_is_busy` decides on. If
	 * this ever grows a reader, it belongs in the job window beside that refusal.
	 */
	line?: {
		busy: boolean | null;
		queued: number | null;
		ack_pending: boolean | null;
		reply_pending: boolean | null;
		sends: number | null;
		acks: number | null;
		naks: number | null;
		replies: number | null;
		enqs: number | null;
		dropped: number | null;
	} | null;
	bed: Bed;
	position: Position;
	spooler: Spooler;
};

export type Capabilities = {
	actions: {
		start: boolean;
		pause: boolean;
		resume: boolean;
		stop: boolean;
		clear_queue: boolean;
		load: boolean;
		/** Whether this machine keeps a job in its own memory as a file — a Ruida
		 *  thing. `CommandRunner.keeps_files` answers it, and the route that sends the
		 *  file asks the same question, so the button and the refusal cannot drift. */
		upload?: boolean;
	};
	/** What *this* device can move. It differs per machine: a Ruida knows focusing,
	 *  a K40 board does not. */
	motion?: {
		home: boolean;
		physical_home: boolean;
		unlock: boolean;
		lock: boolean;
		move: boolean;
		jog: boolean;
		focus: boolean;
	};
	/** Can this driver adjust speed and power while a job is running (gap J11)? Only
	 *  grbl has realtime overrides for it; on a Ruida this is false and those buttons
	 *  should not be there. */
	adjust?: {
		power: boolean;
		speed: boolean;
	};
	/** Can this machine connect and disconnect? Ruida and the USB families can, grbl
	 *  cannot — it opens its connection itself as soon as work goes to it. */
	connection?: {
		connect: boolean;
		disconnect: boolean;
	};
	/** Can this machine's controller be read — its stored files, its settings? True
	 *  exactly for a Ruida, connected or not (`controller.py`). Read-only: there is no
	 *  capability to write, start or delete, because there is no route for it. */
	controller?: {
		files: boolean;
		parameters: boolean;
	};
	/** Can a tablet be let in from this page: true on the computer OpenKerf runs on. */
	lets_in?: boolean;
	/** The code we sent along is not the right one (any more). */
	code_refused?: boolean;
	/** The code was given at the start (Docker), so no window of ours shows it. */
	own_code?: boolean;
	auth_required: boolean;
};

export type Snapshot = {
	/** The open project, and whether it is saved. */
	project?: CurrentProject;
	/** Which work is on the bed; see `$lib/shown.svelte`. */
	work?: string;
	/** Which burn `/api/job/burning` draws: the one started last. See `$lib/burn.svelte`. */
	burn?: string | null;
	/** The questions about it that nobody has answered yet. */
	burn_asks?: string[];
	kernel: { name: string | null; version: string | null };
	devices: Device[];
	/** The running tile run, or nothing. See `$lib/tiling.svelte` (`TileRun`). */
	tiling?: TileRun | null;
	/**
	 * The series, or nothing at all when no list is attached.
	 *
	 * `_series_state()` in `api/openkerf_api/server.py`, beside the tile run and for
	 * the same reason: the top bar, the canvas, the context panel and the run block in
	 * the Job panel all read the live socket, and four requests for one fact drift
	 * apart. The rows themselves are deliberately not in here — a thousand rows down
	 * every socket a few times a minute for a number that fits in a word — so a surface
	 * that needs them calls `GET /api/series` (`SeriesStore.load`).
	 *
	 * A type import, like `TileRun` above: it is erased at compile time, so `api.ts`
	 * stays free of runes and `node --test` can still reach it.
	 */
	series?: SeriesState | null;
};

export type SignalEvent = {
	type: 'signal';
	code: string;
	origin: string | null;
	args: unknown[];
	time: number;
};

export type SnapshotEvent = { type: 'snapshot'; data: Snapshot };
/**
 * The first message on every fresh socket: who the server is.
 *
 * `instance` is new on every start of the server process. If it changes between two
 * connections, the engine has restarted and everything the page is holding belongs
 * to a different life (gap E2).
 */
export type HelloEvent = { type: 'hello'; instance: string };
/** Saving went to another state; see `openkerf_api/keeper.py`. */
export type ProjectEvent = { type: 'project'; data: CurrentProject };
export type ApiEvent = SignalEvent | SnapshotEvent | HelloEvent | ProjectEvent;

/** Controller reachability is independent of any locally queued or running job. */
export type MachineConnection = 'offline' | 'unplugged' | 'unknown' | 'connected';
export type MachineState =
	| 'offline'
	| 'unplugged'
	| 'unknown'
	| 'ready'
	| 'busy'
	| 'paused'
	| 'alarm';

export function machineConnection(device: Device | null, serverConnected: boolean): MachineConnection {
	if (!serverConnected || !device) return 'offline';
	if (device.connection?.state === 'connected') return 'connected';
	if (device.connection?.state === 'disconnected') return 'unplugged';
	return 'unknown';
}

/**
 * The warning about the line to the machine, as sentences for the screen; null without one.
 *
 * Only while the server is there and the line reads connected: over a line that is down
 * the state already says more than this would. A code this page knows is said in the
 * reader's language with its numbers through `Intl`; any other code keeps the server's
 * English sentence rather than nothing.
 */
export function connectionWarning(
	device: Device | null,
	serverConnected: boolean
): { title: string | null; body: string; ack: string | null } | null {
	if (!serverConnected || !device) return null;
	const reading = device.connection;
	const warning = reading?.warning;
	if (!warning || reading?.state !== 'connected') return null;
	if (
		warning.code === 'ruida.secondClient' &&
		typeof warning.unanswered === 'number' &&
		typeof warning.asked === 'number'
	) {
		return {
			title: t('status.machine.secondClient.title'),
			body: t('status.machine.secondClient.body', {
				unanswered: number(warning.unanswered),
				asked: number(warning.asked)
			}),
			ack:
				typeof warning.ack_ms === 'number'
					? t('status.machine.secondClient.ack', { ms: number(warning.ack_ms) })
					: null
		};
	}
	return { title: null, body: warning.message, ack: null };
}

/** The machine badge prioritises reachability; jobPhase keeps the job's own state. */
export function machineState(device: Device | null, connected: boolean): MachineState {
	const link = machineConnection(device, connected);
	if (link !== 'connected') return link;
	const job = currentJob(device);
	if (device?.laser_status === 'pause' || device?.laser_status === 'paused' || device?.paused)
		return 'paused';
	if (isStalled(job)) return 'paused';
	if (device?.laser_status === 'active') return 'busy';
	// A finished job that lingers in the queue keeps the spooler from reading idle, but
	// the machine is not working on it: the chip says what the job card says, "done"
	// leaves the machine ready. One reading, `isFinished`, for both surfaces.
	if (isFinished(job)) return 'ready';
	if (job || device?.spooler.idle === false) return 'busy';
	return 'ready';
}

/**
 * Has this job burned everything it will burn?
 *
 * The same bound `jobPhase` calls "done", so the machine chip and the job card cannot
 * disagree about a finished job again.
 */
export function isFinished(job: Job | null): boolean {
	if (!job || job.running || isPaused(job)) return false;
	return (job.progress ?? 0) >= DONE;
}

/**
 * Is what the job card shows live, or the last thing we heard?
 *
 * The job's own state is kept when the link to the controller drops (reachability is
 * independent of the job), but then its progress is a memory, not a report. The card
 * must say so rather than keep showing a confident "Burning 42%" in the accent colour.
 */
export function progressIsLive(device: Device | null, serverConnected: boolean): boolean {
	if (!serverConnected || !device) return false;
	// A driver that never reports its link (no `connection` at all) is not a link that
	// was lost: its progress is still the engine's own, live. Only a reported
	// disconnection or an explicitly unknown link turns the card into a memory.
	if (!device.connection) return true;
	return device.connection.state === 'connected';
}

export function runningJob(device: Device | null): Job | null {
	return device?.spooler.jobs.find((job) => job.running) ?? null;
}

/**
 * Is this job paused?
 *
 * `status` used to be the only source here, and that could never work:
 * `LaserJob.status` returns Running, Queued, Waiting or Disabled and never anything
 * with "pause" in it (meerk40t/core/laserjob.py:66). Measured consequence on a
 * running job: after a press on Pause everything stayed as it was — the same pause
 * button, no resume button, a green "Busy" — while the driver was very much paused.
 * The API now sends that flag along as `paused`; the status field stays for the case
 * where a driver does eventually write it.
 */
export function isPaused(job: Job | null): boolean {
	if (job?.paused === true) return true;
	return (job?.status ?? '').toLowerCase().includes('pause');
}

/**
 * The job the controls are about.
 *
 * `running` on its own is too narrow: Lihuiyu sets that flag to `false` on pause,
 * after which the job disappeared from sight — including the button to resume it,
 * and with "Start job" active again on top of a job that was merely standing still. A
 * paused job is still your job, so it counts here.
 *
 * Three sources, in descending certainty: it is running / it says itself that it is
 * paused / the spooler reports it is not empty (some drivers do not report a pause
 * back at all — see FEATURE-GAPS P3).
 */
export function currentJob(device: Device | null): Job | null {
	const jobs = device?.spooler.jobs ?? [];
	return (
		jobs.find((job) => job.running) ??
		jobs.find((job) => isPaused(job)) ??
		(device?.spooler.idle === false ? (jobs[0] ?? null) : null)
	);
}

/**
 * Is there work that is not making progress? That is something other than "no
 * job": the
 * the difference between resuming and starting again hangs off it.
 *
 * Not just looking at the status field: pausing sets `running` to `false` on
 * Lihuiyu without reporting anything else, and the drivers do not signal a pause back
 * anyway (FEATURE-GAPS P3). A job that exists but is not running is standing still —
 * which is what you want to see on screen.
 *
 * **This is the only definition** (gap J8). A second screen once had a variant of
 * its own — `Boolean(job) && (!running || machineState === 'paused')` — that dropped
 * the requirement "there was progress already". Consequence: a freshly spooled job is
 * not running yet and was shown there as "Paused" for one poll round, while the rest
 * of the app simply saw it in the queue. Two screens side by side saying different
 * things about the same job.
 *
 * Whoever also wants the device side (`laser_status === "pause"`, so a machine that
 * pauses itself without the job reporting anything) does not take this function but
 * `machineState(device, connected) === 'paused'`. That one already calls this below,
 * so it stays one source.
 */
export function isStalled(job: Job | null): boolean {
	if (!job) return false;
	if (isPaused(job)) return true;
	if (job.running) return false;
	// A job the engine never takes out of the queue (it tops out at 0.998, see CLAUDE.md
	// "A job never reaches 100%") is finished, not standing still. Without this the top
	// bar said "Paused" beside a job card that said "Done 100%".
	if (isFinished(job)) return false;
	// Started but standing still = paused. Nothing done yet = waiting its turn.
	// Without that distinction the top bar jumped to "Paused" for one poll round just
	// after starting, because a freshly spooled job is not running either.
	return (job.elapsed_seconds ?? 0) > 0 || (job.progress ?? 0) > 0;
}

/**
 * Must the head stay where it is?
 *
 * While a job burns, and just as much while it is paused: it goes on where the head
 * stopped. A job that was started or paused on a Ruida's panel is no job of ours, so the
 * controller's own word counts too. The API refuses the same (`busy.a_job_is_running`),
 * and like there a head that only travels does not count.
 */
export function headIsHeld(device: Device | null, job: Job | null): boolean {
	return (
		Boolean(job?.running) ||
		isStalled(job) ||
		device?.laser_status === 'paused' ||
		panelJob(device, job) !== null
	);
}

/** A job the machine works on that OpenKerf did not send: started on a Ruida's panel. */
export function panelJob(device: Device | null, job: Job | null): 'burning' | 'paused' | null {
	if (job) return null;
	if (device?.activity === 'running') return 'burning';
	return device?.activity === 'paused' ? 'paused' : null;
}

/**
 * Is this job's progress a clock against an estimate rather than a measurement? Also when
 * that clock is put right by the head: it still waits at its cap.
 *
 * The one question every surface asks before it shows a Ruida's percentage: the bar
 * and the status bar to call it an estimate, `totalSeconds` not to divide the clock
 * by itself, and the watchdog not to read a clock waiting at its cap (99 %) as a
 * machine that stopped.
 */
export function progressFromEstimate(job: Job | null): boolean {
	return (
		(job?.progress_basis === 'estimate' || job?.progress_basis === 'head') && job.progress !== null
	);
}

/**
 * Was this job near its end when it went?
 *
 * Neither side says that a job was finished: a Ruida goes idle, also when somebody stops
 * it at its own panel, and the engine's queue is empty. Before 80% of the estimate it is
 * not called done. `silent` is how many seconds ago these figures came in.
 */
export function gotThrough(job: Job, silent = 0): boolean {
	if (!progressFromEstimate(job)) return (job.progress ?? 0) >= 0.95;
	return (job.elapsed_seconds ?? 0) + Math.min(3, silent) >= 0.8 * (job.estimate_seconds ?? Infinity);
}

/**
 * Has a job timed against its estimate outrun it? Then the bar waits at 99 % until
 * the machine says done, and "0:00 left" would be a promise the clock cannot keep.
 */
export function pastEstimate(job: Job | null): boolean {
	if (!progressFromEstimate(job)) return false;
	const total = job?.estimate_seconds;
	return typeof total === 'number' && (job?.elapsed_seconds ?? 0) >= total;
}

/**
 * From what progress we believe the measured speed over the model.
 *
 * Below this bound the projection is noise — one slow first movement turns it into
 * hours. Above it the clock knows better than any model.
 */
const GEMETEN_VANAF = 0.1;

/**
 * How long this job takes in total, from one source.
 *
 * This was gap B1. The status bar put "0:00 left" next to "of 13:45:04" and those two
 * came from different worlds: the remaining time was the clock (elapsed ÷ progress),
 * the total was the engine's burn model (`LaserJob._estimate`, added up from the
 * cutcode). As long as those two are far apart the pair reads as nonsense — 100 %
 * done, thirteen hours
 * gaan.
 *
 * So: as soon as there is enough progress to measure, the measured projection is the
 * total *and* the source of the remainder. Before that the model is both. There is one
 * jump in it, at the moment we go from guessing to measuring; that is the honest place
 * for a jump.
 */
export function totalSeconds(job: Job | null): number | null {
	if (!job) return null;
	const elapsed = job.elapsed_seconds ?? 0;
	// A progress made of the estimate is elapsed ÷ estimate; dividing the clock by it
	// again would only give the estimate back, and past the cap a wrong one.
	if (
		!progressFromEstimate(job) &&
		job.progress !== null &&
		job.progress >= GEMETEN_VANAF &&
		elapsed > 0
	) {
		return elapsed / job.progress;
	}
	const model = job.estimate_seconds;
	if (model === null || model === undefined || Number.isNaN(model)) return null;
	return model;
}

/**
 * How much longer. That is the only number someone standing next to a running
 * machine really wants; elapsed and total are there to check the sum.
 */
export function remainingSeconds(job: Job | null): number | null {
	const total = totalSeconds(job);
	if (total === null) return null;
	return Math.max(0, total - (job?.elapsed_seconds ?? 0));
}

/**
 * The figures of a job, for the card in the Burn tab and the burn screen alike.
 *
 * A job that is finished but not signed off by the engine sits at 0.998; that reads as
 * full, because that is what has happened. `estimated`: a Ruida's progress is its burning
 * time over the plan's estimate, and is said as such.
 */
export function jobFigures(job: Job | null, phase: JobPhase | null) {
	const part = job?.progress;
	return {
		part:
			part === null || part === undefined || !Number.isFinite(part)
				? null
				: phase === 'done'
					? 1
					: Math.min(1, Math.max(0, part)),
		remaining: phase === 'done' ? 0 : remainingSeconds(job),
		estimated: progressFromEstimate(job),
		outrun: pastEstimate(job)
	};
}

/** The heading of a job we cannot hear from: the last thing we knew, and said as that. */
export function lastKnownTitle(phase: JobPhase, part: number | null): string {
	return part === null
		? t('job.lastKnown.noProgress', { phase: phaseTitle(phase) })
		: t('job.lastKnown', {
				phase: phaseTitle(phase),
				percent: number(Math.round(part * 100))
			});
}

/**
 * When we last heard, if anything says: the server's own outage clock (`since`), or how
 * long the controller link has read the same.
 */
export function heardAt(device: Device | null, online: boolean, since: number | null): number | null {
	if (!online) return since;
	const held = device?.connection?.held_ms;
	return typeof held === 'number' ? Date.now() - held : null;
}

/** How much longer, as every surface says it. Null when nothing can be said. */
export function restText(job: Job | null, phase: JobPhase | null): string | null {
	const { remaining, estimated, outrun } = jobFigures(job, phase);
	if (outrun) return t('status.pastEstimate', { total: formatDuration(job?.estimate_seconds ?? null) });
	if (remaining === null) return null;
	const values = { remaining: formatDuration(remaining) };
	return estimated ? t('status.remaining.estimated', values) : t('status.remaining', values);
}

/**
 * The name of a job, in human language.
 *
 * The engine calls a nameless job `Spooler:3 items` (spoolers.py:612 — the class
 * name plus the length of the command list). That is an internal tally, not a
 * name, and it appeared in more than one place: the Job panel and the status
 * bar. Each of those needed its own detour; hence the wording lives here,
 * once.
 *
 * `openkerf_api.commands.start_job` now gives a job we spool a real name, so this
 * catches what comes from elsewhere: the console, a restored session, a plugin.
 */
export function jobLabel(job: Job | null): string {
	const raw = (job?.label ?? '').trim();
	const anonymous = /^\w+:(\d+)\s+items?$/.exec(raw);
	if (anonymous) return t('job.label.operations', { n: Number(anonymous[1]) });
	const movement = tupleLabel(raw);
	if (movement) return movement;
	return raw ? sheetLabel(raw) : t('job.label.unnamed');
}

/**
 * A movement job carries no name but its first instruction.
 *
 * Show frame spools a single movement, and the engine uses the repr of the Python
 * tuple as its label. So the Job panel showed literally
 * `('move_abs', 114.7544mm, 80.0mm)` under a moving head. What it says is true —
 * it really is the command that is running — but it is the engine's language, and
 * it does not belong on screen.
 *
 * Deliberately no "Show frame" in this table: the same `move_abs` also comes from
 * jogging and from "go to a point", and inventing a name that is sometimes wrong
 * is exactly the kind of label this round is hunting for.
 */
const MOVEMENT: Record<string, MessageKey> = {
	move_abs: 'job.move.head',
	move_rel: 'job.move.head',
	home: 'job.move.home',
	physical_home: 'job.move.home',
	rapid_mode: 'job.move.head',
	set_origin: 'job.move.setOrigin'
};

function tupleLabel(raw: string): string | null {
	const tuple = /^\(\s*'([a-z_]+)'\s*(?:,\s*([^)]*?))?,?\s*\)$/.exec(raw);
	if (!tuple) return null;
	const name = t(MOVEMENT[tuple[1]] ?? 'job.move.unknown');
	const args = (tuple[2] ?? '')
		.split(',')
		.map((part) => part.trim())
		.filter(Boolean);
	// Two numbers are a point on the bed; that is the only argument that says
	// anything to someone standing at the machine.
	const point = args.filter((a) => /^-?[\d.]+\s*mm$/.test(a));
	if (point.length === 2) return t('job.move.to', { what: name, x: point[0], y: point[1] });
	return name;
}

/** The engine has its own words for a status; the interface has the user's. */
export function jobStatusLabel(job: Job): string {
	const raw = (job.status ?? '').toLowerCase();
	if (raw.includes('pause')) return t('job.status.paused');
	if (raw.includes('run')) return t('job.status.running');
	// "Waiting" is what the engine calls a spooled job the machine has not picked up
	// yet. It fell through every branch and reached the screen unfiltered — the one
	// word in the Job tab that was not in the catalogue, exactly where you want to
	// know whether something is broken.
	if (raw.includes('queue') || raw.includes('wait')) return t('job.status.queued');
	if (raw.includes('complete') || raw.includes('done')) return t('job.status.done');
	if (job.running) return t('job.status.running');
	// An unknown status from the engine is shown as-is: inventing a translation
	// for a word we do not know is worse than showing the engine's own word.
	return job.status ? job.status : t('job.status.queued');
}

// ─── The phase of the job ────────────────────────────────────────────────────
//
// Why this exists. Before this round every surface read its own field to decide
// whether work was under way: the top bar looked at the machine state, the Job
// panel at `job.running`, the spooler card at `job.status`, and the status bar at
// the progress. Measured with a job in the queue of a machine that did not answer
// (`status: "Waiting"`, `running: false`, `progress: 0`): the top bar disabled
// "Start job", the panel left "Start job" enabled, the card said "Waiting" and the
// status bar "0 % — 4:58 left". Four answers to one question, and the most
// dangerous one was in the panel — one tap there spools a second job on top of the
// first.
//
// So: one function decides the phase, and every surface reads it.

export type JobPhase =
	/** There is no work on the bed. */
	| 'nothing'
	/** Work on the bed, nothing under way: this is the moment to start. */
	| 'ready'
	/** Spooled, but the machine has not picked it up yet. */
	| 'queued'
	| 'burning'
	| 'paused'
	/** Practically at 100 % and going nowhere: the engine does not sign it off. */
	| 'done';

/**
 * From what progress a standing-still job reads as done.
 *
 * `LaserJob.calc_steps` counts one step more than `execute` carries out, so the
 * progress reaches 0.998 and not 1, and the job then stays in the queue as
 * "Waiting" (see the upstream list in CLAUDE.md). Without this bound the app reads
 * a finished job as "standing still" — exactly the message you do not want under
 * work that is done. Measured: 576/577 and 584/585 steps.
 */
const DONE = 0.995;

export function jobPhase(device: Device | null, job: Job | null, designEmpty: boolean): JobPhase {
	if (!job) return panelJob(device, job) ?? (designEmpty ? 'nothing' : 'ready');
	if (isPaused(job) || device?.paused || device?.laser_status === 'pause' || device?.laser_status === 'paused') return 'paused';
	if (job.running) return 'burning';
	if (isFinished(job)) return 'done';
	// Started but standing still is a pause; nothing done yet is waiting its turn.
	// The same bound as `isStalled`, because two bounds for the same distinction is
	// how the surfaces drifted apart in the first place.
	if (isStalled(job)) return 'paused';
	return 'queued';
}

/** Is there work running that the machine must not be disturbed in? */
export function jobBusy(phase: JobPhase): boolean {
	return phase === 'burning' || phase === 'paused' || phase === 'queued';
}

/**
 * May this transport command be offered right now?
 *
 * Several surfaces asked this in their own ways. The page asked the capabilities and
 * the token; the Job panel asked the capabilities, the phase and its own `blocked`;
 * a third surface asked whether a job existed, the token and the connection — and
 * never the capabilities, so a driver that cannot pause still got a pause button.
 * The status bar kept a fourth copy that its template no longer read at all.
 *
 * `blocked` is what each surface already knows about itself: no token, no connection,
 * a refusal on its way. The rest is the same everywhere.
 *
 * Stopping is deliberately the odd one out: it stays allowed as long as the machine
 * can do it, whatever the phase says. If our reading of the phase is wrong, that must
 * not be what costs somebody the emergency stop.
 */
export function transportAllowed(
	what: 'pause' | 'resume' | 'stop',
	{
		able,
		phase,
		blocked
	}: {
		able: { pause: boolean; resume: boolean; stop: boolean } | null | undefined;
		phase: JobPhase;
		blocked: boolean;
	}
): boolean {
	if (!able?.[what] || blocked) return false;
	if (what === 'stop') return true;
	if (what === 'resume') return phase === 'paused';
	return jobBusy(phase) && phase !== 'paused';
}

/**
 * May the app take you away from the work area right now?
 *
 * The stop button and its shortcut hang on the top bar, and the top bar is the work
 * area's. `routes/setup/` has neither: `Stop`, `transport` and `onStop` give zero hits
 * in that whole folder. The machine chip in the top left is a plain link to it, so one
 * click on your own machine name during a job took the stop off the screen — and you
 * only find that out at the moment you need it.
 *
 * The same three phases as `jobBusy`, asked as a different question, so that whoever
 * adds a fourth way out reads one rule instead of writing a second.
 */
export function mayLeaveWorkArea(phase: JobPhase): boolean {
	return !jobBusy(phase);
}

/**
 * What a phase is called, and what it means.
 *
 * The explanation is not decoration: "in the queue" is indistinguishable from
 * "it has hung" for a user, and that difference is exactly what you are looking
 * for at that moment.
 */
export function phaseTitle(phase: JobPhase): string {
	return t(`job.phase.${phase}.title` as never);
}

export function phaseBody(phase: JobPhase): string {
	return t(`job.phase.${phase}.body` as never);
}

/**
 * The shortcuts for the two actions that are in a hurry (gap J4).
 *
 * As text, because they appear in three places — two tooltips and the
 * explanation in the Job panel — and typing the same thing three times is three
 * chances to drift. ⌘ on a Mac, Ctrl elsewhere: it says the key you actually
 * have to press.
 */
export const STOP_KEY =
	typeof navigator !== 'undefined' && /Mac|iPhone|iPad/.test(navigator.platform ?? '')
		? '⌘ + .'
		: 'Ctrl + .';
export const PAUSE_KEY = 'Pause';

/**
 * The name of a machine state, in the reader's language.
 *
 * A function and no longer a table: a table is read once at module load, and by
 * then the language may not be settled — and switching language afterwards would
 * not reach it. Everything that a user reads goes through the catalogue.
 */
export function machineStateLabel(state: MachineState): string {
	if (state === 'unknown') return t('status.machine.connectionUnknown');
	return t(`machine.state.${state}` as never);
}

/**
 * What you can do about a state, when there is something to do. A status that
 * only says something is wrong leaves you with a dead screen; this is the
 * sentence that belongs underneath it.
 */
export function machineStateHint(state: MachineState): string | undefined {
	if (state === 'offline' || state === 'unplugged' || state === 'alarm' || state === 'unknown')
		return t(`machine.hint.${state}` as never);
	return undefined;
}

/**
 * A measurement without its unit, in the reader's notation.
 *
 * `toFixed(1)` wrote an English full stop whatever the language, and this feeds the
 * head position and the mouse position in the status bar: with the app in Dutch the
 * bar read "241.2, 108.4 mm" ten pixels from a top bar saying "3,5mm". Somebody at a
 * laser reads that off the screen and types it into a machine.
 */
export function formatMm(value: number | null | undefined): string {
	if (value === null || value === undefined || Number.isNaN(value)) return '—';
	return number(value, 1);
}

/**
 * The name as the Ruida keeps it: letters and digits, capitals, eight long.
 *
 * The screen does this before the file goes out and not after, so that what you type is
 * what the panel of the machine will say. Otherwise you meet your real file name for the
 * first time on the machine, standing in front of it, with a list of eight-character
 * names that all begin the same way.
 *
 * Letters and digits and nothing else, because that is what the refusal beside it
 * promises — "a name of up to eight letters or digits". A filter that let punctuation
 * through made that sentence untrue: `---` was accepted and stood on the panel as `---`.
 * A hyphen that falls away while you are typing it is visible and one keystroke to undo.
 *
 * `ruida_upload.machine_name` does exactly this on the other side and its answer is the
 * one that counts; these two are one rule in two languages, and
 * `tests/upload-name.test.ts` runs them against each other rather than trusting the
 * resemblance. The space goes with the rest — the engine layer explains why: eight
 * characters is little enough without spending them on gaps.
 */
export function machineName(name: string): string {
	return [...(name ?? '')]
		.filter((c) => /[A-Za-z0-9]/.test(c))
		.join('')
		.toUpperCase()
		.slice(0, 8);
}

export function formatDuration(seconds: number | null | undefined): string {
	if (seconds === null || seconds === undefined || Number.isNaN(seconds)) return '—';
	const total = Math.max(0, Math.round(seconds));
	const h = Math.floor(total / 3600);
	const m = Math.floor((total % 3600) / 60);
	const s = total % 60;
	const pad = (n: number) => String(n).padStart(2, '0');
	return h > 0 ? `${h}:${pad(m)}:${pad(s)}` : `${m}:${pad(s)}`;
}

/**
 * The three quantities of a test grid, and how they are written down.
 *
 * Since decision B12 the user picks which two go on the axes; the third is fixed.
 *
 * Name and unit live here, beside the type, so the wizard that makes the grid
 * reads them from one place. Two copies of the same unit is two chances to drift.
 */
export type GridAxis = 'speed' | 'power' | 'interval';

/** The name of an axis, in the reader's language. */
export function axisLabel(axis: GridAxis): string {
	return t(`axis.${axis}` as never);
}

export const AXIS_UNIT: Record<GridAxis, string> = {
	speed: 'mm/s',
	power: '%',
	interval: 'mm'
};

/** Only a confirmed disconnection blocks a burn; unknown drivers may auto-connect. */
export function machineDisconnected(device: Device | null): boolean {
	return device?.connection?.state === 'disconnected';
}
