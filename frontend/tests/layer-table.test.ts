/**
 * The layer list is a table: every value stands under its own heading.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/layer-table.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine.
 *
 * This took over from `compact-layer-names.test.ts`. That one guarded the compact view:
 * a name is never squeezed away by the switch and the values beside it, and a row of
 * numbers stays one line. The compact view is gone, the promise is not: the same five
 * layers, with the same three awkward rows (1000 mm/s, one that does not burn, one with
 * passes), have to show their names, and now also line up. The other half of it guarded
 * the height: five compact rows took 317.5 px at 1024 x 768. Here five rows have to be
 * on screen there with the edit area open, and eight at 1440 x 900.
 *
 * Measured per row and at both widths, in both languages, because Dutch words are the
 * longer ones: left and right edge of every column within half a pixel, the width of the
 * name, and which rows lie whole inside the visible part of the list.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { BASE, addLayer, fresh, onlyThese, open, shapeIn } from './layers-live.ts';

/** Viewport, the narrowest name allowed, and how many rows have to be in view. */
const SIZES = [
	{ width: 1440, height: 900, name: 90, rows: 8, passes: true },
	{ width: 1024, height: 768, name: 66, rows: 5, passes: false }
] as const;
const LANGUAGES = ['en', 'nl'] as const;
const LONG = 'A name of exactly sixty characters, for the row that has none';

let reachable = false;
let browser: Browser | null = null;

/**
 * The five layers of the compact test and an empty one behind them. `output` and `passes`
 * go on with a PATCH: `POST /api/design/operations` reads only type, label, speed and
 * power and drops the rest without a word.
 */
async function fiveAndAnEmptyOne() {
	await fresh();
	const ids = [
		await addLayer({ type: 'cut', label: 'Outline', speed: 12, power_percent: 65 }),
		await addLayer({ type: 'engrave', label: 'Caption', speed: 250, power_percent: 22 }),
		await addLayer({ type: 'engrave', label: 'Fine lines', speed: 400, power_percent: 15 }, { output: false }),
		await addLayer({ type: 'raster', label: 'Logo area', speed: 1000, power_percent: 100 }),
		await addLayer({ type: 'cut', label: 'Inner cuts', speed: 12.5, power_percent: 65 }, { passes: 3 }),
		await addLayer({ type: 'raster', label: 'Spare', speed: 300, power_percent: 30 })
	];
	const shapes: string[] = [];
	for (let i = 0; i < 5; i++) shapes.push(await shapeIn(ids[i], 20 + i * 12, 20));
	await onlyThese(ids);
	return { ids, shapes };
}

async function twenty() {
	await fresh();
	const ids: string[] = [];
	for (let i = 0; i < 20; i++)
		ids.push(
			await addLayer({
				type: (['engrave', 'raster', 'cut'] as const)[i % 3],
				label: i === 2 ? LONG : `Layer number ${i + 1}`,
				speed: 10 + i * 50,
				power_percent: 5 + i * 5
			})
		);
	await shapeIn(ids[2], 20, 20);
	await onlyThese(ids);
	return ids;
}

type Row = {
	id: string;
	label: string;
	second: string;
	top: number;
	cols: Record<string, [number, number]>;
	whole: boolean;
};

const rowsOf = (page: Page) =>
	page.evaluate(() => {
		const list = document.querySelector('.layers .list')!.getBoundingClientRect();
		const head = document.querySelector('.layers .list > .head')!.getBoundingClientRect();
		const round = (n: number) => Math.round(n * 100) / 100;
		return [...document.querySelectorAll('[data-layer]')].map((row) => {
			const box = row.getBoundingClientRect();
			const cols: Record<string, [number, number]> = {};
			for (const cell of row.querySelectorAll('[data-col]')) {
				const c = cell.getBoundingClientRect();
				cols[cell.getAttribute('data-col')!] = [round(c.left), round(c.right)];
			}
			return {
				id: row.getAttribute('data-layer')!,
				label: (row.querySelector('.label')?.textContent ?? '').trim(),
				second: (row.querySelector('.second')?.textContent ?? '').trim(),
				top: round(box.top),
				cols,
				whole: box.top >= head.bottom - 0.5 && box.bottom <= list.bottom + 0.5
			};
		});
	}) as Promise<Row[]>;

