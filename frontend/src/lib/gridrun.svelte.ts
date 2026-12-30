/**
 * The test grid that is on its way through the machine.
 *
 * A test grid is four steps, and the second one, burning, is not in its own window: there
 * is one way to start a job, the check on the Burn tab. This remembers which grid went
 * there, so that the Burn tab opens with the check for it and, when it has burned, leads
 * back to step 3.
 */
import { currentJob, gotThrough, isFinished, jobBusy, jobPhase, progressFromEstimate, type Device, type Job } from './api';

/**
 * The name a grid has on screen: "#4 (7X4M QB2K)", its number here and its name on the wood.
 *
 * Halved as `boardcode.human` does it (api/openkerf_api/boardcode.py), because it is
 * compared by eye with a board in the hand.
 */
export function gridName(id: number | null, uid?: string | null): string {
	return uid?.length === 8 ? `#${id} (${uid.slice(0, 4)} ${uid.slice(4)})` : `#${id}`;
}

/** Work on the bed that is not the grid and burns along with it. */
export type OtherWork = {
	shapes: number;
	/** The layers that can be switched off without touching the grid. */
	layers: string[];
};

/** This long without a job in the status, and a job that short is over already. */
const SHORT_JOB_MS = 4000;

class GridRun {
	id = $state<number | null>(null);
	name = $state('');
	/** The page keeps this up to date with the drawing. */
	others = $state<OtherWork>({ shapes: 0, layers: [] });
	/** The layers that were switched off to burn only the grid. */
	leftOut = $state<string[]>([]);
	/** Switches these layers on or off; the page fills it in. */
	onSwitch: ((layers: string[], on: boolean) => Promise<string[]>) | null = null;
	phase = $state<'check' | 'burning' | 'burned'>('check');
	/** The check still has to be opened for it. */
	asked = $state(false);
	/** Opens the window at the half that reads a burned grid; the page fills it in. */
	onRead: ((id: number) => void) | null = null;

	#since = 0;
	#seen = false;
	/** The job as it was last reported, and when. */
	#last: Job | null = null;
	#heard = 0;
	#onBed = false;

	/** From the window: go through the check for this grid. */
	check(id: number, name = gridName(id)) {
		this.id = id;
		this.name = name;
		this.phase = 'check';
		this.asked = true;
		this.#onBed = false;
	}

	/** The job on the bed has been sent; with a grid on its way that is this grid. */
	started() {
		if (this.id === null) return;
		this.phase = 'burning';
		this.asked = false;
		this.#since = Date.now();
		this.#seen = false;
		this.#last = null;
	}

	/** Only the grid burns; `putBack` is the way back. */
	async leaveOut() {
		const done = await this.onSwitch?.(this.others.layers, false);
		if (done) this.leftOut = [...new Set([...this.leftOut, ...done])];
		// The drawing changed, so the check is about something else now: open it again.
		this.asked = true;
	}
	async putBack() {
		const done = (await this.onSwitch?.(this.leftOut, true)) ?? [];
		this.leftOut = this.leftOut.filter((id) => !done.includes(id));
		this.asked = this.phase === 'check';
	}

	/** Stop was pressed: it did not burn, so it is not something to photograph. */
	stopped() {
		if (this.phase === 'burning') this.phase = 'check';
	}

	clear() {
		this.id = null;
		this.phase = 'check';
		this.asked = false;
	}

	/** To step 3, with this grid open. */
	read() {
		const id = this.id;
		this.clear();
		if (id !== null) this.onRead?.(id);
	}

	/**
	 * Every status: is it through?
	 *
	 * A line that is gone says nothing about the job, so then this waits. A job that broke
	 * off or was stopped (`spooler.ended`, from after the start) goes back to the check.
	 */
	status(device: Device | null, connected: boolean) {
		if (this.phase !== 'burning' || !connected || !device) return;
		const line = device.connection?.state;
		if (line === 'disconnected' || line === 'connecting') return;
		const job = currentJob(device);
		if (!isFinished(job) && jobBusy(jobPhase(device, job, false))) {
			this.#seen = true;
			this.#last = job;
			this.#heard = Date.now();
			return;
		}
		if (!this.#seen && Date.now() - this.#since < SHORT_JOB_MS) return;
		const ended = device.spooler.ended;
		const mine = ended?.finished != null && ended.finished * 1000 >= this.#since - 1000;
		// Stopped at the laser itself: gone long before its time. Of a job this tab lost
		// sight of for a while, nobody here knows that.
		const silent = (Date.now() - this.#heard) / 1000;
		const early =
			this.#last && progressFromEstimate(this.#last) && silent < 10 && !gotThrough(this.#last, silent);
		this.phase = mine || early ? 'check' : 'burned';
	}

	/**
	 * The grids that are on the bed now: one that was taken off is no longer on its way.
	 * Only after it has been seen there, because the drawing is read again a moment later
	 * than the button that led here can be pressed.
	 */
	onBed(ids: number[]) {
		if (this.id === null) return;
		if (ids.includes(this.id)) this.#onBed = true;
		else if (this.#onBed && this.phase === 'check') this.clear();
	}
}

type Shape = { id: string; group_id: string | null };
type Layer = {
	id: string;
	output: boolean;
	element_ids: string[];
	grid?: { grid_id: number } | null;
};

/** The squares of a grid, with the caption, the border and the code: one group. */
export function gridShapes<T extends Shape>(id: number, elements: T[], operations: Layer[]): T[] {
	const squares = new Set(
		operations.flatMap((op) => (op.grid?.grid_id === id ? op.element_ids : []))
	);
	const groups = new Set(
		elements.flatMap((one) => (squares.has(one.id) && one.group_id ? [one.group_id] : []))
	);
	return elements.filter(
		(one) => squares.has(one.id) || (one.group_id !== null && groups.has(one.group_id))
	);
}

/** What is on the bed besides this grid, and burns. */
export function otherWork(id: number | null, elements: Shape[], operations: Layer[]): OtherWork {
	if (id === null) return { shapes: 0, layers: [] };
	const mine = new Set(gridShapes(id, elements, operations).map((one) => one.id));
	const own = (one: string) => mine.has(one);
	const shapes = new Set<string>();
	const layers: string[] = [];
	for (const op of operations) {
		if (!op.output) continue;
		const others = op.element_ids.filter((one) => !own(one));
		for (const one of others) shapes.add(one);
		// The captions of all grids are in one layer: that one cannot go off.
		if (others.length && others.length === op.element_ids.length) layers.push(op.id);
	}
	return { shapes: shapes.size, layers };
}

export const gridRun = new GridRun();
