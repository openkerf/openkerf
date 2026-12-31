/**
 * A page in the panel, in the browser: the picture on the bed is the result, and only a
 * picture.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/panel-page-live.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 * Everything here goes through the controls a user has. The rules of the picture itself, such
 * as a late answer, are in `panel-page.test.ts`.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, design, go, start, until } from './project-live.ts';

let reachable = false;
let browser: Browser | null = null;
before(async () => {
	reachable = await alive();
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	await browser?.close();
	if (reachable) await clearProjects(/^(Untitled|Naamloos)/);
});

type Shape = { id: string; path: string; bridges: { path: string } | null; text: { text: string } | null };
const shape = async (body: Record<string, unknown>): Promise<string> =>
	(await ask('POST', '/api/design/elements', body)).ids[0];
const rect = (x: number, y = 40) =>
	shape({ type: 'rect', x_mm: x, y_mm: y, width_mm: 40, height_mm: 30 });
const text = (words = 'BOO') =>
	shape({ type: 'text', x_mm: 60, y_mm: 150, text: words, font_size_mm: 30 });
const fresh = () => ask('POST', '/api/project/new');

/** One of each kind of shape, and which ids are selected with it. */
const SHAPES: Record<string, () => Promise<string[]>> = {
	'a rectangle': async () => [await rect(40)],
	'a circle': async () => [await shape({ type: 'circle', cx_mm: 90, cy_mm: 80, r_mm: 25 })],
	'a path': async () => {
		await ask('POST', '/api/design/path', {
			points: [[40, 40], [100, 45], [90, 100], [50, 80]],
			closed: true
		});
		return [(await design()).elements[0].id];
	},
	'a group': async () => {
		const ids = [await rect(40), await rect(100)];
		await ask('POST', '/api/design/group', { ids });
		return (await design()).elements.map((one: Shape) => one.id);
	},
	'a rotated shape': async () => {
		const id = await rect(60);
		await ask('POST', '/api/design/rotate', { ids: [id], angle_deg: 20 });
		return [(await design()).elements[0].id];
	}
};

async function select(page: Page, ids: string[]) {
	await page.goto(`${BASE}/?tab=design${ids.length ? `&select=${ids.map(encodeURIComponent).join(',')}` : ''}`);
	await page.locator('[data-el]').first().waitFor({ state: 'attached', timeout: 20000 });
	await page.waitForTimeout(500);
}
/** The row of the menu behind *More*, the same rows as a right-click gives. */
async function choose(page: Page, ...names: RegExp[]) {
	await page.locator('.stage').getByRole('button', { name: /^(More|Meer)/ }).first().click();
	for (const name of names) await page.getByRole('menuitem', { name }).first().click();
	await page.locator('.page').waitFor({ timeout: 5000 });
}
const TOOLS = {
	corners: [/^Corners/],
	offset: [/^Edit path/, /^Offset/],
	stencil: [/^Make a stencil/]
};

const picture = (page: Page) =>
	page.locator('.edit-preview path.under').evaluateAll((all) => all.map((one) => one.getAttribute('d')!));
const drawn = async (page: Page) => {
	await until(async () => (await picture(page)).length > 0, 'the picture');
	return picture(page);
};
const settled = async (page: Page) => {
	// Rest, question and answer: still the same after that is the last one.
	let last = '';
	await until(async () => {
		const now = JSON.stringify(await picture(page));
		const same = now === last && now !== '[]';
		last = now;
		await page.waitForTimeout(300);
		return same;
	}, 'a picture that stands still');
	return picture(page);
};
const numbers = (path: string) => (path.match(/-?\d+(\.\d+)?(e-?\d+)?/gi) ?? []).map(Number);

