/**
 * Which page the panel shows instead of its tab, and the picture that page has on the bed.
 *
 * The picture is what an edit *would* make. It lives here and nowhere else: not in the
 * design, not in undo, not in the estimate. Closing the page, in whatever way, ends it.
 */
import { untrack } from 'svelte';

export type PageId =
	| 'corners'
	| 'offset'
	| 'stencil'
	| 'text'
	| 'material'
	| 'sheet'
	| 'notifications';

/** A shape as the edit would leave it. `id` is the shape it replaces, `null` one beside it. */
export type PictureShape = { id: string | null; path: string; x_mm: number; y_mm: number };

export type Preview = {
	shapes: PictureShape[];
	/** Shapes the edit leaves alone, each with its reason as a refusal carries one. */
	left_out?: {
		id: string;
		reason: string;
		code: string | null;
		values?: Record<string, unknown>;
	}[];
	/** The layer a new text goes in; without an `id` that layer is still to be made. */
	layer?: { id: string | null; type: string } | null;
	[more: string]: unknown;
};

/** What somebody typed for a new text; it stays until the text is placed. */
export type TextValues = {
	text: string;
	font: string;
	fontName: string;
	size: string;
	spacing: string;
	align: string;
	/** What a new text is for; without it the text would go in whatever layer is in hand. */
	burn: 'engrave' | 'cut';
};
export const NEW_TEXT: TextValues = {
	text: '',
	font: '',
	fontName: '',
	size: '10',
	spacing: '1',
	align: 'start',
	burn: 'engrave'
};

/** After the last change, before the question goes out: a held step button is one question. */
export const REST_MS = 120;

export class PanelPages {
	open = $state<PageId | null>(null);
	preview = $state.raw<Preview | null>(null);
	/** Why there is no picture: the refusal the edit itself would give. */
	refusal = $state<string | null>(null);
	/** A question is waiting or under way, so what is shown may be of the value before. */
	working = $state(false);

	/** What was filled in stays for the next time the page opens, as it did in the windows. */
	corners = $state<{ style: 'round' | 'chamfer'; size: string }>({ style: 'round', size: '3' });
	offset = $state({ distance: '2' });
	stencil = $state({ bridge: '3', per: '2' });
	/** The new text, and per text on the bed what was changed and what it was changed from. */
	newText = $state<TextValues>({ ...NEW_TEXT });
	edited = $state<Record<string, { source: string; values: TextValues }>>({});

	/** The edit itself is under way: see `hold`. */
	#held = false;
	#about: string | null = null;
	#round = 0;
	#timer: ReturnType<typeof setTimeout> | null = null;
	#call: AbortController | null = null;

	show(id: PageId) {
		this.drop();
		this.open = id;
	}

	/** Never applies. */
	close() {
		this.drop();
		this.open = null;
	}

	/** The picture goes, and the answer that may still be on its way does not bring it back. */
	drop() {
		this.#stop();
		this.preview = null;
		this.refusal = null;
		this.working = false;
		this.#held = false;
	}

	/**
	 * The edit itself goes out: the picture stays until the shape is there, and nothing more
	 * is asked. The design changes under the page then, and each change asked for a picture
	 * nobody would see; with fifty ellipses that held the server for 8 s, Apply behind it.
	 */
	hold() {
		this.#stop();
		this.#held = true;
		this.working = true;
	}

	/** The edit did not go through, and said nothing about why. */
	release() {
		this.#held = false;
		this.working = false;
	}

	/** The edit itself was refused: no picture, and the reason where the value is. */
	refuse(why: string) {
		this.drop();
		this.refusal = why;
	}

	/**
	 * Ask for a picture, once the value has been still for a moment.
	 *
	 * The picture that is there stays until the new one comes, so that it does not blink with
	 * every step. Only the answer to the newest question counts, however late an older one
	 * comes in. An error it throws is the refusal, word for word.
	 */
	ask(run: (signal: AbortSignal) => Promise<Preview | null>) {
		this.#stop();
		const round = this.#round;
		this.working = true;
		this.#timer = setTimeout(async () => {
			const call = (this.#call = new AbortController());
			let preview: Preview | null = null;
			let refusal: string | null = null;
			try {
				preview = await run(call.signal);
			} catch (e) {
				refusal = e instanceof Error ? e.message : String(e);
			}
			if (round !== this.#round) return;
			this.preview = preview;
			this.refusal = refusal;
			this.working = false;
		}, REST_MS);
	}

	/**
	 * What a page calls whenever a value, the selection or the design changes. `about` says
	 * which shapes the picture is of: with other shapes the old one goes at once, because it
	 * would lie on a shape it is not about. Without `run` there is nothing to show.
	 */
	follow(about: string, run: ((signal: AbortSignal) => Promise<Preview | null>) | null) {
		if (this.#held) return;
		untrack(() => {
			if (!run || about !== this.#about) this.drop();
			this.#about = about;
			if (run) this.ask(run);
		});
	}

	#stop() {
		this.#round += 1;
		if (this.#timer) clearTimeout(this.#timer);
		this.#call?.abort();
		this.#timer = this.#call = null;
	}
}
