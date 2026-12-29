/**
 * Numbers in the notation of the reader, and sentences that follow the language.
 *
 *   OK_BASE=http://127.0.0.1:8181 node --test frontend/tests/language-switch.test.ts
 *
 * Skips itself without a reachable server. A Dutch reader types "31,5"; what the shape
 * becomes is read back from the API. And a notice or a menu that was on the screen while the
 * language changed stayed in the old one.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { en } from '../src/lib/i18n/en.ts';
import { nl } from '../src/lib/i18n/nl.ts';
import type { MessageKey } from '../src/lib/i18n/core.ts';
import { noServer } from './no-server.ts';

const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8181';

let reachable = false;
let browser: Browser | null = null;
let page: Page;

const post = (path: string, body?: unknown) =>
	fetch(`${BASE}${path}`, {
		method: 'POST',
		headers: { 'content-type': 'application/json' },
		body: JSON.stringify(body ?? {})
	});
/** How wide the one shape on the bed is, in millimetres. */
async function wide(): Promise<number> {
	const { elements, units_per_mm } = await (await fetch(`${BASE}/api/design`)).json();
	return (elements[0].bounds[2] - elements[0].bounds[0]) / units_per_mm;
}

/** A text of a catalogue, for one, with its values filled in. */
function text(catalogue: typeof nl | typeof en, key: MessageKey, values: Record<string, string> = {}) {
	const message = catalogue[key];
	const one = typeof message === 'string' ? message : message.one;
	return one.replace(/\{(\w+)\}/g, (whole, name) => values[name] ?? whole);
}

/** A fresh bed with one shape on it, selected. */
async function selected(body: Record<string, unknown>) {
	await post('/api/design/clear');
	const { ids } = await (await post('/api/design/elements', body)).json();
	await page.goto(`${BASE}/?tab=design&select=${encodeURIComponent(ids[0])}`, {
		waitUntil: 'domcontentloaded'
	});
	await page.locator('.bed > svg').waitFor();
	await page.waitForTimeout(1500);
	await page.keyboard.press('ControlOrMeta+a');
	await page.waitForTimeout(500);
}

async function speak(language: 'English' | 'Nederlands') {
	await page.evaluate(() => document.querySelector<HTMLElement>('button.language')!.click());
	await page.getByRole('menuitem', { name: language }).or(page.getByRole('menuitemcheckbox', { name: language })).or(page.getByRole('menuitemradio', { name: language })).first().evaluate((one) => (one as HTMLElement).click());
	await page.waitForTimeout(300);
}

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	const machines: { configured?: boolean }[] = await (await fetch(`${BASE}/api/machines`)).json();
	if (!machines.some((m) => m.configured))
		await post('/api/machines', { info: 'ruida-beta', label: 'Language test bench' });
	browser = await chromium.launch();
	const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
	await context.addInitScript(() => {
		if (!localStorage.getItem('openkerf.language')) localStorage.setItem('openkerf.language', 'nl');
	});
	page = await context.newPage();
});

after(async () => {
	await browser?.close();
});

test('a Dutch reader sees and types a comma, and the API gets the number', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await selected({ type: 'rect', x_mm: 40, y_mm: 40, width_mm: 60.5, height_mm: 40 });
	const width = page.getByRole('textbox', { name: text(nl, 'panel.inMillimetres', { what: text(nl, 'panel.width') }) });
	assert.equal(await width.inputValue(), '60,5');

	for (const [text, mm] of [['31,5', 31.5], ['42.25', 42.25], ['1250,5', 1250.5]] as const) {
		await width.fill(text);
		await width.press('Enter');
		await width.blur();
		await page.waitForTimeout(700);
		assert.ok(Math.abs((await wide()) - mm) < 0.06, `${text}: ${await wide()}`);
	}

	// Twelve hundred and fifty, or one and a quarter: both fit, so the field asks.
	await width.fill('1.250');
	await width.blur();
	await page.waitForTimeout(700);
	assert.ok(Math.abs((await wide()) - 1250.5) < 0.06, 'an unclear number went to the bed');
	assert.equal(await width.getAttribute('aria-invalid'), 'true');
	assert.ok(await page.getByText(text(nl, 'field.unclear', { one: '1250', other: '1,25' })).isVisible());

	await width.fill('50');
	await width.blur();
	await page.waitForTimeout(700);
	assert.ok(Math.abs((await wide()) - 50) < 0.06);
	assert.equal(await width.getAttribute('aria-invalid'), null);
});

test('a notice on the screen changes with the language', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await selected({ type: 'rect', x_mm: 40, y_mm: 40, width_mm: 60, height_mm: 40 });
	await page.keyboard.press('ControlOrMeta+l');
	const said = (catalogue: typeof nl | typeof en) =>
		page.getByText(text(catalogue, 'notice.lock.locked', { n: '1' }));
	await said(nl).waitFor();
	await speak('English');
	assert.ok(await said(en).isVisible(), 'the notice stayed in Dutch');
	assert.equal(await said(nl).count(), 0);
	await speak('Nederlands');
	assert.ok(await said(nl).isVisible());
	await page.keyboard.press('ControlOrMeta+l');
});

test('an open menu of a point changes with the language', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await selected({ type: 'rect', x_mm: 40, y_mm: 40, width_mm: 80, height_mm: 50 });
	await page.locator('nav, aside').getByRole('button', { name: text(nl, 'rail.tool.nodes') }).first().click();
	const point = page.getByRole('button', { name: text(nl, 'canvas.dragNode', { n: '1' }) });
	await point.waitFor();
	await point.click({ button: 'right' });
	const row = (catalogue: typeof nl | typeof en) => page.getByText(text(catalogue, 'action.nodeAdd'), { exact: true });
	await row(nl).waitFor();
	await speak('English');
	assert.ok(await row(en).isVisible(), 'the menu stayed in Dutch');
	await speak('Nederlands');
	await page.keyboard.press('Escape');
});
