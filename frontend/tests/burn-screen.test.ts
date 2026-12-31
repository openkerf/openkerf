/**
 * How the burn screen says a job ended (`$lib/burn.svelte.ts`).
 *
 * "Done" over a job that broke off is the worst thing it could say: somebody then takes a
 * half-burned sheet out of the laser.
 */
import { after, test } from 'node:test';
import assert from 'node:assert/strict';
import { compileModule } from 'svelte/compiler';
import ts from 'typescript';
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const work = join(here, '.burn-tmp');
after(() => rmSync(work, { recursive: true, force: true }));

const job = (over = {}) => ({
	label: 'x', type: 'RuidaJob', running: true, paused: false, progress: 0.4,
	progress_basis: 'estimate', elapsed_seconds: 40, estimate_seconds: 100, ...over
});
const device = (jobs: unknown[], ended: unknown = null) =>
	({ path: 'ruida', connection: { state: 'connected' }, spooler: { idle: !jobs.length, jobs, ended } }) as never;

mkdirSync(work, { recursive: true });
const source = readFileSync(join(here, '../src/lib/burn.svelte.ts'), 'utf8')
	.replace("from './cutpath'", "from '../../src/lib/cutpath.ts'")
	.replace("from './api'", "from '../../src/lib/api.ts'")
	.replace("from './i18n/core.ts'", "from '../../src/lib/i18n/core.ts'")
	.replace("from './i18n/index.svelte'", "from './words.js'");
// The sentences are not what is tested here; the language of the browser is not there.
writeFileSync(join(work, 'words.js'), 'export const t = (key) => key; export const keep = (say) => say();');
const plain = ts.transpileModule(source, {
	compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ESNext }
}).outputText;
writeFileSync(join(work, 'burn.js'), compileModule(plain, { generate: 'server', filename: 'burn.svelte.js' }).js.code);
const { BurnScreen } = await import(join(work, 'burn.js'));

globalThis.fetch = (async () => ({ ok: true, json: async () => ({ id: 'a', state: 'ready' }) })) as never;

const running = (beside = true) => {
	const screen = new BurnScreen();
	screen.follow(device([job()]), 'a', true, beside);
	return screen;
};

test('it opens by itself beside the laser and not at a desk', () => {
	assert.equal(running(true).open, true);
	assert.equal(running(false).open, false);
});

test('it asks how it came out only after a job that ran to its end, and what is still open', async () => {
	const asks = [{ id: 'C1' }, { id: 'E1' }];
	const was = globalThis.fetch;
	globalThis.fetch = (async () => ({ ok: true, json: async () => ({ id: 'a', state: 'ready', asks }) })) as never;
	const after = async (ran: number, left: string[] | null) => {
		const screen = new BurnScreen();
		screen.follow(device([job({ elapsed_seconds: ran })]), 'a', true, true, left);
		await new Promise((done) => setTimeout(done, 5));
		assert.deepEqual(screen.asks, [], 'not while it burns');
		screen.follow(device([]), 'a', true, true, left);
		return screen.asks.map((one: { id: string }) => one.id);
	};
	assert.deepEqual(await after(95, ['C1', 'E1']), ['C1', 'E1']);
	assert.deepEqual(await after(95, ['E1']), ['E1'], 'answered on the other screen');
	assert.deepEqual(await after(20, ['C1', 'E1']), [], 'broken off');
	globalThis.fetch = was;
});

test('closed is closed for this job, and the next one opens it again', () => {
	const screen = running();
	screen.open = false;
	screen.follow(device([job({ progress: 0.5 })]), 'a', true, true);
	assert.equal(screen.open, false);
	screen.follow(device([]), 'a', true, true);
	screen.follow(device([job()]), 'b', true, true);
	assert.equal(screen.open, true);
	assert.equal(screen.outcome, null);
});

test('a line that lets go of its job near the end has finished it, and before that nobody knows', () => {
	const early = running();
	early.follow(device([]), 'a', true, true);
	assert.equal(early.outcome, 'over', 'stopped at the panel, at 40%');
	const screen = running();
	screen.follow(device([job({ progress: 0.9, elapsed_seconds: 90 })]), 'a', true, true);
	screen.follow(device([]), 'a', true, true);
	assert.equal(screen.outcome, 'done');
});

test('stopped and failed are never done', () => {
	for (const phase of ['stopped', 'failed']) {
		const screen = running();
		screen.follow(device([], { phase, finished: 12 }), 'a', true, true);
		assert.equal(screen.outcome, phase);
	}
});

test('an ending from before this job is old news', () => {
	const screen = new BurnScreen();
	const old = { phase: 'stopped', finished: 3 };
	screen.follow(device([job({ elapsed_seconds: 95 })], old), 'a', true, true);
	screen.follow(device([], old), 'a', true, true);
	assert.equal(screen.outcome, 'done');
});

test('without anybody saying how it went it does not say done', () => {
	const restarted = running();
	restarted.follow(device([]), null, true, true);
	assert.equal(restarted.outcome, 'over');
	const other = new BurnScreen();
	other.follow(device([job({ type: 'LaserJob', progress_basis: 'steps' })]), 'a', true, true);
	other.follow(device([]), 'a', true, true);
	assert.equal(other.outcome, 'over');
});

test('a server out of reach leaves the last figures', () => {
	const screen = running();
	screen.follow(null, null, false, true);
	assert.deepEqual([screen.outcome, screen.job.progress], [null, 0.4]);
});

test('a line that is gone says nothing about the job', () => {
	const screen = running();
	const gone = { path: 'ruida', connection: { state: 'disconnected' }, spooler: { idle: true, jobs: [], ended: null } } as never;
	screen.follow(gone, 'a', true, true);
	assert.equal(screen.outcome, null);
	screen.follow(device([]), 'a', true, true);
	assert.equal(screen.outcome, 'over');
});

const steps = (progress: number) => job({ type: 'LaserJob', progress_basis: 'steps', progress });

test('stop on the last bit of a queue job is stopped, whichever answer comes first', () => {
	for (const order of ['button', 'heartbeat']) {
		const screen = new BurnScreen();
		screen.follow(device([steps(0.96)]), 'a', true, true);
		if (order === 'button') screen.stopped();
		screen.follow(device([]), 'a', true, true);
		if (order === 'heartbeat') screen.stopped();
		assert.equal(screen.outcome, 'stopped', order);
	}
});

test('moving the head is not a job to watch', () => {
	const screen = new BurnScreen();
	screen.follow(device([steps(0)]), null, true, true);
	assert.deepEqual([screen.open, screen.job], [false, null]);
});

test('another machine on the screen takes it away', () => {
	const screen = running();
	screen.follow({ ...(device([]) as object), path: 'grbl' } as never, null, true, true);
	assert.deepEqual([screen.open, screen.outcome], [false, null]);
});
