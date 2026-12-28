/**
 * Numbers have room: in the edit area, in the rows and in the table of the Job tab.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8092 node --test frontend/tests/layer-room.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing is pressed that reaches the machine.
 *
 * Measured before this file existed, at 1024 px: a field of 34 px for the 45 px of
 * "12,25", so the reader saw "12,2"; "100,5" and "30,5" 3 px apart; a Dutch Job table of
 * 338 px in a column of 291, with the source, the material and the buttons cut off.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';
import { BASE, addLayer, fresh, onlyThese, open, send, sheetMaterial, until } from './layers-live.ts';

const SIZES = [
	{ width: 1440, height: 900, touch: false },
	{ width: 1024, height: 768, touch: true },
	{ width: 720, height: 1000, touch: true }
];
const LANGUAGES = ['nl', 'en'] as const;

let reachable = false;
let browser: Browser | null = null;
let ids: string[] = [];

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	browser = await chromium.launch();
	await fresh();
	// Nobody named them, so each carries the longest name its kind has.
	const kinds = [
		{ type: 'raster', speed: 100.5, power_percent: 30.5 },
		{ type: 'engrave', speed: 1234.56, power_percent: 99.25 },
		{ type: 'dots', speed: 12.25, power_percent: 100 },
		{ type: 'cut', speed: 12.25, power_percent: 65 }
	];
	for (const [i, kind] of kinds.entries()) {
		const id = await addLayer(kind);
		const shape = await (
			await send('POST', '/api/design/elements', {
				type: kind.type === 'dots' ? 'point' : 'rect',
				x_mm: 20 + 20 * i,
				y_mm: 20,
				...(kind.type === 'dots' ? {} : { width_mm: 8, height_mm: 8 })
			})
		).json();
		await send('POST', '/api/design/single-layer', { ids: shape.ids, operation_id: id });
		ids.push(id);
	}
	await onlyThese(ids);
});

after(async () => {
	if (reachable) await sheetMaterial(null, null);
	await browser?.close();
});

/** On a small screen the panel lies closed beside the bed. */
async function shown(page: Page) {
	await page.evaluate(() =>
		document.querySelector<HTMLElement>('button[aria-expanded="false"]:has(.pill)')?.click()
	);
	await page.locator('.panel-scroll').waitFor({ state: 'visible', timeout: 5000 });
	await page.waitForTimeout(400);
}

/** How much room the text has in every field, and how much it needs. */
const fieldsOf = (page: Page) =>
	page.evaluate(() => {
		const ruler = document.createElement('span');
		ruler.style.cssText = 'position:absolute;visibility:hidden;white-space:pre';
		document.body.append(ruler);
		const all = [...document.querySelectorAll<HTMLInputElement>('.layer-editor input[type="text"]')]
			.filter((input) => input.dataset.field !== 'label')
			.map((input) => {
				const style = getComputedStyle(input);
				for (const one of ['fontFamily', 'fontSize', 'fontWeight', 'letterSpacing'] as const)
					ruler.style[one] = style[one];
				ruler.style.fontVariantNumeric = style.fontVariantNumeric;
				ruler.textContent = input.dataset.probe ?? input.value;
				const box = input.getBoundingClientRect();
				const left = box.left + parseFloat(style.borderLeftWidth) + parseFloat(style.paddingLeft);
				const inside = box.right - parseFloat(style.borderRightWidth) - parseFloat(style.paddingRight);
				const unit = input.parentElement!.querySelector('.suffix')?.getBoundingClientRect().left;
				return {
					field: input.dataset.field ?? input.closest('[data-field]')?.getAttribute('data-field'),
					room: Math.min(inside, unit ?? Infinity) - left,
					needs: ruler.getBoundingClientRect().width,
					text: ruler.textContent
				};
			});
		ruler.remove();
		return all;
	});

