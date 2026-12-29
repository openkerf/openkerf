/**
 * The two sticky button rows end where the body they scroll in ends.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8126 node --test frontend/tests/sticky-rows.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine: both windows are opened,
 * measured and closed with Escape.
 *
 * Why it exists. Two windows carry a row that stays in view while the form under it
 * scrolls, and they did it two ways. Measured at 1440 x 900 with the form filled to
 * 1,647 px in a body of 665: the test grid's row stopped at 793 while its body ended at
 * 809 — a 16 px slit, the body's own padding, in which the form went on scrolling under
 * an opaque row, and the field above it was 19.3 px behind that row. The series' row,
 * with `bottom: calc(-1 * var(--space-4))`, ended exactly at its body's bottom. So the
 * test grid gets the same rule, and this test holds both to it.
 *
 * Both rows have since become the window's foot. What is measured: the foot's top and the
 * body's bottom are the same line, also with the test grid's form longer than its body.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser } from 'playwright';
import { noServer } from './no-server.ts';

const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8126';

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
	await browser?.close();
});

/**
 * The test grid's buttons stood in the form and stuck to the bottom of the body; now they
 * are the window's own foot (`footer` in Dialog). What was guarded stays guarded: with a
 * form longer than its body the main button is in sight, under the body and without a
 * slit in which the form shows.
 */
test('the test grid’s buttons stay under its body, however long the form is', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	for (const viewport of [
		{ width: 1440, height: 900 },
		{ width: 1024, height: 768 }
	]) {
		const context = await browser.newContext({ viewport });
		const page = await context.newPage();
		try {
			await page.goto(`${BASE}/?tab=design`, { waitUntil: 'domcontentloaded' });
			await page.locator('.rail button.tool[title="Test grid"]').click();
			await page.waitForSelector('[role="dialog"] .wizard', { timeout: 20000 });
			// Open folds are what make the form longer than its body; opening one presses nothing.
			await page.evaluate(() =>
				document.querySelectorAll<HTMLDetailsElement>('[role="dialog"] .wizard details').forEach((d) => (d.open = true))
			);
			await page.waitForTimeout(2500);
			const seen = await page.evaluate(() => {
				const dialog = document.querySelector('[role="dialog"]')!;
				const body = dialog.querySelector<HTMLElement>('.body')!;
				const main = [...dialog.querySelectorAll<HTMLElement>('.btn.primary')].filter((b) => b.offsetParent);
				const foot = main[0]?.closest('.ask-actions')?.getBoundingClientRect();
				return {
					longer: body.scrollHeight - body.clientHeight,
					mains: main.length,
					inBody: body.contains(main[0] ?? null),
					slit: foot ? Math.round((foot.top - body.getBoundingClientRect().bottom) * 10) / 10 : null,
					below: main[0] ? innerHeight - main[0].getBoundingClientRect().bottom : -1
				};
			});
			assert.ok(seen.longer > 0, `at ${viewport.width} the form fits, so this measured nothing`);
			assert.equal(seen.mains, 1);
			assert.equal(seen.inBody, false, 'the main button scrolls away with the form');
			assert.ok(seen.slit !== null && Math.abs(seen.slit) <= 1, `${seen.slit} px between the form and its buttons`);
			assert.ok(seen.below > 0, 'the main button is off the screen');
		} finally {
			await context.close();
		}
	}
});

/**
 * The series' row is no longer sticky: since the desktop review it is the window's own
 * foot (Dialog's `footer` slot), under the body instead of in it. What this test held it
 * to — no strip between the row and the body's edge — then means the foot begins where
 * the body ends.
 */
const measureFoot = () => {
	const dialog = document.querySelector('[role="dialog"]');
	const foot = dialog?.querySelector(':scope footer');
	const body = dialog?.querySelector(':scope .body');
	if (!foot || !body) return null;
	return {
		slit: Math.round((foot.getBoundingClientRect().top - body.getBoundingClientRect().bottom) * 10) / 10,
		buttons: foot.querySelectorAll('button').length
	};
};

test('the series’ action row reaches the bottom of its body', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const context = await browser.newContext({ viewport: { width: 1440, height: 900 } });
	const page = await context.newPage();
	try {
		await page.goto(`${BASE}/?tab=design`, { waitUntil: 'domcontentloaded' });
		await page.locator('.rail button.tool[title^="Series"]').click();
		await page.waitForSelector('[role="dialog"]', { timeout: 20000 });
		await page.waitForTimeout(2500);
		const seen = await page.evaluate(measureFoot);
		assert.ok(seen, 'no action row found at the foot of the series window');
		assert.ok(seen.buttons > 0, 'the series window’s foot holds no button');
		assert.equal(seen.slit, 0, `the row starts ${seen.slit} px below the body it closes`);
	} finally {
		await context.close();
	}
});
