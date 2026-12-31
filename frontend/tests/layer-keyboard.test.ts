/**
 * The Layers tab without a mouse and without a screen.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/layer-keyboard.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine.
 *
 * A button that does its work and disappears takes the focus with it, and then the next
 * Tab starts at the top of the page. Seven actions of this tab did that. The first test
 * walks every action there is and asks after each one where the focus is.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import {
	BASE,
	aGrid,
	bedMenu,
	addLayer,
	fresh,
	layers,
	onlyThese,
	open,
	row,
	send,
	shapeIn,
	sheetMaterial,
	until
} from './layers-live.ts';

const DESK = { width: 1440, height: 900 };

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
	if (reachable) await sheetMaterial(null, null);
	await browser?.close();
});

/** A cut before the engravings, and an empty layer at the end. */
async function wrongOrder() {
	await fresh();
	const ids = [
		await addLayer({ type: 'cut', label: 'Outline', speed: 12, power_percent: 65 }),
		await addLayer({ type: 'raster', label: 'Logo', speed: 300, power_percent: 30 }),
		await addLayer({ type: 'engrave', label: 'Caption', speed: 250, power_percent: 22 }),
		await addLayer({ type: 'cut', label: 'Spare', speed: 10, power_percent: 60 })
	];
	for (const [i, id] of ids.slice(0, 3).entries()) await shapeIn(id, 20 + 20 * i, 20);
	await onlyThese(ids);
	return ids;
}

/** Where the focus is, in the words of the three places it may be. */
const at = (page: Page) =>
	page.evaluate(() => {
		const a = document.activeElement as HTMLElement | null;
		if (!a || a === document.body) return 'nowhere';
		const line = a.closest('[data-layer]');
		if (line)
			return line.getAttribute('aria-current') === 'true'
				? `the chosen row, ${a.dataset.col}`
				: `another row, ${a.dataset.col}`;
		if (a.closest('.menu')) return 'the menu';
		return a.getAttribute('aria-label') || a.dataset.field || a.textContent!.trim();
	});

const enter = async (page: Page, selector: string) => {
	await page.locator(selector).first().focus();
	await page.keyboard.press('Enter');
};
/** Opens a menu from its button and chooses a row of it, all by keyboard. */
async function pick(page: Page, opener: string, item: RegExp) {
	await enter(page, opener);
	await page.locator('.menu').waitFor();
	for (let i = 0; i < 12; i++) {
		const here = await page.evaluate(() => document.querySelector('.menu .row.here')?.textContent ?? '');
		if (item.test(here)) break;
		await page.keyboard.press('ArrowDown');
	}
	await page.keyboard.press('Enter');
}

