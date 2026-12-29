/**
 * The edit area under the layer list: one place for the settings of the chosen layer.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/layer-editor.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine.
 *
 * The settings used to unfold inside the row, so every layer you looked at pushed the
 * others away. One area for all of them has a danger of its own: a number typed for one
 * layer can land on another. So this presses the way a hurried hand does — type and go
 * straight to another row, change the kind, throw the layer away — and reads on the
 * server which layer got what.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { BASE, addLayer, fresh, onlyThese, open, send, shapeIn } from './layers-live.ts';

const DESK = { width: 1440, height: 900 };
const TABLET = { width: 1024, height: 768 };

let reachable = false;
let browser: Browser | null = null;

type Op = {
	id: string;
	type: string;
	label: string;
	speed: number;
	power: number;
	passes: number | null;
	output: boolean;
	element_ids: string[];
	grid?: { grid_id: number } | null;
};
const layers = async (): Promise<Op[]> => (await (await fetch(`${BASE}/api/design`)).json()).operations;
const layerOf = async (id: string) => (await layers()).find((op) => op.id === id);

/** Ask the server until it says so, rather than guess how long it takes. */
async function until(what: string, holds: () => Promise<boolean>) {
	for (let i = 0; i < 50; i++) {
		if (await holds()) return;
		await new Promise((done) => setTimeout(done, 100));
	}
	assert.fail(`not within 5 s: ${what}`);
}

/** Burn order as it should be, so that no line about the order stands above the list. */
async function three() {
	await fresh();
	const ids = [
		await addLayer({ type: 'raster', label: 'Area', speed: 300, power_percent: 30 }),
		await addLayer({ type: 'engrave', label: 'Lines', speed: 250, power_percent: 22 }),
		await addLayer({ type: 'cut', label: 'Outline', speed: 12, power_percent: 65 })
	];
	const shapes = [
		await shapeIn(ids[0], 20, 20),
		await shapeIn(ids[1], 40, 20),
		await shapeIn(ids[2], 60, 20),
		await shapeIn(ids[2], 80, 20)
	];
	await onlyThese(ids);
	return { ids, shapes };
}

const row = (page: Page, id: string) => page.locator(`[data-layer="${id}"]`);
const choose = (page: Page, id: string) => row(page, id).locator('[data-col="name"]').click();
const field = (page: Page, name: string) => page.locator(`.layer-editor [data-field="${name}"]`);
const editing = (page: Page) => field(page, 'label').inputValue();

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	browser = await chromium.launch();
});

after(async () => {
	if (reachable) await sheetMaterial(null, null);
	await browser?.close();
});

for (const size of [DESK, TABLET])
	test(`the edit area stays in view under twenty layers at ${size.width} x ${size.height}`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await fresh();
		const ids: string[] = [];
		for (let i = 0; i < 20; i++)
			ids.push(await addLayer({ type: 'raster', label: `Layer ${i + 1}`, speed: 100, power_percent: 20 }));
		await onlyThese(ids);
		const { page, close } = await open(browser, size, 'en');
		const measure = () =>
			page.evaluate(() => {
				const area = document.querySelector('.layer-editor')!;
				const box = area.getBoundingClientRect();
				const panel = document.querySelector('.layers')!.getBoundingClientRect();
				return {
					top: box.top,
					bottom: box.bottom,
					share: box.height / panel.height,
					under: box.bottom - panel.bottom,
					window: innerHeight,
					scrolls: area.scrollHeight > area.clientHeight + 1,
					overflow: getComputedStyle(area).overflowY,
					sideways: area.scrollWidth - area.clientWidth
				};
			});
		try {
			await page.locator('.layers .list').evaluate((list) => list.scrollTo(0, list.scrollHeight));
			await choose(page, ids[19]);
			await page.waitForFunction(
				() => (document.querySelector('.layer-editor [data-field="label"]') as HTMLInputElement)?.value === 'Layer 20'
			);
			const rest = await measure();
			await page.locator('.layer-editor summary').click();
			await page.waitForTimeout(400);
			const open = await measure();
			for (const [what, m] of [['closed', rest], ['with More settings open', open]] as const) {
				assert.ok(m.bottom <= m.window && Math.abs(m.under) <= 1, `${what}: not at the foot of the panel`);
				assert.ok(m.share <= 0.505, `${what}: ${Math.round(m.share * 100)} % of the panel`);
				assert.equal(m.sideways, 0, `${what}: scrolls sideways`);
				assert.ok(!m.scrolls || m.overflow === 'auto', `${what}: too tall and does not scroll`);
			}
			// What was unfolded is what you see.
			assert.ok(await page.locator('.layer-editor .extra input').last().isVisible());
			const last = (await page.locator('.layer-editor .extra').boundingBox())!;
			assert.ok(last.y + last.height <= open.bottom + 1, 'the unfolded settings are below the edge');
		} finally {
			await close();
		}
	});

