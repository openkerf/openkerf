/**
 * Projects: the name rule is the API's rule, and the menu is in order.
 *
 * The name rule lives twice — `projects.svelte.ts:cleanName` and
 * `openkerf_api/projects.py:clean_name` — so the two are run against each other, the
 * way `upload-name.test.ts` does for the machine name. Without a Python the comparison
 * is skipped, not faked.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { cleanName, reservedName, sameName, typedName } from '../src/lib/projects.svelte.ts';
import { projectMenu, KEYS, type Context, type Handlers, type MenuItem } from '../src/lib/actions.ts';

const here = dirname(fileURLToPath(import.meta.url));
const ROOT = join(here, '..', '..');

const NAMES = [
	'  Kastje groot ', 'a/b', '../etc', '.hidden', 'naïve', 'x'.repeat(80), '   ', 'box_1-2.v3',
	'Doos: nr. 1?', 'Café', 'Doosje vóór Zoë', 'Naambord (2)', "Kerst '26", '日本', 'e\u0301e\u0301n',
	'end. ', 'end...', '. .x', 'a\u0000b\u001fc\u007fd\u0085e\u2028f\u202eg\ufeffh', 'a\\b*c"d<e>f|g',
	'😀'.repeat(70), `${'y'.repeat(59)} z`, `${'y'.repeat(59)}.z`, '\u00a0nbsp\u00a0', '\u3000wide\u3000',
	'\ud800half', 'ﬁn', 'CON', 'tab\there'
];
const RESERVED = ['CON', 'con.txt', 'nul', 'LPT1', 'com9.a.b', 'COM¹', 'CONSOLE', 'com10', 'x.con', 'aux ', 'prn .x'];
const PAIRS = [
	['Kastje', 'kastje'], ['Caf\u00e9', 'CAFE\u0301'], ['Kast', 'Kastje'], ['ÅNGSTRÖM', 'ångström'], ['a', 'á']
];

test('the name rule on the screen', () => {
	assert.equal(cleanName('  Kastje groot '), 'Kastje groot');
	for (const name of ['Café', 'Doosje vóór Zoë', 'Naambord (2)', "Kerst '26", '日本'])
		assert.equal(cleanName(name), name);
	assert.equal(cleanName('a/b'), 'ab');
	assert.equal(cleanName('.hidden'), 'hidden');
	assert.equal(cleanName('x'.repeat(80)).length, 60);
	assert.equal(cleanName('   '), '');
});

test('while typing, a space or a dot at the end is a beginning', () => {
	assert.equal(typedName('Doosje '), 'Doosje ');
	assert.equal(typedName('v1.'), 'v1.');
	assert.equal(typedName('a/b?'), 'ab');
});

test('the screen and the API have one rule for names', (t) => {
	const python = [
		process.env.OPENKERF_PYTHON,
		join(ROOT, '.venv', 'bin', 'python'),
		join(ROOT, 'meerk40t', '.venv-nogui', 'bin', 'python')
	].find((path) => path && existsSync(path));
	if (!python) {
		if (process.env.OK_REQUIRE_PYTHON) assert.fail('no interpreter (OPENKERF_PYTHON) and OK_REQUIRE_PYTHON is set');
		return t.skip('no interpreter; the first test still holds');
	}
	const script =
		'import json,sys;sys.path.insert(0,"api");' +
		'from openkerf_api.projects import clean_name,same_name,_RESERVED;' +
		'n,r,p=json.loads(sys.argv[1]);' +
		'print(json.dumps([[clean_name(x) for x in n],[bool(_RESERVED.match(x)) for x in r],[same_name(*x) for x in p]]))';
	const theirs = JSON.parse(
		execFileSync(python, ['-c', script, JSON.stringify([NAMES, RESERVED, PAIRS])], { cwd: ROOT, encoding: 'utf8' })
	);
	assert.deepEqual(
		[NAMES.map(cleanName), RESERVED.map(reservedName), PAIRS.map(([a, b]) => sameName(a, b))],
		theirs
	);
});

const CTX = {
	count: 0, inGroup: false, lockedCount: 0, isImage: false, isText: false, isCropped: false, filled: false,
	bridges: { carries: false, has: false }, clipboard: 0, busy: false, offline: false, may: true,
	layers: [], sheets: [], snap: true, layerNumbers: false, empty: false, project: true,
	splittable: { shapes: 0, pieces: 0 }, under: [], columns: [], once: false
} as unknown as Context;
const H = new Proxy({}, { get: () => () => {} }) as Handlers;

const rows = (ctx: Context) => projectMenu(ctx, H).flatMap((group) => group.items);
const flat = (ctx: Context) =>
	rows(ctx)
		.filter((row): row is MenuItem => row !== 'separator')
		.flatMap((row) => ('items' in row ? [row, ...row.items] : [row]));

test('the project menu is in order and its rows carry their shortcuts', () => {
	assert.deepEqual(
		rows(CTX).map((row) => (row === 'separator' ? '---' : row.label)),
		['New', 'Open…', 'Save', 'Save a copy…', 'Previous versions…', '---', 'Add a design…', 'Export']
	);
	const out = rows(CTX).at(-1);
	assert.ok(out && out !== 'separator' && 'items' in out);
	assert.deepEqual(out.items.map((row) => row.label), ['OpenKerf project', 'This sheet as SVG']);
	assert.equal(KEYS.open, 'mod+o');
	assert.equal(KEYS.save, 'mod+s');
	assert.equal(KEYS.saveAs, 'mod+shift+s');
});

test('without a token every order that writes says why', () => {
	for (const row of flat({ ...CTX, may: false })) {
		if (['project.export', 'project.download', 'sheet.export'].includes(row.id))
			assert.equal(row.off, undefined, 'exporting only reads');
		else assert.ok(row.off, `${row.id} is silent about the missing token`);
	}
});

test('previous versions wait for a project', () => {
	assert.ok(flat({ ...CTX, project: false }).find((row) => row.id === 'project.versions')?.off);
});
