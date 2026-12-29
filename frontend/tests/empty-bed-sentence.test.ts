/**
 * An empty bed offers the two ways in, on the screen itself.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/empty-bed-sentence.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). The bed is emptied through the API.
 *
 * Why it exists (gauntlet P33). The sentence named a control ("Import in the top bar")
 * that was not on every width it was shown at, so the first thing a new user read sent
 * them to a button that was not there. It names no menu any more: *Open…* and *Add a
 * design…* are buttons under it. Measured in English and Dutch, at 1440, 1024 and 800:
 * both are visible, inside the bed, large enough for a finger on a tablet, and each does
 * what it says. The bed around them still draws.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser } from 'playwright';
import { noServer } from './no-server.ts';
import { en } from '../src/lib/i18n/en.ts';
import { nl } from '../src/lib/i18n/nl.ts';

const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8184';
const SIZES: [number, number][] = [
	[1440, 900],
	[1024, 900],
	[800, 900]
];
/** The catalogue also holds plural forms; every key read here is a plain sentence. */
const CATALOGUES: Record<string, Record<string, unknown>> = { en, nl };
const word = (catalogue: Record<string, unknown>, key: string) => String(catalogue[key]);

let reachable = false;
let browser: Browser | null = null;

async function anEmptyBed() {
	await fetch(`${BASE}/api/project/new`, {
		method: 'POST',
		headers: { 'content-type': 'application/json' },
		body: '{}'
	});
}

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	browser = await chromium.launch();
	await anEmptyBed();
});

after(async () => {
	await browser?.close();
});

for (const language of Object.keys(CATALOGUES)) {
	for (const [width, height] of SIZES) {
		test(`an empty bed has its two buttons in ${language} at ${width} px`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			const catalogue = CATALOGUES[language];
			const context = await browser.newContext({ viewport: { width, height } });
			await context.addInitScript(
				(lang: string) => localStorage.setItem('openkerf.language', lang),
				language
			);
			const page = await context.newPage();
			try {
				await page.goto(`${BASE}/?tab=design`, { waitUntil: 'domcontentloaded' });
				const blank = page.locator('.blank');
				const open = blank.getByRole('button', { name: word(catalogue, 'topbar.project.open') });
				const add = blank.getByRole('button', { name: word(catalogue, 'topbar.add') });
				await open.waitFor({ timeout: 20000 });
				for (const button of [open, add]) {
					const box = (await button.boundingBox())!;
					assert.ok(box.x >= 0 && box.x + box.width <= width, `off the screen at ${width}`);
					assert.ok(box.height >= (width < 1200 ? 44 : 32), `${box.height} px high at ${width}`);
				}
				const chooser = page.waitForEvent('filechooser', { timeout: 5000 });
				await add.click();
				await chooser;
				await open.click();
				await page
					.getByRole('dialog', { name: word(catalogue, 'projects.title') })
					.waitFor({ timeout: 5000 });
			} finally {
				await context.close();
			}
		});
	}
}

test('with a drawing tool in hand the bed takes the click where the two buttons stand', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await anEmptyBed();
	const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
	let chosen = false;
	page.on('filechooser', () => (chosen = true));
	const ways = page.locator('.blank .ways');
	try {
		for (const which of ['.open-project', '.add-design']) {
			await anEmptyBed();
			await page.goto(`${BASE}/?tab=design`, { waitUntil: 'domcontentloaded' });
			await ways.waitFor({ timeout: 20000 });
			const box = (await ways.locator(which).boundingBox())!;
			await page.locator('.rail button.tool[title="Rectangle"]').click();
			await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
			await page.waitForTimeout(1000);
			const { elements } = await (await fetch(`${BASE}/api/design`)).json();
			assert.equal(elements.length, 1, `nothing was drawn where ${which} stands`);
			assert.equal(await page.locator('[role="dialog"]').count(), 0);
		}
		assert.equal(chosen, false, 'a file was asked for');
	} finally {
		await page.context().close();
	}
});