function aligned(rows: Row[], columns: string[]) {
	for (const col of columns) {
		for (const side of [0, 1] as const) {
			const edges = rows.map((r) => r.cols[col]?.[side]);
			assert.ok(edges.every((e) => typeof e === 'number'), `a row has no ${col} column`);
			const spread = Math.max(...edges) - Math.min(...edges);
			assert.ok(
				spread <= 0.5,
				`the ${side ? 'right' : 'left'} edges of "${col}" run ${spread} px apart: ${edges.join(' ')}`
			);
		}
	}
}

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	browser = await chromium.launch();
});

after(async () => {
	await browser?.close();
});

for (const size of SIZES)
	for (const language of LANGUAGES) {
		const at = `at ${size.width} x ${size.height} in ${language}`;
		const COLUMNS = ['chip', 'name', 'speed', 'power', ...(size.passes ? ['passes'] : []), 'on'];

		test(`numbers, names and switches line up ${at}`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			await fiveAndAnEmptyOne();
			const { page, close } = await open(browser, size, language);
			try {
				const rows = await rowsOf(page);
				assert.equal(rows.length, 6);
				aligned(rows, COLUMNS);
				assert.equal('passes' in rows[0].cols, size.passes, 'the passes column');
				for (const row of rows) {
					const width = row.cols.name[1] - row.cols.name[0];
					assert.ok(width >= size.name, `"${row.label}" has ${width} px, under ${size.name}`);
				}
			} finally {
				await close();
			}
		});

		test(`the second line says what matters most ${at}`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			await fiveAndAnEmptyOne();
			const { page, close } = await open(browser, size, language);
			try {
				const wanted =
					language === 'en'
						? ['Cut', 'Engrave lines', 'Lines, off', 'Engrave area', size.passes ? 'Cut' : 'Cut, 3×', 'Area, empty']
						: ['Snijden', 'Lijn graveren', 'Lijn, uit', 'Vlak graveren', size.passes ? 'Snijden' : 'Snijden, 3×', 'Vlak, leeg'];
				assert.deepEqual((await rowsOf(page)).map((r) => r.second), wanted);
				// Hidden from the canvas, and still burning: both words, or the row lies.
				await page.locator('[data-layer]').first().click({ button: 'right' });
				await page
					.getByRole('menuitem', { name: language === 'en' ? 'Visible on the canvas' : 'Zichtbaar op het canvas' })
					.or(page.getByRole('menuitemcheckbox', { name: language === 'en' ? 'Visible on the canvas' : 'Zichtbaar op het canvas' }))
					.click();
				await page.waitForFunction(
					(text) => document.querySelector('[data-layer] .second')?.textContent?.trim() === text,
					language === 'en' ? 'Cut, hidden' : 'Snijden, verborgen',
					{ timeout: 3000 }
				);
			} finally {
				await close();
			}
		});

		test(`twenty layers scroll under one heading ${at}`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			await twenty();
			const { page, close } = await open(browser, size, language);
			try {
				assert.ok(await page.locator('.layer-editor').isVisible(), 'the edit area is not there');
				const rows = await rowsOf(page);
				assert.equal(rows.length, 20);
				aligned(rows, COLUMNS);
				const whole = rows.filter((r) => r.whole).length;
				assert.ok(whole >= size.rows, `${whole} rows in view beside the edit area, not ${size.rows}`);
				// The long name is cut in its own column and pushes nothing.
				const long = rows.find((r) => r.label === LONG)!;
				assert.ok(long, 'the row with sixty characters');
				assert.ok(long.cols.name[1] - long.cols.name[0] >= size.name);
				assert.equal(
					await page.evaluate(() => {
						const panel = document.querySelector('.panel-scroll')!;
						return panel.scrollWidth - panel.clientWidth;
					}),
					0,
					'the panel scrolls sideways'
				);
			} finally {
				await close();
			}
		});

		test(`choosing another layer moves no row ${at}`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			for (const seed of [async () => (await fiveAndAnEmptyOne()).ids, twenty]) {
				const ids = await seed();
				const { page, close } = await open(browser, size, language);
				try {
					// Also from the bottom of a long list, where a shorter edit area would
					// make the list taller and shift every row under the finger.
					await page.evaluate(() => {
						const list = document.querySelector('.layers .list')!;
						list.scrollTop = list.scrollHeight;
					});
					for (const id of ids.slice(-4)) {
						const before = await rowsOf(page);
						await page.locator(`[data-layer="${id}"] .label`).click();
						await page.waitForSelector(`[data-layer="${id}"][aria-current="true"]`);
						await page.waitForTimeout(80);
						const now = await rowsOf(page);
						assert.deepEqual(
							now.map((r) => r.top),
							before.map((r) => r.top),
							`choosing ${id} moved the rows`
						);
					}
				} finally {
					await close();
				}
			}
		});
	}