/** The same lines, compared by coordinate, whatever order they come in. */
function sameLines(shown: string[], made: string[], per: number, what: string) {
	const left = [...made];
	for (const path of shown) {
		const want = numbers(path);
		const at = left.findIndex((one) => {
			const have = numbers(one);
			return have.length === want.length && have.every((n, i) => Math.abs(n - want[i]) <= 0.01 * per);
		});
		assert.ok(at >= 0, `${what}: nothing on the bed has the coordinates of the picture`);
		left.splice(at, 1);
	}
}
const lines = async () =>
	(await design()).elements.map((one: Shape) => one.bridges?.path || one.path) as string[];

/** Everything a picture may not touch. */
async function kept() {
	const now = await design();
	return JSON.stringify([
		now.work,
		now.elements.map((one: Shape) => [one.id, one.path]),
		now.operations.map((one: { id: string; element_ids: string[] }) => [one.id, one.element_ids])
	]);
}

const field = (page: Page, name: string) => page.locator('.page').getByLabel(name, { exact: true });

for (const [tool, shapes, name, value] of [
	['corners', ['a rectangle', 'a path', 'a group', 'a rotated shape'], 'Size (mm)', '5'],
	['offset', Object.keys(SHAPES), 'Distance (mm)', '-4']
] as const)
	for (const kind of shapes)
		test(`${tool} of ${kind}: what the bed shows is what Enter makes, in one step of undo`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			await fresh();
			const ids = await SHAPES[kind]();
			const was = await lines();
			const { page, close } = await start(browser);
			try {
				await select(page, ids);
				await choose(page, ...TOOLS[tool]);
				await field(page, name).fill(value);
				const shown = await settled(page);
				assert.equal(shown.length, ids.length);
				await field(page, name).press('Enter');
				await page.locator('.page').waitFor({ state: 'detached' });
				const now = await design();
				sameLines(shown, await lines(), now.units_per_mm, tool);
				assert.notDeepEqual(await lines(), was);
				assert.equal((await picture(page)).length, 0, 'the picture stays after applying');
				await ask('POST', '/api/design/undo');
				sameLines(was, await lines(), now.units_per_mm, 'after one undo');
				assert.equal((await lines()).length, was.length);
			} finally {
				await close();
			}
		});

for (const style of ['Round', 'Chamfer'])
	test(`corners, ${style}: the page says beforehand what stays a rectangle and what does not`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await fresh();
		const ids = [await rect(40), await shape({ type: 'circle', cx_mm: 190, cy_mm: 65, r_mm: 25 })];
		const { page, close } = await start(browser);
		try {
			await select(page, ids);
			await choose(page, ...TOOLS.corners);
			await page.getByRole('radio', { name: style }).click();
			await settled(page);
			const said = await page.locator('.page').innerText();
			assert.match(said, style === 'Round' ? /It stays a rectangle/ : /The shape becomes a path/);
			// The circle has no corners: named, with the reason, before anything is done.
			assert.match(said, /Not changed, because the sides are not straight or are too short: Ellipse\./);
			// A smaller size does nothing for a circle.
			assert.doesNotMatch(said, /smaller/);
			assert.match(said, new RegExp(`1 shape gets ${style === 'Round' ? 'round' : 'chamfered'} corners`));
			await page.getByRole('button', { name: 'Apply' }).click();
			await page.locator('.page').waitFor({ state: 'detached' });
			assert.equal((await design()).elements.length, 2);
		} finally {
			await close();
		}
	});

test('a stencil shows its bridges, says what it found, and makes exactly those', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const id = await text();
	const was = await lines();
	const { page, close } = await start(browser);
	try {
		await select(page, [id]);
		await choose(page, ...TOOLS.stencil);
		await field(page, 'Bridges per island').fill('3');
		const shown = await settled(page);
		const said = await page.locator('.page footer').innerText();
		await field(page, 'Bridge width (mm)').press('Enter');
		await page.locator('.page').waitFor({ state: 'detached' });
		const now = await design();
		sameLines(shown, await lines(), now.units_per_mm, 'stencil');
		// Two loose parts in the B and one in each O; measured, nine bridges fit.
		assert.match(said, /^4 [^]*\b9 bridges/);
		await ask('POST', '/api/design/undo');
		assert.deepEqual(await lines(), was);
	} finally {
		await close();
	}
});

