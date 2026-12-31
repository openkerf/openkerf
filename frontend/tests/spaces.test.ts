/**
 * The workspaces of part 4: the material library, the test grid, the cut path, the rail
 * and the Burn tab, in the running app.
 *
 *   OK_BASE=http://127.0.0.1:8181 node --test frontend/tests/spaces.test.ts
 *
 * Shares one engine with the other browser tests, so `--test-concurrency=1`. Nothing is
 * sent to a machine: `/api/job/start` is answered here, in the browser, and the scratch
 * server's emulated Ruida plays the burning (`/api/gauntlet/state`).
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';

const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8181';
const DESK = { width: 1440, height: 900 };
const TAB = { width: 1024, height: 768 };
const SIZES = [DESK, TAB];

let reachable = false;
let browser: Browser | null = null;
let birch = 0;
let long = 0;

async function send(path: string, body: unknown = {}, method = 'POST') {
	const response = await fetch(`${BASE}${path}`, {
		method,
		headers: { 'content-type': 'application/json' },
		body: JSON.stringify(body)
	});
	const text = await response.text();
	assert.ok(response.ok, `${method} ${path}: ${response.status} ${text.slice(0, 200)}`);
	return text ? JSON.parse(text) : null;
}
const state = (body: unknown) => send('/api/gauntlet/state', body);

async function on<T>(size: { width: number; height: number }, work: (page: Page) => Promise<T>, tab = 'design', lang = 'en') {
	const context = await browser!.newContext({ viewport: size, hasTouch: size.width < 1200 });
	await context.addInitScript((l) => localStorage.setItem('openkerf.language', l), lang);
	const page = await context.newPage();
	try {
		await page.goto(`${BASE}/?tab=${tab}`, { waitUntil: 'domcontentloaded' });
		await page.waitForSelector('.statusbar', { timeout: 20000 });
		await page.waitForTimeout(1000);
		return await work(page);
	} finally {
		await context.close();
	}
}

const door = (page: Page, name: string) => page.locator('.rail button.tool').filter({ hasText: name }).first();
/** By finger where there is one: a control that only answers a mouse is found here. */
const press = (page: Page, target: ReturnType<Page['locator']>) =>
	(page.viewportSize()?.width ?? 0) < 1200 ? target.tap() : target.click();

/** One window, at most one main button, at its foot and on the screen. */
async function oneMain(page: Page) {
	const seen = await page.evaluate(() => {
		const dialogs = [...document.querySelectorAll('[role="dialog"]')];
		const mains = [...(dialogs[0]?.querySelectorAll<HTMLElement>('.btn.primary') ?? [])].filter((b) => b.offsetParent);
		return {
			dialogs: dialogs.length,
			mains: mains.map((b) => {
				const box = b.getBoundingClientRect();
				return { text: b.textContent?.trim() ?? '', foot: Boolean(b.closest('footer')), off: (b as HTMLButtonElement).disabled, why: b.title, inView: box.top >= 0 && box.bottom <= innerHeight };
			})
		};
	});
	assert.equal(seen.dialogs, 1);
	assert.equal(seen.mains.length, 1, JSON.stringify(seen.mains));
	assert.ok(seen.mains[0].foot && seen.mains[0].inView, JSON.stringify(seen.mains));
	return seen.mains[0];
}

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	browser = await chromium.launch();
	birch = (await send('/api/library/materials', { name: 'Windows birch' })).id;
	long = (await send('/api/library/materials', { name: 'Populierentriplex gelakt (watervast verlijmd)' })).id;
	const setting = (material_id: number, operation: string, speed_mm_s: number, power_percent: number) =>
		send('/api/library/presets', { material_id, operation, thickness_mm: 3, speed_mm_s, power_percent, passes: 1 });
	await setting(birch, 'snijden', 11, 61);
	await setting(birch, 'graveren-raster', 310, 23);
	await setting(long, 'snijden', 9, 70);
});

after(async () => {
	await browser?.close();
	if (!reachable) return;
	await state({ phase: 'idle', job: null });
	for (const id of [birch, long])
		await fetch(`${BASE}/api/library/materials/${id}?with_everything=true`, { method: 'DELETE' });
	await send('/api/project/new');
});

