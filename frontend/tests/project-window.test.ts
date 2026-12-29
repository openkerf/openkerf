/**
 * The window behind Open…, by mouse, keyboard and finger.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/project-window.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, ask, BASE, clearProjects, design, go, list, project, start, until } from './project-live.ts';

let reachable = false;
let browser: Browser | null = null;

before(async () => {
	reachable = await alive();
	if (!reachable) return;
	browser = await chromium.launch();
	await ask('POST', '/api/project/new');
	await clearProjects(/./);
	await project('Window small', 1);
	await project('Window Café', 2);
	await project('Window big', 3);
});
after(async () => {
	await browser?.close();
	if (reachable) await clearProjects(/^(Window|van buiten)/);
});

const card = (page: Page, name: string) => page.locator(`[role="dialog"] .project:has(.name:text-is("${name}"))`);
const openWindow = async (page: Page) => {
	await page.keyboard.press('ControlOrMeta+o');
	await page.locator('[role="dialog"] .project').first().waitFor();
};

test('every project has its picture and date, newest first, and the open one is marked', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { page, close } = await start(browser);
	try {
		await go(page);
		await openWindow(page);
		assert.deepEqual(await page.locator('[role="dialog"] .name').allInnerTexts(), [
			'Window big',
			'Window Café',
			'Window small'
		]);
		await until(
			() =>
				page.evaluate(() =>
					[...document.querySelectorAll<HTMLImageElement>('[role="dialog"] .picture img')].every(
						(img) => img.complete && img.naturalWidth > 0
					)
				),
			'the pictures'
		);
		assert.equal(await page.locator('[role="dialog"] .picture img').count(), 3);
		assert.match(await card(page, 'Window big').innerText(), /Open now/);
		assert.match(await card(page, 'Window small').innerText(), /Today, /);
		assert.equal(await page.locator('[role="dialog"] input[type="search"]').count(), 0);
	} finally {
		await close();
	}
});

for (const [width, height, language] of [
	[1440, 900, 'en'],
	[1024, 768, 'nl']
] as const)
	test(`three presses open a project from any tab at ${width}, and ⌘O and Enter do`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await ask('POST', '/api/projects/Window big/open');
		const { page, close } = await start(browser, width, height, language);
		try {
			await go(page);
			await page.locator('.project-button').click();
			await page.getByRole('menuitem', { name: language === 'en' ? 'Open…' : 'Openen…' }).click();
			await card(page, 'Window small').locator('.open').click();
			await until(async () => (await design()).elements.length === 1, 'the small one');
			await page.locator('[role="dialog"]').waitFor({ state: 'detached' });
			await openWindow(page);
			await card(page, 'Window Café').locator('.open').focus();
			await page.keyboard.press('Enter');
			await until(async () => (await design()).elements.length === 2, 'the second one');
		} finally {
			await close();
		}
	});

test('⋯ renames, duplicates and deletes, and a delete can be undone until the window closes', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { page, close } = await start(browser, 1024, 768);
	const more = async (name: string, row: string) => {
		await card(page, name).locator('.more').click();
		await page.getByRole('menuitem', { name: row }).click();
	};
	const names = async () => (await list()).map((e) => e.name);
	try {
		await go(page);
		await openWindow(page);
		await more('Window small', 'Duplicate');
		await card(page, 'Window small 2').waitFor();
		await more('Window small 2', 'Rename');
		await page.locator('input.rename-name').fill('window SMALL');
		assert.equal(await page.locator('[role="dialog"] .btn.primary').isDisabled(), true, 'taken');
		await page.locator('input.rename-name').fill('Window other');
		await page.keyboard.press('Enter');
		await card(page, 'Window other').waitFor();
		await more('Window other', 'Delete');
		assert.ok((await names()).includes('Window other'), 'it asks first');
		await page.locator('[role="dialog"] .btn.danger').click();
		await card(page, 'Window other').waitFor({ state: 'detached' });
		await page.locator('.deleted').getByRole('button', { name: 'Undo' }).click();
		await card(page, 'Window other').waitFor();
		await more('Window other', 'Delete');
		await page.locator('[role="dialog"] .btn.danger').click();
		await card(page, 'Window other').waitFor({ state: 'detached' });
		await page.keyboard.press('Escape');
		await openWindow(page);
		assert.equal(await page.locator('.deleted').count(), 0);
		assert.ok(!(await names()).includes('Window other'));
	} finally {
		await close();
	}
});

test('a drawing from this computer becomes a project with its name', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { page, close } = await start(browser);
	try {
		await go(page);
		await openWindow(page);
		const chooser = page.waitForEvent('filechooser');
		await page.locator('.from-computer').click();
		await (await chooser).setFiles({
			name: 'van buiten.svg',
			mimeType: 'image/svg+xml',
			buffer: Buffer.from(
				'<svg xmlns="http://www.w3.org/2000/svg" width="40mm" height="40mm"><rect x="1" y="1" width="20" height="10"/></svg>'
			)
		});
		await until(async () => (await design()).project.name === 'van buiten', 'the project');
		await page.locator('[role="dialog"]').waitFor({ state: 'detached' });
		await until(async () => (await page.locator('.project-name').innerText()) === 'van buiten', 'its name');
	} finally {
		await close();
	}
});

test('from twelve projects on you can search, and accents do not matter', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	for (let i = (await list()).length; i < 12; i++) await ask('POST', '/api/projects/Window small/duplicate');
	const { page, close } = await start(browser);
	try {
		await go(page);
		await openWindow(page);
		await page.locator('[role="dialog"] input[type="search"]').fill('cafe');
		assert.deepEqual(await page.locator('[role="dialog"] .name').allInnerTexts(), ['Window Café']);
	} finally {
		await close();
	}
});

test('Export opens with one tap', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const context = await browser.newContext({ viewport: { width: 1024, height: 768 }, hasTouch: true });
	const page = await context.newPage();
	try {
		await go(page);
		await page.locator('.project-button').tap();
		await page.getByRole('menuitem', { name: 'Export' }).tap();
		const saved = page.waitForEvent('download', { timeout: 10000 });
		await page.getByRole('menuitem', { name: 'OpenKerf project' }).tap();
		assert.match((await saved).suggestedFilename(), /\.openkerf$/);
	} finally {
		await context.close();
	}
});

test('on a short tablet the last row of the rail menu, and what it opens, can be reached', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { page, close } = await start(browser, 800, 600);
	try {
		await go(page);
		await page.getByRole('button', { name: /^More/ }).first().click();
		const inside = async (name: string) => {
			const box = (await page.getByRole('menuitem', { name }).boundingBox())!;
			assert.ok(box.y >= 0 && box.y + box.height <= 600 && box.x + box.width <= 800, `${name} at ${box.y}`);
		};
		await page.getByRole('menuitem', { name: 'Export' }).click();
		await inside('Export');
		await inside('OpenKerf project');
		await inside('This sheet as SVG');
	} finally {
		await close();
	}
});

/** Where the focus is: the card and the part of it, or what else has it. */
const at = (page: Page) =>
	page.evaluate(() => {
		const node = document.activeElement as HTMLElement | null;
		const name = node?.closest('.project')?.querySelector('.name')?.textContent;
		return name ? `${name} ${node!.classList.contains('more') ? 'more' : 'open'}` : (node?.textContent || node?.className || node?.tagName || '');
	});

