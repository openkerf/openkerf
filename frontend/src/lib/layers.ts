/**
 * The rules of the layer list.
 *
 * Plain functions, so the row, the edit area under the list and the tests read the same
 * rule. The first two came with the report "I cannot delete layers that have objects in
 * them": cleaning up after an import is moving a layer's shapes into the layer they
 * belong with, and only then letting the layer go.
 */
import type { DesignElement, DesignOperation } from './design.svelte.ts';
import type { Preset } from './library.svelte.ts';
import { t, withMark, type MessageKey } from './i18n/core.ts';

type Layer = Pick<DesignOperation, 'id' | 'type' | 'color' | 'element_ids'>;

/**
 * The layer a layer's shapes most likely belong in: the same kind and the same
 * colour first (what an import that split one colour over two layers leaves), then
 * the same kind, then the first other layer. `null` when there is no other layer.
 */
export function mergeTarget(layer: Layer, others: Layer[]): string | null {
	const candidates = others.filter((o) => o.id !== layer.id);
	const colour = (c: string | null) => (c ?? '').toLowerCase().slice(0, 7);
	return (
		candidates.find((o) => o.type === layer.type && colour(o.color) === colour(layer.color))?.id ??
		candidates.find((o) => o.type === layer.type)?.id ??
		candidates[0]?.id ??
		null
	);
}

/**
 * How many of the layer's shapes are in no other layer — the ones that would stop
 * burning if the layer went without moving them. A shape can sit in several layers;
 * those stay where they also are.
 */
export function shapesOnlyIn(
	layer: Pick<DesignOperation, 'id' | 'element_ids'>,
	elements: Pick<DesignElement, 'id' | 'operation_ids'>[]
): number {
	const inLayer = new Set(layer.element_ids);
	return elements.filter(
		(e) => inLayer.has(e.id) && e.operation_ids.every((id) => id === layer.id)
	).length;
}

/**
 * The four kinds a layer can be, as the engine and our routes call them.
 *
 * An image layer (`op image`) has no choice of its own: the engine makes that itself
 * when an image is placed. It engraves an area, so that is what it is called.
 */
export type LayerKind = 'cut' | 'engrave' | 'raster' | 'dots';

export function layerKind(type: string): LayerKind {
	const kind = String(type).replace(/^op /, '');
	return kind === 'image' ? 'raster' : (kind as LayerKind);
}

/** The name of a kind, everywhere the same: the row, the edit area, the menus, the library. */
export function kindKey(type: string) {
	return (
		({
			cut: 'panel.kind.cut',
			engrave: 'panel.kind.engrave',
			raster: 'panel.kind.raster',
			dots: 'panel.kind.dots'
		} as const)[layerKind(type)] ?? 'panel.kind.layerNoun'
	);
}

/** The short name, where four stand beside each other or something else follows it. */
export function shortKindKey(type: string) {
	return (
		({
			cut: 'panel.kind.cut',
			engrave: 'panel.kind.engraveShort',
			raster: 'panel.kind.rasterShort',
			dots: 'panel.kind.dots'
		} as const)[layerKind(type)] ?? 'panel.kind.layerNoun'
	);
}

/** What the server calls a layer nobody named (`Drawing.LAYER_NAMES`). */
const UNNAMED: Record<string, string> = {
	'op cut': 'Cut',
	'op engrave': 'Engrave',
	'op raster': 'Raster',
	'op image': 'Image',
	'op dots': 'Dots'
};

/** Has nobody given this layer a name of its own? */
export function unnamed(layer: { type?: string | null; label: string }): boolean {
	return !!layer.type && UNNAMED[layer.type] === layer.label;
}

/** The layers a test grid brings along, by the name the server stores (`testgrid.py`). */
const GRID_LAYERS = {
	'Board labels': 'layer.grid.labels',
	'Board code': 'layer.grid.code',
	'Test board cut-out': 'layer.grid.cutout'
} as const;

/** A layer nobody named that burns only a hatch or a wobble (`design.EFFECT_NAMES`). */
const EFFECT_LAYERS: Record<string, MessageKey> = { Hatch: 'layer.hatch', Wobble: 'layer.wobble' };

/** Is this one of the layers a test grid brings along beside its squares? */
export function isGridLayer(layer: { label: string }): boolean {
	return Object.hasOwn(GRID_LAYERS, layer.label);
}