/** In red the two shapes go in "Outline"; in another colour they get a third layer. */
async function twoLayers(color = '#e5484d') {
	await send('/api/project/new');
	await send('/api/design/palette', { color });
	await send('/api/design/operations', { type: 'cut', label: 'Outline', speed: 20, power_percent: 40 });
	await send('/api/design/operations', { type: 'raster', label: 'Logo', speed: 100, power_percent: 20 });
	await send('/api/design/elements', { type: 'rect', x_mm: 20, y_mm: 20, width_mm: 60, height_mm: 40 });
	await send('/api/design/elements', { type: 'rect', x_mm: 120, y_mm: 60, width_mm: 60, height_mm: 40 });
}

test('the library: choose a setting, and one button gives it to the layer it names', async (t) => {
	if (!reachable) return noServer(t, BASE);
	for (const size of SIZES) {
		await twoLayers();
		await on(size, async (page) => {
			await press(page, door(page, 'Material'));
			await page.waitForSelector('[role="dialog"] .materials');
			let main = await oneMain(page);
			assert.equal(main.text, 'Use for “Outline”');
			assert.equal(main.off, true);
			assert.equal(main.why, 'Choose a setting first');

			await press(page, page.locator('.materials .matrij', { hasText: 'Windows birch' }));
			// Not for this kind of layer: off, and the reason is on the screen, not only in a tooltip.
			await press(page, page.locator('.preset .pickrow', { hasText: '310' }));
			main = await oneMain(page);
			assert.equal(main.off, true);
			assert.equal(main.why, 'This setting is for another kind of layer');
			assert.match(await page.locator('[role="dialog"] footer .reason').innerText(), /This setting is for/);

			await press(page, page.locator('.preset .pickrow', { hasText: '11' }).first());
			assert.equal((await oneMain(page)).off, false);
			await press(page, page.locator('[role="dialog"] footer .btn.primary'));
			await page.waitForSelector('[role="dialog"]', { state: 'detached', timeout: 10000 });
		});
		const layer = (await (await fetch(`${BASE}/api/design`)).json()).operations.find((o: { label: string }) => o.label === 'Outline');
		assert.equal(layer.speed, 11, 'the setting did not reach the layer');
	}
});

test('the library: names and badges are whole at both sizes', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await twoLayers();
	for (const size of SIZES)
		await on(size, async (page) => {
			await press(page, door(page, 'Material'));
			await page.waitForSelector('[role="dialog"] .materials');
			await page.waitForTimeout(400);
			const broken = await page.evaluate(() => {
				const out: string[] = [];
				for (const el of document.querySelectorAll<HTMLElement>('.matname, .preset .operation, .preset .badge, .preset .size')) {
					if (el.scrollWidth > el.clientWidth + 1 && getComputedStyle(el).display !== 'inline') out.push(`cut off: ${el.textContent?.trim()}`);
					// A word on two lines has two boxes.
					const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
					for (let node = walk.nextNode(); node; node = walk.nextNode())
						for (const word of (node.textContent ?? '').matchAll(/\S+/g)) {
							const range = document.createRange();
							range.setStart(node, word.index);
							range.setEnd(node, word.index + word[0].length);
							if (new Set([...range.getClientRects()].map((r) => Math.round(r.top))).size > 1) out.push(`broken: ${word[0]}`);
						}
				}
				return out;
			});
			assert.deepEqual(broken, [], `at ${size.width}`);
		});
});

test('the library: what you do now and then is a view of its own, with a way back', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await twoLayers();
	await on(TAB, async (page) => {
		await press(page, door(page, 'Material'));
		await page.waitForSelector('[role="dialog"] .materials');
		const more = page.locator('[role="dialog"] .bar button[aria-haspopup="menu"]');
		const views: [string, string][] = [
			['Find starting values', 'section.offer'],
			['Import and export', '.uitknoppen'],
			['Machine profiles', '.profiles']
		];
		await more.tap();
		const rows = await page.locator('[role="menuitem"]').allInnerTexts();
		assert.equal(rows.length, 4, rows.join(' / '));
		await page.keyboard.press('Escape');
		for (const [i, [, inside]] of [0, 2, 3].map((row, at) => [row, views[at]] as const)) {
			await more.tap();
			await page.locator('[role="menuitem"]').nth(i).tap();
			await page.waitForSelector(`[role="dialog"] ${inside}`, { timeout: 10000 });
			assert.equal(await page.locator('[role="dialog"]').count(), 1);
			assert.equal(await page.locator('.materials').count(), 0, 'the view lies over the list instead of in its place');
			assert.equal(await page.evaluate(() => Boolean(document.activeElement?.closest('.viewhead'))), true, 'the focus fell away');
			await page.locator('.viewhead button').tap();
			await page.waitForSelector('.materials');
		}
		// The burned test grid: the window that reads it, at the right half.
		await more.tap();
		await page.locator('[role="menuitem"]').nth(1).tap();
		await page.waitForSelector('[role="dialog"][aria-label="Test grid"]');
		assert.equal(await page.locator('[role="dialog"] .segmented button.on').innerText(), 'Read a burned test grid');
	});
});