test('a speed typed and left by pressing another row lands on the first layer only', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await three();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[1]);
		await field(page, 'speed').click();
		await page.keyboard.press('ControlOrMeta+a');
		await page.keyboard.type('123,5');
		await choose(page, ids[2]);
		await until('the speed on the first layer', async () => (await layerOf(ids[1]))?.speed === 123.5);
		assert.equal((await layerOf(ids[2]))?.speed, 12, 'the second layer got it as well');
		assert.equal(await editing(page), 'Outline');
		assert.equal(await field(page, 'speed').inputValue(), '12');
	} finally {
		await close();
	}
});

test('a number being typed is let go when its layer goes', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await three();
	const { page, close } = await open(browser, DESK, 'en');
	const sent: string[] = [];
	page.on('request', (r) => r.method() === 'PATCH' && sent.push(r.url()));
	try {
		await choose(page, ids[1]);
		await field(page, 'speed').click();
		await page.keyboard.press('ControlOrMeta+a');
		await page.keyboard.type('999');
		// Somebody else removes it; the page hears of it by itself.
		await fetch(`${BASE}/api/design/operations/${ids[1]}`, { method: 'DELETE' });
		await row(page, ids[1]).waitFor({ state: 'detached', timeout: 15000 });
		await page.keyboard.press('Enter');
		await page.waitForTimeout(600);
		assert.deepEqual(sent, [], 'the number was sent to another layer');
		assert.deepEqual((await layers()).map((op) => op.speed).sort((a, b) => a - b), [12, 300]);
	} finally {
		await close();
	}
});

test('Escape puts the number back and sends nothing', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await three();
	const { page, close } = await open(browser, DESK, 'en');
	const sent: string[] = [];
	page.on('request', (r) => r.method() === 'PATCH' && sent.push(r.url()));
	try {
		await choose(page, ids[1]);
		for (const typed of ['77', '0', '', 'fast']) {
			await field(page, 'speed').click();
			await page.keyboard.press('ControlOrMeta+a');
			await page.keyboard.press('Delete');
			await page.keyboard.type(typed);
			// 77 is taken back by hand; the other three are no speed, whatever you press.
			await page.keyboard.press(typed === '77' ? 'Escape' : 'Enter');
			await page.waitForTimeout(150);
			assert.equal(await field(page, 'speed').inputValue(), '250', `after "${typed}"`);
		}
		assert.deepEqual(sent, []);
	} finally {
		await close();
	}
});

