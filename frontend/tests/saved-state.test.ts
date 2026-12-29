/**
 * Saving…, Saved, Not saved: what stands beside the name, and that it is true.
 *
 *   OK_BASE=http://127.0.0.1:8184 node --test frontend/tests/saved-state.test.ts
 *
 * Skips without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a failure).
 * When it is written is `api/tests/test_keeper.py`; this is what a reader sees of it. The
 * failing disk is imitated between the server and the page, with the answers the API gives.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { alive, BASE, clearProjects, design, go, project, rect, start, until } from './project-live.ts';

let reachable = false;
let browser: Browser | null = null;

before(async () => {
	reachable = await alive();
	if (reachable) browser = await chromium.launch();
});
after(async () => {
	await browser?.close();
	if (reachable) await clearProjects(/^State/);
});

const said = (page: Page) => page.locator('.topbar .keeping .on').innerText();

test('a change says Saving…, then Saved, and the bar does not move', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('State one');
	const { page, close } = await start(browser);
	try {
		await go(page);
		assert.equal(await said(page), 'Saved');
		const place = async () =>
			JSON.stringify(await page.locator('.topbar .project-button').boundingBox());
		const before = await place();
		await rect(60);
		await until(async () => (await said(page)) === 'Saving…', 'Saving…', 2000);
		assert.equal((await design()).dirty, true);
		assert.equal(await place(), before);
		await until(async () => (await said(page)) === 'Saved', 'Saved', 25000);
		assert.equal((await design()).dirty, false, 'it said Saved before the file held the change');
		assert.equal(await place(), before);
	} finally {
		await close();
	}
});

/** The page sees a disk that is full, from `on` on. */
async function fullDisk(page: Page) {
	const state = { on: true };
	const keeping = {
		state: 'failed',
		reason: 'The disk is full, so the project cannot be saved.',
		code: 'project.diskFull'
	};
	const failing = (answer: { project?: { keeping: unknown } }) => {
		if (state.on && answer?.project) answer.project.keeping = keeping;
		return answer;
	};
	await page.route('**/api/design', async (route) => {
		try {
			const response = await route.fetch();
			await route.fulfill({ response, json: failing(await response.json()) });
		} catch {
			// The page went away while this one was under way.
		}
	});
	await page.routeWebSocket('**/api/ws', (socket) => {
		const server = socket.connectToServer();
		server.onMessage((text) => {
			const message = JSON.parse(String(text));
			if (message.type === 'snapshot') failing(message.data);
			if (message.type === 'project' && state.on) message.data.keeping = keeping;
			socket.send(JSON.stringify(message));
		});
	});
	return state;
}

for (const [language, words, reason] of [
	['en', 'Not saved', /The disk is full/],
	['nl', 'Niet opgeslagen', /De schijf is vol/]
] as const)
	test(`when writing fails the bar says ${words}, with the reason and a way to try again`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await project('State two');
		const { page, close } = await start(browser, 1024, 768, language);
		try {
			const disk = await fullDisk(page);
			await go(page);
			assert.equal(await said(page), words);
			const notice = page.locator('.not-saved');
			assert.match(await notice.innerText(), reason);
			const colour = (selector: string) =>
				page.locator(selector).evaluate((node) => getComputedStyle(node).color);
			assert.notEqual(await colour('.topbar .keeping'), await colour('.topbar .project-name'));
			// Closing the tab asks now, and only now.
			const leaves = () =>
				page.evaluate(() => window.dispatchEvent(new Event('beforeunload', { cancelable: true })));
			assert.equal(await leaves(), false, 'closing the tab should ask');
			disk.on = false;
			await notice.getByRole('button').click();
			await notice.waitFor({ state: 'detached', timeout: 5000 });
			assert.equal(await said(page), language === 'en' ? 'Saved' : 'Opgeslagen');
			assert.equal(await leaves(), true, 'closing the tab should ask nothing any more');
		} finally {
			await close();
		}
	});

