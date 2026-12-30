/**
 * Four things people met on the screen, each on a server of its own.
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
		const said = (await page.locator('.notices').boundingBox())!;
		const panel = (await page.locator('aside.panel').boundingBox())!;
		const rail = (await page.locator('.dropped, .alarm').count()) === 0;
		assert.ok(rail);
		assert.ok(said.x + said.width <= panel.x, `${said.x + said.width} over ${panel.x}`);
		assert.ok(said.x >= 84, String(said.x));
		await close();
	});

test('a long layer name has two lines, a short one the row it had', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const long = await (await send('POST', '/api/design/operations', { type: 'cut', label: 'Buitenrand snijden met ophangoogjes' })).json();
	const short = await (await send('POST', '/api/design/operations', { type: 'cut', label: 'Gaten' })).json();
	for (const id of [long.id, short.id]) await shapeIn(id, 20, 20);
	const off = await (await send('POST', '/api/design/operations', { type: 'cut', label: 'Buitenrand snijden zonder ophangoogjes' })).json();
	await shapeIn(off.id, 20, 20);
	await send('PATCH', `/api/design/operations/${off.id}`, { output: false });
	const { page, close } = await open(browser, DESK, 'nl');
	const of = (id: string) =>
		page.locator(`[data-layer="${id}"]`).evaluate((row) => {
			const label = row.querySelector('.label')!;
			const [name, small] = [row.querySelector('.name')!, row.querySelector('.second')!].map((e) => e.getBoundingClientRect());
			return { row: row.clientHeight, peeps: small.top < name.bottom - 1, cut: label.scrollHeight - label.clientHeight, label: label.clientHeight };
		});
	const [one, two] = [await of(long.id), await of(short.id)];
	assert.ok(!one.peeps && two.peeps, 'the small line under a long name is out of sight as a whole');
	assert.ok((await of(off.id)).peeps, 'that a layer is off stays in sight under a long name');
	assert.ok(one.cut <= 1 && one.label > two.label * 1.8, JSON.stringify(one));
	// The same row: with higher ones a tablet showed 3 layers and not 5.
	assert.ok(one.row === two.row && two.row <= 45, JSON.stringify([one, two]));
	await close();
});

test('the steps of the setup stay in their place', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const { page, close } = await open(browser, DESK, 'nl');
	const left = new Set<number>();
	for (const step of ['kind', 'name', 'settings', 'done']) {
		await page.goto(`${BASE}/setup/${step}`);
		left.add((await page.locator('.steps ol').boundingBox())!.x);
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