test('another kind of layer keeps its place, its shapes and the edit area', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await three();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[1]);
		// Every name the edit area shows from here on: it may not flash another layer.
		await page.evaluate(() => {
			const seen = ((window as never as { seen: string[] }).seen = [] as string[]);
			const look = () => {
				const name = (document.querySelector('.layer-editor [data-field="label"]') as HTMLInputElement)?.value;
				if (name && seen.at(-1) !== name) seen.push(name);
				requestAnimationFrame(look);
			};
			look();
		});
		await page.locator('.layer-editor').getByRole('radio', { name: 'Area', exact: true }).click();
		await until('the new kind', async () => (await layers())[1]?.type === 'op raster');
		await page.waitForSelector('[data-layer]:nth-child(3)[aria-current="true"]', { timeout: 5000 });
		await page.waitForTimeout(400);
		const now = (await layers())[1];
		assert.equal(now.label, 'Lines');
		assert.equal(now.element_ids.length, 1);
		assert.equal(await editing(page), 'Lines');
		assert.equal(await page.locator('[data-layer][aria-current="true"]').getAttribute('data-layer'), now.id);
		assert.deepEqual(await page.evaluate(() => (window as never as { seen: string[] }).seen), ['Lines']);
	} finally {
		await close();
	}
});

test('removing a layer asks the same from the edit area and from the row, and ends on a layer', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await three();
	const { page, close } = await open(browser, DESK, 'en');
	const asked = async () => ({
		text: await page.locator('.ask > p').first().innerText(),
		into: await page.locator('.ask select option').allInnerTexts(),
		answers: await page.locator('.ask button').allInnerTexts()
	});
	try {
		await choose(page, ids[2]);
		await page.locator('.layer-editor .more').click();
		await page.getByRole('menuitem', { name: 'Remove layer' }).click();
		const fromEditor = await asked();
		assert.deepEqual(fromEditor, {
			text: 'Remove “Outline”? Move its 2 shapes to another layer first, so that they still burn.',
			into: ['Area', 'Lines'],
			answers: ['Cancel', 'Move and remove', 'Remove layer only']
		});
		// It stands in the edit area, and the list is still there above it.
		assert.ok(await page.locator('.layer-editor .ask').isVisible());
		assert.equal(await page.locator('[data-layer]').count(), 3);
		await page.keyboard.press('Escape');
		await page.locator('.ask').waitFor({ state: 'detached' });

		await row(page, ids[2]).click({ button: 'right' });
		await page.getByRole('menuitem', { name: 'Remove layer' }).click();
		assert.deepEqual(await asked(), fromEditor);
		await page.locator('.ask select').selectOption(ids[1]);
		await page.getByRole('button', { name: 'Move and remove' }).click();
		await row(page, ids[2]).waitFor({ state: 'detached', timeout: 5000 });
		assert.equal((await layerOf(ids[1]))?.element_ids.length, 3, 'the shapes went along');
		// And the edit area is on a layer that exists.
		assert.equal(await editing(page), 'Lines');
		assert.equal(await row(page, ids[1]).getAttribute('aria-current'), 'true');
	} finally {
		await close();
	}
});

test('removing them all is asked in the same place, with the way out first', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await three();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await page.locator('.layers .list > .head .more').click();
		await page.getByRole('menuitem', { name: 'Remove all layers…' }).click();
		assert.equal(await page.locator('.layer-editor .ask > p').first().innerText(), 'Remove all 3 layers and their settings?');
		assert.deepEqual(await page.locator('.ask button').allInnerTexts(), ['Cancel', 'Remove all layers']);
		assert.equal(await page.evaluate(() => document.activeElement?.textContent?.trim()), 'Cancel');
		await page.keyboard.press('Enter');
		assert.equal(await page.locator('[data-layer]').count(), 3);
	} finally {
		await close();
	}
});

test('the selection button is there with a selection only, and goes both ways', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids, shapes } = await three();
	const { page, close } = await open(browser, DESK, 'en');
	const button = page.locator('.layer-editor').getByRole('button', { name: /^(Put selection in layer|Take out the selection)$/ });
	try {
		assert.equal(await button.count(), 0, 'without a selection there is nothing to put');
		await row(page, ids[0]).click({ button: 'right' });
		await page.getByRole('menuitem', { name: /^Select its/ }).click();
		await choose(page, ids[1]);
		assert.equal((await button.innerText()).trim(), 'Put selection in layer');
		await button.click();
		await until('the shape in the layer', async () => !!(await layerOf(ids[1]))?.element_ids.includes(shapes[0]));
		await page.waitForFunction(() =>
			/Take out/.test(document.querySelector('.layer-editor .put')?.textContent ?? '')
		);
		assert.equal((await button.innerText()).trim(), 'Take out the selection');
		await button.click();
		await until('the shape out of the layer', async () => !(await layerOf(ids[1]))?.element_ids.includes(shapes[0]));
	} finally {
		await close();
	}
});