/**
 * The name of a layer, wherever a layer is named.
 *
 * A layer nobody named carries the server's English word for its kind, and that word
 * stood between Dutch ones as if somebody had typed it. On screen such a layer is called
 * its kind, in the reader's language; what is stored stays as it is. Somebody who types
 * "Cut" as a name cannot be told from somebody who typed nothing, and reads "Snijden".
 */
export function layerLabel(layer: { type?: string | null; label: string }): string {
	if (isGridLayer(layer)) return t(GRID_LAYERS[layer.label as keyof typeof GRID_LAYERS]);
	if (Object.hasOwn(EFFECT_LAYERS, layer.label)) return t(EFFECT_LAYERS[layer.label]);
	if (unnamed(layer)) return t(kindKey(layer.type!));
	return TESTED.test(layer.label) ? layer.label.replaceAll(/\d+\.\d+/g, withMark) : layer.label;
}

/** The name `testgrid.py` stores for the layer of a square: "12.5 mm/s · 40%", "0.05mm · 40%". */
const TESTED = /^\d+(\.\d+)?( mm\/s|mm|%) · \d+(\.\d+)?( mm\/s|mm|%)$/;

/**
 * Why a layer holding these shapes cannot become this kind, or nothing.
 *
 * The engine keeps per kind what it takes (`_allowed_elements_dnd`) and drops the rest
 * without a word: an image layer turned into a cut was an empty cut layer, with the image
 * on the bed in no layer at all.
 */
export function kindRefusal(kind: LayerKind, shapes: string[]) {
	const holds = (type: string) => shapes.includes(type);
	if (kind === 'dots')
		return shapes.some((type) => type !== 'elem point') ? ('panel.kind.off.shapes' as const) : undefined;
	if (holds('elem point')) return 'panel.kind.off.points' as const;
	if (kind === 'raster') return undefined;
	if (holds('elem image')) return 'panel.kind.off.image' as const;
	if (holds('elem text')) return 'panel.kind.off.text' as const;
	return undefined;
}

/** The fields of the edit area somebody types in. */
export type LayerField = 'label' | LayerNumber;
export type LayerNumber = 'speed' | 'power' | 'passes' | 'dpi' | 'overscan' | 'zstep';

/**
 * The numbers of a layer: what it is called in a PATCH, what it is now, and what it may
 * be. A number outside that goes back without a word: zero mm/s is a head standing still
 * with the laser on, and only the overscan and the drop have a meaning at zero.
 */
export const LAYER_NUMBERS: Record<
	LayerNumber,
	{ patch: string; now: (op: DesignOperation) => number | null; may: (value: number) => boolean }
> = {
	speed: { patch: 'speed', now: (op) => op.speed, may: (v) => v > 0 },
	// 0–1000 in the engine, per cent on the screen.
	power: { patch: 'power_percent', now: (op) => (op.power == null ? null : op.power / 10), may: (v) => v > 0 },
	passes: { patch: 'passes', now: (op) => op.passes || 1, may: (v) => v > 0 },
	// Photos in one layer can differ; then there is no one number to show.
	dpi: { patch: 'dpi', now: (op) => op.dpi ?? (op.type === 'op image' ? null : 500), may: (v) => v > 0 },
	overscan: { patch: 'overscan_mm', now: (op) => parseFloat(op.overscan ?? '0.5') || 0, may: (v) => v >= 0 },
	zstep: { patch: 'z_step_mm', now: (op) => op.z_step_mm ?? 0, may: () => true }
};

/** What the second line of a row says instead of the kind alone. */
export type RowStatus = 'off' | 'empty' | 'hidden' | 'normal';

/**
 * One state per row, the one that matters most: a layer that is off burns nothing
 * whatever is in it, an empty one burns nothing either, and a hidden one does burn while
 * the canvas does not show it.
 */
export function rowStatus(
	layer: { output: boolean; element_ids: string[] },
	hidden: boolean
): RowStatus {
	if (!layer.output) return 'off';
	if (!layer.element_ids.length) return 'empty';
	return hidden ? 'hidden' : 'normal';
}

/** A kind that marks the surface and leaves the sheet in one piece. */
const ENGRAVES = new Set(['op engrave', 'op raster', 'op image', 'op dots']);