test('after every action the focus is on the row, on what opened it, or on Add layer', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const material = await (
		await send('POST', '/api/library/materials', { name: `Keyboard ${Date.now()}`, category: 'wood' })
	).json();
	const machine = await (await fetch(`${BASE}/api/library/active-machine`)).json();
	const preset = await (
		await send('POST', '/api/library/presets', {
			material_id: material.id,
			machine_id: machine.id,
			operation: 'snijden',
			thickness_mm: 3,
			speed_mm_s: 14,
			power_percent: 60
		})
	).json();
	const ids = await wrongOrder();
	await sheetMaterial(material.id, 3);
	const grid = await aGrid();
	const { page, close } = await open(browser, DESK, 'en');
	const NAME = 'the chosen row, name';
	const LIST = 'Actions for all layers';
	const walked: string[] = [];
	const step = async (what: string, act: () => Promise<unknown>, done: () => Promise<boolean>, where: RegExp) => {
		await act();
		await until(what, done);
		await page.waitForTimeout(350);
		const now = await at(page);
		walked.push(`${what}: ${now}`);
		assert.match(now, where, `after ${what} the focus is on: ${now}\n${walked.join('\n')}`);
	};
	const order = async () => (await layers()).filter((op) => ids.includes(op.id)).map((op) => op.label);
	const gone = (selector: string) => async () => (await page.locator(selector).count()) === 0;
	const place = async () => (await layers()).filter((op) => !op.grid).findIndex((op) => op.id === ids[0]);
	let from = 0;
	const row0 = `[data-layer="${ids[0]}"] [data-col="name"]`;
	try {
		await enter(page, row0);
		await step('Use', () => enter(page, '.known .link'), gone('.known .link'), new RegExp(NAME));
		await step(
			'Sort by burn order, above the list',
			() => enter(page, '.order .link'),
			async () => (await order())[0] === 'Logo',
			new RegExp(NAME)
		);
		from = await place();
		await step(
			'Burn earlier from the row',
			async () => {
				await page.locator(row0).focus();
				await page.locator(row0).dispatchEvent('contextmenu', { clientX: 0, clientY: 0, bubbles: true });
				await page.locator('.menu').waitFor();
				for (let i = 0; i < 12; i++) {
					if (/Burn earlier/.test((await page.locator('.menu .row.here').textContent().catch(() => '')) ?? '')) break;
					await page.keyboard.press('ArrowDown');
				}
				await page.keyboard.press('Enter');
			},
			async () => (await place()) === from - 1,
			/the chosen row/
		);
		await step(
			'Burn later from the edit area',
			() => pick(page, '.layer-editor .more', /Burn later/),
			async () => (await place()) === from,
			/the chosen row|More for/
		);
		await step(
			'Burn this layer from the row',
			async () => {
				await page.locator(row0).focus();
				await page.locator(row0).dispatchEvent('contextmenu', { clientX: 0, clientY: 0, bubbles: true });
				await page.locator('.menu').waitFor();
				for (let i = 0; i < 12; i++) {
					if (/Burn this layer/.test((await page.locator('.menu .row.here').textContent().catch(() => '')) ?? '')) break;
					await page.keyboard.press('ArrowDown');
				}
				await page.keyboard.press('Enter');
			},
			async () => (await layers()).find((op) => op.id === ids[0])?.output === false,
			/the chosen row/
		);
		await step(
			'Remove empty layers',
			() => pick(page, '.list .more', /Remove (1 )?empty|Remove \d+ empty/),
			async () => !(await order()).includes('Spare'),
			new RegExp(LIST)
		);
		await step(
			'Cancel the removal of one',
			async () => {
				await pick(page, '.layer-editor .more', /Remove layer/);
				await page.locator('.ask').waitFor();
				await page.keyboard.press('Escape');
			},
			gone('.ask'),
			/More for|the chosen row/
		);
		await step(
			'Remove one',
			async () => {
				await pick(page, '.layer-editor .more', /Remove layer/);
				await page.locator('.ask').waitFor();
				await enter(page, '.ask .only .danger, .ask .drop');
			},
			async () => (await order()).length === 2,
			/More for|the chosen row/
		);
		await step(
			'Add a layer',
			() => pick(page, '.under .add', /Cut/),
			async () => (await order()).length === 3,
			new RegExp(NAME)
		);
		await step(
			'Remove the grid',
			async () => {
				await enter(page, '.gridrow [data-col="name"]');
				await enter(page, '.cells .danger');
			},
			gone('.gridrow'),
			new RegExp(NAME)
		);
		await step(
			'Remove all, thought better of',
			async () => {
				await pick(page, '.list .more', /Remove all/);
				await page.locator('.ask').waitFor();
				await page.keyboard.press('Escape');
			},
			gone('.ask'),
			new RegExp(LIST)
		);
		await step(
			'Remove all',
			async () => {
				await pick(page, '.list .more', /Remove all/);
				await enter(page, '.ask .drop');
			},
			gone('[data-layer]'),
			/Add layer/
		);
	} finally {
		await close();
		await sheetMaterial(null, null);
		await fetch(`${BASE}/api/library/presets/${preset.id}`, { method: 'DELETE' });
		await fetch(`${BASE}/api/library/materials/${material.id}`, { method: 'DELETE' });
		await fetch(`${BASE}/api/library/testgrids/${grid.id}`, { method: 'DELETE' });
	}
});

