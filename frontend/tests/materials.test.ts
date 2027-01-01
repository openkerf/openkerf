/**
 * What is in the laser: the choices, the pictures and the setting that belongs to a layer.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import { knownSetting, settingFor } from '../src/lib/layers.ts';
import { materialChoices, materialLook, materialPaint, powerGap } from '../src/lib/materials.ts';

const TABLE = JSON.parse(
	readFileSync(new URL('../../api/tests/known_settings.json', import.meta.url), 'utf8')
);
const SEED = JSON.parse(
	readFileSync(new URL('../../api/openkerf_api/starter_seed.json', import.meta.url), 'utf8')
);

for (const one of TABLE.cases)
	test(`the setting of a layer, as the server has it: ${one.name}`, () => {
		const presets = one.presets.map((p: object) => ({ ...TABLE.preset, ...p }));
		const sheet = one.sheet ?? { material_id: 7, thickness_mm: 3 };
		const found = settingFor(one.layer, sheet, 1, presets);
		assert.equal(found?.preset.id ?? null, one.want);
		if (found) assert.equal(found.kind, one.worth);
		const layer = { type: one.layer, speed: 1, power: 1, passes: 1 };
		assert.equal(knownSetting(layer, sheet, 1, presets)?.preset.id ?? null, one.want);
	});

const preset = (material_id: number, thickness_mm: number | null, last_used_at: string | null = null, machine_id = 1) =>
	({ material_id, thickness_mm, last_used_at, machine_id }) as never;
const common = (name: string, material_id: number | null, ids: string[]) => ({
	name, material_id, ids, synonyms: [], thicknesses: [3, 4], power_watt: 80
});

test('what the library holds comes first, the last used one in front', () => {
	const choices = materialChoices(
		[{ id: 1, name: 'Acrylaat' }, { id: 2, name: 'Berken' }, { id: 3, name: 'Kurk' }],
		[preset(1, 3), preset(1, 3), preset(2, 6, '2026-12-01'), preset(2, null), preset(1, 5, '2026-12-09', 2)],
		1,
		[common('Leer', null, ['a']), common('MDF', null, ['b', 'c']), common('Vilt', null, [])]
	);
	assert.deepEqual(choices.map((c) => c.name), ['Berken', 'Acrylaat', 'Kurk', 'MDF', 'Leer']);
	assert.deepEqual(choices.map((c) => c.thicknesses), [[6], [3], [], [3, 4], [3, 4]]);
	assert.deepEqual(choices.map((c) => c.fetch), [null, null, null, 'MDF', 'Leer']);
});

test('starting values go to a material without settings, and never beside somebody’s own', () => {
	const known = [common('Berkentriplex', 2, ['a'])];
	const empty = materialChoices([{ id: 2, name: 'Birch plywood' }], [], 1, known);
	assert.deepEqual(empty, [{ id: 2, name: 'Birch plywood', thicknesses: [3, 4], fetch: 'Berkentriplex' }]);
	const filled = materialChoices([{ id: 2, name: 'Birch plywood' }], [preset(2, 6)], 1, known);
	assert.deepEqual(filled[0].fetch, null);
});

test('every material of the starting set has a picture of its own', () => {
	const names = SEED.presets.map((p: { material: string }) => p.material);
	assert.ok(names.length > 20);
	for (const name of new Set<string>(names)) assert.notEqual(materialLook(name), 'unknown', name);
	assert.equal(materialLook('Zirkonium'), 'unknown');
	assert.equal(materialLook(null), 'unknown');
});

test('acrylic takes its colour from its name, and every colour is there', () => {
	const tokens = readFileSync(new URL('../src/lib/tokens.css', import.meta.url), 'utf8');
	const known = { 'Acrylaat zwart': 'acrylic-black', 'Red acrylic': 'acrylic-red', 'Plexiglas blauw 3 mm': 'acrylic-blue',
		'Acrylaat (gegoten)': 'acrylic', 'Red oak': 'wood', Berkentriplex: 'wood', Grijsbord: 'cardboard', Zirkonium: 'unknown' };
	for (const [name, paint] of Object.entries(known)) {
		assert.equal(materialPaint(name), paint, name);
		assert.match(tokens, new RegExp(`--mat-${paint}:`), paint);
	}
});

test('another laser counts from a tenth more or less', () => {
	assert.equal(powerGap(80, 50), 'stronger');
	assert.equal(powerGap(40, 50), 'weaker');
	assert.equal(powerGap(52, 50), null);
	assert.equal(powerGap(80, null), null);
});
