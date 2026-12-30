/**
 * "Start now" is about the work that was prepared, and not about what came after it.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/start-other-work.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 * No order of this test gets as far as the server, let alone a machine: it is caught in
 * between and answered the way the API does. What that refuses is
 * `api/tests/test_meant_for.py`.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, go, project, rect, start, until } from './project-live.ts';

let reachable = false;
let browser: Browser | null = null;

before(async () => {
	reachable = await alive();
	if (!reachable) return;
	browser = await chromium.launch();
	// Another file on this server may have left its emulated machine disconnected.
	await ask('POST', '/api/gauntlet/state', { phase: 'idle', connection: 'connected', job: null });
});
after(async () => {
	await browser?.close();
	if (reachable) {
		await clearProjects(/^Meant/);
		await ask('POST', '/api/project/new');
	}
});

const there = async () => (await ask('GET', '/api/status')).work as string;
const prepare = (page: Page) => page.getByRole('button', { name: /^Prepare job/ });
const now = (page: Page) => page.getByRole('button', { name: 'Start now' });

type Press = { path: string; right: boolean };
/** Every order to the machine, and whether it named the work that is there. */
async function presses(page: Page) {
	const seen: Press[] = [];
	await page.route(/\/api\/(job\/start|series\/burn|tiling\/burn|machine\/(frame|upload))$/, async (route) => {
		const path = new URL(route.request().url()).pathname;
		const right = route.request().postDataJSON()?.work === (await there());
		seen.push({ path, right });
		if (right) return route.fulfill({ json: { ok: true } });
		await route.fulfill({
			status: 409,
			headers: { 'X-OpenKerf-Error': 'job.workChanged' },
			json: { detail: 'The work on the bed is no longer the work you were looking at.' }
		});
	});
	return seen;
}

async function panel(page: Page) {
	await go(page);
	await page.locator('#paneltab-job').click();
	await prepare(page).waitFor();
	await page.waitForTimeout(700);
}

test('other work comes, and Start now is Prepare job again', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Meant lid', 3);
	await project('Meant box');
	const { page, close } = await start(browser);
	try {
		const seen = await presses(page);
		await panel(page);
		await prepare(page).click();
		await now(page).waitFor();
		await ask('POST', '/api/projects/Meant lid/open');
		await prepare(page).waitFor({ timeout: 4000 });
		assert.equal(await now(page).count(), 0);
		assert.match(await page.locator('.preflight').innerText(), /has changed since you pressed Prepare job/);
		// Three shapes of 10 mm, 15 apart.
		await until(async () => /40\D+10 mm/.test(await page.locator('.preflight').innerText()), 'the lid');
		assert.deepEqual(seen, []);
		// And the same for a change by somebody else.
		await prepare(page).click();
		await now(page).waitFor();
		await rect(120);
		await prepare(page).waitFor({ timeout: 4000 });
		// Prepared again it goes.
		await page.waitForTimeout(900);
		await prepare(page).click();
		await now(page).click();
		await until(async () => seen.length === 1, 'the start');
		assert.deepEqual(seen, [{ path: '/api/job/start', right: true }]);
	} finally {
		await close();
	}
});

test('pressed before the screen knows, it is refused and nothing is sent', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Meant lid', 3);
	await project('Meant box');
	const { page, close } = await start(browser);
	let held = true;
	try {
		const seen = await presses(page);
		await panel(page);
		await prepare(page).click();
		await now(page).waitFor();
		// The news does not get through, as on a slow line.
		await page.route('**/api/design', async (route) => {
			while (held) await new Promise((r) => setTimeout(r, 50));
			await route.continue().catch(() => {});
		});
		await ask('POST', '/api/projects/Meant lid/open');
		await now(page).click();
		await until(async () => seen.length === 1, 'the start');
		assert.deepEqual(seen, [{ path: '/api/job/start', right: false }]);
		await page.getByText('has changed since you looked at it, so nothing was sent').first().waitFor();
		held = false;
		await prepare(page).waitFor({ timeout: 4000 });
	} finally {
		held = false;
		await close();
	}
});

test('what is no other work does not stand in the way', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('Meant box');
	const { page, close } = await start(browser);
	try {
		const seen = await presses(page);
		await panel(page);
		const goes = async (why: string) => {
			const n = seen.length;
			await prepare(page).click();
			await now(page).click();
			await until(async () => seen.length > n, `the start after ${why}`);
			assert.equal(seen.at(-1)?.right, true, why);
			await prepare(page).waitFor();
		};
		await goes('opening the page');
		await goes('burning it before');

		// Saving by itself and another name, while it is armed.
		await rect(80);
		await page.waitForTimeout(1500);
		await prepare(page).click();
		await until(async () => !(await ask('GET', '/api/design')).dirty, 'saving', 25000);
		await ask('POST', '/api/projects/Meant box/rename', { name: 'Meant crate' });
		await page.waitForTimeout(2500);
		assert.equal(await now(page).count(), 1, 'saving is no other work');
		await now(page).click();
		await until(async () => seen.length === 3, 'the start');
		assert.equal(seen[2].right, true);

		// An edit of one's own, and at once on with it.
		await page.locator('#paneltab-design').click();
		await page.locator('.stage svg').first().click({ position: { x: 5, y: 5 } });
		await page.keyboard.press('ControlOrMeta+a');
		await page.keyboard.press('ArrowRight');
		await page.locator('#paneltab-job').click();
		await goes('an edit of one’s own');

		await page.reload();
		await prepare(page).waitFor();
		await page.waitForTimeout(700);
		await goes('loading the page again');

		await page.locator('.topbar').getByRole('button', { name: 'Show outline' }).first().click();
		await until(async () => seen.at(-1)?.path === '/api/machine/frame', 'the frame');
		assert.equal(seen.at(-1)?.right, true);
	} finally {
		await close();
	}
});

test('every button that sends the work says which work', () => {
	// The scratch server starts no series, so for the others this is what holds them to it.
	const sends: Record<string, string[]> = {
		'src/lib/control.svelte.ts': [
			"'/api/job/start', 'start', { work }",
			'body: JSON.stringify({ name, work })',
			'body: JSON.stringify({ work: shown.meant })'
		],
		'src/lib/tiling.svelte.ts': ["'/api/tiling/burn', { confirm, work: shown.meant }"],
		'src/lib/series.svelte.ts': ["'/api/series/burn', { confirm, work: shown.meant }"],
		'src/lib/components/TestGrid.svelte': ['work: boardWork ?? shown.meant,']
	};
	const root = join(dirname(fileURLToPath(import.meta.url)), '..');
	const orders = /['"`]\/api\/(job\/start|series\/burn|tiling\/burn|machine\/(frame|upload))['"`]/;
	const found = readdirSync(join(root, 'src'), { recursive: true, encoding: 'utf8' })
		.filter((file) => /\.(ts|svelte)$/.test(file))
		.map((file) => join('src', file))
		.filter((file) => orders.test(readFileSync(join(root, file), 'utf8').replace(/^\s*(\*|\/\/).*$/gm, '')));
	assert.deepEqual(found.sort(), Object.keys(sends).sort(), 'another file sends the work');
	for (const [file, lines] of Object.entries(sends))
		for (const line of lines)
			assert.ok(readFileSync(join(root, file), 'utf8').includes(line), `${file}: ${line}`);
});
