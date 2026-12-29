/**
 * The settings of a sheet are a page in the panel, in the browser: the bed keeps its size,
 * and the page is always about the sheet you are on.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/sheet-page-live.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, until } from './project-live.ts';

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

type Sheet = { id: string; name: string; active: boolean; width_mm: number };
const sheets = async (): Promise<Sheet[]> => (await ask('GET', '/api/sheets')).sheets;

/** An empty project with a second sheet, Lid; the first one is on screen. */
async function twoSheets(): Promise<Page> {
	await ask('POST', '/api/project/new');
	await ask('POST', '/api/sheets', { name: 'Lid', width_mm: 300, height_mm: 200 });
	const first = (await sheets())[0];
	await ask('POST', `/api/sheets/${first.id}/activate`);
	const page = await browser!.newPage({ viewport: { width: 1440, height: 900 } });
	await page.addInitScript(() => localStorage.setItem('openkerf.language', 'en'));
	await page.goto(`${BASE}/?tab=layers`);
	await page.locator('.sheet').nth(1).waitFor({ timeout: 20000 });
	await page.waitForTimeout(500);
	return page;
}
const chosen = (page: Page) => page.locator('.sheet[aria-pressed="true"]');
const title = (page: Page) => page.locator('.page h2');
const name = (page: Page) => page.getByRole('textbox', { name: 'Name', exact: true }).inputValue();
const bed = async (page: Page) => page.locator('.stage svg[viewBox]').first().boundingBox();

test('a second click on the sheet opens its settings, and the bed stays where it is', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	const was = await bed(page);
	await chosen(page).click();
	await title(page).waitFor();
	assert.equal(await title(page).innerText(), 'Sheet settings');
	assert.equal(await chosen(page).getAttribute('aria-expanded'), 'true');
	assert.deepEqual(await bed(page), was);
	await chosen(page).click();
	await until(async () => (await page.locator('.page').count()) === 0, 'the page to close');
	// Back in the tab it was opened from.
	assert.match(page.url(), /tab=layers/);
	await page.close();
});

test('another sheet shows its own settings, and a change lands on that sheet', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await chosen(page).click();
	await title(page).waitFor();
	await page.locator('.sheet', { hasText: 'Lid' }).click();
	await until(async () => (await page.locator('.page').count()) === 1 && (await name(page)) === 'Lid', 'the other sheet');
	await page.getByRole('textbox', { name: 'Name', exact: true }).fill('Cover');
	await page.keyboard.press('Tab');
	await until(async () => (await sheets())[1].name === 'Cover', 'the name to land');
	assert.notEqual((await sheets())[0].name, 'Cover');
	await page.close();
});

test('the material opened from there goes back there', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await chosen(page).click();
	await page.locator('.page .material').click();
	await until(async () => (await title(page).innerText()) === 'Material of this sheet', 'the material');
	await page.locator('.page header button').first().click();
	await until(async () => (await title(page).innerText()) === 'Sheet settings', 'the way back');
	await page.keyboard.press('Escape');
	await until(async () => (await page.locator('.page').count()) === 0, 'the page to close');
	await page.close();
});

test('removing a sheet with work on it asks, with the count', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await ask('POST', '/api/design/elements', { type: 'rect', x_mm: 40, y_mm: 40, width_mm: 40, height_mm: 30 });
	await chosen(page).click();
	await page.locator('.page .drop').click();
	const question = page.getByRole('alertdialog');
	await question.waitFor();
	assert.match(await question.innerText(), /1 (shape|element)/);
	assert.equal((await sheets()).length, 2);
	await question.getByRole('button').last().click();
	await until(async () => (await sheets()).length === 1, 'the sheet to go');
	assert.equal((await sheets())[0].name, 'Lid');
	await until(async () => (await page.locator('.page').count()) === 0, 'the page to close');
	await page.close();
});

/** The browser's own arrow is gone, and focus once took ours with it. */
test('a choice list keeps its arrow while it has the focus', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await page.locator('.topbar .material').click();
	const list = page.locator('.page select').first();
	await list.waitFor();
	const arrow = () => list.evaluate((one) => getComputedStyle(one).backgroundImage);
	assert.match(await arrow(), /svg/);
	await list.focus();
	assert.equal(await list.evaluate((one) => one === document.activeElement), true);
	assert.match(await arrow(), /svg/);
	await page.close();
});

