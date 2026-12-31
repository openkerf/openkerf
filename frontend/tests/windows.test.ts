/**
 * The rules every window keeps, walked over all of them, each opened by its own control.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/windows.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 *
 * Measured on commit 85cfb93: in all of them the focus was on the window itself, so a click
 * on the bed with the text tool and then typing left the text field empty. "Send to the
 * machine" had its main button beside the field, and Clipart had one for searching.
 *
 * What cannot be there on a scratch server (a camera, a rotary, a disk that is full) is
 * answered by the test. Nothing here presses a button that reaches the machine.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, design, go, project, start } from './project-live.ts';

let reachable = false;
let browser: Browser | null = null;
before(async () => {
	reachable = await alive();
	if (!reachable) return;
	browser = await chromium.launch();
	// Another file on this server may have left its emulated machine disconnected.
	await ask('POST', '/api/gauntlet/state', { phase: 'idle', connection: 'connected', job: null });
	await clearProjects(/^Windows/);
});
after(async () => {
	await browser?.close();
	if (reachable) await clearProjects(/^Windows/);
});

const row = async (page: Page, name: RegExp) => page.getByRole('menuitem', { name }).first().click();
/** The rows of the bed's own menu: nothing is selected, so *More* gives them. */
const fromBed = (name: RegExp) => async (page: Page) => {
	await page.locator('.stage').getByRole('button', { name: /^More/ }).first().click();
	await row(page, name);
};
const fromProject = (name: RegExp) => async (page: Page) => {
	await page.locator('.project-button').click();
	await row(page, name);
};
const burnTab = (page: Page) => page.locator('#paneltab-job').click();
const answer = (page: Page, path: string, body: unknown, status = 200, headers = {}) =>
	page.route(`**${path}`, (route) =>
		route.fulfill({ status, headers, contentType: 'application/json', body: JSON.stringify(body) })
	);

type Window = {
	/** The message its heading is, as the source names it. */
	key: string;
	open: (page: Page) => Promise<unknown>;
	/** Before the page is there: what a scratch server does not have. */
	given?: (page: Page) => Promise<unknown>;
	named?: boolean;
};
const WINDOWS: Window[] = [
	{ key: 'projects.title', open: fromProject(/^Open…/) },
	{ key: 'nameProject.title', open: fromProject(/^Save ?[⌘C]/), named: false },
	{ key: 'nameProject.copy.title', open: fromProject(/^Save a copy/) },
	{ key: 'versions.title', open: fromProject(/^Previous versions/) },
	{
		key: 'keeping.ask.title',
		given: (page) =>
			answer(page, '/api/project/new', { detail: 'Not saved.' }, 409, {
				'X-OpenKerf-Error': 'project.notSaved'
			}),
		open: fromProject(/^New/)
	},
	{ key: 'cutpath.title', open: fromBed(/^Show cut path/) },
	{ key: 'library.title', open: fromBed(/^Material library/) },
	{ key: 'testgrid.title', open: fromBed(/^Test grid/) },
	{ key: 'gen.title', open: fromBed(/^Generators/) },
	{ key: 'clipart.title', open: fromBed(/^Search clipart/) },
	{ key: 'series.title', open: fromBed(/^Set up series/) },
	{ key: 'tablet.title', open: (page) => page.getByRole('button', { name: 'Use on a tablet' }).click() },
	{
		key: 'status.disconnect.sure',
		open: (page) => page.locator('.statusbar').getByRole('button', { name: 'Disconnect' }).click()
	},
	{ key: 'controller.files.title', open: fromBed(/^Files on the machine/) },
	{
		key: 'calibrate.title',
		given: async (page) => {
			const camera = { available: true, running: true, calibrated: false, corrected: false };
			await answer(page, '/api/camera', camera);
			await answer(page, '/api/camera/*', camera);
			await answer(page, '/api/camera/stream.mjpeg*', {}, 404);
		},
		open: async (page) => {
			await page.locator('.camstrip .cam').first().click();
			await page.locator('.camstrip .cam').nth(1).click();
		}
	},
	{
		key: 'preview.whatBurns',
		open: async (page) => {
			await burnTab(page);
			await page.locator('button.enlarge').first().click({ timeout: 15000 });
		}
	},
	{
		key: 'job.upload',
		open: async (page) => {
			await burnTab(page);
			await page.locator('.pf-more').click();
			await row(page, /^Send to the machine/);
		}
	},
	{
		key: 'job.home.rotary.title',
		given: async (page) => {
			await answer(page, '/api/machine/rotary', { supported: true, active: true });
			await answer(page, '/api/machine/home', { detail: 'The test does not home.' }, 409);
		},
		open: async (page) => {
			await burnTab(page);
			const fold = page.locator('.machinevouw');
			if (!(await fold.evaluate((node: HTMLDetailsElement) => node.open)))
				await fold.locator('summary').first().click();
			await page.locator('button.jog.home').click();
		}
	}
];