test('a new layer gets the focus, also when the design was just being read', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const ids = await wrongOrder();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		// The server's own signal starts a read that is still under way when the panel asks
		// for one. That second call used to come back at once, with the design from before.
		await page.route('**/api/design', async (route) => {
			const answer = await route.fetch();
			await new Promise((done) => setTimeout(done, 400));
			await route.fulfill({ response: answer });
		});
		await pick(page, '.under .add', /Cut/);
		await until('the layer', async () => (await layers()).length === ids.length + 1);
		await page.waitForFunction((n) => document.querySelectorAll('[data-layer]').length === n, ids.length + 1);
		await page.waitForTimeout(600);
		assert.equal(await at(page), 'the chosen row, name');
	} finally {
		await close();
	}
});

test('Enter on the row that is already chosen goes to its speed', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const ids = await wrongOrder();
	const { page, close } = await open(browser, DESK, 'en');
	const name = page.locator(`[data-layer="${ids[1]}"] [data-col="name"]`);
	try {
		await name.focus();
		await page.keyboard.press('Enter');
		await page.waitForSelector(`[data-layer="${ids[1]}"][aria-current="true"]`);
		assert.equal(await at(page), 'the chosen row, name', 'the first Enter only chooses');
		await page.keyboard.press('Enter');
		await page.waitForTimeout(150);
		assert.equal(await at(page), 'Speed of Logo in mm per second');
		await page.keyboard.type('310');
		await page.keyboard.press('Enter');
		await until('the speed', async () => (await layers()).find((op) => op.id === ids[1])?.speed === 310);
		// A press with the mouse chooses and does not jump away from the list.
		await name.click();
		await page.waitForTimeout(150);
		assert.equal(await at(page), 'the chosen row, name');
	} finally {
		await close();
	}
});

test('a menu has a name, and the focus is on the row you are at', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await wrongOrder();
	const { page, close } = await open(browser, DESK, 'en');
	const here = () =>
		page.evaluate(() => {
			const a = document.activeElement as HTMLElement;
			const style = getComputedStyle(a);
			return {
				role: a.getAttribute('role'),
				text: a.textContent!.trim(),
				ring: style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) >= 2,
				named: a.closest('[role="menu"]')?.getAttribute('aria-label')
			};
		});
	try {
		await page.locator('[data-col="name"]', { hasText: 'Outline' }).click();
		await page.locator('.layer-editor .more').focus();
		await page.keyboard.press('Enter');
		await page.locator('.menu').waitFor();
		await page.keyboard.press('Home');
		const first = await here();
		assert.equal(first.role, 'menuitem');
		assert.ok(first.ring, 'no ring around the row');
		assert.match(first.named ?? '', /Outline/);
		await page.keyboard.press('ArrowDown');
		await page.keyboard.press('ArrowDown');
		assert.notEqual((await here()).text, first.text);
		await page.keyboard.press('End');
		assert.match((await here()).text, /Remove layer/);
		await page.keyboard.press('Escape');
		assert.equal(await at(page), 'More for Outline');
		// Every menu on this tab has one.
		for (const opener of ['.list .more', '.under .add']) {
			await page.locator(opener).focus();
			await page.keyboard.press('Enter');
			assert.ok((await page.locator('.menu').getAttribute('aria-label'))?.trim(), `${opener}: a menu without a name`);
			await page.keyboard.press('Escape');
		}
	} finally {
		await close();
	}
});

