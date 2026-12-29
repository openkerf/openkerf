/**
 * The lines of a hatch and a wobble on the bed: what burns is what is drawn.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/effect-lines.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser } from 'playwright';
import { noServer } from './no-server.ts';
import { BASE, fresh, open, send } from './layers-live.ts';

let reachable = false;
let browser: Browser | null = null;

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	await browser?.close();
});

const json = async (method: string, path: string, body: unknown) =>
	(await send(method, path, body)).json();
async function shape(x: number, width: number, layer: string, height = width) {
	const body = { type: 'rect', x_mm: x, y_mm: 60 - height / 2, width_mm: width, height_mm: height };
	const [id] = (await json('POST', '/api/design/elements', body)).ids;
	await send('POST', '/api/design/single-layer', { ids: [id], operation_id: layer });
	return id as string;
}

test('the bed draws the lines that burn, under what is drawn inside them', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const layer = (await json('POST', '/api/design/operations', { type: 'cut' })).id;
	const hatched = await shape(40, 60, layer);
	const inside = await shape(60, 20, layer);
	const wobbled = await shape(140, 60, layer);
	await send('POST', '/api/design/effect', { ids: [hatched], effect: 'hatch' });
	await send('POST', '/api/design/effect', { ids: [wobbled], effect: 'wobble' });

	const { page, close } = await open(browser!, { width: 1440, height: 900 }, 'en');
	try {
		// By its own path: how often the outline is drawn, apart from the place to click.
		const drawn = (id: string) =>
			page.evaluate((one) => {
				const own = document.querySelector(`[data-el="${CSS.escape(one)}"]`)!.parentElement!;
				return own.querySelectorAll('path:not(.hit):not(.outside-glow)').length;
			}, id);
		assert.equal(await page.locator('.effect-lines').count(), 2);
		assert.equal(await drawn(hatched), 1);
		assert.equal(await drawn(wobbled), 0, 'the outline of a wobble does not burn');

		const under = await page.evaluate((id) => {
			const lines = [...document.querySelectorAll('.effect-lines')];
			const own = document.querySelector(`[data-el="${CSS.escape(id)}"]`)!;
			return lines.every(
				(one) => one.compareDocumentPosition(own) & Node.DOCUMENT_POSITION_FOLLOWING
			);
		}, inside);
		assert.ok(under, 'a hatch hides what is inside it');

		const click = async (x: number, y: number) => {
			await page.keyboard.press('Escape');
			const per = (await (await fetch(`${BASE}/api/design`)).json()).units_per_mm;
			const at = await page.evaluate(
				({ id, x, y }) => {
					const m = document
						.querySelector<SVGPathElement>(`[data-el="${CSS.escape(id)}"]`)!
						.getScreenCTM()!;
					return { x: m.a * x + m.e, y: m.d * y + m.f };
				},
				{ id: hatched, x: x * per, y: y * per }
			);
			await page.mouse.click(at.x, at.y);
			await page.waitForTimeout(150);
			return page.evaluate(() =>
				[...document.querySelectorAll<SVGElement>('[data-el][aria-pressed="true"]')].map(
					(one) => one.dataset.el
				)
			);
		};
		assert.deepEqual(await click(92, 60), [hatched], 'a click on a line');
		assert.deepEqual(await click(60, 60), [inside], 'a click on the edge of the shape inside');
		assert.deepEqual(await click(170, 60), [], 'nothing is drawn in the middle of a wobble');

		// Out of sight with their own layer; the outline has a layer of its own.
		const design = await (await fetch(`${BASE}/api/design`)).json();
		const hatch = design.elements.find((one: { id: string }) => one.id === hatched).effect;
		await send('PATCH', `/api/design/operations/${hatch.operation_ids[0]}`, { output: false });
		await page.reload();
		await page.waitForSelector('.effect-lines', { state: 'attached' });
		assert.equal(await page.locator('.effect-lines.gedempt, .effect-lines[stroke-opacity="0.4"]').count(), 1);
	} finally {
		await close();
	}
});

test('what does not burn is not drawn as burning, and lines off the bed are a warning', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await fresh();
	const layer = (await json('POST', '/api/design/operations', { type: 'cut' })).id;
	const low = await shape(60, 60, layer, 0.8);
	const off = await shape(-20, 40, layer);
	for (const id of [low, off]) await send('POST', '/api/design/effect', { ids: [id], effect: 'hatch' });
	// Only the hatches burn from here on, and in the low one there is no room for a line.
	await send('PATCH', `/api/design/operations/${layer}`, { output: false });

	const { page, close } = await open(browser!, { width: 1440, height: 900 }, 'en');
	try {
		assert.equal(await page.locator('.effect-lines').count(), 1);
		const own = page.locator('g', { has: page.locator(`> [data-el="${low}"]`) }).last();
		assert.equal(await own.locator('path.gedempt').count(), 1, 'drawn as a layer that is off');
		assert.equal(await page.locator('.outside-glow').count(), 1, 'its lines burn off the bed');

		// From right to left over the lines, clear of the outline.
		const per = (await (await fetch(`${BASE}/api/design`)).json()).units_per_mm;
		const at = (x: number, y: number) =>
			page.evaluate(
				({ id, x, y }) => {
					const m = document
						.querySelector<SVGPathElement>(`[data-el="${CSS.escape(id)}"]`)!
						.getScreenCTM()!;
					return { x: m.a * x + m.e, y: m.d * y + m.f };
				},
				{ id: off, x: x * per, y: y * per }
			);
		// Starts beside the shape: a drag that starts on it moves it.
		const [from, to] = [await at(30, 55), await at(12, 65)];
		await page.mouse.move(from.x, from.y);
		await page.mouse.down();
		await page.mouse.move(to.x, to.y, { steps: 5 });
		await page.mouse.up();
		await page.waitForTimeout(150);
		const chosen = await page.evaluate(() =>
			[...document.querySelectorAll<SVGElement>('[data-el][aria-pressed="true"]')].map((one) => one.dataset.el)
		);
		assert.deepEqual(chosen, [off]);
	} finally {
		await close();
	}
});
