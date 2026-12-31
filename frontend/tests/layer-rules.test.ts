/**
 * The rules the Layers panel reads, and the words it says them in.
 *
 * Run: `node --test frontend/tests/layer-rules.test.ts`.
 *
 * Plain functions in `layers.ts`, so the row, the edit area and this file read one rule:
 * what a layer's second line says, when a cut stands before an engraving, which setting of
 * the library belongs to a layer, and which layer the edit area is on.
 *
 * `knownSetting` is the one that has to be strict. "Tested on this material" beside a
 * value that was tested on 4 mm, on another laser or by nobody at all is a sentence that
 * costs somebody a sheet, so every one of those cases is a line here.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
	chosenLayer,
	colourForNewWork,
	currentLayer,
	cutsBeforeEngraving,
	kindRefusal,
	knownSetting,
	layerLabel,
	layerOutOfOrder,
	rowStatus,
	sameLayer
} from '../src/lib/layers.ts';
import type { Preset } from '../src/lib/library.svelte.ts';
import { bindLanguage } from '../src/lib/i18n/core.ts';
import { en } from '../src/lib/i18n/en.ts';
import { nl } from '../src/lib/i18n/nl.ts';

// ── what the second line of a row says ───────────────────────────────────────

test('off wins over empty, empty over hidden, hidden over normal', () => {
	assert.equal(rowStatus({ output: false, element_ids: [] }, true), 'off');
	assert.equal(rowStatus({ output: false, element_ids: ['a'] }, false), 'off');
	assert.equal(rowStatus({ output: true, element_ids: [] }, true), 'empty');
	assert.equal(rowStatus({ output: true, element_ids: ['a'] }, true), 'hidden');
	assert.equal(rowStatus({ output: true, element_ids: ['a'] }, false), 'normal');
});

// ── the order ────────────────────────────────────────────────────────────────

const layer = (type: string, output = true, element_ids = ['a']) => ({ type, output, element_ids });

test('a cut before an engraving is the wrong order, the other way round is not', () => {
	assert.equal(cutsBeforeEngraving([layer('op cut'), layer('op engrave')]), true);
	assert.equal(cutsBeforeEngraving([layer('op engrave'), layer('op cut')]), false);
	assert.equal(cutsBeforeEngraving([]), false);
});

test('a layer that burns nothing cannot be in the wrong place', () => {
	assert.equal(cutsBeforeEngraving([layer('op cut', false), layer('op engrave')]), false);
	assert.equal(cutsBeforeEngraving([layer('op cut', true, []), layer('op engrave')]), false);
	assert.equal(cutsBeforeEngraving([layer('op cut'), layer('op engrave', false)]), false);
	assert.equal(cutsBeforeEngraving([layer('op cut'), layer('op engrave', true, [])]), false);
	// A cut that is off, and a second one behind it that does burn.
	assert.equal(
		cutsBeforeEngraving([layer('op cut', false), layer('op cut'), layer('op raster')]),
		true
	);
});

test('dots, areas and images are engravings too', () => {
	for (const type of ['op dots', 'op raster', 'op image'])
		assert.equal(cutsBeforeEngraving([layer('op cut'), layer(type)]), true, type);
});

test('the whole-list order knows when sorting would change something', () => {
	assert.equal(layerOutOfOrder([{ type: 'op raster' }, { type: 'op engrave' }, { type: 'op cut' }]), false);
	assert.equal(layerOutOfOrder([{ type: 'op engrave' }, { type: 'op raster' }]), true);
	assert.equal(layerOutOfOrder([{ type: 'op cut' }]), false);
});

// ── the setting the library knows ────────────────────────────────────────────

const MACHINE = 1;
const SHEET = { material_id: 1, thickness_mm: 3 };
const CUT = { type: 'op cut', speed: 12, power: 650, passes: 1, dpi: null as number | null };

const preset = (over: Partial<Preset> = {}): Preset => ({
	id: 1,
	material_id: 1,
	material_name: 'Birch plywood',
	machine_id: MACHINE,
	machine_name: 'KH-5030',
	thickness_mm: 3,
	operation: 'snijden',
	speed_mm_s: 14,
	power_percent: 60,
	passes: 1,
	air_assist: false,
	focus_offset_mm: 0,
	source: 'testraster',
	tested: (over.source ?? 'testraster') === 'testraster',
	note: '',
	grid_id: null,
	grid_photo: null,
	last_used_at: null,
	...over
});

test('without a machine, a material or a thickness there is no known setting', () => {
	assert.equal(knownSetting(CUT, SHEET, null, [preset()]), null);
	assert.equal(knownSetting(CUT, null, MACHINE, [preset()]), null);
	assert.equal(knownSetting(CUT, { material_id: null, thickness_mm: 3 }, MACHINE, [preset()]), null);
	assert.equal(knownSetting(CUT, { material_id: 1, thickness_mm: null }, MACHINE, [preset()]), null);
	assert.ok(knownSetting(CUT, SHEET, MACHINE, [preset()]), 'and with all three there is');
});

test('a setting for something else is not a setting for this', () => {
	const none = (over: Partial<Preset>, why: string) =>
		assert.equal(knownSetting(CUT, SHEET, MACHINE, [preset(over)]), null, why);
	none({ thickness_mm: null }, 'no thickness of its own');
	none({ machine_id: 2 }, 'another machine, also when it has the same name');
	none({ machine_id: null }, 'no machine at all: nobody knows where it was measured');
	none({ material_id: 2 }, 'another material');
	none({ thickness_mm: 4 }, '4 mm on a 3 mm sheet');
	none({ thickness_mm: 3.02 }, 'more than a hundredth apart');
	none({ operation: 'graveren-vector' }, 'an engraving on a cut layer');
	assert.ok(knownSetting(CUT, SHEET, MACHINE, [preset({ thickness_mm: 3.005 })]), 'within a hundredth');
});

test('the operation goes through the table the library already has', () => {
	const kinds: [string, string, boolean][] = [
		['op raster', 'graveren-raster', true],
		['op image', 'graveren-raster', true],
		['op engrave', 'graveren-vector', true],
		['op engrave', 'markeren', true],
		['op dots', 'markeren', true],
		['op dots', 'snijden', false]
	];
	for (const [type, operation, known] of kinds)
		assert.equal(
			knownSetting({ ...CUT, type }, SHEET, MACHINE, [preset({ operation })]) !== null,
			known,
			`${operation} on ${type}`
		);
});

test('only a test grid is called tested', () => {
	const kind = (source: Preset['source'], tested = source === 'testraster') =>
		knownSetting(CUT, SHEET, MACHINE, [preset({ source, tested })])?.kind;
	assert.equal(kind('testraster'), 'tested');
	assert.equal(kind('testraster', false), 'own', 'off a board, and changed since');
	assert.equal(kind('handmatig'), 'own');
	assert.equal(kind('geextrapoleerd'), 'starting');
	assert.equal(kind('geimporteerd'), 'starting');
	const area = (interval_mm: number | null) =>
		knownSetting({ ...CUT, type: 'op raster' }, SHEET, MACHINE, [
			preset({ operation: 'graveren-raster', interval_mm })
		])?.kind;
	assert.equal(area(0.1), 'tested');
	assert.equal(area(null), 'own', 'an area without its line spacing: nobody knows how it was burned');
});

test('tested wins over own over starting, and then the one used last', () => {
	const best = (presets: Preset[]) => knownSetting(CUT, SHEET, MACHINE, presets)?.preset.id;
	const own = preset({ id: 2, source: 'handmatig', last_used_at: '2026-12-01T10:00:00' });
	const guess = preset({ id: 3, source: 'geimporteerd', last_used_at: '2026-12-20T10:00:00' });
	assert.equal(best([guess, own, preset({ id: 1 })]), 1);
	assert.equal(best([guess, own]), 2);
	assert.equal(best([guess]), 3);
	assert.equal(
		best([
			preset({ id: 4, last_used_at: null }),
			preset({ id: 5, last_used_at: '2026-11-01T10:00:00' }),
			preset({ id: 6, last_used_at: '2026-12-01T10:00:00' })
		]),
		6
	);
});

test('a layer that already has the values says so', () => {
	const inUse = (over: Partial<typeof CUT>, p: Partial<Preset> = {}) =>
		knownSetting({ ...CUT, speed: 14, power: 600, passes: 1, ...over }, SHEET, MACHINE, [preset(p)])
			?.inUse;
	assert.equal(inUse({}), true);
	assert.equal(inUse({ speed: 14.005 }), true);
	assert.equal(inUse({ speed: 14.1 }), false);
	// The engine counts per mille, the library per cent.
	assert.equal(inUse({ power: 60 }), false);
	assert.equal(inUse({ power: 600.9 }), true);
	assert.equal(inUse({ power: 610 }), false);
	assert.equal(inUse({ passes: 2 }), false);
	assert.equal(inUse({ passes: null as never }), true, 'no passes written is one pass');
	assert.equal(inUse({ passes: 3 }, { passes: 3 }), true);
	assert.equal(inUse({ speed: null as never }), false);
});

test('the line spacing of an area setting is part of what is in use', () => {
	const area = (dpi: number | null, over: Partial<Preset> = {}) =>
		knownSetting({ type: 'op raster', speed: 14, power: 600, passes: 1, dpi }, SHEET, MACHINE, [
			preset({ operation: 'graveren-raster', interval_mm: 0.1, ...over })
		])?.inUse;
	assert.equal(area(254), true);
	assert.equal(area(500), false, 'tested at 0.1 mm is not 500 dpi');
	assert.equal(area(500, { interval_mm: null }), true, 'no spacing, so nothing to compare');
	assert.equal(knownSetting({ ...CUT, speed: 14, power: 600 }, SHEET, MACHINE, [preset({ interval_mm: 0.1 })])?.inUse, true, 'a cut has no lines');
});

// ── the name a layer goes by ─────────────────────────────────────────────────

test('a layer nobody named shows its kind in the reader’s language, a typed name stays', () => {
	bindLanguage(() => 'nl');
	try {
		assert.equal(layerLabel({ type: 'op cut', label: 'Cut' }), 'Snijden');
		assert.equal(layerLabel({ type: 'op cut', label: 'Rand' }), 'Rand');
		// The word for another kind is not the server's name for this one, so it was typed.
		assert.equal(layerLabel({ type: 'op engrave', label: 'Cut' }), 'Cut');
	} finally {
		bindLanguage(() => 'en');
	}
	assert.equal(layerLabel({ type: 'op cut', label: 'Cut' }), 'Cut');
});

test('a kind that cannot hold what is in the layer says why', () => {
	assert.equal(kindRefusal('cut', ['elem path', 'elem rect']), undefined);
	assert.equal(kindRefusal('cut', []), undefined);
	assert.equal(kindRefusal('dots', []), undefined);
	assert.equal(kindRefusal('dots', ['elem point']), undefined);
	assert.equal(kindRefusal('dots', ['elem path']), 'panel.kind.off.shapes');
	assert.equal(kindRefusal('cut', ['elem path', 'elem image']), 'panel.kind.off.image');
	assert.equal(kindRefusal('engrave', ['elem image']), 'panel.kind.off.image');
	assert.equal(kindRefusal('raster', ['elem image', 'elem path']), undefined);
	assert.equal(kindRefusal('raster', ['elem point']), 'panel.kind.off.points');
});

// ── which layer the edit area is on ──────────────────────────────────────────

test('the chosen layer stays, and a layer that is gone is never shown', () => {
	const ids = ['L1', 'L2', 'L3'];
	assert.equal(chosenLayer('L2', ids, []), 'L2');
	assert.equal(chosenLayer('L2', ids, ['L3']), 'L2');
	// Gone: the first layer of the selection in burn order, not in the order it was given.
	assert.equal(chosenLayer('L9', ids, ['L3', 'L2']), 'L2');
	assert.equal(chosenLayer('L9', ids, ['L8']), 'L1');
	assert.equal(chosenLayer('L9', ids, []), 'L1');
	assert.equal(chosenLayer(null, ids, []), 'L1');
	assert.equal(chosenLayer('L1', [], ['L1']), null);
	// Without a choice or a selection it is the layer new work goes to.
	assert.equal(chosenLayer(null, ids, [], 'L3'), 'L3');
	assert.equal(chosenLayer(null, ids, ['L2'], 'L3'), 'L2');
	assert.equal(chosenLayer(null, ids, [], 'L9'), 'L1');
});

test('the current layer is the one in the colour for new work, and choosing one makes it so', () => {
	const layers = [
		{ id: 'A', type: 'op cut', color: '#FF0000' },
		{ id: 'B', type: 'op raster', color: '#00ff00' },
		{ id: 'C', type: 'op engrave', color: '#ff0000' },
		{ id: 'P', type: 'op image', color: '#0000ff' }
	];
	const forNew = (default_color: string | null, default_layer: string | null = null) =>
		currentLayer(layers, { default_color, default_layer });
	assert.equal(forNew('#ff0000'), 'A');
	assert.equal(forNew('#ff0000', 'C'), 'C', 'two in one colour: the one that was chosen');
	assert.equal(forNew('#ff0000', 'B'), 'A');
	assert.equal(forNew('#123456'), null, 'no layer yet');
	assert.equal(currentLayer(layers, null), null);
	assert.equal(colourForNewWork(layers[1], 'A'), '#00ff00');
	assert.equal(colourForNewWork(layers[2], 'A')?.toLowerCase(), '#ff0000', 'the other one in that colour');
	assert.equal(colourForNewWork(layers[0], 'A'), null, 'already');
	assert.equal(colourForNewWork(layers[3], 'A'), null, 'nothing is drawn into a photo layer');
	assert.equal(colourForNewWork(null, 'A'), null);
});

test('an id that has been handed out again is not the same layer', () => {
	// Undo throws the engine's ids away and numbers again, so "L2" may be another layer
	// a moment later. A number typed for the first one may not land on the second.
	const a = { id: 'L2', type: 'op cut', label: 'Outline', color: '#e5484d', element_ids: ['e1'] };
	assert.equal(sameLayer(a, { ...a }), true);
	assert.equal(sameLayer(a, { ...a, id: 'L3' }), false);
	assert.equal(sameLayer(a, { ...a, type: 'op engrave' }), false);
	assert.equal(sameLayer(a, { ...a, label: 'Caption' }), false);
	assert.equal(sameLayer(a, { ...a, color: '#0090ff' }), false);
	assert.equal(sameLayer(a, { ...a, element_ids: ['e2'] }), false);
	assert.equal(sameLayer(a, undefined), false);
});

// ── the words ────────────────────────────────────────────────────────────────

/** Every text of a catalogue, the plural forms apart. */
function texts(catalogue: Record<string, unknown>): [string, string][] {
	return Object.entries(catalogue).flatMap(([key, value]) =>
		typeof value === 'string'
			? [[key, value] as [string, string]]
			: Object.values(value as Record<string, string>).map((v) => [key, v] as [string, string])
	);
}