test('a stencil of nothing loose is refused on the page, before and after Apply', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const id = await rect(40);
	const { page, close } = await start(browser);
	try {
		await select(page, [id]);
		await choose(page, ...TOOLS.stencil);
		await page.locator('.page .refusal').waitFor();
		assert.match(await page.locator('.page .refusal').innerText(), /Nothing falls out of this shape/);
		const was = await kept();
		await page.getByRole('button', { name: 'Apply' }).click();
		await page.waitForTimeout(800);
		assert.equal(await page.locator('.page .refusal').count(), 1);
		assert.equal(await kept(), was);
		// Not a second time in the corner of the screen.
		assert.equal(await page.locator('.notices .notice').count(), 0);
	} finally {
		await close();
	}
});

test('twenty changes and Escape leave everything as it was, and the selection stays', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const ids = [await rect(40), await rect(100)];
	await ask('POST', '/api/project/save');
	const { page, close } = await start(browser);
	try {
		await select(page, ids);
		const was = await kept();
		const time = await ask('GET', '/api/job/estimate');
		const written: string[] = [];
		page.on('request', (request) => {
			if (request.method() !== 'GET' && !JSON.parse(request.postData() ?? '{}').preview)
				written.push(`${request.method()} ${request.url()}`);
		});
		await choose(page, ...TOOLS.corners);
		for (let i = 0; i < 20; i++) {
			await field(page, 'Size (mm)').press(i % 3 ? 'ArrowUp' : 'ArrowDown');
			if (i % 4 === 0) await page.waitForTimeout(200);
		}
		await settled(page);
		await page.keyboard.press('Escape');
		await page.locator('.page').waitFor({ state: 'detached' });
		assert.equal((await picture(page)).length, 0);
		assert.deepEqual(written, []);
		assert.equal(await kept(), was);
		assert.deepEqual(await ask('GET', '/api/job/estimate'), time);
		assert.equal((await ask('GET', '/api/projects')).filter((one: { current: boolean }) => one.current).length, 1);
		assert.match(new URL(page.url()).search, /select=[^&]*%2C|select=[^&]*,/, 'the selection is gone');
		// The next undo takes back the last rectangle, not something of the page.
		await ask('POST', '/api/design/undo');
		assert.equal((await design()).elements.length, 1);
	} finally {
		await close();
	}
});

test('the page follows the selection, and with nothing selected Apply says why it is off', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const [first, second] = [await rect(40), await rect(200)];
	const { page, close } = await start(browser);
	try {
		await select(page, [first]);
		await choose(page, ...TOOLS.corners);
		const one = await settled(page);
		await page.locator(`[data-el="${second}"]`).focus();
		await page.keyboard.press('Enter');
		await until(async () => {
			const now = await picture(page);
			return now.length === 1 && now[0] !== one[0];
		}, 'the picture of the other one');
		assert.equal(await page.locator('g.faded').count(), 1);
		assert.equal(await page.locator(`g.faded [data-el="${second}"]`).count(), 1);
		// Beside everything.
		await page.locator('.bed > svg').click({ position: { x: 8, y: 300 } });
		await until(async () => (await picture(page)).length === 0, 'no picture');
		assert.match(await page.locator('.page footer').innerText(), /Select a shape first/);
		assert.equal(await page.getByRole('button', { name: 'Apply' }).isDisabled(), true);
	} finally {
		await close();
	}
});

