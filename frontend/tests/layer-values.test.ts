/**
 * What the edit area says about a layer is what that layer has.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/layer-values.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine.
 *
 * Every test here began as somebody making the panel say something untrue: a DPI that
 * stayed in the field when another layer came into it, a cursor that stayed behind and
 * typed 30077 mm/s, "tested" above numbers nobody burned, a line spacing left out of a
 * tested setting, an image lost by a press on another kind.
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
	anImage,
	choose,
	field,
	fresh,
	layerOf,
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

/** Two areas with the same DPI, lines and a cut, in burn order. */
async function four() {
	await fresh();
	const ids = [
		await addLayer({ type: 'raster', label: 'Photo', speed: 200, power_percent: 20 }),
		await addLayer({ type: 'raster', label: 'Logo', speed: 300, power_percent: 30 }),
		await addLayer({ type: 'engrave', label: 'Caption', speed: 250, power_percent: 22 }),
		await addLayer({ type: 'cut', label: 'Outline', speed: 12, power_percent: 65 })
	];
	const shapes: string[] = [];
	for (const [i, id] of ids.entries()) shapes.push(await shapeIn(id, 20 + 20 * i, 20));
	await onlyThese(ids);
	return { ids, shapes };
}

const unfold = async (page: Page) => {
	if (!(await page.locator('.layer-editor details[open]').count()))
		await page.locator('.layer-editor summary').click();
	await page.waitForSelector('.layer-editor details[open]');
};
async function put(page: Page, name: string, text: string) {
	await field(page, name).click();
	await page.keyboard.press('ControlOrMeta+a');
	await page.keyboard.press('Delete');
	await page.keyboard.type(text);
}
const inField = (page: Page) =>
	page.evaluate(() => document.activeElement instanceof HTMLInputElement);

// ── A number belongs to the layer it was typed for ────────────────────────────

test('a DPI left by pressing another row lands on the first layer and shows on it only', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[0]);
		await unfold(page);
		await put(page, 'dpi', '130');
		await choose(page, ids[1]);
		await until('130 dpi on the first', async () => (await layerOf(ids[0]))?.dpi === 130);
		assert.equal(await field(page, 'dpi').inputValue(), '500', 'the second layer shows it as well');
		// One step up is one step from this layer's own number.
		await page.getByRole('button', { name: 'Increase DPI' }).click();
		await until('510 dpi on the second', async () => (await layerOf(ids[1]))?.dpi === 510);
		assert.equal((await layerOf(ids[0]))?.dpi, 130);
	} finally {
		await close();
	}
});

test('a refused DPI goes back, and is nowhere to be seen on another layer', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[0]);
		await unfold(page);
		await put(page, 'dpi', '99999');
		await page.keyboard.press('Enter');
		await page.waitForFunction(
			() => (document.querySelector('.layer-editor [data-field="dpi"] input') as HTMLInputElement)?.value === '500',
			null,
			{ timeout: 4000 }
		);
		await choose(page, ids[1]);
		assert.equal(await field(page, 'dpi').inputValue(), '500');
		assert.equal((await layerOf(ids[0]))?.dpi, 500);
	} finally {
		await close();
	}
});

test('a DPI half typed is let go when its layer goes', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[0]);
		await unfold(page);
		await put(page, 'dpi', '120');
		await fetch(`${BASE}/api/design/operations/${ids[0]}`, { method: 'DELETE' });
		await row(page, ids[0]).waitFor({ state: 'detached', timeout: 15000 });
		await page.keyboard.press('Enter');
		await page.waitForTimeout(600);
		assert.deepEqual((await layers()).filter((op) => op.type === 'op raster').map((op) => op.dpi), [500]);
		assert.equal(await field(page, 'dpi').inputValue(), '500');
	} finally {
		await close();
	}
});

test('several quick steps count up from each other', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[0]);
		await unfold(page);
		const up = page.getByRole('button', { name: 'Increase DPI' });
		for (let i = 0; i < 4; i++) await up.click();
		await until('four steps', async () => (await layerOf(ids[0]))?.dpi === 540);
		await page.waitForTimeout(300);
		assert.equal(await field(page, 'dpi').inputValue(), '540');
	} finally {
		await close();
	}
});

