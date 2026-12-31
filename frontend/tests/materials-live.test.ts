/**
 * What is in the laser, in the browser: from the question on an empty bed to a layer that
 * burns at the values of the material, and back.
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { BASE, aGrid, fresh, layers, open, send, sheetMaterial, until } from './layers-live.ts';
import { noServer } from './no-server.ts';

let browser: Browser;
let reachable = false;
let machine: { id: number; laser_type: string; power_watt: number | null };
const WIDE = { width: 1440, height: 900 };
const get = async (path: string) => (await fetch(`${BASE}${path}`)).json();
const laser = (laser_type: string, power_watt: number | null) =>
	send('PATCH', `/api/library/machines/${machine.id}`, { laser_type, power_watt });
const materials = async (): Promise<{ id: number; name: string; import_batch: string }[]> =>
	get('/api/library/materials');

before(async () => {
	reachable = (await fetch(`${BASE}/api/design`).catch(() => null))?.ok ?? false;
	if (!reachable) return;
	browser = await chromium.launch();
	machine = await get('/api/library/active-machine');
});
after(async () => {
	if (reachable) await tidy(machine.laser_type, machine.power_watt);
	await browser?.close();
});

/** Nothing on the bed, no material on the sheet, and birch not in the library. */
async function tidy(kind = 'co2-glass', watt: number | null = 50) {
	await laser(kind, watt);
	await sheetMaterial(null, null);
	for (const one of await materials())
		if (one.import_batch)
			await fetch(`${BASE}/api/library/imports/${one.import_batch}`, { method: 'DELETE' });
	await fresh();
}
const tile = (page: Page, name: string) => page.locator('.page .tile', { hasText: name });
const chip = (page: Page, mm: number) =>
	page.locator('.page .thicknesses').getByRole('button', { name: String(mm), exact: true });
const working = async () => (await layers()).filter((op) => op.element_ids.length);

test('from the empty bed to a layer that burns at the values of birch', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy();
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.start .tile', { hasText: 'Birch plywood' }).click();
	// The page opens by itself: the thickness is still missing.
	await page.locator('.page .now', { hasText: 'Birch plywood' }).waitFor();
	assert.match(await page.locator('.page').innerText(), /5 starting values added to your library/);
	await chip(page, 3).click();
	await page.locator('.page .settings dl').waitFor();
	const said = await page.locator('.page .settings').innerText();
	assert.equal(said.match(/not tested/g)?.length, 3, said);
	// Off a laser of the same power, so there is nothing to say about that.
	assert.doesNotMatch(said, /laser of/);
	await page.locator('.palette .memory', { hasText: /250 mm\/s · 30%\s*starting value, not tested/ }).waitFor();

	await send('POST', '/api/design/elements', { type: 'rect', x_mm: 40, y_mm: 40, width_mm: 40, height_mm: 30 });
	const [layer] = await working();
	assert.deepEqual([layer.speed, layer.power], [250, 300]);
	await page.locator('.page .settings', { hasText: 'Your layers have these settings.' }).waitFor();

	// Somebody turns it by hand: then the button is there, and one undo takes its work off.
	await send('PATCH', `/api/design/operations/${layer.id}`, { speed: 33 });
	await page.locator('.page .use', { hasText: 'Use on 1 layer' }).click();
	await until('the values of the material', async () => (await working())[0].speed === 250);
	await page.locator('.page .use').waitFor({ state: 'detached' });
	await send('POST', '/api/design/undo');
	assert.equal((await working())[0].speed, 33);
	await close();
});

test('a material taken by mistake goes back out of the library and off the sheet', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy();
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.choose-material').click();
	await page.locator('.page .find').fill('birch');
	await until('one tile', async () => (await page.locator('.page .tile').count()) === 1);
	// Without a material no thickness has settings.
	assert.equal(await page.locator('.page .chip.known').count(), 0);
	await tile(page, 'Birch plywood').click();
	await page.locator('.page .took button').click();
	await until('the material to go', async () => !(await materials()).some((m) => m.name === 'Birch plywood'));
	await tile(page, 'Birch plywood').waitFor();
	const { sheets } = await get('/api/sheets');
	assert.equal(sheets[0].material_id, null);
	assert.equal(await page.locator('.refusal:visible').count(), 0);
	await close();
});

test('with the keyboard: the focus stays on the page after every choice', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy();
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.choose-material').click();
	const inside = () => page.evaluate(() => Boolean(document.activeElement?.closest('.page')));
	await tile(page, 'Birch plywood').focus();
	await page.keyboard.press('Enter');
	await page.locator('.page .now').waitFor();
	await until('the focus on Change', async () =>
		page.evaluate(() => document.activeElement?.textContent?.trim() === 'Change')
	);
	await page.keyboard.press('Enter');
	await page.locator('.page .tile').first().waitFor();
	await until('the focus in the list', inside);
	await close();
});

test('a laser nobody described is asked for here, and then the materials are there', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy('unknown', null);
	const { page, close } = await open(browser, WIDE, 'nl', undefined, false, 'design');
	await page.locator('.choose-material').click();
	const save = page.locator('.page .laser button.btn');
	assert.equal(await save.isDisabled(), true);
	// The browser's own arrow is gone, and focus once took ours with it.
	const list = page.locator('.page .laser select');
	await list.focus();
	assert.match(await list.evaluate((one) => getComputedStyle(one).backgroundImage), /svg/);
	await list.selectOption('co2-glass');
	await page.locator('.page .laser').getByRole('textbox').fill('50');
	await page.keyboard.press('Tab');
	await save.click();
	await tile(page, 'Berkentriplex').waitFor();
	assert.equal((await get('/api/library/active-machine')).power_watt, 50);
	await close();
});