for (const [name, leave] of [
	['the Burn tab', (page: Page) => page.locator('#paneltab-job').click()],
	['the tab it is in', (page: Page) => page.locator('#paneltab-design').click()],
	['another tool', (page: Page) => page.getByRole('button', { name: 'Rectangle', exact: true }).first().click()]
] as const)
	test(`${name} closes the page without applying`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await fresh();
		const id = await rect(40);
		const { page, close } = await start(browser);
		try {
			await select(page, [id]);
			const was = await kept();
			await choose(page, ...TOOLS.offset);
			await drawn(page);
			await leave(page);
			await page.locator('.page').waitFor({ state: 'detached' });
			await page.waitForTimeout(500);
			assert.equal((await picture(page)).length, 0);
			assert.equal(await kept(), was);
		} finally {
			await close();
		}
	});

for (const [width, height, language] of [
	[1440, 900, 'en'],
	[1024, 768, 'nl']
] as const)
	test(`the bed keeps its place and the buttons stay in sight at ${width}, from the Burn tab too`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await fresh();
		const id = await text();
		const { page, close } = await start(browser, width, height, language);
		const bed = () => page.locator('.bed > svg').boundingBox();
		try {
			await select(page, [id]);
			await page.locator('#paneltab-job').click();
			await page.waitForTimeout(500);
			const was = await bed();
			await choose(page, language === 'en' ? /^Edit text/ : /^Tekst bewerken/);
			await drawn(page);
			assert.deepEqual(await bed(), was, 'the drawing jumps');
			const panel = (await page.locator('.page').boundingBox())!;
			const stage = (await page.locator('.stage').boundingBox())!;
			assert.ok(panel.x >= stage.x + stage.width, 'the page lies over the bed');
			// The open list of typefaces makes the page scroll; the buttons do not.
			await page.locator('.page details summary').click();
			await page.waitForTimeout(400);
			for (const button of await page.locator('.page footer .btn').all()) {
				const box = (await button.boundingBox())!;
				assert.ok(box.y + box.height <= height, `a button ends at ${box.y + box.height}`);
			}
			await page.locator('.page header button').click();
			await page.locator('.page').waitFor({ state: 'detached' });
			assert.equal(await page.locator('#paneltab-job').getAttribute('aria-selected'), 'true');
			assert.deepEqual(await bed(), was);
			assert.equal(await page.evaluate(() => document.activeElement === document.body), false);
		} finally {
			await close();
		}
	});

test('a click with the text tool, typing and Enter: the text stands where the picture was', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const { page, close } = await start(browser);
	try {
		await go(page);
		const tool = () => page.getByRole('button', { name: 'Text', exact: true }).first();
		await tool().click();
		await page.locator('.bed > svg').click({ position: { x: 200, y: 200 } });
		await page.locator('.page').waitFor();
		assert.equal(await page.locator('.blank').count(), 1, 'an empty bed says how to start');
		await page.keyboard.type('Hallo');
		const there = await settled(page);
		assert.equal(await page.locator('.blank').count(), 0, '"Empty bed" ran through the text');
		// Another place, and the words are still there and the field has the focus again.
		await page.locator('.bed > svg').click({ position: { x: 400, y: 300 } });
		await until(async () => (await picture(page))[0] !== there[0], 'the other place');
		await page.keyboard.type(' jij');
		const shown = await settled(page);
		await page.keyboard.press('Enter');
		await page.locator('.page').waitFor({ state: 'detached' });
		const now = await design();
		assert.deepEqual(now.elements.map((one: Shape) => one.text?.text), ['Hallo jij']);
		sameLines(shown, await lines(), now.units_per_mm, 'text');
		await until(async () => (await tool().getAttribute('aria-pressed')) === 'false', 'the arrow back');
	} finally {
		await close();
	}
});

