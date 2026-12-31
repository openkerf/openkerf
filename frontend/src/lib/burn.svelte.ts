/**
 * The burn screen: the job, large, for whoever stands beside the laser.
 *
 * It follows the job in the heartbeat and keeps the last one after it has gone, because
 * the moment a job ends is the moment somebody looks. What it draws is the plan the job
 * was made of (`/api/job/burning`) and not the drawing: with a zero point, a tile or a
 * series those two are not the same.
 */
import {
	currentJob,
	gotThrough,
	isFinished,
	jobFigures,
	type Device,
	type Job,
	type JobEnded,
	type JobPhase
} from './api';
import { burnedAt, planSeconds, stepPath, type CutPathAnswer } from './cutpath';
import { apiError } from './i18n/core.ts';
import { keep, t } from './i18n/index.svelte';

/** A setting of the job that nobody has judged yet (`outcome.py`). */
export type Ask = {
	id: string;
	label: string;
	type: string;
	speed_mm_s: number;
	power_percent: number;
	passes: number;
	interval_mm: number | null;
	material_name: string | null;
	thickness_mm: number;
};
export type Burning = CutPathAnswer & { id?: string; asks?: Ask[]; /** The drawing it was made from (`Document.work`). */ work?: string };

/** `over`: it is gone and nobody said how. Never read as done. */
export type Outcome = 'done' | 'stopped' | 'failed' | 'over';

/** What a tab remembers of its last job, to go on with after a reload. */
type Kept = {
	burn: string;
	device: string;
	job: Job;
	heard: number;
	before: number | null;
	outcome: Outcome | null;
	ended: JobEnded | null;
	seen: boolean;
	answered: string[];
	/** The line was gone for a while, or Stop was pressed: then it did not just get through. */
	lost: boolean;
	stop: boolean;
};
const KEPT = 'openkerf.burn';

function recall(): Kept | null {
	try {
		return JSON.parse(sessionStorage.getItem(KEPT) ?? 'null') as Kept | null;
	} catch {
		return null;
	}
}

export class BurnScreen {
	open = $state(false);
	/** The job on the screen: the running one, or the last thing heard of it. */
	job = $state.raw<Job | null>(null);
	outcome = $state<Outcome | null>(null);
	ended = $state.raw<JobEnded | null>(null);
	path = $state.raw<Burning | null>(null);
	loading = $state(false);
	/** Somebody has seen how the last job ended: on this screen, or by closing the line. */
	seen = $state(false);
	/** What the server still has to ask about this burn: the other screen may have answered. */
	#left = $state.raw<string[] | null>(null);
	#answered = $state.raw<string[]>([]);
	/** The settings to ask about, one at a time, once the job is done. */
	asks = $derived(
		this.outcome === 'done'
			? (this.path?.asks ?? []).filter(
					(ask) => !this.#answered.includes(ask.id) && (this.#left?.includes(ask.id) ?? true)
				)
			: []
	);
	/** What came of the last answer, while there is nothing more to ask. */
	verdict = $state.raw<{ good: boolean; ask: Ask } | null>(null);
	answering = $state(false);
	trouble = $state<string | null>(null);
	/** How the last job ended is still to be told, or how it came out still to be asked. */
	news = $derived(this.outcome !== null && !this.open && (!this.seen || this.asks.length > 0));
	/** When the figures in `job` came in, to count on between two heartbeats. */
	heard = $state(0);

	#burn: string | null = null;
	#device: string | null = null;
	#under = false;
	#before: number | null = null;
	#lost = false;
	#stop = false;
	#gone = 0;
	/** What this tab knew before it was loaded again. */
	#was: Kept | null = recall();

	/** For this tab: a reload took the question away while nobody had answered it. */
	#keep() {
		if (!this.#burn || !this.#device || !this.job) return;
		const now: Kept = {
			burn: this.#burn,
			device: this.#device,
			job: $state.snapshot(this.job) as Job,
			heard: this.heard,
			before: this.#before,
			outcome: this.outcome,
			ended: this.ended,
			seen: this.seen,
			answered: this.#answered,
			lost: this.#lost,
			stop: this.#stop
		};
		try {
			sessionStorage.setItem(KEPT, JSON.stringify(now));
		} catch {
			// Without storage it is as it was: a reload forgets.
		}
	}