test('every window in the source is walked here', () => {
	const src = new URL('../src/', import.meta.url);
	const found: string[] = [];
	for (const file of [
		'routes/+page.svelte',
		...readdirSync(new URL('lib/components/', src)).map((name) => `lib/components/${name}`)
	]) {
		const source = readFileSync(new URL(file, src), 'utf8');
		for (const [, title] of source.matchAll(/<Dialog\s[^]*?title=\{([^]*?)\}\s+(?:bind:)?(?:open|size)/g))
			found.push(...[...title.matchAll(/t\('([^']+)'/g)].map((one) => one[1]));
	}
	assert.deepEqual([...new Set(found)].sort(), WINDOWS.map((one) => one.key).sort());
});

const look = (page: Page) =>
	page.evaluate(() => {
		const windows = [...document.querySelectorAll<HTMLElement>('[role="dialog"]')];
		const window = windows[0];
		const seen = (node: HTMLElement) => node.checkVisibility();
		const field =
			'input:not([type="checkbox"], [type="radio"], [type="range"], [type="file"]):enabled, select:enabled, textarea:enabled';
		const first = (inside: string) =>
			[...window.querySelectorAll<HTMLElement>(inside)].find(seen) ?? null;
		const wanted =
			first('[data-focus]:enabled') ??
			first(field) ??
			first(':scope > footer button:enabled') ??
			first(':scope > .body button:enabled') ??
			first('.close');
		const name = (node: Element | null) =>
			node ? `${node.tagName} ${node.getAttribute('aria-label') ?? node.textContent?.trim() ?? ''}`.trim() : 'none';
		const primaries = [...window.querySelectorAll<HTMLElement>('.btn.primary')].filter(seen);
		return {
			windows: windows.length,
			focus: name(document.activeElement),
			wanted: name(wanted),
			right: document.activeElement === wanted,
			primaries: primaries.map((one) => {
				const box = one.getBoundingClientRect();
				return {
					name: name(one),
					footer: one.closest('footer')?.parentElement === window,
					last: one.closest('footer')?.lastElementChild === one,
					seen: box.top >= 0 && box.bottom <= innerHeight && box.left >= 0 && box.right <= innerWidth
				};
			})
		};
	});

for (const [width, height] of [
	[1440, 900],
	[1024, 768]
] as const)
	for (const one of WINDOWS)
		test(`${one.key} at ${width}: focus, one main button, and back where it came from`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			await project(one.named === false ? null : 'Windows', 2);
			if (one.named === false) await ask('POST', '/api/project/new');
			const { page, close } = await start(browser, width, height);
			try {
				await one.given?.(page);
				await go(page);
				await one.open(page);
				await page.locator('[role="dialog"]').first().waitFor({ timeout: 8000 });
				// What it shows is fetched; the focus has to be right once that is there.
				await page.waitForTimeout(1200);
				const now = await look(page);
				assert.equal(now.windows, 1);
				assert.ok(now.right, `the focus is on "${now.focus}" and not on "${now.wanted}"`);
				assert.ok(now.primaries.length <= 1, `main buttons: ${JSON.stringify(now.primaries)}`);
				for (const button of now.primaries)
					assert.deepEqual(button, { ...button, footer: true, last: true, seen: true });
				await page.keyboard.press('Escape');
				await page.locator('[role="dialog"]').waitFor({ state: 'detached', timeout: 3000 });
				await page.waitForTimeout(200);
				assert.equal(
					await page.evaluate(() => document.activeElement === document.body),
					false,
					'the focus is nowhere after closing'
				);
			} finally {
				await close();
			}
		});

test('the question about unsaved work takes the place of the window it came from', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Windows other', 1);
	await project('Windows', 2);
	const { page, close } = await start(browser);
	try {
		await answer(page, '/api/projects/*/open', { detail: 'Not saved.' }, 409, {
			'X-OpenKerf-Error': 'project.notSaved'
		});
		await go(page);
		await fromProject(/^Open…/)(page);
		await page.locator('.project:has-text("Windows other") .open').click();
		await page.getByRole('dialog', { name: 'The latest changes are not saved' }).waitFor();
		assert.equal(await page.locator('[role="dialog"]').count(), 1);
		await page.getByRole('button', { name: 'Cancel' }).click();
		await page.getByRole('dialog', { name: 'Open' }).waitFor();
		assert.equal(await page.locator('[role="dialog"]').count(), 1);
		assert.equal(await page.evaluate(() => Boolean(document.activeElement?.closest('[role="dialog"]'))), true);
	} finally {
		await close();
	}
});