test('by keyboard: into the question, and back to the card', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await clearProjects(/^Window (small|other)/);
	for (const name of ['Window key a', 'Window key b', 'Window key c']) await project(name);
	const { page, close } = await start(browser);
	const focused = (row: string) => page.evaluate((r) => document.activeElement?.textContent?.trim() === r, row);
	const order = async (name: string, row: string) => {
		await card(page, name).locator('.more').focus();
		await page.keyboard.press('Enter');
		for (let i = 0; i < 6 && !(await focused(row)); i++) await page.keyboard.press('ArrowDown');
		await page.keyboard.press('Enter');
	};
	const inQuestion = () => page.evaluate(() => Boolean(document.activeElement?.closest('footer')));
	const lands = async (where: string) => {
		await until(async () => (await at(page)) === where, `${where}, it is ${await at(page)}`, 2000);
	};
	try {
		await go(page);
		await openWindow(page);
		await order('Window key b', 'Delete');
		await until(inQuestion, 'the focus in the question', 1000);
		assert.equal(await at(page), 'Cancel');
		await page.keyboard.press('Enter');
		await lands('Window key b more');
		await order('Window key b', 'Delete');
		await until(inQuestion, 'the focus in the question', 1000);
		await page.keyboard.press('Tab');
		await page.keyboard.press('Enter');
		await lands('Window key a more');
		await order('Window key a', 'Rename');
		await page.locator('input.rename-name').fill('window KEY c');
		assert.match(await page.locator('[role="dialog"] footer .name-off').innerText(), /already a project/);
		// Escape ends the renaming and not the window, so the delete can still be undone.
		await page.keyboard.press('Escape');
		await lands('Window key a more');
		assert.equal(await page.locator('.deleted').count(), 1);
		await order('Window key a', 'Rename');
		await page.locator('input.rename-name').fill('Window key d');
		await page.keyboard.press('Enter');
		await lands('Window key d more');
		await page.keyboard.press('Escape');
		await page.locator('[role="dialog"]').waitFor({ state: 'detached' });
	} finally {
		await close();
	}
});

