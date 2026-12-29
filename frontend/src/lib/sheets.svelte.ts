/**
 * Sheets: more than one piece of material in one project.
 *
 * Every sheet is a document of its own in the engine. Switching saves the current
 * one and loads the other, so after a switch the design has to be fetched again —
 * which is why every action here reports back through `onSwitched`.
 */

import { apiError, noAnswer, t } from './i18n/core.ts';

export type Sheet = {
	id: string;
	name: string;
	width_mm: number;
	height_mm: number;
	/** What is being burned in. Empty is allowed: an offcut of unknown provenance
	 *  does not need an invented name. */
	material_id: number | null;
	thickness_mm: number | null;
	active: boolean;
	/**
	 * What a plate larger than the bed costs in room.
	 *
	 * The engine layer has validated these three all along (`sheets.py`), and refused
	 * with sentences like "Make the overlap at least 12 mm" — while no screen had a
	 * field for any of them. They are in the settings of the sheet now, beside the size they
	 * belong to.
	 */
	tiling?: {
		enabled: boolean;
		margin_mm: number;
		overlap_mm: number;
		marker_size_mm: number;
	};
};

export class SheetStore {
	sheets = $state<Sheet[]>([]);
	busy = $state(false);
	error = $state<string | null>(null);

	#token: () => string;

	constructor(token: () => string) {
		this.#token = token;
	}

	get active(): Sheet | null {
		return this.sheets.find((s) => s.active) ?? null;
	}

	async load() {
		try {
			const response = await fetch('/api/sheets');
			if (response.ok) this.sheets = (await response.json()).sheets;
		} catch {
			/* without sheets the app falls back to the bed */
		}
	}

	/** How many are under way, and the last of them. */
	#waiting = 0;
	#last: Promise<unknown> = Promise.resolve();

	/**
	 * One after another. A field saves when it is left, so a press on another sheet comes
	 * while that is still on its way: it used to be lost on a tab that was off, and now it
	 * waits its turn.
	 */
	#send(path: string, method = 'POST', body?: unknown): Promise<boolean> {
		// What waited behind another leaves the refusal of that one to be read.
		if (this.#waiting === 0) this.error = null;
		this.#waiting += 1;
		this.busy = true;
		const mine = this.#last.then(() => this.#ask(path, method, body));
		this.#last = mine;
		return mine;
	}

	/** When everything asked so far has been answered. */
	async settled() {
		while (this.#waiting > 0) await this.#last;
	}

	async #ask(path: string, method: string, body?: unknown) {
		try {
			const token = this.#token();
			const response = await fetch(path, {
				method,
				headers: {
					'Content-Type': 'application/json',
					...(token ? { Authorization: `Bearer ${token}` } : {})
				},
				body: body === undefined ? undefined : JSON.stringify(body)
			});
			if (!response.ok) {
				this.error = apiError(response, (await response.json().catch(() => null))?.detail);
				return false;
			}
			this.sheets = (await response.json()).sheets;
			return true;
		} catch (e) {
			this.error = noAnswer(e);
			return false;
		} finally {
			this.#waiting -= 1;
			this.busy = this.#waiting > 0;
		}
	}

	add(fields: Record<string, unknown> = {}) {
		return this.#send('/api/sheets', 'POST', fields);
	}

	activate(id: string) {
		return this.#send(`/api/sheets/${encodeURIComponent(id)}/activate`);
	}

	update(id: string, fields: Record<string, unknown>) {
		return this.#send(`/api/sheets/${encodeURIComponent(id)}`, 'PATCH', fields);
	}

	remove(id: string) {
		return this.#send(`/api/sheets/${encodeURIComponent(id)}`, 'DELETE');
	}

	move(ids: string[], to: string) {
		return this.#send(`/api/sheets/${encodeURIComponent(to)}/move`, 'POST', { ids });
	}
}
