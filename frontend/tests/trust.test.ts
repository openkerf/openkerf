/**
 * What the screen says about the machine, held against what is true, in the browser.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/trust.test.ts
 *
 * Six ways it was not: a silent line that still read "Connected", a start button that
 * stayed on over work the head cannot reach, two times for one job, full power in a line
 * nobody reads, a wrong order that only the Layers tab knew, and a machine that was gone
 * after one press. No job is started here, and the server under test has no laser.
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, until } from './project-live.ts';
import { addLayer, onlyThese, shapeIn } from './layers-live.ts';

let reachable = false;
let browser: Browser | null = null;
before(async () => {
	reachable = await alive();
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	await browser?.close();
	if (reachable) {
		await ask('POST', '/api/project/new');
		await clearProjects(/^(Untitled|Naamloos)/);
	}
});

/** The status line between page and server, in our hands: silent, or with a word changed. */
type Line = { silent: boolean; change: (said: Record<string, unknown>) => void };

async function open(path = '/?tab=job', line?: Line): Promise<Page> {
	const page = await browser!.newPage({ viewport: { width: 1440, height: 900 } });
	await page.addInitScript(() => localStorage.setItem('openkerf.language', 'en'));
	if (line)
		await page.routeWebSocket(/\/api\//, (ws) => {
			const server = ws.connectToServer();
			// Nobody hangs up: a dropped Wi-Fi does not either.
			server.onMessage((message) => {
				if (line.silent) return;
				const said = JSON.parse(String(message));
				line.change(said);
				ws.send(JSON.stringify(said));
			});
		});
	await page.goto(`${BASE}${path}`);
	return page;
}

const rect = (x_mm: number, width_mm = 40) =>
	ask('POST', '/api/design/elements', { type: 'rect', x_mm, y_mm: 20, width_mm, height_mm: 40 });
const bedWidth = async () =>
	(await ask('GET', '/api/devices')).find((d: { active: boolean }) => d.active).bed.width_mm as number;
const start = (page: Page) => page.locator('.pf-actions .btn').first();
const settled = (page: Page) =>
	until(
		async () =>
			(await page.locator('.pf-start-time').count()) === 1 &&
			(await start(page).getAttribute('aria-busy')) === 'false',
		'the time on the button'
	);
const notices = async (page: Page) =>
	(await page.locator('.preflight .notice').allInnerTexts()).join(' ').replace(/\s+/g, ' ');

test('a line that goes silent is said within ten seconds, and heals by itself', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', '/api/project/new');
	const line: Line = { silent: false, change: () => {} };
	const page = await open('/?tab=job', line);
	await page.getByText('Connected to OpenKerf').first().waitFor({ timeout: 20000 });
	line.silent = true;
	await page.getByText('No connection to OpenKerf').first().waitFor({ timeout: 13000 });
	line.silent = false;
	await page.getByText('Connected to OpenKerf').first().waitFor({ timeout: 13000 });
	await page.close();
});

test('one request that fails does not keep the Stop away', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', '/api/project/new');
	const page = await open();
	await page.getByText('Connected to OpenKerf').first().waitFor({ timeout: 20000 });
	await page.route('**/api/job/stop', (route) => route.abort());
	const stop = page.getByRole('banner').getByRole('button', { name: /Stop/ });
	await stop.click();
	await page.waitForTimeout(300);
	await until(async () => stop.isEnabled(), 'the Stop to come back');
	assert.equal(await page.getByText('No connection to OpenKerf').count(), 0);
	await page.close();
});

test('nothing goes on asking for the time once the Burn tab is closed', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', '/api/project/new');
	await rect(20);
	const page = await open('/?tab=layers');
	let asked = 0;
	await page.route('**/api/job/estimate**', async (route) => {
		asked++;
		await route.fulfill({ json: { seconds: 9, parts: 1, settling: true } });
	});
	await page.getByRole('tab', { name: 'Burn' }).click();
	await until(async () => asked > 2, 'the Burn tab to ask');
	await page.getByRole('tab', { name: 'Layers' }).click();
	await page.waitForTimeout(500);
	const then = asked;
	await page.waitForTimeout(1500);
	assert.equal(asked, then);
	await page.close();
});

test('work outside the bed keeps the start off, and says so above the button', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', '/api/project/new');
	await rect(20);
	const page = await open();
	await settled(page);
	assert.equal(await start(page).isDisabled(), false);
	await rect((await bedWidth()) - 10);
	await page.locator('.preflight .notice.danger').waitFor({ timeout: 10000 });
	assert.match(await notices(page), /Outside the bed\. One shape is outside the reach/);
	assert.equal(await start(page).isDisabled(), true);
	assert.equal(await start(page).getAttribute('title'), 'Part of the work lies outside the bed');
	const box = (await page.locator('.preflight .notice.danger').boundingBox())!;
	assert.ok(box.y < (await start(page).boundingBox())!.y, 'the reason stands under the button');
	await page.close();
});