test('pressing a speed puts the cursor in the speed of that layer', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await fiveAndAnEmptyOne();
	const { page, close } = await open(browser, SIZES[0], 'en');
	try {
		await page.locator(`[data-layer="${ids[3]}"] [data-col="speed"]`).click();
		await page.waitForFunction(
			() => (document.activeElement as HTMLElement | null)?.dataset.field === 'speed',
			null,
			{ timeout: 3000 }
		);
		assert.equal(await page.locator(`[data-layer="${ids[3]}"]`).getAttribute('aria-current'), 'true');
		assert.equal(await page.locator('[data-field="speed"]').inputValue(), '1000');
		// And one press and typing is all it takes.
		await page.keyboard.type('80');
		await page.keyboard.press('Enter');
		await page.waitForFunction(
			(id) => document.querySelector(`[data-layer="${id}"] [data-col="speed"]`)?.textContent?.trim() === '80',
			ids[3],
			{ timeout: 5000 }
		);
	} finally {
		await close();
	}
});

test('the arrow keys on a number move the layer, and the focus stays on it', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await fiveAndAnEmptyOne();
	const { page, close } = await open(browser, SIZES[0], 'en');
	const order = () => page.$$eval('[data-layer]', (rows) => rows.map((r) => r.getAttribute('data-layer')));
	try {
		const chip = page.locator(`[data-layer="${ids[0]}"] [data-col="chip"]`);
		await chip.focus();
		for (const place of [1, 2]) {
			await page.keyboard.press('ArrowDown');
			await page.waitForFunction(
				([id, at]) => document.querySelectorAll('[data-layer]')[at as number]?.getAttribute('data-layer') === id,
				[ids[0], place] as const,
				{ timeout: 5000 }
			);
			await page.waitForTimeout(150);
			assert.equal(
				await page.evaluate(() => {
					const at = document.activeElement as HTMLElement | null;
					return `${at?.closest('[data-layer]')?.getAttribute('data-layer')} ${at?.closest('[data-col]')?.getAttribute('data-col')}`;
				}),
				`${ids[0]} chip`,
				'the focus left the number that was moved'
			);
		}
		await page.keyboard.press('ArrowUp');
		await page.waitForTimeout(500);
		assert.deepEqual((await order()).slice(0, 3), [ids[1], ids[0], ids[2]]);
	} finally {
		await close();
	}
});

test('dragging the number moves the layer, and a press without movement chooses it', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await fiveAndAnEmptyOne();
	const { page, close } = await open(browser, SIZES[0], 'en');
	const middle = async (id: string) => {
		const box = (await page.locator(`[data-layer="${id}"] [data-col="chip"]`).boundingBox())!;
		return { x: box.x + box.width / 2, y: box.y + box.height / 2 };
	};
	try {
		const press = await middle(ids[4]);
		await page.mouse.click(press.x, press.y);
		await page.waitForSelector(`[data-layer="${ids[4]}"][aria-current="true"]`, { timeout: 3000 });
		const from = await middle(ids[0]);
		const to = await middle(ids[2]);
		await page.mouse.move(from.x, from.y);
		await page.mouse.down();
		await page.mouse.move(from.x, from.y + 20, { steps: 4 });
		await page.mouse.move(to.x, to.y + 6, { steps: 8 });
		await page.mouse.up();
		await page.waitForFunction(
			(id) => document.querySelectorAll('[data-layer]')[2]?.getAttribute('data-layer') === id,
			ids[0],
			{ timeout: 5000 }
		);
	} finally {
		await close();
	}
});

