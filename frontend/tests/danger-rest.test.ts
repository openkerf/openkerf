/**
 * The answer that destroys does not look like the way out.
 *
 * Running against a live server:
 *   OK_BASE=http://127.0.0.1:8126 node --test frontend/tests/danger-rest.test.ts
 *
 * Skips itself without a reachable server (`OK_REQUIRE_SERVER=1` turns that into a
 * failure). Nothing here reaches the machine: two questions are opened and both are
 * answered with the way out.
 *
 * Why it exists. `.btn.danger` had a hover state and a disabled state in `tokens.css`
 * and no rest state, so a button that erases looked exactly like the button beside it
 * that changes nothing. Measured at 1440 on the build of that time, in the question
 * about unsaved changes: *Discard* `color rgb(27,31,36)`, `background rgb(255,255,255)`,
 * `border rgb(214,218,222)` — the same three values as the *Cancel* beside it; the
 * Projects delete question the same. Meanwhile the top bar's Stop, the same
 * class, was solid red and the library's Remove was red ink on a red tint: three
 * drawings for one class, and the invisible one stood in the two questions a user meets
 * most.
 *
 * What is measured: in both windows where projects ask something, the destroying answer differs from the way
 * out beside it in letter and in border, its letter is the app's danger colour, and that
 * letter is at least 4.5:1 against everything painted
 * behind it — because colour is the whole of the difference, it has to be readable.
 */
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { chromium, type Browser, type Page } from 'playwright';
import { noServer } from './no-server.ts';

const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8184';

let reachable = false;
let browser: Browser | null = null;

const post = (path: string, body?: unknown) =>
	fetch(`${BASE}${path}`, {
		method: 'POST',
		headers: { 'content-type': 'application/json' },
		body: JSON.stringify(body ?? {})
	});

/** A project on disk to ask the delete question about. */
const PROJECT = 'Danger rest';

async function aDesign() {
	await post('/api/project/new');
	await post('/api/design/elements', {
		type: 'rect',
		x_mm: 20,
		y_mm: 20,
		width_mm: 30,
		height_mm: 30
	});
	await post(`/api/projects/${encodeURIComponent(PROJECT)}`);
}

type Paint = {
	label: string;
	color: string;
	background: string;
	border: string;
	/** The letter against the colour actually painted behind it, composited up the tree. */
	contrast: number;
};

/** What the buttons of one row are painted, at rest, and what their letter is worth on it. */
const paintRow = (selector: string): Paint[] => {
	const row = document.querySelector(selector);
	if (!row) return [];
	const channels = (value: string): number[] => {
		const n = (value.match(/[\d.]+/g) ?? []).map(Number);
		// `color(srgb r g b / a)`, which is what color-mix() resolves to, is 0..1 per channel.
		if (value.startsWith('color(')) return [n[0] * 255, n[1] * 255, n[2] * 255, n.length > 3 ? n[3] : 1];
		return n;
	};
	const luminance = (c: number[]): number => {
		const f = c.slice(0, 3).map((v) => {
			const s = v / 255;
			return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
		});
		return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2];
	};
	const ratio = (a: number[], b: number[]): number => {
		const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
		return (hi + 0.05) / (lo + 0.05);
	};
	/** Everything painted behind this node, from the page down to the node itself. */
	const behind = (node: Element): number[] => {
		const chain: number[][] = [];
		for (let el: Element | null = node; el; el = el.parentElement)
			chain.push(channels(getComputedStyle(el).backgroundColor));
		let base = [255, 255, 255];
		for (let i = chain.length - 1; i >= 0; i--) {
			const c = chain[i];
			if (!c.length) continue;
			const a = c.length > 3 ? c[3] : 1;
			base = [0, 1, 2].map((k) => c[k] * a + base[k] * (1 - a));
		}
		return base;
	};
	return [...row.querySelectorAll('button')].map((node) => {
		const s = getComputedStyle(node);
		return {
			label: (node.textContent ?? '').trim().replace(/\s+/g, ' '),
			color: s.color,
			background: s.backgroundColor,
			border: s.borderTopColor,
			contrast: Math.round(ratio(channels(s.color), behind(node)) * 100) / 100
		};
	});
};