test('a sheet larger than the bed gets tiles as advice, and none during the tiles', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', '/api/project/new');
	const width = await bedWidth();
	const [sheet] = (await ask('GET', '/api/sheets')).sheets;
	await ask('PATCH', `/api/sheets/${sheet.id}`, { width_mm: width * 1.8, height_mm: 200 });
	await rect(width - 10);
	const line: Line = { silent: false, change: () => {} };
	const page = await open('/?tab=job', line);
	await settled(page);
	assert.match(await notices(page), /larger than the bed, so it does not burn in one go/);
	assert.doesNotMatch(await notices(page), /make it smaller/);
	assert.equal(await page.locator('.preflight').getByRole('button', { name: 'Burn in tiles?' }).count(), 1);
	assert.equal(await start(page).isDisabled(), true);

	const run = { tiles: 2, current: 0, done: [], aligned: false, stale: false, message: '', angle_deg: null, distance_error_mm: null };
	line.change = (said) => {
		const inside = (said.data ?? said) as Record<string, unknown>;
		if ('tiling' in inside) inside.tiling = run;
		if ('tiling' in said) said.tiling = run;
	};
	await page.getByRole('button', { name: 'Stop these tiles' }).waitFor({ timeout: 8000 });
	assert.equal(await page.getByRole('button', { name: 'Burn in tiles?' }).count(), 0);
	assert.equal(await start(page).isDisabled(), true);
	assert.match((await start(page).getAttribute('title')) ?? '', /The tiles are going/);
	await page.goto(`${BASE}/?tab=design`);
	await page.waitForTimeout(800);
	assert.equal(await page.getByRole('button', { name: 'Move design to bed' }).count(), 0);
	await page.close();
});

test('the start button and the cut path name one time', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', '/api/project/new');
	const area = await addLayer({ type: 'raster' });
	const cut = await addLayer({ type: 'cut' });
	for (const x of [20, 40, 60]) await shapeIn(area, x, 20);
	await shapeIn(cut, 100, 100);
	await onlyThese([area, cut]);
	const page = await open();
	await settled(page);
	const { seconds } = await ask('GET', '/api/job/path');
	const clock = `${Math.floor(Math.round(seconds) / 60)}:${String(Math.round(seconds) % 60).padStart(2, '0')}`;
	assert.equal(await page.locator('.pf-start-time').innerText(), clock);
	await start(page).click();
	const now = page.getByRole('button', { name: /Start now/ });
	assert.equal((await now.innerText()).replace(/\s+/g, ' ').trim(), `Start now ${clock}`);
	await page.close();
});

test('full power and a wrong order are said here, each with its way out', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', '/api/project/new');
	const cut = await addLayer({ type: 'cut' }, { power_percent: 100 });
	const line = await addLayer({ type: 'engrave' }, { power_percent: 20 });
	await shapeIn(cut, 20, 20);
	await shapeIn(line, 60, 20);
	await onlyThese([cut, line]);
	const page = await open();
	await settled(page);
	const said = await notices(page);
	assert.match(said, /Layer 1 · Cut burns at 100% power/);
	assert.match(said, /Cutting comes before engraving\./);
	await page.getByRole('button', { name: 'Sort by burn order' }).click();
	await until(async () => !(await notices(page)).includes('Cutting comes before'), 'the order to be right');
	await page.getByRole('button', { name: 'Look at the layers' }).click();
	assert.equal(await page.getByRole('tab', { name: 'Layers' }).getAttribute('aria-selected'), 'true');
	await page.getByRole('tab', { name: 'Burn' }).click();
	await page.getByRole('button', { name: 'Make a test grid' }).click();
	await page.getByRole('dialog').first().waitFor();
	await page.close();
});

test('a machine is only removed after a question that names it', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await browser!.newPage({ viewport: { width: 1100, height: 800 } });
	await page.addInitScript(() => localStorage.setItem('openkerf.language', 'en'));
	const machine = (path: string, label: string, active: boolean) => ({ path, label, active, configured: true, name: 'ruida' });
	let list = [machine('ruida', 'Big one', true), machine('ruida2', 'Small one', false)];
	const removed: string[] = [];
	// Answered here: the machines of the server under test stay as they are.
	await page.route('**/api/machines**', async (route) => {
		if (route.request().method() !== 'DELETE') return route.fulfill({ json: list });
		removed.push(new URL(route.request().url()).pathname);
		list = list.slice(0, 1);
		return route.fulfill({ json: { removed: 'ruida2' } });
	});
	await page.goto(`${BASE}/setup`);
	const remove = page.getByRole('button', { name: 'Remove', exact: true });
	await remove.click();
	const question = page.getByRole('alertdialog');
	assert.match(await question.innerText(), /Remove Small one\?/);
	await page.keyboard.press('Enter');
	assert.equal(removed.length, 0);
	await page.keyboard.press('Escape');
	assert.equal(await question.count(), 0);
	assert.equal(await remove.evaluate((el) => el === document.activeElement), true);
	await remove.click();
	await question.getByRole('button', { name: 'Remove machine' }).click();
	await until(async () => (await page.getByText('Small one').count()) === 0, 'the machine to go');
	assert.deepEqual(removed, ['/api/machines/ruida2']);
	await page.close();
});
