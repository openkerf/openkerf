/**
 * Things people met on the screen, each on a server of its own.
 *
 * Measured before: the message of a refused edit lay over the first 420 px of the panel, two
 * layers were both called "Buitenrand snijde…", the steps of the setup jumped 170 px, and an
 * emptied project stood in the list as an empty card.
 *
 * Run: `OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/known-points.test.ts`
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser } from 'playwright';
import { BASE, fresh, open, send, shapeIn, until } from './layers-live.ts';
import { noServer } from './no-server.ts';

let browser: Browser;
let reachable = false;
const DESK = { width: 1440, height: 900 };
const TABLET = { width: 1024, height: 768 };
const get = async (path: string) => (await fetch(BASE + path)).json();
const rect = (x: number) =>
	send('POST', '/api/design/elements', { type: 'rect', x_mm: x, y_mm: 20, width_mm: 30, height_mm: 20 });

before(async () => {
	reachable = (await fetch(`${BASE}/api/design`).catch(() => null))?.ok ?? false;
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	if (reachable) await fresh();
	await browser?.close();
});

for (const size of [DESK, TABLET])
	test(`a refusal is read over the bed and not over the panel, at ${size.width}`, async (t) => {
		if (!reachable) return noServer(t, BASE);
		await fresh();
		await rect(20);
		const { page, close } = await open(browser, size, 'nl', undefined, false, 'layers');
		await page.route('**/api/design/elements', (route) =>
			route.request().method() === 'POST'
				? route.fulfill({ status: 409, json: { detail: 'De tekst past niet op dit vel. Maak de letters kleiner.' } })
				: route.continue()
		);
		await page.getByRole('button', { name: /^Rechthoek/ }).first().click();
		await page.mouse.move(400, 420);
		await page.mouse.down();
		await page.mouse.move(480, 480, { steps: 4 });
		await page.mouse.up();
		const said = (await page.locator('.notices .notice').first().boundingBox())!;
		const panel = (await page.locator('aside.panel').boundingBox())!;
		const rail = (await page.locator('.dropped, .alarm').count()) === 0;
		assert.ok(rail);
		assert.ok(said.x + said.width <= panel.x, `${said.x + said.width} over ${panel.x}`);
		assert.ok(said.x >= 84, String(said.x));
		await close();
	});

test('a long layer name keeps its end, and every row says whether it cuts', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const ids: string[] = [];
	for (const [label, type] of [
		['Buitenrand snijden met ophangoogjes en bruggen', 'cut'],
		['Buitenrand snijden met ophangoogjes voor de deur', 'engrave'],
		['Gaten', 'cut']
	]) {
		const { id } = await (await send('POST', '/api/design/operations', { type, label })).json();
		await shapeIn(id, 20, 20);
		ids.push(id);
	}
	for (const size of [DESK, TABLET]) {
		const { page, close } = await open(browser, size, 'nl');
		const rows = [];
		for (const id of ids)
			rows.push(
				await page.locator(`[data-layer="${id}"]`).evaluate((row) => {
					const [label, tail, second] = ['.label', '.tail', '.second'].map((s) => row.querySelector(s));
					const edge = row.querySelector('.name')!.getBoundingClientRect().right + 1;
					return {
						text: label!.textContent,
						tail: tail?.textContent ?? '',
						fits: !tail || tail.getBoundingClientRect().right <= edge,
						kind: second!.textContent,
						height: row.clientHeight
					};
				})
			);
		assert.deepEqual(rows.map((r) => r.tail), ['bruggen', 'de deur', '']);
		assert.deepEqual(rows.map((r) => r.kind), ['Snijden', 'Lijn graveren', 'Snijden']);
		assert.ok(rows.every((r) => r.fits && r.height <= 44), JSON.stringify(rows));
		assert.equal(rows[0].text, 'Buitenrand snijden met ophangoogjes en bruggen');
		await close();
	}
});