test('in Dutch the overscan and the drop per pass read and take a decimal comma', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'nl', async (p) => {
		await p.route('**/api/design/capabilities', (route) =>
			route.fulfill({ json: { air_assist: false, z_step: true } })
		);
	});
	const sent: Record<string, unknown>[] = [];
	page.on('request', (r) => r.method() === 'PATCH' && sent.push(JSON.parse(r.postData() ?? '{}')));
	try {
		await choose(page, ids[0]);
		await unfold(page);
		assert.equal(await field(page, 'overscan').inputValue(), '0,5');
		await put(page, 'overscan', '2,5');
		await page.keyboard.press('Enter');
		await until('2.5 mm', async () => parseFloat((await layerOf(ids[0]))?.overscan ?? '') === 2.5);
		assert.equal(await field(page, 'overscan').inputValue(), '2,5');
		// The step understands its own notation.
		await field(page, 'overscan').press('ArrowUp');
		await until('3 mm', async () => parseFloat((await layerOf(ids[0]))?.overscan ?? '') === 3);
		// Zero is a value here: no overscan.
		await put(page, 'overscan', '0');
		await page.keyboard.press('Enter');
		await until('0 mm', async () => parseFloat((await layerOf(ids[0]))?.overscan ?? '') === 0);
		// And what is no number goes back.
		await put(page, 'overscan', 'veel');
		await page.keyboard.press('Enter');
		await page.waitForTimeout(200);
		assert.equal(await field(page, 'overscan').inputValue(), '0');

		sent.length = 0;
		await put(page, 'zstep', '-0,3');
		await page.keyboard.press('Enter');
		await page.waitForTimeout(600);
		assert.deepEqual(sent, [{ z_step_mm: -0.3 }]);
	} finally {
		await close();
	}
});

// ── The cursor does not stay behind ───────────────────────────────────────────

test('the cursor leaves the field when its layer goes, also with nothing typed', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await row(page, ids[2]).locator('[data-col="speed"]').click();
		await page.waitForFunction(() => (document.activeElement as HTMLElement)?.dataset.field === 'speed');
		await fetch(`${BASE}/api/design/operations/${ids[2]}`, { method: 'DELETE' });
		await row(page, ids[2]).waitFor({ state: 'detached', timeout: 15000 });
		await page.waitForTimeout(100);
		assert.equal(await inField(page), false, 'the cursor stands in the field of another layer');
		await page.keyboard.type('77');
		await page.keyboard.press('Enter');
		await page.waitForTimeout(600);
		assert.deepEqual((await layers()).map((op) => op.speed), [200, 300, 12]);
	} finally {
		await close();
	}
});

test('a change of kind that answers late does not pull another layer from under the cursor', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	await page.route('**/type', async (route) => {
		await new Promise((done) => setTimeout(done, 600));
		await route.continue();
	});
	try {
		await choose(page, ids[3]);
		await page.locator('.layer-editor').getByRole('radio', { name: 'Lines', exact: true }).click();
		await row(page, ids[2]).locator('[data-col="speed"]').click();
		await until('the other kind', async () => (await layers())[3]?.type === 'op engrave');
		await page.waitForTimeout(500);
		assert.equal(await field(page, 'label').inputValue(), 'Caption');
		await page.keyboard.press('ControlOrMeta+a');
		await page.keyboard.type('201');
		await page.keyboard.press('Enter');
		await until('the speed', async () => (await layerOf(ids[2]))?.speed === 201);
		assert.deepEqual((await layers()).map((op) => op.speed), [200, 300, 201, 12]);
	} finally {
		await close();
	}
});

// ── What the library knows, and what it does not ──────────────────────────────

/** A setting made the way the screen makes one: from a square of a board. */
async function measured(operation: string, rest: Record<string, unknown> = {}) {
	const material = await (
		await send('POST', '/api/library/materials', { name: `Values ${Date.now()}`, category: 'wood' })
	).json();
	const grid = await aGrid({ operation, material_id: material.id, thickness_mm: 3, ...rest });
	const { presets } = await (
		await send('POST', `/api/library/testgrids/${grid.id}/presets`, {
			cells: [{ row: grid.cells[0].row, column: grid.cells[0].column }]
		})
	).json();
	return {
		material: material.id as number,
		preset: presets[0] as { id: number; speed_mm_s: number; power_percent: number },
		async done() {
			await sheetMaterial(null, null);
			await fetch(`${BASE}/api/library/presets/${presets[0].id}`, { method: 'DELETE' });
			await fetch(`${BASE}/api/library/testgrids/${grid.id}`, { method: 'DELETE' });
			await fetch(`${BASE}/api/library/materials/${material.id}`, { method: 'DELETE' });
		}
	};
}
const known = async (page: Page) =>
	(await page.locator('.layer-editor .known').innerText({ timeout: 5000 })).replace(/\s+/g, ' ').trim();