test('the library: a setting you type in stands chosen in its material', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await twoLayers();
	await on(DESK, async (page) => {
		await door(page, 'Material').click();
		await page.locator('.materials .matrij', { hasText: 'Windows birch' }).click();
		await page.getByRole('button', { name: 'New setting' }).click();
		assert.equal((await oneMain(page)).off, true);
		const dialog = page.locator('[role="dialog"]');
		assert.equal(await dialog.locator('select').first().evaluate((s: HTMLSelectElement) => s.selectedOptions[0].text), 'Windows birch');
		const inputs = dialog.locator('.grid input');
		// Thickness, passes, speed, power.
		await inputs.nth(2).fill('17');
		await inputs.nth(2).blur();
		await inputs.nth(3).fill('57');
		await inputs.nth(3).blur();
		await dialog.locator('footer .btn.primary').click();
		await page.waitForSelector('.preset.chosen', { timeout: 10000 });
		assert.match(await page.locator('.preset.chosen').innerText(), /17/);
		assert.equal((await oneMain(page)).off, false);
	});
});

test('the test grid: two views, and starting goes over the check on the Burn tab', async (t) => {
	if (!reachable) return noServer(t, BASE);
	for (const size of SIZES) {
		await send('/api/project/new');
		await state({ phase: 'idle', connection: 'connected', job: null });
		await on(size, async (page) => {
			const started: { work?: string }[] = [];
			await page.route('**/api/job/start', async (route) => {
				started.push(route.request().postDataJSON());
				await state({ phase: 'running', job: { ran: 5, estimate: 50 } });
				await route.fulfill({ status: 200, json: {} });
			});
			await press(page, door(page, 'Test grid'));
			await page.waitForSelector('[role="dialog"] footer .btn.primary:not(:disabled)', { timeout: 20000 });
			assert.match((await oneMain(page)).text, /^Draw/);
			await press(page, page.getByRole('radio', { name: 'Read a burned test grid' }));
			assert.match((await oneMain(page)).text, /photo/i);
			await press(page, page.locator('[role="dialog"] .segmented button').first());

			await press(page, page.locator('[role="dialog"] footer .btn.primary'));
			await page.waitForSelector('[role="dialog"] .next', { timeout: 20000 });
			assert.equal((await oneMain(page)).text, 'Go to the check');
			await press(page, page.locator('[role="dialog"] footer .btn.primary'));

			// The Burn tab, with the check open for this grid. Nothing has been sent yet.
			await page.waitForSelector('.preflight .checks, .preflight ul', { timeout: 20000 });
			const start = page.locator('.preflight .btn.primary', { hasText: 'Start now' });
			await start.waitFor({ timeout: 20000 });
			assert.equal(await page.locator('[role="dialog"]').count(), 0);
			const check = await page.locator('.preflight').innerText();
			assert.match(check, /Test grid #\d+ \([0-9A-Z]{4} [0-9A-Z]{4}\) is on the bed/);
			assert.match(check, /lid/i);
			assert.equal(started.length, 0, 'the job went out before the check');

			const work = (await (await fetch(`${BASE}/api/design`)).json()).work;
			await press(page, start);
			await page.waitForTimeout(2500);
			assert.deepEqual(started, [{ work }], 'one start, about the work that was checked');
			// Near its end first: one that goes away at 10 % was stopped somewhere else.
			await state({ phase: 'running', job: { ran: 48, estimate: 50 } });
			await page.waitForTimeout(2500);
			await state({ phase: 'idle', job: null });

			// Burned: on to the best square of this grid. A photo is not needed for that.
			// On a tablet the burn screen is over the tab, and carries the same step.
			const read = page.getByRole('button', { name: 'Read the test grid' }).first();
			await read.waitFor({ timeout: 15000 });
			await press(page, read);
			await page.waitForSelector('[role="dialog"] .steps .now');
			await page.waitForFunction(() => Number((document.querySelector('[role="dialog"] .picker') as HTMLSelectElement)?.value) > 0);
			assert.match(await page.locator('[role="dialog"] .steps .now').innerText(), /4/);
			assert.equal((await oneMain(page)).text, 'Save as setting');
		});
	}
});

test('the test grid is burned with the words of the language on the screen', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await on(DESK, async (page) => {
		const asked = page.waitForRequest((r) => /testgrid/.test(r.url()) && r.method() === 'POST');
		await door(page, 'Testraster').click();
		assert.equal((await asked).postDataJSON().language, 'nl');
	}, 'design', 'nl');
});

