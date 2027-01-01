/**
 * The bed as the material, the job on the bed at a desk, and a tablet held upright.
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { addLayer, BASE, fresh, onlyThese, open, send, until } from './layers-live.ts';
import { noServer } from './no-server.ts';

let browser: Browser;
let reachable = false;
const DESK = { width: 1440, height: 900 };
const state = (body: unknown) => send('POST', '/api/gauntlet/state', body);
const json = async (path: string) => (await fetch(BASE + path)).json();
let sheet = 0;

before(async () => {
	reachable = (await fetch(`${BASE}/api/design`).catch(() => null))?.ok ?? false;
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	if (reachable) {
		await state({ connection: 'connected', phase: 'idle', job: null });
		await fresh();
	}
	await browser?.close();
});

/** A rectangle in a cut layer, on a sheet that is birch or nothing. */
async function work(material: string | null) {
	await fresh();
	const sheets = await json('/api/sheets');
	sheet = (sheets.sheets ?? sheets)[0].id;
	let id: number | null = null;
	if (material) {
		const known = ((await json('/api/library/materials')) as { id: number; name: string }[]).find((m) => m.name === material);
		id = known?.id ?? (await (await send('POST', '/api/library/materials', { name: material })).json()).id;
	}
	await send('PATCH', `/api/sheets/${sheet}`, { material_id: id });
	await onlyThese([await addLayer({ type: 'cut', label: 'Edge', speed: 12, power_percent: 65 })]);
	const layers = (await json('/api/design')).operations as { id: string }[];
	const made = await (await send('POST', '/api/design/elements', { type: 'rect', x_mm: 40, y_mm: 40, width_mm: 100, height_mm: 60 })).json();
	const now = (await json('/api/design')).operations as { id: string }[];
	for (const op of now) await send('POST', '/api/design/unassign', { ids: made.ids, operation_id: op.id });
	await send('POST', '/api/design/assign', { ids: made.ids, operation_id: layers[0].id });
}
const shape = (page: Page) =>
	page.locator('.bed path[stroke], .bed path[style*="stroke"]').evaluateAll((all) => all.map((n) => getComputedStyle(n).stroke));
const looks = (page: Page) => page.locator('.bed .material').getAttribute('data-look');

test('a chosen material lies on the bed, the switch takes it away and that is remembered', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work('Berkentriplex');
	const { page, close } = await open(browser, DESK, 'en');
	await page.locator('.bed .material').waitFor();
	assert.equal(await looks(page), 'ply');
	assert.match((await page.locator('.bed .material').getAttribute('style')) ?? '', /data:image\/png/);
	// #140d08: burned through, whatever the colour of the layer.
	assert.ok((await shape(page)).includes('rgb(20, 13, 8)'), 'the cut is not drawn as burned');
	const toggle = page.getByRole('button', { name: 'Show the material' });
	assert.equal(await toggle.getAttribute('aria-pressed'), 'true');
	await toggle.click();
	assert.equal(await page.locator('.bed .material').count(), 0);
	assert.ok(!(await shape(page)).includes('rgb(20, 13, 8)'));
	await page.reload();
	await page.locator('.bed').waitFor();
	await page.waitForTimeout(1000);
	assert.equal(await page.locator('.bed .material').count(), 0, 'the choice was forgotten');
	await close();
});

test('what is selected shows the colour of its layer', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work('Berkentriplex');
	const { page, close } = await open(browser, DESK, 'en');
	await page.locator('.bed .material').waitFor();
	await page.locator('body').press('ControlOrMeta+a');
	await until('the layer colour is back', async () => !(await shape(page)).includes('rgb(20, 13, 8)'));
	await close();
});

test('what the machine skips is dashed, on the material and in the colours', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work('Berkentriplex');
	const [layer] = (await json('/api/design')).operations as { id: string }[];
	await send('PATCH', `/api/design/operations/${layer.id}`, { output: false });
	const { page, close } = await open(browser, DESK, 'en');
	await page.locator('.bed .material').waitFor();
	const skipped = page.locator('.bed path[stroke-dasharray="6 4"]');
	assert.equal(await skipped.count(), 1);
	// In the colour of a burn, for the ochre of a layer could not be found on birch.
	assert.equal(await skipped.getAttribute('stroke'), 'var(--burned)');
	await page.getByRole('button', { name: 'Show the material' }).click();
	assert.equal(await skipped.count(), 1);
	await close();
});

test('without a material the switch is off and says what to do', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work(null);
	const { page, close } = await open(browser, DESK, 'en');
	const toggle = page.getByRole('button', { name: 'Show the material' });
	await toggle.waitFor();
	assert.equal(await toggle.isDisabled(), true);
	assert.match((await toggle.getAttribute('title')) ?? '', /^Choose a material first/);
	assert.equal(await page.locator('.bed .material').count(), 0);
	await close();
});