test('a new text left halfway is still there the next time; Enter at once places what was typed', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const { page, close } = await start(browser);
	const click = () => page.locator('.bed > svg').click({ position: { x: 200, y: 200 } });
	try {
		await go(page);
		await page.getByRole('button', { name: 'Text', exact: true }).first().click();
		await click();
		await page.keyboard.type('Hal');
		await page.keyboard.press('Escape');
		await page.locator('.page').waitFor({ state: 'detached' });
		assert.equal((await design()).elements.length, 0);
		await click();
		assert.equal(await field(page, 'Text').inputValue(), 'Hal');
		await page.keyboard.press('End');
		// No waiting for the picture.
		await page.keyboard.type('lo');
		await page.keyboard.press('Enter');
		await until(async () => (await design()).elements.length === 1, 'the text');
		assert.equal((await design()).elements[0].text.text, 'Hallo');
	} finally {
		await close();
	}
});

test('a double-click on a text changes it, in one step; Cancel leaves it', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const id = await text('BOO');
	const { page, close } = await start(browser);
	try {
		await go(page);
		const twice = async () => {
			const box = (await page.locator(`[data-el="${id}"]`).boundingBox())!;
			await page.mouse.dblclick(box.x + box.width * 0.6, box.y + box.height / 2);
			await page.locator('.page').waitFor({ timeout: 5000 });
		};
		await twice();
		assert.equal(await field(page, 'Text').inputValue(), 'BOO');
		await field(page, 'Text').fill('BOE');
		await settled(page);
		await page.getByRole('button', { name: 'Cancel' }).click();
		await page.locator('.page').waitFor({ state: 'detached' });
		assert.equal((await design()).elements[0].text.text, 'BOO');
		await twice();
		assert.equal(await field(page, 'Text').inputValue(), 'BOO');
		await field(page, 'Text').fill('BOEK');
		const shown = await settled(page);
		await page.keyboard.press('Enter');
		await page.locator('.page').waitFor({ state: 'detached' });
		const now = await design();
		assert.equal(now.elements[0].text.text, 'BOEK');
		sameLines(shown, await lines(), now.units_per_mm, 'edited text');
		await ask('POST', '/api/design/undo');
		assert.equal((await design()).elements[0].text.text, 'BOO');
	} finally {
		await close();
	}
});

test('fifty shapes: the picture is there within 300 ms of the last change', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const ids: string[] = [];
	for (let i = 0; i < 50; i++)
		ids.push(await shape({ type: 'rect', x_mm: 5 + 45 * (i % 10), y_mm: 5 + 40 * Math.floor(i / 10), width_mm: 35, height_mm: 30 }));
	const { page, close } = await start(browser);
	try {
		await select(page, ids);
		const took: Record<string, number> = {};
		for (const [tool, name] of [['corners', 'Size (mm)'], ['offset', 'Distance (mm)']] as const) {
			await choose(page, ...TOOLS[tool]);
			await settled(page);
			const times: number[] = [];
			for (let i = 0; i < 6; i++) {
				const input = field(page, name);
				times.push(
					await input.evaluate(
						(node) =>
							new Promise<number>((done) => {
								const path = () => document.querySelector('.edit-preview path')?.getAttribute('d');
								const was = path();
								const from = performance.now();
								node.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowUp', bubbles: true }));
								const seen = () =>
									path() !== was ? done(performance.now() - from) : requestAnimationFrame(seen);
								seen();
							})
					)
				);
				await page.waitForTimeout(150);
			}
			took[tool] = Math.round(times.sort((a, b) => a - b)[2]);
			await page.keyboard.press('Escape');
			await page.locator('.page').waitFor({ state: 'detached' });
		}
		t.diagnostic(`ms, middle of six: ${JSON.stringify(took)}`);
		for (const [tool, ms] of Object.entries(took)) assert.ok(ms <= 300, `${tool} took ${ms} ms`);
	} finally {
		await close();
	}
});