/**
 * Where "raster" may stand in Dutch: the test board and the snap grid, and nowhere else.
 *
 * By key and not by looking for "testraster" in the sentence: a message about a board may
 * well say "dit raster" after naming it, and a message about a layer may name a board.
 */
const BOARD_OR_SNAP = [
	'testgrid.', // the test-grid window
	'grid.', // drawing a board
	'result.', // reading a burned board back
	'count.testGrids',
	'panel.grid.', // a board's row and its cells
	'panel.dropAll.gridsStay',
	'reason.testGridLayer',
	'action.snap', // the snap grid
	'explain.testGrid',
	'import.', // "op een testraster gebrand"
	'library.', // the evidence behind a setting
	'source.verified',
	'source.starting',
	'source.changed',
	'sheetMat.noPresets',
	'sheetMat.noCommon',
	'api.material.noSettings',
	'api.library.starter.noMaterial',
	'starter.', // starting values against values burned on a board
	'ux.grid.', // the test-grid window as well
	'burn.ask.notKept', // "Een testraster laat zien welke waarden wel werken"
	'job.grid.', // the Burn tab, about the test grid on its way through the machine
	'layer.grid.', // the names of the layers a test grid brings along
	'setup.done.layer.body',
	'api.layer.gridCell',
	'api.layer.mergeGridCell',
	'api.library.grid.', // refusals of the test grid itself
	'api.library.photo.', // reading a burned board back
	'api.library.starter.nothingSuits' // "Brand een testraster"
];

