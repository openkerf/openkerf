/**
 * "How did it come out?" after a job, and reading a test grid without a photo, over the
 * scratch server's simulated job.
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser } from 'playwright';
import { BASE, fresh, open, send } from './layers-live.ts';
import { noServer } from './no-server.ts';

let browser: Browser;
let reachable = false;
const DESK = { width: 1440, height: 900 };
const TABLET = { width: 1024, height: 768 };
const get = async (path: string) => (await fetch(BASE + path)).json();
const state = (body: unknown) => send('POST', '/api/gauntlet/state', body);
const running = (ran: number) => state({ connection: 'connected', phase: 'running', job: { ran, estimate: 100 } });
const rest = () => state({ connection: 'connected', phase: 'idle', job: null });

before(async () => {
	reachable = (await fetch(`${BASE}/api/design`).catch(() => null))?.ok ?? false;
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	if (reachable) await rest();
	if (reachable) await fresh();
	await browser?.close();
});

/** Two layers with numbers nobody tested, on a sheet with a material of its own. */
async function untested() {
	await rest();
	await fresh();
	const name = `Came out ${Date.now()}`;
	await send('POST', '/api/library/materials', { name });
	const material = (await get('/api/library/materials')).find((one: { name: string }) => one.name === name);
	await send('PATCH', `/api/sheets/${(await get('/api/sheets')).active}`, { material_id: material.id, thickness_mm: 3 });
	const form = new FormData();
	const svg =
		'<svg xmlns="http://www.w3.org/2000/svg" width="110mm" height="50mm" viewBox="0 0 110 50">' +
		'<rect x="1" y="1" width="108" height="48" fill="none" stroke="#ff0000"/>' +
		'<circle cx="25" cy="25" r="14" fill="none" stroke="#0000ff"/></svg>';
	form.append('file', new Blob([svg]), 'two.svg');
	await fetch(`${BASE}/api/job/load`, { method: 'POST', body: form });
	type Layer = { id: string; element_ids: string[] };
	const layers = (await get('/api/design')).operations.filter((one: Layer) => one.element_ids.length) as Layer[];
	assert.equal(layers.length, 2);
	for (const [i, layer] of layers.entries())
		await send('PATCH', `/api/design/operations/${encodeURIComponent(layer.id)}`, { speed: 31 + i, power_percent: 41 + i });
	return material as { id: number; name: string };
}

test('after a job it asks once per setting, and an answer goes from the other screen as well', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const material = await untested();
	await running(95);
	const desk = await open(browser, DESK, 'en', undefined, false, 'job');
	const tablet = await open(browser, TABLET, 'en', undefined, true, 'job');
	await tablet.page.locator('.burn-screen').waitFor({ timeout: 10000 });
	await desk.page.waitForTimeout(2500);
	assert.equal(await desk.page.locator('.came-out').count(), 0, 'not while it burns');
	await rest();
	const line = desk.page.locator('.job-ended .came-out');
	const large = tablet.page.locator('.burn-screen .came-out');
	const well = { name: 'Well, keep as tested' };
	await line.waitFor({ timeout: 8000 });
	await large.waitFor({ timeout: 8000 });
	const first = await large.locator('b').textContent();
	assert.equal(await line.locator('b').textContent(), first);
	assert.ok((await large.getByRole('button', well).boundingBox())!.height >= 56);

	// The second tap of a double tap is not an answer to the next question.
	// Nor is a tap in the first half second that it stands there.
	await tablet.page.waitForTimeout(600);
	await large.getByRole('button', well).dblclick();
	await desk.page.waitForFunction(
		(was) => document.querySelector('.job-ended .came-out b')?.textContent !== was, first, { timeout: 8000 }
	);
	assert.notEqual(await large.locator('b').textContent(), first);
	assert.equal((await get('/api/status')).burn_asks.length, 1);
	const kept = await get(`/api/library/presets?material_id=${material.id}`);
	assert.deepEqual(kept.map((one: { tested: boolean; tested_in: string }) => [one.tested, one.tested_in]), [[true, 'job']]);

	// Loaded again, the page still knows that the job is done and what is left to ask.
	await desk.page.reload();
	await line.locator('b').waitFor({ timeout: 10000 });

	// "Not well" keeps nothing, and says so.
	await desk.page.waitForTimeout(600);
	await line.getByRole('button', { name: 'Not well' }).click();
	await line.getByText('Nothing is kept.').waitFor({ timeout: 4000 });
	assert.equal((await get(`/api/library/presets?material_id=${material.id}`)).length, 1);
	await large.locator('b').waitFor({ state: 'detached', timeout: 8000 });
	await desk.close();
	await tablet.close();
});

