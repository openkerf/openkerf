/**
 * What the two tests of the Layers tab have in common: a design of exactly the layers
 * the test names, on the server under `OK_BASE`, and a page that shows them.
 */
import type { Browser, Page } from 'playwright';

export const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8092';

export const send = (method: string, path: string, body?: unknown) =>
	fetch(`${BASE}${path}`, {
		method,
		headers: { 'content-type': 'application/json' },
		body: JSON.stringify(body ?? {})
	});

/** One shape, in exactly this layer: the engine files a new one by its colour first. */
export async function shapeIn(layer: string, x: number, y: number) {
	const made = await (
		await send('POST', '/api/design/elements', { type: 'rect', x_mm: x, y_mm: y, width_mm: 8, height_mm: 8 })
	).json();
	const id = made.ids[0];
	const design = await (await fetch(`${BASE}/api/design`)).json();
	for (const op of design.operations)
		if (op.element_ids.includes(id))
			await send('POST', '/api/design/unassign', { ids: [id], operation_id: op.id });
	await send('POST', '/api/design/assign', { ids: [id], operation_id: layer });
	return id as string;
}

export async function addLayer(layer: Record<string, unknown>, rest: Record<string, unknown> = {}) {
	const made = await (await send('POST', '/api/design/operations', layer)).json();
	if (Object.keys(rest).length) await send('PATCH', `/api/design/operations/${made.id}`, rest);
	return made.id as string;
}

export async function fresh() {
	await fetch(`${BASE}/api/design/autosave`, { method: 'DELETE' }).catch(() => {});
	await send('POST', '/api/project/new');
	await fetch(`${BASE}/api/design/operations`, { method: 'DELETE' });
}

/** The engine makes a layer for a new shape's colour; what is not ours goes again. */
export async function onlyThese(ids: string[]) {
	const design = await (await fetch(`${BASE}/api/design`)).json();
	for (const op of design.operations)
		if (!ids.includes(op.id)) await fetch(`${BASE}/api/design/operations/${op.id}`, { method: 'DELETE' });
	await fetch(`${BASE}/api/design/autosave`, { method: 'DELETE' }).catch(() => {});
}

export async function open(
	browser: Browser,
	size: { width: number; height: number },
	language: string,
	setup?: (page: Page) => Promise<void>,
	/** A finger instead of a mouse. */
	touch = false,
	tab = 'layers'
) {
	const context = await browser.newContext({
		viewport: { width: size.width, height: size.height },
		hasTouch: touch
	});
	await context.addInitScript((l) => localStorage.setItem('openkerf.language', l), language);
	const page = await context.newPage();
	await setup?.(page);
	await page.goto(`${BASE}/?tab=${tab}`, { waitUntil: 'domcontentloaded' });
	// Under 850 px the panel is there and closed.
	await page.waitForSelector(tab === 'layers' ? '[data-layer]' : '.panel-scroll', {
		state: 'attached',
		timeout: 20000
	});
	await page.waitForFunction(() => document.fonts?.status === 'loaded', null, { timeout: 20000 });
	await page.waitForTimeout(400);
	return { page, close: () => context.close() };
}

// ── Reading and pressing, for the tests that walk the edit area ───────────────

export type Op = {
	id: string;
	type: string;
	label: string;
	color: string | null;
	speed: number;
	power: number;
	passes: number | null;
	dpi: number | null;
	overscan: string | null;
	output: boolean;
	element_ids: string[];
	grid?: { grid_id: number; row: number; column: number } | null;
};
export const layers = async (): Promise<Op[]> =>
	(await (await fetch(`${BASE}/api/design`)).json()).operations;
export const layerOf = async (id: string) => (await layers()).find((op) => op.id === id);

/** Ask the server until it says so, rather than guess how long it takes. */
export async function until(what: string, holds: () => Promise<boolean>) {
	for (let i = 0; i < 50; i++) {
		if (await holds()) return;
		await new Promise((done) => setTimeout(done, 100));
	}
	throw new Error(`not within 5 s: ${what}`);
}

export const row = (page: Page, id: string) => page.locator(`[data-layer="${id}"]`);
export const choose = (page: Page, id: string) => row(page, id).locator('[data-col="name"]').click();
export const field = (page: Page, name: string) => page.locator(`.layer-editor [data-field="${name}"] input, .layer-editor input[data-field="${name}"]`);

export async function sheetMaterial(material_id: number | null, thickness_mm: number | null) {
	const answer = await (await fetch(`${BASE}/api/sheets`)).json();
	const sheets = answer.sheets ?? answer;
	const active = sheets.find((s: { active?: boolean }) => s.active) ?? sheets[0];
	await send('PATCH', `/api/sheets/${active.id}`, { material_id, thickness_mm });
}

/** A board of two by two on the bed, for `material_id`; `rest` changes its plan. */
export async function aGrid(rest: Record<string, unknown> = {}) {
	return (await (
		await send('POST', '/api/library/testgrids', {
			operation: 'snijden',
			material_id: null,
			row_axis: 'speed',
			column_axis: 'power',
			speed_min: 8,
			speed_max: 20,
			speed_steps: 2,
			power_min: 40,
			power_max: 90,
			power_steps: 2,
			cell_mm: 18,
			gap_mm: 4,
			origin_x_mm: 60,
			origin_y_mm: 70,
			passes: 1,
			text: true,
			...rest
		})
	).json()) as { id: number; cells: { row: number; column: number }[] };
}

/** The menu of the shape that has its corner at this place on the bed. */
export async function bedMenu(page: Page, x_mm: number, y_mm: number) {
	const at = await page.evaluate(
		([x, y]) => {
			const svg = document.querySelector<SVGSVGElement>('.bed > svg')!;
			const box = svg.getBoundingClientRect();
			const view = svg.viewBox.baseVal;
			return { x: box.x + ((x - view.x) / view.width) * box.width, y: box.y + ((y - view.y) / view.height) * box.height };
		},
		[x_mm, y_mm + 4]
	);
	await page.mouse.click(at.x, at.y, { button: 'right' });
	await page.locator('.menu').waitFor({ timeout: 5000 });
}

/** A greyscale picture of two by two, without a file beside the test. */
const PICTURE =
	'iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAAAAABX3VL4AAAADklEQVR4nGNQaGA44AAABGYBoU+SXl0AAAAASUVORK5CYII=';
export async function anImage() {
	const form = new FormData();
	form.append(
		'file',
		new Blob([Uint8Array.from(atob(PICTURE), (c) => c.charCodeAt(0))], { type: 'image/png' }),
		'photo.png'
	);
	return fetch(`${BASE}/api/job/load`, { method: 'POST', body: form });
}
