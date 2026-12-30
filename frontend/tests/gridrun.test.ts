/**
 * The test grid on its way through the machine (`$lib/gridrun.svelte.ts`).
 *
 * Run: `node --test frontend/tests/gridrun.test.ts`. No server, no hardware.
 *
 * It decides when the Burn tab says "test grid #7 is burned, take a photo of it". Saying
 * that about a grid that was stopped, or about one whose machine went out of reach, sends
 * somebody to photograph a board that is not there.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { compileModule } from 'svelte/compiler';
import ts from 'typescript';
import { readFileSync, writeFileSync, mkdirSync, rmSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const work = join(here, '.gridrun-tmp');

const job = { label: 'x', status: 'Running', running: true, paused: false, progress: 0.3 };
const device = (over: Record<string, unknown> = {}, spooler: Record<string, unknown> = {}) => ({
	path: 'ruida',
	connection: { state: 'connected' },
	laser_status: 'idle',
	activity: 'idle',
	...over,
	spooler: { present: true, idle: true, queue_length: 0, jobs: [], ended: null, ...spooler }
});
const burning = () => device({ activity: 'running' }, { idle: false, queue_length: 1, jobs: [job] });

/** The real module, compiled: the import of `api` and Svelte's runes need the compiler. */
async function load(name: string) {
	mkdirSync(work, { recursive: true });
	const source = readFileSync(join(here, '../src/lib/gridrun.svelte.ts'), 'utf8').replace(
		"from './api'",
		"from '../../src/lib/api.ts'"
	);
	const plain = ts.transpileModule(source, {
		compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext }
	}).outputText;
	const file = join(work, name);
	writeFileSync(file, compileModule(plain, { generate: 'server', filename: 'gridrun.svelte.js' }).js.code);
	return import(file);
}

/** The check was about the grid while the job held everything on the bed. */
test('what else burns is counted, and only layers without the grid can go off', async () => {
	try {
		const { gridRun, gridName, gridShapes, otherWork } = await load('others.js');
		const shape = (id: string, group_id: string | null = null) => ({ id, group_id });
		const elements = [
			shape('a', 'grid'), shape('b', 'grid'), shape('caption', 'grid'),
			shape('old', 'before'), shape('oldcaption', 'before'),
			shape('box'), shape('hole'), shape('off')
		];
		const layer = (id: string, element_ids: string[], grid_id: number | null = null, output = true) => ({
			id, element_ids, output, grid: grid_id === null ? null : { grid_id }
		});
		const operations = [
			layer('one', ['a'], 7), layer('two', ['b'], 7), layer('earlier', ['old'], 6),
			// The captions of every grid are in one layer.
			layer('captions', ['caption', 'oldcaption']),
			layer('cut', ['box', 'hole']), layer('engrave', ['box']), layer('not burned', ['off'], null, false)
		];
		assert.deepEqual(
			gridShapes(7, elements, operations).map((one: { id: string }) => one.id),
			['a', 'b', 'caption']
		);
		// A shape in two layers is one shape.
		assert.deepEqual(otherWork(7, elements, operations), {
			shapes: 4,
			layers: ['earlier', 'cut', 'engrave']
		});
		assert.deepEqual(otherWork(null, elements, operations), { shapes: 0, layers: [] });
		assert.equal(gridName(7, 'ZRARJCBW'), '#7 (ZRAR JCBW)');
		assert.equal(gridName(7, null), '#7');

		// Off, and on again: what could not be switched stays where it was.
		const pressed: unknown[] = [];
		gridRun.onSwitch = async (layers: string[], on: boolean) => {
			pressed.push([layers, on]);
			return on ? layers.slice(1) : layers;
		};
		gridRun.check(7);
		gridRun.asked = false;
		gridRun.others = { shapes: 2, layers: ['cut', 'engrave'] };
		await gridRun.leaveOut();
		assert.deepEqual(gridRun.leftOut, ['cut', 'engrave']);
		assert.equal(gridRun.asked, true, 'the check opens again: the job changed');
		await gridRun.putBack();
		assert.deepEqual(gridRun.leftOut, ['cut']);
		assert.deepEqual(pressed, [[['cut', 'engrave'], false], [['cut', 'engrave'], true]]);
	} finally {
		rmSync(work, { recursive: true, force: true });
	}
});

test('a test grid that has burned leads back to its photo; one that did not, does not', async () => {
	try {
		const { gridRun } = await load('gridrun.js');
		const opened: number[] = [];
		gridRun.onRead = (id: number) => opened.push(id);
		const start = () => {
			gridRun.check(7);
			gridRun.started();
		};

		// Any other job: nothing to say.
		gridRun.started();
		gridRun.status(burning(), true);
		gridRun.status(device(), true);
		assert.equal(gridRun.phase, 'check');

		start();
		assert.equal(gridRun.asked, false);
		// The status still says what it said before the press.
		gridRun.status(device(), true);
		assert.equal(gridRun.phase, 'burning', 'burned before it had begun');
		gridRun.status(burning(), true);
		gridRun.status(device(), false);
		gridRun.status(device({ connection: { state: 'disconnected' } }), true);
		assert.equal(gridRun.phase, 'burning', 'a line that is gone is not a job that is done');
		gridRun.status(device(), true);
		assert.equal(gridRun.phase, 'burned');
		gridRun.read();
		assert.deepEqual(opened, [7]);

		// Stopped at the laser itself: gone at 10 of 100 seconds, and nobody says why.
		for (const [ran, phase] of [[10, 'check'], [95, 'burned']] as const) {
			start();
			const one = { ...job, progress_basis: 'estimate', elapsed_seconds: ran, estimate_seconds: 100 };
			gridRun.status(device({ activity: 'running' }, { idle: false, queue_length: 1, jobs: [one] }), true);
			gridRun.status(device(), true);
			assert.equal(gridRun.phase, phase, `${ran} of 100 seconds`);
			gridRun.clear();
		}
		assert.equal(gridRun.id, null);

		// Broken off, and stopped.
		start();
		gridRun.status(burning(), true);
		gridRun.status(device({}, { ended: { phase: 'failed', finished: Date.now() / 1000 } }), true);
		assert.equal(gridRun.phase, 'check');
		start();
		gridRun.status(burning(), true);
		gridRun.stopped();
		gridRun.status(device(), true);
		assert.equal(gridRun.phase, 'check');

		// An ending from before this start is not about this grid.
		start();
		gridRun.status(burning(), true);
		gridRun.status(device({}, { ended: { phase: 'failed', finished: Date.now() / 1000 - 600 } }), true);
		assert.equal(gridRun.phase, 'burned');

		// Taken off the bed again: no longer on its way. Not before it has been seen there.
		gridRun.check(8);
		gridRun.onBed([]);
		assert.equal(gridRun.id, 8);
		gridRun.onBed([8]);
		gridRun.onBed([]);
		assert.equal(gridRun.id, null);
	} finally {
		rmSync(work, { recursive: true, force: true });
	}
});
