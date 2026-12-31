/**
 * A tablet along: the access code out of the QR code, and the window that shows it.
 *
 * The computer OpenKerf runs on shows a QR code with its address and the code behind the
 * `#` (`access.py`). A browser never sends that part, so the code is in no log; here it is
 * kept, and taken out of the address bar.
 */

import { apiError } from './i18n/core.ts';

export const CODE_KEY = 'openkerf.token';

/** The code in `#code=…`, or null. */
export function codeIn(hash: string): string | null {
	return new URLSearchParams(hash.replace(/^#/, '')).get('code')?.trim() || null;
}

/** Keep the code this page was opened with. True when there was one. */
export function takeCode(): boolean {
	const code = codeIn(location.hash);
	if (!code) return false;
	try {
		localStorage.setItem(CODE_KEY, code);
	} catch {
		// A browser that keeps nothing: the field on the Burn tab is still there.
	}
	history.replaceState(history.state, '', location.pathname + location.search);
	return true;
}

/** What `GET /api/access` answers. */
export type Access = {
	/** A tablet can come in now. */
	open: boolean;
	/** The switch is on; `open` may still be false, without a network. */
	wanted: boolean;
	/** Started for the whole network from the command line: nothing to switch here. */
	fixed: boolean;
	/** Another program has our port on the network. */
	taken: boolean;
	url: string | null;
	code: string | null;
	/** The QR code, a row of 0 and 1 per line. */
	qr: string[] | null;
};

/** The dark squares as one path, a run per row, with the quiet border of four around it. */
export function qrPath(rows: string[]): string {
	return rows
		.flatMap((row, y) =>
			[...row.matchAll(/1+/g)].map((run) => `M${run.index + 4} ${y + 4}h${run[0].length}v1h-${run[0].length}z`)
		)
		.join('');
}

/** Ask or change it; an error is a sentence for the reader. */
export async function access(path = '', init?: { method: string; body?: object }): Promise<Access> {
	const response = await fetch(`/api/access${path}`, {
		method: init?.method ?? 'GET',
		headers: init?.body ? { 'Content-Type': 'application/json' } : undefined,
		body: init?.body ? JSON.stringify(init.body) : undefined
	});
	if (response.ok) return response.json();
	const said = await response.json().catch(() => ({}));
	throw new Error(apiError(response, String(said.detail ?? '')));
}
