/**
 * The burn screen in the browser, over the scratch server's simulated job.
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser } from 'playwright';
import { BASE, fresh, open, send, until } from './layers-live.ts';
import { noServer } from './no-server.ts';

let browser: Browser;
let reachable = false;
const TABLET = { width: 1180, height: 820 };
const state = (body: unknown) => send('POST', '/api/gauntlet/state', body);
const running = (ran: number, phase = 'running') =>
	state({ connection: 'connected', phase, job: { ran, estimate: 100 } });
const rest = () => state({ connection: 'connected', phase: 'idle', job: null });
const shapes = async () => (await (await fetch(`${BASE}/api/design`)).json()).elements.length;

before(async () => {
	reachable = (await fetch(`${BASE}/api/design`).catch(() => null))?.ok ?? false;
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	if (reachable) await rest();
	if (reachable) await fresh();
	await browser?.close();
});

async function aRect() {
	await rest();
	await fresh();
	await send('POST', '/api/design/elements', { type: 'rect', x_mm: 20, y_mm: 20, width_mm: 80, height_mm: 40 });
}

test('on a tablet the job takes the screen, with the work and the two buttons', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await aRect();
	await running(50);
	const { page, close } = await open(browser, TABLET, 'en', undefined, true, 'job');
	const screen = page.locator('.burn-screen');
	await screen.locator('svg').waitFor({ timeout: 10000 });
	assert.equal(await screen.locator('.percent').textContent(), '50%');
	const drawn = (name: string) => screen.locator(name).getAttribute('d');
	assert.ok((await drawn('path.line.waits'))!.length > 10);
	for (const name of ['Stop', 'Pause']) {
		const box = await screen.getByRole('button', { name }).boundingBox();
		assert.ok(box!.height >= 72 && box!.width >= 120, `${name} is ${box?.width}x${box?.height}`);
		assert.ok(box!.y + box!.height <= TABLET.height, `${name} is on the screen`);
	}
	await running(50, 'paused');
	await screen.getByRole('button', { name: 'Resume' }).waitFor({ timeout: 8000 });
	await running(95);
	await page.waitForTimeout(2500);
	await rest();
	await screen.getByRole('heading', { name: 'Done' }).waitFor({ timeout: 8000 });
	assert.equal(await screen.locator('.percent').textContent(), '100%');
	await screen.getByRole('button', { name: 'Back to the drawing' }).click();
	assert.equal(await screen.count(), 0);
	await close();
});

test('at a desk it waits for the button, and no key reaches the drawing under it', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await aRect();
	await running(20);
	const { page, close } = await open(browser, { width: 1440, height: 900 }, 'en', undefined, false, 'job');
	assert.equal(await page.locator('.burn-screen').count(), 0);
	await page.locator('body').press('ControlOrMeta+a');
	await page.getByRole('button', { name: 'Show burn screen' }).click({ timeout: 10000 });
	await page.locator('.burn-screen').waitFor();
	await page.keyboard.press('Delete');
	await page.keyboard.press('Backspace');
	await page.waitForTimeout(800);
	assert.equal(await shapes(), 1);
	await page.keyboard.press('Escape');
	await until('the drawing is back', async () => (await page.locator('.burn-screen').count()) === 0);
	await close();
});

test('Enter on Pause pauses, also with a pen line half done underneath', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await aRect();
	const { page, close } = await open(browser, { width: 1440, height: 900 }, 'en', undefined, false, 'job');
	let paused = 0;
	await page.route('**/api/job/pause', async (route) => {
		paused += 1;
		await route.fulfill({ status: 200, json: {} });
	});
	await page.locator('.rail button[title^="Pen"]').click();
	const bed = (await page.locator('.canvas-wrap').boundingBox())!;
	for (const [x, y] of [[0.3, 0.3], [0.5, 0.35], [0.55, 0.6]]) {
		await page.mouse.click(bed.x + bed.width * x, bed.y + bed.height * y);
		await page.waitForTimeout(350);
	}
	await running(20);
	await page.getByRole('button', { name: 'Show burn screen' }).click({ timeout: 10000 });
	await page.locator('.burn-screen').getByRole('button', { name: 'Pause' }).focus();
	await page.keyboard.press('Enter');
	await until('the pause is sent', async () => paused === 1);
	await page.waitForTimeout(500);
	assert.equal(await shapes(), 1, 'the pen line was finished');
	await close();
});

test('a window that was open when the job began can still be closed', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await aRect();
	const { page, close } = await open(browser, TABLET, 'en', undefined, true, 'job');
	await page.locator('.panel button[aria-haspopup="menu"], .preflight button[aria-haspopup]').first().click();
	await page.getByText('Send to the machine', { exact: true }).first().click();
	const window = page.locator('[role="dialog"]');
	await window.waitFor();
	await running(20);
	await page.locator('.burn-screen').waitFor({ timeout: 10000 });
	await page.keyboard.press('Escape');
	await until('the window is gone', async () => (await window.count()) === 0);
	assert.equal(await page.locator('.burn-screen').count(), 1);
	await close();
});

test('it takes a large tablet too, and on a phone on its side the buttons are in sight', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await aRect();
	await running(20);
	for (const viewport of [{ width: 1366, height: 1024 }, { width: 844, height: 390 }]) {
		const context = await browser.newContext({ viewport, hasTouch: true, isMobile: true });
		const page = await context.newPage();
		await page.goto(`${BASE}/?tab=job`);
		const stop = page.locator('.burn-screen .stop');
		await stop.waitFor({ timeout: 15000 });
		await page.waitForTimeout(500);
		const box = (await stop.boundingBox())!;
		const area = (await page.locator('.burn-screen').boundingBox())!;
		assert.ok(box.y + box.height <= area.y + area.height + 1, `${viewport.width}: Stop ends at ${box.y + box.height}, the screen at ${area.y + area.height}`);
		await context.close();
	}
});

test('at a desk a line says how the job ended, on every tab and until it is closed', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await aRect();
	await running(95);
	const { page, close } = await open(browser, { width: 1440, height: 900 }, 'en', undefined, false, 'layers');
	await page.waitForTimeout(2500);
	const line = page.locator('.job-ended');
	assert.equal(await line.count(), 0);
	await rest();
	await line.waitFor({ timeout: 8000 });
	assert.match((await line.textContent())!, /is done, after 1:\d\d/);
	await line.getByRole('button', { name: 'Close' }).click();
	await page.waitForTimeout(1500);
	assert.equal(await line.count(), 0);
	await close();
});