test('a tested setting that was edited is called tested nowhere, and the Job tab warns', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { preset, material, done } = await measured('snijden');
	const { ids } = await four();
	// After the new project, which begins with a sheet of nothing in particular.
	await sheetMaterial(material, 3);
	const look = async () => {
		const { page, close } = await open(browser!, DESK, 'en');
		try {
			await choose(page, ids[3]);
			const line = await known(page);
			await page.locator('.layer-editor .known .link').click();
			await page.locator('.layer-editor .known .used').waitFor({ timeout: 5000 });
			await row(page, ids[3]).click({ button: 'right' });
			await page.getByRole('menuitem', { name: 'Choose material setting…' }).click();
			const badge = await page.locator('.preset .source').first().innerText({ timeout: 5000 });
			await page.goto(`${BASE}/?tab=job`, { waitUntil: 'domcontentloaded' });
			const cells = page.locator('.pf-layers tr', { hasText: 'Outline' }).locator('td');
			await cells.first().waitFor({ timeout: 10000 });
			const risk = (await page.locator('.help.warn').allInnerTexts()).join(' ');
			return { line, badge: badge.trim(), job: (await cells.last().innerText()).trim(), risk };
		} finally {
			await close();
		}
	};
	try {
		const before = await look();
		assert.match(before.line, /^Tested on this material: 8 mm\/s, 40%/);
		assert.equal(before.badge, 'Tested');
		assert.equal(before.job, 'tested');
		assert.match(before.risk, /3 layers have settings that are not tested/);

		await send('PATCH', `/api/library/presets/${preset.id}`, { speed_mm_s: 40 });
		const after = await look();
		assert.match(after.line, /^Your setting for this material: 40 mm\/s, 40%/);
		assert.equal(after.badge, 'Changed since the test');
		assert.equal(after.job, 'changed since the test');
		assert.match(after.risk, /4 layers have settings that are not tested/);
	} finally {
		await done();
	}
});

test('numbers that only look tested are not, and the Job tab warns', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { preset, material, done } = await measured('snijden');
	const { ids } = await four();
	/** What the Job tab says about one layer, and how many it warns about. */
	const job = async (layer: string) => {
		const { page, close } = await open(browser!, DESK, 'en', undefined, false, 'job');
		try {
			const cells = page.locator('.pf-layers tr', { hasText: layer }).locator('td');
			await cells.first().waitFor({ timeout: 10000 });
			const risk = (await page.locator('.help.warn').allInnerTexts()).join(' ');
			return [(await cells.last().innerText()).trim(), Number(risk.match(/(\d+) layers have settings that are not tested/)?.[1] ?? 0)];
		} finally {
			await close();
		}
	};
	try {
		// The same speed and power, typed by hand on a sheet of nothing in particular.
		await send('PATCH', `/api/design/operations/${ids[3]}`, { speed: preset.speed_mm_s, power_percent: preset.power_percent });
		assert.deepEqual(await job('Outline'), ['not tested', 4]);
		await sheetMaterial(material, 3);
		assert.deepEqual(await job('Outline'), ['tested', 3]);
		await sheetMaterial(material, 5);
		assert.deepEqual(await job('Outline'), ['not tested', 4]);
		// A cut setting, put on lines on purpose: those numbers were burned as a cut.
		await sheetMaterial(material, 3);
		await send('POST', `/api/library/presets/${preset.id}/apply`, { operation_id: ids[2] });
		assert.deepEqual(await job('Caption'), ['other kind of layer', 3]);
	} finally {
		await done();
	}
});

