<script lang="ts">
	import {
		DEFAULT_BRIDGES,
		bridgeSummary,
		burnVerdict,
		drawnLayers,
		elementName,
		selectionName,
		layerNamed,
		madeHere,
		elementCuts,
		nameShowsWholeText,
		inkOn,
		type DesignStore
	} from '$lib/design.svelte';
	import type { EditController } from '$lib/edits.svelte';
	import NumberField from './NumberField.svelte';
	import ArrangeIcon from './ArrangeIcon.svelte';
	import Icon from './Icon.svelte';
	import Notice from './Notice.svelte';
	import EmptyState from './EmptyState.svelte';
	import { i18n, t, type MessageKey } from '$lib/i18n/index.svelte';
	import { layerLabel } from '$lib/layers';
	import { screen } from '$lib/screen.svelte';
	import { bridgesRefusal, lockRefusal } from '$lib/actions';
	import { placeholders, resolve } from '$lib/series';
	import type { SeriesStore } from '$lib/series.svelte';
	import { untrack } from 'svelte';

	const imageLabels: Record<string, MessageKey> = {
		contrast: 'ux.image.effect.contrast',
		gamma: 'ux.image.effect.gamma',
		auto_contrast: 'ux.image.effect.autoContrast',
		unsharp_mask: 'ux.image.effect.unsharpMask',
		edge_enhance: 'ux.image.effect.edgeEnhance',
		halftone: 'ux.image.effect.halftone',
		dither: 'ux.image.effect.dither',
		tone: 'ux.image.effect.tone',
		crop: 'ux.image.effect.crop',
	};
	const imageParameterLabels: Record<string, MessageKey> = {
		contrast: 'ux.image.parameter.contrast',
		brightness: 'ux.image.parameter.brightness',
		factor: 'ux.image.parameter.factor',
		cutoff: 'ux.image.parameter.cutoff',
		percent: 'ux.image.parameter.percent',
		radius: 'ux.image.parameter.radius',
		threshold: 'ux.image.parameter.threshold',
		sample: 'ux.image.parameter.sample',
		angle: 'ux.image.parameter.angle',
		oversample: 'ux.image.parameter.oversample',
	};

	let {
		design,
		edits,
		canEdit = false,
		onRotate,
		onUnlock,
		onArrange,
		cornerNote = null,
		tidyNote = null,
		onImage,
		onImageDpi,
		box = null,
		onSetPosition,
		onSetSize,
		image = null,
		onImageSet,
		onImageClear,
		onBridges,
		onBridgesOff,
		bridgeNote = null,
		bridgeRevision = 0,
		bed = null,
		series = null
	}: {
		design: DesignStore;
		edits: EditController;
		canEdit?: boolean;
		onRotate?: (angleDeg: number) => void;
		/** Unlock the selection — the one verb a lock may not refuse. */
		onUnlock?: () => void;
		/** Only for "put everything on the bed" now: since v4 the rest of the arranging
		 *  lives in the action bar and the context menu. */
		onArrange?: (action: string) => void;
		/** What the last corner operation has to report (skipped corners). In a fixed
		 *  place in the panel, not in a browser popup. */
		cornerNote?: string | null;
		/** What the last tidy-up action has to report. */
		tidyNote?: string | null;
		onImage?: (adjustment: string) => void;
		onImageDpi?: (dpi: number) => void;
		/** Live measures while dragging; falls back on the selection itself. */
		box?: { x: number; y: number; width: number; height: number } | null;
		onSetPosition?: (x: number, y: number) => void;
		onSetSize?: (width: number, height: number) => void;
		/** What is switched on for the chosen image; comes from the API. */
		image?: {
			dpi: number | null;
			dither_types: string[];
			adjustments: {
				name: string;
				label: string;
				enabled: boolean;
				ranges: Record<string, number[]>;
				values: Record<string, string | number | boolean>;
			}[];
		} | null;
		onImageSet?: (
			name: string,
			enabled: boolean,
			values: Record<string, unknown> | null
		) => void;
		onImageClear?: () => void;
		/** Bridges (tabs) on the selection: the count, the length, or both. */
		onBridges?: (fields: { count?: number; length_mm?: number }) => void;
		onBridgesOff?: () => void;
		/** What the last bridge action has to report: how many shapes got them, or why not.
		 *  Beside the field and not at the top of the panel — that is 700 px away. */
		bridgeNote?: string | null;
		/** Bumped when a bridge write was refused, so the fields go back to the shape. */
		bridgeRevision?: number;
		/** Bed size in mm, to see whether something falls outside. */
		bed?: { width: number; height: number } | null;
		/**
		 * The list a series burns from, so that the text quoted below can also be read
		 * back as what it is going to engrave. Optional: without it this panel is exactly
		 * what it was.
		 */
		series?: SeriesStore | null;
	} = $props();

	let elements = $derived(design.elements);
	let selected = $derived(design.selected);
	let size = $derived(design.selectedSize);

	// What lies off the bed does not burn and is hard to grab. Better to report it with
	// a way out than to let the user discover something is missing.
	let strays = $derived.by(() => {
		const perMm = design.design?.units_per_mm;
		if (!bed || !perMm) return [];
		return design.elements.filter((element) => {
			if (!element.bounds) return false;
			const [x0, y0, x1, y1] = element.bounds.map((v) => v / perMm);
			return x0 < -0.5 || y0 < -0.5 || x1 > bed.width + 0.5 || y1 > bed.height + 0.5;
		});
	});
	// While dragging the canvas layer shows a preview frame; those measures belong here
	// as well then, otherwise panel and canvas drift apart.
	let live = $derived(box ?? size);

	// Keeping the ratio. Without this a logo deforms as soon as you type one measure,
	// and you only notice once it is burned.
	let linked = $state(true);

	/**
	 * A size or a position the app would not take, as one sentence.
	 *
	 * A field that keeps a refused number is the panel telling a lie about the shape:
	 * measured, typing 0 in W left "0" standing while the canvas label under the same
	 * rectangle read 120.0 x 80.0 mm, with no request, no notice and no sentence. So a
	 * refusal puts the shape's own measure back and says why, beside the field and in
	 * the colour this app refuses in.
	 */
	let sizeNote = $state<string | null>(null);
	$effect(() => {
		// Any real measure takes the refusal away again: another selection, a drag, or a
		// number that was accepted. A refused write changes none of these, so the sentence
		// stays until something true happens.
		void live?.width;
		void live?.height;
		void live?.x;
		void live?.y;
		void selectedIds;
		sizeNote = null;
	});

	/**
	 * X and Y take any number, so the only thing they can refuse is not-a-number.
	 *
	 * That is deliberately silent where W and H say a sentence: "a width has to be more
	 * than 0 mm" is a rule about the shape, and there is no such rule to state about an
	 * empty box — a browser hands `<input type=number>` an empty string for anything it
	 * cannot read, and the honest answer to nothing typed is the shape's own position
	 * back. What both halves of the grid do share is the part that mattered: no field
	 * keeps a number the shape does not have.
	 */
	function commitPosition(axis: 'x' | 'y', raw: string) {
		if (!live) return;
		const value = raw.trim() === '' ? Number.NaN : Number(raw.replace(',', '.'));
		if (!Number.isFinite(value)) {
			sizeFields[axis] = live[axis].toFixed(1);
			return;
		}
		onSetPosition?.(axis === 'x' ? value : live.x, axis === 'y' ? value : live.y);
	}

	function commitSize(axis: 'width' | 'height', raw: string) {
		const value = Number(raw.replace(',', '.'));
		if (!live) return;
		if (!Number.isFinite(value) || value <= 0) {
			sizeFields[axis] = live[axis].toFixed(1);
			sizeNote = t(axis === 'width' ? 'panel.size.widthPositive' : 'panel.size.heightPositive');
			return;
		}
		sizeNote = null;
		if (linked && live.width > 0 && live.height > 0) {
			const factor = value / (axis === 'width' ? live.width : live.height);
			onSetSize?.(live.width * factor, live.height * factor);
			return;
		}
		onSetSize?.(
			axis === 'width' ? value : live.width,
			axis === 'height' ? value : live.height
		);
	}

	/**
	 * The four measures as typed, so a half-typed "1." does not jump away.
	 *
	 * They follow the shape and not the typing: whenever the selection moves, is dragged
	 * or is resized, the boxes show what is really on the bed again. A refusal does not
	 * change the shape and so does not run this — `commitSize` and `commitPosition` put
	 * the shape's own measure back themselves.
	 */
	let sizeFields = $state({ width: '', height: '', x: '', y: '' });
	$effect(() => {
		const now = live;
		if (!now) return;
		sizeFields = {
			width: now.width.toFixed(1),
			height: now.height.toFixed(1),
			x: now.x.toFixed(1),
			y: now.y.toFixed(1)
		};
	});
	let chosen = $derived(design.selectedElements);

	/** The layers the selection is in, with their colour and burn number. */
	let inLayers = $derived.by(() => {
		const ids = new Set(chosen.flatMap((e) => e.operation_ids ?? []));
		const gewoon = drawnLayers(design.operations);
		return gewoon
			.map((op, index) => ({ ...op, number: index + 1 }))
			.filter((op) => ids.has(op.id));
	});
	/**
	 * Does what you are holding burn? (P11)
	 *
	 * Through `burnVerdict`, the same decision the drawing in the Job tab makes about
	 * every shape on the bed — so the chip here and the sentence there cannot say two
	 * different things about one shape. `layerOff` only when *none* of the selection
	 * burns: a selection half of which is in a live layer is not "does not burn".
	 */
	let burns = $derived.by(() => {
		if (!chosen.length) return 'burns';
		const verdicts = chosen.map((element) =>
			burnVerdict(element.operation_ids, design.operations)
		);
		if (verdicts.every((v) => v === 'layerOff')) return 'layerOff';
		if (verdicts.every((v) => v === 'noLayer')) return 'noLayer';
		return verdicts.every((v) => v !== 'burns') ? 'layerOff' : 'burns';
	});
	let selectedIds = $derived(design.selectedIds);

	// -------------------------------------------------------------- the state
	//
	// Rotating and mirroring were blind actions until now: you could click but not see
	// where you were, so every click stacked on the previous one and the only way back
	// was undo. The engine *knows* the pose — it keeps it in every node's matrix — so it
	// is now in the snapshot and the panel shows it. That makes every action a value
	// rather than a step: typing the same number gives the same picture, however many
	// times you have clicked.

	/**
	 * The bridges on the selection.
	 *
	 * A value you set and read back, so it belongs in the panel (the placement rule). The
	 * one-click default sits in the right-click menu; this is where you say how many and
	 * how long.
	 */
	/** Is everything selected locked? Then the panel says so and offers the way out. */
	let lockedHere = $derived(
		chosen.length > 0 && chosen.every((element) => element.locked)
	);

	/**
	 * Why W/H/X/Y and the angle cannot be typed into.
	 *
	 * They used to carry `disabled={!canEdit}` and nothing else, while the bridges
	 * checkbox eight rows below was already off with "This shape is locked". So a locked
	 * shape took 50 in W, answered with a red toast, and left the 50 standing over a
	 * shape of 60.0 mm. One verb, one reason: `lockRefusal` in `$lib/actions` says it for
	 * the menu row and for the field alike.
	 */
	let sizeOff = $derived(
		!canEdit
			? t('reason.needsToken')
			: lockRefusal({
					count: chosen.length,
					lockedCount: chosen.filter((element) => element.locked).length
				})
	);

	/**
	 * What the selected text engraves for the burn that is now on the bed.
	 *
	 * The line above quotes the template, and that is right — `{name}` is the value that
	 * is stored on the shape, and a value belongs in this panel. It is also not enough:
	 * somebody looking at a tag wants to know *which* name the machine is about to put on
	 * it. This is the one line that says so, and it is the single thing this whole feature
	 * has to be trusted about.
	 *
	 * Two sources, and their order is the point. `check().uses[].renders` is the engine's
	 * own substitution for the row the bed is showing — the very call the burn makes — so
	 * wherever there is an answer that answer wins, `{date}` and an absolute row included.
	 * `resolve()` is our own arithmetic over the rows and covers the run the server has
	 * not been asked about yet: a text edited a moment ago, whose new placeholder is not
	 * in the last sum. A run neither can fill is left standing, because standing is
	 * exactly what the engine engraves there.
	 *
	 * Null when there is nothing to add: no list attached, or a text without a
	 * placeholder in it. Repeating the quote a line lower would teach the reader that
	 * this line says nothing, and then it says nothing on the day it matters.
	 */
	let readsNow = $derived.by(() => {
		const template = selected?.text?.text;
		const sum = series?.state;
		if (!template || !sum?.attached) return null;
		const holders = placeholders(template);
		if (!holders.length) return null;
		const engine = new Map(sum.uses.map((use) => [use.placeholder, use.renders]));
		// Walked with a cursor rather than replaced run by run: a text holding the same
		// placeholder twice would otherwise have the second pass replace what the first
		// one had already put there.
		let out = '';
		let cursor = 0;
		for (const holder of holders) {
			const at = template.indexOf(holder.text, cursor);
			if (at < 0) continue;
			out += template.slice(cursor, at);
			out +=
				engine.get(holder.text) ??
				resolve(holder.text, sum.current_row, series?.rows ?? []);
			cursor = at + holder.text.length;
		}
		return out + template.slice(cursor);
	});

	let bridges = $derived(bridgeSummary(chosen));
	/**
	 * Why the bridge control is off, in the same words as the menu row for this verb.
	 *
	 * `bridgesRefusal` in `$lib/actions` decides it. The control used to work the same
	 * thing out again — `!canEdit || !bridges.carries || edits.busy` — and then went pale
	 * without saying anything, while the row in the right-click menu carried the
	 * sentence. One verb, one reason.
	 */
	let bridgeOff = $derived(
		bridgesRefusal({
			may: canEdit,
			busy: edits.busy,
			count: chosen.length,
			lockedCount: chosen.filter((element) => element.locked).length,
			bridges: { carries: bridges.carries, has: bridges.has }
		})
	);
	/** The two numbers as typed, so a half-typed "1." does not jump away. */
	let bridgeFields = $state({ count: '', length: '' });
	$effect(() => {
		// Follow the selection, not the typing: whenever the summary changes the fields show
		// what is really on the shapes again.
		//
		// And on `bridgeRevision` too, which the page bumps on a refusal. A refused write
		// changes nothing on the shapes, so the summary is the same object and this would
		// not run — measured: after typing 999 in Number and 9 in Length the two fields kept
		// 999 and 9 while the sentence six pixels below still read "12 bridges of 2 mm", and
		// only clicking another shape and back brought the true numbers back.
		void bridgeRevision;
		bridgeFields = {
			count: String(bridges.count),
			length: String(Math.round(bridges.lengthMm * 100) / 100)
		};
	});

	/**
	 * Are these shapes in a layer that cuts?
	 *
	 * Bridges only do something on a cut, and hiding the field on anything else would hide
	 * the reason too. So the field stays and says where it is true — the same rule as the
	 * angle: show the state, do not guess for the user. `elementCuts` in
	 * `$lib/design.svelte` is where that answer lives, and `bridge-summary.test.ts` pins
	 * down what it says about a shape in no layer at all.
	 *
	 * Asked about the carriers only, because that is what the sentence beneath counts
	 * (`bridges.shapes`). A text or a line carries no bridge; with a text in the cut layer
	 * beside a rectangle in an engrave layer, asking about both answers "cut" while the
	 * sentence is about the rectangle alone — the false claim all over again.
	 *
	 * And counted rather than answered yes or no, because a selection can disagree with
	 * itself: one shape in Outline beside one in Fine lines gave "these 2 shapes come loose
	 * the moment the cut closes", true of one of the two. Three states, three sentences.
	 */
	let bridgeCarriers = $derived(chosen.filter((element) => element.bridges));
	let bridgesNotCut = $derived(
		bridgeCarriers.filter((element) => !elementCuts(element, design.operations)).length
	);

	function applyBridges(fields: { count?: number; length_mm?: number }) {
		if (!canEdit || !selectedIds.length) return;
		onBridges?.(fields);
	}

	/** The selection's angle, or null when the shapes disagree. */
	let pose = $derived.by(() => {
		const poses = chosen.map((e) => e.pose).filter(Boolean) as {
			angle_deg: number;
			mirrored: boolean;
		}[];
		if (!poses.length) return { angle: null as number | null, mirrored: false, mixed: false };
		const first = poses[0];
		const mixed = poses.some((p) => Math.abs(p.angle_deg - first.angle_deg) > 0.05);
		return {
			angle: mixed ? null : first.angle_deg,
			// One mirrored shape in the selection is enough to report it; keeping quiet
			// would mean you only see it on the workpiece.
			mirrored: poses.some((p) => p.mirrored),
			mixed
		};
	});

	/** The angle as it stands in its box: whole where it is whole, one decimal else. */
	let angleField = $state('');
	$effect(() => {
		const angle = pose.angle;
		angleField =
			angle === null ? '' : Number.isInteger(angle) ? String(angle) : angle.toFixed(1);
	});

	/**
	 * Where the selection was when you picked it up.
	 *
	 * This is the anchor for "Restore": as long as a selection is active you can get
	 * back in one tap to exactly the pose from before the arranging — not to the
	 * previous click, but to the original. Deliberately *not* a shadow copy of the
	 * document: every tap stays an ordinary, undoable edit in the engine, and nothing
	 * downstream (job, pre-flight, autosave) looks at geometry that is not really
	 * there.
	 */
	let anchor = $state<{
		key: string;
		angle: number | null;
		mirrored: boolean;
		box: { x: number; y: number; width: number; height: number };
	} | null>(null);

	$effect(() => {
		const key = selectedIds.join(',');
		const start = design.selectedSize;
		const state = pose;
		untrack(() => {
			if (!key || !start) {
				anchor = null;
				return;
			}
			// Only re-anchor on a *new* selection. If the anchor followed every edit it
			// would not be an anchor but a mirror of the last click.
			if (anchor?.key === key) return;
			anchor = { key, angle: state.angle, mirrored: state.mirrored, box: { ...start } };
		});
	});

	function near(a: number, b: number, slack = 0.05) {
		return Math.abs(a - b) < slack;
	}

	/** Is the selection somewhere other than where you grabbed it? */
	let moved = $derived.by(() => {
		if (!anchor || !size) return false;
		if (pose.mirrored !== anchor.mirrored) return true;
		if (pose.angle !== null && anchor.angle !== null && !near(pose.angle, anchor.angle))
			return true;
		return (
			!near(size.x, anchor.box.x) ||
			!near(size.y, anchor.box.y) ||
			!near(size.width, anchor.box.width) ||
			!near(size.height, anchor.box.height)
		);
	});

	/**
	 * In words, what has changed since it was clicked.
	 *
	 * Only what the button beside it undoes, and not what is there now: the sizes
	 * are already in the fields above, and saying that twice makes the line longer
	 * without making it clearer.
	 */
	let movedSummary = $derived.by(() => {
		if (!anchor || !size) return '';
		const parts: string[] = [];
		if (pose.angle !== null && anchor.angle !== null && !near(pose.angle, anchor.angle))
			parts.push(t('panel.moved.rotated', { angle: format(pose.angle) }));
		if (pose.mirrored !== anchor.mirrored) parts.push(t('panel.moved.mirrored'));
		// Rotating about the centre changes the bounding box, so size and place are
		// only reported when nothing else changed — otherwise it says "moved" on
		// every rotation and the word stops meaning anything.
		if (!parts.length) {
			const otherSize =
				!near(size.width, anchor.box.width) || !near(size.height, anchor.box.height);
			const otherPlace = !near(size.x, anchor.box.x) || !near(size.y, anchor.box.y);
			// With one shape a different box really is a different size. With more
			// shapes the box is the hull of the whole selection, and that changes as
			// well when the shapes only move relative to *each other* — aligning, for
			// instance. Saying "scaled" then is untrue: nothing got bigger or smaller.
			// Measured after one click on "Align top" with three shapes: the box got
			// shorter and the line said "scaled".
			if (otherSize) parts.push(t(chosen.length > 1 ? 'panel.moved.arranged' : 'panel.moved.scaled'));
			else if (otherPlace) parts.push(t('panel.moved.moved'));
		}
		return parts.join(' · ') || t('panel.moved.changed');
	});

	// One decimal, but not a bare ".0": an angle of 45 is 45°, not 45.0°. The
	// decimal separator comes from the reader's locale.
	function format(value: number) {
		return i18n.number(Math.round(value * 10) / 10);
	}

	async function setAngle(raw: string) {
		const value = Number(raw.replace(',', '.'));
		if (!Number.isFinite(value) || !selectedIds.length) return;
		if ((await edits.rotate(selectedIds, ((value % 360) + 360) % 360, true)).ok)
			await design.load();
	}

	/** Back to the pose from before the arranging, in one tap. */
	async function restore() {
		if (!anchor || !selectedIds.length) return;
		const ids = selectedIds;
		// Order counts: mirroring flips the sign of the angle, so the angle goes over it
		// afterwards, and the frame last — that also puts back the offset rotating about
		// the centre leaves behind.
		if (pose.mirrored !== anchor.mirrored) await edits.mirror(ids, 'horizontal');
		if (anchor.angle !== null) await edits.rotate(ids, anchor.angle, true);
		const { x, y, width, height } = anchor.box;
		await edits.resize(ids, x, y, width, height);
		await design.load();
	}

	// Which of the rarely used groups are open. Remembered per panel, not per
	// selection: whoever uses booleans uses them all afternoon.
	let openGroups = $state<Record<string, boolean>>({});

	// The corner operation lives in `CornersDialog.svelte`; the style, the size and the
	// sample drawing moved along with it.

	/**
	 * What splitting would produce. An imported path holds all its panels in one shape;
	 * the number here is the number of shapes the button promises.
	 */
	const toSplit = $derived.by(() => {
		// Not rendered text and not a shape a generator here made. A caption of 18
		// glyph outlines and a QR of 232 modules are both "more than one subpath",
		// and for both the sentence below was wrong twice over: neither came out of a
		// CAD program, and splitting them is not the thing to do next. The count
		// itself is not lost — the right-click menu still offers *Split into 232
		// shapes* for anything with more than one piece, from its own context in
		// `+page.svelte`.
		//
		// Both exemptions are positive evidence: `text` is the source the glyphs were
		// rendered from, `madeHere` is our own mark on what we made. Asking instead
		// whether the label looks unnamed reads an import wrong — MeerK40t's SVG
		// reader puts the element's own `id` in the label, so a CAD export arrives as
		// `Path bracket` and would fall out of the very case this sentence is for.
		const samengesteld = chosen.filter(
			(e) => (e.subpaths ?? 1) > 1 && !e.text && !madeHere(e)
		);
		return {
			shapes: samengesteld.length,
			stukken: samengesteld.reduce((n, e) => n + (e.subpaths ?? 1), 0)
		};
	});

	/**
	 * Can this selection carry a fill, and does it already?
	 *
	 * A line and a point have no inside; the button should not be there then. Without a
	 * fill a shape only grids its outline, and that is the whole reason this button
	 * exists.
	 */
	const VULBAAR = ['elem rect', 'elem ellipse', 'elem path', 'elem polyline'];
	const vulbaar = $derived(chosen.filter((e) => VULBAAR.includes(e.type)));
	const alreadyFilled = $derived(
		vulbaar.length > 0 && vulbaar.every((e) => Boolean(e.fill))
	);

	/** How many layers the selection is in now — the number 'only in' cancels. */
	const nowInLayers = $derived(
		new Set(chosen.flatMap((e) => e.operation_ids ?? [])).size
	);
