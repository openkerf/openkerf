/**
 * Drawing and layers: a shape gets the size you pull, a file stays one thing, a layer keeps
 * its colour, and the clip art tiles stay in their own cell.
 *
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/drawing.test.ts
 *
 * Measured before: a pull of 60 by 30 mm with the rectangle gave a square of 20 mm, and 10 of
 * the 16 tiles for "wolf" lay over their neighbours.
 */
import { after, before, test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { BASE, alive, ask, design, go, start, until } from './project-live.ts';
import { noServer } from './no-server.ts';
import { pullEnd, pulledShape } from '../src/lib/pulling.ts';

let browser: Browser | null = null;
let page: Page;
let reachable = false;

before(async () => {
	reachable = await alive();
	if (reachable) browser = await chromium.launch();
});
after(() => browser?.close());

type Element = { id: string; type: string; bounds: number[]; group_id: string | null };
const elements = async () => {
	const { elements, units_per_mm: per } = await design();
	return (elements as Element[]).map((e) => ({ ...e, box: e.bounds.map((v) => v / per) }));
};
const size = ({ box }: { box: number[] }) =>
	[box[2] - box[0], box[3] - box[1]].map((v) => Math.round(v * 10) / 10);

async function live(t: { skip: (why: string) => void; after: (f: () => unknown) => void }) {
	if (!browser) {
		noServer(t, BASE);
		return false;
	}
	await ask('POST', '/api/project/new');
	const opened = await start(browser);
	page = opened.page;
	t.after(opened.close);
	return true;
}

/** A place on the bed in millimetres, on the screen. */
async function at(x: number, y: number) {
	const box = (await page.locator('.bed > svg').boundingBox())!;
	const { width, height } = await page
		.locator('.bed > svg')
		.evaluate((svg) => {
			const { width, height } = (svg as SVGSVGElement).viewBox.baseVal;
			return { width, height };
		});
	return [box.x + (x / width) * box.width, box.y + (y / height) * box.height] as const;
}
const tool = (name: string) =>
	page.locator('.rail').getByRole('button', { name, exact: true }).first().click();
async function press(x: number, y: number) {
	await page.mouse.move(...(await at(x, y)));
	await page.mouse.down();
}
async function pull(from: [number, number], to: [number, number]) {
	await press(...from);
	await page.mouse.move(...(await at((from[0] + to[0]) / 2, (from[1] + to[1]) / 2)));
	await page.mouse.move(...(await at(...to)));
}
/** Within what one pixel and the snapping to the grid may make of it. */
const near = (is: number[], wanted: number[]) =>
	assert.ok(
		is.every((v, i) => Math.abs(v - wanted[i]) < 1.5),
		`${is} is not ${wanted}`
	);

test('a pull up and to the left is the same shape, and one without a side is none', () => {
	assert.deepEqual(pulledShape('rect', { x: 50, y: 40 }, { x: 10, y: 20 }), {
		type: 'rect', x_mm: 10, y_mm: 20, width_mm: 40, height_mm: 20
	});
	assert.equal(pulledShape('rect', { x: 50, y: 40 }, { x: 10, y: 40 }), null);
	assert.ok(pulledShape('line', { x: 50, y: 40 }, { x: 10, y: 40 }));
	assert.equal(pulledShape('line', { x: 50, y: 40 }, { x: 50, y: 40 }), null);
});

test('Shift makes the sides equal, in the direction of the pull', () => {
	assert.deepEqual(pullEnd('rect', { x: 50, y: 50 }, { x: 20, y: 60 }, true), { x: 20, y: 80 });
	const line = pullEnd('line', { x: 0, y: 0 }, { x: 30, y: 2 }, true);
	assert.ok(Math.abs(line.y) < 1e-9 && Math.abs(line.x - 30) < 1e-9);
});

test('a pull gives the shape its size, a click places one of 20 mm', async (t) => {
	if (!(await live(t))) return;
	await go(page);
	await tool('Rectangle');
	await pull([40, 40], [100, 70]);
	assert.match((await page.locator('.pull text').textContent())!.trim(), /^(59|60|61)(\.\d)? × (29|30|31)(\.\d)? mm$/);
	assert.equal((await elements()).length, 0, 'nothing is drawn before the button is up');
	await page.mouse.up();
	await until(async () => (await elements()).length === 1, 'the rectangle');
	near(size((await elements())[0]), [60, 30]);
	near((await elements())[0].box, [40, 40, 100, 70]);
	// In hand at once, so its size can be typed.
	await page.locator('.selection').waitFor({ timeout: 6000 });

	// Inside the shape that is selected: it draws, and does not drag that one along.
	await tool('Ellipse');
	await pull([50, 45], [90, 65]);
	await page.mouse.up();
	await until(async () => (await elements()).length === 2, 'the ellipse');
	const [first, second] = await elements();
	near(first.box, [40, 40, 100, 70]);
	near(size(second), [40, 20]);

	await tool('Line');
	await pull([120, 40], [160, 80]);
	await page.mouse.up();
	await until(async () => (await elements()).length === 3, 'the line');
	near((await elements())[2].box, [120, 40, 160, 80]);

	await tool('Rectangle');
	await page.mouse.click(...(await at(200, 150)));
	await until(async () => (await elements()).length === 4, 'the click');
	near(size((await elements())[3]), [20, 20]);
});

test('Escape during a pull places nothing', async (t) => {
	if (!(await live(t))) return;
	await go(page);
	await tool('Rectangle');
	await pull([40, 40], [100, 70]);
	await page.locator('.pull').waitFor();
	await page.keyboard.press('Escape');
	await page.locator('.pull').waitFor({ state: 'detached' });
	await page.mouse.up();
	await page.waitForTimeout(500);
	assert.equal((await elements()).length, 0);
});

test('a line still goes with two clicks', async (t) => {
	if (!(await live(t))) return;
	await go(page);
	await tool('Line');
	await page.mouse.click(...(await at(40, 40)));
	await page.mouse.click(...(await at(90, 60)));
	await until(async () => (await elements()).length === 1, 'the line');
	near((await elements())[0].box, [40, 40, 90, 60]);
});

const FILE = `<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="150mm" viewBox="0 0 200 150">
  <rect x="20" y="20" width="60" height="40" fill="none" stroke="#ff0000"/>
  <rect x="120" y="20" width="40" height="40" fill="#000000"/>
  <circle cx="50" cy="100" r="20" fill="none" stroke="#0000ff"/></svg>`;

test('a file is one group; a double-click takes one shape out of it', async (t) => {
	if (!(await live(t))) return;
	const form = new FormData();
	form.append('file', new Blob([FILE]), 'drawing.svg');
	assert.ok((await fetch(`${BASE}/api/job/load`, { method: 'POST', body: form })).ok);
	await go(page);
	const name = page.locator('.panel .name').first();

	await page.mouse.click(...(await at(20, 40)));
	await until(async () => /Group of 3/.test(await name.innerText()), 'the group');
	// The middle of the picked shape's frame, where the drag surface lies over it.
	await page.mouse.dblclick(...(await at(140, 40)));
	await until(async () => /Rectangle/.test(await name.innerText()), 'the one shape');

	// It moves by itself.
	const before = await elements();
	await pull([140, 40], [160, 40]);
	await page.mouse.up();
	await until(async () => (await elements())[1].box[0] > before[1].box[0] + 15, 'the move');
	const after = await elements();
	near(after[0].box, before[0].box);
	near(after[2].box, before[2].box);

	// A click on another one takes that one; beside them all it is a group again.
	await page.mouse.click(...(await at(20, 40)));
	await until(async () => (await page.locator('[data-el][aria-pressed="true"]').count()) === 1, 'the other');
	await page.mouse.click(...(await at(250, 200)));
	await page.mouse.click(...(await at(20, 40)));
	await until(async () => /Group of 3/.test(await name.innerText()), 'the group again');
});

test('a layer keeps its colour when another one comes before it', async (t) => {
	if (!(await live(t))) return;
	const form = new FormData();
	form.append('file', new Blob([FILE]), 'drawing.svg');
	await fetch(`${BASE}/api/job/load`, { method: 'POST', body: form });
	const colours = async () =>
		Object.fromEntries(
			(await design()).operations.map((o: { id: string; color: string }) => [o.id, o.color])
		);
	const was = await colours();
	assert.ok(Object.values(was).every((c) => /^#[0-9a-f]{6}$/i.test(String(c)) && c !== '#000000'), JSON.stringify(was));
	await ask('POST', '/api/design/elements', { type: 'point', x_mm: 100, y_mm: 100 });
	for (const type of ['raster', 'cut', 'engrave']) await ask('POST', '/api/design/operations', { type });
	const now = await colours();
	for (const id of Object.keys(was)) assert.equal(now[id], was[id], id);
	assert.equal(new Set(Object.values(now)).size, Object.keys(now).length, JSON.stringify(now));
});

test('every clip art tile stays in its own cell', async (t) => {
	if (!(await live(t))) return;
	const picture = `data:image/svg+xml,${encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="900" height="300"><rect width="900" height="300"/></svg>')}`;
	await page.route('**/api/clipart/search**', (route) =>
		route.fulfill({
			json: {
				results: Array.from({ length: 12 }, (_, i) => ({
					id: `p${i}`, source: 'wikimedia', title: 'Wolf_in_the_snow_by_the_river_at_night.svg', svg_url: 'x',
					thumbnail_url: picture, page_url: 'https://example.org', author: null,
					license: i % 3 ? 'CC0' : 'Creative-Commons-Attribution-Share-Alike-4.0-International'
				})),
				unavailable: {}, has_more: false
			}
		})
	);
	await go(page);
	await page.locator('.rail').getByRole('button', { name: /clipart/i }).first().click();
	page.setDefaultTimeout(6000);
	await page.locator('[role="dialog"] input[type="search"]').fill('wolf');
	await page.keyboard.press('Enter');
	await page.locator('figure').nth(11).waitFor();
	await page.waitForTimeout(300);
	const over = await page.locator('[role="dialog"] .grid').evaluate((grid) => {
		const cells = [...grid.querySelectorAll('figure')].map((f) => f.getBoundingClientRect());
		const parts = [...grid.querySelectorAll('figure')].flatMap((f, i) =>
			[...f.querySelectorAll('.pick, img, .meta')].map((e) => [i, e.getBoundingClientRect()] as const)
		);
		return {
			wide: parts.filter(([i, r]) => r.right > cells[i].right + 1 || r.left < cells[i].left - 1).length,
			cross: cells.filter((a, i) =>
				cells.some((b, j) => j > i && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1)
			).length,
			square: [...grid.querySelectorAll('.pick')].every((p) => {
				const r = p.getBoundingClientRect();
				return Math.abs(r.width - r.height) < 1;
			})
		};
	});
	assert.deepEqual(over, { wide: 0, cross: 0, square: true });
});

test('a finger draws as well', async (t) => {
	if (!(await live(t))) return;
	await go(page);
	await tool('Rectangle');
	const cdp = await page.context().newCDPSession(page);
	const [from, half, to] = await Promise.all([at(40, 40), at(70, 55), at(100, 70)]);
	const touch = (type: 'touchStart' | 'touchMove' | 'touchEnd', spot?: readonly [number, number]) =>
		cdp.send('Input.dispatchTouchEvent', {
			type,
			touchPoints: spot ? [{ x: spot[0], y: spot[1] }] : []
		});
	await touch('touchStart', from);
	for (const spot of [half, to]) await touch('touchMove', spot);
	await touch('touchEnd');
	await until(async () => (await elements()).length === 1, 'the rectangle');
	near(size((await elements())[0]), [60, 30]);
});

test('in another project a click takes the group again', async (t) => {
	if (!(await live(t))) return;
	const bring = async () => {
		await ask('POST', '/api/project/new');
		const form = new FormData();
		form.append('file', new Blob([FILE]), 'drawing.svg');
		await fetch(`${BASE}/api/job/load`, { method: 'POST', body: form });
	};
	const held = () => page.locator('[data-el][aria-pressed="true"]').count();
	await bring();
	await go(page);
	await page.mouse.dblclick(...(await at(140, 40)));
	await until(async () => (await held()) === 1, 'the one shape');
	await bring();
	await until(async () => (await held()) === 0, 'the new project');
	await page.mouse.click(...(await at(20, 40)));
	await until(async () => (await held()) === 3, 'the group');
});