for (const [name, open] of [
	['the material', (page: Page) => page.locator('.topbar').getByRole('button', { name: /material/i }).first().click()],
	['notifications', (page: Page) => page.locator('.bell').click()]
] as const)
	test(`${name} is a page with only a way back, in the tab you are in`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await fresh();
		await rect(40);
		const { page, close } = await start(browser);
		try {
			await page.goto(`${BASE}/?tab=layers`);
			await page.locator('[data-layer]').first().waitFor();
			await open(page);
			await page.locator('.page').waitFor();
			await page.waitForTimeout(200);
			assert.equal(await page.locator('.page footer').count(), 0);
			assert.equal(await page.locator('[role="dialog"]').count(), 0);
			// On a control of the page, whichever that is: a laser nobody described asks a field.
			assert.equal(await page.evaluate(() => Boolean(document.activeElement?.matches('.page :is(button, select, input)'))), true);
			assert.equal(await page.locator('#paneltab-layers').getAttribute('aria-selected'), 'true');
			await page.keyboard.press('Escape');
			await page.locator('.page').waitFor({ state: 'detached' });
			await page.locator('[data-layer]').first().waitFor();
		} finally {
			await close();
		}
	});

/**
 * Measured before: 600 mm went to the server, "4,5 mm" was no number, and 2.6 bridges were
 * silently made 3. A page that has its reason above the button said another one beside it.
 */
test('a number field says what is wrong with a value, and takes the unit along', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const id = await rect(40);
	const { page, close } = await start(browser);
	try {
		await select(page, [id]);
		await choose(page, ...TOOLS.corners);
		const size = page.locator('.page input[inputmode]').first();
		const said = () => page.locator('.page').innerText();
		const apply = page.locator('.page .btn.primary');
		await size.fill('600');
		await page.waitForTimeout(400);
		assert.match(await said(), /500 at most/);
		assert.match(await said(), /Correct the marked value first/);
		assert.equal(await apply.isDisabled(), true);
		await size.fill(' 4.5 mm ');
		await settled(page);
		assert.match(await said(), /round corners of 4\.5 mm/);
		assert.equal(await apply.isDisabled(), false);
		await page.keyboard.press('Escape');
		await choose(page, ...TOOLS.stencil);
		const per = page.locator('.page input[inputmode]').nth(1);
		await per.fill('2.6');
		await page.waitForTimeout(400);
		assert.match(await said(), /whole number/);
		assert.equal(await apply.isDisabled(), true);
	} finally {
		await close();
	}
});

/**
 * Measured before: typing "Eik 3 mm" zoomed the bed, Backspace deleted the selected shape,
 * and after a longer text the panel said the shape was scaled and offered to squeeze it back.
 */
test('another material is typed in its own field, and then what stands in its place has the focus', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const id = await rect(40);
	const { page, close } = await start(browser);
	const name = `Panel ${Date.now()}`;
	try {
		await select(page, [id]);
		await page.locator('.topbar').getByRole('button', { name: /material/i }).first().click();
		const add = page.locator('.page').getByRole('button', { name: 'Add another material' });
		const at = () => page.evaluate(() => document.activeElement?.textContent?.trim());
		for (const [last, next] of [['Escape', 'Add another material'], ['Enter', 'Change']]) {
			await add.click();
			await page.keyboard.type(`${name}x`);
			await page.keyboard.press('Backspace');
			assert.equal(await page.locator('.page').getByRole('textbox', { name: 'Add another material' }).inputValue(), name);
			await page.keyboard.press(last);
			await page.locator('.page').getByRole('button', { name: next }).waitFor();
			await page.waitForTimeout(300);
			assert.equal(await at(), next, `after ${last}`);
		}
		await page.keyboard.press('Backspace');
		await page.waitForTimeout(300);
		assert.equal((await design()).elements.length, 1);
	} finally {
		await close();
		const all = await ask('GET', '/api/library/materials');
		for (const one of all.materials ?? all)
			if (one.name === name) await ask('DELETE', `/api/library/materials/${one.id}`);
	}
});