test('nothing runs out of the panel, at any width', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy();
	for (const width of [1440, 1024, 820]) {
		const { page, close } = await open(browser, { width, height: 768 }, 'nl', undefined, width < 1200, 'design');
		await page.locator('.choose-material').click();
		await page.locator('.page .tile').first().waitFor();
		const out = await page.evaluate(() => {
			const edge = document.querySelector('.page')!.getBoundingClientRect().right;
			return [...document.querySelectorAll('.page .tile, .page .tile *, .page .chip, .page input')]
				.filter((e) => e.getBoundingClientRect().right > edge + 0.5 || e.scrollWidth > e.clientWidth + 1 && e.classList.contains('tile'))
				.map((e) => e.textContent);
		});
		assert.deepEqual(out, [], `${width}`);
		await close();
	}
});

test('a laser without starting values says so, and leads to a material of your own', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy('diode', 10);
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.choose-material').click();
	await page.locator('.page', { hasText: 'There are no starting values for your laser yet.' }).waitFor();
	assert.equal(await page.locator('.page .add').isVisible(), true);
	await close();
});

test('a test board on the bed is not offered the settings of the material', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy();
	const taken = await (await send('POST', '/api/library/starter/take', { material: 'Berkentriplex' })).json();
	await sheetMaterial(taken.material_id, 3);
	await aGrid({ code_enabled: true });
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.topbar .material').click();
	await page.locator('.page .settings dl').waitFor();
	assert.equal(await page.locator('.page .use').count(), 0);
	await close();
	for (const grid of await get('/api/library/testgrids')) await fetch(`${BASE}/api/library/testgrids/${grid.id}`, { method: 'DELETE' });
});

test('a material that also lies on another sheet is not taken back from under it', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy();
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.start .tile', { hasText: 'Birch plywood' }).click();
	await page.locator('.page .took').waitFor();
	// A new sheet takes the material over from the one it is made on.
	await page.locator('.sheet.add').click();
	await until('the second sheet', async () => (await get('/api/sheets')).sheets.length === 2);
	await send('PATCH', `/api/sheets/${(await get('/api/sheets')).sheets[1].id}`, {
		material_id: (await get('/api/sheets')).sheets[0].material_id
	});
	await page.locator('.sheet').first().click();
	await page.keyboard.press('Escape');
	await page.locator('.topbar .material').click();
	await page.locator('.page .now', { hasText: 'Birch plywood' }).waitFor();
	assert.equal(await page.locator('.page .took').count(), 0);
	await close();
});

test('values off a laser of another power say so', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy('co2-glass', 70);
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.start .tile', { hasText: 'Birch plywood' }).click();
	await chip(page, 3).click();
	await page.locator('.page .settings', { hasText: /laser of 80 W\. Yours has 70 W/ }).waitFor();
	await close();
	await laser('co2-glass', 50);
});

test('a new setting starts from one the material has', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await tidy();
	await send('POST', '/api/library/starter/take', { material: 'Berkentriplex', name: 'Berkentriplex' });
	const { page, close } = await open(browser, WIDE, 'en', undefined, false, 'design');
	await page.locator('.rail button', { hasText: 'Material' }).first().click();
	const window_ = page.getByRole('dialog');
	page.setDefaultTimeout(6000);
	await window_.getByRole('button', { name: 'New setting' }).click();
	assert.equal(await window_.locator('.alike').count(), 0);
	await window_.locator('.entry select').first().selectOption({ label: 'Berkentriplex' });
	const rows = window_.locator('.alike button');
	assert.equal(await rows.count(), 5);
	await rows.filter({ hasText: '4 mm' }).click();
	const speed = window_.getByLabel('Speed (mm/s)');
	assert.equal(await speed.inputValue(), '9');
	await window_.getByLabel('Thickness (mm)').fill('5');
	await speed.fill('7');
	await window_.getByRole('button', { name: 'Save' }).click();
	await until('the new setting', async () =>
		(await get('/api/library/presets')).some(
			(p: { thickness_mm: number; speed_mm_s: number; power_percent: number; source: string }) =>
				p.thickness_mm === 5 && p.speed_mm_s === 7 && p.power_percent === 80 && p.source === 'handmatig'
		)
	);
	// A setting of two passes starts another one of two, and the row says so.
	await window_.getByRole('button', { name: 'New setting' }).click();
	const twice = (await get('/api/library/presets')).find((p: { thickness_mm: number }) => p.thickness_mm === 5);
	await send('PATCH', `/api/library/presets/${twice.id}`, { passes: 2 });
	await page.reload();
	await page.locator('.rail button', { hasText: 'Material' }).first().click();
	await window_.getByRole('button', { name: 'New setting' }).click();
	await window_.locator('.entry select').first().selectOption({ label: 'Berkentriplex' });
	await rows.filter({ hasText: /2×/ }).click();
	assert.equal(await window_.getByRole('textbox', { name: 'Passes' }).inputValue(), '2');
	await window_.getByLabel('Thickness (mm)').fill('7');
	await window_.getByRole('button', { name: 'Save' }).click();
	await until('two passes', async () =>
		(await get('/api/library/presets')).some(
			(p: { thickness_mm: number; passes: number }) => p.thickness_mm === 7 && p.passes === 2
		)
	);
	await close();
});