</script>

{#if strays.length}
	<div class="section stray">
		<!-- The same words as the strip under the canvas (gap C2): there says what is
		     going on, here says the way out. Two places naming the same problem
		     differently makes the reader think there are two problems. -->
		<Notice tone="warn">
			<p>{t('canvas.outsideBed', { n: strays.length })}</p>
			{#if canEdit}
				<button class="btn mini" disabled={edits.busy} title={edits.busy ? t('reason.busy') : undefined} onclick={() => onArrange?.('rescue')}>
					{t('action.rescue')}
				</button>
			{/if}
		</Notice>
	</div>
{/if}

<!-- A "Design" heading with the element count beside it used to stand here, on the
     Edit tab and on the Layers tab both. It headed nothing: the tab strip two lines
     above already says which tab you are on, and everything under it is the
     selection or the layers, not "the design". What it did do was push the card that
     *is* the tab down to y 164, and on a 1024-wide tablet that was the row that put
     the bridges block under the fold. The count is a fact about the whole document,
     so it went to the status bar, which is the one strip that holds for every tab.

     Undo and redo used to be in that row as well. They moved to the action bar above
     the canvas: they were the only two buttons in the app that disappeared the moment
     you were on the Job tab, while that is precisely where you sometimes want to take
     something back. Since the move they have ⌘Z and ⌘⇧Z as well.

     A refused edit used to be here too. It has gone to the notice at the top right
     (Message.svelte), because you draw from the tool rail, the right-click menu and
     the text window, and none of those needs this panel to be open. -->
{#if elements.length === 0}
	<div class="section">
		<!-- This used to say "Use 'Load design…' in the Job tab". That button does
		     not exist and never has (repo-wide grep: this line was the only place
		     that name appeared). An empty state pointing at an invented button is
		     worse than one that keeps quiet: you go looking. -->
		<!-- Below 1200px the bar has no Import (`.topbar.narrow .docs`); it is a row in the
		     rail's More menu. Same choice, and same reason, as the bed's own empty text in
		     `Canvas.svelte`. Gauntlet P33. -->
		<EmptyState title={t('panel.empty.title')} text={t(screen.tablet ? 'panel.empty.tablet' : 'panel.empty')} />
	</div>
{/if}

{#if selected && size}
	<div class="section">
		<h2 class="label-section section-label">{t('panel.selection')}</h2>
		<div class="selected">
			<div class="head">
				<span class="name" title={chosen.length > 1 ? undefined : selected.label}>
					{selectionName(chosen)}
				</span>
				<!-- How many layers the selection is in used to be a paragraph of its own
				     at the bottom of the panel, out of sight. It belongs to the identity
				     of what you are holding, so it sits next to the name. -->
				<!-- *Which* layer, not how many. "in 1 layer" was true and useless: that
				     the shape is in something is not the question, the question is what.
				     And this is exactly what you check before starting — with the layer
				     colour, so it matches what you see on the canvas. -->
				<!-- And whether it burns, in the Layers row's own word. The chip named
				     the layer and said nothing about it being switched off, while the row
				     for that same layer two tabs away was dashed and tagged "does not
				     burn" and the pre-flight left it out altogether. `burnVerdict` decides
				     it for all three (P11); this is the word. -->
				<span class="in-layers">
					<span class="chips">
						{#if inLayers.length === 0}
							<span class="no-layer" title={t('panel.noLayer.title')}>{t('panel.noLayer')}</span>
						{:else}
							{#each inLayers as layer (layer.id)}
								<!-- The dot carries the number, as the chip in the layer list does:
								     a coloured square with the burn order in it and the name beside
								     it. It used to be a bare 8 px dot, and then the one thing that
								     tells two layers called "Engrave" apart stood in a tooltip
								     (P12) — on a touch screen, nowhere. -->
								<span
									class="layer-ref"
									class:off={!layer.output}
									title={layer.output
										? layerNamed(layer.number, layerLabel(layer))
										: t('panel.layerChip.off', { n: layer.number, label: layerLabel(layer) })}
								>
									<span
										class="layer-num mono"
										style="background: {design.colorFor(layer.id)}; color: {inkOn(design.colorFor(layer.id))}"
										>{layer.number}</span
									>
									{layerLabel(layer)}
								</span>
							{/each}
						{/if}
					</span>
				</span>
				<button class="link clear" onclick={() => design.select(null)}>{t('panel.clear')}</button>
			</div>
			<!-- And the word itself under the name, where the Layers row puts it too:
			     under the layer's name, in the same colour, in the same three words. In
			     the header there was no room for it — measured at 1440, "Rectangle"
			     came out as "Recta…" — and the name of what you are holding may not pay
			     for it.

			     Not for a mixed selection: with one shape in a live layer and one in a
			     switched-off one the tag would be false for half of what you are
			     holding, and the warm-coloured chip already says which half. -->
			{#if burns === 'layerOff'}
				<p class="burn-off"><span class="badge warn">{t('panel.tag.doesNotBurn')}</span></p>
			{/if}
			<!-- A locked shape looks the same apart from its handles, so the panel says it
			     in words and offers the way out in the same place. Above the values,
			     because it explains why they are switched off. -->
			{#if lockedHere}
				<div class="locked-note">
					<span class="label-section">{t('panel.locked')}</span>
					<p class="help">{t('panel.locked.body')}</p>
					<button
						class="btn mini"
						disabled={!canEdit || edits.busy} title={!canEdit ? t('reason.needsToken') : edits.busy ? t('reason.busy') : undefined}
						onclick={() => onUnlock?.()}>{t('action.unlock')}</button
					>
				</div>
			{/if}
			<!-- Sizes, position and angle as one column of one kind of field. They used to
			     be two columns of bare `<input type=number>` — 27.9 px and 11 px mono, no
			     − and no + — with the unit once on the right, above a row of five grid
			     columns holding one angle field and two buttons; and twelve lines lower,
			     in the same card, the bridge fields stood as 36.8 px steppers in 13 px.
			     Three kinds of number in one card, and the angle clipped to "∠137." in
			     23 px of a 221 px row while two of its columns were empty. One component
			     now, in its narrow form: the letter beside the box, the unit behind the
			     number, the same two steps every other number in the app has.
			     See DESIGN-SYSTEM, "Number input is a stepper everywhere". -->
			<!-- "Drag the box to move" is about these numbers and about the frame on the
			     canvas, so it hangs on them as a title — the way the Layers tab hangs
			     `panel.layer.dragTitle` on the rows it is about. As a paragraph it stood
			     in every selected state at every width: 17 words the reader had already
			     read. Not under a lock: dragging is exactly what a lock refuses, and the
			     note above already says what can and cannot be done. -->
			<div class="figures" title={canEdit && !lockedHere ? t('panel.dragHint') : undefined}>
				<!-- The one-letter labels are translated too: "B" is Breedte in Dutch and
				     means nothing in English, where the same column reads "W". The whole
				     word goes to the screen reader, which cannot see the column. -->
				{#each [
					[t('panel.widthShort'), 'width', t('panel.width')],
					[t('panel.heightShort'), 'height', t('panel.height')]
				] as [label, key, name] (key)}
					<NumberField
						compact
						{label}
						ariaLabel={t('panel.inMillimetres', { what: name })}
						unit="mm"
						bind:value={sizeFields[key as 'width' | 'height']}
						step={0.1}
						min={0.1}
						disabled={Boolean(sizeOff)}
						why={sizeOff}
						onchange={(v) => commitSize(key as 'width' | 'height', v)}
					/>
				{/each}
				<button
					class="btn ghost icon chain"
					aria-pressed={linked}
					disabled={Boolean(sizeOff)}
					title={sizeOff ?? (linked ? t('panel.ratio.locked') : t('panel.ratio.free'))}
					aria-label={linked ? t('panel.ratio.lockedShort') : t('panel.ratio.freeShort')}
					onclick={() => (linked = !linked)}
				>
					<svg class="icon-svg" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
						{#if linked}
							<path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1 1" />
							<path d="M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l1-1" />
						{:else}
							<path d="M9 12H5a3 3 0 0 1 0-6h4M15 12h4a3 3 0 0 1 0 6h-4" />
						{/if}
					</svg>
				</button>
				{#each [['X', 'x', t('panel.positionX')], ['Y', 'y', t('panel.positionY')]] as [label, key, name] (key)}
					<NumberField
						compact
						{label}
						ariaLabel={t('panel.inMillimetres', { what: name })}
						unit="mm"
						bind:value={sizeFields[key as 'x' | 'y']}
						step={0.1}
						disabled={Boolean(sizeOff)}
						why={sizeOff}
						onchange={(v) => commitPosition(key as 'x' | 'y', v)}
					/>
				{/each}
				{#if canEdit}
					<!-- The angle was nowhere. You could rotate by 1° and by 90° but not see
					     where you were, so every click was a guess on top of the previous
					     one. Now it is a value from the engine: typeable, and its own two
					     steps move it instead of stacking something up. They used to stand
					     loose beside the field as −1 and +1; that is what a stepper is, so
					     the field carries them. Rotating by 90° is an operation and lives
					     in the right-click menu under "Rotate" (with , and . as shortcuts).
					     The steps stay live where the field is off: shapes at different
					     angles can each be turned a degree, which is not the same as
					     writing one angle over all of them. -->
					<NumberField
						compact
						label="∠"
						ariaLabel={t('panel.angle')}
						unit="°"
						bind:value={angleField}
						step={1}
						disabled={Boolean(sizeOff) || edits.busy || pose.mixed || pose.angle === null}
						why={sizeOff ?? (pose.mixed ? t('panel.angle.mixed') : t('reason.busy'))}
						note={t('panel.angle.title')}
						placeholder={pose.mixed ? '—' : ''}
						stepsDisabled={Boolean(sizeOff) || edits.busy}
						stepLabel={(direction) => {
							// Not "increase the angle": on a selection whose shapes disagree the
							// field is empty and shows "—", and the button turns each shape by a
							// degree. The two loose buttons that stood here said so, and the
							// field says it in their words.
							const angle = direction > 0 ? '+1' : '-1';
							return {
								title: t('panel.rotate.step', { angle }),
								aria: t('panel.rotate.stepAria', { angle })
							};
						}}
						onstep={(direction) => onRotate?.(direction)}
						onchange={(v) => setAngle(v)}
					/>
				{/if}
			</div>
			<!-- And on a screen that cannot hover, the same sentence as a line: there is no
			     way to open a title with a finger, and this is the only place in the
			     interface that names what an arrow key moves. The same rule the print-and-cut
			     block and the two "Off" values in `JobControls` follow. It costs the card
			     one line where it had 92.4 px of empty panel under it at 1024. -->
			{#if screen.noHover && canEdit && !lockedHere}
				<p class="help">{t('panel.dragHint')}</p>
			{/if}
			{#if sizeNote}
				<p class="help warn refused" role="status">{sizeNote}</p>
			{/if}

			{#if canEdit && pose.mixed}
				<p class="help">{t('panel.angle.mixedNote')}</p>
			{/if}

			{#if selected.text}
				<!-- The content of the text is a value and belongs here; editing it is an
				     operation and lives in the right-click menu. This used to be one
				     button doing both, and then the text is only readable once you have
				     already clicked it.

				     Only when the name above could not carry it: up to 22 characters the
				     head already reads Text “OpenKerf 5030”, and the same words again
				     forty pixels lower are not a second fact. `nameShowsWholeText` is the
				     one place that knows where the head cuts off, and the quotation marks
				     now come from one key instead of one key and one hard-coded pair. -->
				{#if !nameShowsWholeText(selected)}
					<p class="tekstwaarde" title={selected.text.text}>{t('panel.textValue', { text: selected.text.text })}</p>
				{/if}
				{#if readsNow !== null}
					<!-- And what that template comes out as. Under the quote and not instead of
					     it: the two are different facts, and a panel that showed only the name
					     would leave a reader unable to see which column the tag reads. Which
					     column to put in is not a value of this shape — a text can hold several
					     placeholders and literal words besides — so the chooser is a verb and
					     lives in the right-click menu. -->
					<p class="help reads">{t('series.panelValue', { text: readsNow })}</p>
				{/if}
			{/if}

			<!-- Twelve icons — align, distribute, mirror, group — used to be here. They
			     moved to the action bar above the canvas: there they are visible on
			     every tab and do not scroll away. See DESIGN-SYSTEM v4, "Where an
			     operation belongs". -->

			{#if canEdit && (moved || pose.mirrored)}
				<!-- The anchor. As long as this selection is active, every rotation and
				     every mirroring can be taken back to how it was before the arranging
				     — not to the previous click. Clicking away makes it final; there is
				     nothing to commit, because every tap was already in the document and
				     can simply be undone. -->
				<div class="anchor" class:idle={!moved}>
					<span class="anchor-what">
						{#if moved}
							{t('panel.anchor.since', { what: movedSummary })}
						{:else}
							{t('panel.anchor.mirrored')}
						{/if}
					</span>
					{#if moved}
						<button
							class="btn mini anchor-back"
							disabled={edits.busy}
							title={t('panel.anchor.backTitle')}
							onclick={restore}
						><ArrangeIcon name="restore" size={16} /> {t('panel.anchor.back')}</button>
					{/if}
				</div>
			{/if}

			{#if selected.effect}
				<p class="help">{t('panel.inEffect', { label: selected.effect.label })}</p>
			{/if}

			{#if toSplit.shapes}
				<!-- This is a diagnosis, not an operation: it says what you are holding.
				     The button that went with it ("Split into n shapes") moved to the
				     right-click menu, under "Edit path", with the same number. Without
				     this line the menu would promise a count you could not check
				     anywhere. -->
				<p class="help">
					{t('panel.splittable', { n: toSplit.shapes, pieces: toSplit.stukken })}
				</p>
			{/if}
			{#if tidyNote}
				<p class="help" role="status">{tidyNote}</p>
			{/if}
			{#if cornerNote}
				<p class="help" role="status">{cornerNote}</p>
			{/if}

			<!-- Bridges (tabs): the gaps that keep a cut part in the sheet. A value you set
			     and read back, so it lives here and not in the menu; the menu carries the
			     one-click default (four of 2 mm) because a panel field nobody finds is not a
			     feature.

			     Not hidden when the shape is not in a cut layer either. Hiding it would hide
			     the reason with it, and then somebody looks for bridges on an engraving and
			     concludes the app cannot do them. It says where it is true instead. -->
			{#if bridges.carries}
			<div class="bridges">
				<span class="label-section">{t('panel.bridges')}</span>
				<label class="check" title={bridgeOff}>
					<input
						type="checkbox"
						checked={bridges.has}
						disabled={Boolean(bridgeOff)}
						title={bridgeOff}
						onchange={(e) =>
							e.currentTarget.checked
								? applyBridges({
										count: DEFAULT_BRIDGES.count,
										length_mm: DEFAULT_BRIDGES.lengthMm
									})
								: onBridgesOff?.()}
					/>
					<span>{t('panel.bridges.on')}</span>
				</label>

				{#if bridges.has}
					<div class="steppers">
						<NumberField
							label={t('panel.bridges.count')}
							bind:value={bridgeFields.count}
							step={1}
							min={1}
							max={200}
							disabled={!canEdit || edits.busy}
							why={bridgeOff}
							onchange={(v) => applyBridges({ count: Number(v) })}
						/>
						<NumberField
							label={t('panel.bridges.length')}
							unit="mm"
							bind:value={bridgeFields.length}
							step={0.5}
							min={0.1}
							disabled={!canEdit || edits.busy}
							why={bridgeOff}
							onchange={(v) => applyBridges({ length_mm: Number(v) })}
						/>
					</div>
					{#if bridges.mixed}
						<p class="help">{t('panel.bridges.mixed')}</p>
					{:else if bridges.places}
						<p class="help">
							{t('panel.bridges.places', {
								places: i18n.list(bridges.places.map((p) => i18n.number(p))),
								length: i18n.number(bridges.lengthMm)
							})}
						</p>
					{:else}
						<!-- The shortest contour is the honest one to quote — it is the one the
						     API's bound trips over first — but when the shapes are not all the
						     same size the sentence has to say so. Measured with a 200 mm
						     rectangle and a 125.7 mm circle selected: "spread over a contour of
						     125.7 mm" never mentioned the rectangle. -->
						<p class="help">
							{t(
								bridges.shapes > 1 && !bridges.sameContour
									? 'panel.bridges.explainTightest'
									: 'panel.bridges.explain',
								{
									n: bridges.shapes,
									count: bridges.count,
									length: i18n.number(bridges.lengthMm),
									total: i18n.number(Math.round(bridges.shortestMm * 10) / 10),
									cut: i18n.number(
										Math.round((bridges.shortestMm - bridges.count * bridges.lengthMm) * 10) / 10
									)
								}
							)}
						</p>
					{/if}
				{/if}
				{#if bridges.carries && bridgesNotCut === bridges.shapes}
					<!-- Whether they are on or not. This used to hang inside the branch above,
					     so a shape without bridges in an engrave layer got the sentence for a
					     cut instead: measured on the seeded design at 1440 px, "No bridges:
					     this shape comes loose the moment the cut closes" under a rectangle in
					     Caption, under the QR in Engrave and under a shape in no layer at all —
					     three readings, none of them true. -->
					<p class="help">{t('panel.bridges.notCut', { n: bridges.shapes })}</p>
				{:else if bridges.carries && bridgesNotCut > 0}
					<!-- Some of them cut and some do not, so neither sentence above is true of
					     the selection. Measured on the seeded design at 1440 px with the
					     rectangle in Outline and the rectangle in Fine lines: "so these 2 shapes
					     come loose the moment the cut closes", said of a pair of which one is
					     engraved. The count is the number that is not cut — the verb follows
					     that one. -->
					<p class="help">
						{t(bridges.has ? 'panel.bridges.notCutSome' : 'panel.bridges.offSome', {
							n: bridgesNotCut,
							shapes: bridges.shapes
						})}
					</p>
				{:else if bridges.carries && !bridges.has}
					<p class="help">{t('panel.bridges.off', { n: bridges.shapes })}</p>
				{/if}
				{#if bridgeNote}
					<p class="help" role="status">{bridgeNote}</p>
				{/if}
			</div>
			{:else if chosen.length}
				<!-- A line, a text or an image: the fields would only be grey, so they go, and
				     the reason stays. Measured before this: the block vanished whole and a line
				     in a cut layer said nothing about bridges at all, while the handbook promised
				     the panel would. -->
				<div class="bridges">
					<span class="label-section">{t('panel.bridges')}</span>
					<p class="help">{t('panel.bridges.notSupported')}</p>
				</div>
			{/if}

			<!-- Three collapsed folds used to be here: Combine (unite, difference,
			     intersect, exclude), Edit path (nest, offset, simplify, hatch, wobble)
			     and Corners. Fifteen operations behind three clicks, in a column you had
			     to scroll anyway. All fifteen are in the right-click menu on the shape
			     now, in submenus with the same names; Corners opens a window of its own
			     with the preview in it. -->

			{#if canEdit && selected.image}
				<!-- The edits are not destructive: the recipe runs over the original again
				     every time. Hence switches with their values, and not a row of
				     buttons where you have to remember what you pressed.

				     Collapsed, though: eight switches with sliders are on their own
				     longer than the rest of the panel put together, and you set them once
				     rather than over and over. -->
				<details
					class="fold"
					open={openGroups.image}
					ontoggle={(e) => (openGroups.image = e.currentTarget.open)}
				>
					<summary>
						{t('panel.image')}
						{#if image?.adjustments.some((a) => a.enabled)}
							<span class="badge">
								{t('panel.image.on', { n: image.adjustments.filter((a) => a.enabled).length })}
							</span>
						{/if}
					</summary>
				<div class="imagefx">
					<div class="fx-head">
						<button
							class="btn mini"
							disabled={edits.busy || !image?.adjustments.some((a) => a.enabled)}
							title={edits.busy ? t('reason.busy') : t('reason.noneYet')}
							onclick={() => onImageClear?.()}
						>{t('panel.image.clearAll')}</button>
					</div>

					{#each image?.adjustments ?? [] as item (item.name)}
						<div class="fx" class:on={item.enabled}>
							<label class="fx-toggle">
								<input
									type="checkbox"
									checked={item.enabled}
									disabled={edits.busy} title={edits.busy ? t('reason.busy') : undefined}
									onchange={(e) => onImageSet?.(item.name, e.currentTarget.checked, null)}
								/>
								<span>{imageLabels[item.name] ? t(imageLabels[item.name]) : item.label}</span>
							</label>
							{#if item.enabled}
								{#each Object.entries(item.values) as [key, value] (key)}
									{#if item.ranges[key]}
										<label class="fx-value">
											<span>{imageParameterLabels[key] ? t(imageParameterLabels[key]) : key}</span>
											<input
												type="range"
												min={item.ranges[key][0]}
												max={item.ranges[key][1]}
												step={key === 'radius' || key === 'factor' ? 0.1 : 1}
												{value}
												disabled={edits.busy} title={edits.busy ? t('reason.busy') : undefined}
												onchange={(e) =>
													onImageSet?.(item.name, true, {
														[key]: Number(e.currentTarget.value)
													})}
											/>
											<span class="mono fx-num">{value}</span>
										</label>
									{:else if key === 'type' && item.name === 'dither'}
										<label class="fx-value">
											<span>{t('panel.image.kind')}</span>
											<select
												disabled={edits.busy} title={edits.busy ? t('reason.busy') : undefined}
												onchange={(e) =>
													onImageSet?.(item.name, true, { type: e.currentTarget.value })}
											>
												{#each image?.dither_types ?? [] as option (option)}
													<option value={option} selected={option === value}>{option}</option>
												{/each}
											</select>
										</label>
									{/if}
								{/each}
							{/if}
						</div>
					{/each}

					<div class="fx-actions">
						<!-- Vectorise, crop and undo the crop used to be here. They are
						     actions, so they live in the image's context menu. What stays is
						     DPI: that is a property of this image and belongs with the rest of
						     the recipe. In the same field as every other number in this card —
						     it stood here as a bare box of 4.5em with its label to the left,
						     the third kind of number field in one panel. -->
						<NumberField
							compact
							label="DPI"
							value={String(selected.image.dpi ?? 96)}
							step={10}
							min={10}
							max={2000}
							disabled={!canEdit || edits.busy}
							why={!canEdit ? t('reason.needsToken') : t('reason.busy')}
							onchange={(v) => onImageDpi?.(Number(v))}
						/>
					</div>
				</div>
				</details>
			{/if}

			<!-- "To another sheet" was here as a collapsed fold with a button per sheet.
			     It is an action and now lives in the context menu under "To another
			     sheet" — with the same sheet names, without unfolding first. -->

			<!-- The drag hint moved up, onto the size grid it is about. What is left here
			     is the refusal, which is a whole sentence and has to be read. -->
			{#if !canEdit}
				<p class="help">{t('panel.needsToken')}</p>
			{/if}
		</div>
	</div>
{/if}

{#if !selected}
	<div class="section">
		<p class="help">{t('panel.nothingSelected')}</p>
	</div>
{/if}

<style>
	.section + .section {
		margin-top: var(--space-6);
	}
	.section-label {
		margin-bottom: var(--space-2);
	}
	/* Switch, two numbers and the sentence that says what they mean, as one block — the
	   same shape as the Z-step field in the layer card. */
	.bridges {
		display: grid;
		gap: var(--space-1);
	}
	.bridges .check {
		display: grid;
		grid-template-columns: auto 1fr;
		align-items: center;
		gap: var(--space-2);
		font-size: var(--text-xs);
	}
	.imagefx { display: grid; gap: var(--space-1); min-width: 0; }
	.fx-head { display: flex; align-items: center; gap: var(--space-2); }
	/* min-width: 0 at every level, the way NumberField does it. `.selected > *` reaches
	   only the card's own children, so without these the range input keeps its intrinsic
	   width and pushes the row out: measured at 1440 x 900 with every adjustment on, a
	   row of 258 px in a card of 245 px, its right edge 8 px past the window, and the
	   values and the dither picker outside the teal border. */
	.fx {
		border: 1px solid var(--line);
		border-radius: var(--radius-field);
		padding: var(--space-1) var(--space-2);
		min-width: 0;
	}
	.fx.on { border-color: var(--accent-edge); }
	.fx-toggle {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		font-size: var(--text-xs);
		color: var(--text-1);
	}
	.fx-value {
		display: flex;
		align-items: center;
		gap: var(--space-2);
		margin-top: var(--space-1);
		font-size: var(--text-xs);
		color: var(--text-2);
		min-width: 0;
	}
	.fx-value input[type='range'] { flex: 1 1 0; min-width: 0; }
	.fx-value select { flex: 1 1 0; }
	.fx-num { min-width: 3em; text-align: right; }
	.fx-actions { display: grid; gap: var(--space-1); margin-top: var(--space-1); }
	.stray p { margin: 0; }
	/* The button under the sentence and no wider than its own words: the card is a grid,
	   which stretched it to the full 245 px of the panel, and a full-width button in a
	   warning card reads as a banner rather than as the way out. */
	.stray .btn { justify-self: end; }
	.locked-note { display: grid; gap: var(--space-1); }
	.locked-note .btn { justify-self: end; }
	/* The read-back line under a text. Wraps rather than clips: it carries somebody's own
	   name, and half a name is worse than two lines. */
	.reads {
		overflow-wrap: anywhere;
	}
	.steppers { display: grid; gap: var(--space-2); }
	.selected {
		border: 1px solid var(--accent);
		border-radius: var(--radius-card);
		padding: var(--space-3);
		display: grid;
		/* One rhythm for the whole block. Every group used to set its own margin-top,
		   which made the distances differ per row and the panel longer than the content
		   justifies. */
		gap: var(--space-3);
	}
	/* By default a grid item does not shrink below its content. Without this rule a long
	   element name — the engine sticks the id and the stroke colour after "Path", which is
	   thirty characters in no time — pushes the whole header row out of the card, and then
	   "Delete" falls off the panel. That is how it was on the screenshot and it cannot be
	   seen coming with the naked eye. */
	.selected > * {
		min-width: 0;
	}
	.selected .head {
		display: flex;
		align-items: baseline;
		gap: var(--space-2);
	}
	/* The name may give way before the rest: it is the longest and the least critical —
	   what you are holding you also see on the canvas, "Delete" nowhere else. */
	/* The name keeps its width and the layer chips give way. "3 shapes" is short
	   and is what you are holding; "3 sha…" beside two full layer names is the
	   wrong half to lose. Measured in English, where the same header truncated and
	   the Dutch one did not — a language should not decide which half survives. */
	/* And it may give way no further than six characters: with a long text in the
	   card the name took the whole header and the chip beside it measured 0 px
	   (`scrollWidth` 59) at 1440 and at 1024, so the one place that says which layer
	   the shape is in — and now whether that layer burns — was not on the screen.
	   The name shrinks first because it is the longer of the two and is also on the
	   canvas; the chips shrink only after that, and the word "does not burn" not at
	   all. */
	.selected .head .name { flex: 0 1 auto; min-width: 6ch; }
	/* The chips keep their width and the name gives way, down to six characters —
	   with a cap, so that two long layer names cannot push "Clear" off the panel
	   the way the name used to push the chip off. Measured at 1440: the header is
	   221 px, the six characters take 40, the cap 144 and "Clear" 34. */
	.selected .head .in-layers { flex: 0 0 auto; min-width: 0; max-width: 65%; }
	.selected .head .chips {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.selected .name {
		font-weight: 600;
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.layer-ref {
		display: inline-flex;
		align-items: center;
		gap: var(--space-1);
		max-width: 11ch;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
	}
	.layer-ref + .layer-ref::before {
		content: ',';
		margin-right: 2px;
	}
	/* The same badge the layer list draws, at the size the type scale gives it: on a
	   tablet the tokens lift --text-xs and the badge grows with it, where a literal
	   would have stayed put on the screen you read at arm's length. The box is sized
	   from the letters (em, so of this element's own font-size), not the letters from
	   the box. */
	.layer-num {
		flex: none;
		display: inline-flex;
		align-items: center;
		justify-content: center;
		min-width: 1.5em;
		height: 1.5em;
		padding: 0 0.25em;
		border-radius: var(--radius-field);
		font-size: var(--text-xs);
		line-height: 1;
		border: 1px solid var(--edge-on-color);
	}
	/* No layer means: this shape does not go into the machine. That is not an error, but
	   it is the only case here where you have to do something. */
	.no-layer { color: var(--warn); }
	.in-layers {
		display: flex;
		align-items: baseline;
		gap: var(--space-1);
		font-size: var(--text-xs);
		color: var(--text-2);
		white-space: nowrap;
	}
	.burn-off {
		margin: 0;
		font-size: var(--text-xs);
	}
	/* The same colour the Layers row gives the layer it is about: a layer that does
	   not burn is the one thing in this header you may have to act on. */
	.layer-ref.off { color: var(--warn); }
	.clear {
		font-size: var(--text-xs);
		flex: none;
		margin-left: auto;
	}

	/* One column of one kind of field, with the chain bracketing the two it links.
	   Two columns of 86 px cells was what forced the bare boxes: a stepper is two 38 px
	   buttons plus a number, and "1000.0" does not fit in the 30 px that leaves. So the
	   measures stand under each other — W above H above X above Y above the angle — and
	   the chain sits beside the pair it holds together, where it says what it does. */
	.figures {
		display: grid;
		grid-template-columns: minmax(0, 1fr) auto;
		align-items: center;
		gap: var(--space-1) var(--space-2);
	}
	.figures > :global(.field) { grid-column: 1; }
	/* The chain: an icon button that holds two values together, beside the pair. Linked
	   is a chosen state, so it takes the tint a chosen thing takes; off, the shared
	   button drains it like the fields beside it. */
	.figures .chain {
		grid-column: 2;
		grid-row: 1 / span 2;
		color: var(--text-2);
	}
	.figures .chain[aria-pressed='true']:not(:disabled) {
		color: var(--accent);
		background: var(--accent-tint);
		border-color: var(--accent-edge);
	}

	/* The anchor: where you came from, and the way back. Neutral in colour — this is not
	   a warning but a note. */
	.anchor {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: var(--space-2);
		padding: var(--space-2);
		border: 1px dashed var(--line);
		border-radius: var(--radius-field);
		background: var(--surface-2);
		font-size: var(--text-xs);
		color: var(--text-2);
	}
	/* The whole line carries the emphasis now: the change used to be bold inside
	   the sentence, and a message is one string — splitting it to keep the tag
	   would make the halves untranslatable. */
	.anchor-what { min-width: 0; color: var(--text-1); }
	.anchor-back {
		gap: var(--space-1);
		flex: none;
		color: var(--accent);
	}
	.anchor-back:hover:not(:disabled) { border-color: var(--accent); }

	/* Collapsed groups. How the summary line looks — marker, case, weight, 44 px under a
	   glove — is the shared fold in tokens.css; this only says where it sits. */
	.fold {
		border-top: 1px solid var(--line);
		padding-top: var(--space-2);
		margin-top: calc(var(--space-1) * -1);
	}

	/* Beside the machine with a finger. This block is deliberately right at the bottom:
	   the rules above have the same specificity, so whoever comes first loses. */
	@media (max-width: 1199px), (pointer: coarse) {
		/* Thick fingers: every target in the selection card makes 44 px, with at least
		   12 px between them. Since the icon grids moved to the action bar and the context
		   menu and the rotation steps became the angle field's own, this is only about the
		   chain and the folds — the number fields bring their 44 px with them, from the one
		   component they are all made of. */
		.figures { gap: var(--space-2) var(--space-3); }
	}
</style>