test('the question about removing is in sight and has the focus; Escape only takes the question', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await ask('POST', '/api/design/elements', { type: 'rect', x_mm: 40, y_mm: 40, width_mm: 40, height_mm: 30 });
	await page.setViewportSize({ width: 1024, height: 600 });
	await chosen(page).click();
	await page.locator('.page .drop').click();
	const question = page.getByRole('alertdialog');
	await question.waitFor();
	await until(() => question.evaluate((one) => one.contains(document.activeElement)), 'the focus');
	const under = await page.locator('.page .content').evaluate((one) => one.getBoundingClientRect().bottom);
	const box = (await question.boundingBox())!;
	assert.ok(box.y + box.height <= under + 1, `${box.y + box.height} under ${under}`);
	await page.keyboard.press('Escape');
	await until(async () => (await question.count()) === 0, 'the question to go');
	assert.equal(await page.locator('.page').count(), 1);
	assert.equal((await sheets()).length, 2);
	await until(() => page.locator('.page .drop').evaluate((one) => one === document.activeElement), 'the focus back');
	await page.close();
});

/** Leaving the field saves it, and the tabs were off meanwhile: the press was lost. */
test('typing a name and pressing another sheet at once does both', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await chosen(page).click();
	await page.getByRole('textbox', { name: 'Name', exact: true }).fill('Bottom');
	await page.locator('.sheet', { hasText: 'Lid' }).click();
	await until(async () => (await sheets())[1].active, 'the other sheet');
	assert.equal((await sheets())[0].name, 'Bottom');
	await page.close();
});

test('a refused width is said on the page, and the field shows the sheet again', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await chosen(page).click();
	const width = page.getByRole('textbox', { name: 'Width (mm)' });
	const was = await width.inputValue();
	await width.fill('0');
	await page.keyboard.press('Tab');
	await page.locator('.page [role="alert"]').waitFor({ timeout: 5000 });
	await until(async () => (await width.inputValue()) === was, 'the width of the sheet');
	await page.close();
});

test('folded in, a press on the sheet brings its page back', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await page.setViewportSize({ width: 1024, height: 768 });
	await chosen(page).click();
	await title(page).waitFor();
	await page.getByRole('button', { name: /Collapse|Hide/ }).first().click();
	await until(async () => !(await title(page).isVisible()), 'the panel to fold');
	assert.equal(await chosen(page).getAttribute('aria-expanded'), 'false');
	await chosen(page).click();
	await until(() => title(page).isVisible(), 'the page');
	assert.equal(await title(page).innerText(), 'Sheet settings');
	await page.close();
});

/** The count is asked of the sheet that is on; on its way to an empty one it was 0. */
test('pressing another sheet and then remove takes no sheet with work', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	await ask('POST', '/api/design/elements', { type: 'rect', x_mm: 40, y_mm: 40, width_mm: 40, height_mm: 30 });
	await chosen(page).click();
	await page.locator('.page .drop').waitFor();
	// The other sheet is on at the server, and the answer is a while on its way back.
	await page.route('**/activate', async (route) => {
		const answer = await route.fetch();
		await new Promise((done) => setTimeout(done, 1200));
		await route.fulfill({ response: answer });
	});
	await page.locator('.sheet', { hasText: 'Lid' }).click();
	await until(async () => (await sheets())[1]?.active === true, 'the other sheet');
	await page.locator('.page .drop').dispatchEvent('click');
	await page.waitForTimeout(1500);
	assert.equal((await sheets()).length, 2);
	await page.close();
});

/** On a tablet nothing lights up under a pointer, so there the others keep their edge. */
test('on a desk only the current sheet has an edge, on a tablet they all have', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const page = await twoSheets();
	const edges = () =>
		page.locator('.sheet').evaluateAll((all) =>
			all.map((one) => getComputedStyle(one).borderTopColor !== 'rgba(0, 0, 0, 0)')
		);
	await page.mouse.move(700, 600);
	await until(async () => JSON.stringify(await edges()) === '[true,false,false]', 'one edge on a desk');
	await page.setViewportSize({ width: 1024, height: 768 });
	await until(async () => JSON.stringify(await edges()) === '[true,true,true]', 'three edges on a tablet');
	await page.close();
});