test('far down a long list: what is said is in sight, and a copy comes into view', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	for (let i = (await list()).length; i < 40; i++) await ask('POST', '/api/projects/Window big/duplicate');
	const { page, close } = await start(browser, 1024, 768);
	const inSight = async (selector: string) => {
		const box = await page.locator(selector).first().boundingBox();
		const body = (await page.locator('[role="dialog"] .body').boundingBox())!;
		assert.ok(box && box.y >= body.y - 1 && box.y + box.height <= body.y + body.height + 1, `${selector} at ${box?.y}, the window from ${body.y}`);
	};
	try {
		await go(page);
		await openWindow(page);
		const last = page.locator('[role="dialog"] .project').last();
		const name = await last.locator('.name').innerText();
		await last.scrollIntoViewIfNeeded();
		await page.locator('[role="dialog"] .body').evaluate((node) => node.scrollTo(0, node.scrollHeight));
		await inSight('.from-computer');
		await inSight('[role="dialog"] input[type="search"]');
		await page.route('**/api/projects/*/open', (route) =>
			route.fulfill({ status: 409, headers: { 'X-OpenKerf-Error': 'project.damaged' }, json: { detail: 'x' } })
		);
		await last.locator('.open').click();
		await page.locator('[role="dialog"] [role="alert"]').waitFor();
		await inSight('[role="dialog"] [role="alert"]');
		await until(async () => (await at(page)) === `${name} open`, 'the focus on the card', 2000);
		const before = new Set((await list()).map((e) => e.name));
		await last.locator('.more').click();
		await page.getByRole('menuitem', { name: 'Duplicate' }).click();
		await until(async () => (await list()).length === before.size + 1, 'the copy');
		const copy = (await list()).find((e) => !before.has(e.name))!.name;
		await until(async () => (await at(page)) === `${copy} open`, `the focus on ${copy}`, 3000);
		await inSight(`[role="dialog"] .project:has(.name:text-is("${copy}"))`);
		// In a filled search field Escape empties it first.
		await page.locator('[role="dialog"] input[type="search"]').fill('caf');
		await page.keyboard.press('Escape');
		assert.equal(await page.locator('[role="dialog"] input[type="search"]').inputValue(), '');
		await page.keyboard.press('Escape');
		await page.locator('[role="dialog"]').waitFor({ state: 'detached' });
	} finally {
		await close();
	}
});

test('a slow list says that it is on its way, and one that fails offers to try again', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { page, close } = await start(browser);
	try {
		let answer: () => void = () => {};
		const wait = new Promise<void>((resolve) => (answer = resolve));
		let fails = true;
		await page.route('**/api/projects', async (route) => {
			await wait;
			return fails ? route.fulfill({ status: 500, body: 'x' }) : route.continue();
		});
		await go(page);
		await page.keyboard.press('ControlOrMeta+o');
		const window = page.locator('[role="dialog"]');
		await window.getByText('Reading your projects…').waitFor({ timeout: 2000 });
		answer();
		await window.getByRole('alert').waitFor({ timeout: 3000 });
		assert.match(await window.getByRole('alert').innerText(), /projects cannot be read/);
		fails = false;
		await window.getByRole('button', { name: 'Try again' }).click();
		await window.locator('.project').first().waitFor({ timeout: 5000 });
		assert.equal(await window.getByRole('alert').count(), 0);
	} finally {
		await close();
	}
});

test('without projects there is one sentence and the button', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { page, close } = await start(browser);
	try {
		await page.route('**/api/projects', (route) => route.fulfill({ json: [] }));
		await go(page);
		await page.keyboard.press('ControlOrMeta+o');
		await page.locator('[role="dialog"] .empty-state').waitFor();
		assert.equal(await page.locator('[role="dialog"] .from-computer').count(), 1);
	} finally {
		await close();
	}
});
