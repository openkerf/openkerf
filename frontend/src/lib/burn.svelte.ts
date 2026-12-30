/**
 * The burn screen: the job, large, for whoever stands beside the laser.
 *
 * It follows the job in the heartbeat and keeps the last one after it has gone, because
 * the moment a job ends is the moment somebody looks. What it draws is the plan the job
 * was made of (`/api/job/burning`) and not the drawing: with a zero point, a tile or a
 * series those two are not the same.
 */
import { currentJob, isFinished, progressFromEstimate, type Device, type Job, type JobEnded } from './api';
import type { CutPathAnswer } from './cutpath';

/** `over`: it is gone and nobody said how. Never read as done. */
export type Outcome = 'done' | 'stopped' | 'failed' | 'over';

export class BurnScreen {
	open = $state(false);
	/** The job on the screen: the running one, or the last thing heard of it. */
	job = $state.raw<Job | null>(null);
	outcome = $state<Outcome | null>(null);
	ended = $state.raw<JobEnded | null>(null);
	path = $state.raw<CutPathAnswer | null>(null);
	loading = $state(false);
	/** When the figures in `job` came in, to count on between two heartbeats. */
	heard = $state(0);

	#burn: string | null = null;
	#device: string | null = null;
	#under = false;
	#before: number | null = null;
	#lost = false;
	#stop = false;
	#gone = 0;

	/**
	 * One heartbeat. `beside`: this screen stands beside the laser (a tablet), so a job
	 * that begins opens it. At a desk the button in the Burn tab does.
	 */
	follow(device: Device | null, burn: string | null, connected: boolean, beside: boolean) {
		// Without a server the figures are the last ones we had, and they stay.
		if (!connected || !device) return;
		if (device.path !== this.#device) {
			// Another machine on the screen: Stop is about that one now, so this goes.
			this.#device = device.path;
			if (this.#under) this.open = false;
			this.#under = false;
		}
		const seen = currentJob(device);
		const ended = device.spooler.ended ?? null;
		// Without a burn it is a job that burns nothing: the engine queues head moves too.
		if (burn && seen && !isFinished(seen)) {
			if (!this.#under || burn !== this.#burn) {
				this.#under = true;
				this.#lost = this.#stop = false;
				this.outcome = null;
				this.ended = null;
				if (beside) this.open = true;
				this.#load(burn);
			}
			this.job = seen;
			this.heard = Date.now();
			this.#before = ended?.finished ?? null;
			return;
		}
		if (!this.#under) return;
		// A line that is gone says nothing about the job: wait for it (`gridRun.status`).
		const line = device.connection?.state;
		if (line === 'disconnected' || line === 'connecting') {
			this.#lost = true;
			return;
		}
		this.#under = false;
		this.#gone = Date.now();
		if (ended && ended.finished !== this.#before) {
			this.outcome = ended.phase;
			this.ended = ended;
		} else if (this.#stop) {
			this.outcome = 'stopped';
		} else {
			// Another server process, or we were not there: what became of it, nobody knows.
			const there = burn === this.#burn && !this.#lost;
			this.outcome = there && this.#wasThrough() ? 'done' : 'over';
		}
	}

	/** Stop was pressed and taken. The engine's queue lets go of a job without a reason. */
	stopped() {
		this.#stop = true;
		// The heartbeat without the job can be here before the answer to the button.
		const just = Date.now() - this.#gone < 5000;
		if (just && (this.outcome === 'done' || this.outcome === 'over')) this.outcome = 'stopped';
	}

	/**
	 * Was the job near its end when it went?
	 *
	 * Neither side says that a job was finished: a Ruida goes idle, also when somebody
	 * stops it at its own panel, and the engine's queue is empty. Before 80% of the
	 * estimate it is not called done.
	 */
	#wasThrough(): boolean {
		const job = this.job;
		if (!job) return false;
		if (!progressFromEstimate(job)) return (job.progress ?? 0) >= 0.95;
		const since = Math.min(3, (Date.now() - this.heard) / 1000);
		return (job.elapsed_seconds ?? 0) + since >= 0.8 * (job.estimate_seconds ?? Infinity);
	}

	async #load(burn: string | null) {
		this.#burn = burn;
		this.path = null;
		if (!burn) return;
		this.loading = true;
		try {
			const answer = await fetch('/api/job/burning');
			if (!answer.ok) return;
			const path = (await answer.json()) as CutPathAnswer & { id?: string };
			// A next job may have started while this one was on its way.
			if (this.#burn === burn && path.id === burn) this.path = path;
		} catch {
			// No picture; the figures and the buttons do not need one.
		} finally {
			if (this.#burn === burn) this.loading = false;
		}
	}
}

export const burnScreen = new BurnScreen();