	/** Take up what the page knew before it was loaded again, if that burn is still the last. */
	#resume(was: Kept, device: string | null, burn: string | null) {
		if (was.burn !== burn || was.device !== device) return;
		this.#burn = burn;
		this.job = was.job;
		this.heard = was.heard;
		this.#before = was.before;
		this.#answered = was.answered;
		this.outcome = was.outcome;
		this.ended = was.ended;
		this.seen = was.seen;
		this.#lost = was.lost;
		this.#stop = was.stop;
		this.#under = was.outcome === null;
		void this.#load(burn);
	}

	/**
	 * One heartbeat. `beside`: this screen stands beside the laser (a tablet), so a job
	 * that begins opens it. At a desk the button in the Burn tab does.
	 */
	follow(
		device: Device | null,
		burn: string | null,
		connected: boolean,
		beside: boolean,
		left: string[] | null = null
	) {
		// Without a server the figures are the last ones we had, and they stay.
		if (!connected || !device) return;
		if (device.path !== this.#device) {
			// Another machine on the screen: Stop is about that one now, so this goes.
			this.#device = device.path;
			if (this.#under) this.open = false;
			this.#under = false;
		}
		// A move of the head is a job of its own and has nothing to ask: then what we knew holds.
		if (left && burn && burn === this.path?.id) this.#left = left;
		const seen = currentJob(device);
		const ended = device.spooler.ended ?? null;
		// Without a burn it is a job that burns nothing: the engine queues head moves too.
		if (burn && seen && !isFinished(seen)) {
			if (!this.#under || burn !== this.#burn) {
				this.#under = true;
				this.#lost = this.#stop = false;
				this.outcome = null;
				this.ended = null;
				this.seen = false;
				this.verdict = this.trouble = this.#left = null;
				this.#answered = [];
				if (beside) this.open = true;
				this.#load(burn);
			}
			this.job = seen;
			this.heard = Date.now();
			this.#before = ended?.finished ?? null;
			this.#was = null;
			this.#keep();
			return;
		}
		if (this.#was) {
			const was = this.#was;
			this.#was = null;
			this.#resume(was, device.path, burn);
		}
		if (!this.#under) return;
		// A line that is gone says nothing about the job: wait for it (`gridRun.status`).
		const line = device.connection?.state;
		if (line === 'disconnected' || line === 'connecting') {
			this.#lost = true;
			this.#keep();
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
			this.outcome = there && this.job && gotThrough(this.job, (Date.now() - this.heard) / 1000) ? 'done' : 'over';
		}
		this.#keep();
	}

	/** Away from this screen. Whoever closes it after the end has seen the end. */
	close() {
		this.open = false;
		this.verdict = null;
		if (this.outcome !== null) this.seen = true;
		this.#keep();
	}

	/** The line above the bed is closed, and the questions on it with it. */
	dismiss() {
		this.close();
		this.#answered = [...this.#answered, ...this.asks.map((ask) => ask.id)];
		this.#keep();
	}

	/** "Well" goes into the library as tested; "not well" keeps nothing. True when it is kept. */
	async answer(ask: Ask, good: boolean): Promise<boolean> {
		if (this.answering) return false;
		this.answering = true;
		this.trouble = null;
		const burn = this.path?.id;
		try {
			const token = localStorage.getItem('openkerf.token') ?? '';
			const response = await fetch('/api/job/burning/outcome', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					...(token ? { Authorization: `Bearer ${token}` } : {})
				},
				body: JSON.stringify({ burn, layer: ask.id, good })
			});
			const body = await response.json().catch(() => null);
			if (burn !== this.path?.id) return response.ok && good;
			if (!response.ok) {
				const detail = typeof body?.detail === 'string' ? body.detail : null;
				this.trouble = apiError(response, detail ?? (() => t('burn.ask.failed')));
				// The other screen was first: gone here too, without saying what came of it.
				if (response.headers.get('X-OpenKerf-Error') === 'outcome.answered')
					this.#answered = [...this.#answered, ask.id];
				return false;
			}
			this.#answered = [...this.#answered, ask.id];
			this.verdict = { good, ask };
			this.seen = false;
			return good;
		} catch {
			this.trouble = keep(() => t('burn.ask.failed'));
			return false;
		} finally {
			this.answering = false;
		}
	}

	/** Stop was pressed and taken. The engine's queue lets go of a job without a reason. */
	stopped() {
		this.#stop = true;
		// The heartbeat without the job can be here before the answer to the button.
		const just = Date.now() - this.#gone < 5000;
		if (just && (this.outcome === 'done' || this.outcome === 'over')) this.outcome = 'stopped';
		this.#keep();
	}

	async #load(burn: string | null) {
		this.#burn = burn;
		this.path = null;
		if (!burn) return;
		this.loading = true;
		try {
			const answer = await fetch('/api/job/burning');
			if (!answer.ok) return;
			const path = (await answer.json()) as Burning;
			// A next job may have started while this one was on its way.
			if (this.#burn === burn && path.id === burn) this.path = path;
		} catch {
			// No picture; the figures and the buttons do not need one.
		} finally {
			if (this.#burn === burn) this.loading = false;
		}
	}
}

/**
 * What of the job is burned by now, for every place that draws it: the burn screen and the
 * bed. Call it while a component is made; `live` is hearing from the machine.
 */
export function burnedSoFar(get: () => { burn: BurnScreen; phase: JobPhase; live: boolean }) {
	const steps = $derived(get().burn.path?.steps ?? []);
	const fragments = $derived(steps.map((step) => (step.k === 'move' ? '' : stepPath(step))));
	const goes = $derived(get().live && get().phase === 'burning' && get().burn.outcome === null);
	// Two heartbeats are two seconds apart; in between the clock runs on by itself.
	let now = $state(Date.now());
	$effect(() => {
		if (!goes) return;
		const timer = setInterval(() => (now = Date.now()), 500);
		return () => clearInterval(timer);
	});
	const seconds = $derived.by(() => {
		const { burn, phase } = get();
		if (burn.outcome === 'done') return Infinity;
		if (!burn.job) return 0;
		const { estimated } = jobFigures(burn.job, phase);
		const since = goes ? (now - burn.heard) / 1000 : 0;
		return planSeconds(
			{ ...burn.job, estimated },
			burn.path?.seconds ?? 0,
			Math.min(3, Math.max(0, since))
		);
	});
	const burned = $derived(burnedAt(steps, fragments, seconds));
	return {
		get steps() {
			return steps;
		},
		get fragments() {
			return fragments;
		},
		get burned() {
			return burned;
		}
	};
}

export const burnScreen = new BurnScreen();
