/**
 * One layer in hand: the row in the Layers tab, the colour in the strip and the layer a new
 * drawing goes in are the same one.
 *
 * There were two. Choosing a layer in the list changed nothing about the next drawing, and
 * a colour in the strip left the list where it was.
 *
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/current-layer.test.ts
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { BASE, addLayer, fresh, onlyThese, open, send, shapeIn } from './layers-live.ts';

let reachable = false;
let browser: Browser | null = null;
let ids: string[] = [];
const DESK = { width: 1440, height: 900 };

before(async () => {
	try {
		reachable = (await fetch(`${BASE}/api/health`)).ok;
	} catch {
		reachable = false;
	}
	if (reachable) browser = await chromium.launch();
});
after(async () => await browser?.close());

const design = async () => (await fetch(`${BASE}/api/design`)).json();
const colourForNew = async () =>
	(await (await fetch(`${BASE}/api/design/palette`)).json()).default_color.toLowerCase();
const colourOf = async (id: string) =>
	(await design()).operations.find((op: { id: string }) => op.id === id).color.toLowerCase();

async function until(what: string, holds: () => Promise<boolean>) {
	for (let i = 0; i < 50; i++) {
		if (await holds()) return;
		await new Promise((done) => setTimeout(done, 100));
	}
	assert.fail(`not within 5 s: ${what}`);
}

/** The layer in hand, on the screen: the row with the tint and the swatch that is on. */
async function inHand(page: Page, id: string, what: string) {
	const place = ids.indexOf(id) + 1;
	await until(`${what}: the row of layer ${place}`, async () =>
		(await page.locator(`[data-layer="${id}"][aria-current="true"], [data-layer="${id}"] [aria-current="true"]`).count()) > 0);
	await until(`${what}: the swatch of layer ${place}`, async () =>
		(await page.locator('.palette .swatch.now').innerText()).trim() === String(place));
	await until(`${what}: the server`, async () => (await colourForNew()) === (await colourOf(id)));
}

async function three() {
	await fresh();
	ids = [
		await addLayer({ type: 'raster', label: 'Area', speed: 300, power_percent: 30 }),
		await addLayer({ type: 'engrave', label: 'Lines', speed: 250, power_percent: 22 }),
		await addLayer({ type: 'cut', label: 'Outline', speed: 12, power_percent: 65 })
	];
	const colours = ['#46a758', '#0090ff', '#e5484d'];
	for (const [n, id] of ids.entries()) await send('PATCH', `/api/design/operations/${id}`, { color: colours[n] });
	const shapes = [await shapeIn(ids[0], 20, 20), await shapeIn(ids[1], 60, 20), await shapeIn(ids[2], 100, 20)];
	await onlyThese(ids);
	await send('POST', '/api/design/palette', { color: colours[2] });
	return shapes;
}
const name = (page: Page, id: string) => page.locator(`[data-layer="${id}"] [data-col="name"]`);

test('the list opens on the layer new work goes to, and choosing another moves it there', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await three();
	const { page, close } = await open(browser!, DESK, 'en');
	await inHand(page, ids[2], 'opened');
	await name(page, ids[1]).click();
	await inHand(page, ids[1], 'a press on the row');
	await name(page, ids[1]).press('ArrowUp');
	await inHand(page, ids[0], 'the arrow key');
	const before = (await design()).elements.length;
	await send('POST', '/api/design/elements', { type: 'rect', x_mm: 20, y_mm: 60, width_mm: 9, height_mm: 9 });
	const now = await design();
	assert.equal(now.elements.length, before + 1);
	assert.equal(now.operations.length, 3, 'no layer was made for it');
	assert.equal(now.operations.find((op: { id: string }) => op.id === ids[0]).element_ids.length, 2);
	await close();
});

test('a colour in the strip brings its layer into hand', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await three();
	const { page, close } = await open(browser!, DESK, 'en');
	await inHand(page, ids[2], 'opened');
	await page.locator('.palette .swatch', { hasText: '2' }).click();
	await inHand(page, ids[1], 'the swatch');
	await close();
});

test('a selection shows its layer and leaves the one in hand alone', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await three();
	const { page, close } = await open(browser!, DESK, 'en');
	await inHand(page, ids[2], 'opened');
	// Everything selected: the first of its layers.
	await page.keyboard.press('ControlOrMeta+a');
	await until('the row of the selection', async () =>
		(await page.locator(`[data-layer="${ids[0]}"][aria-current="true"], [data-layer="${ids[0]}"] [aria-current="true"]`).count()) > 0);
	assert.equal(await colourForNew(), await colourOf(ids[2]), 'the colour for new work moved along');
	await page.keyboard.press('Escape');
	await inHand(page, ids[2], 'let go');
	await close();
});

test('another colour for the layer in hand keeps it in hand', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await three();
	const { page, close } = await open(browser!, DESK, 'en');
	await inHand(page, ids[2], 'opened');
	await page.locator('[data-field="label"]').locator('xpath=preceding-sibling::button[1]').click();
	await page.locator('.swatches .swatch').nth(6).click();
	await until('the layer has it', async () => (await colourOf(ids[2])) !== '#e5484d');
	await inHand(page, ids[2], 'recoloured');
	await close();
});

test('two layers in one colour: the row in hand is where the drawing goes', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await three();
	// The area in the red of the cut layer.
	await send('PATCH', `/api/design/operations/${ids[0]}`, { color: '#e5484d' });
	const { page, close } = await open(browser!, DESK, 'en');
	const holds = async (id: string) =>
		(await design()).operations.find((op: { id: string }) => op.id === id).element_ids.length;
	for (const [n, id] of [ids[2], ids[0]].entries()) {
		await name(page, id).click();
		await until('the server knows the layer', async () =>
			(await (await fetch(`${BASE}/api/design/palette`)).json()).default_layer === id);
		await inHand(page, id, 'chosen');
		await send('POST', '/api/design/elements', { type: 'rect', x_mm: 20 + 20 * n, y_mm: 60, width_mm: 9, height_mm: 9 });
		assert.equal(await holds(id), 2);
	}
	await close();
});