for (const size of SIZES)
	for (const language of LANGUAGES) {
		const at = `at ${size.width} px in ${language}`;
		const start = async (tab = 'layers') => {
			const opened = await open(browser!, size, language, undefined, size.touch, tab);
			await shown(opened.page);
			return opened;
		};

		test(`four digits and two decimals can be read in every field ${at}`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			const { page, close } = await start();
			try {
				// An area, because that kind has the most fields.
				await page.locator(`[data-layer="${ids[0]}"] [data-col="name"]`).click();
				await page.locator('.layer-editor summary').click();
				await page.waitForSelector('.layer-editor details[open]');
				// The longest number each field takes: a power stops at 100, passes are whole.
				const longest: Record<string, string> = { power: '99.25', passes: '1234' };
				await page.evaluate(
					([longest, comma]) => {
						for (const input of document.querySelectorAll<HTMLInputElement>('.layer-editor input[type="text"]')) {
							const text = longest[input.dataset.field ?? ''] ?? '1234.56';
							input.dataset.probe = comma ? text.replace('.', ',') : text;
						}
					},
					[longest, language === 'nl'] as const
				);
				const fields = await fieldsOf(page);
				assert.ok(fields.length >= 5, 'the DPI and the overscan are there too');
				for (const one of fields)
					assert.ok(
						one.room >= one.needs,
						`"${one.text}" needs ${one.needs.toFixed(0)} px in ${one.field} and has ${one.room.toFixed(0)}`
					);
			} finally {
				await close();
			}
		});

		test(`the numbers of a row stand apart ${at}`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			const { page, close } = await start();
			try {
				const rows = await page.evaluate(() =>
					[...document.querySelectorAll('[data-layer]')].map((row) => {
						const text = (node: Element) => {
							const range = document.createRange();
							range.selectNodeContents(node);
							return range.getBoundingClientRect();
						};
						return {
							name: row.querySelector('[data-col="name"]')!.getBoundingClientRect().right,
							numbers: [...row.querySelectorAll('.num')].map((n) => ({
								said: n.textContent,
								left: text(n).left,
								right: text(n).right
							}))
						};
					})
				);
				assert.equal(rows.length, 4);
				for (const row of rows) {
					let before = { said: 'the name', right: row.name - 6 };
					for (const n of row.numbers) {
						const gap = n.left - before.right;
						assert.ok(gap >= 6, `${gap.toFixed(1)} px between ${before.said} and ${n.said}`);
						before = { said: n.said!, right: n.right };
					}
				}
				const list = await page.evaluate(() => {
					const list = document.querySelector('.layers .list')!;
					return list.scrollWidth - list.clientWidth;
				});
				assert.equal(list, 0, 'the list scrolls sideways');
			} finally {
				await close();
			}
		});

		if (size.touch)
			test(`the number and Use are a finger wide and high ${at}`, async (t) => {
				if (!reachable || !browser) return noServer(t, BASE);
				const material = (await (await fetch(`${BASE}/api/library/materials`)).json())[0]
					?? (await (await send('POST', '/api/library/materials', { name: 'Poplar' })).json());
				const machine = await (await fetch(`${BASE}/api/library/active-machine`)).json();
				const setting = await (
					await send('POST', '/api/library/presets', {
						material_id: material.id,
						machine_id: machine.id,
						thickness_mm: 3,
						operation: 'graveren-raster',
						speed_mm_s: 200,
						power_percent: 20,
						interval_mm: 0.1
					})
				).json();
				await sheetMaterial(material.id, 3);
				const { page, close } = await start();
				try {
					await page.locator(`[data-layer="${ids[0]}"] [data-col="name"]`).click();
					await page.waitForSelector('.layer-editor .known .link');
					// What a finger can hit: the places where nothing else lies on top.
					const free = await page.evaluate(() => {
						const area = document.querySelector('.layer-editor')!;
						return ['.chipbutton', '.known .link'].map((selector) => {
							const node = area.querySelector(selector)!;
							// On the smallest screens the status bar lies over a strip of the page:
							// scrolled clear of it, wherever that is.
							const tries = (['start', 'center', 'end'] as const).map((block) => {
								node.scrollIntoView({ block });
								const box = node.getBoundingClientRect();
								const hits = (x: number, y: number) => node.contains(document.elementFromPoint(x, y));
								const [cx, cy] = [box.x + box.width / 2, box.y + box.height / 2];
								let wide = 0;
								let high = 0;
								for (let x = box.x - 20.5; x < box.right + 20; x++) wide += +hits(x, cy);
								for (let y = box.y - 20.5; y < box.bottom + 20; y++) high += +hits(cx, y);
								return { selector, wide, high };
							});
							return tries.sort((a, b) => b.wide * b.high - a.wide * a.high)[0];
						});
					});
					for (const one of free)
						assert.ok(one.wide >= 44 && one.high >= 44, `${one.selector} is ${one.wide} x ${one.high} px`);
				} finally {
					await close();
					await fetch(`${BASE}/api/library/presets/${setting.id}`, { method: 'DELETE' });
					await sheetMaterial(null, null);
				}
			});

		test(`the Job table stays inside its column, in the reader's notation ${at}`, async (t) => {
			if (!reachable || !browser) return noServer(t, BASE);
			const { page, close } = await start('job');
			try {
				await until('four rows in the table', async () => (await page.locator('.pf-layers tbody tr').count()) === 4);
				const seen = await page.evaluate(() => {
					const panel = document.querySelector('.panel-scroll')!;
					const edge = panel.getBoundingClientRect().left + panel.clientWidth;
					return {
						over: panel.scrollWidth - panel.clientWidth,
						cut: [...panel.querySelectorAll('.pf-layers td, .pf-layers th')]
							.filter((cell) => {
								const range = document.createRange();
								range.selectNodeContents(cell);
								return !cell.classList.contains('pf-name') && range.getBoundingClientRect().right > edge;
							})
							.map((cell) => cell.textContent),
						names: [...panel.querySelectorAll<HTMLElement>('.pf-name')]
							.filter((cell) => cell.scrollWidth > cell.clientWidth)
							.map((cell) => cell.textContent!.trim()),
						numbers: [...panel.querySelectorAll('.pf-layers td.mono')].map((cell) => cell.textContent)
					};
				});
				assert.equal(seen.over, 0, 'the Job tab scrolls sideways');
				assert.deepEqual(seen.cut, []);
				assert.deepEqual(seen.names, [], 'a name nobody typed is cut short');
				const wrong = language === 'nl' ? /\d\.\d/ : /\d,\d/;
				assert.ok(seen.numbers.includes(language === 'nl' ? '100,5' : '100.5'), seen.numbers.join(' '));
				assert.deepEqual(seen.numbers.filter((n) => wrong.test(n ?? '')), []);
			} finally {
				await close();
			}
		});
	}