test('in Dutch "raster" is a test board or the snap grid, never a kind of layer', () => {
	const wrong = texts(nl)
		.filter(([key]) => !BOARD_OR_SNAP.some((prefix) => key.startsWith(prefix)))
		.filter(([, text]) => /raster(laag|lagen|en|t)?\b/i.test(text))
		.map(([key, text]) => `${key}: ${text}`);
	assert.deepEqual(wrong, [], `\n${wrong.join('\n')}\n`);
	// And the exempt ones do not speak of a raster *layer* either.
	const layers = texts(nl)
		.filter(([, text]) => /raster(laag|lagen)\b/i.test(text))
		.map(([key, text]) => `${key}: ${text}`);
	assert.deepEqual(layers, [], `\n${layers.join('\n')}\n`);
});

test('in English no layer is called a raster layer', () => {
	const wrong = texts(en)
		.filter(([, text]) => /raster layers?/i.test(text))
		.map(([key, text]) => `${key}: ${text}`);
	assert.deepEqual(wrong, [], `\n${wrong.join('\n')}\n`);
});

test('the four kinds carry the agreed names in both languages', () => {
	const names = (c: Record<string, unknown>) =>
		['cut', 'engrave', 'raster', 'dots', 'engraveShort', 'rasterShort'].map((k) => c[`panel.kind.${k}`]);
	assert.deepEqual(names(en), ['Cut', 'Engrave lines', 'Engrave area', 'Dots', 'Lines', 'Area']);
	assert.deepEqual(names(nl), ['Snijden', 'Lijn graveren', 'Vlak graveren', 'Punten', 'Lijn', 'Vlak']);
});
