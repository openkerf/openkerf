/** What the tests of saving and opening share: an own project per test, and a page. */
import type { Browser, Page } from 'playwright';

export const BASE = process.env.OK_BASE ?? 'http://127.0.0.1:8184';

export const alive = () =>
	fetch(`${BASE}/api/health`, { signal: AbortSignal.timeout(2000) })
		.then((r) => r.ok)
		.catch(() => false);

export async function ask(method: string, path: string, body?: unknown) {
	const response = await fetch(BASE + encodeURI(path), {
		method,
		headers: { 'content-type': 'application/json' },
		body: body === undefined ? undefined : JSON.stringify(body)
	});
	return response.json();
}

export const rect = (x = 20) =>
	ask('POST', '/api/design/elements', { type: 'rect', x_mm: x, y_mm: 20, width_mm: 10, height_mm: 10 });

/** A fresh project with this many shapes; without a name when none is given. */
export async function project(name: string | null, shapes = 1) {
	await ask('POST', '/api/project/new');
	for (let i = 0; i < shapes; i++) await rect(20 + 15 * i);
	return ask('POST', name === null ? '/api/project/save' : `/api/projects/${name}`);
}

export const design = () => ask('GET', '/api/design');
export const list = () => ask('GET', '/api/projects') as Promise<{ name: string; current: boolean }[]>;

export async function clearProjects(like: RegExp) {
	for (const { name } of await list())
		if (like.test(name)) {
			const { undo } = await ask('DELETE', `/api/projects/${name}`);
			await ask('DELETE', `/api/project/removed/${undo}`);
		}
}

export async function start(browser: Browser, width = 1440, height = 900, language = 'en') {
	const context = await browser.newContext({ viewport: { width, height } });
	await context.addInitScript((l) => localStorage.setItem('openkerf.language', l), language);
	const page = await context.newPage();
	return { page, close: () => context.close() };
}

export async function go(page: Page) {
	await page.goto(`${BASE}/?tab=design`, { waitUntil: 'domcontentloaded' });
	await page.waitForSelector('.topbar .project-button', { state: 'attached', timeout: 20000 });
	await page.waitForFunction(() => document.querySelector('.stage svg'), null, { timeout: 20000 });
	await page.waitForTimeout(800);
}

export async function until(test: () => Promise<boolean>, what: string, ms = 8000) {
	const end = Date.now() + ms;
	while (!(await test())) {
		if (Date.now() > end) throw new Error(`waited ${ms} ms for ${what}`);
		await new Promise((r) => setTimeout(r, 100));
	}
}