test('a cut before an engraving is said above the list, with the way out', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await fiveAndAnEmptyOne();
	const { page, close } = await open(browser, SIZES[0], 'en');
	try {
		const line = page.locator('.layers .order');
		assert.ok(await line.isVisible(), 'the first layer cuts and the second engraves');
		await line.getByRole('button', { name: 'Put in burn order' }).click();
		await line.waitFor({ state: 'detached', timeout: 5000 });
		const order = await page.$$eval('[data-layer]', (rows) => rows.map((r) => r.getAttribute('data-layer')));
		assert.ok(order.indexOf(ids[1]) < order.indexOf(ids[0]), 'the engraving is still behind the cut');
	} finally {
		await close();
	}
});

test('a row that holds the selection carries a tick, half of it a dash', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids, shapes } = await fiveAndAnEmptyOne();
	const { page, close } = await open(browser, SIZES[0], 'en');
	const marks = () =>
		page.$$eval('[data-layer]', (rows) =>
			rows.map((r) => r.querySelector('[data-mark]')?.getAttribute('data-mark') ?? '')
		);
	try {
		assert.deepEqual(await marks(), ['', '', '', '', '', '']);
		await page.locator(`[data-layer="${ids[1]}"]`).click({ button: 'right' });
		await page.getByRole('menuitem', { name: /^Select the/ }).click();
		await page.waitForSelector(`[data-layer="${ids[1]}"] [data-mark="all"]`, { timeout: 3000 });
		assert.deepEqual(await marks(), ['', 'all', '', '', '', '']);
		// Everything on the bed: each row then holds a part of it.
		await page.keyboard.press('Meta+a');
		await page.keyboard.press('Control+a');
		await page.waitForSelector(`[data-layer="${ids[0]}"] [data-mark="some"]`, { timeout: 3000 });
		assert.deepEqual(await marks(), ['some', 'some', 'some', 'some', 'some', '']);
		assert.equal(shapes.length, 5);
	} finally {
		await close();
	}
});

test('without a token the table is text: no switch, no edit area', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fiveAndAnEmptyOne();
	const { page, close } = await open(browser, SIZES[0], 'en', async (p) => {
		await p.route('**/api/capabilities', async (route) => {
			const answer = await route.fetch();
			await route.fulfill({ response: answer, json: { ...(await answer.json()), auth_required: true } });
		});
	});
	try {
		await page.waitForFunction(() => !document.querySelector('.layer-editor'), null, { timeout: 5000 });
		assert.equal(await page.locator('.layers [role="switch"]').count(), 0);
		assert.equal(await page.locator('.layers [data-col="speed"]:is(button)').count(), 0);
		const rows = await rowsOf(page);
		aligned(rows, ['chip', 'name', 'speed', 'power', 'passes']);
		assert.equal(rows[2].second, 'Lines, off');
	} finally {
		await close();
	}
});

test('an empty panel is one sentence and one button', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
	const page = await context.newPage();
	try {
		await page.goto(`${BASE}/?tab=layers`, { waitUntil: 'domcontentloaded' });
		await page.waitForSelector('.layers .empty-state', { timeout: 20000 });
		assert.equal(await page.locator('.layers button').count(), 1);
		await page.getByRole('button', { name: 'Add layer' }).click();
		assert.deepEqual(await page.getByRole('menuitem').allInnerTexts(), ['Cut', 'Engrave lines', 'Engrave area', 'Dots']);
		await page.getByRole('menuitem', { name: 'Engrave area' }).click();
		// A new layer is chosen at once.
		await page.waitForSelector('[data-layer][aria-current="true"]', { timeout: 5000 });
		assert.ok(await page.locator('.layer-editor').isVisible());
	} finally {
		await context.close();
	}
});