test('Use brings the line spacing along, and the line says so', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { material, done } = await measured('graveren-raster', {
		interval_min: 0.1,
		interval_max: 0.1,
		interval_steps: 1
	});
	const { ids } = await four();
	await sheetMaterial(material, 3);
	// The same speed and power, at the 500 dpi of a new layer: that is not what was tested.
	await send('PATCH', `/api/design/operations/${ids[1]}`, { speed: 8, power_percent: 40 });
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[1]);
		assert.equal(await known(page), 'Tested on this material: 8 mm/s, 40%, 254 dpi Use');
		await page.locator('.layer-editor .known .link').click();
		await page.locator('.layer-editor .known .used').waitFor({ timeout: 5000 });
		assert.equal((await layerOf(ids[1]))?.dpi, 254);
	} finally {
		await close();
		await done();
	}
});

// ── Moving the selection ──────────────────────────────────────────────────────

test('Put selection in layer moves it, in one step back', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids, shapes } = await four();
	await send('POST', '/api/design/assign', { ids: [shapes[3]], operation_id: ids[2] });
	const where = async () =>
		(await layers()).filter((op) => op.element_ids.includes(shapes[3])).map((op) => op.label);
	assert.deepEqual(await where(), ['Caption', 'Outline']);
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await row(page, ids[3]).click({ button: 'right' });
		await page.getByRole('menuitem', { name: /Select/ }).click();
		await choose(page, ids[1]);
		await page.locator('.layer-editor .put').click();
		await until('in one layer only', async () => (await where()).join() === 'Logo');
		await send('POST', '/api/design/undo');
		assert.deepEqual(await where(), ['Caption', 'Outline'], 'one step back');
	} finally {
		await close();
	}
});

test('a layer that will not take the selection leaves it where it is', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids, shapes } = await four();
	const dots = await addLayer({ type: 'dots', label: 'Marks', speed: 100, power_percent: 10 });
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await row(page, ids[3]).click({ button: 'right' });
		await page.getByRole('menuitem', { name: /Select/ }).click();
		await choose(page, dots);
		await page.locator('.layer-editor .put').click();
		await page.getByText(/takes only points/).first().waitFor({ timeout: 5000 });
		assert.deepEqual((await layerOf(ids[3]))?.element_ids, [shapes[3]]);
	} finally {
		await close();
	}
});

test('the Layer rows under the right mouse button still add', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids, shapes } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await bedMenu(page, 80, 20);
		await page.getByRole('menuitem', { name: 'Layer', exact: true }).hover();
		await page.getByRole('menuitem', { name: /Logo/ }).click();
		await until('in both', async () => {
			const held = (await layers()).filter((op) => op.element_ids.includes(shapes[3]));
			return held.map((op) => op.label).join() === 'Logo,Outline';
		});
	} finally {
		await close();
	}
});

// ── A kind that cannot hold what is in the layer ──────────────────────────────

test('a kind that would lose what the layer holds cannot be pressed, and says why', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	await fresh();
	assert.equal((await anImage()).status, 200);
	const picture = (await layers()).find((op) => op.type === 'op image')!;
	assert.ok(picture, 'the picture brought no layer');
	const cut = await addLayer({ type: 'cut', label: 'Outline', speed: 12, power_percent: 65 });
	await shapeIn(cut, 60, 60);
	const dots = await addLayer({ type: 'dots', label: 'Marks', speed: 100, power_percent: 10 });
	const point = await (
		await send('POST', '/api/design/elements', { type: 'point', x_mm: 90, y_mm: 90 })
	).json();
	await send('POST', '/api/design/single-layer', { ids: point.ids, operation_id: dots });
	const { page, close } = await open(browser, DESK, 'en');
	const kinds = async (id: string) => {
		await choose(page, id);
		return page.$$eval('.layer-editor [role="radio"]', (all) =>
			all.map((b) => ({ name: b.textContent!.trim(), off: (b as HTMLButtonElement).disabled, why: (b as HTMLElement).title }))
		);
	};
	const off = (all: { name: string; off: boolean }[]) => all.filter((k) => k.off).map((k) => k.name);
	try {
		const image = await kinds(picture.id);
		assert.deepEqual(off(image), ['Cut', 'Lines', 'Dots']);
		assert.match(image[0].why, /image/);
		const shape = await kinds(cut);
		assert.deepEqual(off(shape), ['Dots']);
		assert.match(shape[3].why, /point/);
		assert.deepEqual(off(await kinds(dots)), ['Cut', 'Lines', 'Area']);
		// The arrow keys step over what is off.
		await choose(page, cut);
		await page.locator('.layer-editor [role="radio"][aria-checked="true"]').focus();
		await page.keyboard.press('ArrowLeft');
		await until('an area', async () => (await layers()).some((op) => op.label === 'Outline' && op.type === 'op raster'));
	} finally {
		await close();
		await fresh();
	}
});