test('what a screen reader hears: not every save, only that it failed and that it is right again', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('State heard');
	const { page, close } = await start(browser);
	try {
		const disk = await fullDisk(page);
		disk.on = false;
		await go(page);
		await page.evaluate(() => {
			const heard: string[] = [];
			(window as unknown as { heard: string[] }).heard = heard;
			new MutationObserver((changes) => {
				for (const { target } of changes) {
					const node = target instanceof Element ? target : target.parentElement;
					const live = node?.closest('[role=status], [role=alert], [aria-live]') as HTMLElement | null;
					const text = live?.textContent?.trim();
					if (live && text && /aved|aving/.test(text)) heard.push(text);
				}
			}).observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true });
		});
		const heard = () => page.evaluate(() => (window as unknown as { heard: string[] }).heard);
		await rect(60);
		await until(async () => (await said(page)) === 'Saving…', 'Saving…', 2000);
		await until(async () => (await said(page)) === 'Saved', 'Saved', 25000);
		assert.deepEqual(await heard(), []);
		disk.on = true;
		await rect(75);
		await page.locator('.not-saved[role="alert"]').waitFor({ timeout: 5000 });
		assert.ok((await heard()).every((text) => /not saved/.test(text)));
		disk.on = false;
		await rect(90);
		await until(async () => (await said(page)) === 'Saved', 'Saved', 25000);
		await until(async () => (await heard()).at(-1) === 'Saved', 'the recovery, out loud', 2000);
	} finally {
		await close();
	}
});

test('⌘S on work that is saved shows that it did something, and nothing moves', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('State key');
	const { page, close } = await start(browser);
	try {
		await go(page);
		const look = () =>
			page.locator('.topbar .keeping').evaluate((node) => {
				const s = getComputedStyle(node);
				const { x, width } = node.getBoundingClientRect();
				return { paint: s.backgroundColor + s.color, x, width };
			});
		const before = await look();
		await page.keyboard.press('ControlOrMeta+s');
		await until(async () => (await look()).paint !== before.paint, 'a sign', 1500);
		const during = await look();
		assert.deepEqual([during.x, during.width], [before.x, before.width]);
		await until(async () => (await look()).paint === before.paint, 'the sign to go again', 5000);
	} finally {
		await close();
	}
});

/** A disk that refuses: the page gets the answers the API gives then, until `on` is off. */
async function refusing(page: Page) {
	const disk = await fullDisk(page);
	const asked: string[] = [];
	const refuse = (path: string) =>
		page.route(path, (route) => {
			const { pathname, search } = new URL(route.request().url());
			asked.push(pathname.split('/').at(-1) + search);
			if (!disk.on || search.includes('discard')) return route.continue();
			return route.fulfill({
				status: 409,
				headers: { 'X-OpenKerf-Error': 'project.notSaved' },
				json: { detail: 'The latest changes cannot be saved.' }
			});
		});
	await refuse('**/api/project/new**');
	await refuse('**/api/project/save**');
	await refuse('**/api/projects/*/open**');
	return { disk, asked };
}

test('Try again in the notice only saves, also when that fails', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('State again');
	const { page, close } = await start(browser);
	try {
		const { asked } = await refusing(page);
		await go(page);
		await page.locator('.not-saved').getByRole('button').click();
		await until(async () => asked.length === 1, 'the save');
		await page.waitForTimeout(500);
		assert.equal(await page.locator('[role="dialog"]').count(), 0, 'it asks something nobody asked for');
		await page.keyboard.press('ControlOrMeta+s');
		await page.waitForTimeout(500);
		assert.equal(await page.locator('[role="dialog"]').count(), 0);
		assert.deepEqual(asked, ['save', 'save']);
	} finally {
		await close();
	}
});

test('in the question, a Try again that fails says so and Go on without saving still does New', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('State on', 2);
	const { page, close } = await start(browser);
	try {
		const { asked } = await refusing(page);
		await go(page);
		await page.locator('.project-button').click();
		await page.getByRole('menuitem', { name: 'New', exact: true }).click();
		const question = page.locator('[role="dialog"]');
		await question.getByRole('button', { name: 'Try again' }).click();
		await question.getByRole('alert').waitFor({ timeout: 3000 });
		await question.getByRole('button', { name: 'Go on without saving' }).click();
		await until(async () => (await design()).elements.length === 0, 'the empty bed');
		assert.deepEqual(asked, ['new', 'save', 'new?discard=1']);
	} finally {
		await close();
	}
});