test('a sheet you add is the sheet you are on', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	await rect(20);
	const { page, close } = await open(browser, DESK, 'en');
	const before = (await get('/api/sheets')).sheets.length;
	await page.getByRole('button', { name: 'Add a sheet' }).click();
	await until('the new sheet', async () => {
		const { sheets, active } = await get('/api/sheets');
		return sheets.length === before + 1 && active === sheets.at(-1).id;
	});
	await close();
});

test('the steps of the setup stay in their place', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	await rect(20);
	const { page, close } = await open(browser, DESK, 'nl');
	const left = new Set<number>();
	for (const step of ['kind', 'name', 'settings', 'done']) {
		await page.goto(`${BASE}/setup/${step}`);
		left.add((await page.locator('ol.steps').boundingBox())!.x);
	}
	assert.equal(left.size, 1, [...left].join(', '));
	await close();
});

test('an emptied project without a name is no card, and its drawing comes back', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const untitled = async () =>
		(await get('/api/projects')).filter((one: { untitled: boolean }) => one.untitled).length;
	const before = await untitled();
	await rect(20);
	await send('POST', '/api/project/save');
	assert.equal(await untitled(), before + 1);
	await send('POST', '/api/design/clear');
	await send('POST', '/api/project/save');
	await send('POST', '/api/project/new');
	assert.equal(await untitled(), before);
	// Other work on the bed: the drawing opens all the same, and that work is kept.
	for (const x of [20, 60, 100]) await rect(x);
	const { page, close } = await open(browser, DESK, 'nl', undefined, false, 'design');
	const line = page.locator('.emptied');
	await line.getByRole('button', { name: 'Tekening terugzetten' }).click();
	await line.waitFor({ state: 'detached' });
	await until('the drawing', async () => (await get('/api/design')).elements.length === 1);
	assert.equal(await untitled(), before + 2);
	await close();
});

test('the cut path shows the whole of an arch, and the bed when work lies off it', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const load = async (d: string) => {
		await fresh();
		const form = new FormData();
		form.append('file', new Blob([`<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="200mm" viewBox="0 0 200 200"><path d="${d}" fill="none" stroke="#ff0000"/></svg>`]), 'a.svg');
		assert.ok((await fetch(`${BASE}/api/job/load`, { method: 'POST', body: form })).ok);
		const { page, close } = await open(browser, DESK, 'en');
		await page.mouse.click(700, 600);
		await page.keyboard.press('Alt+p');
		const picture = page.locator('.picture svg').first();
		await picture.waitFor({ timeout: 15000 });
		const box = (await picture.getAttribute('viewBox'))!.split(' ').map(Number);
		await close();
		return box;
	};
	// Its ends lie at y = 100 and its top at y = 40: that was outside the picture.
	const [, y, , h] = await load('M20 100 C20 20 120 20 120 100');
	assert.ok(y < 40 && y + h > 100, `${y} ${h}`);
	const { width_mm: wide } = (await get('/api/status')).devices.find((d: { active: boolean }) => d.active).bed;
	const [x, , w] = await load(`M20 20 L${wide + 60} 20`);
	assert.ok(x < 0 && x + w > wide + 60, `${x} ${w}`);
});

test('an address you typed stays when the list of settings gets longer', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	await rect(20);
	const { page, close } = await open(browser, DESK, 'en');
	const machine = (await get('/api/status')).devices.find((d: { active: boolean }) => d.active).path;
	await page.goto(`${BASE}/setup/settings?machine=${machine}#address`);
	const field = page.getByLabel('Network address of the Ruida');
	await field.waitFor();
	await until('the cursor', () => field.evaluate((e) => e === document.activeElement));
	await field.fill('10.0.0.7');
	await page.locator('details.rest > summary').click();
	await page.locator('details.rest input[type=checkbox]').first().check();
	await page.waitForTimeout(1500);
	assert.equal(await field.inputValue(), '10.0.0.7');
	await close();
});