// ── What is typed does not wait, and is not finished by somebody else ─────────

test('a change is sent while the page is still waiting for the design', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		// From here on nobody answers: a read that hangs is not a reason to keep a number.
		// Before the row is chosen: that sends its colour, and with a request under way the
		// browser let every later read past this.
		let asked = 0;
		await page.route('**/api/design', () => void (asked += 1));
		await choose(page, ids[3]);
		await put(page, 'speed', '14');
		await page.keyboard.press('Enter');
		await until('14 mm/s', async () => (await layerOf(ids[3]))?.speed === 14);
		await until('a read that hangs', async () => asked > 0);
		await put(page, 'power', '55');
		await page.keyboard.press('Enter');
		await until('55%', async () => (await layerOf(ids[3]))?.power === 550);
		await put(page, 'label', 'Rim');
		await page.keyboard.press('Enter');
		await until('the name', async () => (await layerOf(ids[3]))?.label === 'Rim');
		await put(page, 'passes', '2');
		await page.keyboard.press('Enter');
		await until('two passes', async () => (await layerOf(ids[3]))?.passes === 2);
		assert.equal(await field(page, 'speed').inputValue(), '14', 'what was sent is what shows');
		// Another kind is a new layer to the server, and the next number is for that one.
		await page.locator('.kinds').getByRole('radio', { name: 'Lines' }).click();
		await until('lines', async () => (await layers())[3]?.type === 'op engrave');
		await put(page, 'speed', '21');
		await page.keyboard.press('Enter');
		await until('21 mm/s on the new one', async () => (await layers())[3]?.speed === 21);
	} finally {
		await close();
	}
});

test('a number half typed is let go when another layer comes into the edit area by itself', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids, shapes } = await four();
	// A shape in no layer: selecting it chooses nothing, until it gets one.
	await send('POST', '/api/design/unassign', { ids: [shapes[3]], operation_id: ids[3] });
	const { page, close } = await open(browser, DESK, 'en');
	const sent: string[] = [];
	page.on('request', (r) => r.method() === 'PATCH' && sent.push(r.postData() ?? ''));
	try {
		await choose(page, ids[0]);
		await bedMenu(page, 80, 20);
		await page.keyboard.press('Escape');
		await put(page, 'speed', '3');
		await send('POST', '/api/design/assign', { ids: [shapes[3]], operation_id: ids[3] });
		// Now the selection has a layer, and the edit area goes there by itself.
		await page.waitForSelector(`.row[data-layer="${ids[3]}"][aria-current="true"]`, { timeout: 5000 });
		await page.waitForTimeout(500);
		assert.deepEqual(sent, [], 'half a number was sent');
		assert.equal((await layerOf(ids[0]))?.speed, 200);
		assert.equal(await field(page, 'speed').inputValue(), '12');
	} finally {
		await close();
	}
});

test('a number typed and then a press on the bed is still finished', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	try {
		await choose(page, ids[0]);
		await put(page, 'speed', '150');
		await bedMenu(page, 80, 20);
		await until('150 mm/s', async () => (await layerOf(ids[0]))?.speed === 150);
	} finally {
		await close();
	}
});

test('a layer that arrives above the first one does not finish what is being typed', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const { ids } = await four();
	const { page, close } = await open(browser, DESK, 'en');
	const sent: string[] = [];
	page.on('request', (r) => r.method() === 'PATCH' && sent.push(r.postData() ?? ''));
	try {
		// Nobody chose a layer, so the panel shows the first.
		await put(page, 'speed', '3');
		const made = await addLayer({ type: 'raster', label: 'From elsewhere', speed: 90, power_percent: 9 });
		await send('POST', `/api/design/operations/${made}/move`, { index: 0 });
		await row(page, made).waitFor();
		await page.waitForFunction((id) => document.querySelector('[data-layer]')?.getAttribute('data-layer') === id, made);
		await page.waitForTimeout(800);
		assert.deepEqual(sent, [], 'half a number was sent');
		assert.equal((await layerOf(ids[0]))?.speed, 200);
	} finally {
		await close();
	}
});