test('at a desk the bed shows how far the job is, and is itself again afterwards', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work('Berkentriplex');
	await state({ connection: 'connected', phase: 'running', job: { ran: 50, estimate: 100 } });
	const { page, close } = await open(browser, DESK, 'en', undefined, false, 'job');
	await page.locator('.bed .to-come').waitFor({ timeout: 15000 });
	assert.ok((await page.getByText('What is dark is burned').count()) >= 1);
	await state({ connection: 'connected', phase: 'idle', job: null });
	await until('the drawing is whole again', async () => (await page.locator('.bed .to-come').count()) === 0);
	await close();
});

test('the bed shows no progress on a drawing that is not the one that burns', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work('Berkentriplex');
	await state({ connection: 'connected', phase: 'running', job: { ran: 50, estimate: 100 } });
	const { page, close } = await open(browser, DESK, 'en', undefined, false, 'job');
	const faint = page.locator('.bed .to-come');
	await faint.waitFor({ timeout: 15000 });
	// Drawn during the job: faint would say that it still comes.
	await send('POST', '/api/design/elements', { type: 'rect', x_mm: 200, y_mm: 40, width_mm: 30, height_mm: 30 });
	await until('a changed drawing is a drawing again', async () => (await faint.count()) === 0);
	assert.equal(await page.locator('.bed .burn-trace').count(), 0);
	await state({ connection: 'connected', phase: 'idle', job: null });
	await close();
});

test('on slate the engraving is light and the cut dark', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work('Leisteen');
	const layer = await addLayer({ type: 'engrave', label: 'Line', speed: 100, power_percent: 20 });
	const made = await (await send('POST', '/api/design/elements', { type: 'rect', x_mm: 200, y_mm: 40, width_mm: 30, height_mm: 30 })).json();
	for (const op of (await json('/api/design')).operations as { id: string }[]) await send('POST', '/api/design/unassign', { ids: made.ids, operation_id: op.id });
	await send('POST', '/api/design/assign', { ids: made.ids, operation_id: layer });
	const { page, close } = await open(browser, DESK, 'en');
	await page.locator('.bed .material').waitFor();
	assert.equal(await looks(page), 'stone');
	const colours = (await shape(page)).map((c) => {
		// `color-mix` answers in 0 to 1, a plain colour in 0 to 255.
		const parts = (c.match(/[\d.]+/g) ?? []).slice(0, 3).map(Number);
		return Math.max(...parts) * (c.startsWith('rgb') ? 1 / 255 : 1);
	});
	assert.ok(colours.some((c) => c > 0.85), `no light line in ${colours}`);
	assert.ok(colours.some((c) => c < 0.1), `no dark cut in ${colours}`);
	await close();
});

test('on black acrylic the sheet is dark and the cut can be seen', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work('Acrylaat zwart');
	const { page, close } = await open(browser, DESK, 'en');
	await page.locator('.bed .material').waitFor();
	// `color-mix` answers in 0 to 1, a plain colour in 0 to 255.
	const light = (colour: string) =>
		Math.max(...(colour.match(/[\d.]+/g) ?? []).slice(0, 3).map(Number)) * (colour.startsWith('rgb') ? 1 / 255 : 1);
	const sheet = light(await page.locator('.bed .material').evaluate((n) => getComputedStyle(n).backgroundColor));
	assert.ok(sheet < 0.3, `the sheet is ${sheet}`);
	assert.ok((await shape(page)).map(light).some((c) => c > 0.5), 'the cut is as dark as the sheet');
	await close();
});

test('on a tablet held upright the panel lies under the bed, and its tabs open it again', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await work(null);
	for (const viewport of [{ width: 768, height: 1024 }, { width: 820, height: 1180 }]) {
		const { page, close } = await open(browser, viewport, 'nl', undefined, true);
		const panel = page.locator('aside.panel');
		const under = (await panel.boundingBox())!;
		const bed = (await page.locator('.bed').boundingBox())!;
		assert.ok(bed.y + bed.height <= under.y, `the bed ends at ${bed.y + bed.height}, the panel starts at ${under.y}`);
		assert.ok(under.width > viewport.width * 0.8, `the panel is ${under.width} wide`);
		assert.ok((await page.locator('.statusbar').boundingBox())!.height < 50, 'the status bar takes a second line');
		assert.equal(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0);
		await page.locator('.panelgrip').click();
		assert.ok((await panel.boundingBox())!.height < 60, 'only the tabs stay');
		await page.getByRole('tab', { name: 'Lagen' }).click();
		assert.ok((await panel.boundingBox())!.height > 200, 'a tab did not open the panel');
		await close();
	}
});
