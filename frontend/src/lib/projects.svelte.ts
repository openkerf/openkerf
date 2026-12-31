/**
 * The projects, which one is open, and whether it is saved.
 *
 * One store for every surface: the name and the state in the top bar, the menu behind
 * them, the keyboard, and the windows for opening, naming and previous versions. Each of
 * them reads this and none of them keeps a copy of the rule. *When* something is saved is
 * the API's decision (`openkerf_api/keeper.py`); here it is only shown.
 */
import { apiError, apiErrorCode, apiErrorValues, keep, t, translateCode } from './i18n/core.ts';

export type ProjectEntry = {
	name: string;
	saved_at: string;
	bytes: number;
	current: boolean;
	/** Has no name of its own; `shownName` says the word in the reader's language. */
	untitled: boolean;
	/** Nothing on any sheet; its versions may still hold a drawing. */
	empty?: boolean;
	/** Whether the file carries a picture: one from before they existed does not. */
	picture: boolean;
};
export type Keeping = {
	/** `saved` only when the file on the disk holds the latest change. */
	state: 'saving' | 'saved' | 'failed';
	reason: string | null;
	code: string | null;
};
/** `name` is `null` while there is nothing to keep; `saved_at` while there is no file. */
export type CurrentProject = {
	name: string | null;
	saved_at: string | null;
	untitled: boolean;
	/** What brings back the drawing of an emptied project without a name, just left. */
	emptied?: string | null;
	/** Goes up when other work comes on the bed. */
	bed?: number;
	keeping: Keeping;
};
export type Version = { id: string; saved_at: string; bytes: number };

export const MAX_NAME = 60;

/** What a file name cannot hold on some system, and what nobody can see. */
const REFUSED =
	// eslint-disable-next-line no-control-regex
	/[/\\:*?"<>|\u0000-\u001f\u007f-\u009f\u200e\u200f\u2028-\u202e\u2066-\u2069\ufeff]|\p{Surrogate}/gu;
/** Windows keeps these for itself, with or without something behind a dot. */
const RESERVED = /^(con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³]) *(\..*)?$/i;

/** The same rule as `openkerf_api/projects.py:clean_name`, held to it by a test. */
export function cleanName(raw: string): string {
	const kept = (raw ?? '')
		.normalize('NFC')
		.replace(REFUSED, '')
		.replace(/^[. ]+/, '')
		.trim();
	return Array.from(kept).slice(0, MAX_NAME).join('').replace(/[. ]+$/, '');
}