test('a job that was stopped asks nothing', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await untested();
	await running(20);
	const { page, close } = await open(browser, DESK, 'en', undefined, false, 'job');
	await page.waitForTimeout(2500);
	await rest();
	await page.locator('.job-ended').waitFor({ timeout: 8000 });
	assert.equal(await page.locator('.came-out').count(), 0);
	await close();
});

test('a test grid without a photo and without a material is read by tapping its best square', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const material = await untested();
	await send('POST', '/api/library/testgrids', {
		operation: 'snijden', speed_min: 5, speed_max: 25, speed_steps: 3, power_min: 40, power_max: 80, power_steps: 4
	});
	const grid = (await get('/api/library/testgrids')).sort((a: { id: number }, b: { id: number }) => b.id - a.id)[0];
	const { page, close } = await open(browser, TABLET, 'en', undefined, true, 'job');
	await page.getByRole('button', { name: 'Test grid', exact: true }).first().click();
	await page.getByText('Read a burned test grid', { exact: true }).first().click();
	await page.locator('select.picker').selectOption(String(grid.id));
	const squares = page.locator('.square');
	await squares.first().waitFor();
	assert.equal(await squares.count(), 12);
	const box = (await squares.first().boundingBox())!;
	assert.ok(box.width >= 44 && box.height >= 44, `a square is ${box.width}x${box.height}`);

	// Filled in wrong is not the end of it: until a square is kept it can be changed.
	await page.locator('.fill-in select').selectOption(String(material.id));
	await page.locator('.fill-in input').fill('5');
	await page.locator('.fill-in .btn').click();
	await page.getByText(`Burned in ${material.name}, 5 mm.`).waitFor();
	await page.getByRole('button', { name: 'Change', exact: true }).last().click();
	await page.locator('.fill-in input').fill('3');
	const save = page.getByRole('button', { name: 'Save as setting' });
	await squares.nth(5).click();
	await page.locator('.fill-in .btn').click();
	await page.locator('.fill-in').waitFor({ state: 'detached' });
	assert.equal(await squares.nth(5).getAttribute('aria-pressed'), 'true', 'the choice is still there');
	await save.click();
	await page.getByText('1 setting saved with').waitFor();
	assert.equal(await page.getByRole('button', { name: 'Change', exact: true }).filter({ visible: true }).and(page.locator('.burned-in button')).count(), 0);
	const [kept] = await get(`/api/library/presets?material_id=${material.id}`);
	const cell = grid.cells.find((one: { row: number; column: number }) => one.row === 1 && one.column === 1);
	assert.deepEqual([kept.speed_mm_s, kept.power_percent, kept.thickness_mm, kept.tested_in], [cell.speed_mm_s, cell.power_percent, 3, 'grid']);
	await close();
});

test('on a tablet the bars are one row each, with aligning behind one button', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await untested();
	const { page, close } = await open(browser, TABLET, 'en', undefined, true, 'layers');
	await page.locator('.actionbar').waitFor();
	const height = async (name: string) => (await page.locator(name).boundingBox())!.height;
	assert.ok((await height('.actionbar')) <= 56, `the action bar is ${await height('.actionbar')}`);
	assert.ok((await height('.palette')) <= 64, `the colour strip is ${await height('.palette')}`);
	for (const name of ['Select', 'Rectangle', 'Ellipse', 'Text'])
		assert.ok(await page.locator('.rail').getByRole('button', { name, exact: true }).isVisible(), name);
	await page.locator('body').press('ControlOrMeta+a');
	const align = page.getByRole('button', { name: 'Align', exact: false }).first();
	await align.click();
	await page.getByRole('menuitem', { name: 'Align left' }).click();
	await page.waitForTimeout(800);
	const left = (await get('/api/design')).elements.map((one: { x_mm: number }) => Math.round(one.x_mm));
	assert.equal(new Set(left).size, 1, String(left));
	await close();
});

test('a job whose line was gone is not called done, also after a reload', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await untested();
	await running(95);
	const { page } = await open(browser, DESK, 'en', undefined, false, 'job');
	await page.waitForTimeout(2500);
	await state({ connection: 'disconnected', phase: 'idle', job: null });
	await page.waitForTimeout(2500);
	await page.reload();
	await page.waitForTimeout(2500);
	await rest();
	await page.locator('.job-ended').waitFor({ timeout: 8000 });
	assert.match((await page.locator('.job-ended').textContent()) ?? '', /did not hear how/);
	assert.equal(await page.locator('.job-ended .came-out').count(), 0);
	await page.context().close();
});