test('the cut path: drawing, player and numbers in one look', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await twoLayers();
	for (const size of SIZES)
		await on(size, async (page) => {
			await press(page, page.getByRole('button', { name: 'Show cut path' }).first());
			await page.waitForSelector('[role="dialog"] svg[role="img"]', { timeout: 40000 });
			await page.waitForTimeout(800);
			const seen = await page.evaluate(() => {
				const body = document.querySelector<HTMLElement>('[role="dialog"] .body')!;
				const box = body.getBoundingClientRect();
				const inside = (selector: string) =>
					[...document.querySelectorAll(`[role="dialog"] ${selector}`)].map((el) => {
						const r = el.getBoundingClientRect();
						return r.height > 0 && r.top >= box.top - 1 && r.bottom <= box.bottom + 1 && r.right <= box.right + 1;
					});
				return {
					scroll: body.scrollHeight - body.clientHeight,
					parts: ['svg[role="img"]', '.transport', '.sums', '.legend', '.order-list'].map((s) => [s, inside(s)] as const),
					drawing: document.querySelector('[role="dialog"] svg[role="img"]')!.getBoundingClientRect().height
				};
			});
			assert.equal(seen.scroll, 0, `at ${size.width} the window still scrolls`);
			for (const [part, whole] of seen.parts) assert.deepEqual(whole, [true], `${part} at ${size.width}`);
			assert.ok(seen.drawing > 350, `the drawing is only ${seen.drawing} px high`);
		}, 'job');
});

test('the rail says what its windows are, and what does not fit is under More', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const NAMES = ['Material', 'Test grid', 'On the machine', 'Image', 'Generators', 'Clipart', 'Series'];
	for (const [size, shown] of [
		[DESK, 7],
		[{ width: 1280, height: 720 }, 3],
		[TAB, 3]
	] as const)
		await on(size, async (page) => {
			const rail = await page.evaluate(() => {
				const box = document.querySelector('.rail')!.getBoundingClientRect();
				return [...document.querySelectorAll<HTMLElement>('.rail button.tool.door')].map((b) => {
					const r = b.getBoundingClientRect();
					return { name: b.innerText.trim().replace(/\s+/g, ' '), whole: b.scrollWidth <= b.clientWidth + 1 && r.bottom <= box.bottom + 1 && r.height > 0 };
				});
			});
			const doors = rail.filter((d) => NAMES.includes(d.name));
			assert.deepEqual(doors.map((d) => d.name), NAMES.slice(0, shown), `at ${size.width} × ${size.height}`);
			assert.deepEqual(rail.filter((d) => !d.whole), [], 'a name is cut off');
			if (shown === NAMES.length) return;
			await press(page, page.locator('.rail button.tool').filter({ hasText: 'More' }));
			const rows = (await page.locator('[role="menuitem"]').allInnerTexts()).join(' / ');
			for (const word of ['mage', 'enerator', 'lipart', 'eries']) assert.ok(rows.includes(word), `${word} is not under More: ${rows}`);
		});
});