test('a selection over two layers opens the first of them in burn order', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await three();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[2]);
		await page.locator('.layer-editor').getByText('2 shapes').waitFor();
		// By name, so the focus leaves the row; then everything on the bed.
		await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
		await page.keyboard.press('ControlOrMeta+a');
		await page.waitForSelector(`[data-layer="${ids[0]}"][aria-current="true"]`, { timeout: 5000 });
		assert.equal(await editing(page), 'Area');
	} finally {
		await close();
	}
});

// ── More settings: only what this kind and this machine can do ────────────────

for (const [machine, can] of [
	['no blower and no Z axis', { air_assist: false, z_step: false }],
	['both', { air_assist: true, z_step: true }]
] as const)
	test(`More settings holds only what works, on a machine with ${machine}`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		const { ids } = await three();
		const { page, close } = await open(browser, DESK, 'en', async (p) => {
			await p.route('**/api/design/capabilities', (route) => route.fulfill({ json: can }));
		});
		const inside = async (id: string) => {
			await choose(page, id);
			if (!(await page.locator('.layer-editor details').count())) return null;
			if (!(await page.locator('.layer-editor details[open]').count()))
				await page.locator('.layer-editor summary').click();
			await page.waitForSelector('.layer-editor details[open]');
			return page.$$eval('.layer-editor .extra label', (all) => all.map((l) => l.textContent!.trim()));
		};
		const always = can.air_assist ? ['Air assist for this layer', 'Lower the head per pass (mm)'] : [];
		try {
			assert.deepEqual(await inside(ids[0]), ['DPI', 'Overscan (mm)', 'Engrave back and forth', ...always]);
			assert.deepEqual(await inside(ids[2]), always.length ? always : null);
		} finally {
			await close();
		}
	});

// ── The setting the library knows ─────────────────────────────────────────────

async function sheetMaterial(material_id: number | null, thickness_mm: number | null) {
	const answer = await (await fetch(`${BASE}/api/sheets`)).json();
	const sheets = answer.sheets ?? answer;
	const active = sheets.find((s: { active?: boolean }) => s.active) ?? sheets[0];
	await send('PATCH', `/api/sheets/${active.id}`, { material_id, thickness_mm });
}