/**
 * Does something get cut loose before it is engraved?
 *
 * Only layers that burn count: a cut that is off or empty drops nothing out of the
 * sheet, and an engraving that is off or empty cannot miss its place.
 */
export function cutsBeforeEngraving(
	layers: { type: string; output: boolean; element_ids: string[] }[]
): boolean {
	const burning = layers.filter((l) => l.output && l.element_ids.length);
	const cut = burning.findIndex((l) => l.type === 'op cut');
	return cut >= 0 && burning.slice(cut + 1).some((l) => ENGRAVES.has(l.type));
}

/**
 * The same order as the server (`Drawing.BURN_ORDER`): first what touches the surface,
 * cutting last. Here only to know whether sorting would change anything; the sorting
 * itself happens in the engine.
 */
const BURN_ORDER: Record<string, number> = {
	'op image': 0,
	'op raster': 1,
	'op engrave': 2,
	'op dots': 3,
	'op cut': 4
};

export function layerOutOfOrder(layers: { type: string }[]): boolean {
	const ranks = layers.map((l) => BURN_ORDER[l.type] ?? 99);
	return ranks.some((rank, i) => i > 0 && rank < ranks[i - 1]);
}

/**
 * Which layer type belongs to which operation.
 *
 * Putting a cut preset on an engrave layer is not a typo but burned material:
 * 12 mm/s at 65% does something very different from 250 mm/s at 20%. We do not
 * block it — sometimes the user knows better — but we do say it.
 */
export const OPERATION_LAYER: Record<string, string[]> = {
	snijden: ['op cut'],
	'graveren-vector': ['op engrave'],
	'graveren-raster': ['op raster', 'op image'],
	markeren: ['op engrave', 'op dots']
};

/** The library's setting that belongs to a layer on this sheet, and what it is worth. */
export type KnownSetting = {
	preset: Preset;
	/** Burned on a test grid, typed in by the user, or carried over from somewhere else. */
	kind: 'tested' | 'own' | 'starting';
	/** The layer already has these values. */
	inUse: boolean;
};

/**
 * What a setting is worth. A measured one that was edited afterwards keeps its source and
 * is not what was burned: those are the user's own numbers (`tested`, from the server).
 */
function settingKind(preset: Preset): KnownSetting['kind'] {
	// An area setting that never noted its line spacing cannot say how densely it was
	// burned, and the Job tab does not call such a layer verified either.
	const complete = preset.operation !== 'graveren-raster' || preset.interval_mm != null;
	if (preset.tested && complete) return 'tested';
	return preset.source === 'handmatig' || preset.source === 'testraster' ? 'own' : 'starting';
}
const SETTING_RANK: Record<KnownSetting['kind'], number> = { tested: 0, own: 1, starting: 2 };

/**
 * The setting that belongs to this kind of layer on this sheet, or `null`.
 *
 * The server asks the same (`sheet_settings.py`), for the layers it makes; both keep to
 * `api/tests/known_settings.json`.
 */
export function settingFor(
	type: string,
	sheet: { material_id: number | null; thickness_mm: number | null } | null,
	machine: number | null,
	presets: Preset[]
): Omit<KnownSetting, 'inUse'> | null {
	if (machine === null || !sheet || sheet.material_id == null || sheet.thickness_mm == null) return null;
	const thickness = sheet.thickness_mm;
	return (
		presets
		.filter(
			(p) =>
				p.material_id === sheet.material_id &&
				p.machine_id === machine &&
				p.thickness_mm != null &&
				Math.abs(p.thickness_mm - thickness) <= 0.01 + 1e-9 &&
				(OPERATION_LAYER[p.operation] ?? []).includes(type)
		)
		.map((preset) => ({ preset, kind: settingKind(preset) }))
		.sort(
			(a, b) =>
				SETTING_RANK[a.kind] - SETTING_RANK[b.kind] ||
				(b.preset.last_used_at ?? '').localeCompare(a.preset.last_used_at ?? '')
		)[0] ?? null
	);
}

/**
 * What the library knows for this layer on this sheet, or `null`.
 *
 * Strict on purpose. The line that shows it says "Tested on this material", so a setting
 * without a thickness, for another thickness, for another laser or for no laser in
 * particular does not count, and neither does a sheet nobody gave a thickness.
 */
