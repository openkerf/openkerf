<script lang="ts" module>
	/**
	 * Which row was chosen, for as long as the page is open. The panel goes away with its
	 * tab, and coming back from *Edit* to another layer than you left is a small puzzle.
	 */
	const kept = { wanted: null as string | null, followed: '', more: false, colour: '' };
</script>

<script lang="ts">
	import { onDestroy, tick, untrack } from 'svelte';
	import {
		drawnLayers,
		inkOn,
		type DesignOperation,
		type DesignStore
	} from '$lib/design.svelte';
	import type { EditController } from '$lib/edits.svelte';
	import type { LibraryStore } from '$lib/library.svelte';
	import type { Sheet } from '$lib/sheets.svelte';
	import { again, i18n, keep, t } from '$lib/i18n/index.svelte';
	import { typed } from '$lib/i18n/core';
	import { layerMenu, type Menu as MenuList } from '$lib/actions';
	import {
		LAYER_NUMBERS,
		chosenLayer,
		colourForNewWork,
		currentLayer,
		cutsBeforeEngraving,
		kindKey,
		knownSetting,
		layerLabel,
		layerOutOfOrder,
		mergeTarget,
		sameLayer,
		shapesOnlyIn,
		type LayerField,
		type LayerIdentity,
		type LayerKind
	} from '$lib/layers';
	import { screen } from '$lib/screen.svelte';
	import EmptyState from './EmptyState.svelte';
	import Icon from './Icon.svelte';
	import LayerEditor from './LayerEditor.svelte';
	import LayerRow from './LayerRow.svelte';
	import Menu from './Menu.svelte';

	/**
	 * The Layers tab: a table of what the machine will do, in the order it does it, and
	 * one edit area at the bottom for the layer that is chosen.
	 *
	 * Nothing unfolds in the list. Choosing a layer changes the edit area and moves no
	 * row, so the eye keeps its place in a list of twenty.
	 */
	let {
		design,
		edits,
		canEdit = false,
		library,
		sheet,
		onChooseMaterial,
		onSheetMaterial,
		onLayerChange,
		onPrune
	}: {
		design: DesignStore;
		edits: EditController;
		canEdit?: boolean;
		library: LibraryStore;
		/** The sheet in hand: what is being burned in. */
		sheet: Sheet | null;
		/** Opens the material library with this layer as the target of Apply. */
		onChooseMaterial?: (operationId: string) => void;
		/** Opens the window with the material and thickness of the sheet. */
		onSheetMaterial?: () => void;
		onLayerChange?: () => void | Promise<void>;
		onPrune?: () => void | Promise<void>;
	} = $props();

	// ── What there is ─────────────────────────────────────────────────────────

	let layers = $derived(drawnLayers(design.operations));
	let empties = $derived(layers.filter((op) => !op.element_ids.length));
	type Grid = { id: number; key: string; cells: DesignOperation[] };
	/**
	 * The rows, in the order they burn. A test board is one row, where its first cell is:
	 * its cells are the test and have no order of their own. `index` is the place among the
	 * layers, which is what the number, the arrow keys and the drag count in.
	 */
	let rows = $derived.by(() => {
		const all: (
			| { key: string; op: DesignOperation; index: number; grid?: undefined }
			| { key: string; grid: Grid; op?: undefined }
		)[] = [];
		const boards = new Map<number, Grid>();
		let index = 0;
		for (const op of design.operations) {
			if (!op.grid) {
				all.push({ key: op.id, op, index: index++ });
				continue;
			}
			const id = op.grid.grid_id;
			const board = boards.get(id);
			if (board) board.cells.push(op);
			else {
				const grid = { id, key: `grid:${id}`, cells: [op] };
				boards.set(id, grid);
				all.push({ key: grid.key, grid });
			}
		}
		return all;
	});
	let grids = $derived(rows.flatMap((row) => row.grid ?? []));
	let rowIds = $derived(rows.map((row) => row.key));

	/** The characters of the longest number in a column. */
	const longest = (values: (number | null)[]) =>
		Math.max(0, ...values.map((value) => (value === null ? 1 : i18n.plain(value).length)));

	/** How many cells of a board burn; the number alone when they all do. */
	function cellsOf(grid: Grid): string {
		const n = grid.cells.length;
		const on = grid.cells.filter((cell) => cell.output).length;
		if (!on) return t('panel.tag.off');
		return on < n ? t('panel.grid.someCells', { on, n }) : t('panel.grid.cells', { n });
	}

	let material = $derived(library.materials.find((m) => m.id === sheet?.material_id)?.name ?? null);
	let materialLine = $derived(
		material && sheet?.thickness_mm != null
			? t('panel.material.line', { material, thickness: `${i18n.number(sheet.thickness_mm)} mm` })
			: material
	);

	function holds(ids: string[]): 'all' | 'some' | 'none' {
		const selected = design.selectedIds;
		if (!selected.length) return 'none';
		const here = new Set(ids);
		const inside = selected.filter((id) => here.has(id)).length;
		return inside === 0 ? 'none' : inside === selected.length ? 'all' : 'some';
	}
	const shapesOf = (id: string) =>
		grids.find((g) => g.key === id)?.cells.flatMap((c) => c.element_ids) ??
		layers.find((op) => op.id === id)?.element_ids ??
		[];
	/** What the shapes of a layer are, for the kinds that do not take them all. */
	function typesIn(op: DesignOperation): string[] {
		const inside = new Set(op.element_ids);
		return design.elements.filter((e) => inside.has(e.id)).map((e) => e.type);
	}
	/** The rows the selection stands in, in burn order. */
	let selectionRows = $derived(rowIds.filter((id) => holds(shapesOf(id)) !== 'none'));

	// ── Which one is chosen ───────────────────────────────────────────────────

	let wanted = $state<string | null>(kept.wanted);
	/** The layer new work goes to. The row in hand is that one, unless a selection leads. */
	let inkForNew = $derived((design.palette?.default_color ?? '').toLowerCase());
	let current = $derived(currentLayer(layers, design.palette));
	/**
	 * While a layer is being turned into another kind its id goes out and a new one comes
	 * in, in an order nobody promises. Until the new one is in the list the edit area
	 * stays on the place in the list, or it would flash another layer for a moment.
	 */
	let converting = $state<{ id: string; index: number } | null>(null);
	let chosen = $derived.by(() => {
		if (converting && !(wanted && rowIds.includes(wanted)))
			return rowIds.includes(converting.id) ? converting.id : (rowIds[converting.index] ?? null);
		return chosenLayer(wanted, rowIds, selectionRows, current);
	});
	let chosenOp = $derived(layers.find((op) => op.id === chosen) ?? null);
	let chosenIndex = $derived(layers.findIndex((op) => op.id === chosen));
	let chosenGrid = $derived(grids.find((g) => g.key === chosen) ?? null);
	let moreOpen = $state(kept.more);
	onDestroy(() => {
		kept.wanted = chosen;
		kept.more = moreOpen;
	});

	const uid = $props.id();
	let root: HTMLElement | undefined = $state();
	let list: HTMLElement | undefined = $state();
	let area: HTMLElement | undefined = $state();

	const rowElement = (id: string) =>
		list?.querySelector<HTMLElement>(`[data-layer="${CSS.escape(id)}"]`) ?? null;

	function choose(id: string) {
		go(id);
		pressed = id;
		// Said by hand, so the selection on the bed no longer decides.
		kept.followed = design.selectedIds.join(' ');
	}
	function go(id: string) {
		commit();
		wanted = id;
		converting = null;
		question = null;
	}

	// The layer somebody chooses is the one the next drawing goes in, so its colour becomes
	// the colour for new work. Not for a selection that passes by: that only shows its layer.
	/** The layer that was chosen by hand, until the list has it and its colour is said. */
	let pressed = $state<string | null>(null);
	$effect(() => {
		const op = pressed ? layers.find((one) => one.id === pressed) : null;
		if (!op || !design.palette || !canEdit) return;
		untrack(() => {
			pressed = null;
			const colour = colourForNewWork(op, current);
			if (colour) design.newWorkIn(op.id, colour, () => edits.newWorkColor(colour, op.id));
		});
	});
	// And the other way round: a colour taken in the strip brings its layer into hand.
	$effect(() => {
		const colour = inkForNew;
		untrack(() => {
			if (!colour || colour === kept.colour) return;
			const first = !kept.colour;
			kept.colour = colour;
			if (!first && !design.selectedIds.length && !converting) wanted = current ?? wanted;
		});
	});

	/** Choose a row that may be out of sight, and bring it in. */
	async function reveal(id: string, focus = false) {
		choose(id);
		await show(id, focus);
	}
	/** The same for a selection on the bed, which chooses no layer for new work. */
	async function follow(id: string) {
		go(id);
		await show(id);
	}
	async function show(id: string, focus = false) {
		await tick();
		const row = rowElement(id);
		row?.scrollIntoView({ block: 'nearest' });
		if (focus) row?.querySelector<HTMLElement>('[data-col="name"]')?.focus({ preventScroll: true });
	}

	/** Arrow up or down on a row: the one before or after it. */
	function step(id: string, by: -1 | 1) {
		const next = rowIds[rowIds.indexOf(id) + by];
		if (next) void reveal(next, true);
	}

	/** Pressing a value: that layer, with the cursor in that field. */
	async function chooseValue(id: string, field: LayerField) {
		choose(id);
		await tick();
		const input = area?.querySelector<HTMLInputElement>(`[data-field="${field}"]`);
		input?.focus();
		input?.select();
	}

	// A new selection on the bed takes the edit area along, to the first of its layers.
	// It stays where it is when the chosen layer already holds all of it.
	let pressedOn = untrack(() => design.selectedIds.join(' '));
	$effect(() => {
		const selection = design.selectedIds.join(' ');
		const rows = selectionRows;
		untrack(() => {
			if (selection !== pressedOn) {
				// A press on the bed does not always take the cursor out of the field first.
				pressedOn = selection;
				commit();
			}
			if (selection === kept.followed) return;
			if (!selection) {
				// Nothing in hand any more, so back to where the next drawing goes.
				kept.followed = '';
				if (current) wanted = current;
				return;
			}
			// Not in a layer yet, or the layers have not caught up: ask again when they do.
			if (!rows.length) return;
			kept.followed = selection;
			if (chosen && holds(shapesOf(chosen)) === 'all') return;
			// The selection may have got its layer only now, while a number is being typed.
			// Nobody finished that number, so going there lets it go.
			draft = null;
			void follow(rows[0]);
		});
	});

	// The edit area grows for *More settings* and for a question, and the list gives way:
	// the row they are about stays in view.
	$effect(() => {
		if (!moreOpen && !asking) return;
		untrack(async () => {
			await tick();
			if (chosen) rowElement(chosen)?.scrollIntoView({ block: 'nearest' });
		});
	});

	// ── Doing something to a layer ────────────────────────────────────────────

	/**
	 * One at a time, in the order they were asked for.
	 *
	 * A number, a change of kind and a drag can be pressed faster than the server answers,
	 * and each one changes the list the next one reads. Nothing is switched off meanwhile:
	 * a field that greys while you walk through it loses the cursor.
	 */
	let queue: Promise<unknown> = Promise.resolve();
	/** What to do once the list shows it, and the layer that was changed. */
	type Done = { layer?: string; after?: () => unknown };
	function run(send: () => Promise<Done | void>) {
		const here = root?.contains(document.activeElement);
		const then = presses;
		const sent = queue.then(send).then(
			(done) => {
				if (done?.layer) unread.set(done.layer, (unread.get(done.layer) ?? 0) + 1);
				return done;
			},
			() => undefined
		);
		// The next one waits for the server's answer and not for the list: reading the
		// design may take long or never end, and a number that waits for that is not sent.
		queue = sent;
		return sent.then(async (done) => {
			if (done) {
				await onLayerChange?.();
				if (done.layer) {
					const left = (unread.get(done.layer) ?? 1) - 1;
					if (left) unread.set(done.layer, left);
					else unread.delete(done.layer);
					rebase(done.layer);
					// The engine hands an old id out again, so this is kept no longer than needed.
					await tick();
					if (!unread.size) became.clear();
				}
				await done.after?.();
			}
			if (here && then === presses) await settle();
		});
	}
	/**
	 * Layers we changed ourselves and have not read back yet. What the list says about
	 * them is old, so it cannot tell whether it is still the same layer; we just had an
	 * answer about it, so it is.
	 */
	const unread = new Map<string, number>();
	/** The id a layer had before its kind was changed, and the one it has now. */
	const became = new Map<string, string>();
	const idNow = (id: string): string => {
		const next = became.get(id);
		return next ? idNow(next) : id;
	};
	/** The id to send a change for this layer to, or null when it is no longer that layer. */
	function still(layer: LayerIdentity): string | null {
		const id = idNow(layer.id);
		return unread.has(id) || sameLayer(layer, find(id)) ? id : null;
	}
	/** Presses anywhere on the page: whoever went on to something else is left there. */
	let presses = 0;

	/**
	 * What was pressed may be gone when it has done its work: *Use* becomes a tick, the
	 * line about the order goes away, a moved row is another place in the page. The focus
	 * then falls to the page and the next Tab starts at the top. It goes to the chosen row.
	 */
	async function settle() {
		await tick();
		const at = document.activeElement;
		if (at && at !== document.body) return;
		const row = chosen ? rowElement(chosen) : null;
		row?.scrollIntoView({ block: 'nearest' });
		(
			row?.querySelector<HTMLElement>('[data-col="name"]') ??
			root?.querySelector<HTMLElement>('.add')
		)?.focus({ preventScroll: true });
	}
	const find = (id: string) => design.operations.find((op) => op.id === id);
	const identity = (op: LayerIdentity): LayerIdentity => ({
		id: op.id,
		type: op.type,
		label: op.label,
		color: op.color,
		element_ids: [...op.element_ids]
	});

	/**
	 * What is being typed, with the layer it is typed for.
	 *
	 * The list can be renewed at any moment: another window, an undo, a drag. A number
	 * lands on the layer it was typed for or nowhere, so it carries that layer along and
	 * is dropped as soon as the id no longer stands for the same one.
	 */
	type Draft = { layer: LayerIdentity; field: LayerField; text: string };
	let draft = $state<Draft | null>(null);
	/** Finished, and on their way to the server: until it has answered they are what shows. */
	let waiting = $state<Draft[]>([]);
	/** The text per field of this layer, where that is not simply what the layer has. */
	function typedFor(id: string): Partial<Record<LayerField, string>> {
		const texts: Partial<Record<LayerField, string>> = {};
		for (const { layer, field, text } of waiting) {
			if (layer.id !== id) continue;
			const value = field === 'label' ? null : typed(text);
			texts[field] = value === null ? text : i18n.plain(value);
		}
		if (draft?.layer.id === id) texts[draft.field] = draft.text;
		return texts;
	}

	/** Our own change to a layer is not a reason to drop what was typed for it. */
	function rebase(id: string) {
		const now = find(id);
		if (!now) return;
		for (const one of [draft, ...waiting])
			if (one && idNow(one.layer.id) === id) one.layer = identity(now);
	}

	function patch(id: string, fields: Record<string, unknown>, layer?: LayerIdentity) {
		return run(async () => {
			const to = layer ? still(layer) : idNow(id);
			// Another colour for the layer new work goes to is another colour for new work.
			const stays = 'color' in fields && to === current;
			if (!to || !(await edits.updateLayer(to, fields)).ok) return;
			return { layer: to, after: () => void (stays && (pressed = to)) };
		});
	}

	function type(field: LayerField, text: string) {
		if (!chosenOp) return;
		if (draft && draft.field === field && draft.layer.id === chosenOp.id) draft.text = text;
		else draft = { layer: identity(chosenOp), field, text };
	}

	function commit() {
		if (!draft) return;
		const done = draft;
		draft = null;
		const id = still(done.layer);
		const op = id && (find(id) ?? find(done.layer.id));
		if (!op) return;
		// Pressed quicker than the server answers, a step counts on from the last one.
		const before = waiting.findLast((one) => one.layer.id === op.id && one.field === done.field);
		let fields: Record<string, unknown>;
		if (done.field === 'label') {
			// A name of nothing but spaces is put back rather than sent: the server refuses
			// it, and a refusal for something the field can see is one too many.
			const label = done.text.trim();
			if (!label || label === (before?.text ?? layerLabel(op))) return;
			fields = { label };
		} else {
			// Empty or nonsense leaves it as it was.
			const { patch, now, may } = LAYER_NUMBERS[done.field];
			const value = typed(done.text);
			if (value === null || !may(value)) return;
			if (value === (before ? typed(before.text) : now(op))) return;
			fields = { [patch]: value };
		}
		waiting.push(done);
		void run(async () => {
			const to = still(done.layer);
			if (to && (await edits.updateLayer(to, fields)).ok) return { layer: to };
		}).then(() => {
			waiting = waiting.filter((one) => one !== done);
		});
	}

	// Another layer came into the edit area. When a press did that, the field was left
	// first and its number is on its way. When it did not — an undo, a removal elsewhere —
	// what was typed is let go. And the cursor leaves the field whenever the layer under it
	// changes, also with nothing typed yet: it stood there for the layer before, and the
	// next key typed 77 behind the 300 of this one. Pressing a value puts it back itself.
	let edited = untrack(() => chosen);
	$effect(() => {
		const id = chosen;
		untrack(() => {
			if (id === edited) return;
			const was = edited;
			edited = id;
			// The same layer under a new number, so what was typed for it still is.
			if (was && id && idNow(was) === id) return rebase(id);
			if (draft && draft.layer.id !== id) draft = null;
			const at = document.activeElement;
			if (at instanceof HTMLInputElement && at.type === 'text' && area?.contains(at)) at.blur();
		});
	});

	function addLayer(kind: LayerKind) {
		return run(async () => {
			const then = presses;
			const { ok, id } = await edits.addLayer(kind);
			if (!ok) return;
			if (!id) return {};
			choose(id);
			// Whoever pressed something else meanwhile is left there.
			return { layer: id, after: () => (then === presses ? show(id, true) : undefined) };
		});
	}

	/** Another kind of layer: a new id in the same place, with the shapes and the values. */
	function retype(id: string, kind: LayerKind) {
		const index = rowIds.indexOf(id);
		return run(async () => {
			const old = idNow(id);
			if (!unread.has(old) && !find(old)) return;
			converting = { id, index };
			const made = await edits.retypeLayer(old, kind);
			if (!made.ok || !made.id) {
				converting = null;
				return;
			}
			// Whoever pressed another row meanwhile stays there.
			if (converting?.id === id || wanted === id) wanted = made.id;
			if (made.id !== old) {
				// The engine may give the new one an id that another one gave up a moment ago.
				became.delete(made.id);
				became.set(old, made.id);
			}
			return { layer: made.id };
		});
	}
	$effect(() => {
		if (converting && wanted && wanted !== converting.id && rowIds.includes(wanted)) converting = null;
	});

	/** After a move the row is another place in the page, and that costs it the cursor. */
	async function keepFocus(id: string) {
		await tick();
		const row = rowElement(id);
		row?.scrollIntoView({ block: 'nearest' });
		if (document.activeElement === document.body)
			row?.querySelector<HTMLElement>('[data-col="chip"]')?.focus({ preventScroll: true });
	}

	function move(id: string, direction: 'up' | 'down') {
		return run(async () => {
			const at = document.activeElement;
			const onChip = at instanceof HTMLElement && at.dataset.col === 'chip';
			if (!(await edits.moveLayer(idNow(id), direction)).ok) return;
			return {
				after: async () => {
					sayPlace(idNow(id));
					if (onChip) await keepFocus(idNow(id));
				}
			};
		});
	}

	// ── What a screen reader is told ──────────────────────────────────────────

	/** One quiet line: where a layer went, and the warning about the order when it comes. */
	let said = $state('');
	let wrongOrder = $derived(cutsBeforeEngraving(layers));
	let wasWrong = untrack(() => wrongOrder || !layers.length);
	$effect(() => {
		const wrong = wrongOrder;
		// A design that opens with it says so on the screen: here it is news, or nothing.
		const nothing = !layers.length;
		untrack(() => {
			if (wrong && !wasWrong) said = keep(() => t('panel.order.wrong'));
			else if (!wrong && again(said).endsWith(t('panel.order.wrong'))) said = '';
			wasWrong = wrong || nothing;
		});
	});
	function sayPlace(id: string) {
		const at = layers.findIndex((op) => op.id === id);
		if (at < 0) return;
		const op = layers[at];
		const total = layers.length;
		const place = () => t('panel.said.moved', { label: layerLabel(op), n: at + 1, total });
		// The warning came with this move, and may have been put here just before: two
		// sentences, said in one go.
		const warning = () => t('panel.order.wrong');
		said =
			wrongOrder && (!wasWrong || again(said) === warning())
				? keep(() => `${place()} ${warning()}`)
				: keep(place);
		wasWrong = wrongOrder;
	}

	const sortLayers = () =>
		run(async () => {
			if ((await edits.sortLayers()).ok) return {};
		});

	/**
	 * In is a move: out of every other layer and into this one, as one step back. Ticking a
	 * layer under the right mouse button adds; a shape in two layers burns twice, and here
	 * that would come as a surprise.
	 */
	function putSelection(id: string, inside: boolean) {
		const shapes = [...design.selectedIds];
		return run(async () => {
			const layer = idNow(id);
			if (!inside) return (await edits.unassign(shapes, layer)).ok ? { layer } : undefined;
			const moved = await edits.singleLayer(shapes, { layer });
			if (!moved) return;
			const { refused } = moved;
			return {
				layer,
				after: () => {
					if (refused) edits.error = keep(() => t('panel.put.partly', { n: refused }));
				}
			};
		});
	}

	// ── The setting the library knows ─────────────────────────────────────────

	let known = $derived(
		chosenOp
			? knownSetting(chosenOp, sheet, library.activeMachine?.id ?? null, library.presets)
			: null
	);

	/** Through the apply route, so the pre-flight keeps knowing where the values came from. */
	function applyKnown(op: DesignOperation, preset: number) {
		const layer = identity(op);
		return run(async () => {
			const to = still(layer);
			if (!to) return;
			if (!(await library.applyTo(preset, to))) {
				edits.error = library.error;
				return;
			}
			void library.load();
			return { layer: to };
		});
	}

	// ── Questions ─────────────────────────────────────────────────────────────

	/** Asked in the edit area, for one layer or for all of them. */
	let question = $state<{ about: 'layer'; layer: LayerIdentity } | { about: 'all' } | null>(null);
	// Where the shapes of the layer being removed go. A layer with shapes is mostly
	// removed to tidy up after an import; then they belong in the other layer of the same
	// kind and colour, and removing alone would leave them in no layer, burning nothing.
	let into = $state<string | null>(null);
	/** The layer the question is about, for as long as it is still that layer. */
	let asked = $derived.by(() => {
		if (question?.about !== 'layer') return null;
		const now = find(question.layer.id);
		return now && sameLayer(question.layer, now) ? now : null;
	});
	/** Where they go: what was chosen, or the proposal when that layer has gone meanwhile. */
	let dropInto = $derived(
		into && into !== asked?.id && layers.some((op) => op.id === into)
			? into
			: asked && mergeTarget(asked, layers)
	);
	let asking = $derived(question?.about === 'all' ? layers.length > 0 : asked !== null);

	async function ask(op: DesignOperation | null) {
		if (op) choose(op.id);
		question = op ? { about: 'layer', layer: identity(op) } : { about: 'all' };
		into = null;
		await tick();
		area?.querySelector<HTMLElement>('.ask-actions .btn')?.focus();
	}

	/** Back to the ⋯ the question came from. */
	async function answered() {
		const from = question?.about === 'all' ? list : area;
		question = null;
		await tick();
		if (document.activeElement === document.body)
			from?.querySelector<HTMLElement>('.more')?.focus({ preventScroll: true });
	}

	function dropLayer(op: DesignOperation) {
		const layer = identity(op);
		void answered();
		return run(async () => {
			const gone = still(layer);
			if (gone && (await edits.removeLayer(gone)).ok) return {};
		});
	}

	function mergeLayer(op: DesignOperation, into: string) {
		const layer = identity(op);
		const target = find(into);
		if (!target) return;
		const there = identity(target);
		void answered();
		return run(async () => {
			const [from, to] = [still(layer), still(there)];
			if (!from || !to || !(await edits.mergeLayer(from, to)).ok) return;
			// The shapes are there now, so that is the layer to look at.
			wanted = to;
			return { layer: to };
		});
	}

	function dropAll() {
		void answered();
		return run(async () => {
			if ((await edits.removeAllLayers()).ok) return {};
		});
	}

	async function removeGrid(gridId: number) {
		const token =
			typeof localStorage === 'undefined' ? '' : (localStorage.getItem('openkerf.token') ?? '');
		await fetch(`/api/library/testgrids/${gridId}/remove-from-design`, {
			method: 'POST',
			headers: token ? { Authorization: `Bearer ${token}` } : {}
		});
		return {};
	}

	// ── Menus ─────────────────────────────────────────────────────────────────

	let menu = $state<{ label: string; list: MenuList; x: number; y: number; upward?: boolean } | null>(null);

	/** The menu of one layer: the right mouse button on its row, and ⋯ in the edit area. */
	function openLayerMenu(op: DesignOperation, x: number, y: number, upward = false) {
		const index = layers.findIndex((o) => o.id === op.id);
		menu = {
			label: t('panel.layer.moreAria', { label: layerLabel(op) }),
			x,
			y,
			upward,
			list: layerMenu(
				{
					label: layerLabel(op),
					shapeCount: op.element_ids.length,
					burns: op.output,
					visible: !design.isLayerHidden(op.id),
					first: index === 0,
					last: index === layers.length - 1,
					selection: design.selectedIds.length,
					inside: holds(op.element_ids) === 'all',
					may: canEdit
				},
				{
					selectShapes: () => design.selectMany(op.element_ids),
					putSelection: (inside) => putSelection(op.id, inside),
					toggleBurns: () => patch(op.id, { output: !op.output }),
					toggleVisible: () => design.toggleLayer(op.id),
					up: () => move(op.id, 'up'),
					down: () => move(op.id, 'down'),
					chooseMaterial: () => onChooseMaterial?.(op.id),
					remove: () => ask(op)
				}
			)
		};
	}

	function rowMenu(event: MouseEvent, op: DesignOperation) {
		event.preventDefault();
		choose(op.id);
		// From the menu key there is no pointer, and the corner of the screen is no place.
		const box = (event.currentTarget as HTMLElement).getBoundingClientRect();
		const pointed = event.clientX > 0 || event.clientY > 0;
		openLayerMenu(op, pointed ? event.clientX : box.left + 48, pointed ? event.clientY : box.bottom);
	}

	function openListMenu(button: HTMLElement) {
		const box = button.getBoundingClientRect();
		menu = {
			label: t('panel.list.title'),
			x: box.right - 240,
			y: box.bottom + 4,
			list: [
				{
					items: [
						{
							id: 'list-sort',
							label: t('panel.list.sort'),
							explain: t('panel.list.sort.explain'),
							off: layerOutOfOrder(layers) ? undefined : t('panel.list.sort.already'),
							run: sortLayers
						},
						{
							id: 'list-prune',
							label: empties.length
								? t('panel.list.pruneCount', { n: empties.length })
								: t('panel.list.prune'),
							explain: t('panel.list.prune.explain'),
							off: empties.length ? undefined : t('panel.list.prune.none'),
							run: () =>
								run(async () => {
									await onPrune?.();
									return {};
								})
						}
					]
				},
				{
					items: [
						{
							id: 'list-drop-all',
							label: t('panel.list.dropAll'),
							explain: t('explain.layerRemove'),
							off: layers.length ? undefined : t('panel.noLayers'),
							danger: true,
							run: () => ask(null)
						}
					]
				}
			]
		};
	}

	function openAddMenu(button: HTMLElement) {
		const box = button.getBoundingClientRect();
		menu = {
			label: t('panel.addLayer'),
			x: box.left,
			y: box.bottom + 4,
			list: [
				{
					items: (['cut', 'engrave', 'raster', 'dots'] as const).map((kind) => ({
						id: `add-${kind}`,
						label: t(kindKey(kind)),
						run: () => addLayer(kind)
					}))
				}
			]
		};
	}

	// ── Dragging to reorder ───────────────────────────────────────────────────
	//
	// Not the HTML5 drag API: that does not work on a touch screen, and beside a laser a
	// tablet is the usual device. Pointer events work everywhere with the same code. The
	// number is the grip; a press without movement chooses the layer like the rest of the
	// row. The arrow keys on it and *Burn earlier* / *Burn later* do the same.
	let drag = $state<{ id: string; from: number; to: number } | null>(null);
	let grabbed: { id: string; index: number; y: number } | null = null;
	/** Measured once, at the start and in the list's own coordinates: rows do not move. */
	let centres: number[] = [];
	let pointer = 0;
	let edge = 0;
	/** A drag ends in a click on the grip, and that one is not a choice. */
	let justDragged = false;

	const inList = (y: number) =>
		list ? y - list.getBoundingClientRect().top + list.scrollTop : y;

	function chipDown(event: PointerEvent, id: string, index: number) {
		if (event.button !== 0 || layers.length < 2) return;
		justDragged = false;
		(event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
		grabbed = { id, index, y: event.clientY };
	}

	function chipMove(event: PointerEvent) {
		if (!grabbed || !list) return;
		if (!drag) {
			if (Math.abs(event.clientY - grabbed.y) < 4) return;
			centres = layers.map((op) => {
				const box = rowElement(op.id)!.getBoundingClientRect();
				return inList(box.top + box.height / 2);
			});
			drag = { id: grabbed.id, from: grabbed.index, to: grabbed.index };
			edge = requestAnimationFrame(scrollAtEdge);
		}
		pointer = event.clientY;
		aim();
	}

	function aim() {
		if (!drag) return;
		const y = inList(pointer);
		let to = centres.filter((centre) => y > centre).length;
		// Landing below your own row, everything in between moves up one.
		if (to > drag.from) to -= 1;
		to = Math.min(Math.max(to, 0), centres.length - 1);
		if (to !== drag.to) drag = { ...drag, to };
	}

	/** The list scrolls along when you drag past its edge: it is longer than its box. */
	function scrollAtEdge() {
		if (!drag || !list) return;
		const box = list.getBoundingClientRect();
		const over = pointer < box.top + 44 ? pointer - box.top - 44 : Math.max(0, pointer - box.bottom + 28);
		if (over) {
			list.scrollTop += Math.max(-12, Math.min(12, over / 3));
			aim();
		}
		edge = requestAnimationFrame(scrollAtEdge);
	}

	function letGo() {
		grabbed = null;
		cancelAnimationFrame(edge);
		const done = drag;
		drag = null;
		return done;
	}

	function chipUp() {
		const done = letGo();
		if (!done) return;
		justDragged = true;
		if (done.to === done.from) return;
		void run(async () => {
			if (!(await edits.dropLayerAt(idNow(done.id), done.to)).ok) return;
			return {
				after: async () => {
					sayPlace(done.id);
					await keepFocus(done.id);
				}
			};
		});
	}

	function chipKey(event: KeyboardEvent, id: string, index: number) {
		if (event.key === 'Escape' && drag) {
			event.preventDefault();
			event.stopPropagation();
			letGo();
			justDragged = true;
			return;
		}
		if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
		event.preventDefault();
		if (event.key === 'ArrowUp' && index > 0) void move(id, 'up');
		if (event.key === 'ArrowDown' && index < layers.length - 1) void move(id, 'down');
	}

	function chooseFromChip(id: string) {
		if (justDragged) justDragged = false;
		else choose(id);
	}

	const lineAt = (id: string, index: number) => {
		if (!drag) return 'none' as const;
		if (drag.id === id) return 'held' as const;
		if (drag.to !== index) return 'none' as const;
		return index < drag.from ? ('above' as const) : ('below' as const);
	};
	onDestroy(() => cancelAnimationFrame(edge));
</script>

{#snippet add(first = false)}
	<button class="btn mini add" class:ghost={!first} aria-haspopup="menu" onclick={(e) => openAddMenu(e.currentTarget)}>
		<Icon name="plus" />
		{t('panel.addLayer')}
	</button>
{/snippet}

{#snippet firstLayer()}{@render add(true)}{/snippet}

<svelte:window onpointerdowncapture={() => (presses += 1)} />

<div
	class="layers"
	class:asking
	class:more={moreOpen}
	style:--rows={rowIds.length}
	style:--speed-chars={longest(layers.map((op) => op.speed))}
	style:--power-chars={longest(layers.map((op) => (op.power === null ? null : op.power / 10)))}
	class:narrow={screen.tablet}
	bind:this={root}
>
	<p class="said" role="status">{again(said)}</p>
	{#if !rowIds.length}
		<div class="nothing">
			<EmptyState title={t('panel.noLayers')} action={canEdit ? firstLayer : undefined} />
		</div>
	{:else}
		<div class="material">
			{#if materialLine}
				<span class="what" title={materialLine}>{materialLine}</span>
				{#if canEdit}
					<button class="link" title={t('panel.material.changeTitle')} onclick={() => onSheetMaterial?.()}
						>{t('panel.material.change')}</button
					>
				{/if}
			{:else if canEdit}
				<button class="link" onclick={() => onSheetMaterial?.()}>{t('topbar.material.choose')}</button>
			{/if}
		</div>

		{#if wrongOrder}
			<div class="order">
				<span class="warned"><Icon name="warn" /> {t('panel.order.wrong')}</span>
				{#if canEdit}
					<button class="link" onclick={sortLayers}>{t('panel.list.sort')}</button>
				{/if}
			</div>
		{/if}

		<ul class="list" aria-label={t('tabs.layers')} bind:this={list}>
			<li class="head">
				<span class="wide">{t('panel.kind.layerNoun')}</span>
				<span class="right mono">mm/s</span>
				<span class="right mono">%</span>
				{#if !screen.tablet}<span class="right mono">{'×'}</span>{/if}
				<span class="on">{canEdit ? t('panel.col.on') : ''}</span>
				{#if canEdit}
					<button
						class="btn ghost icon more"
						aria-haspopup="menu"
						aria-label={t('panel.list.title')}
						title={t('panel.list.title')}
						onclick={(e) => openListMenu(e.currentTarget)}><Icon name="more" /></button
					>
				{/if}
			</li>
			{#each rows as line (line.key)}
				{#if line.op}
					{@const { op, index } = line}
					{@const colour = design.colorFor(op.id)}
					<LayerRow
						{op}
						number={index + 1}
						{colour}
						ink={inkOn(colour)}
						chosen={chosen === op.id}
						hidden={design.isLayerHidden(op.id)}
						holds={holds(op.element_ids)}
						{canEdit}
						narrow={screen.tablet}
						drag={lineAt(op.id, index)}
						onChoose={() => chooseFromChip(op.id)}
						onValue={(field) => chooseValue(op.id, field)}
						onToggle={() => patch(op.id, { output: !op.output })}
						onMenu={(event) => rowMenu(event, op)}
						onStep={(by) => step(op.id, by)}
						onChipDown={(event) => chipDown(event, op.id, index)}
						onChipMove={chipMove}
						onChipUp={chipUp}
						onChipCancel={() => letGo()}
						onChipKey={(event) => chipKey(event, op.id, index)}
					/>
				{:else}
					{@const grid = line.grid}
					{@const mark = holds(shapesOf(grid.key))}
					<li class="gridrow" data-layer={grid.key} aria-current={chosen === grid.key ? 'true' : undefined}>
						<button
							data-col="name"
							aria-current={chosen === grid.key ? 'true' : undefined}
							onclick={() => choose(grid.key)}
							onkeydown={(e) => {
								if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
								e.preventDefault();
								step(grid.key, e.key === 'ArrowUp' ? -1 : 1);
							}}
						>
							<span class="label">{t('panel.grid.title', { id: grid.id })}</span>
							<span class="second">{cellsOf(grid)}</span>
						</button>
						{#if mark !== 'none'}
							<span class="mark" data-mark={mark}
								><Icon
									name={mark === 'all' ? 'check' : 'minus'}
									label={t(mark === 'all' ? 'panel.row.holdsAll' : 'panel.row.holdsSome')}
								/></span
							>
						{/if}
					</li>
				{/if}
			{/each}
		</ul>

		{#if canEdit}
			<div class="under">{@render add()}</div>

			<section
				class="layer-editor"
				class:tall={moreOpen && chosenOp && !asking}
				class:picking={design.selectedIds.length > 0}
				bind:this={area}
			>
				{#if asking}
					<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
					<div
						class="ask"
						role="group"
						aria-label={question?.about === 'all' ? t('panel.list.dropAll') : t('layerMenu.remove')}
						onkeydown={(e) => {
							if (e.key !== 'Escape') return;
							e.stopPropagation();
							void answered();
						}}
					>
						{#if asked}
							{@const op = asked}
							{@const elsewhere = layers.filter((o) => o.id !== op.id)}
							{@const loose = shapesOnlyIn(op, design.elements)}
							{#if op.element_ids.length && elsewhere.length}
								<p id="{uid}-ask">{t('panel.drop.askShapes', { label: layerLabel(op), n: op.element_ids.length })}</p>
								<label class="into">
									<span>{t('panel.drop.into')}</span>
									<select value={dropInto} onchange={(e) => (into = e.currentTarget.value)}>
										{#each elsewhere as other (other.id)}
											<option value={other.id}>{layerLabel(other)}</option>
										{/each}
									</select>
								</label>
							{:else}
								<p id="{uid}-ask">{t('panel.drop.ask', { label: layerLabel(op) })}</p>
								{#if loose}<p class="help">{t('panel.drop.loose', { n: loose })}</p>{/if}
							{/if}
							<div class="ask-actions">
								<button class="btn mini" aria-describedby="{uid}-ask" onclick={() => answered()}
									>{t('common.cancel')}</button
								>
								{#if op.element_ids.length && elsewhere.length}
									<button
										class="btn mini primary"
										aria-describedby="{uid}-ask"
										onclick={() => dropInto && mergeLayer(op, dropInto)}>{t('panel.drop.merge')}</button
									>
								{:else}
									<button class="btn mini danger drop" aria-describedby="{uid}-ask" onclick={() => dropLayer(op)}
										>{t('panel.drop.confirm')}</button
									>
								{/if}
							</div>
							<!-- Removing without moving is the other answer, beside the sentence
							     that says what it costs. -->
							{#if op.element_ids.length && elsewhere.length}
								<div class="only">
									{#if loose}<p class="help">{t('panel.drop.loose', { n: loose })}</p>{/if}
									<button class="btn mini danger" onclick={() => dropLayer(op)}
										>{t('panel.drop.removeAnyway')}</button
									>
								</div>
							{/if}
						{:else}
							<!-- Say what goes and what stays, before the press. -->
							<p id="{uid}-ask">{t('panel.dropAll.ask', { n: layers.length })}</p>
							<p class="help">
								{#if design.elements.length === 1}
									{t('panel.dropAll.oneShape')}
								{:else if design.elements.length}
									{t('panel.dropAll.shapes', { n: design.elements.length })}
								{:else}
									{t('panel.dropAll.noShapes')}
								{/if}
								{#if grids.length}
									{t('panel.dropAll.gridsStay')}
								{/if}
							</p>
							<div class="ask-actions">
								<button class="btn mini" aria-describedby="{uid}-ask" onclick={() => answered()}
									>{t('common.cancel')}</button
								>
								<button class="btn mini danger drop" aria-describedby="{uid}-ask" onclick={dropAll}
									>{t('panel.dropAll.confirm')}</button
								>
							</div>
						{/if}
					</div>
				{:else if chosenOp}
					{@const op = chosenOp}
					<LayerEditor
						{op}
						number={chosenIndex + 1}
						colour={design.colorFor(op.id)}
						canAirAssist={design.layerCapabilities.air_assist}
						canStepZ={design.layerCapabilities.z_step}
						selection={design.selectedIds.length}
						inside={holds(op.element_ids) === 'all'}
						{known}
						shapes={typesIn(op)}
						typed={typedFor(op.id)}
						bind:moreOpen
						onType={type}
						onCommit={commit}
						onRevert={() => (draft = null)}
						onKind={(kind) => retype(op.id, kind)}
						onPatch={(fields) => patch(op.id, fields, identity(op))}
						onPutSelection={() => putSelection(op.id, holds(op.element_ids) !== 'all')}
						onUse={() => known && applyKnown(op, known.preset.id)}
						onMenu={(button) => {
							const box = button.getBoundingClientRect();
							openLayerMenu(op, box.right - 240, box.top - 4, true);
						}}
					/>
				{:else if chosenGrid}
					{@const grid = chosenGrid}
					<div class="cells" role="group" aria-label={t('panel.grid.title', { id: grid.id })}>
						<div class="cellhead">
							<strong>{t('panel.grid.title', { id: grid.id })}</strong>
							<span>{cellsOf(grid)}</span>
						</div>
						<div class="cellgrid">
							{#each grid.cells as cell (cell.id)}
								{@const said = t('panel.grid.cellSaid', {
									row: (cell.grid?.row ?? 0) + 1,
									column: (cell.grid?.column ?? 0) + 1,
									speed: i18n.plain(cell.grid?.speed_mm_s ?? 0),
									power: i18n.plain(cell.grid?.power_percent ?? 0)
								})}
								<label title={said}>
									<input
										type="checkbox"
										aria-label={said}
										checked={cell.output}
										onchange={(e) => patch(cell.id, { output: e.currentTarget.checked })}
									/>
									<span class="mono"
										>{i18n.plain(cell.grid?.speed_mm_s ?? 0)} · {i18n.plain(cell.grid?.power_percent ?? 0)}%</span
									>
								</label>
							{/each}
						</div>
						<div class="ask-actions">
							<button class="btn mini danger" onclick={() => run(() => removeGrid(grid.id))}
								>{t('panel.grid.remove')}</button
							>
						</div>
					</div>
				{/if}
			</section>
		{/if}
	{/if}
</div>

{#if menu}
	<Menu
		menu={menu.list}
		label={menu.label}
		x={menu.x}
		y={menu.y}
		upward={menu.upward ?? false}
		onClose={() => (menu = null)}
	/>
{/if}

<style>
	/* The panel is a column of its own height: what stands above the list and the edit
	   area stay put, and only the rows scroll. */
	.layers {
		--layer-row: 44px;
		--layer-headrow: 32px;
		/* A figure of this font is 0.6 em wide. The columns of the numbers take what the
		   longest one in the list needs, so that 1234,56 does not run over the name and
		   100,5 does not touch the 30,5 beside it. */
		--speed-col: calc(0.6 * var(--text-sm) * max(4, var(--speed-chars)) + 10px);
		--power-col: calc(0.6 * var(--text-sm) * max(3, var(--power-chars)) + 10px);
		/* number, name, speed, power, passes, switch, and the narrow column under the ⋯
		   where a tick says the selection is here. */
		--layer-cols: 36px minmax(0, 1fr) var(--speed-col) var(--power-col) 26px 44px 24px;
		/* How many rows stay in view whatever the edit area holds. */
		--show: 8;
		display: flex;
		flex-direction: column;
		height: 100%;
	}
	.layers.narrow {
		--layer-headrow: 44px;
		--layer-cols: 36px minmax(0, 1fr) var(--speed-col) var(--power-col) 50px 24px;
		--show: 5;
	}
	/* A question and *More settings* may take their half of the panel: what they are about
	   has to be in view with them. */
	.layers.asking,
	.layers.more {
		--show: 3;
	}
	.layers :global(.layer-chip) {
		display: grid;
		place-items: center;
		width: 26px;
		height: 26px;
		border-radius: var(--radius-field);
		font-size: var(--text-xs);
		font-weight: 500;
		line-height: 1;
	}
	.nothing {
		padding: var(--space-4);
	}
	.said {
		position: absolute;
		width: 1px;
		height: 1px;
		margin: 0;
		overflow: hidden;
		clip-path: inset(50%);
	}
	.material,
	.order {
		flex: none;
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-3);
		min-height: 44px;
		padding-inline: var(--space-4);
		border-bottom: 1px solid var(--line);
	}
	.material:empty {
		display: none;
	}
	.what {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.link {
		flex: none;
		font-size: var(--text-xs);
		font-weight: 500;
	}
	.order {
		min-height: max(36px, var(--target-min));
		background: var(--warn-tint);
		font-size: var(--text-xs);
	}
	.warned {
		display: flex;
		align-items: center;
		gap: var(--space-1h);
		min-width: 0;
	}
	.warned :global(svg) {
		color: var(--warn);
	}

	.list {
		flex: 0 1000 auto;
		min-height: calc(var(--layer-headrow) + min(var(--rows), var(--show)) * var(--layer-row));
		margin: 0;
		padding: 0;
		overflow-y: auto;
		overscroll-behavior: contain;
		list-style: none;
		scroll-padding-top: var(--layer-headrow);
	}
	.head {
		position: sticky;
		top: 0;
		z-index: 3;
		display: grid;
		grid-template-columns: var(--layer-cols);
		align-items: center;
		height: var(--layer-headrow);
		padding-inline: var(--space-4) var(--space-2);
		border-bottom: 1px solid var(--line);
		background: var(--surface-1);
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.head > .wide {
		grid-column: 2;
	}
	.head > .right {
		text-align: right;
	}
	.head > .right.mono {
		padding-inline-end: var(--space-1);
	}
	/* Over the middle of the switch, clear of the ⋯ beside it. */
	.head > .on {
		justify-self: end;
		inline-size: max(34px, var(--target-min));
		text-align: center;
	}
	/* The dots stand over the ticks in the last column. Under a finger the button is wider
	   than that column, so it lies over the head instead of in it. */
	.head > .more {
		position: absolute;
		--wide: max(24px, var(--target-min));
		inset-inline-end: max(0px, var(--space-2) + 12px - var(--wide) / 2);
		top: 50%;
		width: var(--wide);
		/* A finger's width does not fit around that middle; what is over goes to the left. */
		padding-inline: max(0px, var(--wide) - 2 * (var(--space-2) + 12px)) 0;
		transform: translateY(-50%);
		color: var(--text-2);
	}

	.gridrow {
		position: relative;
		display: grid;
		grid-template-columns: var(--layer-cols);
		align-items: center;
		height: var(--layer-row);
		padding-inline: var(--space-4) var(--space-2);
		border-bottom: 1px solid var(--line);
	}
	.gridrow:not([aria-current]):hover {
		background: var(--hover);
	}
	.gridrow[aria-current] {
		background: var(--accent-tint);
	}
	.gridrow > button {
		grid-column: 2 / -2;
		display: grid;
		align-content: center;
		height: 100%;
		line-height: 1.3;
		text-align: left;
	}
	.gridrow > button::after {
		content: '';
		position: absolute;
		inset: 0;
	}
	.gridrow > button:focus-visible {
		outline: none;
	}
	.gridrow > button:focus-visible::after {
		outline: 2px solid var(--accent);
		outline-offset: -2px;
		border-radius: var(--radius-field);
	}
	.gridrow .label {
		font-weight: 500;
	}
	.gridrow .second {
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.gridrow .mark {
		grid-column: -2 / -1;
		justify-self: center;
		color: var(--accent);
	}

	.under {
		flex: none;
		padding: var(--space-1) var(--space-2);
		/* Its line falls on the one under the last row, and stands there as well when the
		   list goes on underneath. */
		position: relative;
		margin-top: -1px;
		border-top: 1px solid var(--line);
	}
	.layers.narrow .under {
		padding-block: 0;
	}
	.add {
		gap: var(--space-1h);
		color: var(--accent);
	}
	.add.ghost {
		padding-inline: var(--space-2);
	}

	/* At the bottom, at most half the panel, and as tall for one layer as for the next:
	   an edit area that grows and shrinks moves the list above it. */
	.layer-editor {
		--full: 220px;
		flex: 0 1 auto;
		min-height: 120px;
		max-height: 50%;
		margin-top: auto;
		padding: var(--space-3) var(--space-4) var(--space-4);
		overflow-y: auto;
		overscroll-behavior: contain;
		border-top: 1px solid var(--line);
	}
	.layer-editor > :global(*) {
		min-height: var(--full);
		align-content: start;
	}
	.layer-editor.picking {
		--full: 264px;
	}
	.layer-editor.tall {
		height: 50%;
	}
	.layers.narrow .layer-editor {
		--full: 278px;
		/* The fold at the bottom is a finger tall and has its own air. */
		padding-block: var(--space-1) 0;
	}
	.layers.narrow .layer-editor.picking {
		--full: 330px;
	}
	.layers.narrow .ask {
		padding-block-start: var(--space-2);
	}

	.ask {
		display: grid;
		gap: var(--space-3);
	}
	.ask p {
		margin: 0;
	}
	.into {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		font-size: var(--text-xs);
	}
	.into select {
		flex: 1;
		min-width: 0;
	}
	.only {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: flex-end;
		gap: var(--space-2);
		padding-top: var(--space-3);
		border-top: 1px solid var(--line);
	}
	.only p {
		flex: 1 1 14em;
	}

	.cells {
		display: grid;
		gap: var(--space-3);
	}
	.cellhead {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		gap: var(--space-2);
	}
	.cellhead strong {
		font-weight: 600;
	}
	.cellhead span {
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	.cellgrid {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(92px, 1fr));
		gap: var(--space-1) var(--space-2);
	}
	/* Too low for a list and an edit area that each scroll on their own: everything takes
	   the height it needs and the panel scrolls, as every other tab does. */
	@media (max-width: 720px), (max-height: 700px) {
		.layers {
			height: auto;
			min-height: 100%;
		}
		.list,
		.layer-editor,
		.layer-editor.tall {
			flex: none;
			height: auto;
			min-height: 0;
			max-height: none;
			overflow: visible;
		}
	}

	.cellgrid label {
		display: flex;
		align-items: center;
		gap: var(--space-1h);
		min-height: max(24px, var(--target-min));
		font-size: var(--text-xs);
		white-space: nowrap;
	}
</style>