test('the known setting says where it comes from, and Use puts it on this layer', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await three();
	const material = await (
		await send('POST', '/api/library/materials', { name: `Edit area ${Date.now()}`, category: 'wood' })
	).json();
	const machine = await (await fetch(`${BASE}/api/library/active-machine`)).json();
	const presets: { id: number }[] = [];
	const preset = async (source: string, thickness_mm: number | null, speed_mm_s: number, passes = 2) => {
		const made = await (
			await send('POST', '/api/library/presets', {
				material_id: material.id,
				machine_id: machine.id,
				operation: 'snijden',
				thickness_mm,
				speed_mm_s,
				power_percent: 55,
				passes,
				source
			})
		).json();
		presets.push(made);
		return made.id as number;
	};
	const line = async () => {
		const { page, close } = await open(browser!, DESK, 'en');
		try {
			await choose(page, ids[2]);
			await page.waitForTimeout(500);
			const known = page.locator('.layer-editor .known');
			return (await known.count()) ? (await known.innerText()).replace(/\s+/g, ' ').trim() : null;
		} finally {
			await close();
		}
	};
	try {
		// A setting without a thickness says nothing about this sheet.
		await preset('testraster', null, 9);
		await sheetMaterial(material.id, 3);
		assert.equal(await line(), null, 'a setting without a thickness is offered');
		// And neither does a sheet without one.
		await preset('geimporteerd', 3, 10);
		await sheetMaterial(material.id, null);
		assert.equal(await line(), null, 'a sheet without a thickness is offered a setting');
		await sheetMaterial(material.id, 3);
		assert.equal(await line(), 'Starting value, not tested here: 10 mm/s, 55 %, 2× Use');
		await preset('handmatig', 3, 11);
		assert.equal(await line(), 'Your setting for this material: 11 mm/s, 55 %, 2× Use');
		// One pass goes without saying, until the layer makes more: then it is what *Use* changes.
		// Two settings and not one that is edited: that would no longer be a tested one.
		const once = await preset('testraster', 3, 12.5, 1);
		await send('PATCH', `/api/design/operations/${ids[2]}`, { passes: 3 });
		assert.equal(await line(), 'Tested on this material: 12.5 mm/s, 55 %, 1× Use');
		await fetch(`${BASE}/api/library/presets/${once}`, { method: 'DELETE' });
		const tested = await preset('testraster', 3, 12.5);
		assert.equal(await line(), 'Tested on this material: 12.5 mm/s, 55 %, 2× Use');

		const { page, close } = await open(browser, DESK, 'en');
		const posted: { url: string; body: string | null }[] = [];
		page.on('request', (r) => {
			if (r.method() === 'POST' && r.url().includes('/presets/'))
				posted.push({ url: new URL(r.url()).pathname, body: r.postData() });
		});
		try {
			// Two presses for a known setting: the layer, and Use.
			await choose(page, ids[2]);
			await page.locator('.layer-editor').getByRole('button', { name: 'Use', exact: true }).click();
			await page.locator('.layer-editor .known .used').waitFor({ timeout: 5000 });
			assert.equal(posted.length, 1);
			assert.equal(posted[0].url, `/api/library/presets/${tested}/apply`);
			assert.match(posted[0].body ?? '', new RegExp(ids[2]));
			const now = await layerOf(ids[2]);
			assert.deepEqual([now?.speed, now?.power, now?.passes], [12.5, 550, 2]);
			assert.equal((await layerOf(ids[1]))?.speed, 250, 'another layer changed along');
			assert.equal(await page.locator('.layer-editor').getByRole('button', { name: 'Use', exact: true }).count(), 0);
		} finally {
			await close();
		}
	} finally {
		await sheetMaterial(null, null);
		for (const one of presets) await fetch(`${BASE}/api/library/presets/${one.id}`, { method: 'DELETE' });
		await fetch(`${BASE}/api/library/materials/${material.id}`, { method: 'DELETE' });
	}
});

// ── A test board ──────────────────────────────────────────────────────────────

test('a test board is one row, and its cells have their switches in the edit area', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const grid = await (
		await send('POST', '/api/library/testgrids', {
			operation: 'snijden',
			material_id: null,
			row_axis: 'speed',
			column_axis: 'power',
			speed_min: 8,
			speed_max: 20,
			speed_steps: 2,
			power_min: 40,
			power_max: 90,
			power_steps: 3,
			cell_mm: 18,
			gap_mm: 4,
			origin_x_mm: 60,
			origin_y_mm: 70,
			passes: 1,
			text: true
		})
	).json();
	const cells = async () => (await layers()).filter((op) => op.grid);
	const { page, close } = await open(browser, DESK, 'en');
	try {
		assert.equal((await cells()).length, 6);
		const board = page.locator('[data-layer^="grid:"]');
		assert.equal(await board.count(), 1);
		assert.match(await board.innerText(), /6 squares/);
		await board.locator('[data-col="name"]').click();
		const switches = page.locator('.layer-editor .cellgrid input');
		assert.equal(await switches.count(), 6);
		await switches.nth(1).uncheck();
		await until('one cell off', async () => (await cells()).filter((op) => !op.output).length === 1);
	} finally {
		await close();
		await fetch(`${BASE}/api/library/testgrids/${grid.id}`, { method: 'DELETE' });
		await fresh();
	}
});
