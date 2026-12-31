/**
 * An edit that is refused says so.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8126 node --test frontend/tests/refusals-shown.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing here reaches the machine: the refusals are answered in the browser.
 *
 * Why it exists. Copy, cut, paste, crop, trace, the image settings, removing duplicates and
 * the profile step of the machine setup sent their request and looked at nothing but
 * success: a refusal left the screen as it was, without a word.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { en } from '../src/lib/i18n/en.ts';

const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8184';
const REFUSED = 'draw.emptyText';
const SENTENCE = String(en[`api.${REFUSED}`]);

let reachable = false;
let browser: Browser | null = null;

const post = (path: string, body?: unknown) =>
	fetch(`${BASE}${path}`, {
		method: 'POST',
		headers: { 'content-type': 'application/json' },
		body: JSON.stringify(body ?? {})
	});

const refuse = (page: Page, path: string, method = 'POST') =>
	page.route(path, (route) =>
		route.request().method() === method
			? route.fulfill({
					status: 409,
					headers: { 'X-OpenKerf-Error': REFUSED },
					json: { detail: 'not this one' }
				})
			: route.fallback()
	);

before(async () => {
	try {
		reachable = (await fetch(`${BASE}/api/design`)).ok;
	} catch {
		reachable = false;
	}
	if (!reachable) return;
	browser = await chromium.launch();
	await post('/api/project/new');
	await post('/api/design/elements', { type: 'rect', x_mm: 20, y_mm: 20, width_mm: 30, height_mm: 30 });
});
after(async () => {
	await browser?.close();
});

test('the page sends no edit whose refusal it does not look at', () => {
	const page = readFileSync(new URL('../src/routes/+page.svelte', import.meta.url), 'utf8');
	const own = [...page.matchAll(/await post\(\s*[`']([^`'$]*)/g)].map((m) => m[1]);
	assert.deepEqual(own, ['/api/design/generate/'], 'use edits.send(), or show the refusal yourself');
});

test('a refused copy and a refused paste are said', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
	try {
		await page.goto(`${BASE}/?tab=design`);
		await page.waitForSelector('[data-shape-id], svg [data-id], .rail');
		await page.waitForTimeout(1500);
		await page.keyboard.press('ControlOrMeta+a');
		await page.keyboard.press('ControlOrMeta+c');
		await page.waitForTimeout(500);
		assert.equal(await page.getByText(SENTENCE).count(), 0, 'a copy that works says nothing');
		await refuse(page, '**/api/design/clipboard/paste');
		await page.keyboard.press('ControlOrMeta+v');
		await page.getByText(SENTENCE).first().waitFor({ timeout: 5000 });
		await page.unrouteAll();
		await page.keyboard.press('ControlOrMeta+c');
		await page.getByText(SENTENCE).first().waitFor({ state: 'detached', timeout: 5000 });
		await refuse(page, '**/api/design/clipboard/copy');
		await page.keyboard.press('ControlOrMeta+c');
		await page.getByText(SENTENCE).first().waitFor({ timeout: 5000 });
	} finally {
		await page.close();
	}
});

test('a machine profile that is refused keeps you on the page that says why', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
	try {
		await refuse(page, '**/api/library/machines/*', 'PATCH');
		// The settings themselves are answered here too: this test changes no machine.
		await page.route('**/api/machines/**', (route) =>
			route.request().method() === 'GET' ? route.fallback() : route.fulfill({ json: {} })
		);
		await page.goto(`${BASE}/setup`);
		await page.getByRole('link', { name: 'Settings' }).or(page.getByRole('button', { name: 'Settings' })).first().click();
		await page.waitForURL(/setup\/settings/);
		await page.waitForTimeout(1500);
		// Without a power the page asks for that first.
		await page.getByLabel('Power not known').check();
		await page.locator('.setup .btn.primary').last().click();
		await page.getByText(SENTENCE).first().waitFor({ timeout: 5000 });
		assert.match(page.url(), /setup\/settings/);
	} finally {
		await page.close();
	}
});