/** The window is still the place where typing goes, and the drawing behind it is untouched. */
async function stays(page: Page, after: string) {
	await page.waitForTimeout(300);
	const shapes = (await design()).elements.map((one: { id: string }) => one.id);
	assert.equal(
		await page.evaluate(() => Boolean(document.activeElement?.closest('[role="dialog"]'))),
		true,
		`${after}: the focus is outside the window`
	);
	// Not in a field, where these keys belong to the text.
	await page.evaluate(() => {
		const at = document.activeElement as HTMLElement;
		if (at.matches('input, select, textarea')) at.closest<HTMLElement>('[role="dialog"]')?.focus();
	});
	await page.keyboard.press('Backspace');
	await page.keyboard.press('ControlOrMeta+z');
	await page.waitForTimeout(500);
	assert.deepEqual(
		(await design()).elements.map((one: { id: string }) => one.id),
		shapes,
		`${after}: a key reached the drawing`
	);
	assert.equal(await page.locator('[role="dialog"]').count(), 1, `${after}: the window went`);
}
/** With a shape selected behind it, so that Backspace has something to delete. */
async function behind(page: Page, open: (page: Page) => Promise<unknown>) {
	await go(page);
	await page.locator('.stage').click({ position: { x: 300, y: 300 } });
	await page.keyboard.press('ControlOrMeta+a');
	await open(page);
	await page.getByRole('dialog').waitFor();
	await page.waitForTimeout(800);
}
/** The rail, because with a shape selected *More* has the rows for that shape. */
const fromRail = (name: string) => (page: Page) =>
	page.locator('.rail').getByRole('button', { name, exact: true }).click();
const main = (page: Page) => page.locator('[role="dialog"] footer .btn.primary');
const closes = async (page: Page) => {
	await page.keyboard.press('Escape');
	await page.locator('[role="dialog"]').waitFor({ state: 'detached', timeout: 3000 });
};

/**
 * Measured before: Enter on a new material, choosing a file to import, drawing a grid,
 * "Alignment is done" and "Save as setting" each took the pressed control away and left the
 * focus on BODY. Escape did nothing then, Backspace deleted the shape behind the window.
 */
