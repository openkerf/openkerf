/**
 * Where the focus is when a window or a menu goes away.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/focus-return.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine.
 *
 * On BODY it is nowhere: the next Tab starts at the top of the page, and a window that is
 * still open no longer hears Escape, because it listens on its own panel.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { BASE, addLayer, fresh, onlyThese, open, send, shapeIn } from './layers-live.ts';

const DESK = { width: 1440, height: 900 };
const NAME = `Focus ${Date.now() % 100000}`;

let reachable = false;
let browser: Browser | null = null;

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	browser = await chromium.launch();
});

after(async () => {
	if (reachable) await fetch(`${BASE}/api/projects/${encodeURIComponent(NAME)}`, { method: 'DELETE' });
	await browser?.close();
});

/** Two layers with a shape each; `/api/project/new` leaves the design without a name. */
async function unsaved() {
	await fresh();
	const ids = [
		await addLayer({ type: 'engrave', label: 'Caption', speed: 250, power_percent: 22 }),
		await addLayer({ type: 'cut', label: 'Outline', speed: 12, power_percent: 65 })
	];
	for (const [i, id] of ids.entries()) await shapeIn(id, 20 + 20 * i, 20);
	await onlyThese(ids);
	return ids;
}

const at = (page: Page) =>
	page.evaluate(() => {
		const a = document.activeElement as HTMLElement | null;
		if (!a || a === document.body) return 'nowhere';
		return a.getAttribute('aria-label') || a.className || a.tagName;
	});
const inWindow = (page: Page) =>
	page.evaluate(() => Boolean(document.activeElement?.closest('[role="dialog"]')));
const windows = (page: Page) => page.locator('[role="dialog"]');

/** The project menu, and a row of it. */
async function project(page: Page, row: RegExp) {
	await page.locator('button.project-button').focus();
	await page.keyboard.press('Enter');
	await page.getByRole('menuitem', { name: row }).click();
}

test('a window that opened another one gives the focus back past itself', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await unsaved();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await project(page, /^New/);
		await windows(page).waitFor();
		// The question goes away with its button, and the next window came from that button.
		await windows(page).getByRole('button', { name: 'Save', exact: true }).click();
		await page.locator('[role="dialog"] input.project-name').waitFor();
		assert.equal(await inWindow(page), true);
		await page.keyboard.press('Escape');
		await windows(page).waitFor({ state: 'detached' });
		await page.waitForTimeout(200);
		assert.match(await at(page), /project-button|Project/);
	} finally {
		await close();
	}
});

for (const button of ['left', 'right'] as const)
	test(`a ${button} press beside a menu gives the focus back to the window it is in`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await unsaved();
		await send('POST', `/api/projects/${encodeURIComponent(NAME)}`);
		const { page, close } = await open(browser, DESK, 'en');
		try {
			await project(page, /^Open/);
			await windows(page).waitFor();
			const more = page.locator(`[role="dialog"] .row:has-text("${NAME}") button[aria-haspopup="menu"]`);
			await more.click();
			await page.locator('.menu').waitFor();
			// On the heading of the window: nothing there takes the focus itself.
			const title = (await page.locator('[role="dialog"] h2').boundingBox())!;
			await page.mouse.click(title.x + 20, title.y + title.height / 2, { button });
			await page.locator('.menu').waitFor({ state: 'detached' });
			await page.waitForTimeout(200);
			assert.equal(await inWindow(page), true, `the focus is on ${await at(page)}`);
			await page.keyboard.press('Escape');
			await windows(page).waitFor({ state: 'detached', timeout: 2000 });
		} finally {
			await close();
		}
	});

test('a right press on another row moves the menu there', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const ids = await unsaved();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		const box = async (id: string) => (await page.locator(`[data-layer="${id}"] .label`).boundingBox())!;
		const [first, second] = [await box(ids[0]), await box(ids[1])];
		await page.mouse.click(second.x + 10, second.y + 5, { button: 'right' });
		await page.getByRole('menu', { name: 'More for Outline' }).waitFor();
		await page.mouse.click(first.x + 10, first.y + 5, { button: 'right' });
		await page.getByRole('menu', { name: 'More for Caption' }).waitFor({ timeout: 2000 });
		assert.equal(await page.locator('.menu').count(), 1);
	} finally {
		await close();
	}
});