/** The app's danger colour, as the page resolves it. */
const dangerInk = (): string => {
	const probe = document.createElement('span');
	probe.style.color = 'var(--danger)';
	document.body.append(probe);
	const answer = getComputedStyle(probe).color;
	probe.remove();
	return answer;
};

/** Held against one question: the two answers are not the same drawing. */
function apart(paints: Paint[], danger: string, where: string) {
	const wayOut = paints.find((p) => /^Cancel/.test(p.label));
	const destroys = paints.find((p) => /^(Go on without saving|Delete)/.test(p.label));
	assert.ok(wayOut, `${where}: no way out in the row (${paints.map((p) => p.label).join(' | ')})`);
	assert.ok(destroys, `${where}: no destroying answer in the row`);
	assert.notEqual(destroys.color, wayOut.color, `${where}: the letter is the way out's letter`);
	assert.notEqual(destroys.border, wayOut.border, `${where}: the border is the way out's border`);
	assert.equal(destroys.color, danger, `${where}: the letter is not the danger colour`);
	// The two signals are colour, so the red has to be readable where it stands: AA for
	// normal text. Measured, the drawing gives 5.32; a fill behind it would cost 0.61.
	assert.ok(
		destroys.contrast >= 4.5,
		`${where}: the letter is ${destroys.contrast}:1 on what is painted behind it, under 4.5`
	);
}

async function fresh(): Promise<Page> {
	const context = await browser!.newContext({
		viewport: { width: 1440, height: 900 },
		colorScheme: 'light'
	});
	return context.newPage();
}

async function loaded(page: Page) {
	await page.goto(`${BASE}/?tab=layers`, { waitUntil: 'domcontentloaded' });
	await page.waitForSelector('.panel', { timeout: 20000 });
	await page.waitForFunction(() => document.fonts?.status === 'loaded', null, { timeout: 20000 });
	await page.waitForTimeout(3000);
}

before(async () => {
	reachable = await fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);
	if (!reachable) return;
	browser = await chromium.launch();
	await aDesign();
});

after(async () => {
	await browser?.close();
	if (reachable)
		await fetch(`${BASE}/api/projects/${encodeURIComponent(PROJECT)}`, { method: 'DELETE' }).catch(
				() => {}
			);
});

test('Going on without the changes is not Cancel, when saving fails', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const page = await fresh();
	try {
		// The answer the API gives when the disk is full (`test_keeper.py` has the real one).
		await page.route('**/api/project/new', (route) =>
			route.fulfill({
				status: 409,
				headers: { 'X-OpenKerf-Error': 'project.notSaved' },
				json: { detail: 'The latest changes cannot be saved.' }
			})
		);
		await loaded(page);
		await page.locator('.project-button').click({ timeout: 10000 });
		await page.getByRole('menuitem', { name: 'New', exact: true }).click({ timeout: 10000 });
		await page.waitForSelector('[role=dialog] .ask-actions', { timeout: 10000 });
		const paints = await page.evaluate(paintRow, '[role=dialog] .ask-actions');
		apart(paints, await page.evaluate(dangerInk), 'the question when saving fails');
		// Nothing is thrown away: the question is left the way it was found.
		await page.keyboard.press('Escape');
	} finally {
		await page.context().close();
	}
});

test('Delete is not Cancel in the Open window', async (t) => {
	if (!reachable || !browser) return noServer(t, BASE);
	const page = await fresh();
	try {
		await loaded(page);
		await page.keyboard.press('ControlOrMeta+o');
		await page.locator(`[role=dialog] .project:has-text("${PROJECT}") .more`).first().click({ timeout: 10000 });
		await page.getByRole('menuitem', { name: 'Delete' }).click({ timeout: 10000 });
		await page.waitForSelector('[role=dialog] .ask-actions', { timeout: 10000 });
		const paints = await page.evaluate(paintRow, '[role=dialog] .ask-actions');
		apart(paints, await page.evaluate(dangerInk), 'the Open window');
		// The project stays: the question is answered with the way out.
		await page.getByRole('button', { name: /^Cancel$/ }).first().click();
	} finally {
		await page.context().close();
	}
});
