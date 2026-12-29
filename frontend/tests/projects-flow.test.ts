/**
 * Saving, naming and opening, the way a user does it — against a live server.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/projects-flow.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 * The server must have been started with `-r <its own folder>`; this test writes
 * projects. Nothing here touches a machine.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, design, go, list, project, rect, start, until } from './project-live.ts';

let reachable = false;
let browser: Browser | null = null;
let page: Page;
const NAME = `Flow ${Date.now() % 100000}`;

before(async () => {
	reachable = await alive();
	if (!reachable) return;
	browser = await chromium.launch();
	({ page } = await start(browser));
});
after(async () => {
	await browser?.close();
	if (reachable) await clearProjects(/^Flow/);
});

const menuRow = async (name: string) => {
	await page.locator('button.project-button').click();
	await page.getByRole('menuitem', { name, exact: false }).first().click();
};
const nameInBar = () => page.locator('.topbar .project-name').innerText();
const field = () => page.locator('[role="dialog"] input.project-name');

test('Save on work without a name asks for one, and the bar says it', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await project(null);
	await go(page);
	assert.match(await nameInBar(), /^Untitled/);
	await page.keyboard.press('ControlOrMeta+s');
	await field().waitFor({ timeout: 5000 });
	await field().fill(NAME);
	await page.keyboard.press('Enter');
	await until(async () => (await nameInBar()) === NAME, 'the name in the bar');
	assert.equal(await page.locator('[role="dialog"]').count(), 0);
	assert.ok((await list()).some((e) => e.name === NAME && e.current));
	assert.ok(!(await list()).some((e) => e.current && e.name !== NAME));
});

test('⌘S on a project with a name saves, also from inside a text field, and asks nothing', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await rect(60);
	await page.keyboard.press('ControlOrMeta+o');
	await page.locator('[role="dialog"] .project').first().waitFor();
	await page.keyboard.press('ControlOrMeta+s');
	await until(async () => !(await design()).dirty, 'the save', 1500);
	assert.equal(await field().count(), 0);
	await page.keyboard.press('Escape');
});

test('Save a copy… goes on in the copy, and says so', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await page.keyboard.press('ControlOrMeta+Shift+s');
	await field().waitFor({ timeout: 5000 });
	assert.match(
		await page.locator('[role="dialog"]').innerText(),
		new RegExp(`You continue in the copy. “${NAME}” stays`)
	);
	await until(async () => (await field().inputValue()) !== '', 'a suggested name');
	await page.locator('[role="dialog"] button.save').click();
	await until(async () => (await nameInBar()) !== NAME, 'the copy in the bar');
	assert.ok((await list()).some((e) => e.name === NAME && !e.current), 'the first one is still there');
});

test('a name that is taken is refused under the field, before anything is sent', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await page.keyboard.press('ControlOrMeta+Shift+s');
	await field().waitFor({ timeout: 5000 });
	await page.waitForTimeout(400);
	await field().fill(NAME.toUpperCase());
	assert.match(await page.locator('[role="dialog"] .name-off').innerText(), /already a project/);
	assert.equal(await page.locator('[role="dialog"] button.save').isDisabled(), true);
	await field().fill('CON');
	assert.match(await page.locator('[role="dialog"] .name-off').innerText(), /Windows/);
	await page.keyboard.press('Escape');
});

test('pressing the name makes it a field; Escape leaves it, Enter keeps it', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const before = await nameInBar();
	const typed = page.locator('input.project-field');
	await page.locator('.project-name').click();
	await typed.fill('Flow never');
	await page.keyboard.press('Escape');
	assert.equal(await nameInBar(), before);
	await page.locator('.project-name').click();
	await typed.fill(`${NAME} vóór: Zoë?`);
	await page.keyboard.press('Enter');
	await until(async () => (await nameInBar()) === `${NAME} vóór Zoë`, 'the new name');
	assert.ok(!(await list()).some((e) => e.name === before));
});

test('after naming in the bar the focus is on the name, and its ring does not cover the state', async (t) => {
	if (!reachable) return noServer(t, BASE);
	const onName = () => page.evaluate(() => document.activeElement?.classList.contains('project-name'));
	const name = page.locator('.project-name');
	const typed = page.locator('input.project-field');
	await name.focus();
	await page.keyboard.press('Enter');
	const [field, state] = [(await typed.boundingBox())!, (await page.locator('.topbar .keeping').boundingBox())!];
	const ring = await typed.evaluate((node) => {
		const s = getComputedStyle(node);
		return parseFloat(s.outlineWidth) + parseFloat(s.outlineOffset);
	});
	assert.ok(field.x + field.width + ring <= state.x, `the ring ends at ${field.x + field.width + ring}, the word starts at ${state.x}`);
	await page.keyboard.press('Escape');
	await until(async () => Boolean(await onName()), 'the focus after Escape', 1000);
	await page.keyboard.press('Enter');
	await typed.fill(`${NAME} ring`);
	await page.keyboard.press('Enter');
	await until(async () => (await nameInBar()) === `${NAME} ring`, 'the new name');
	await until(async () => Boolean(await onName()), 'the focus after Enter', 1000);
});

test('New and Open ask nothing, and the last change is not lost', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await project(NAME === '' ? null : `${NAME} b`, 1);
	await go(page);
	await rect(70);
	await menuRow('New');
	await until(async () => (await design()).elements.length === 0, 'an empty bed');
	assert.equal(await page.locator('[role="dialog"]').count(), 0);
	await page.keyboard.press('ControlOrMeta+o');
	await page.locator(`[role="dialog"] .project:has-text("${NAME} b") .open`).click();
	await until(async () => (await design()).elements.length === 2, 'both shapes');
	// The server has the project before the page has its answer; the window goes with that.
	await until(async () => (await page.locator('[role="dialog"]').count()) === 0, 'the window gone');
	assert.equal(await nameInBar(), `${NAME} b`);
});

test('a refused Open says why, in the window, and leaves the bar alone', async (t) => {
	if (!reachable) return noServer(t, BASE);
	await ask('POST', `/api/projects/${NAME} b/duplicate`);
	const gone = (await list()).find((e) => e.name.startsWith(`${NAME} b`) && !e.current)!.name;
	await page.keyboard.press('ControlOrMeta+o');
	const card = page.locator(`[role="dialog"] .project:has-text("${gone}") .open`);
	await card.waitFor();
	// Deleted from underneath the window, between the list loading and the click.
	await ask('DELETE', `/api/projects/${gone}`);
	await card.click();
	const alert = page.locator('[role="dialog"] [role="alert"]');
	await alert.waitFor({ timeout: 5000 });
	assert.match(await alert.innerText(), /no project called .* any more/i);
	assert.equal(await nameInBar(), `${NAME} b`);
	await page.keyboard.press('Escape');
});
