/**
 * Space on a button somebody tabbed to, a test grid as one row on the Burn tab, and an
 * empty bed that does not ask to select a shape.
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser } from 'playwright';
import { BASE, aGrid, fresh, open, send } from './layers-live.ts';
import { noServer } from './no-server.ts';

let browser: Browser;
let reachable = false;
const DESK = { width: 1440, height: 900 };
before(async () => {
	reachable = (await fetch(`${BASE}/api/design`).catch(() => null))?.ok ?? false;
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	if (reachable) await fresh();
	await browser?.close();
});

test('Space presses the button you tabbed to, and still pans after a click', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const { page, close } = await open(browser, DESK, 'en', undefined, false, 'design');
	const held = () => page.evaluate(() => {
		const seen = (window as unknown as { presses: number }).presses;
		return { on: document.activeElement?.tagName, seen };
	});
	await page.evaluate(() => {
		const w = window as unknown as { presses: number };
		w.presses = 0;
		document.addEventListener('click', () => (w.presses += 1), true);
	});
	await page.locator('.rail button[title^="Rectangle"]').click();
	await page.keyboard.press('Space');
	assert.deepEqual(await held(), { on: 'BUTTON', seen: 1 }, 'after a click Space is for panning');
	await page.keyboard.press('Tab');
	await page.keyboard.press('Space');
	assert.deepEqual(await held(), { on: 'BUTTON', seen: 2 }, 'a tabbed button was not pressed');
	await close();
});

test('Backspace outside a field is not "previous page", and in a field it still deletes', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const { page, close } = await open(browser, DESK, 'en', undefined, false, 'design');
	await page.locator('.rail').getByRole('button', { name: 'Material library', exact: true }).click();
	const window = page.getByRole('dialog');
	await window.waitFor();
	// This browser does not go back by itself, so what is asked is whether it was held off.
	await page.evaluate(() => {
		addEventListener('keydown', (e) => setTimeout(() => (document.body.dataset.held = String(e.defaultPrevented))), true);
	});
	const held = async () => {
		await page.keyboard.press('Backspace');
		await page.waitForTimeout(50);
		return page.evaluate(() => document.body.dataset.held);
	};
	await window.evaluate((node: HTMLElement) => node.focus());
	assert.equal(await held(), 'true');
	// A field that is there in an empty library too.
	await window.getByRole('button', { name: /(New|first) material/i }).first().click();
	const name = window.locator('input:focus');
	await name.fill('ab');
	assert.equal(await held(), 'false');
	assert.equal(await name.inputValue(), 'a');
	assert.equal(await window.count(), 1);
	await close();
});

test('an empty bed asks to add something and not to select', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const { page, close } = await open(browser, DESK, 'en', undefined, false, 'design');
	const panel = page.locator('.panel');
	await panel.getByText('Nothing to edit yet').waitFor();
	assert.equal(await panel.getByText('Nothing is selected', { exact: true }).count(), 0);
	await send('POST', '/api/design/elements', { type: 'rect', x_mm: 40, y_mm: 40, width_mm: 40, height_mm: 30 });
	await panel.getByText('Nothing is selected', { exact: true }).waitFor();
	await close();
});

test('a test grid is one row in the check before a burn', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	await aGrid();
	const { page, close } = await open(browser, DESK, 'en', undefined, false, 'job');
	const board = page.locator('.pf-layers tbody tr', { has: page.locator('.pf-board') });
	await board.waitFor();
	assert.equal(await board.count(), 1);
	assert.match(await board.innerText(), /Test grid \d+\s+\d+ squares/);
	assert.equal(await page.locator('.pf-layers tbody tr', { hasText: 'mm/s ·' }).count(), 0);
	await close();
});