export function knownSetting(
	layer: {
		type: string;
		speed: number | null;
		power: number | null;
		passes: number | null;
		dpi?: number | null;
	},
	sheet: { material_id: number | null; thickness_mm: number | null } | null,
	/** The profile of the active machine. Not its name: two lasers can share one. */
	machine: number | null,
	presets: Preset[]
): KnownSetting | null {
	const found = settingFor(layer.type, sheet, machine, presets);
	if (!found) return null;
	const { preset } = found;
	const inUse =
		layer.speed != null &&
		layer.power != null &&
		Math.abs(layer.speed - preset.speed_mm_s) <= 0.01 + 1e-9 &&
		// The engine counts per mille, the library per cent.
		Math.abs(layer.power / 10 - preset.power_percent) <= 0.1 + 1e-9 &&
		(layer.passes || 1) === (preset.passes || 1) &&
		(settingDpi(layer.type, preset) ?? layer.dpi) === layer.dpi;
	return { ...found, inUse };
}

/**
 * The DPI that putting a setting on this layer gives it, or `null` when it leaves the
 * layer's own alone. The server's conversion (`interval_to_dpi`), which is the board's.
 */
export function settingDpi(type: string, preset: Pick<Preset, 'interval_mm'>): number | null {
	if (layerKind(type) !== 'raster' || !preset.interval_mm) return null;
	return halfToEven(25.4 / preset.interval_mm);
}

/** Python rounds a half to the even number, and one dpi apart is not the same DPI. */
function halfToEven(value: number): number {
	const down = Math.floor(value);
	return value - down === 0.5 ? down + (down % 2) : Math.round(value);
}

/**
 * The layer the edit area is on.
 *
 * The one the user chose for as long as it exists; a layer that is gone (removed, undone,
 * turned into another kind) is never shown. Then the first layer of the selection in burn
 * order, then the layer new work goes to, and otherwise the first of the list.
 */
export function chosenLayer(
	wanted: string | null,
	layerIds: string[],
	selectionLayers: string[],
	current: string | null = null
): string | null {
	if (wanted && layerIds.includes(wanted)) return wanted;
	return (
		layerIds.find((id) => selectionLayers.includes(id)) ??
		(current && layerIds.includes(current) ? current : null) ??
		layerIds[0] ??
		null
	);
}

type Inked = Pick<DesignOperation, 'id' | 'type' | 'color'>;
const ink = (colour: string | null | undefined) => (colour ?? '').trim().toLowerCase();

/** What the server says about new work: its colour, and the layer that was chosen. */
type ForNewWork = { default_color: string | null; default_layer: string | null };

/**
 * The layer new work goes to: the one that was chosen, as long as it has the colour for new
 * work, and otherwise the first in that colour. The server files a drawn shape by the same
 * rule (`Drawing.current_layer`).
 */
export function currentLayer(
	layers: Inked[],
	forNew: ForNewWork | null | undefined
): string | null {
	const wanted = ink(forNew?.default_color);
	const same = wanted ? layers.filter((op) => ink(op.color) === wanted) : [];
	return (same.find((op) => op.id === forNew?.default_layer) ?? same[0])?.id ?? null;
}

/**
 * The colour that new work gets when this layer is chosen, or null when nothing changes:
 * new work goes there already, or nothing can be drawn into it (a photo, points).
 */
export function colourForNewWork(
	layer: Inked | null | undefined,
	current: string | null
): string | null {
	if (!layer?.color || !['op cut', 'op engrave', 'op raster'].includes(layer.type)) return null;
	return layer.id === current ? null : layer.color;
}

/** What tells one layer from another, beyond an id the engine may hand out again. */
export type LayerIdentity = Pick<DesignOperation, 'id' | 'type' | 'label' | 'color' | 'element_ids'>;

/**
 * Is this still the layer a number was typed for?
 *
 * Undo throws the engine's ids away and numbers again, so an id alone is not proof. When
 * in doubt the typed number is dropped: a value on the wrong layer is burned material, a
 * dropped one is typed again.
 */
export function sameLayer(then: LayerIdentity, now: LayerIdentity | undefined): boolean {
	return (
		!!now &&
		then.id === now.id &&
		then.type === now.type &&
		then.label === now.label &&
		then.color === now.color &&
		then.element_ids.length === now.element_ids.length &&
		then.element_ids.every((id, i) => id === now.element_ids[i])
	);
}
