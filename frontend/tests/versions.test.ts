/**
 * Previous versions: going back, coming forward again, and a version as a copy.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/versions.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 * When a version is kept and which go is `api/tests/test_versions.py`.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, design, go, project, rect, start, until } from './project-live.ts';

let reachable = false;
let browser: Browser | null = null;

before(async () => {
	reachable = await alive();
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	await browser?.close();
	if (reachable) await clearProjects(/^Versions/);
});

async function openVersions(page: Page, row: string) {
	await page.locator('.project-button').click();
	await page.getByRole('menuitem', { name: row }).click();
	await page.locator('[role="dialog"] .version').first().waitFor({ timeout: 5000 });
}

for (const [width, height, language, row] of [
	[1440, 900, 'en', 'Previous versions…'],
	[1024, 768, 'nl', 'Vorige versies…']
] as const)
	test(`going back can be undone in the same window, at ${width} in ${language}`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await project('Versions', 1);
		await rect(60);
		await rect(80);
		await ask('POST', '/api/project/save');
		const { page, close } = await start(browser, width, height, language);
		try {
			await go(page);
			await openVersions(page, row);
			assert.equal(await page.locator('.version').count(), 2);
			const box = (await page.locator('[role="dialog"]').boundingBox())!;
			for (const button of await page.locator('.version button').all()) {
				const b = (await button.boundingBox())!;
				assert.ok(b.x >= box.x && b.x + b.width <= box.x + box.width, 'a button beside the window');
			}
			// The oldest is the last one; by keyboard.
			await page.locator('.version').last().locator('.back').focus();
			await page.keyboard.press('Enter');
			await until(async () => (await design()).elements.length === 1, 'the first version');
			await page.locator('[role="dialog"]').waitFor({ state: 'detached' });
			assert.equal((await design()).project.name, 'Versions');
			// Above the bed, so it is there on the Burn tab too, until you put it away.
			await page.getByRole('tab', { name: language === 'en' ? 'Burn' : 'Branden' }).click();
			const said = page.locator('.went-back');
			await said.waitFor({ timeout: 3000 });
			assert.match(await said.innerText(), language === 'en' ? /The version of .+ is back/ : /De versie van .+ is terug/);
			await openVersions(page, row);
			await page.locator('.version').first().locator('.back').click();
			await until(async () => (await design()).elements.length === 3, 'back to where it was');
			await said.getByRole('button').click();
			assert.equal(await said.count(), 0);
		} finally {
			await close();
			await clearProjects(/^Versions/);
		}
	});

test('a version as a copy leaves the project alone', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Versions', 1);
	await rect(60);
	await ask('POST', '/api/project/save');
	const { page, close } = await start(browser);
	try {
		await go(page);
		await openVersions(page, 'Previous versions…');
		await page.locator('.version').last().locator('.copy').click();
		await until(async () => (await design()).project.name === 'Versions 2', 'the copy');
		assert.equal((await design()).elements.length, 1);
		await ask('POST', '/api/projects/Versions/open');
		assert.equal((await design()).elements.length, 2);
	} finally {
		await close();
	}
});

test('the line about going back goes when a second browser opens another project', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Versions lid');
	await project('Versions', 1);
	await rect(60);
	await ask('POST', '/api/project/save');
	const { page, close } = await start(browser);
	try {
		await go(page);
		await openVersions(page, 'Previous versions…');
		await page.locator('.version').last().locator('.back').click();
		const line = page.locator('.went-back');
		await line.waitFor({ timeout: 5000 });
		// A change and saving leave it: it is still about this project.
		await rect(140);
		await page.waitForTimeout(2500);
		assert.equal(await line.count(), 1);
		await ask('POST', '/api/projects/Versions lid/open');
		await until(async () => (await line.count()) === 0, 'the line to go', 5000);
	} finally {
		await close();
		await clearProjects(/^Versions/);
	}
});