/** The signs in it that a file name cannot hold, each once; the unseen ones go unsaid. */
export function refusedSigns(raw: string): string {
	return [...new Set(raw.match(/[/\\:*?"<>|]/g) ?? [])].join(' ');
}

/** What may stand in the field while somebody types: a space at the end is a beginning. */
export function typedName(raw: string): string {
	const kept = (raw ?? '').replace(REFUSED, '').replace(/^[. ]+/, '');
	return Array.from(kept).slice(0, MAX_NAME).join('');
}

export function reservedName(name: string): boolean {
	return RESERVED.test(name);
}

/** "Kastje" and "kastje" are one file on a Mac, and one name to a person. */
export function sameName(a: string, b: string): boolean {
	const folded = (name: string) => name.normalize('NFC').toLowerCase().normalize('NFC');
	return folded(a) === folded(b);
}

/** The name as it is read: a project without one is called that in the reader's words. */
export function shownName(project: { name: string | null; untitled: boolean } | null): string {
	const word = t('topbar.project.untitled');
	if (!project?.name) return word;
	return project.untitled ? project.name.replace(/^Untitled/, word) : project.name;
}

function token(): string {
	return typeof localStorage === 'undefined' ? '' : (localStorage.getItem('openkerf.token') ?? '');
}
function headers(json = false): Record<string, string> {
	const h: Record<string, string> = {};
	if (json) h['Content-Type'] = 'application/json';
	const t = token();
	if (t) h['X-OpenKerf-Token'] = t;
	return h;
}

async function describe(response: Response): Promise<string> {
	try {
		const body = await response.json();
		if (typeof body.detail === 'string') return apiError(response, body.detail);
		return apiError(response, null);
	} catch {
		return apiError(response, null);
	}
}

const at = (name: string) => `/api/projects/${encodeURIComponent(name)}`;

export class ProjectsStore {
	list = $state<ProjectEntry[]>([]);
	/** Whether the list has been read; before that "no projects yet" would be a guess. */
	loaded = $state(false);
	/** The last time it was asked for it did not come. */
	unread = $state(false);
	current = $state<CurrentProject | null>(null);
	busy = $state(false);
	error = $state<string | null>(null);
	/**
	 * An order that puts other work on the bed was refused, because the latest change
	 * cannot be saved. The page asks what to do: `again` is the same order once more, for
	 * when saving works again, and `anyway` goes on without that change.
	 */
	blocked = $state<{ again: () => Promise<unknown>; anyway: () => Promise<unknown> } | null>(null);
	/** *Save* did what it was asked, a moment ago: shown, because "Saved" was there already. */
	confirmed = $state(false);
	#confirming: ReturnType<typeof setTimeout> | undefined;
	/** The project went back to the version of this moment. Said until it is put away. */
	wentBack = $state<string | null>(null);
	/** The bed that is on the screen, and the one that line is about. Read by no effect. */
	#bed = 0;
	#backAt = 0;
	/** Other work is on the bed now: the page reads everything again. */
	onReplaced: (() => Promise<void>) | null = null;

	/** Called with everything that carries `project`: the design and the live status. */
	follow(snapshot: { project?: CurrentProject | null } | null | undefined) {
		if (!snapshot || !('project' in snapshot)) return;
		const project = snapshot.project ?? null;
		this.current = project;
		// A second browser can put other work here too, and the line is not about that.
		this.#bed = project?.bed ?? 0;
		if (this.#bed > this.#backAt) this.wentBack = null;
	}

	get shown(): string {
		return shownName(this.current);
	}
	get failed(): boolean {
		return this.current?.keeping?.state === 'failed';
	}
	/** Why saving fails, in the reader's language. */
	get trouble(): string | null {
		const keeping = this.current?.keeping;
		if (keeping?.state !== 'failed') return null;
		return translateCode(keeping.code, keeping.reason);
	}

	async load() {
		const response = await fetch('/api/projects').catch(() => null);
		this.unread = !response?.ok;
		if (response?.ok) {
			this.list = await response.json();
			this.loaded = true;
		}
	}

	private async run(
		path: string,
		init: RequestInit = {},
		/** Called instead of showing the sentence, when the latest change cannot be saved. */
		refused?: (change: string) => void
	): Promise<Response | null> {
		this.busy = true;
		this.error = null;
		try {
			let response: Response;
			try {
				response = await fetch(path, { method: 'POST', headers: headers(), ...init });
			} catch {
				// The connection dropped mid-request — no `Response` at all, so
				// `describe` has nothing to read. The same sentence the rest of the
				// app shows for a server that cannot be reached.
				this.error = keep(() => t('transport.noServer'));
				return null;
			}
			if (!response.ok) {
				if (apiErrorCode(response) === 'project.notSaved' && refused)
					refused(String(apiErrorValues(response)?.change ?? 1));
				else this.error = await describe(response);
				return null;
			}
			await this.load();
			return response;
		} finally {
			this.busy = false;
		}
	}

	/** An order that puts other work on the bed. `done` runs when it is there. */
	private async replace(path: string, init: RequestInit = {}, done?: () => void): Promise<boolean> {
		const go = async (to: string, refused?: (change: string) => void): Promise<boolean> => {
			if (!(await this.run(to, init, refused))) return false;
			this.wentBack = null;
			await this.onReplaced?.();
			done?.();
			return true;
		};
		const again = (): Promise<boolean> =>
			go(path, asked);
		// The change that was asked about, and no other: with a newer one, drawn on another
		// screen meanwhile, the question comes back.
		const asked = (change: string) =>
			(this.blocked = {
				again,
				anyway: () => go(`${path}?discard=${encodeURIComponent(change)}`, asked)
			});
		return again();
	}

	/**
	 * Write the latest change now, and keep this state as a version.
	 *
	 * When that fails the reason stands above the bed already, and nothing is asked: a save
	 * that fails throws nothing away.
	 */
	async save(): Promise<boolean> {
		const response = await this.run('/api/project/save', {}, () => {});
		if (!response) return false;
		this.current = await response.json();
		this.confirmed = true;
		clearTimeout(this.#confirming);
		this.#confirming = setTimeout(() => (this.confirmed = false), 2000);
		return true;
	}

	/** This name for work without one, or a copy under it of work that has one. */
	async saveAs(name: string): Promise<ProjectEntry | null> {
		const response = await this.run(at(name));
		if (!response) return null;
		const entry = (await response.json()) as ProjectEntry;
		this.current = {
			name: entry.name,
			saved_at: entry.saved_at,
			untitled: entry.untitled,
			keeping: { state: 'saved', reason: null, code: null }
		};
		return entry;
	}

	/** The name in the top bar, changed there. */
	async callIt(name: string): Promise<boolean> {
		if (!this.current?.name) return (await this.saveAs(name)) !== null;
		if (!(await this.rename(this.current.name, name))) return false;
		this.current = { ...this.current, name, untitled: false };
		return true;
	}

	async fresh(): Promise<boolean> {
		return this.replace('/api/project/new');
	}

	async open(name: string): Promise<boolean> {
		return this.replace(`${at(name)}/open`);
	}

	/** A file from this computer as a project of its own. */
	async bring(file: File): Promise<boolean> {
		const body = new FormData();
		body.append('file', file);
		return this.replace('/api/project/open', { body });
	}

	async rename(from: string, to: string): Promise<boolean> {
		return (
			(await this.run(`${at(from)}/rename`, {
				headers: headers(true),
				body: JSON.stringify({ name: to })
			})) !== null
		);
	}

	/** Hands back the name of the copy. */
	async duplicate(name: string): Promise<string | null> {
		const response = await this.run(`${at(name)}/duplicate`);
		return response ? ((await response.json()) as ProjectEntry).name : null;
	}

	/** Out of the list; hands back what undoes it. */
	async remove(name: string): Promise<string | null> {
		const wasOpen = this.current?.name === name;
		const response = await this.run(at(name), { method: 'DELETE' });
		if (!response) return null;
		if (wasOpen) await this.onReplaced?.();
		return (await response.json()).undo as string;
	}

	async undoRemove(undo: string): Promise<boolean> {
		const response = await this.run(`/api/project/removed/${undo}`);
		if (!response) return false;
		// The one that was open is open again.
		if (((await response.json()) as ProjectEntry).current) await this.onReplaced?.();
		return true;
	}

	/** The drawing of the emptied project comes back on the bed; what is there now is saved. */
	async putBack(): Promise<void> {
		const emptied = this.current?.emptied;
		if (!emptied || this.busy) return;
		const response = await this.run(`/api/project/removed/${emptied}`);
		if (!response) return;
		const entry = (await response.json()) as ProjectEntry;
		if (entry.current) await this.onReplaced?.();
		else await this.open(entry.name);
	}
	/** Not wanted: gone for good, and the line with it. */
	async throwAway(): Promise<void> {
		const emptied = this.current?.emptied;
		if (!emptied || this.busy) return;
		await this.removeForGood(emptied);
		if (this.current?.emptied === emptied) this.current = { ...this.current, emptied: null };
	}

	/** The window that could undo it closes. */
	async removeForGood(undo: string): Promise<void> {
		await fetch(`/api/project/removed/${undo}`, { method: 'DELETE', headers: headers() }).catch(
			() => null
		);
	}

	async versions(name: string): Promise<Version[] | null> {
		const response = await this.run(`${at(name)}/versions`, { method: 'GET' });
		return response ? await response.json() : null;
	}

	async goBack(name: string, version: Version): Promise<boolean> {
		return this.replace(
			`${at(name)}/versions/${version.id}/restore`,
			{},
			() => {
				this.#backAt = this.#bed;
				this.wentBack = version.saved_at;
			}
		);
	}

	async copyVersion(name: string, version: string): Promise<boolean> {
		return this.replace(`${at(name)}/versions/${version}/copy`);
	}

	/** Why this name cannot be given to the project called `mine`, or nothing. */
	refusal(name: string, mine: string | null = this.current?.name ?? null): string | undefined {
		const clean = cleanName(name);
		if (clean === '') return t('reason.needsProjectName');
		if (reservedName(clean)) return t('reason.nameReserved');
		const other = this.list.find((e) => e.name !== mine && sameName(e.name, clean));
		return other ? t('reason.nameTaken', { name: other.name }) : undefined;
	}

	/** "Kastje 2", "Kastje 3": a name for a copy that no project has. */
	freeName(name: string): string {
		const base = name.replace(/ \d{1,3}$/, '');
		for (let n = 2; ; n += 1) {
			const next = `${Array.from(base).slice(0, MAX_NAME - 5).join('')} ${n}`;
			if (!this.list.some((e) => sameName(e.name, next))) return next;
		}
	}
}

/** The address of a project's picture; it changes with every save, so it is never stale. */
export function pictureOf(name: string, saved: string, version?: string): string {
	const from = version ? `${at(name)}/versions/${version}` : at(name);
	return `${from}/preview.svg?at=${encodeURIComponent(saved)}`;
}

// No singleton is constructed here — the same reason `LibraryStore` in
// `library.svelte.ts` is not either: a `$state` field only compiles inside Svelte's own
// pipeline, so a module-scope `new ProjectsStore()` would run at plain import time and
// crash the moment a test (or anything else run through plain Node) imports this file
// for `cleanName` alone. `+page.svelte` builds the one instance, the way it builds
// `LibraryStore`, and hands it down.
