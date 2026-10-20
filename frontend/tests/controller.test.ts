/**
 * Reading a Ruida controller: what a value shows, and who may ask.
 *
 * Run: `node --test frontend/tests/controller.test.ts`
 *
 * Three promises are pinned here. Every readable entry in `ruida/memory.py` has a label
 * in the reader's language — read from the Python table itself, so a new address
 * without a label fails here and not on a screen. A value whose unit is not certain is
 * never converted: it is the controller's own integer with the marker, because a power
 * limit that may be per cent or per mille is the number a conversion gets wrong by ten.
 * And the gate says no Ruida before anything else, so a K40 owner is told the true
 * reason rather than "connect first".
 *
 * English, because no reactive module is loaded here — the path the static build takes.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import {
	GROUPS,
	PARAMETER_LABEL,
	controllerRefusal,
	duration,
	missingReason,
	parameterLabel,
	refusalTone,
	shownValue,
	warningText,
	type ControllerParameter
} from '../src/lib/controller.ts';
import { canvasMenu, type Context, type Handlers } from '../src/lib/actions.ts';
import { en } from '../src/lib/i18n/en.ts';

const here = dirname(fileURLToPath(import.meta.url));
const MEMORY = join(here, '..', '..', 'api', 'openkerf_api', 'ruida', 'memory.py');

/** The readable keys of the table, worked out from the Python source. */
function readableKeys(): string[] {
	const source = readFileSync(MEMORY, 'utf8');
	const keys: string[] = [];
	for (const m of source.matchAll(/Entry\("([a-z0-9_.]+)"/g)) keys.push(m[1]);
	// The per-axis and per-laser blocks are built by functions; their keys are f-strings.
	const axis = [...source.matchAll(/Entry\(f"\{k\}\.([a-z_]+)"/g)].map((m) => m[1]);
	for (const name of ['x', 'y', 'z', 'u'])
		for (const field of axis) if (field !== 'range') keys.push(`${name}.${field}`);
	const laser = [...source.matchAll(/Entry\(f"laser\{number\}\.([a-z_]+)"/g)].map((m) => m[1]);
	for (const n of [1, 2]) for (const field of laser) keys.push(`laser${n}.${field}`);
	// The locks are never read, so they have no label.
	return keys.filter((key) => !key.startsWith('lock.'));
}

test('every readable entry of the address table has a label in the catalogue', () => {
	const keys = readableKeys();
	assert.equal(keys.length, 70, `memory.py has ${keys.length} readable entries, not 70`);
	const missing = keys.filter((key) => !(key in PARAMETER_LABEL));
	assert.deepEqual(missing, [], `no label for: ${missing.join(', ')}`);
	const extra = Object.keys(PARAMETER_LABEL).filter((key) => !keys.includes(key));
	assert.deepEqual(extra, [], `labels for keys memory.py does not have: ${extra.join(', ')}`);
	for (const key of Object.values(PARAMETER_LABEL)) assert.ok(key in en, `${key} is not in en.ts`);
});

test('every group the API sends has a heading, and identity is drawn on its own', () => {
	const source = readFileSync(MEMORY, 'utf8');
	const groups = /GROUPS = \(([^)]*)\)/.exec(source)![1].match(/"([a-z_0-9]+)"/g)!.map((g) => g.slice(1, -1));
	const ours = GROUPS.map((g) => g.id);
	assert.deepEqual(
		groups.filter((g) => g !== 'identity' && !ours.includes(g)),
		[],
		'a group the setup page would leave out'
	);
});

const base: ControllerParameter = {
	key: 'work.x_range',
	group: 'work_area',
	label: 'X range',
	address: '0x026',
	wire: '00 26',
	decoder: 'u35',
	raw: 320000,
	value: 320000,
	unit: 'µm',
	unit_certain: true,
	unit_candidates: [],
	confidence: 'verified',
	access: 'vendor',
	missing: null
};

test('a certain length is shown in millimetres, a speed in mm/s', () => {
	assert.deepEqual(
		{ ...shownValue(base) },
		{ text: '320', unit: 'mm', measured: true, candidates: [], missing: null }
	);
	assert.equal(shownValue({ ...base, value: 1500, raw: 1500 }).text, '1.5');
	assert.equal(shownValue({ ...base, value: 50, raw: 50 }).text, '0.05');
	const speed = shownValue({ ...base, unit: 'µm/s', value: 300000, raw: 300000 });
	assert.equal(`${speed.text} ${speed.unit}`, '300 mm/s');
	const accel = shownValue({ ...base, unit: 'µm/s²', value: 3000000, raw: 3000000 });
	assert.equal(`${accel.text} ${accel.unit}`, '3,000 mm/s²');
});

test('an uncertain unit is the raw integer with the marker, never converted', () => {
	const power = shownValue({
		...base,
		unit: null,
		unit_certain: false,
		unit_candidates: ['%', '‰'],
		value: 800,
		raw: 800
	});
	assert.equal(power.measured, false);
	assert.equal(power.text, '800');
	assert.equal(power.unit, '');
	assert.deepEqual(power.candidates, ['%', '‰']);
});

test('a bit field and a version string are shown as they came', () => {
	assert.equal(shownValue({ ...base, decoder: 'hex', value: '0x82', unit: null }).text, '0x82');
	assert.equal(shownValue({ ...base, decoder: 'string', value: 'RDC6442S-V1', unit: null }).text, 'RDC6442S-V1');
});

test('a count has no unit, and a missing value is a dash with its reason', () => {
	const jobs = shownValue({ ...base, unit: 'count', value: 1234, raw: 1234 });
	assert.equal(jobs.text, '1,234');
	assert.equal(jobs.unit, '');
	const gone = shownValue({ ...base, value: null, raw: null, missing: 'skipped' });
	assert.equal(gone.text, '—');
	assert.equal(gone.missing, 'skipped');
	assert.equal(missingReason('skipped').short, 'Not asked');
	assert.equal(missingReason('deadline').short, 'Out of time');
	// An unknown reason from a newer server is still a reason, not a blank.
	assert.equal(missingReason('later').short, 'No answer');
});

test('seconds read as hours and minutes', () => {
	// The unit words are Intl's own ("hrs" in en-GB, "uur" in Dutch); the numbers are ours.
	assert.match(duration(3_400_000), /^944 \S+ 26 \S+$/);
	assert.match(duration(125), /^2 min/);
	assert.match(duration(40), /^40 s/);
});

test('labels come from the catalogue by key, the API English only as a fallback', () => {
	assert.equal(parameterLabel({ key: 'x.max_speed', label: 'X maximum speed' }), 'X max speed');
	assert.equal(parameterLabel({ key: 'new.thing', label: 'A new thing' }), 'A new thing');
});

test('the second-client warning is said with its numbers', () => {
	const said = warningText({
		code: 'controller.secondClient',
		message: 'English',
		unanswered: 12,
		asked: 70
	});
	assert.match(said!, /12 of 70 questions/);
	assert.equal(warningText(null), null);
});

test('the gate says no Ruida first, then the token, then the line', () => {
	assert.equal(controllerRefusal(undefined, true), en['reason.controller.notRuida']);
	assert.equal(controllerRefusal({ ruida: false, connected: true }, false), en['reason.controller.notRuida']);
	assert.equal(controllerRefusal({ ruida: true, connected: false }, false), en['reason.needsToken']);
	assert.equal(controllerRefusal({ ruida: true, connected: false }, true), en['reason.controller.notConnected']);
	assert.equal(controllerRefusal({ ruida: true, connected: true }, true), undefined);
	assert.equal(controllerRefusal({ ruida: true, connected: true }, true, true), en['transport.noServer']);
});

test('a busy line is amber, a failed one red', () => {
	assert.equal(refusalTone('controller.busyBurning'), 'warn');
	assert.equal(refusalTone('controller.notConnected'), 'warn');
	assert.equal(refusalTone('controller.interrupted'), 'danger');
	assert.equal(refusalTone(null), 'danger');
});

test('the canvas menu offers the window and says why when it cannot', () => {
	const ctx = { may: true, offline: false, controller: { ruida: true, connected: true } } as Context;
	const handlers = new Proxy({}, { get: () => () => {} }) as Handlers;
	const row = (c: Partial<Context>) =>
		canvasMenu({ ...ctx, ...c } as Context, handlers, null)
			.flatMap((g) => g.items)
			.find((item) => item !== 'separator' && item.id === 'controller-files');
	assert.ok(row({}), 'no "On the machine" row in the canvas menu');
	assert.equal((row({}) as { off?: string }).off, undefined);
	assert.equal((row({ controller: undefined }) as { off?: string }).off, en['reason.controller.notRuida']);
});
