/**
 * The design as the canvas draws it.
 *
 * Geometry arrives in the engine's internal unit (Tat, 65535 per inch) as SVG
 * path data. Converting it would mean rewriting path strings; instead the canvas
 * scales once with `units_per_mm`.
 */

/**
 * What a shape is called in the app.
 *
 * The engine gives it a label like "Rect meerk40t:5 #0000ff": the type, the
 * internal id and the stroke colour. That is how it appeared in the panel, and it
 * did not fit — you read "Rect meerk40t:5 #00…". It also says nothing you cannot
 * already see, and the two things it *does* give away (an internal id, a colour
 * that is not the layer colour) are exactly the two things a user does not need to
 * know.
 *
 * What a shape is called here: what it *is*, and for text what it says.
 */
import { t, type MessageKey } from './i18n/core.ts';
import { burnBox, type PathStep } from './cutpath.ts';
import type { CurrentProject } from './projects.svelte.ts';

const KINDS: Record<string, MessageKey> = {
	'elem rect': 'shape.rect',
	'elem ellipse': 'shape.ellipse',
	'elem circle': 'shape.circle',
	'elem line': 'shape.line',
	'elem polyline': 'shape.polyline',
	'elem path': 'shape.path',
	'elem point': 'shape.point',
	'elem text': 'shape.text',
	'elem image': 'shape.image',
	group: 'shape.group'
};

/** How much of a caption the shape's name carries before it is cut short. */
export const NAME_TEXT_LIMIT = 22;

/**
 * Does the name above the card already say the whole caption?
 *
 * The panel used to quote the text twice — `Text “OpenKerf 5030”` in the head and
 * `“OpenKerf 5030”` again forty pixels below it. The quote below only earns its
 * place when the head could not fit it, so both readers ask this one question.
 *
 * A caption of nothing but spaces counts as shown: `elementName` renders it as
 * `Text “”`, and an empty pair of quotation marks a second time forty pixels lower
 * is the very repetition this exists to stop.
 */
export function nameShowsWholeText(element: { text: { text: string } | null }): boolean {
	const short = element.text?.text.trim() ?? '';
	return short.length <= NAME_TEXT_LIMIT;
}

/**
 * Did this shape come out of a generator here rather than out of a file?
 *
 * Two questions in one, and both are positive evidence. `generated` is the API's
 * reading of our own `mkgenerated` mark, set the moment a generator lays a shape down
 * (`generators._mark_generated`). A design saved before that mark existed carries no
 * such attribute, so the label is asked as well: every generator here writes
 * `QR — openkerf`, `Living hinge — staggered`, `Box — front`, `code128 — 7X4MQB2K` —
 * a name and an em dash. MeerK40t's SVG reader writes the element's own `id` into the
 * label instead (`Path bracket`, `Path path1234 #000000`), so an import never carries
 * one.
 *
 * The other way round is what must not be asked. An earlier version of this exempted
 * every shape whose label did *not* hold the engine's internal id `meerk40t:12` — and
 * an imported path never holds one, so the one shape the "loose pieces" diagnosis
 * exists for was the one shape that stopped getting it.
 */
export function madeHere(element: { generated?: boolean; label?: string }): boolean {
	return element.generated === true || / — /.test(element.label ?? '');
}

/**
 * The engine's own bookkeeping, taken off a name: the internal id and the colour.
 *
 * The two things a label gives away that nobody at a laser needs, and the two that
 * make a name unreadable in a 247 px card.
 */