test('the bed stays where it is when something is selected', async (t) => {
	if (!reachable) return noServer(t, BASE);
	// With the wider rail the explanation under the bed pushed itself onto a second row as
	// soon as there was a selection, and the bed moved 15 px between two clicks. And at 1200
	// px what stands there without one took two rows: "Layer 3 · Engrave lines", 6 px.
	await twoLayers('#12a594');
	for (const width of [1200, 1280, 1366, 1440, 1600])
		await on({ width, height: 900 }, async (page) => {
			const top = () => page.$eval('.bed > svg', (el) => Math.round(el.getBoundingClientRect().top));
			const before = await top();
			await page.keyboard.press('Meta+a');
			await page.waitForTimeout(600);
			assert.match((await page.locator('.actionbar .state').innerText()), /2 shapes/);
			assert.equal(await top(), before, `at ${width}`);
		});
});

test('the Burn tab: two places to move the head to, and a job from the panel holds them', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await twoLayers();
	await state({ phase: 'idle', connection: 'connected', job: null });
	for (const size of SIZES)
		await on(size, async (page) => {
			// In the fold with everything that moves the machine.
			await page.evaluate(() => {
				for (let el = document.querySelector('.places') as Element | null; el; el = el.parentElement)
					if (el instanceof HTMLDetailsElement) el.open = true;
			});
			const places = page.locator('.places button');
			await places.first().waitFor({ timeout: 10000 });
			const words = page.locator('.places > div');
			assert.match(await words.nth(0).innerText(), /Corner of the bed[\s\S]*0/);
			assert.match(await words.nth(1).innerText(), /Zero point[\s\S]*not set/);
			assert.equal(await places.nth(1).isDisabled(), true);
			const stop = page.locator('.topbar button', { hasText: 'Stop' }).first();
			try {
				await state({ phase: 'running', job: null });
				await page.waitForFunction(() => document.querySelector<HTMLButtonElement>('.places button')?.disabled, null, { timeout: 15000 });
				assert.equal(await stop.isDisabled(), false, 'Stop has to be there always');
				assert.doesNotMatch((await stop.getAttribute('title')) ?? '', /no job/i);
				// Travelling is not a job.
				await state({ phase: 'moving' });
				await page.waitForFunction(() => /no job/i.test(document.querySelector('.topbar button[title*="job"]')?.getAttribute('title') ?? ''), null, { timeout: 15000 });
				assert.equal(await stop.isDisabled(), false);
			} finally {
				await state({ phase: 'idle', job: null });
			}
		}, 'job');
});

test('a job that breaks off says in sight which stop works', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await twoLayers();
	await state({ phase: 'idle', connection: 'connected', job: null });
	for (const size of SIZES) {
		const context = await browser!.newContext({ viewport: size });
		await context.addInitScript(() => localStorage.setItem('openkerf.language', 'en'));
		const page = await context.newPage();
		let ended: Record<string, unknown> | null = null;
		// What a Ruida's line reports when it broke off mid-job; the emulator cannot.
		const into = (value: unknown): void => {
			if (!value || typeof value !== 'object') return;
			const spooler = (value as { spooler?: Record<string, unknown> }).spooler;
			if (spooler && ended) Object.assign(spooler, { ended, jobs: [], idle: true, queue_length: 0 });
			Object.values(value).forEach(into);
		};
		await page.routeWebSocket(/\/api\/ws/, (socket) => {
			const server = socket.connectToServer();
			server.onMessage((message) => {
				const body = JSON.parse(String(message));
				into(body);
				socket.send(JSON.stringify(body));
			});
		});
		try {
			await page.goto(`${BASE}/?tab=job`, { waitUntil: 'domcontentloaded' });
			await page.waitForTimeout(1500);
			await state({ phase: 'running', job: { ran: 5, estimate: 50 } });
			await page.waitForTimeout(3000);
			ended = { name: 'Sheet 1', phase: 'failed', detail: 'The line went away.', code: null, values: null, finished: Date.now() / 1000 };
			await state({ phase: 'idle', job: null });
			const line = page.locator('.alarm .urgent');
			await line.waitFor({ timeout: 15000 });
			assert.match(await line.innerText(), /emergency stop/i);
			assert.equal(await line.evaluate((el) => Boolean(el.closest('details'))), false, 'it is in a fold again');
			const box = (await line.boundingBox())!;
			assert.ok(box.y >= 0 && box.y + box.height <= size.height, 'it is off the screen');
			if (process.env.SHOTS) await page.screenshot({ path: `${process.env.SHOTS}alarm-${size.width}.png` });
		} finally {
			await context.close();
			await state({ phase: 'idle', job: null });
		}
	}
});