test('the library keeps the focus when the pressed control goes away', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Windows', 2);
	const { page, close } = await start(browser);
	let made: { id: number } | undefined;
	const name = `Windows ${Date.now()}`;
	try {
		await behind(page, fromRail('Material library'));
		await page.getByRole('dialog').getByRole('button', { name: /(New|first) material/i }).first().click();
		await page.keyboard.type(name);
		await page.keyboard.press('Enter');
		await page.getByRole('dialog').getByText(name).first().waitFor();
		await stays(page, 'a new material');

		// Left halfway it is still there; used, it is gone.
		const fresh = () => page.getByRole('dialog').getByRole('button', { name: 'New setting' }).click();
		const speed = page.getByRole('dialog').getByRole('textbox', { name: /^Speed/ });
		const power = page.getByRole('dialog').getByRole('textbox', { name: /^Power/ });
		await page.getByRole('dialog').getByRole('button', { name: new RegExp(`^${name}`) }).first().click();
		await fresh();
		await speed.fill('0');
		await power.fill('60');
		assert.equal(await main(page).isDisabled(), true);
		assert.equal(await main(page).getAttribute('title'), 'Enter a speed above 0 mm/s');
		await speed.fill('77');
		await power.fill('120');
		assert.equal(await main(page).getAttribute('title'), 'Enter a power above 0 and up to 100%');
		await power.fill('60');
		await closes(page);
		await fromRail('Material library')(page);
		await fresh();
		assert.equal(await speed.inputValue(), '77');
		await main(page).click();
		await speed.waitFor({ state: 'detached' });
		await stays(page, 'a saved setting');
		await fresh();
		assert.equal(await speed.inputValue(), '');
		await closes(page);

		await fromRail('Material library')(page);
		await page.getByRole('dialog').getByRole('button', { name: 'More', exact: true }).click();
		await row(page, /^Import and export/);
		const file = Buffer.from(await (await fetch(`${BASE}/api/library/export.openkerf-lib`)).arrayBuffer());
		await page
			.locator('[role="dialog"] input[type="file"]')
			.first()
			.setInputFiles({ name: 'x.openkerf-lib', mimeType: 'application/zip', buffer: file });
		await main(page).waitFor();
		await stays(page, 'a file to import');
		await closes(page);
	} finally {
		await close();
		const all = await ask('GET', '/api/library/materials');
		made = (all.materials ?? all).find((one: { name: string }) => one.name === name);
		if (made) await ask('DELETE', `/api/library/materials/${made.id}`);
	}
});

test('a test grid, from drawing to the kept square: the focus stays, and so does the drawing', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Windows', 2);
	const material = await ask('POST', '/api/library/materials', { name: `Windows ${Date.now()}` });
	const { page, close } = await start(browser);
	try {
		await behind(page, fromRail('Test grid'));
		const inside = page.getByRole('dialog');
		const from = inside.getByRole('textbox', { name: 'Speed from' });
		await inside.getByLabel(/^Material/).first().selectOption({ label: material.name });
		await from.fill('9');
		await page.waitForTimeout(800);
		await closes(page);
		await fromRail('Test grid')(page);
		assert.equal(await from.inputValue(), '9', 'what was filled in is gone');

		// Not over the two squares at 20, 20 mm that are there.
		await main(page).click();
		await inside.getByText(/is on the bed$/).waitFor();
		const { units_per_mm: units, elements } = await design();
		const [first, second, ...grid] = elements.map((one: { bounds: number[] }) =>
			one.bounds.map((n) => n / units)
		);
		for (const old of [first, second])
			for (const one of grid)
				assert.ok(
					one[0] > old[2] || one[2] < old[0] || one[1] > old[3] || one[3] < old[1],
					`${one} lies on ${old}`
				);
		await stays(page, 'a drawn grid');

		await inside.getByRole('radio', { name: 'Read a burned test grid' }).click();
		const png = await page.evaluate(() => {
			const canvas = Object.assign(document.createElement('canvas'), { width: 600, height: 500 });
			canvas.getContext('2d')!.fillRect(100, 100, 300, 300);
			return canvas.toDataURL('image/png').split(',')[1];
		});
		await page
			.locator('[role="dialog"] input[type="file"]')
			.last()
			.setInputFiles({ name: 'x.png', mimeType: 'image/png', buffer: Buffer.from(png, 'base64') });
		await inside.getByRole('button', { name: 'Alignment is done' }).click();
		await stays(page, 'the alignment done');
		await page.locator('[role="dialog"] .cell').nth(5).click();
		await main(page).click();
		await inside.getByText(/1 setting saved/).waitFor();
		await stays(page, 'the square kept');
		await closes(page);
	} finally {
		await close();
		await ask('DELETE', `/api/library/materials/${material.id}`);
	}
});

test('Stop works from a field in an open window', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Windows', 1);
	const { page, close } = await start(browser);
	try {
		let stopped = 0;
		await page.route('**/api/job/stop', (route) => {
			stopped += 1;
			return route.fulfill({ status: 200, contentType: 'application/json', body: '{}' });
		});
		await go(page);
		await fromRail('Test grid')(page);
		await page.getByRole('dialog').getByRole('textbox', { name: 'Speed from' }).focus();
		await page.keyboard.press('ControlOrMeta+.');
		await page.waitForTimeout(400);
		assert.equal(stopped, 1);
	} finally {
		await close();
	}
});
