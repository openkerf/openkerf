/**
 * Which work this page is showing, in the server's own words (`Document.work` in
 * `openkerf_api/document.py`).
 *
 * It comes with every read of the design and with every step of a series, and every button
 * that sends the work to the machine, or the head around it, sends it back: when something
 * else is on the bed by then, because of a second browser or a change that has not reached
 * this screen, the server refuses and nothing moves. It is a word to hand back and to
 * compare, never to read.
 */
import { apiErrorCode } from './i18n/core.ts';

class Shown {
	work = $state<string | null>(null);
	/** Reads the bed again; the page fills it in. */
	onChanged: (() => void) | null = null;

	see(work: unknown) {
		if (typeof work === 'string') this.work = work;
	}

	/** What a button sends along. Never nothing: that would mean "whatever is there". */
	get meant(): string {
		return this.work ?? 'nothing seen yet';
	}

	/** Whether this is that refusal; then the screen shows what is there now. */
	refused(response: Response): boolean {
		if (apiErrorCode(response) !== 'job.workChanged') return false;
		this.onChanged?.();
		return true;
	}
}

export const shown = new Shown();