test('a submenu can be walked with the arrows', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await wrongOrder();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await bedMenu(page, 40, 20);
		for (let i = 0; i < 30; i++) {
			if (await page.evaluate(() => document.activeElement?.getAttribute('aria-haspopup') === 'menu')) break;
			await page.keyboard.press('ArrowDown');
		}
		await page.keyboard.press('ArrowRight');
		await page.waitForTimeout(100);
		assert.ok(
			await page.evaluate(() => !!document.activeElement?.closest('.submenu')),
			'the arrow did not go into the submenu'
		);
		await page.keyboard.press('ArrowLeft');
		await page.waitForTimeout(100);
		assert.equal(await page.locator('.submenu').count(), 0);
		assert.ok(await page.evaluate(() => !!document.activeElement?.closest('.menu')));
	} finally {
		await close();
	}
});

test('what a screen reader hears: the question, the cells, the move and the order', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const ids = await wrongOrder();
	const grid = await aGrid();
	// The board brings a layer for its captions, behind the cut.
	await send('POST', `/api/design/operations/sort`);
	const { page, close } = await open(browser, DESK, 'en');
	const said = page.locator('.layers [role="status"]');
	/** Counted from one, the way the row does. */
	const placeOf = async (id: string) => (await layers()).filter((op) => !op.grid).findIndex((op) => op.id === id) + 1;
	const labels = async () =>
		(await layers()).filter((op) => ids.includes(op.id) && op.element_ids.length).map((op) => op.label);
	try {
		assert.equal(await said.count(), 1, 'one status line');
		assert.equal((await said.textContent())?.trim(), '', 'nothing to say yet');
		const start = await labels();
		assert.equal(start.at(-1), 'Outline', start.join());
		// Up past the engravings: every time the new place, and the first time this order
		// cuts before it engraves, that too.
		await page.locator(`[data-layer="${ids[0]}"] [data-col="chip"]`).focus();
		assert.equal(await page.locator('.order').count(), 0, 'in burn order to begin with');
		let warned = false;
		for (let n = await placeOf(ids[0]); n > 1 && !warned; n--) {
			await page.keyboard.press('ArrowUp');

			await page.waitForFunction(
				(place) => document.querySelector('.layers [role="status"]')?.textContent?.startsWith(place),
				`Outline is now number ${n - 1} of `,
				{ timeout: 5000 }
			);
			warned = (await page.locator('.order').count()) > 0;
			const words = (await said.textContent()) ?? '';
			assert.equal(/ Cutting comes before engraving\.$/.test(words), warned, words);
		}
		assert.ok(warned, 'the cut never came before an engraving');

		// The question hangs on the button that has the focus.
		await page.locator(`[data-layer="${ids[0]}"] [data-col="name"]`).click();
		await pick(page, '.layer-editor .more', /Remove layer/);
		await page.locator('.ask').waitFor();
		await page.waitForTimeout(100);
		const described = await page.evaluate(() => {
			const id = document.activeElement?.getAttribute('aria-describedby');
			return id ? document.getElementById(id)?.textContent?.trim() : null;
		});
		assert.match(described ?? '', /Outline/);
		await page.keyboard.press('Escape');

		// No pressed state on a button whose words already say which way it goes.
		await row(page, ids[0]).click({ button: 'right' });
		await page.getByRole('menuitem', { name: /Select/ }).click();
		assert.equal(await page.locator('.layer-editor .put').getAttribute('aria-pressed'), null);

		// The colours open on the one the layer has.
		await page.locator('.chipbutton').focus();
		await page.keyboard.press('Enter');
		await page.waitForTimeout(100);
		assert.equal(await page.evaluate(() => document.activeElement?.getAttribute('aria-pressed')), 'true');
		await page.keyboard.press('Escape');
		assert.equal(await at(page), 'Colour of layer Outline');

		await page.locator('.gridrow [data-col="name"]').click();
		const cells = await page.$$eval('.cellgrid input', (all) => all.map((c) => c.getAttribute('aria-label')));
		assert.equal(new Set(cells).size, 4);
		assert.equal(cells[0], 'Row 1, column 1: 8 mm/s, 40%');
	} finally {
		await close();
		await fetch(`${BASE}/api/library/testgrids/${grid.id}`, { method: 'DELETE' });
		await fresh();
	}
});