for (const what of ['New', 'Open'] as const)
	test(`a Try again that succeeds goes on with ${what}`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await project('State other', 3);
		await project('State mine', 2);
		const { page, close } = await start(browser);
		try {
			const { disk, asked } = await refusing(page);
			await go(page);
			if (what === 'New') {
				await page.locator('.project-button').click();
				await page.getByRole('menuitem', { name: 'New', exact: true }).click();
			} else {
				await page.keyboard.press('ControlOrMeta+o');
				await page.locator('.project:has-text("State other") .open').click();
			}
			const again = page.getByRole('dialog', { name: /not saved/ }).getByRole('button', { name: 'Try again' });
			await again.waitFor({ timeout: 5000 });
			disk.on = false;
			await again.click();
			await until(async () => (await design()).elements.length === (what === 'New' ? 0 : 3), what);
			await until(async () => (await page.locator('[role="dialog"]').count()) === 0, 'the windows to close');
			const order = what === 'New' ? 'new' : 'open';
			assert.deepEqual(asked, [order, 'save', order], 'nothing is thrown away');
		} finally {
			await close();
		}
	});

for (const [width, height] of [
	[800, 1000],
	[720, 450],
	[512, 384]
])
	test(`at ${width} px the bar says whether it is saved, and Stop stays where it is`, async (t) => {
		if (!reachable || !browser) return noServer(t, BASE);
		await project(`State of a very long name for a project ${width}`);
		const { page, close } = await start(browser, width, height);
		try {
			const disk = await fullDisk(page);
			disk.on = false;
			await go(page);
			const mark = page.locator('.topbar .state-mark');
			const seen = async (name: RegExp) => {
				assert.match((await mark.getAttribute('aria-label')) ?? '', name);
				const box = (await mark.boundingBox())!;
				assert.ok(box.width >= 16 && box.x >= 0 && box.x + box.width <= width, `at ${box.x}`);
			};
			await seen(/State of a very long name.*Saved/);
			const project = page.locator('.topbar .project-name');
			if (await project.isVisible()) {
				const box = (await project.boundingBox())!;
				assert.ok(box.width >= 60, `a name of ${box.width} px says nothing`);
			} else assert.ok(width < 800, 'at 800 px the name fits');
			const stop = (await page.locator('.topbar .stop').boundingBox())!;
			assert.ok(stop.x + stop.width <= width, `Stop ends at ${stop.x + stop.width}`);
			disk.on = true;
			await rect(60);
			await page.locator('.not-saved').waitFor({ timeout: 5000 });
			await seen(/Not saved/);
		} finally {
			await close();
		}
	});

test('New asks only when the latest change cannot be saved, and Cancel keeps the work', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('State three', 2);
	const { page, close } = await start(browser);
	try {
		await go(page);
		const asked: string[] = [];
		await page.route('**/api/project/new**', (route) => {
			asked.push(new URL(route.request().url()).search);
			if (route.request().url().includes('discard')) return route.continue();
			return route.fulfill({
				status: 409,
				headers: { 'X-OpenKerf-Error': 'project.notSaved' },
				json: { detail: 'The latest changes cannot be saved.' }
			});
		});
		const fresh = async () => {
			await page.locator('.project-button').click();
			await page.getByRole('menuitem', { name: 'New', exact: true }).click();
			await page.locator('[role="dialog"]').waitFor();
		};
		await fresh();
		await page.getByRole('button', { name: 'Cancel' }).click();
		assert.equal((await design()).elements.length, 2);
		await fresh();
		await page.getByRole('button', { name: 'Go on without saving' }).click();
		await until(async () => (await design()).elements.length === 0, 'the empty bed');
		assert.deepEqual(asked, ['', '', '?discard=1']);
	} finally {
		await close();
	}
});

test('without a token you see the name and the state, and the orders say why they are off', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await project('State four');
	const { page, close } = await start(browser);
	try {
		await page.route('**/api/capabilities', async (route) => {
			const response = await route.fetch();
			await route.fulfill({ response, json: { ...(await response.json()), auth_required: true } });
		});
		await go(page);
		assert.equal(await page.locator('.project-name').innerText(), 'State four');
		assert.equal(await said(page), 'Saved');
		assert.equal(await page.locator('.project-name').isDisabled(), true);
		await page.locator('.project-button').click();
		const save = page.getByRole('menuitem', { name: /^Save a copy/ });
		assert.equal(await save.isDisabled(), true);
		assert.ok(await save.getAttribute('title'));
	} finally {
		await close();
	}
});