test('a text that was changed on its page is not "scaled" afterwards', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const { page, close } = await start(browser);
	try {
		await select(page, [await text('BOO')]);
		await choose(page, /^Edit text/);
		await page.locator('.page input').first().fill('BOOMERANG');
		await page.keyboard.press('Enter');
		await page.locator('.page').waitFor({ state: 'detached', timeout: 15000 });
		await page.waitForTimeout(800);
		const panel = await page.locator('#panel-tabpanel').innerText();
		assert.match(panel, /BOOMERANG/);
		assert.doesNotMatch(panel, /Since you selected it/);
	} finally {
		await close();
	}
});

/** Nobody typed the speed and power a hatch or a wobble burns with, so the screen says them. */
test('a hatch and a wobble say in which layer they burn, for as long as that is so', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	for (const [name, row, said] of [
		['Hatch', /^Hatch/, /The hatch is in its own layer “Hatch”: [\d.]+ mm\/s, [\d.]+%\./],
		['Wobble', /^Wobble/, /The wobble is in its own layer “Wobble” and replaces the outline: [\d.]+ mm\/s/]
	] as const) {
		await fresh();
		const id = await rect(40);
		const { page, close } = await start(browser);
		try {
			await select(page, [id]);
			await page.locator('.stage').getByRole('button', { name: /^More/ }).first().click();
			await page.getByRole('menuitem', { name: /^Edit path/ }).first().click();
			await page.getByRole('menuitem', { name: row }).first().click();
			const panel = page.locator('#panel-tabpanel');
			const message = page.locator('.notices .said');
			await message.getByText(said).waitFor({ timeout: 10000 });
			const layer = (await design()).operations.find((one: { label: string }) => one.label === name);
			const [speed, power] = ((await message.innerText()).match(/([\d.]+) mm\/s, ([\d.]+)%/) ?? []).slice(1);
			assert.deepEqual([Number(speed), Number(power)], [layer.speed, layer.power / 10]);

			// Without the layer the sentence is not true any more, and a wobbled shape burns nowhere.
			await ask('DELETE', `/api/design/operations/${layer.id}`);
			await message.waitFor({ state: 'detached', timeout: 5000 });
			assert.equal(/in no layer/.test(await panel.innerText()), name === 'Wobble');
		} finally {
			await close();
		}
	}
});

test('an offset says that the new path needs a layer, and leaves it selected for that', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const id = await rect(40);
	const { page, close } = await start(browser);
	try {
		await select(page, [id]);
		await choose(page, ...TOOLS.offset);
		await settled(page);
		assert.match(await page.locator('.page').innerText(), /burns once you put it in a layer/);
		await field(page, 'Distance (mm)').press('Enter');
		await page.locator('.page').waitFor({ state: 'detached' });
		const now = await design();
		const made = now.elements.find((one: Shape) => one.id !== id);
		await until(async () => (await page.locator('.selected').count()) > 0, 'the selection');
		assert.equal(await page.locator(`[data-el="${made.id}"]`).getAttribute('aria-pressed'), 'true');
		assert.equal(await page.locator(`[data-el="${id}"]`).getAttribute('aria-pressed'), 'false');
	} finally {
		await close();
	}
});

test('a picture that takes long says so, and the last one stays meanwhile', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	const id = await rect(40);
	const { page, close } = await start(browser);
	try {
		await select(page, [id]);
		await choose(page, ...TOOLS.offset);
		const [was] = await settled(page);
		await page.route('**/api/design/offset', async (route) => {
			await new Promise((done) => setTimeout(done, 1500));
			await route.continue().catch(() => {});
		});
		await field(page, 'Distance (mm)').fill('7');
		await page.getByText('Working out the result…').waitFor({ timeout: 1200 });
		assert.deepEqual(await picture(page), [was]);
		await page.getByText('Working out the result…').waitFor({ state: 'detached', timeout: 4000 });
		assert.notDeepEqual(await picture(page), [was]);
	} finally {
		await close();
	}
});