function withoutBookkeeping(label: string): string {
	return label.replace(/\s*(meerk40t:\d+|#[0-9a-f]{3,8})/gi, '').trim();
}

/**
 * Is this name one this app wrote, rather than one the engine composed?
 *
 * The same evidence `madeHere` reads, and for the same reason: every generator here
 * writes `QR — openkerf`, `Living hinge — staggered`, `Box — front`,
 * `code128 — 7X4MQB2K` — a name and an em dash. MeerK40t's own labels are the type
 * plus its internal id plus a colour (`Rect meerk40t:5 #0000ff`), and its SVG reader
 * writes the element's `id` into the label (`Path bracket`); neither carries a dash
 * between spaces.
 *
 * Asked *before* the kind, because a QR is not "a path": a generated shape has a name
 * somebody chose to give it and the kind is the thing you can already see.
 */
function ownName(label: string | undefined): string {
	const written = (label ?? '').trim();
	return / — /.test(written) ? withoutBookkeeping(written) : '';
}

export function elementName(element: {
	type: string;
	text: { text: string } | null;
	image?: unknown;
	label?: string;
}): string {
	if (element.text?.text) {
		const short = element.text.text.trim();
		return t('shape.textNamed', {
			text: short.length > NAME_TEXT_LIMIT ? short.slice(0, NAME_TEXT_LIMIT - 1) + '…' : short
		});
	}
	if (element.image) return t('shape.image');
	const own = ownName(element.label);
	if (own) return own;
	const kind = KINDS[element.type];
	if (kind) return t(kind);
	// Unknown type: the engine's label is better than nothing then, but without the
	// internal id and the colour code behind it.
	return withoutBookkeeping(element.label ?? element.type) || element.type;
}

/**
 * What the panel calls the whole selection.
 *
 * Three answers and one place that gives them, because the header used to ask only
 * how many: `chosen.length > 1 ? '2 shapes' : elementName(...)`. A group therefore
 * read "2 shapes" while the menu over it offered *Ungroup* — the one word that says
 * what you are holding was the word the header could not reach, and `shape.group`
 * was reached by nothing at all.
 *
 * A group is the case worth naming because clicking one member selects the whole
 * group (`idsFor`): the ordinary way to hold a group is to have `count > 1` with one
 * `group_id` under all of it.
 */
export function selectionName(
	chosen: {
		type: string;
		text: { text: string } | null;
		image?: unknown;
		label?: string;
		group_id?: string | null;
	}[],
	/** The group somebody works inside: then these are shapes out of it. */
	entered: string | null = null
): string {
	if (chosen.length === 1) return elementName(chosen[0]);
	const group = chosen[0]?.group_id ?? null;
	if (group && group !== entered && chosen.every((e) => e.group_id === group))
		return t('shape.groupOf', { n: chosen.length });
	return t('panel.shapes', { n: chosen.length });
}

export type DesignElement = {
	id: string;
	type: string;
	label: string;
	hidden: boolean;
	/** Locked in the engine's own node flag: no moving, sizing or deleting. */
	locked?: boolean;
	stroke: string | null;
	fill: string | null;
	bounds: [number, number, number, number] | null;
	path: string;
	/**
	 * How many loose pieces the shape consists of. A CAD export is often one path
	 * with dozens of panels in it; more than 1 means splitting does something.
	 */
	subpaths: number;
	/**
	 * Did a generator here make this shape? Set by the API from our own `mkgenerated`
	 * mark. A QR of 232 modules and a hinge of 160 slits have many pieces and did not
	 * come out of a CAD program, so the panel's diagnosis is not about them.
	 */
	generated?: boolean;
	/** The group this element is in; a grid is one group. */
	group_id: string | null;
	/** Set for vector text: the source the path was rendered from. */
	text: {
		text: string;
		font: string;
		font_size_mm: number | null;
		spacing: number;
		align: 'start' | 'middle' | 'end' | string;
	} | null;
	/** Set for a line: the two end points, because a line is not a box. */
	line: { x1_mm: number; y1_mm: number; x2_mm: number; y2_mm: number } | null;
	/** Set for an image: frame and resolution. */
	image: {
		x_mm: number;
		y_mm: number;
		width_mm: number;
		height_mm: number;
		pixels: [number, number] | null;
		dpi: number | null;
	} | null;
	/** The hatch or wobble this element is part of. */
	effect: DesignEffect | null;
	/**
	 * How the shape sits: the angle in degrees within [0, 360) and whether it is
	 * mirrored. It comes from the engine's matrix, so it is the state of the
	 * document and not a running total of what the panel happened to send. Null when
	 * the matrix gives nothing away.
	 */
	pose: { angle_deg: number; mirrored: boolean } | null;
	/**
	 * The bridges (tabs) that keep this part in the sheet: small gaps left in the
	 * cut. `null` for a shape whose type carries none — a line, a point, text, an
	 * image — so the panel can say that instead of offering a field that does
	 * nothing.
	 *
	 * `path` is the contour with the gaps already cut out, in the same native units
	 * as `path`, and empty when there are no bridges. The canvas strokes that one
	 * and keeps `path` for the fill and the hit zone.
	 */
	bridges: {
		count: number;
		length_mm: number;
		positions_percent: number[];
		path_length_mm: number;
		path: string;
	} | null;
	operation_id: string | null;
	operation_ids: string[];
};

export type DesignEffect = {
	id: string | null;
	type: string;
	label: string;
	/** The lines it burns of this shape, in the units of `path`; `null` when there are more
	 *  than the bed can draw, and empty when there is no room for one: then it burns nothing. */
	path: string | null;
	/** The layers that burn those lines. */
	operation_ids: string[];
	/** The layers that burn the outline: beside a hatch often one, with a wobble none. */
	outline_ids: string[];
};

/**
 * Which layers burn the outline of a shape and which the lines of its hatch or wobble.
 *
 * With more lines than the bed can draw the outline stands for everything, as for any other
 * shape. `outline` is null when only the lines burn, and empty when nothing does.
 */
export function burnedParts(element: {
	operation_ids?: string[];
	effect?: DesignEffect | null;
}): { outline: string[] | null; lines: string[]; path: string } {
	const { effect } = element;
	if (!effect || effect.path === null || !effect.operation_ids?.length)
		return { outline: element.operation_ids ?? [], lines: [], path: '' };
	if (!effect.path) return { outline: effect.outline_ids, lines: [], path: '' };
	return {
		outline: effect.outline_ids.length ? effect.outline_ids : null,
		lines: effect.operation_ids,
		path: effect.path
	};
}

export type DesignOperation = {
	id: string;
	type: string;
	label: string;
	color: string | null;
	speed: number | null;
	power: number | null;
	passes: number | null;
	/** Only meaningful on grid and image layers. */
	dpi: number | null;
	overscan: string | null;
	bidirectional: boolean;
	/** Air assist during this layer (decision B11). */
	air_assist: boolean;
	/** How far the Z axis drops per pass, in mm. `null` is off. */
	z_step_mm: number | null;
	output: boolean;
	element_ids: string[];
	/** Set when this layer is a cell of a test grid. */
	grid?: {
		grid_id: number;
		row: number;
		column: number;
		speed_mm_s: number;
		power_percent: number;
	} | null;
};

export type Design = {
	units_per_mm: number;
	/** Are there changes since the last save or open? */
	dirty: boolean;
	/** Which work this is; see `$lib/shown.svelte`. */
	work?: string;
	/** The project this design belongs to. See `ProjectsStore.follow` in `$lib/projects.svelte`,
	 *  which every surface naming the open project reads from. */
	project?: CurrentProject | null;
	elements: DesignElement[];
	operations: DesignOperation[];
};

/**
 * What a palette colour last did on this machine (decision B2).
 *
 * Note the difference from a preset: this hangs on machine + colour and carries no
 * provenance. A preset hangs on machine + material + thickness and says something
 * was once burned. The UI has to keep those apart, because habit is not
 * evidence.
 */
export type PaletteMemory = {
	speed_mm_s?: number;
	power_percent?: number;
	type?: string;
	/** The setting of the material on the sheet, and not what the colour did last. */
	from_material?: boolean;
	/** What that setting is worth: `tested`, `own` or `starting`. */
	worth?: string;
	machine_name?: string;
	updated_at?: string;
};

export type PaletteInfo = {
	machine: { key: string; name: string | null };
	default_color: string | null;
	/** The layer a drawn shape goes in, or null when it gets one of its own. */
	default_layer: string | null;
	/** `memory` is what a click gives a selection, `drawn` what a line drawn now gets. */
	colors: { color: string; memory: PaletteMemory | null; drawn: PaletteMemory | null }[];
};

/** Fixed layer colours from DESIGN-SYSTEM.md, used when an operation has none. */
export const LAYER_COLORS = readLayerColors();

/**
 * The layer colours come from tokens.css, so that canvas and panel read the same
 * source — which is what the design system prescribes. Outside the browser (during
 * the build) it falls back to the series as it stands there.
 */
function readLayerColors(): string[] {
	// @tokens-mirror: an exact mirror of --layer-1..10 in tokens.css. Only in use
	// during the build, when there is no document to read from.
	const fallback = [
		'#E5484D', '#F76B15', '#FFC53D', '#0F9B32', '#12A594',
		'#0090FF', '#8E4EC6', '#E93D82', '#8D6E63', '#607D8B'
	];
	if (typeof window === 'undefined') return fallback;
	const style = getComputedStyle(document.documentElement);
	const read = fallback.map(
		(_, i) => style.getPropertyValue(`--layer-${i + 1}`).trim()
	);
	return read.every(Boolean) ? read : fallback;
}

/**
 * Keeping a layer colour readable on the bed it lies on.
 *
 * A layer colour can sit too close to the bed it lies on — pale yellow on a white
 * bed — and then you can no longer see the outline of your own workpiece. Choosing a
 * different colour is not allowed — the layer colour belongs to the user — so we
 * shift the same colour in luminance until it comes loose from the background.
 * Yellow becomes ochre, light blue becomes blue; the layer stays recognisable.
 *
 * The threshold is 3.0 and no lower: a line on the bed is a graphical object, and
 * WCAG 1.4.11 asks 3:1 for that. At 2.6 exactly the colours that are the problem
 * came through untouched — orange gets 2.97 on the bed, so it was *not* adjusted
 * while sitting under the norm.
 */
const THRESHOLD = 3.0;

function parseColour(colour: string): [number, number, number] | null {
	const hex = colour.trim().match(/^#([0-9a-f]{3}|[0-9a-f]{6})$/i);
	if (hex) {
		const h = hex[1];
		const wide = h.length === 3 ? h.split('').map((c) => c + c) : h.match(/../g)!;
		return wide.map((c) => parseInt(c, 16)) as [number, number, number];
	}
	const rgb = colour.match(/rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/i);
	if (rgb) return [+rgb[1], +rgb[2], +rgb[3]];
	return null;
}

function luminance([r, g, b]: [number, number, number]) {
	const k = [r, g, b].map((v) => {
		const s = v / 255;
		return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
	});
	return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2];
}

function contrast(a: [number, number, number], b: [number, number, number]) {
	const la = luminance(a);
	const lb = luminance(b);
	return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}

/** The bed colour, read once from `--bed`. */
let bedColour: [number, number, number] | null = null;

function bed(): [number, number, number] | null {
	if (typeof window === 'undefined') return null;
	if (bedColour) return bedColour;
	bedColour = parseColour(getComputedStyle(document.documentElement).getPropertyValue('--bed'));
	return bedColour;
}

/**
 * Remember the outcome per colour.
 *
 * This function runs once per element per redraw. On five thousand paths that cost
 * 145 ms — over the stopwatch bound, and visible as a stutter. The outcome depends
 * only on the colour and the bed colour, and a design has a handful of different
 * layer colours at most, so remembering saves nearly all the work.
 */
const remembered = new Map<string, string>();

export function readable(colour: string): string {
	const known = remembered.get(colour);
	if (known !== undefined) return known;
	const outcome = computeReadable(colour);
	// A design has a handful of colours; this bound is only here so a pathological
	// case does not eat the memory.
	if (remembered.size < 512) remembered.set(colour, outcome);
	return outcome;
}

function computeReadable(colour: string): string {
	const background = bed();
	const own = parseColour(colour);
	if (!background || !own) return colour;
	if (contrast(own, background) >= THRESHOLD) return colour;
	// Away from the bed, which is light: towards black.
	const pool = 0;
	for (let part = 15; part <= 75; part += 5) {
		const f = part / 100;
		const mixed = own.map((c) => c + (pool - c) * f) as [number, number, number];
		if (contrast(mixed, background) >= THRESHOLD) {
			return `rgb(${mixed.map((c) => Math.round(c)).join(' ')})`;
		}
	}
	return 'rgb(30 30 30)';
}

/**
 * Is there nothing here that will burn?
 *
 * The question the app means by "empty", and it is not `elements.length === 0`:
 * shapes can lie on the bed with every layer switched off, or all of them in a layer
 * that does not go along. The top bar asked it that first way and the Job panel asked
 * the estimate (`parts === 0`), while the comment above both calls to `jobPhase` said
 * they were the same source. On a bed with the layers off, one said "ready" and the
 * other "nothing".
 *
 * Asked of the design rather than of the estimate, so it needs nothing fetched and
 * cannot change its mind halfway through a recalculation.
 */
export function burnsNothing(
	operations: { output: boolean; element_ids: string[] }[]
): boolean {
	return !operations.some((op) => op.output && op.element_ids.length > 0);
}

/**
 * Why a shape burns, or why it does not.
 *
 * Three surfaces answer this question about the same shape: the chip in the
 * selection card, the drawing in the Job tab and the pre-flight's layer table. They
 * answered it three ways and the middle one answered it wrongly — a shape in a
 * layer with "burn along" off was reported as "in no layer that burns", which is
 * what the app calls a shape nobody assigned. Two different mistakes with two
 * different repairs, said in one sentence.
 *
 * So the decision is taken here, once, and every surface words the answer it gets:
 *
 * - `noLayer`   — in no layer at all (or only in layers that no longer exist).
 * - `layerOff`  — in layers, and every one of them has "burn along" off.
 * - `burns`     — in at least one layer that burns.
 *
 * A layer the design no longer has does not count: an element can keep an id of a
 * deleted operation, and a shape in nothing but such ids is loose, not switched off.
 * That is the same rule `strokeFor` uses to draw it dotted grey.
 */
export type BurnVerdict = 'burns' | 'noLayer' | 'layerOff';

export function burnVerdict(
	operationIds: string[] | null | undefined,
	operations: { id: string; output: boolean }[]
): BurnVerdict {
	const known = (operationIds ?? [])
		.map((id) => operations.find((op) => op.id === id))
		.filter((op): op is { id: string; output: boolean } => Boolean(op));
	if (!known.length) return 'noLayer';
	return known.some((op) => op.output) ? 'burns' : 'layerOff';
}

/**
 * Is this drawing what is burning, in the place where it burns? Then the bed may show the
 * progress on it. Not on another sheet, not once the drawing has changed, and not when a zero
 * point, a tile or a series has the machine burn something else or somewhere else: a faint
 * shape promises that it still comes, and a dark line lies where nothing burned.
 */
export function burnsThis(path: { steps?: PathStep[]; work?: string } | null, design: Design | null): boolean {
	if (!design?.work || path?.work !== design.work) return false;
	const plan = burnBox(path.steps ?? []);
	if (!plan) return false;
	const drawn = [Infinity, Infinity, -Infinity, -Infinity];
	for (const element of design.elements) {
		if (element.hidden || !element.bounds) continue;
		if (burnVerdict(element.operation_ids, design.operations) !== 'burns') continue;
		element.bounds.forEach((v, i) => (drawn[i] = (i < 2 ? Math.min : Math.max)(drawn[i], v / design.units_per_mm)));
	}
	const burns = [plan.x, plan.y, plan.x + plan.w, plan.y + plan.h];
	return burns.every((edge, i) => Math.abs(edge - drawn[i]) <= SAME_PLACE_MM);
}
/** A wobble lies up to its radius around its line; a zero point is mostly further off. */
const SAME_PLACE_MM = 2;

/**
 * What the next burn leaves out, or burns beside the material, for the Burn tab.
 *
 * `sheet` only when the work goes in tiles: then the server counts everything past the
 * bed, and what misses the sheet is measured here.
 */
export function leftOut(design: Design | null, offSheet: string[], sheet: { width: number; height: number } | null) {
	const layers = design?.operations ?? [];
	const loose: string[] = [];
	const off: string[] = [];
	const names = new Set<string>();
	const beside: string[] = [];
	const perMm = design?.units_per_mm ?? 1;
	for (const element of design?.elements ?? []) {
		if (element.hidden) continue;
		const parts = burnedParts(element);
		const verdict = burnVerdict([...(parts.outline ?? []), ...parts.lines], layers);
		if (verdict === 'noLayer') loose.push(element.id);
		if (verdict === 'layerOff') {
			off.push(element.id);
			for (const id of element.operation_ids ?? []) names.add(id);
		}
		if (sheet && element.bounds && verdict === 'burns') {
			const [x0, y0, x1, y1] = element.bounds.map((v) => v / perMm);
			if (outsideFrame({ x: x0, y: y0, width: x1 - x0, height: y1 - y0 }, sheet, 0.05)) beside.push(element.id);
		}
	}
	return {
		loose,
		off,
		offLayers: layers.filter((op) => names.has(op.id) && !op.output),
		beside: sheet ? beside : offSheet
	};
}

/**
 * The colours the strip under the canvas shows.
 *
 * The palette first, in its own order — those ten are what you draw in — and behind
 * it every layer colour the palette does not know. An imported SVG brings its own
 * colours, and a layer in one of those had no swatch at all while the swatches beside
 * it were carrying layer numbers and speeds. A strip that says which layer it is
 * about may not leave a layer out.
 *
 * The cells of a test grid are left out on purpose: they are layers in the engine,
 * but not layers you draw in.
 */
export function stripColours(
	palette: string[],
	operations: { color?: string | null; grid?: unknown }[]
): string[] {
	const shown = palette.map((c) => c.trim().toLowerCase());
	const seen = new Set(shown);
	for (const op of operations) {
		if (op.grid) continue;
		const colour = (op.color ?? '').trim().toLowerCase();
		// The engine gives the layer it makes for a hatch no colour: blue, wholly transparent.
		if (!colour || /^#[0-9a-f]{6}00$/.test(colour) || seen.has(colour)) continue;
		seen.add(colour);
		shown.push(colour);
	}
	return shown;
}

/**
 * The ink that suits a layer colour — black or white, whichever is furthest away.
 *
 * The number on a layer chip was fixed at --on-color, so always white. On yellow
 * (--layer-3) that is 1.58:1 and then you simply cannot read the digit. Give this the
 * colour that is on the chip, and that is `readable()` of the layer's own: the list, the
 * strip, the swatches, the Job tab and the bed all show that one. They did not: the strip
 * and the swatches carried the raw colour, so one orange layer was two oranges on one
 * screen and the picker marked none of its swatches as the current one.
 */
export function inkOn(colour: string): string {
	const own = parseColour(colour);
	if (!own) return 'var(--on-color)';
	const white = contrast(own, [255, 255, 255]);
	const black = contrast(own, [0, 0, 0]);
	return white >= black ? 'var(--on-color)' : 'var(--void)';
}

/**
 * The layer number as it appears everywhere in the app (gap J7).
 *
 * One source, because this number occurs in three places: the chip in the layer
 * list, the label beside the shape on the canvas and the chip in the preflight. If
 * those drifted, the safety net for colour blindness would point at the wrong layer
 * — worse than no number.
 */
export function layerNumber(
	design: { operations?: DesignOperation[] } | null | undefined,
	operationId: string | null | undefined
): number | null {
	if (!design?.operations || !operationId) return null;
	const index = drawnLayers(design.operations).findIndex((o) => o.id === operationId);
	return index < 0 ? null : index + 1;
}

/**
 * The layers you draw in — the list the number above counts over.
 *
 * A test grid's cells are layers in the engine and not layers you draw in: the panel
 * folds them away under the board's own row, the pre-flight counts past them and the
 * palette leaves them out of the strip. The library's "Apply to" counted over the raw
 * list instead, and then a 4 x 4 board made the same layer "5" in the panel and
 * "21" here — sixteen apart, two clicks from each other.
 *
 * So the list itself is the shared thing, not the filter written out again: every
 * surface that numbers, offers or counts layers takes it from here.
 */
export function drawnLayers<T extends { grid?: unknown }>(operations: T[]): T[] {
	return operations.filter((o) => !o.grid);
}

/**
 * How a layer is named where it is not standing in its own row.
 *
 * In the layer list the number is on the chip and the name beside it, so the row
 * needs no wording. Everywhere else — the library's "Apply to", the Layer submenu,
 * the palette's tooltip — the two have to travel together in one string, because a
 * bare name does not tell two layers called "Engrave" apart, and that is the
 * first-time user's ordinary case: draw in a colour that has no layer yet.
 */
export function layerNamed(number: number, label: string): string {
	return t('layer.named', { n: number, label });
}

/** Does this bounding box (in mm) stick out of a frame of `width × height`? */
export function outsideFrame(
	box: { x: number; y: number; width: number; height: number },
	frame: { width: number; height: number },
	slack = 0.5
): boolean {
	return (
		box.x < -slack ||
		box.y < -slack ||
		box.x + box.width > frame.width + slack ||
		box.y + box.height > frame.height + slack
	);
}

/**
 * Is the sheet itself larger than the bed?
 *
 * Then work beyond the edge of the bed is no mistake but work for the next tile. The bed,
 * the Edit tab and the Burn tab all ask it here: they gave three answers, and "make it
 * smaller" was one of them.
 */
export function needsTiles(
	sheet: { width: number; height: number } | null | undefined,
	bed: { width: number; height: number } | null | undefined
): boolean {
	return Boolean(
		sheet && bed && outsideFrame({ x: 0, y: 0, width: sheet.width, height: sheet.height }, bed)
	);
}

/** The bridges the selection has, as one answer. */
export type BridgeSummary = {
	/** Does at least one shape in the selection carry bridges at all? */
	carries: boolean;
	/** Does every shape that can carry them have them? */
	has: boolean;
	/** Do the shapes disagree about their bridges? Then a number typed here levels them. */
	mixed: boolean;
	/** The count and length they agree on, or the default when there are none yet. */
	count: number;
	lengthMm: number;
	/**
	 * The shortest contour in the selection, in millimetres.
	 *
	 * The shortest one, because that is the shape the API's bound trips over first: the
	 * bridges may take at most half the path, and refusing is per shape.
	 */
	shortestMm: number;
	/** How many shapes in the selection can carry bridges at all. */
	shapes: number;
	/**
	 * Do those shapes all have the same contour length?
	 *
	 * The read-back sentence binds on the shortest contour, which is right — that is the
	 * one the API's bound trips over first — but it may then only claim to be about *one*
	 * shape when they are all the same size. Measured with a 200 mm rectangle and a
	 * 125.7 mm circle selected: the sentence said "a contour of 125.7 mm" and the
	 * rectangle went unmentioned.
	 */
	sameContour: boolean;
	/**
	 * The explicit places, when there is one shape and its bridges are not simply spread
	 * evenly. `null` for the even spread — then the count says everything and a list of
	 * percentages would only be noise.
	 */
	places: number[] | null;
};

/** The default bridge, the same one the API and the menu row use: four of two millimetres. */
export const DEFAULT_BRIDGES = { count: 4, lengthMm: 2 };

export function bridgeSummary(elements: DesignElement[]): BridgeSummary {
	const carriers = elements.map((element) => element.bridges).filter(Boolean) as NonNullable<
		DesignElement['bridges']
	>[];
	if (!carriers.length)
		return {
			carries: false,
			has: false,
			mixed: false,
			count: DEFAULT_BRIDGES.count,
			lengthMm: DEFAULT_BRIDGES.lengthMm,
			shortestMm: 0,
			shapes: 0,
			sameContour: true,
			places: null
		};

	const withBridges = carriers.filter((b) => b.count > 0);
	const first = withBridges[0] ?? null;
	const mixed =
		withBridges.length !== carriers.length ||
		carriers.some(
			(b) => b.count !== carriers[0].count || Math.abs(b.length_mm - carriers[0].length_mm) > 0.001
		);

	// One shape, and its places are not the even spread the count would give: then the
	// panel shows the places, because the count alone would be a lie about where they are.
	let places: number[] | null = null;
	if (carriers.length === 1 && first) {
		const even = Array.from(
			{ length: first.count },
			(_, i) => Math.round(((i + 0.5) * 100) / first.count * 10000) / 10000
		);
		const same = first.positions_percent.every((v, i) => Math.abs(v - even[i]) < 0.01);
		if (!same) places = first.positions_percent;
	}

	return {
		carries: true,
		has: withBridges.length > 0,
		mixed,
		count: first?.count ?? DEFAULT_BRIDGES.count,
		lengthMm: first?.length_mm ?? carriers[0].length_mm ?? DEFAULT_BRIDGES.lengthMm,
		shortestMm: Math.min(...carriers.map((b) => b.path_length_mm)),
		shapes: carriers.length,
		// A tenth of a millimetre, because that is the precision the sentence prints in: two
		// contours that round to the same number are the same contour to the reader.
		sameContour: carriers.every(
			(b) => Math.abs(b.path_length_mm - carriers[0].path_length_mm) < 0.05
		),
		places
	};
}

/**
 * Do the bridges on this shape do anything — is it in a layer that cuts?
 *
 * Bridges are gaps in a cut, so in an engrave or a raster layer, and on a shape in no
 * layer at all, they change nothing that comes out of the machine. The panel keeps the
 * fields and says that instead of hiding them: hiding the control would hide the reason
 * with it, and then somebody looks for bridges on an engraving and concludes the app
 * cannot do them.
 *
 * The question is asked per shape, because a selection can disagree with itself: with the
 * rectangle in Outline and the rectangle in Fine lines both selected, one answer for the
 * pair read "so these 2 shapes come loose the moment the cut closes", true of one of the
 * two. A caller that speaks about several shapes counts the answers rather than folding
 * them into one.
 *
 * A layer a shape names that is not in `operations` is answered `true`: the panel only
 * says "not in a cut layer" about layers it has actually looked at, because a sentence
 * about a layer nobody could read would be the false one all over again.
 */
export function elementCuts(element: DesignElement, operations: DesignOperation[]): boolean {
	const ids = element.operation_ids ?? [];
	if (!ids.length) return false;
	const own = operations.filter((operation) => ids.includes(operation.id));
	if (!own.length) return true;
	return own.some((operation) => operation.type === 'op cut');
}

const REFRESH_SIGNALS = new Set(['tree_changed', 'rebuild_tree', 'element_property_update']);

export function isDesignSignal(code: string) {
	return REFRESH_SIGNALS.has(code);
}

export class DesignStore {
	design = $state<Design | null>(null);
	loading = $state(false);
	selectedIds = $state<string[]>([]);
	/**
	 * A preview while dragging, in mm. The canvas writes it, the top bar and status
	 * bar read it — that is how the coordinates keep up while you drag, without a
	 * command going to the engine per mouse move.
	 */
	preview = $state<{ x: number; y: number; width: number; height: number } | null>(null);
	/** Set by the page to make the URL follow the selection. */
	onSelect: ((ids: string[]) => void) | null = null;

	/** The read under way and the one after it; deliberately not `$state` — see #read(). */
	#reading: Promise<void> | null = null;
	#next: Promise<void> | null = null;

	get elements() {
		return this.design?.elements ?? [];
	}

	/** Are there unsaved changes? */
	get dirty() {
		return this.design?.dirty ?? false;
	}

	/**
	 * Has the first `/api/design` answered?
	 *
	 * Until it has, `design` is `null` and every question below answers as if the bed
	 * were empty — `isEmpty` true, `burnsNothing` true, no elements, no operations.
	 * Four surfaces stated that as a fact about a document they had not read yet
	 * (`tests/design-not-loaded.test.ts` holds the measurement), so each of them asks
	 * this first and says nothing until it is true. Showing nothing is honest; a
	 * count of zero over a full bed is not.
	 */
	get loaded() {
		return this.design !== null;
	}

	get isEmpty() {
		return this.elements.length === 0;
	}

	/** Nothing that will burn — see `burnsNothing`. Not the same as `isEmpty`. */
	get burnsNothing() {
		return burnsNothing(this.operations);
	}

	get selected(): DesignElement | null {
		return this.elements.find((e) => e.id === this.selectedIds[0]) ?? null;
	}

	get selectedId(): string | null {
		return this.selectedIds[0] ?? null;
	}

	get selectedElements(): DesignElement[] {
		return this.elements.filter((e) => this.selectedIds.includes(e.id));
	}

	isSelected(id: string) {
		return this.selectedIds.includes(id);
	}

	/**
	 * A group is one thing. Click a member and you get the whole group — otherwise
	 * you drag a single square out of a test grid.
	 */
	#expand(id: string): string[] {
		const element = this.elements.find((e) => e.id === id);
		if (!element?.group_id || element.group_id === this.entered) return [id];
		return this.elements.filter((e) => e.group_id === element.group_id).map((e) => e.id);
	}

	/**
	 * The group whose shapes are picked one by one, after a double-click on one of them. Over
	 * as soon as anything outside it, or nothing, is chosen.
	 */
	entered = $state<string | null>(null);

	/**
	 * One shape out of its group. False when there is nothing to enter: no group, already in
	 * it, or a test grid, whose squares mean nothing once they have been moved apart.
	 */
	enter(id: string): boolean {
		const group = this.elements.find((e) => e.id === id)?.group_id;
		if (!group || group === this.entered) return false;
		const members = this.elements.filter((e) => e.group_id === group).map((e) => e.id);
		if (this.operations.some((op) => op.grid && op.element_ids.some((m) => members.includes(m))))
			return false;
		this.entered = group;
		this.selectedIds = [id];
		this.onSelect?.(this.selectedIds);
		return true;
	}

	#stayInside(ids: string[]) {
		if (!this.entered) return;
		const inside = (id: string) =>
			this.elements.find((e) => e.id === id)?.group_id === this.entered;
		if (!ids.length || !ids.every(inside)) this.entered = null;
	}

	select(id: string | null) {
		this.#stayInside(id ? [id] : []);
		const next = id ? this.#expand(id) : [];
		if (same(next, this.selectedIds)) return;
		this.selectedIds = next;
		this.onSelect?.(this.selectedIds);
	}

	/**
	 * Several elements at once, from a drag box for instance.
	 *
	 * Not select() followed by toggle(): the second would immediately remove a group
	 * the first had just added, which made a drag box over a group look as if it
	 * selected nothing.
	 */
	selectMany(ids: string[]) {
		this.#stayInside(ids);
		const expanded = new Set<string>();
		for (const id of ids) this.#expand(id).forEach((member) => expanded.add(member));
		const next = [...expanded];
		if (same(next, this.selectedIds)) return;
		this.selectedIds = next;
		this.onSelect?.(this.selectedIds);
	}

	/** Shift-click: add, or take away again. */
	toggle(id: string) {
		this.#stayInside([...this.selectedIds, id]);
		const members = this.#expand(id);
		const inside = members.every((m) => this.selectedIds.includes(m));
		this.selectedIds = inside
			? this.selectedIds.filter((x) => !members.includes(x))
			: [...this.selectedIds, ...members.filter((m) => !this.selectedIds.includes(m))];
		this.onSelect?.(this.selectedIds);
	}

	/** What the user sees right now: the drag preview, otherwise the selection. */
	get liveBox() {
		return this.preview ?? this.selectedSize;
	}

	/**
	 * The bounding box of the whole selection in mm. With several elements that is
	 * the joint box — exactly what the engine works on during a resize too.
	 */
	get selectedSize(): { x: number; y: number; width: number; height: number } | null {
		const perMm = this.design?.units_per_mm;
		const boxes = this.selectedElements.map((e) => e.bounds).filter(Boolean);
		if (!perMm || boxes.length === 0) return null;
		const x0 = Math.min(...boxes.map((b) => b![0]));
		const y0 = Math.min(...boxes.map((b) => b![1]));
		const x1 = Math.max(...boxes.map((b) => b![2]));
		const y1 = Math.max(...boxes.map((b) => b![3]));
		return {
			x: x0 / perMm,
			y: y0 / perMm,
			width: (x1 - x0) / perMm,
			height: (y1 - y0) / perMm
		};
	}

	get operations() {
		return this.design?.operations ?? [];
	}

	/**
	 * The colour per operation: its own, otherwise a fixed layer colour in order.
	 *
	 * The engine sometimes hands over a colour with alpha (`#0000ff00`, fully
	 * transparent) for an operation that was never drawn. That is unusable as a layer
	 * colour — then we take the palette colour in order.
	 */
	colorFor(operationId: string | null): string {
		const operations = this.operations;
		const index = operations.findIndex((o) => o.id === operationId);
		if (index < 0) return 'var(--text-2)';
		const own = operations[index].color;
		const usable = own && !/^#[0-9a-f]{6}0{2}$/i.test(own.trim());
		return readable(usable ? own : LAYER_COLORS[index % LAYER_COLORS.length]);
	}

	/**
	 * Layers you do not want to see for a moment (decision B4).
	 *
	 * "Visible" is something other than "burns along". Keeping an alignment box on
	 * the canvas without burning it is a standard trick; with one switch for both
	 * that is impossible. `output` lives in the engine and therefore survives
	 * everything — this is a way of looking and stays here.
	 *
	 * Deliberately not kept in localStorage: layer ids are handed out per document
	 * and reused, so a stored list could make the wrong layer invisible in the next
	 * design. A shape that has vanished for no visible reason is a worse evil than
	 * clicking the eye again.
	 */
	hiddenLayers = $state<string[]>([]);

	isLayerHidden(operationId: string) {
		return this.hiddenLayers.includes(operationId);
	}

	toggleLayer(operationId: string) {
		this.hiddenLayers = this.isLayerHidden(operationId)
			? this.hiddenLayers.filter((id) => id !== operationId)
			: [...this.hiddenLayers, operationId];
	}

	/**
	 * How an element is drawn on the bed.
	 *
	 * In MeerK40t one element can sit in more than one operation (the engine
	 * classifies automatically by colour). So "the layer" strictly speaking does not
	 * exist — which is why the topmost one counts, as with overlapping layers in any
	 * other drawing program.
	 *
	 * An element without a layer is drawn dotted grey: that is not a missing colour
	 * but a warning. Such a shape does not get burned.
	 */
	strokeFor(element: {
		operation_ids?: string[];
		operation_id?: string | null;
		fill?: string | null;
	}): {
		color: string;
		dashed: boolean;
		/** The layer is set to "does not burn": visible, but not burned. */
		dimmed: boolean;
		/** False when *every* layer of this element is set to hidden. */
		visible: boolean;
		/**
		 * The shape is burned as an area, not as a line (gap R1).
		 *
		 * Where on a cut or engrave layer the head follows the contour, a grid
		 * layer sweeps the *area* away. Showing that as an outline is not merely less
		 * pretty — it is a different result from what comes out of the machine.
		 *
		 * Two conditions, because both decide what burns: the layer has to be a grid
		 * layer *and* the shape has to have a fill. A shape without a fill burns only
		 * its outline in a grid layer too — measured in
		 * `test_an_unfilled_shape_burns_its_outline_and_not_its_middle` — so that one
		 * stays a line here.
		 */
		filled: boolean;
	} {
		const loose = {
			color: 'var(--text-2)',
			dashed: true,
			dimmed: false,
			visible: true,
			filled: false
		};
		const ids = element.operation_ids?.length
			? element.operation_ids
			: element.operation_id
				? [element.operation_id]
				: [];
		if (!ids.length) return loose;
		const order = this.operations;
		// The topmost layer is the first in the tree, not the first in the list the
		// element happened to be given. Hidden layers do not count towards the colour:
		// otherwise a layer you cannot see decides how it looks.
		let best = -1;
		let exists = false;
		for (const id of ids) {
			const i = order.findIndex((o) => o.id === id);
			if (i < 0) continue;
			exists = true;
			if (this.isLayerHidden(id)) continue;
			if (best < 0 || i < best) best = i;
		}
		if (!exists) return loose;
		// In a layer, but in no visible one: then we do not draw it.
		if (best < 0) return { ...loose, dashed: false, visible: false };
		return {
			color: this.colorFor(order[best].id),
			// Dashed is what the machine skips: in no layer, or in one that is off.
			dashed: !order[best].output,
			dimmed: !order[best].output,
			visible: true,
			filled: order[best].type === 'op raster' && Boolean(element.fill)
		};
	}

	/** Goes up on every reload; the canvas hangs it on image URLs so that an edited
	 *  image does not come out of the browser cache. */
	revision = $state(0);

	/** The palette with its memory; `null` as long as it has not loaded yet. */
	palette = $state<PaletteInfo | null>(null);

	/**
	 * What a layer can do on *this* machine (decision B11).
	 *
	 * Only what the driver knows reaches the screen — the same rule as with the Z
	 * axis. Everything off by default: better a switch that is briefly absent than a
	 * switch that does nothing.
	 */
	layerCapabilities = $state<{ air_assist: boolean; z_step: boolean }>({
		air_assist: false,
		z_step: false
	});

	async loadCapabilities() {
		try {
			const response = await fetch('/api/design/capabilities');
			if (response.ok) this.layerCapabilities = await response.json();
		} catch {
			// Unreachable is not the same as "cannot do it", but the screen has to show
			// something — and then rather nothing than a dead switch.
		}
	}

	/** The layer number as the chip shows it; see `layerNumber` (gap J7). */
	numberFor(operationId: string | null): number | null {
		return layerNumber(this.design, operationId);
	}

	/** What a new layer of this colour starts with, for the selection or for new work. */
	startsWith(color: string): PaletteMemory | null {
		const wanted = color.trim().toLowerCase();
		const found = this.palette?.colors.find((c) => c.color === wanted);
		return (this.selectedIds.length ? found?.memory : found?.drawn) ?? null;
	}

	/** The layer that carries this colour now, if there is one. Of two the one in hand. */
	layerWithColor(color: string): DesignOperation | null {
		const wanted = color.trim().toLowerCase();
		const same = this.operations.filter(
			(o) => !o.grid && (o.color ?? '').trim().toLowerCase() === wanted
		);
		return same.find((o) => o.id === this.palette?.default_layer) ?? same[0] ?? null;
	}

	/** The last question asked: choosing a material asks three in a row. */
	#palettes = 0;
	async loadPalette() {
		const mine = ++this.#palettes;
		try {
			const response = await fetch('/api/design/palette');
			if (!response.ok) return;
			const palette = await response.json();
			if (mine === this.#palettes) this.palette = { ...palette, ...this.#taken };
		} catch {
			// No memory is not a fault: the strip works without it too.
		}
	}

	/** The layer chosen for new work, for as long as the server has not heard of it. */
	#taken: { default_color: string; default_layer: string } | null = null;
	#telling: Promise<unknown> = Promise.resolve();

	/**
	 * New work goes to this layer from now on: on the screen at once, and then to the server.
	 *
	 * What the server says in between is from before. Measured without that, after Add
	 * layer: in 5 of 12 the row in hand went to the old layer and back. One after the other,
	 * and only the last: the arrow keys go faster than an answer.
	 */
	newWorkIn(layer: string, color: string, tell: () => Promise<boolean>) {
		if (!this.palette) return;
		const taken = (this.#taken = { default_color: color, default_layer: layer });
		this.palette = { ...this.palette, ...taken };
		this.#telling = this.#telling.then(async () => {
			if (this.#taken !== taken) return;
			await tell();
			if (this.#taken !== taken) return;
			this.#taken = null;
			await this.loadPalette();
		});
	}

	/**
	 * Read the design again. Signals arrive in bursts; one reload per burst is enough.
	 *
	 * Who calls this while a read is under way gets the *next* one, and its promise is
	 * kept when that has landed. It used to come back at once: whoever changed a layer and
	 * waited for the reload then read the design from before the change, whenever a signal
	 * of the server had just started one. Measured in the Layers tab, once in about eight
	 * times: the focus did not go to the layer just added, and a moved layer was announced
	 * under its old number.
	 */
	load(): Promise<void> {
		if (!this.#reading) {
			this.#reading = this.#read().finally(() => (this.#reading = null));
			return this.#reading;
		}
		this.#next ??= this.#reading.then(() => {
			this.#next = null;
			return this.load();
		});
		return this.#next;
	}

	async #read() {
		// The lock is deliberately *not* `$state`. It used to be `this.loading`, and
		// that turned every `$effect` calling load() into a loop: the effect reads
		// `loading` as a dependency, load() sets it to true, the effect is thereby
		// invalidated and calls again — and once it goes back to false, once more. One
		// drawn shape was enough to start it, and after that it never stopped: measured
		// 300 to 430 requests per second to /api/design, even after the work had been
		// thrown away again. A plain field is not tracked and breaks the circle.
		// Measurement: `node gauntlet/canvas-lus.mjs`.
		this.loading = true;
		try {
			const response = await fetch('/api/design');
			if (response.ok) {
				const was = this.design?.work;
				this.design = await response.json();
				this.revision += 1;
				// Another project or sheet uses the same ids over again: what was in hand
				// there is not what lies here.
				if (otherBed(was, this.design?.work)) {
					this.selectedIds = [];
					this.entered = null;
				}
				// Selections that a change made disappear are let go; ids that are still
				// there stay.
				const alive = new Set(this.elements.map((e) => e.id));
				const kept = this.selectedIds.filter((id) => alive.has(id));
				if (kept.length !== this.selectedIds.length) this.selectedIds = kept;
				// Nothing of it in hand any more, by an undo for instance.
				if (this.entered && !this.selectedElements.some((e) => e.group_id === this.entered))
					this.entered = null;
				// The memory follows the tree: an adjusted speed is at once what that
				// colour "does now", including in the strip under the canvas.
				void this.loadPalette();
				// And what the machine can do: switching machines changes which switches
				// belong in a layer row (decision B11).
				void this.loadCapabilities();
			}
		} catch {
			// No connection card: the status bar already reports that; do nothing here.
		} finally {
			this.loading = false;
		}
	}
}

/** Is this another project or sheet? See `Document.work` for what is in there. */
export function otherBed(was: string | undefined, now: string | undefined) {
	if (!was || !now) return false;
	const [, bed, , , sheet] = was.split('.');
	const [, bedNow, , , sheetNow] = now.split('.');
	// A sheet nobody asked for yet is `None`, and may be the same one.
	return bed !== bedNow || (sheet !== sheetNow && ![sheet, sheetNow].includes('None'));
}

function same(a: string[], b: string[]) {
	return a.length === b.length && a.every((v, i) => v === b[i]);
}
